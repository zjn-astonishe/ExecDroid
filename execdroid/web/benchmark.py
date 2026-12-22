"""Serial, opt-in AndroidWorld test runs owned by the web application."""
from __future__ import annotations

import asyncio
import json
import logging
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr

from benchmarks.androidworld.benchmark import (
    BenchmarkExecutor, BenchmarkRun, can_compile, submit_case_compilation, submit_successful_cases,
)
from execdroid.utils.logging import log_context

logger = logging.getLogger(__name__)
ACTIVE = {"queued", "running", "cancelling"}
MAX_CASES = 200
MAX_RUNS = 20


class BenchmarkRequest(BaseModel):
    family: StrictStr
    tasks: list[StrictStr] = Field(min_length=1, max_length=MAX_CASES)
    repetitions: StrictInt = Field(default=1, ge=1, le=5)
    seed: StrictInt = Field(default=43, ge=0, le=4294967295)
    enable_exploration: StrictBool = False
    gui_agent_only: StrictBool = False
    confirm_reset: StrictBool = False


class BenchmarkCompileRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Omit task_id to compile every eligible case in this run.
    task_id: StrictStr | None = None


class BenchmarkController:
    def __init__(self, runtime, backend=None, *, unavailable_reason=None,
                 report_dir: Path | None = None, foreground_busy=lambda: False):
        self.runtime = runtime
        self.backend = backend
        self.unavailable_reason = unavailable_reason
        self.report_dir = report_dir
        self.foreground_busy = foreground_busy
        self.active_id = None
        self.worker = None
        self.runs = {}
        self.closing = False

    def catalog(self):
        return {
            "available": self.backend is not None,
            "reason": self.unavailable_reason,
            "families": self.backend.catalog if self.backend is not None else {},
            "max_cases": MAX_CASES,
        }

    def state(self):
        return {"available": self.backend is not None, "active_run_id": self.active_id,
                "runs": [run.snapshot() for run in reversed(self.runs.values())]}

    def submit(self, request):
        if self.backend is None:
            raise HTTPException(503, self.unavailable_reason or "AndroidWorld disabled")
        if self.closing or self.active_id is not None or self.foreground_busy():
            raise HTTPException(409, "The device is busy")
        if not request.confirm_reset:
            raise HTTPException(422, "Confirm AndroidWorld task initialization may modify emulator data")
        family_tasks = self.backend.catalog.get(request.family)
        if family_tasks is None:
            raise HTTPException(422, "Unknown AndroidWorld task family")
        valid = {task["name"] for task in family_tasks}
        if len(set(request.tasks)) != len(request.tasks) or any(name not in valid for name in request.tasks):
            raise HTTPException(422, "Select unique tasks from the requested family")
        if len(request.tasks) * request.repetitions > MAX_CASES:
            raise HTTPException(422, f"At most {MAX_CASES} cases per run")
        if (request.enable_exploration or request.gui_agent_only) and self.runtime.explorer is None:
            raise HTTPException(422, "Explorer is not configured")
        run = BenchmarkRun(uuid4().hex, request.family, list(request.tasks), request.repetitions,
                           request.seed, request.enable_exploration,
                           gui_agent_only=request.gui_agent_only)
        self.runs[run.run_id] = run
        while len(self.runs) > MAX_RUNS:
            oldest = next((key for key, item in self.runs.items()
                           if key != run.run_id and self._removable(item)), None)
            if oldest is None:
                break
            self.runs.pop(oldest)
        self.active_id = run.run_id
        # Reserving the device before creating the coroutine closes the submit race.
        self.worker = asyncio.create_task(self._execute(run), name=f"androidworld-{run.run_id}")
        self.worker.add_done_callback(lambda task: self._finish(run, task))
        return run

    def get(self, run_id):
        try:
            return self.runs[run_id]
        except KeyError as exc:
            raise HTTPException(404, "Unknown benchmark run") from exc

    def cancel(self, run_id):
        run = self.get(run_id)
        if self.active_id != run_id or self.worker is None or self.worker.done():
            raise HTTPException(409, "Benchmark is not running")
        # Do not send another cancellation into a synchronous cleanup that
        # is already in progress (including cancellation on server shutdown).
        if run.status in ("queued", "running"):
            run.status = "cancelling"
            self.worker.cancel()
        return run

    def _removable(self, run):
        # A completed status may be set before teardown/report export finishes.
        return (run.run_id != self.active_id and run.finished_at is not None
                and run.status not in ACTIVE
                and not any((case.get("compilation") or {}).get("status") in ("queued", "running")
                            for case in run.cases))

    def _delete_saved_report(self, run):
        """Unlink only the report produced by this controller for this run."""
        if run.report_path is None:
            return
        if self.report_dir is None:
            raise OSError("No benchmark report directory is configured")
        # IDs come from the registered server-generated run, never from a
        # filesystem path supplied by a client.
        expected = self.report_dir / f"{run.run_id}.json"
        if Path(run.report_path) != expected or expected.is_symlink():
            raise OSError("Saved report path is unexpected; report retained")
        expected.unlink(missing_ok=True)

    def delete_run(self, run_id, *, delete_report=False):
        run = self.get(run_id)
        if not self._removable(run):
            raise HTTPException(409, "Only finished benchmark runs can be deleted")
        if delete_report:
            try:
                self._delete_saved_report(run)
            except OSError as exc:
                # Retain the record so the user can retry or keep the report.
                raise HTTPException(409, f"Unable to delete saved report: {exc}") from exc
        del self.runs[run_id]
        return {"deleted": [run_id]}

    def clear_runs(self, *, delete_report=False):
        ids = [run.run_id for run in self.runs.values() if self._removable(run)]
        deleted, failed = [], {}
        for run_id in ids:
            try:
                self.delete_run(run_id, delete_report=delete_report)
            except HTTPException as exc:
                failed[run_id] = str(exc.detail)
            else:
                deleted.append(run_id)
        result = {"deleted": deleted}
        if failed:
            result["failed"] = failed
        return result

    def _finish(self, run, task):
        with log_context(run_id=run.run_id):
            self._finish_run(run, task)

    def _finish_run(self, run, task):
        if task.cancelled():
            run.status = "cancelled"
        elif task.exception() is not None:
            run.status = "failed"
            run.error = str(task.exception())
        run.finish()
        try:
            self._save_report(run)
        finally:
            if self.active_id == run.run_id:
                self.active_id = None
                self.worker = None

    def _save_report(self, run):
        try:
            if self.report_dir is not None:
                self.report_dir.mkdir(parents=True, exist_ok=True)
                path = self.report_dir / f"{run.run_id}.json"
                tmp = path.with_suffix(".tmp")
                run.report_path = str(path)
                run.report_error = None
                tmp.write_text(json.dumps(run.snapshot(detail=True), ensure_ascii=False, indent=2), encoding="utf-8")
                tmp.replace(path)
                logger.info("Benchmark report saved")
        except Exception as exc:
            logger.exception("Failed to save benchmark report")
            run.report_path = None
            run.report_error = str(exc)

    def _compilation_changed(self, run):
        # Only update reports for still-visible, finished runs; a removed
        # record must never be recreated by a late compiler callback.
        if self.runs.get(run.run_id) is run and run.finished_at is not None:
            self._save_report(run)

    def compile(self, run_id, task_id=None):
        run = self.get(run_id)
        if self.closing or self.active_id is not None or self.foreground_busy() or run.finished_at is None:
            raise HTTPException(409, "Finish foreground execution before compiling benchmark trajectories")
        compiler = self.runtime.compiler
        if compiler is None:
            raise HTTPException(422, "Compilation is disabled")
        changed = lambda: self._compilation_changed(run)
        if task_id is not None:
            case = next((case for case in run.cases if case["task_id"] == task_id), None)
            if case is None:
                raise HTTPException(404, "Unknown benchmark case")
            if not can_compile(case):
                raise HTTPException(409, "No eligible verified GUI Agent trajectory for this case")
            try:
                jobs = [submit_case_compilation(compiler, run, case, on_change=changed)]
            except Exception as exc:
                logger.exception("Unable to enqueue benchmark compilation")
                case["compilation_error"] = str(exc)
                changed()
                raise HTTPException(409, f"Unable to enqueue compilation: {exc}") from exc
        else:
            jobs = submit_successful_cases(compiler, run, on_change=changed)
            changed()
            if not jobs:
                raise HTTPException(409, "No eligible verified GUI Agent trajectories queued")
        return {"job_ids": jobs, "run": run.snapshot(detail=True)}

    async def _execute(self, run):
        await BenchmarkExecutor(self.runtime, self.backend).execute(run)

    async def close(self):
        self.closing = True
        if self.worker is not None and not self.worker.done():
            if self.get(self.active_id).status in ("queued", "running"):
                self.cancel(self.active_id)
            await asyncio.gather(self.worker, return_exceptions=True)

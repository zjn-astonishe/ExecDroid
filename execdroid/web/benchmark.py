"""Serial, opt-in AndroidWorld test runs owned by the web application."""
from __future__ import annotations

import asyncio
import json
import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field, StrictBool, StrictInt, StrictStr

from execdroid.runtime import ExecDroidRuntime
from execdroid.utils.logging import log_context
from execdroid.web.serialization import json_safe

logger = logging.getLogger(__name__)
ACTIVE = {"queued", "running", "cancelling"}
MAX_CASES = 200
MAX_RUNS = 20


class BenchmarkRequest(BaseModel):
    family: StrictStr
    tasks: list[StrictStr] = Field(min_length=1, max_length=MAX_CASES)
    repetitions: StrictInt = Field(default=1, ge=1, le=5)
    seed: StrictInt = Field(default=42, ge=0, le=4294967295)
    enable_exploration: StrictBool = False
    confirm_reset: StrictBool = False


@dataclass
class BenchmarkRun:
    run_id: str
    family: str
    tasks: list[str]
    repetitions: int
    seed: int
    enable_exploration: bool
    status: str = "queued"
    phase: str = "queued"
    created_at: float = field(default_factory=time.time)
    finished_at: float | None = None
    cases: list[dict] = field(default_factory=list)
    error: str | None = None
    current: dict | None = None
    report_path: str | None = None
    report_error: str | None = None

    def snapshot(self, detail=False):
        passed = sum(case["status"] == "passed" for case in self.cases)
        failed = sum(case["status"] == "failed" for case in self.cases)
        unavailable = sum(case["status"] == "unavailable" for case in self.cases)
        errors = sum(case["status"] == "error" for case in self.cases)
        cancelled = sum(case["status"] == "cancelled" for case in self.cases)
        evaluated = passed + failed
        planned = len(self.tasks) * self.repetitions
        data = {
            "run_id": self.run_id, "family": self.family, "tasks": self.tasks,
            "repetitions": self.repetitions, "seed": self.seed,
            "enable_exploration": self.enable_exploration,
            "status": self.status, "phase": self.phase, "created_at": self.created_at,
            "finished_at": self.finished_at, "current": self.current, "error": self.error,
            "report_path": self.report_path, "report_error": self.report_error,
            "planned": planned, "finished": len(self.cases), "passed": passed,
            "failed": failed, "unavailable": unavailable, "errors": errors,
            "cancelled": cancelled, "evaluated": evaluated,
            "success_rate": passed / evaluated if evaluated else None,
            "planned_success_rate": passed / planned if planned else None,
            "not_run": planned - len(self.cases),
        }
        if detail:
            data["cases"] = self.cases
        return json_safe(data)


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
        if request.enable_exploration and self.runtime.explorer is None:
            raise HTTPException(422, "Explorer is not configured")
        run = BenchmarkRun(uuid4().hex, request.family, list(request.tasks), request.repetitions,
                           request.seed, request.enable_exploration)
        self.runs[run.run_id] = run
        while len(self.runs) > MAX_RUNS:
            self.runs.pop(next(iter(self.runs)))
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

    def _finish(self, run, task):
        with log_context(run_id=run.run_id):
            self._finish_run(run, task)

    def _finish_run(self, run, task):
        if task.cancelled():
            run.status = "cancelled"
        elif task.exception() is not None:
            run.status = "failed"
            run.error = str(task.exception())
        run.phase = "finished"
        run.current = None
        run.finished_at = time.time()
        try:
            if self.report_dir is not None:
                self.report_dir.mkdir(parents=True, exist_ok=True)
                path = self.report_dir / f"{run.run_id}.json"
                tmp = path.with_suffix(".tmp")
                run.report_path = str(path)
                tmp.write_text(json.dumps(run.snapshot(detail=True), ensure_ascii=False, indent=2), encoding="utf-8")
                tmp.replace(path)
                logger.info("Benchmark report saved")
        except Exception as exc:
            logger.exception("Failed to save benchmark report")
            run.report_path = None
            run.report_error = str(exc)
        finally:
            if self.active_id == run.run_id:
                self.active_id = None
                self.worker = None

    async def _execute(self, run):
        with log_context(run_id=run.run_id):
            logger.info("Benchmark run started: %d cases", len(run.tasks) * run.repetitions)
            try:
                await self._execute_run(run)
            finally:
                logger.info("Benchmark run finished: %s", run.status)

    async def _execute_run(self, run):
        run.status = "running"
        session = None
        try:
            # Normal jobs submitted before the benchmark may otherwise publish
            # during evaluation. Drain them before preparing the emulator.
            run.phase = "waiting_for_compiler"
            if self.runtime.compiler is not None:
                await self.runtime.compiler.wait_all()
            run.phase = "setup"
            session = self.backend.session()
            suite = await session.open(run.family, run.tasks, run.repetitions, run.seed)
            if len(suite) != len(run.tasks) * run.repetitions:
                raise RuntimeError("Incomplete benchmark task suite")
            for goal, task, metadata in suite:
                await self._case(run, session, goal, task, metadata)
            run.status = "completed"
        except asyncio.CancelledError:
            run.status = "cancelled"
            raise
        except Exception as exc:
            logger.exception("AndroidWorld run failed")
            run.status = "failed"
            run.error = str(exc)
        finally:
            run.phase = "cleanup"
            if session is not None:
                try:
                    await session.close()
                except Exception as exc:
                    logger.exception("AndroidWorld cleanup failed")
                    run.error = f"Environment cleanup failed: {exc}"
                    if run.status != "cancelled":
                        run.status = "failed"
            # Existing reliability counters and corrective trace links are still
            # updated by Runtime, but no compilation is started in this test run.
            try:
                self.runtime.library.export_library()
            except Exception as exc:
                logger.exception("Could not save library statistics")
                run.error = (run.error + "; " if run.error else "") + f"Statistics export failed: {exc}"

    async def _case(self, run, session, goal, task, metadata):
        task_id = uuid4().hex
        with log_context(task_id=task_id, benchmark_task=metadata["task_name"],
                         combination_id=metadata.get("combination_id", 0)):
            await self._run_case(run, session, goal, task, metadata, task_id)

    async def _run_case(self, run, session, goal, task, metadata, task_id):
        case = {
            "task_id": task_id,
            "task_name": metadata["task_name"], "combination_id": metadata.get("combination_id", 0),
            "goal": goal, "params": metadata.get("params", {}), "status": "error",
            "evaluation": None, "runtime_success": None, "route": None,
            "aep_name": None, "runtime_seconds": None, "retrieval_token_usage": {},
            "error": None,
        }
        run.current = {"task_name": case["task_name"], "goal": goal,
                       "combination_id": case["combination_id"], "event": "initialize"}
        run.phase = "initialize"
        try:
            logger.info("Initializing benchmark task")
            await session.initialize(task)
            reflector = session.reflector(task, metadata)
            # Match runner.py: execute first, then independently evaluate the
            # final goal. Do not let the benchmark oracle drive Runtime recovery.
            # Separate Runtime shares the device/library but never auto-compiles.
            runtime = ExecDroidRuntime(self.runtime.library, explorer=self.runtime.explorer,
                                       auto_compile=False)
            run.phase = "execute"

            def on_event(event):
                run.current["event"] = event.event
                run.current["component"] = event.component

            result = await runtime.run(goal, task_id=task_id,
                                       enable_exploration=run.enable_exploration, on_event=on_event)
            case.update(runtime_success=result.success, route=result.route, aep_name=result.aep_name,
                        runtime_seconds=result.execution_time, retrieval_token_usage=result.retrieval_token_usage,
                        runtime_error=result.error, aep_version=result.aep_version,
                        aep_attempt_success=result.aep_result.success if result.aep_result else None,
                        return_values=result.return_values, message=result.message)
            run.phase = "evaluate"
            # Like the original Runner, evaluate exactly once after execution
            # finishes, even when the executor reports failure.
            logger.info("Evaluating benchmark task")
            verdict = await reflector.verify(goal, result)
            case["evaluation"] = verdict.to_dict()
            case["status"] = "passed" if verdict.success is True else "failed" if verdict.success is False else "unavailable"
            case["error"] = verdict.error
            logger.info("Benchmark evaluation: %s", case["status"])
        except asyncio.CancelledError:
            case["status"] = "cancelled"
            raise
        except Exception as exc:
            case["error"] = str(exc)
            logger.exception("Benchmark case failed during %s", run.phase)
            # Setup or adapter exceptions leave the environment uncertain.
            # Abort the batch rather than silently proceeding with bad state.
            raise
        finally:
            run.phase = "teardown"
            try:
                await session.teardown()
            except Exception as exc:
                case["error"] = f"Task teardown failed: {exc}"
                if case["status"] != "cancelled":
                    case["status"] = "error"
                raise
            finally:
                run.cases.append(json_safe(case))
                run.current = None

    async def close(self):
        self.closing = True
        if self.worker is not None and not self.worker.done():
            if self.get(self.active_id).status in ("queued", "running"):
                self.cancel(self.active_id)
            await asyncio.gather(self.worker, return_exceptions=True)

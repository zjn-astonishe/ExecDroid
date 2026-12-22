"""Local application transport. All library and device work stays on one loop."""
from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Literal
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StrictBool, StrictStr, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from execdroid.runtime import ExecDroidRuntime, RuntimeEvent, TaskResult
from execdroid.utils.logging import DiagnosticLogBuffer, log_context
from execdroid.web.serialization import json_safe
from execdroid.web.benchmark import BenchmarkCompileRequest, BenchmarkController, BenchmarkRequest

logger = logging.getLogger(__name__)
STATIC = Path(__file__).with_name("static")
HISTORY_LIMIT = 100
EVENT_LIMIT = 250
ACTIVE = {"queued", "running", "cancelling"}


class TaskRequest(BaseModel):
    query: StrictStr = Field(min_length=1, max_length=8000)
    enable_exploration: StrictBool = True


class RecordDeleteOptions(BaseModel):
    clear_logs: StrictBool = True


class BenchmarkDeleteOptions(RecordDeleteOptions):
    # Old API callers retain saved reports unless they explicitly opt in.
    delete_report: StrictBool = False


@dataclass
class TaskRecord:
    task_id: str
    query: str
    enable_exploration: bool
    status: str = "queued"
    created_at: float = field(default_factory=time.time)
    started_at: float | None = None
    finished_at: float | None = None
    result: dict[str, Any] | None = None
    error: str | None = None
    warning: str | None = None
    events: deque = field(default_factory=lambda: deque(maxlen=EVENT_LIMIT))

    def snapshot(self, *, detail: bool = False) -> dict[str, Any]:
        result = self.result
        data = {
            "task_id": self.task_id, "query": self.query, "status": self.status,
            "enable_exploration": self.enable_exploration,
            "created_at": self.created_at, "started_at": self.started_at,
            "finished_at": self.finished_at, "error": self.error, "warning": self.warning,
            "route": result["route"] if result else None,
            "verified": result["verified"] if result else None,
            "aep_name": result["aep_name"] if result else None,
            "compilation_job_id": result["compilation_job_id"] if result else None,
        }
        if detail:
            data.update(result=result, events=list(self.events))
        return data


def result_summary(result: TaskResult) -> dict[str, Any]:
    # Do not include raw screenshots, device state, or entire execution context.
    return json_safe({
        "success": result.success, "route": result.route, "verified": result.verified,
        "aep_name": result.aep_name, "aep_version": result.aep_version,
        "aep_attempt_success": result.aep_result.success if result.aep_result else None,
        "exploration_success": result.exploration_result.success if result.exploration_result else None,
        "return_values": result.return_values, "message": result.message,
        "error": result.error, "execution_time": result.execution_time,
        "retrieval_token_usage": result.retrieval_token_usage,
        "trajectory_available": result.trajectory_path is not None,
        "compilation_job_id": result.compilation_job_id,
    })


class ApplicationController:
    """Own foreground execution and the Web session history."""

    def __init__(self, runtime: ExecDroidRuntime, device_serial: str, mode: str,
                 benchmark_backend=None, *, benchmark_reason=None, benchmark_report_dir=None):
        self.runtime = runtime
        self.device_serial = device_serial
        self.mode = mode
        self.records: dict[str, TaskRecord] = {}
        # Compilation jobs can have non-Web callers awaiting their results.
        # Removing their Web history must not invalidate the Runtime handles.
        self.hidden_job_ids: set[str] = set()
        self.active_id: str | None = None
        self.active_task: asyncio.Task | None = None
        self.closing = False
        self.benchmark = BenchmarkController(
            runtime, benchmark_backend, unavailable_reason=benchmark_reason,
            report_dir=benchmark_report_dir,
            foreground_busy=lambda: self.closing or self.active_id is not None,
        )

    def submit(self, query: str, enable_exploration: bool) -> TaskRecord:
        if self.closing or self.active_id is not None or self.benchmark.active_id is not None:
            raise HTTPException(409, "A task is already active or the application is shutting down")
        query = query.strip()
        if not query:
            raise HTTPException(422, "Task description must not be empty")
        record = TaskRecord(uuid4().hex, query, enable_exploration)
        self.records[record.task_id] = record
        while len(self.records) > HISTORY_LIMIT:
            self.records.pop(next(iter(self.records)))
        self.active_id = record.task_id
        self.active_task = asyncio.create_task(self._execute(record), name=f"web-task-{record.task_id}")
        # Cancellation before the coroutine first runs must still release the slot.
        self.active_task.add_done_callback(lambda task: self._finished(record, task))
        return record

    def _finished(self, record: TaskRecord, task: asyncio.Task) -> None:
        if task.cancelled() and record.status in ACTIVE:
            record.status = "cancelled"
            record.finished_at = time.time()
        # A completed task is never allowed to release a newer task's slot.
        if self.active_id == record.task_id:
            self.active_id = None
            self.active_task = None
        if not task.cancelled():
            exc = task.exception()
            if exc is not None:
                with log_context(task_id=record.task_id):
                    logger.error("Application task failed", exc_info=exc)
                record.status = "failed"
                record.error = "Unexpected application error; see server logs"
                record.finished_at = time.time()

    async def _execute(self, record: TaskRecord) -> None:
        with log_context(task_id=record.task_id):
            await self._execute_task(record)

    async def _execute_task(self, record: TaskRecord) -> None:
        record.status = "running"
        record.started_at = time.time()

        def on_event(event: RuntimeEvent) -> None:
            record.events.append(json_safe(event.to_dict()))

        try:
            result = await self.runtime.run(
                record.query, task_id=record.task_id,
                enable_exploration=record.enable_exploration, on_event=on_event,
            )
            record.result = result_summary(result)
            record.status = "succeeded" if result.success else "failed"
            record.error = result.error
        except asyncio.CancelledError:
            record.status = "cancelled"
            raise
        except Exception as exc:
            logger.exception("Task failed outside the runtime")
            record.status = "failed"
            record.error = str(exc)
        finally:
            record.finished_at = time.time()
            # Preserve reliability updates even for AEP-only tasks. The compiler
            # may later publish a candidate using its existing transaction.
            try:
                self.runtime.library.export_library()
            except Exception:
                logger.exception("Unable to persist library statistics")
                record.warning = "Task statistics could not be saved; see server logs"

    def get(self, task_id: str) -> TaskRecord:
        try:
            return self.records[task_id]
        except KeyError as exc:
            raise HTTPException(404, "Unknown task") from exc

    def cancel(self, task_id: str) -> TaskRecord:
        record = self.get(task_id)
        if self.active_id != task_id or self.active_task is None or self.active_task.done():
            raise HTTPException(409, "Task is not active")
        if record.status != "cancelling":
            record.status = "cancelling"
            self.active_task.cancel()
        return record

    def _task_removable(self, record: TaskRecord) -> bool:
        return (record.task_id != self.active_id
                and record.finished_at is not None and record.status not in ACTIVE)

    def delete_task(self, task_id: str) -> dict[str, list[str]]:
        record = self.get(task_id)
        if not self._task_removable(record):
            raise HTTPException(409, "Only finished tasks can be deleted")
        del self.records[task_id]
        return {"deleted": [task_id]}

    def clear_tasks(self) -> dict[str, list[str]]:
        ids = [record.task_id for record in self.records.values()
               if self._task_removable(record)]
        for task_id in ids:
            del self.records[task_id]
        return {"deleted": ids}

    def delete_job(self, job_id: str) -> dict[str, list[str]]:
        compiler = self.runtime.compiler
        if compiler is None or job_id in self.hidden_job_ids:
            raise HTTPException(404, "Unknown Web compilation record")
        try:
            job = compiler.get_job(job_id)
        except KeyError as exc:
            raise HTTPException(404, "Unknown Web compilation record") from exc
        if job.status in ACTIVE or job.finished_at is None:
            raise HTTPException(409, "Only finished compilation records can be deleted")
        self.hidden_job_ids.add(job_id)
        return {"deleted": [job_id]}

    def clear_jobs(self) -> dict[str, list[str]]:
        compiler = self.runtime.compiler
        jobs = compiler.list_jobs() if compiler is not None else []
        ids = [job.job_id for job in jobs if job.status not in ACTIVE
               and job.finished_at is not None and job.job_id not in self.hidden_job_ids]
        self.hidden_job_ids.update(ids)
        return {"deleted": ids}

    def state(self) -> dict[str, Any]:
        compiler = self.runtime.compiler
        jobs = compiler.list_jobs() if compiler is not None else []
        # Preserve all pending jobs even if the terminal history is truncated.
        pending = [job for job in jobs if job.status in ("queued", "running")]
        terminal = [job for job in jobs if job.status not in ("queued", "running")
                    and job.job_id not in self.hidden_job_ids][-HISTORY_LIMIT:]
        return {
            "mode": self.mode, "device_serial": self.device_serial,
            "explorer_enabled": self.runtime.explorer is not None,
            "reflector_enabled": self.runtime.reflector is not None,
            "auto_compile": compiler is not None,
            "active_task_id": self.active_id,
            "benchmark": self.benchmark.state(),
            "tasks": [record.snapshot() for record in reversed(self.records.values())],
            "jobs": [json_safe(job.to_dict()) for job in sorted(
                pending + terminal, key=lambda item: item.created_at, reverse=True
            )],
        }

    def library_list(self) -> dict[str, Any]:
        entries = self.runtime.library.indexer.get_all_aep_metadata()
        items = [
            {
                "name": name, "description": meta.description,
                "tags": sorted(meta.tags), "app": meta.app,
                "success_counter": meta.success_counter, "failure_counter": meta.failure_counter,
                "reliability_score": meta.reliability_score,
            }
            for name, meta in sorted(entries.items())
        ]
        return json_safe({"items": items, "total": len(items),
                          "successful_attempts": sum(m.success_counter for m in entries.values()),
                          "failed_attempts": sum(m.failure_counter for m in entries.values())})

    def library_detail(self, name: str) -> dict[str, Any]:
        library = self.runtime.library
        meta = library.indexer.get_aep_metadata(name)
        if meta is None:
            raise HTTPException(404, "Unknown AEP")
        aep = library.get_aep(name)
        if aep is None:
            raise HTTPException(409, "AEP assets are unavailable")
        spec = aep.to_dict()
        return json_safe({
            "name": name, "description": aep.description,
            "version": aep.version, "tags": sorted(meta.tags),
            "app": aep.app, "parameters": spec["parameters"],
            "returns_value": spec["returns_value"], "plan": aep.plan,
            "condition": aep.condition.to_dict() if aep.condition is not None else None,
            "script_path": aep.script_path,
            "success_counter": meta.success_counter, "failure_counter": meta.failure_counter,
            "reliability_score": meta.reliability_score,
        })

    async def close(self) -> None:
        self.closing = True
        await self.benchmark.close()
        task = self.active_task
        if task is not None and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        try:
            # Web server shutdown must not wait indefinitely for model requests.
            await self.runtime.close(drain=False)
        finally:
            try:
                self.runtime.library.export_library()
            except Exception:
                logger.exception("Unable to persist library at shutdown")


def create_app(runtime_factory: Callable[[], ExecDroidRuntime], *,
               device_serial: str = "emulator-5554", mode: str = "live",
               benchmark_factory: Callable[[], Any] | None = None,
               benchmark_report_dir: Path | None = None) -> FastAPI:
    """Construct one local ASGI app; the runtime is created on its lifespan loop."""
    if mode not in ("live", "demo"):
        raise ValueError("mode must be live or demo")

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        log_buffer = DiagnosticLogBuffer(device_serial=device_serial)
        root_logger = logging.getLogger()
        root_logger.addHandler(log_buffer)
        app.state.log_buffer = log_buffer
        try:
            backend = None
            reason = "AndroidWorld is disabled. Start the server with --androidworld."
            if mode == "demo":
                reason = "AndroidWorld scoring is only available on a real benchmark emulator."
            elif benchmark_factory is not None:
                try:
                    backend = benchmark_factory()
                    reason = None
                except Exception as exc:
                    reason = f"AndroidWorld unavailable: {exc}"
                    logger.exception("AndroidWorld catalog initialization failed")
            controller = ApplicationController(runtime_factory(), device_serial, mode, backend,
                                               benchmark_reason=reason,
                                               benchmark_report_dir=benchmark_report_dir)
            app.state.controller = controller
            try:
                yield
            finally:
                await controller.close()
        finally:
            root_logger.removeHandler(log_buffer)
            log_buffer.close()

    app = FastAPI(title="ExecDroid", lifespan=lifespan, docs_url=None, redoc_url=None)
    # This is a local single-user app, not a remotely exposed device-control API.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

    @app.middleware("http")
    async def local_requests(request: Request, call_next):
        if request.method not in ("GET", "HEAD", "OPTIONS"):
            origin = request.headers.get("origin")
            expected = f"{request.url.scheme}://{request.headers.get('host', '')}"
            if origin is not None and origin != expected:
                return JSONResponse({"detail": "Cross-origin request rejected"}, status_code=403)
            if request.headers.get("content-type", "").split(";")[0].strip().lower() != "application/json":
                return JSONResponse({"detail": "JSON content type required"}, status_code=415)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
        return response

    def controller(request: Request) -> ApplicationController:
        return request.app.state.controller

    @app.get("/", include_in_schema=False)
    async def home():
        return FileResponse(STATIC / "index.html")

    def log_filters(
        level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "DEBUG",
        scope: Literal["all", "task", "run", "job"] = "all",
        scope_id: str | None = Query(None, max_length=128),
        module: str | None = Query(None, max_length=128),
    ) -> dict:
        scope_id = scope_id.strip() if scope_id else None
        if scope != "all" and not scope_id:
            raise HTTPException(422, "The selected log scope requires an ID")
        return {"level": level, "scope": scope, "scope_id": scope_id,
                "module": module.strip() if module else None}

    @app.get("/api/logs")
    def diagnostic_logs(request: Request, filters: dict = Depends(log_filters),
                        after: int | None = Query(None, ge=0),
                        limit: int = Query(250, ge=1, le=500),
                        stream_id: str | None = Query(None, max_length=64),
                        cache_revision: int | None = Query(None, ge=0)):
        return request.app.state.log_buffer.read(**filters, after=after, limit=limit,
                                                 stream_id=stream_id, cache_revision=cache_revision)

    @app.get("/api/logs/export")
    def export_diagnostic_logs(request: Request, filters: dict = Depends(log_filters)):
        return Response(
            request.app.state.log_buffer.export(**filters),
            media_type="application/x-ndjson",
            headers={"Content-Disposition": 'attachment; filename="execdroid-logs.jsonl"'},
        )

    @app.get("/api/state")
    async def state(request: Request):
        return controller(request).state()

    @app.post("/api/tasks", status_code=202)
    async def submit(task: TaskRequest, request: Request):
        return controller(request).submit(task.query, task.enable_exploration).snapshot()

    @app.get("/api/tasks/{task_id}")
    async def task_detail(task_id: str, request: Request):
        return controller(request).get(task_id).snapshot(detail=True)

    @app.post("/api/tasks/{task_id}/cancel", status_code=202)
    async def cancel_task(task_id: str, request: Request):
        return controller(request).cancel(task_id).snapshot()

    def cleanup_deleted(request: Request, scope: str, result: dict,
                        options: RecordDeleteOptions | None):
        # Only successfully removed records may trigger cache cleanup.
        if options is None or options.clear_logs:
            request.app.state.log_buffer.purge(scope=scope, ids=result["deleted"])
        return result

    @app.delete("/api/tasks/{task_id}")
    async def delete_task(task_id: str, request: Request, options: RecordDeleteOptions | None = None):
        return cleanup_deleted(request, "task", controller(request).delete_task(task_id), options)

    @app.delete("/api/tasks")
    async def clear_tasks(request: Request, options: RecordDeleteOptions | None = None):
        return cleanup_deleted(request, "task", controller(request).clear_tasks(), options)

    @app.delete("/api/jobs/{job_id}")
    async def delete_job(job_id: str, request: Request, options: RecordDeleteOptions | None = None):
        return cleanup_deleted(request, "job", controller(request).delete_job(job_id), options)

    @app.delete("/api/jobs")
    async def clear_jobs(request: Request, options: RecordDeleteOptions | None = None):
        return cleanup_deleted(request, "job", controller(request).clear_jobs(), options)

    @app.get("/api/library")
    async def library(request: Request):
        return controller(request).library_list()

    @app.get("/api/library/{name}")
    async def aep_detail(name: str, request: Request):
        return controller(request).library_detail(name)

    @app.get("/api/benchmark/catalog")
    async def benchmark_catalog(request: Request):
        return controller(request).benchmark.catalog()

    @app.post("/api/benchmark/runs", status_code=202)
    async def start_benchmark(config: BenchmarkRequest, request: Request):
        return controller(request).benchmark.submit(config).snapshot()

    @app.get("/api/benchmark/runs/{run_id}")
    async def benchmark_result(run_id: str, request: Request):
        return controller(request).benchmark.get(run_id).snapshot(detail=True)

    @app.post("/api/benchmark/runs/{run_id}/cancel", status_code=202)
    async def cancel_benchmark(run_id: str, request: Request):
        return controller(request).benchmark.cancel(run_id).snapshot()

    @app.post("/api/benchmark/runs/{run_id}/compile", status_code=202)
    async def compile_benchmark(run_id: str, config: BenchmarkCompileRequest, request: Request):
        return controller(request).benchmark.compile(run_id, config.task_id)

    @app.delete("/api/benchmark/runs/{run_id}")
    async def delete_benchmark(run_id: str, request: Request,
                               options: BenchmarkDeleteOptions | None = None):
        config = options or BenchmarkDeleteOptions()
        result = controller(request).benchmark.delete_run(run_id, delete_report=config.delete_report)
        return cleanup_deleted(request, "run", result, config)

    @app.delete("/api/benchmark/runs")
    async def clear_benchmarks(request: Request, options: BenchmarkDeleteOptions | None = None):
        config = options or BenchmarkDeleteOptions()
        result = controller(request).benchmark.clear_runs(delete_report=config.delete_report)
        return cleanup_deleted(request, "run", result, config)

    @app.get("/api/benchmark/runs/{run_id}/report")
    async def benchmark_report(run_id: str, request: Request):
        run = controller(request).benchmark.get(run_id)
        if run.finished_at is None:
            raise HTTPException(409, "Benchmark report is not finished")
        return JSONResponse(
            run.snapshot(detail=True),
            headers={"Content-Disposition": f'attachment; filename="androidworld-{run.run_id}.json"'},
        )

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app

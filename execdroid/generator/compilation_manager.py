"""Application-facing asynchronous AEP compilation queue.

One worker per library, in its owning asyncio event loop. Generation and
correction use the library's existing transactional publication methods; the
manager never writes AEP assets or changes execution statistics directly.
"""
from __future__ import annotations

import asyncio
import logging
import time
from collections import deque
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Callable, Literal, TYPE_CHECKING
from uuid import uuid4

from execdroid.utils.logging import get_log_context, log_context

if TYPE_CHECKING:
    from execdroid.library.library import AEPLibrary
    from execdroid.runtime import TaskResult

logger = logging.getLogger(__name__)

CompilationStatus = Literal["queued", "running", "succeeded", "failed", "skipped", "cancelled"]
CompilationKind = Literal["generate", "correct"]


@dataclass(frozen=True)
class CompilationJob:
    """Immutable snapshot of a job, independent of the foreground task outcome."""

    job_id: str
    task_id: str
    kind: CompilationKind
    trajectory_path: str
    aep_name: str | None = None  # source AEP for correction
    base_version: str | None = None
    status: CompilationStatus = "queued"
    created_at: float = 0.0
    started_at: float | None = None
    finished_at: float | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


JobHandler = Callable[[CompilationJob], None]


class CompilationManager:
    """FIFO background queue with a lazy worker and explicit shutdown.

    Submitted trajectories must remain available and unchanged until the job
    finishes (the Explorer should save a separate directory per execution).
    Runtime jobs remain process-local; observers may archive read-only snapshots.
    """

    def __init__(self, library: AEPLibrary) -> None:
        self.library = library
        self._jobs: dict[str, CompilationJob] = {}
        self._pending: deque[str] = deque()
        self._finished: dict[str, asyncio.Event] = {}
        self._handlers: dict[str, JobHandler] = {}
        self._listeners: list[JobHandler] = []
        self._log_contexts: dict[str, dict] = {}
        self._worker: asyncio.Task[None] | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._closed = False

    def _claim(self) -> None:
        loop = asyncio.get_running_loop()
        if self._closed:
            raise RuntimeError("Compilation manager is closed")
        if self._loop is not None and self._loop is not loop:
            raise RuntimeError("Compilation manager belongs to a different event loop")
        owner = getattr(self.library, "_compilation_manager", None)
        if owner is not None and owner is not self:
            raise RuntimeError("Close the active compilation manager before creating another for this library")
        self.library._compilation_manager = self
        self._loop = loop

    def submit(self, result: TaskResult, *, on_change: JobHandler | None = None) -> str:
        """Enqueue a successful exploration or recovery without awaiting compilation."""
        if (not result.success or result.verified is False or
                result.route not in ("exploration", "recovery") or
                not result.trajectory_path):
            raise ValueError("Compilation requires a successful exploration or recovery with a trajectory")
        if result.route == "recovery" and (not result.aep_name or not result.aep_version):
            raise ValueError("Correction requires the source AEP and its execution version")
        self._claim()
        job = CompilationJob(
            job_id=uuid4().hex, task_id=result.task_id,
            kind="correct" if result.route == "recovery" else "generate",
            trajectory_path=result.trajectory_path,
            aep_name=result.aep_name, base_version=result.aep_version,
            created_at=time.time(),
        )
        self._jobs[job.job_id] = job
        self._log_contexts[job.job_id] = dict(get_log_context(), task_id=job.task_id, job_id=job.job_id)
        self._finished[job.job_id] = asyncio.Event()
        if on_change is not None:
            self._handlers[job.job_id] = on_change
        self._pending.append(job.job_id)
        if self._worker is None or self._worker.done():
            self._worker = asyncio.create_task(self._work(), name="execdroid-compiler")
        self._notify(job)
        return job.job_id

    def add_listener(self, handler: JobHandler) -> None:
        """Observe all job transitions without acquiring or scheduling Runtime work."""
        self._listeners.append(handler)

    def remove_listener(self, handler: JobHandler) -> None:
        if handler in self._listeners:
            self._listeners.remove(handler)

    def get_job(self, job_id: str) -> CompilationJob:
        """Return the current immutable snapshot; unknown IDs raise KeyError."""
        return self._jobs[job_id]

    def list_jobs(self) -> list[CompilationJob]:
        return list(self._jobs.values())

    async def wait(self, job_id: str) -> CompilationJob:
        """Wait for a terminal status; cancelling a waiter does not cancel the job."""
        await self._finished[job_id].wait()
        return self.get_job(job_id)

    async def wait_all(self) -> None:
        """Wait until the currently active worker has drained its queue."""
        if self._worker is not None:
            await asyncio.shield(self._worker)

    def _notify(self, job: CompilationJob) -> None:
        with log_context(replace=True, **self._log_contexts[job.job_id]):
            logger.info("Compilation %s: %s", job.kind, job.status)
            for listener in tuple(self._listeners):
                try:
                    listener(job)
                except Exception:
                    logger.exception("Compilation history listener failed")
            handler = self._handlers.get(job.job_id)
            if handler is not None:
                try:
                    handler(job)
                except Exception:
                    logger.exception("Compilation event handler failed")

    def _transition(self, job_id: str, status: CompilationStatus,
                    error: str | None = None) -> None:
        job = self._jobs[job_id]
        terminal = status not in ("queued", "running")
        job = replace(
            job, status=status, error=error,
            started_at=time.time() if status == "running" else job.started_at,
            finished_at=time.time() if terminal else None,
        )
        self._jobs[job_id] = job
        self._notify(job)
        if terminal:
            self._finished[job_id].set()
            self._handlers.pop(job_id, None)
            self._log_contexts.pop(job_id, None)

    async def _work(self) -> None:
        try:
            # Let submit finish emitting the queued event even with eager task execution.
            await asyncio.sleep(0)
            while self._pending:
                job_id = self._pending.popleft()
                job = self._jobs[job_id]
                # The worker may have inherited the first submitted task's
                # context. Bind each job explicitly, including queued jobs.
                with log_context(replace=True, **self._log_contexts[job_id]):
                    self._transition(job_id, "running")
                    try:
                        await self._compile(job)
                    except asyncio.CancelledError:
                        self._transition(job_id, "cancelled", "Compilation cancelled")
                        raise
                    except Exception as exc:
                        logger.exception("Compilation job %s failed", job_id)
                        self._transition(job_id, "failed", str(exc))
        finally:
            # This also handles cancellation during event-loop shutdown.
            self._cancel_pending()

    async def _compile(self, job: CompilationJob) -> None:
        path = Path(job.trajectory_path)
        if not (path / "trajectory.json").is_file():
            raise FileNotFoundError(f"Missing trajectory: {path}")
        if job.kind == "generate":
            published = await self.library.generate_aeps(job.trajectory_path, overwrite=False)
        else:
            if not (path / "memory.json").is_file():
                raise FileNotFoundError(f"Missing recovery memory: {path}")
            metadata = self.library.indexer.get_aep_metadata(job.aep_name)
            current_version = self.library.get_aep_version(job.aep_name)
            if metadata is None or current_version != job.base_version:
                self._transition(job.job_id, "skipped", "Source AEP version is no longer current")
                return
            if (job.trajectory_path not in metadata.trajectory_path or
                    metadata.trajectory_versions.get(job.trajectory_path) != job.base_version):
                self._transition(job.job_id, "skipped", "Trajectory is not registered for the source AEP version")
                return
            # The library rechecks the version at publication, including changes
            # made while the model is generating the replacement.
            published = await self.library.correct_aep(
                metadata, trajectory_path=job.trajectory_path, base_version=job.base_version,
            )
        if published is True:
            self._transition(job.job_id, "succeeded")
        else:
            self._transition(job.job_id, "failed", "Compilation or library publication failed; see library logs")

    def _cancel_pending(self) -> None:
        while self._pending:
            self._transition(self._pending.popleft(), "cancelled", "Compilation cancelled")

    async def close(self, *, drain: bool = True) -> None:
        """Reject new jobs and drain by default, or cancel all unfinished jobs.

        Call after stopping foreground task submission. A draining close can be
        awaited again if its caller is cancelled while waiting.
        """
        if self._loop is not None and self._loop is not asyncio.get_running_loop():
            raise RuntimeError("Compilation manager belongs to a different event loop")
        self._closed = True
        worker = self._worker
        try:
            if worker is not None:
                if drain:
                    if not worker.cancelled():
                        await asyncio.shield(worker)
                else:
                    worker.cancel()
                    await asyncio.gather(worker, return_exceptions=True)
        finally:
            # A task cancelled before its first instruction never enters _work().
            if worker is None or worker.done():
                self._cancel_pending()
                if getattr(self.library, "_compilation_manager", None) is self:
                    self.library._compilation_manager = None

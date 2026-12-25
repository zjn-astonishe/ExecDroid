"""Application-independent task lifecycle; no UI or transport dependencies."""
from __future__ import annotations

import asyncio
import logging
import time
from copy import copy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, TYPE_CHECKING
from uuid import uuid4

from execdroid.agent.retry_agent import RetryUntilSuccessAgent
from execdroid.execution.result import ExecutionResult
from execdroid.generator.compilation_manager import CompilationJob, CompilationManager
from execdroid.interfaces import Explorer, ExplorationResult, Reflector, VerificationResult
from execdroid.utils.logging import log_context, log_runtime_event

if TYPE_CHECKING:
    from execdroid.library.library import AEPLibrary

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RuntimeEvent:
    """Ordered, task-scoped event for application adapters."""
    task_id: str
    sequence: int
    timestamp: float
    component: str
    event: str
    data: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id, "sequence": self.sequence,
            "timestamp": self.timestamp, "component": self.component,
            "event": self.event, "data": dict(self.data),
        }


EventHandler = Callable[[RuntimeEvent], None]


@dataclass
class TaskResult:
    """Final reported task outcome, distinct from the original AEP attempt."""
    task_id: str
    query: str
    success: bool = False
    route: str = "none"  # none, aep, exploration, recovery
    aep_name: str | None = None
    aep_result: ExecutionResult | None = None
    exploration_result: ExplorationResult | None = None
    return_values: Any = None
    message: str | None = None
    error: str | None = None
    trajectory_path: str | None = None  # available for later compilation
    retrieval_token_usage: dict[str, int] = field(default_factory=dict)
    execution_time: float = 0.0
    # None means not checked or verification unavailable.
    verified: bool | None = None
    compilation_job_id: str | None = None
    aep_verification: VerificationResult | None = None
    exploration_verification: VerificationResult | None = None
    aep_version: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id, "query": self.query,
            "success": self.success, "route": self.route,
            "aep_name": self.aep_name, "aep_version": self.aep_version,
            "aep_result": self.aep_result.to_dict() if self.aep_result is not None else None,
            "exploration_result": (
                self.exploration_result.to_dict()
                if self.exploration_result is not None else None
            ),
            "return_values": self.return_values, "message": self.message,
            "error": self.error, "trajectory_path": self.trajectory_path,
            "retrieval_token_usage": dict(self.retrieval_token_usage),
            "execution_time": self.execution_time,
            "verified": self.verified,
            "aep_verification": self.aep_verification.to_dict() if self.aep_verification is not None else None,
            "exploration_verification": (
                self.exploration_verification.to_dict()
                if self.exploration_verification is not None else None
            ),
            "compilation_job_id": self.compilation_job_id,
        }


class ExecDroidRuntime:
    """Coordinate one task at a time per library/device.

    The library owns the execution lock so legacy execute() calls and Runtime
    calls using that same library cannot overlap. Direct low-level execute_aep()
    calls must not be mixed concurrently with this interface.
    """

    def __init__(
        self, library: AEPLibrary, *, explorer: Explorer | None = None,
        on_event: EventHandler | None = None,
        reflector: Reflector | None = None, auto_compile: bool = False,
    ) -> None:
        self.library = library
        self.explorer = explorer if explorer is not None else library.explorer
        self.on_event = on_event
        self.reflector = reflector
        # Opt in for a long-lived application runtime. Legacy library.execute()
        # continues to execute only, without spawning background jobs.
        self.compiler = CompilationManager(library) if auto_compile else None

    async def __aenter__(self) -> ExecDroidRuntime:
        return self

    async def __aexit__(self, exc_type, exc, traceback) -> None:
        await self.close(drain=exc_type is None)

    async def close(self, *, drain: bool = True) -> None:
        """Finish or cancel queued compilation; the library remains caller-owned."""
        if self.compiler is not None:
            await self.compiler.close(drain=drain)

    async def wait_for_compilation(self, job_id: str) -> CompilationJob:
        """Wait for a previously submitted job without changing its task result."""
        if self.compiler is None:
            raise RuntimeError("Automatic compilation is disabled")
        return await self.compiler.wait(job_id)

    def _schedule_compilation(self, result: TaskResult, emit) -> None:
        if (self.compiler is None or not result.success or not result.trajectory_path
                or result.route not in ("exploration", "recovery")
                or (self.reflector is not None and result.verified is not True)):
            return
        if result.route == "recovery" and not result.aep_version:
            emit("compiler", "compilation_skipped", reason="AEP execution version is unavailable")
            return

        def on_change(job: CompilationJob) -> None:
            emit("compiler", f"compilation_{job.status}", **job.to_dict())

        try:
            result.compilation_job_id = self.compiler.submit(result, on_change=on_change)
        except Exception as exc:
            # A completed device task must not become a failure just because the
            # application could not enqueue its background compilation.
            logger.exception("Unable to enqueue compilation")
            emit("compiler", "compilation_enqueue_failed", error=str(exc))

    async def run(
        self, query: str, *, enable_exploration: bool = True,
        gui_agent_only: bool = False,
        task_id: str | None = None, on_event: EventHandler | None = None,
    ) -> TaskResult:
        """Execute, explore on a miss, or recover a failed AEP.

        gui_agent_only bypasses retrieval and starts Explorer directly.

        Event handlers are synchronous and should enqueue events without blocking.
        They are isolated from task execution; cancellation is propagated.
        """
        if not isinstance(query, str) or not query.strip():
            raise ValueError("query must be a non-empty string")
        if task_id is not None and (not isinstance(task_id, str) or not task_id.strip()):
            raise ValueError("task_id must be a non-empty string")
        if gui_agent_only and self.explorer is None:
            raise ValueError("GUI Agent-only execution requires a configured Explorer")
        result = TaskResult(task_id=task_id or uuid4().hex, query=query)
        sequence = 0
        handlers = [handler for handler in (self.on_event, on_event) if handler is not None]
        if len(handlers) == 2 and handlers[0] is handlers[1]:
            handlers.pop()

        def emit(component: str, event: str, **data: Any) -> None:
            nonlocal sequence
            sequence += 1
            item = RuntimeEvent(result.task_id, sequence, time.time(), component, event, data)
            log_runtime_event(item)
            for handler in handlers:
                try:
                    handler(item)
                except Exception:
                    logger.exception("Runtime event handler failed")

        with log_context(task_id=result.task_id):
            async with self.library._execution_lock:
                started = time.monotonic()
                emit("runtime", "task_started")
                try:
                    await self._run_task(result, enable_exploration or gui_agent_only, emit,
                                         gui_agent_only=gui_agent_only)
                except asyncio.CancelledError:
                    emit("runtime", "task_cancelled")
                    raise
                except Exception as exc:
                    logger.exception("Task lifecycle failed")
                    result.error = f"Task lifecycle failed: {exc}"
                    result.success = False
                finally:
                    result.execution_time = time.monotonic() - started
                self._schedule_compilation(result, emit)
                emit("runtime", "task_completed", success=result.success, route=result.route,
                     verified=result.verified, trajectory_available=result.trajectory_path is not None,
                     compilation_job_id=result.compilation_job_id,
                     execution_seconds=result.execution_time,
                     retrieval_total_tokens=result.retrieval_token_usage.get("total_tokens"))
        return result

    async def _run_task(self, result: TaskResult, enable_exploration: bool, emit,
                        *, gui_agent_only: bool = False) -> None:
        library = self.library
        started = time.monotonic()
        # Clear stale telemetry even when the current task misses retrieval.
        library.aep_executor.clear_history()
        if gui_agent_only:
            selected, parameters = None, {}
            emit("runtime", "retrieval_skipped", reason="gui_agent_only")
        else:
            emit("retriever", "retrieval_started")
            try:
                candidates = library.search_aeps(result.query, rerank_top_k=3)
                context = library.build_aep_selector_context(candidates)
                selected, parameters, usage = await library.llm_select_aep_and_params(
                    context=context, candidates=[aep for aep, _ in candidates],
                    query=result.query,
                )
                result.retrieval_token_usage = dict(usage or {})
            except Exception as exc:
                logger.exception("Retrieval failed")
                result.error = f"Retrieval failed: {exc}"
                emit("retriever", "retrieval_failed")
                return

            emit("retriever", "retrieval_completed",
                 matched=selected is not None, aep_name=selected.name if selected else None)
        history = []
        aep_success = False
        verification_unavailable = False
        recovery_result = None
        if selected is None:
            if not gui_agent_only:
                result.error = "No matching AEP found"
        else:
            result.route = "aep"
            result.aep_name = selected.name
            try:
                result.aep_version = library.get_aep_version(selected.name)
            except Exception:
                logger.warning("AEP version unavailable; recovery cannot be automatically compiled")
            emit("executor", "execution_started", aep_name=selected.name)
            try:
                history = await library.execute_aep(selected.name, parameters)
                if not history:
                    raise RuntimeError("AEP executor returned no results")
                result.aep_result = history[-1]
            except Exception as exc:
                logger.exception("AEP execution failed")
                result.aep_result = ExecutionResult(
                    success=False, aep_name=selected.name,
                    error=f"AEP execution failed: {exc}",
                )
                history = [result.aep_result]
            result.success = result.aep_result.success
            result.return_values = result.aep_result.return_values if result.success else None
            result.error = None if result.success else (
                result.aep_result.error or "AEP execution failed"
            )
            emit("executor", "execution_completed", success=result.success,
                 aep_name=selected.name)
            if result.success and self.reflector is not None:
                result.execution_time = time.monotonic() - started
                result.aep_verification = await self._verify(result, emit)
                self._apply_verification(result, result.aep_verification)
                verification_unavailable = result.aep_verification.success is None
            aep_success = result.success
            recovery_result = result.aep_result
            if result.aep_verification is not None and result.aep_verification.success is False:
                # Preserve the original executor result for telemetry. Only recovery
                # sees the independently established goal failure.
                recovery_result = copy(result.aep_result)
                recovery_result.success = False
                recovery_result.error = result.error

        if (not result.success and not verification_unavailable
                and enable_exploration and self.explorer is not None):
            result.route = "recovery" if selected is not None else "exploration"
            # Do not return partial values from a failed AEP as final task data.
            result.return_values = None
            result.verified = None
            emit("explorer", "exploration_started", recovery=selected is not None)
            recovery = None
            try:
                if selected is None:
                    explored = await self.explorer.explore(result.query)
                else:
                    try:
                        code = (library.scripts_path / selected.script_path).read_text(
                            encoding="utf-8"
                        )
                    except (OSError, UnicodeError, TypeError):
                        logger.warning("AEP script unavailable for recovery")
                        code = "AEP script unavailable"
                    recovery = RetryUntilSuccessAgent(
                        result.query, code, parameters, recovery_result,
                        explorer=self.explorer,
                    )
                    capture = getattr(library, "capture_failure_state", None)
                    if capture is not None:
                        try:
                            recovery.failure_observation = await capture()
                        except Exception:
                            logger.warning("Failure UI observation unavailable", exc_info=True)
                    explored = await recovery.run()
                if not isinstance(explored, ExplorationResult):
                    raise TypeError("Explorer must return ExplorationResult")
            except Exception as exc:
                logger.exception("Explorer failed")
                explored = ExplorationResult(False, error=f"Explorer failed: {exc}")
            result.exploration_result = explored
            result.success = explored.success
            result.error = None if explored.success else (explored.error or "Exploration failed")
            if explored.success:
                result.return_values = explored.return_values
                result.message = explored.message
            if result.success and self.reflector is None:
                result.trajectory_path = self._record_trajectory(explored, recovery)
            emit("explorer", "exploration_completed", success=explored.success,
                 recovery=selected is not None,
                 trajectory_available=result.trajectory_path is not None,
                 trajectory_reported=bool(explored.trajectory_path))
            if result.success and self.reflector is not None:
                result.execution_time = time.monotonic() - started
                result.exploration_verification = await self._verify(result, emit)
                self._apply_verification(result, result.exploration_verification)
            # Never publish an unverified trajectory when a Reflector is configured.
            if result.success and self.reflector is not None:
                result.trajectory_path = self._record_trajectory(explored, recovery)

        if selected is not None and not verification_unavailable:
            # Reliability describes the AEP attempt, including any goal verdict,
            # never the Explorer outcome. Unavailable verdicts are not counted.
            try:
                metadata = library.indexer.get_aep_metadata(selected.name)
                if metadata is not None:
                    if aep_success:
                        metadata.update_estimated_duration(sum(r.execution_time for r in history))
                    metadata.update_reliability(
                        aep_success,
                        result.trajectory_path or "",
                        base_version=result.aep_version,
                    )
                    library.indexer.set_aep_metadata(selected.name, metadata)
            except Exception:
                logger.exception("Failed to record AEP execution statistics")

    async def _verify(self, result: TaskResult, emit) -> VerificationResult:
        emit("reflector", "verification_started", route=result.route)
        try:
            verdict = await self.reflector.verify(result.query, result)
            if not isinstance(verdict, VerificationResult) or (
                verdict.success is not None and type(verdict.success) is not bool
            ):
                raise TypeError("Reflector must return VerificationResult with bool or None")
        except Exception as exc:
            logger.exception("Task verification failed")
            verdict = VerificationResult(None, error=f"Task verification unavailable: {exc}")
        emit("reflector", "verification_completed", route=result.route,
             success=verdict.success, error=verdict.error)
        return verdict

    @staticmethod
    def _apply_verification(result: TaskResult, verdict: VerificationResult) -> None:
        result.verified = verdict.success
        if verdict.success is not True:
            result.success = False
            reason = "Task goal verification failed" if verdict.success is False else "Task verification unavailable"
            result.error = f"{reason}: {verdict.error}" if verdict.error else reason
            result.return_values = None
            result.message = None
            result.trajectory_path = None

    @staticmethod
    def _record_trajectory(
        explored: ExplorationResult, recovery: RetryUntilSuccessAgent | None,
    ) -> str | None:
        """Expose a recorded trajectory only if the required source exists.

        This is an availability check, not compilation or goal validation.
        Recovery requires saved context for the existing Corrector.
        """
        if not explored.trajectory_path:
            return None
        try:
            path = Path(explored.trajectory_path)
            if not path.is_dir() or not (path / "trajectory.json").is_file():
                logger.warning("Explorer trajectory is unavailable: %s", path)
                return None
            if recovery is not None:
                recovery.save_memory(str(path))
            return str(path)
        except Exception:
            logger.exception("Unable to record trajectory for later compilation")
            return None

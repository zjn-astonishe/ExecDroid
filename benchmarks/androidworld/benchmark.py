"""Shared serial AndroidWorld benchmark lifecycle for CLI and application adapters.

The caller owns foreground-device reservation. Benchmark evaluation is performed
exactly once after Runtime returns and never participates in Runtime recovery.
"""
from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from uuid import uuid4

from execdroid.runtime import ExecDroidRuntime
from execdroid.utils.logging import log_context
from execdroid.utils.serialization import json_safe

logger = logging.getLogger(__name__)


def summarize_telemetry(cases):
    """Sum executor *records*, not AEP attempts or actual action counts."""
    items = [case["telemetry"] for case in cases if isinstance(case.get("telemetry"), dict)]
    if not items:
        return None
    total = sum(item.get("total_executions", 0) for item in items)
    successes = sum(item.get("successful_executions", 0) for item in items)
    failures = sum(item.get("failed_executions", 0) for item in items)
    seconds = sum(item.get("total_execution_time", 0.0) for item in items)
    by_aep = {}
    for item in items:
        for name, stats in item.get("aep_statistics", {}).items():
            aggregate = by_aep.setdefault(name, {"executions": 0, "successes": 0,
                                                "failures": 0, "avg_time": 0.0})
            count = stats["executions"]
            new_count = aggregate["executions"] + count
            if new_count:
                aggregate["avg_time"] = (
                    aggregate["avg_time"] * aggregate["executions"] + stats["avg_time"] * count
                ) / new_count
            aggregate["executions"] = new_count
            aggregate["successes"] += stats["successes"]
            aggregate["failures"] += stats["failures"]
    return {
        "total_executions": total, "successful_executions": successes,
        "failed_executions": failures, "success_rate": successes / total if total else None,
        "total_execution_time": seconds, "average_execution_time": seconds / total if total else None,
        "aep_statistics": by_aep, "cases_with_telemetry": len(items),
    }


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

    def finish(self):
        self.phase = "finished"
        self.current = None
        self.finished_at = time.time()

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
        tokens = {}
        for case in self.cases:
            for key, value in case.get("retrieval_token_usage", {}).items():
                if type(value) is int and value >= 0:
                    tokens[key] = tokens.get(key, 0) + value
        data["retrieval_token_usage"] = tokens
        data["runtime_seconds"] = sum(
            case["runtime_seconds"] for case in self.cases
            if case.get("runtime_seconds") is not None
        )
        if detail:
            data["cases"] = self.cases
            data["telemetry"] = summarize_telemetry(self.cases)
        return json_safe(data)


class BenchmarkExecutor:
    """Run cases using a shared library and a fresh environment per batch."""

    def __init__(self, runtime, backend):
        self.runtime = runtime
        self.backend = backend

    def _reset_device(self):
        # Only the concrete Android driver exposes this optional lifecycle hook.
        device = getattr(self.runtime.library.aep_executor, "tools_instance", None)
        reset = getattr(device, "reset_connection", None)
        if callable(reset):
            reset()

    def _telemetry(self):
        # Snapshot before the next Runtime.run clears execution_history.
        get_telemetry = getattr(self.runtime.library.aep_executor, "get_telemetry", None)
        if not callable(get_telemetry):
            return None
        try:
            return json_safe(get_telemetry())
        except Exception:
            logger.exception("Unable to collect executor telemetry")
            return None

    async def execute(self, run):
        with log_context(run_id=run.run_id):
            logger.info("Benchmark run started: %d cases", len(run.tasks) * run.repetitions)
            try:
                await self._execute_run(run)
            except asyncio.CancelledError:
                run.status = "cancelled"
                raise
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
            try:
                if session is not None:
                    try:
                        await session.close()
                    except Exception as exc:
                        logger.exception("AndroidWorld cleanup failed")
                        run.error = (run.error + "; " if run.error else "") + f"Environment cleanup failed: {exc}"
                        if run.status != "cancelled":
                            run.status = "failed"
                    finally:
                        # The evaluator may have changed accessibility again.
                        # Ordinary Web tasks must not inherit a stale client.
                        self._reset_device()
            finally:
                # Export even on a partially completed or cancelled run.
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
            "family": metadata.get("family", run.family),
            "complexity": metadata.get("complexity"), "metadata": metadata,
            "evaluation": None, "runtime_success": None, "route": None,
            "aep_name": None, "runtime_seconds": None, "retrieval_token_usage": {},
            "aep_result": None, "telemetry": None,
            "runtime_error": None, "aep_version": None, "aep_attempt_success": None,
            "return_values": None, "message": None,
            "error": None,
        }
        run.current = {"task_name": case["task_name"], "goal": goal,
                       "combination_id": case["combination_id"], "event": "initialize"}
        run.phase = "initialize"
        try:
            logger.info("Initializing benchmark task")
            await session.initialize(task)
            # Portal was just reinstalled/reconfigured. Even a previously
            # connected Web driver must run its lazy connect path again.
            self._reset_device()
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
            case["telemetry"] = self._telemetry()
            if result.aep_result is not None:
                attempt = result.aep_result
                telemetry = case["telemetry"] or {}
                case["aep_result"] = {
                    "success": attempt.success,
                    "aep_name": attempt.aep_name,
                    "successful_actions_count": len(attempt.successful_actions),
                    "failed_actions_count": len(attempt.failed_action),
                    "has_failed_action": bool(attempt.failed_action),
                    # History includes the final result record; its summed
                    # time is the executor's full attempt, not just the final
                    # record and not the retrieval/recovery time.
                    "execution_time": telemetry.get("total_execution_time"),
                    "error": attempt.error,
                    "return_values": attempt.return_values,
                }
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
            except asyncio.CancelledError:
                case["status"] = "cancelled"
                raise
            except Exception as exc:
                case["error"] = f"Task teardown failed: {exc}"
                if case["status"] != "cancelled":
                    case["status"] = "error"
                raise
            finally:
                run.cases.append(json_safe(case))
                run.current = None

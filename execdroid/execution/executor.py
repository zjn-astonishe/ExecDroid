"""
Enhanced aep executor with generator-based action execution.

Supports:
- Generator functions that yield actions step-by-step and receive results
- Dynamic workflows that depend on runtime data
"""

import asyncio
import time
import logging
import importlib.util
import sys
import inspect
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any, Dict, List, Optional

from execdroid.core.aep import AEP
from execdroid.core.condition import ScreenCondition
from execdroid.execution.context import ExecutionContext
from execdroid.execution.result import ExecutionResult
from execdroid.execution.action_executor import ActionExecutor
from execdroid.utils.logging import get_log_context

logger = logging.getLogger("ExecDroid.execution.executor")


class AEPExecutor:
    """
    Executor for generator-based AEPs with context awareness.
    """

    def __init__(
        self,
        device_serial: str = None,
        script_path: Path = None,
        *,
        device=None,
        condition_failure_dir: Path = Path("output/condition_failures"),
    ):
        from execdroid.device import AndroidDevice
        self.script_path = script_path or Path("output/aeps/scripts")
        self.condition_failure_dir = Path(condition_failure_dir)
        self.tools_instance = device if device is not None else AndroidDevice(serial=device_serial)
        self.action_delay = 0.5
        self.action_executor = ActionExecutor(self.tools_instance, action_delay=self.action_delay)
        self.execution_history: List[ExecutionResult] = []

    async def execute(
        self,
        aep: AEP,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> List[ExecutionResult]:
        """Execute an AEP and return action records followed by its final result."""
        start_time = time.monotonic()
        self.execution_history = []
        parameters = {} if parameters is None else parameters
        context = ExecutionContext(executed_aep=aep.name)

        def finish_failure(error: str, condition_failure_path: Optional[str] = None) -> List[ExecutionResult]:
            last = self.execution_history[-1] if self.execution_history else None
            self.execution_history.append(ExecutionResult(
                success=False,
                aep_name=aep.name,
                successful_actions=last.successful_actions if last else [],
                failed_action=last.failed_action if last else [],
                error=error,
                context=context,
                condition_failure_path=condition_failure_path,
                return_values=last.return_values if last else None,
                execution_time=max(0.0, time.monotonic() - start_time -
                                   sum(r.execution_time for r in self.execution_history)),
            ))
            return self.execution_history

        def finish_condition_failure(boundary: str, condition: ScreenCondition,
                                     state: Dict[str, Any], reason: str,
                                     diagnostics: Optional[Dict[str, Any]] = None) -> List[ExecutionResult]:
            error = f"{boundary.capitalize()} check failed: {reason}"
            path = self._save_condition_failure(aep, boundary, condition, state, error, diagnostics)
            return finish_failure(error, condition_failure_path=path)

        validation_result = aep.validate_parameters(parameters)
        if not validation_result["valid"]:
            return finish_failure(
                f"Parameter validation failed: {validation_result.get('errors', [])}"
            )

        try:
            device_state, precondition_result = await self._observe_condition(
                aep.condition.precondition, "Precondition"
            )
        except Exception as exc:
            logger.exception("Failed to capture initial device state")
            return finish_failure(f"Initial state capture failed: {exc}")

        context.device_state = device_state["ui_state"]
        if not precondition_result["success"]:
            return finish_condition_failure(
                "precondition", aep.condition.precondition,
                device_state, precondition_result["error"],
                precondition_result.get("diagnostics"),
            )

        try:
            generator = self._call_aep_script(aep, parameters)
        except Exception as exc:
            logger.exception("Failed to load AEP script")
            return finish_failure(f"Script execution failed: {exc}")

        self.execution_history = await self._execute_generator(
            generator, context, aep.name
        )

        # Never mask a generator failure with a postcondition result.
        if self.execution_history[-1].success and aep.condition.postcondition is not None:
            try:
                device_state, postcondition_result = await self._observe_condition(
                    aep.condition.postcondition, "Postcondition"
                )
            except Exception as exc:
                logger.exception("Failed to capture final device state")
                return finish_failure(f"Final state capture failed: {exc}")

            context.device_state = device_state["ui_state"]
            if not postcondition_result["success"]:
                return finish_condition_failure(
                    "postcondition", aep.condition.postcondition,
                    device_state, postcondition_result["error"],
                    postcondition_result.get("diagnostics"),
                )
            self.execution_history[-1].context = ExecutionContext(
                device_state=context.device_state, executed_aep=aep.name
            )

        # The sum of record durations includes pre/post-verification and script
        # loading without counting action time twice.
        self.execution_history[-1].execution_time += max(
            0.0, time.monotonic() - start_time -
            sum(r.execution_time for r in self.execution_history)
        )
        return self.execution_history

    def _save_condition_failure(
        self, aep: AEP, boundary: str, expected: ScreenCondition,
        observed: Dict[str, Any], error: str,
        diagnostics: Optional[Dict[str, Any]] = None,
    ) -> Optional[str]:
        """Persist the exact failed observation before recovery can change it."""
        temporary_path = None
        try:
            timestamp = datetime.now(timezone.utc)
            try:
                actual_condition = ScreenCondition.from_observation(observed).to_dict()
            except Exception:
                # Retain even malformed observations; they may explain a failure.
                actual_condition = None

            payload = {
                "timestamp": timestamp.isoformat(),
                "aep_name": aep.name,
                "aep_version": getattr(aep, "version", None),
                "condition_type": boundary,
                "error": error,
                "context": get_log_context(),
                "expected_condition": expected.to_dict(),
                "actual_condition": actual_condition,
                "observed_state": observed,
                "matching_diagnostics": diagnostics,
            }
            directory = self.condition_failure_dir.resolve()
            directory.mkdir(parents=True, exist_ok=True, mode=0o700)
            name = re.sub(r"[^a-zA-Z0-9_.-]", "_", aep.name)[:80] or "aep"
            prefix = f"{timestamp:%Y%m%dT%H%M%S_%fZ}_{name}_{boundary}_"
            # A private temporary file and rename avoid partial JSON reports.
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                    prefix=prefix, suffix=".tmp", delete=False) as stream:
                temporary_path = Path(stream.name)
                json.dump(payload, stream, ensure_ascii=False, indent=2, default=str)
                stream.write("\n")
            path = temporary_path.with_suffix(".json")
            temporary_path.replace(path)
            logger.warning("Condition failure snapshot saved: %s", path)
            return str(path)
        except Exception as exc:
            # Diagnostic I/O must never replace the original execution failure.
            logger.warning("Could not save condition failure snapshot: %s", exc)
            return None
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass

    async def _get_condition_state(self) -> Dict[str, Any]:
        """Capture the raw UI tree and its corresponding device metadata."""
        _, _, tree, phone = await self.tools_instance.get_state()
        phone = phone if isinstance(phone, dict) else {}
        return {
            "package_name": phone.get("packageName"),
            # Historical conditions store the display name, not Activity class.
            "activity_name": phone.get("currentApp"),
            "screen_width": self.tools_instance.screen_width,
            "screen_height": self.tools_instance.screen_height,
            "ui_state": tree,
        }

    async def _observe_condition(
        self, condition: Optional[ScreenCondition], phase: str
    ) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """Allow a transitioning screen to settle; never repeat AEP actions.

        Device.get_state already retries capture failures. Only re-observe
        valid snapshots that did not satisfy the condition.
        """
        max_attempts = 3
        for attempt in range(1, max_attempts + 1):
            device_state = await self._get_condition_state()
            result = self._resolve_condition(condition, device_state)
            if result["success"] or attempt == max_attempts:
                return device_state, result
            logger.info("%s not satisfied (%d/%d); observing again",
                        phase, attempt, max_attempts)
            await asyncio.sleep(0.8)

    def _resolve_condition(
        self,
        condition: Optional[ScreenCondition],
        device_state: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Check if a condition is satisfied."""
        if condition is None:
            return {"success": True}
        diagnostics = {}
        try:
            satisfied = condition.check(
                device_state, similarity_computer=self.action_executor.similarity_computer,
                diagnostics=diagnostics,
            )
        except Exception as exc:
            logger.warning("Condition verification failed: %s", exc)
            diagnostics["reason"] = "verification_error"
            return {"success": False, "error": f"Condition verification error: {exc}",
                    "diagnostics": diagnostics}
        if not satisfied:
            return {"success": False, "error": "Screen condition not satisfied",
                    "diagnostics": diagnostics}
        return {"success": True}

    def _call_aep_script(
        self,
        aep: AEP,
        parameters: Dict[str, Any],
    ):
        """
        Load the script and return its instantiated generator.
        """
        func_name = aep.name.replace('-', '_')
        script_path = self.script_path / aep.script_path

        if not script_path.exists():
            raise FileNotFoundError(f"Script not found: {script_path}")

        module_name = f"aep_{aep.name.replace('-', '_')}"
        spec = importlib.util.spec_from_file_location(module_name, script_path)

        if spec is None or spec.loader is None:
            raise ImportError(f"Failed to load module spec from {script_path}")

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

        if not hasattr(module, func_name):
            raise AttributeError(
                f"Function '{func_name}' not found in script {script_path}. "
                f"Available attributes: {dir(module)}"
            )

        aep_function = getattr(module, func_name)
        logger.info("Calling script function: %s (%d parameters)", func_name, len(parameters))
        result = aep_function(**parameters)

        if not inspect.isgenerator(result):
            raise TypeError(
                f"AEP function '{func_name}' must return a generator; "
                f"got {type(result).__name__}"
            )
        return result

    async def _execute_generator(
        self,
        gen,
        context: ExecutionContext,
        aep_name: str,
    ) -> List[ExecutionResult]:
        """Drive the generator with bounded retries for each yielded action.

        Exhausted action failures are sent back to the generator, allowing its
        own search, scroll and recovery logic to continue. The final record
        describes the outcome of the complete generator, not a single action.
        """
        execution_results = []
        successful_actions = []
        failed_actions = []
        result_to_send = None
        cached_a11y_tree = context.device_state
        max_attempts = 2

        def record(success, error, value, started):
            execution_results.append(ExecutionResult(
                success=success,
                aep_name=aep_name,
                successful_actions=successful_actions,
                failed_action=failed_actions,
                error=error,
                context=ExecutionContext(
                    device_state=context.device_state, executed_aep=aep_name
                ),
                return_values=value,
                execution_time=time.monotonic() - started,
            ))

        try:
            while True:
                started = time.monotonic()
                try:
                    action = gen.send(result_to_send)
                except StopIteration as exc:
                    returned = exc.value
                    if returned is None:
                        return_values = {}
                    elif isinstance(returned, dict):
                        return_values = returned.get("return_values", {})
                    else:
                        record(False, "Generator returned an invalid result", None, started)
                        break
                    if not isinstance(return_values, (dict, list, str, int, float)):
                        record(False, "Generator return_values must be a JSON answer", None, started)
                        break
                    error = return_values.get("error") if isinstance(return_values, dict) else None
                    record(not bool(error), str(error) if error else None,
                           return_values, started)
                    break
                except Exception as exc:
                    logger.exception("Generator raised an exception")
                    record(False, f"Generator raised exception: {exc}", None, started)
                    break

                if not isinstance(action, dict):
                    record(False, f"Generator yielded non-dict object: {type(action).__name__}",
                           None, started)
                    break

                logger.debug("Executing action type: %s", action.get("action_type", "unknown"))
                for attempt in range(1, max_attempts + 1):
                    try:
                        success, error, summary, value, refreshed_tree = (
                            await self.action_executor.execute_action(action, cached_a11y_tree)
                        )
                    except Exception as exc:
                        # An unexpected exception may have occurred after a side
                        # effect; do not blindly retry an unknown outcome.
                        logger.exception("Action executor raised an exception")
                        success, error, summary, value, refreshed_tree = (
                            False, f"Action execution exception: {exc}", "", None, None
                        )
                        break

                    # A failed observation can also refresh the UI tree.
                    if refreshed_tree is not None:
                        cached_a11y_tree = refreshed_tree
                        context.device_state = refreshed_tree
                    if success:
                        break
                    logger.warning("Action failed (attempt %d/%d): %s",
                                   attempt, max_attempts, error)

                if success:
                    successful_actions.append(action)
                else:
                    failed_actions.append(action)
                    error = error or "Action failed"

                result_to_send = {
                    "success": success,
                    "error": error,
                    "summary": summary,
                    "value": value,
                }
                record(success, error, value, started)
        finally:
            # Also release a suspended generator if execution is cancelled or
            # it yields an invalid action. Cleanup must not mask the outcome.
            try:
                gen.close()
            except Exception:
                logger.exception("Failed to close AEP generator")

        return execution_results

    def get_telemetry(self) -> Dict[str, Any]:
        """Get execution statistics and telemetry."""
        if not self.execution_history:
            return {"total_executions": 0}
        
        total = len(self.execution_history)
        successful = sum(1 for r in self.execution_history if r.success)
        failed = total - successful
        total_time = sum(r.execution_time for r in self.execution_history)
        avg_time = total_time / total if total > 0 else 0
        
        aep_stats = {}
        for result in self.execution_history:
            name = result.aep_name
            if name not in aep_stats:
                aep_stats[name] = {"executions": 0, "successes": 0, "failures": 0, "avg_time": 0}
            aep_stats[name]["executions"] += 1
            if result.success:
                aep_stats[name]["successes"] += 1
            else:
                aep_stats[name]["failures"] += 1
            aep_stats[name]["avg_time"] = (
                aep_stats[name].get("avg_time", 0) * (aep_stats[name]["executions"] - 1)
                + result.execution_time
            ) / aep_stats[name]["executions"]
        
        return {
            "total_executions": total,
            "successful_executions": successful,
            "failed_executions": failed,
            "success_rate": successful / total if total > 0 else 0,
            "total_execution_time": total_time,
            "average_execution_time": avg_time,
            "aep_statistics": aep_stats,
        }

    def clear_history(self) -> None:
        """Clear execution history."""
        self.execution_history = []
        logger.info("Execution history cleared")

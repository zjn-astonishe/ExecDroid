"""
Enhanced aep executor with generator-based action execution.

Supports:
- Static action lists (backward compatibility)
- Generator functions that yield actions step-by-step and receive results
- Dynamic workflows that depend on runtime data
"""

import time
import logging
import importlib.util
import sys
import inspect
from pathlib import Path
from typing import Any, Dict, List, Optional

from execdroid.core.aep import AEP
from execdroid.core.condition import ScreenCondition
from execdroid.execution.context import ExecutionContext
from execdroid.execution.result import ExecutionResult
from execdroid.execution.action_executor import ActionExecutor

logger = logging.getLogger("ExecDroid.execution.executor")


class AEPExecutor:
    """
    Enhanced executor for aeps with context awareness and generator support.
    """

    def __init__(
        self,
        device_serial: str = None,
        script_path: Path = None,
        *,
        device=None,
    ):
        from execdroid.device import AndroidDevice
        self.script_path = script_path or Path("output/aeps/scripts")
        self.tools_instance = device if device is not None else AndroidDevice(serial=device_serial)
        self.action_delay = 0.5
        self.action_executor = ActionExecutor(self.tools_instance, action_delay=self.action_delay)
        self.execution_history: List[ExecutionResult] = []

    async def execute(
        self,
        aep: AEP,
        parameters: Optional[Dict[str, Any]] = None,
    ) -> List[ExecutionResult]:
        """
        Execute a aep with enhanced error handling and context awareness.

        Args:
            aep: AEP to execute
            parameters: Dictionary of parameter values to use

        Returns:
            execution_history with detailed status and telemetry
        """
        start_time = time.time()
        parameters = parameters or {}

        # Get and format device state
        device_state = await self._get_condition_state()
        context = ExecutionContext(
            device_state=device_state["ui_state"],
            executed_aep=aep.name,
        )

        # Step 1: Resolve preconditions
        precondition_result = self._resolve_condition(
            aep.condition.precondition, device_state
        )
        if not precondition_result["success"]:
            self.execution_history.append(ExecutionResult(
                success=False,
                aep_name=aep.name,
                error=f"Precondition check failed: {precondition_result['error']}",
                context=context,
                execution_time=time.time() - start_time,
            ))
            return self.execution_history

        # Step 2: Validate parameters
        validation_result = aep.validate_parameters(parameters)
        if not validation_result["valid"]:
            self.execution_history.append(ExecutionResult(
                success=False,
                aep_name=aep.name,
                error=f"Parameter validation failed: {validation_result.get('errors', [])}",
                context=context,
                execution_time=time.time() - start_time,
            ))
            return self.execution_history

        # Step 3: Call the generated script to get the action generator (or list)
        try:
            actions_or_generator = self._call_aep_script(aep, parameters)
        except Exception as e:
            self.execution_history.append(ExecutionResult(
                success=False,
                aep_name=aep.name,
                error=f"Script execution failed: {str(e)}",
                context=context,
                execution_time=time.time() - start_time,
            )) 
            return self.execution_history

        # Step 4: Execute actions (generator or list)
        if inspect.isgenerator(actions_or_generator):
            logger.info(f"🚀 Executing aep '{aep.name}' as dynamic generator")
            self.execution_history = await self._execute_generator(
                actions_or_generator, context, aep.name
            )
        else:
            self.execution_history.append(ExecutionResult(
                success=False,
                aep_name=aep.name,
                error=f"Script execution failed: Expected a generator but got {type(actions_or_generator).__name__}",
                context=context,
                execution_time=time.time() - start_time,
            )) 
            return self.execution_history

        # Preserve action/script failures; verify the final state only after
        # successful execution. An unspecified postcondition needs no check.
        if not self.execution_history or not self.execution_history[-1].success:
            return self.execution_history
        if aep.condition.postcondition is None:
            return self.execution_history

        # Step 5: Check postconditions
        device_state = await self._get_condition_state()
        post_condition_result = self._resolve_condition(
            aep.condition.postcondition, device_state
        )
        if not post_condition_result["success"]:
            
            execution_result = ExecutionResult(
                success=False,
                aep_name=aep.name,
                successful_actions=self.execution_history[-1].successful_actions,
                failed_action=self.execution_history[-1].failed_action,
                error=f"Postcondition check failed: {post_condition_result['error']}",
                context=ExecutionContext(device_state=device_state["ui_state"], executed_aep=aep.name),
                return_values=self.execution_history[-1].return_values if self.execution_history else None,
                execution_time=time.time() - start_time,
            )
            self.execution_history.append(execution_result)

        return self.execution_history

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

    def _resolve_condition(
        self,
        condition: ScreenCondition,
        device_state: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Check if a condition is satisfied."""
        if condition is None:
            return {"success": True}
        try:
            satisfied = condition.check(
                device_state, similarity_computer=self.action_executor.similarity_computer
            )
        except Exception as exc:
            logger.warning("Condition verification failed: %s", exc)
            return {"success": False, "error": f"Condition verification error: {exc}"}
        if not satisfied:
            return {"success": False, "error": "Screen condition not satisfied"}
        return {"success": True}

    def _call_aep_script(
        self,
        aep: AEP,
        parameters: Dict[str, Any],
    ):
        """
        Call the generated script function and return a generator, list of actions, or dict wrapper.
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
        logger.info(f"Calling script function: {func_name} with parameters: {parameters}")
        result = aep_function(**parameters)

        # Handle different return types
        if inspect.isgenerator(result):
            # Modern generator-based script
            return result
        elif isinstance(result, dict):
            # Legacy script returning {"actions": [...], "return_values": {...}}
            actions = result.get("actions", [])
            if not isinstance(actions, list):
                raise TypeError("Expected 'actions' to be a list")
            return actions
        elif isinstance(result, list):
            # Legacy direct action list
            return result
        else:
            raise TypeError(
                f"Unexpected return type from script function '{func_name}': {type(result).__name__}"
            )

    async def _execute_generator(
        self,
        gen,
        context: ExecutionContext,
        aep_name: str,
    ) -> List[ExecutionResult]:
        """
        Drive a generator: send back the result of each action and collect return values.
        """
        execution_results = []
        actions = []
        return_values = None
        failed = False
        error_msg = None
        consecutive_errors = 0
        MAX_CONSECUTIVE_ERRORS = 2

        result_to_send = None
        cached_a11y_tree = context.device_state

        while True:
            start_time = time.time()
            if consecutive_errors > MAX_CONSECUTIVE_ERRORS:
                logger.error(f"❌ The maximum consecutive error count ({MAX_CONSECUTIVE_ERRORS}) has been reached twice in a row. Stopping execution.")
                break
            try:
                action = gen.send(result_to_send)
                logger.info(f"🚀 Executing action: {action}")
            except StopIteration as e:
                return_values = e.value.get("return_values", {}) if isinstance(e.value, dict) else {}
                error_msg = return_values.get("error") if isinstance(return_values, dict) else None
                if error_msg or not execution_results[-1].success:
                    failed = True
                    execution_results.append(ExecutionResult(
                        success=not failed,
                        aep_name=aep_name,
                        successful_actions=execution_results[-1].successful_actions,
                        failed_action=[action],
                        error=error_msg if failed else None,
                        context=context,
                        return_values=return_values,
                        execution_time=time.time() - start_time,
                    ))
                else:
                    failed = False
                    actions.append(action)
                    execution_results.append(ExecutionResult(
                        success=not failed,
                        aep_name=aep_name,
                        successful_actions=actions,
                        failed_action=[],
                        error=None,
                        context=context,
                        return_values=return_values,
                        execution_time=time.time() - start_time,
                    ))
                break
            except Exception as e:
                error_msg = f"Generator raised exception: {str(e)}"
                logger.error(error_msg)
                failed = True
                execution_results.append(ExecutionResult(
                    success=not failed,
                    aep_name=aep_name,
                    successful_actions=actions,
                    failed_action=[action],
                    error=error_msg,
                    return_values=return_values,
                    context=context,
                    execution_time=time.time() - start_time,
                ))
                break

            if not isinstance(action, dict):
                error_msg = f"Generator yielded non-dict object: {type(action).__name__}"
                logger.error(error_msg)
                failed = True
                execution_results.append(ExecutionResult(
                    success=not failed,
                    aep_name=aep_name,
                    successful_actions=actions,
                    failed_action=[action],
                    error=error_msg,
                    return_values=return_values,
                    context=context,
                    execution_time=time.time() - start_time,
                ))
                break

            actions.append(action)
            logger.debug(f"Executing dynamic action: {action}")

            success = False

            while not success:
                success, error, summary, value, refreshed_tree = await self.action_executor.execute_action(
                    action, cached_a11y_tree
                )

                result = {
                    "success": success,
                    "error": error,
                    "summary": summary,
                    "value": value
                }

                if success:
                    consecutive_errors = 0
                    if refreshed_tree is not None:
                        cached_a11y_tree = refreshed_tree
                        context.device_state = cached_a11y_tree
                    if execution_results != []:
                        if execution_results[-1].successful_actions is not None:
                            successful_actions = execution_results[-1].successful_actions.copy()
                            successful_actions.append(action)
                        else:
                            successful_actions = [action]
                    else:
                        successful_actions = [action]
                    execution_results.append(ExecutionResult(
                        success=success,
                        aep_name=aep_name,
                        successful_actions=successful_actions,
                        failed_action=[],
                        error=error,
                        context=context,
                        return_values=value,
                        execution_time=time.time() - start_time,
                    ))
                    # logger.info(f"execution_results: {execution_results[-1].successful_actions} {execution_results[-1].failed_action}")
                else:
                    consecutive_errors += 1
                    logger.warning(f"Dynamic action {action} failed: {error} (consecutive errors: {consecutive_errors}/{MAX_CONSECUTIVE_ERRORS * 2})")

                    if consecutive_errors >= MAX_CONSECUTIVE_ERRORS:
                        error_msg = f"Execution stopped after {MAX_CONSECUTIVE_ERRORS} consecutive errors. Last error: {error}"
                        logger.error(error_msg)
                        failed = True
                        if refreshed_tree is not None:
                            cached_a11y_tree = refreshed_tree
                            context.device_state = cached_a11y_tree

                        # logger.info(f"execution_results: {execution_results[-1].successful_actions} {execution_results[-1].failed_action}")
                        failed_actions = execution_results[-1].failed_action + [action] if execution_results[-1].failed_action is not None else [action]
                        logger.info(f"Failed action: {failed_actions}")
                        execution_results.append(ExecutionResult(
                            success=not failed,
                            aep_name=aep_name,
                            successful_actions=execution_results[-1].successful_actions,
                            failed_action=failed_actions,
                            error=error_msg,
                            context=context,
                            return_values=value,
                            execution_time=time.time() - start_time,
                        ))
                        # logger.info(f"Successful actions: {execution_results[-1].successful_actions}")
                        # logger.info(f"Failed actions: {execution_results[-1].failed_action}")
                        break
                
            result_to_send = result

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
        self.execution_history.clear()
        logger.info("Execution history cleared")

"""Adapt an already initialized AndroidWorld task to the core Reflector."""
from __future__ import annotations

from typing import Any

from execdroid.interfaces import VerificationResult
from execdroid.runtime import TaskResult


class AndroidWorldReflector:
    def __init__(self, evaluator: Any, task_instance: Any, metadata: dict[str, Any]):
        self.evaluator = evaluator
        self.task_instance = task_instance
        self.metadata = dict(metadata)

    async def verify(self, query: str, result: TaskResult) -> VerificationResult:
        return self.verify_sync(query, result)

    def verify_sync(self, query: str, result: TaskResult) -> VerificationResult:
        # The existing evaluator is synchronous. Keep it in the device's serialized
        # execution path; do not reset the task or run a detached device operation.
        actions = []
        if result.route == "aep" and result.aep_result is not None:
            actions = result.aep_result.successful_actions + result.aep_result.failed_action
        agent_result = {
            "finished": result.success,
            "success": result.success,
            "actions": actions,
            "execution_time": result.execution_time,
            "result_message": (result.return_values if result.route == "aep"
                               and result.return_values is not None
                               else result.message or result.return_values),
            "result": result.return_values,
        }
        env = self.evaluator.env
        # The evaluator injects answers into an empty interaction cache. Restore
        # that temporary injection so a recovery verdict cannot reuse a stale answer.
        had_cache = env is not None and hasattr(env, "interaction_cache")
        previous_cache = env.interaction_cache if had_cache else None
        try:
            evaluation = self.evaluator.evaluate_task(
                self.task_instance, agent_result, self.metadata,
            )
        finally:
            if had_cache and not previous_cache:
                env.interaction_cache = previous_cache
        if evaluation.get("error"):
            return VerificationResult(None, error=str(evaluation["error"]), details=evaluation)
        success = evaluation.get("success")
        if type(success) is not bool:
            return VerificationResult(None, error="Invalid AndroidWorld evaluation result", details=evaluation)
        return VerificationResult(success, details=evaluation)

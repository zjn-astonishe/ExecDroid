"""
Execution result structures.

This module defines the result objects returned from aep execution,
containing detailed information about success, failures, and telemetry.
"""

from typing import Any, Dict, List, Optional
from execdroid.execution.context import ExecutionContext

class ExecutionResult:
    """Structured result from aep execution."""

    def __init__(
        self,
        success: bool,
        aep_name: str,
        successful_actions: Optional[List[Dict[str, Any]]] = None,
        failed_action: Optional[List[Dict[str, Any]]] = None,
        error: Optional[str] = None,
        context: Optional[ExecutionContext] = None,
        return_values: Any = None,
        execution_time: float = 0.0,
        condition_failure_path: Optional[str] = None,
    ):
        self.success = success
        self.aep_name = aep_name
        self.successful_actions = list(successful_actions) if successful_actions is not None else []
        self.failed_action = list(failed_action) if failed_action is not None else []
        self.execution_time = execution_time
        self.error = error
        self.context = context
        self.return_values = return_values
        self.condition_failure_path = condition_failure_path

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary representation."""
        return {
            "success": self.success,
            "aep_name": self.aep_name,
            "successful_actions": self.successful_actions,
            "failed_action": self.failed_action,
            "execution_time": self.execution_time,
            "error": self.error,
            "context": self.context.to_dict() if self.context else None,
            "return_values": self.return_values,
            "condition_failure_path": self.condition_failure_path,
        }

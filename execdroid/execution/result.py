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
        successful_actions: List[Dict[str, Any]] = None,
        failed_action: List[Dict[str, Any]] = [],
        error: Optional[str] = None,
        context: Optional[ExecutionContext] = None,
        return_values: Optional[Dict[str, Any]] = None,
        execution_time: float = 0.0,
    ):
        self.success = success
        self.aep_name = aep_name
        self.successful_actions = successful_actions
        self.failed_action = failed_action
        self.execution_time = execution_time
        self.error = error
        self.context = context
        self.return_values = return_values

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
        }

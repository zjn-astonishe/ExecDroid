"""
Execution context for aep execution.

This module defines the context information available during aep execution,
including device state and execution history.
"""

from dataclasses import dataclass, field
from typing import Any, Dict


@dataclass
class ExecutionContext:
    """Context information available during aep execution."""
    device_state: Dict[str, Any] = field(default_factory=dict)
    executed_aep: str = ""

    def get_state(self) -> Any:
        """Get the current device state."""
        return self.device_state

    def get_executed_aep(self) -> Any:
        """Get the name of the executed aep."""
        return self.executed_aep

    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary representation."""
        return {
            "device_state": self.device_state,
            "executed_aep": self.executed_aep,
        }
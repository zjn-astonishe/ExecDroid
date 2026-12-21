"""External exploration interface. The producer must emit compatible trajectory files."""
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol


@dataclass
class ExplorationResult:
    success: bool
    trajectory_path: str | Path | None = None
    error: str | None = None
    return_values: dict[str, Any] | None = None
    message: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "success": self.success,
            "trajectory_path": str(self.trajectory_path) if self.trajectory_path else None,
            "error": self.error,
            "return_values": self.return_values,
            "message": self.message,
        }


class Explorer(Protocol):
    async def explore(self, query: str, context: str | None = None) -> ExplorationResult:
        """Explore the current device and return the recorded trajectory path.

        For background compilation, the returned directory must be unique to
        this execution, finalized before return, and retained unchanged until
        compilation completes (Runtime may add recovery memory.json).
        """
        ...

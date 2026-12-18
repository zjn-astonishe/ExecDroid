"""Optional independent task-goal verification interface."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol, TYPE_CHECKING

if TYPE_CHECKING:
    from execdroid.runtime import TaskResult


@dataclass
class VerificationResult:
    """True/False is a goal verdict; None means verification unavailable."""
    success: bool | None
    error: str | None = None
    details: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"success": self.success, "error": self.error, "details": self.details}


class Reflector(Protocol):
    async def verify(self, query: str, result: TaskResult) -> VerificationResult:
        """Inspect the current task outcome without resetting device state."""
        ...

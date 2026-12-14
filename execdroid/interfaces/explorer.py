"""External exploration interface. The producer must emit compatible trajectory files."""
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass
class ExplorationResult:
    success: bool
    trajectory_path: str | Path | None = None
    error: str | None = None


class Explorer(Protocol):
    async def explore(self, query: str, context: str | None = None) -> ExplorationResult:
        """Explore the current device and return the recorded trajectory path."""
        ...

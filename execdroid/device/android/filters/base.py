# Adapted from the DroidRun device implementation in the original ExecDroid research archive.
# Upstream MIT copyright and permission notice: see the project README.
"""Base interface for accessibility tree filters."""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class TreeFilter(ABC):
    """Interface for filtering accessibility trees."""

    @abstractmethod
    def filter(
        self, a11y_tree: Dict[str, Any], device_context: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Filter tree and return filtered tree with hierarchy preserved."""
        pass

    @abstractmethod
    def get_name(self) -> str:
        """Return filter name."""
        pass

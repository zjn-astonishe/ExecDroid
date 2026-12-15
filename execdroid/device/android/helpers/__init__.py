# Adapted from the DroidRun device implementation in the original ExecDroid research archive.
# Upstream MIT copyright and permission notice: see the project README.
"""Helper utilities for tools."""

from .geometry import find_clear_point, rects_overlap
from .coordinate import (
    NORMALIZED_MAX,
    to_absolute,
    to_normalized,
    bounds_to_normalized,
)

__all__ = [
    "find_clear_point",
    "rects_overlap",
    "NORMALIZED_MAX",
    "to_absolute",
    "to_normalized",
    "bounds_to_normalized",
]

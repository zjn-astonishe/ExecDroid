# Adapted from the DroidRun device implementation in the original ExecDroid research archive.
# Upstream MIT license: see LICENSE-DroidRun in this directory or its parent.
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

"""
Trajectory data processing and analysis.

This package contains tools for:
- Loading trajectory data from recorded sessions
- Analyzing UI states and action sequences
"""

from execdroid.trajectory.loader import TrajectoryLoader
from execdroid.trajectory.actions import Action

__all__ = [
    "TrajectoryLoader",
    "Action",
]

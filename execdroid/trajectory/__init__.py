"""
Trajectory data processing and analysis.

This package contains tools for:
- Loading trajectory data from recorded sessions
- Analyzing UI states and action sequences
- Merging similar actions to create higher-level workflows
- Computing screen similarity metrics
"""

from execdroid.trajectory.loader import TrajectoryLoader
from execdroid.trajectory.actions import Action, SubGoal
from execdroid.trajectory.merger import TrajectoryMerger

__all__ = [
    "TrajectoryLoader",
    "Action",
    "SubGoal",
    "TrajectoryMerger",
]

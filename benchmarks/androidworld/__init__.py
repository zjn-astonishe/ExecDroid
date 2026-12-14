"""Optional AndroidWorld benchmark adapter."""

from .task_loader import AndroidWorldTaskLoader
from .evaluator import AndroidWorldEvaluator
from .result_reporter import AndroidWorldResultReporter

__all__ = [
    'AndroidWorldTaskLoader',
    'AndroidWorldTestRunner', 
    'AndroidWorldEvaluator',
    'AndroidWorldResultReporter'
]


def __getattr__(name):
    if name == "AndroidWorldTestRunner":
        from .baselines.droidrun.runner import AndroidWorldTestRunner
        return AndroidWorldTestRunner
    raise AttributeError(name)

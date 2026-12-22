"""Optional AndroidWorld benchmark adapter (lazy external dependencies)."""

__all__ = [
    "AndroidWorldTaskLoader",
    "AndroidWorldTestRunner",
    "AndroidWorldEvaluator",
    "AndroidWorldResultReporter",
]


def __getattr__(name):
    if name == "AndroidWorldTaskLoader":
        from .task_loader import AndroidWorldTaskLoader
        return AndroidWorldTaskLoader
    if name == "AndroidWorldEvaluator":
        from .evaluator import AndroidWorldEvaluator
        return AndroidWorldEvaluator
    if name == "AndroidWorldResultReporter":
        from .result_reporter import AndroidWorldResultReporter
        return AndroidWorldResultReporter
    if name == "AndroidWorldTestRunner":
        from .baselines.droidrun.runner import AndroidWorldTestRunner
        return AndroidWorldTestRunner
    raise AttributeError(name)

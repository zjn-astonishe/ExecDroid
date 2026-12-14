# Explorer interface

```python
from execdroid.interfaces import ExplorationResult

class CustomExplorer:
    async def explore(self, query: str, context: str | None = None) -> ExplorationResult:
        # Implement task execution on the same device; write a compatible trajectory.
        # Return success and the directory containing the recorded files.
        raise NotImplementedError
```

`query` is the task description. `context` is optional recovery context containing
the prior AEP, its parameters, successful actions and failure details. The result
contains `success`, `trajectory_path` (string or Path, optional) and `error`.
For successful recovery, supply a real trajectory directory so ExecDroid can
save `memory.json`. Core code does not import or initialize any concrete Explorer.

Existing compiler input is unchanged: consult `execdroid/trajectory/loader.py`
for `trajectory.json`, `macro.json`, UI-state and screenshot layout, event names,
and the optional recovery memory. This refactor does not redesign the format.

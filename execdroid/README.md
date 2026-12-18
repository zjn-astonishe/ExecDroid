# ExecDroid core

The core implements Agentic Execution Programs (AEPs): parameterized executable task abstractions with state constraints and structured control flow. See the [root README](../README.md) for installation, model resources and runnable examples.

| Module | Responsibility |
| --- | --- |
| `runtime.py` | Task lifecycle, outcomes and application events |
| `core/` | AEP representation, parameters and conditions |
| `trajectory/` | Load recorded action examples and boundary observations |
| `generator/` | Generate unified AEP metadata and executable scripts |
| `corrector/` | Refine AEP metadata and scripts |
| `library/` | Index, retrieve, instantiate and manage AEPs |
| `execution/` | State-aware execution and execution results |
| `analysis/` | UI-state similarity |
| `agent/` | Recovery context and supporting agents |
| `device/android/` | Independent Android device backend |
| `device/ios/` | Reserved; not implemented |
| `interfaces/` | External Explorer protocol |
| `utils/` | Embeddings, keyword extraction and OCR |

Core code does not import DroidRun or AndroidWorld. External integrations and benchmark-specific evaluation live outside the core. Public entry points include `AEPLibrary`, `AEPExecutor`, `AEPGenerator` and the `Explorer` protocol. The release contains one type of executable AEP. Metadata generation produces the function specification, tags and high-level plan in one call. Plans are compilation hints, not separately indexed objects. Documents reside in `output/aeps/documents/<name>/`, scripts in `output/aeps/scripts/<name>/`, and the index in `output/aeps/library/metadata.json`. Use `get_aep(name)` and `get_all_aeps()` without a level argument.

### Compilation inputs

The loader reads recorded actions directly in chronological order. The explorer's recorded context text is only a description; it is not a separate execution unit. No LLM-based trajectory grouping is performed. Application information and boundary conditions are extracted separately from recorded observations. When no confirmed final observation is available, the postcondition is left unspecified. Metadata generation uses one LLM request for the specification, tags and high-level plan; program synthesis uses a separate request. These counts describe the normal successful compilation path, excluding exploration, retries and later correction.

### Execution contract

An AEP script must expose a Python generator function named after the AEP (with hyphens converted to underscores). It yields action dictionaries, receives execution results through `send()`, and may return a dictionary containing `return_values`. Static action lists and non-generator wrappers are not supported. AndroidWorld and the optional DroidRun baseline remain available outside the core.

### State conditions

Each AEP stores its precondition and postcondition in the accompanying `condition.json`. The persisted UI element fields are `resource_id`, `class_name`, `content`, `bounds` and `state`. The loader converts raw accessibility observations into this format without an LLM. During execution, defined conditions are checked against the current application and UI state using the existing screen similarity computer (default threshold: 0.7). A failed check produces an execution failure; there is no alternate verification mode. An explicitly unspecified condition (`null`) is skipped. A missing condition file is logged, while malformed condition data fails to load. Correction preserves the original precondition and only updates the postcondition from a usable final observation of a trajectory reporting successful completion.

Historical reference screens may be sensitive to different task parameters, launchers and layouts. State matching does not replace the benchmark's task outcome evaluator.

### Application runtime

Construct an `AEPLibrary` as usual, optionally with an `Explorer`, then reuse
one runtime per library/device:

```python
from execdroid import ExecDroidRuntime

runtime = ExecDroidRuntime(library, on_event=lambda event: print(event.to_dict()))
result = await runtime.run("Create a calendar event tomorrow at 3 PM")
print(result.success, result.return_values, result.message)
```

`run()` returns a `TaskResult` describing the final reported outcome and the
original AEP and Explorer results separately. `route` distinguishes an AEP
attempt, exploration on a miss, and recovery of an AEP failure. A successful
Explorer outcome does not count as a successful AEP execution.
`retrieval_token_usage` accounts for selection/instantiation only.
`verified=None` means no independent task-level verification has been performed.
`trajectory_path` identifies a recorded trajectory available for future
compilation (recovery requires saved `memory.json`); this is not a guarantee
that compilation or task verification succeeds. No automatic compilation is
started in this version.

Callbacks receive ordered `RuntimeEvent` objects with task ID, sequence,
timestamp, component, event name, and small event data. The callback must be
synchronous and non-blocking (e.g., enqueue for an application event stream).
Callback failures are logged without failing the task. Cancellation propagates
to the caller. Task IDs can be supplied by an application adapter.
Tasks using the same library are serialized; do not concurrently call the
low-level `execute_aep()` or mutate that library during execution. Separate
libraries sharing one physical device require external serialization.

`AEPLibrary.execute(query, enable_error_correction=...)` remains a compatibility
wrapper returning the original AEP-only `(result, token_cost, elapsed)` tuple.
Use `enable_exploration=False` on `run()` to disable both exploration on a miss
and recovery. Existing AndroidWorld and DroidRun benchmark entry points are
unchanged. The Runtime has no HTTP or UI dependencies; these belong in a
separate application layer.

### Optional task-goal verification

`ExecDroidRuntime(library, reflector=...)` accepts a `Reflector` implementing
`async verify(query, result) -> VerificationResult`. The Runtime checks reported
successful AEP and Explorer outcomes while holding the device execution lock.
A negative AEP verdict triggers the normal Explorer recovery path (if enabled).
A negative Explorer verdict ends the task without publishing a compilation
trajectory. A verifier error or unavailable verdict stops the task without
retrying device actions blindly. The raw executor/Explorer outcomes are retained
in `TaskResult`; `verified` is True, False, or None (not checked/unavailable).
`aep_verification` and `exploration_verification` retain individual verdicts.
Without a Reflector, existing behavior is unchanged. The Runtime emits
`verification_started` and `verification_completed` events for applications.
The final `task_completed` event reports verification and trajectory availability.

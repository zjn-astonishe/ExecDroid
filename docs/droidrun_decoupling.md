> Historical record of the previous decoupling snapshot. See [repository layout](repository_layout.md) for current paths.

# DroidRun decoupling — development snapshot

## Scope

Based on `11160_ExecDroid_A_State_Aware__Code And Data Supplement(1).zip`.
This is an integration/refactoring snapshot, not a validated release or a
replacement for the original paper experiment artifact.

- `execdroid/device/` extracts the original device implementation and removes
  agent-only event, workflow, memory and credential dependencies. It retains
  the original `all_windows_state_simple` state processing, filter/formatter,
  element indexing, Portal protocol, coordinate conversions and timing defaults.
- The device implementation uses `async-adbutils` and `httpx` rather than the
  full DroidRun package. The `open_app` action uses the original app-name map
  and skips the former LLM workflow (which the original executor did not use).
- Both normal and ablation executors accept an optional device instance; their
  default backend is `AndroidDevice`.
- `execdroid/interfaces/explorer.py` defines the Explorer contract. The concrete
  DroidRun adapter and baseline code are isolated under `integrations/droidrun/`.
- `AEPLibrary` accepts an optional Explorer. Recovery is skipped if none is
  configured. The original AEP-only result semantics and recovery-recording
  logic are kept; automatic compilation/update orchestration is not implemented
  by this change. A successful recovery does not turn an AEP failure into a
  successful AEP-only result.
- `evaluator` no longer eagerly imports the DroidRun baseline. The previous
  `main.py` and time-analysis entry points are compatibility wrappers.
- AndroidWorld is an external checkout selected via `ANDROID_WORLD_PATH`.
  The original customized upstream directory is not in this snapshot; existing
  evaluator/runner code is retained, not redesigned. Validate the upstream
  revision and any controller/SQLite patches before reporting benchmark results.
- `execdroid_tester.py` uses local Portal setup, supports optional `--explorer
  droidrun`, and unpacks the batch execution tuple correctly. Batch mode defaults
  to reuse-only rather than implicitly creating a DroidRun agent. It expects an
  already prepared Portal. Portal setup uses the included local APK only and
  does not uninstall the installed package or automatically download an update.
- The original AEP library, task list, and both APKs are unchanged. The README and
  requirements are updated; a stale temporary endpoint is removed from config.
  No root project license is selected. The extracted upstream MIT notice is
  included, but full publication/license/credential review remains outstanding.

## Validation performed

- Python syntax compilation passed for core, integrations, evaluator, examples,
  test files and legacy entry points.
- Static AST audit: no DroidRun, AndroidWorld, LlamaIndex or Workflows imports
  in `execdroid/`; direct DroidRun imports are isolated to the optional integration.
- AST comparison: `get_state` and all copied filter/formatter/helper modules
  have the same AST as the original customized implementation.
- Byte comparison: 342 files under `output/aeps/` (including 84 Python scripts),
  `tasks.json`, `portal.apk` and `accessibility_forwarder.apk` match the input.
- Seven offline unit tests passed: import boundary, executor injection,
  multi-window state/index/bounds handling, seven primitive GUI actions and
  screenshot, local Portal setup with mocked ADB, recovery context/memory,
  and library routing with or without an Explorer.
- In the validation sandbox, `openai`, `sentence_transformers` and
  `async_adbutils` were missing and substituted with minimal test-only stubs;
  real model initialization was mocked. A meta-path import blocker rejected
  DroidRun, AndroidWorld, LlamaIndex and Workflows imports. The core import
  and unit tests passed under these conditions. These are not full dependency
  installation or real-device tests. The stubs are not shipped as runtime code.

## Required next checks on the research machine

1. Install requirements in a clean Python 3.12 environment without DroidRun.
2. Download the README model resources and verify a real `import execdroid`.
3. Prepare the existing customized Portal and validate UI state, screenshots,
   text entry, actions and app launch against the original backend.
4. Execute representative precompiled AEPs with branching and loops; compare
   success and latency under the same emulator/device and model settings.
5. Validate the optional customized Explorer, trajectory compatibility, and
   the externally cloned AndroidWorld including any necessary local patches.
6. Complete the existing correctness/continuous-evolution review separately.

No emulator, physical Android device, external LLM service, or full benchmark
was run in this validation environment. Do not use this snapshot's results as
reproduced paper performance metrics.

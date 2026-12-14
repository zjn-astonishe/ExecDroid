# Repository layout

```text
ExecDroid/
├── execdroid/
│   ├── core/
│   ├── agent/
│   ├── analysis/
│   ├── corrector/
│   ├── execution/
│   ├── generator/
│   ├── library/
│   ├── trajectory/
│   ├── utils/
│   ├── interfaces/
│   └── device/
│       ├── __init__.py
│       ├── android/
│       │   ├── driver.py
│       │   ├── base.py
│       │   ├── actions.py
│       │   ├── app_registry.py
│       │   ├── portal_client.py
│       │   ├── setup.py
│       │   ├── filters/
│       │   ├── formatters/
│       │   ├── helpers/
│       │   └── LICENSE-DroidRun
│       └── ios/ (.gitkeep only)
├── benchmarks/
│   └── androidworld/
│       ├── runner.py
│       ├── task_loader.py
│       ├── evaluator.py
│       ├── result_reporter.py
│       ├── baselines/droidrun/
│       ├── task_sets/supported_tasks.json
│       └── assets/accessibility_forwarder.apk
├── integrations/droidrun/
├── portal/portal.apk
├── output/aeps/
├── examples/
├── tests/
├── docs/
├── config.yaml
├── requirements.txt
├── execdroid_tester.py (compatibility CLI)
├── main.py (compatibility CLI)
└── README.md
```

Platform-specific device code is kept together. The existing `Tools` base
class and GUI actions are Android-specific, so they are not promoted to a
platform-neutral contract. The empty iOS directory is tracked with `.gitkeep`;
no iOS backend or automatic platform dispatch is implemented.
`from execdroid.device import AndroidDevice` remains supported; the canonical
platform import is `from execdroid.device.android import AndroidDevice`.

The optional benchmark is outside the core. The DroidRun Explorer integration
contains no benchmark runner; the DroidRun baseline is in the benchmark tree.
The upstream AndroidWorld checkout is external (`ANDROID_WORLD_PATH`, default
`.deps/android_world`). `config.yaml` and `output/aeps/` intentionally retain
original paths to avoid changing Explorer configuration or AEP metadata.
The two APKs and task manifest were moved without modifying their contents.
The old `--tasks-file tasks.json` CLI spelling is resolved to the new manifest
when no local file named `tasks.json` exists.

These changes reorganize code and paths, not paper algorithms. Real hardware,
external Explorer and AndroidWorld regression tests remain necessary.

## Validation of this directory-only migration

- All Python sources parse successfully.
- Eight offline tests passed (the previous seven plus platform/asset path checks).
- The new benchmark CLI `--help` exits successfully without an installed
  AndroidWorld; actual benchmark execution still requires its external checkout.
- All 342 files under `output/aeps/`, both APKs, task manifest, `config.yaml`,
  `requirements.txt`, Android driver, and tree helpers are byte-identical to the
  preceding decoupled archive, accounting for renamed paths.
- Core import and test checks used test-only stubs for unavailable OpenAI,
  Sentence Transformers and async-adbutils; the import blocker rejected legacy
  framework dependencies. No stubs are shipped. No emulator, LLM service or
  physical device was used. The optional DroidRun baseline was not executed.

# ExecDroid

A state-aware compilation and execution framework for efficient mobile automation.

## Installation

Python 3.12 was used in the original research environment. The standalone
runtime no longer requires the `droidrun` or `android_world` Python packages.
The Android backend uses ADB and the existing customized Portal APK.

```bash
conda create -n execdroid python=3.12 -y
conda activate execdroid
python -m pip install -r requirements.txt
hf download cross-encoder/ms-marco-MiniLM-L-6-v2 --local-dir ./model/cross-encoder/ms-marco-MiniLM-L-6-v2
hf download sentence-transformers/all-MiniLM-L6-v2 --local-dir ./model/sentence-transformers/all-MiniLM-L6-v2
python -m spacy download en_core_web_sm
```

Run from the repository root. ADB (Android SDK Platform Tools) must be available
and an authorized device or emulator must be connected for device execution.
Configure the LLM API in your application or `benchmarks/androidworld/runner.py`. Do not commit
real API credentials. The provided AEP assets remain in `output/aeps/` unchanged.

## Device preparation

The included `portal/portal.apk` is the original customized Portal, not an upstream
upgrade. Explicit setup installs the local APK, enables its accessibility service
while preserving other enabled services, and configures overlay visibility.
Only run the setup on your own test device. If a conflicting APK signature is
installed, resolve that manually; the setup does not uninstall another app.

```bash
adb devices
python -c 'import asyncio; from execdroid.device.android.setup import setup_portal; asyncio.run(setup_portal(device="emulator-5554"))'
python examples/test_get_state.py
```

## External Explorer (optional)

Compilation consumes trajectory files. AEP execution uses the independent
`execdroid.device` package. An Explorer can be injected into `AEPLibrary` when
online exploration/recovery is needed; see [Explorer interface](docs/explorer.md)
and [DroidRun reference integration](integrations/droidrun/README.md).

## AndroidWorld benchmark (optional)

Clone AndroidWorld yourself. Follow the upstream instructions for the selected
revision, emulator and app installation, then install its own dependencies.
The original paper used a locally adapted AndroidWorld; the official checkout
has not yet been regression-tested against this refactor. Preserve the original
research archive if exact historical reproduction is needed. Do not replace
its controller/SQLite modifications without validation.

```bash
mkdir -p .deps
git clone https://github.com/google-research/android_world.git .deps/android_world
export ANDROID_WORLD_PATH="$(pwd)/.deps/android_world"
python -m pip install -r "$ANDROID_WORLD_PATH/requirements.txt"
```

The original environment uses Pixel 6, Android 13 (API 33), AVD
`AndroidWorldAvd`, launched with `-no-snapshot -grpc 8554`. Install the required
apps for the selected tasks using the AndroidWorld setup instructions. The
bundled `benchmarks/androidworld/assets/accessibility_forwarder.apk` is preserved from the research archive.
Configure model/API settings in `benchmarks/androidworld/runner.py` and run:

```bash
python -m benchmarks.androidworld.runner --task <task_name>
python -m benchmarks.androidworld.runner --tasks-file benchmarks/androidworld/task_sets/supported_tasks.json
```

The task list covers the released Android task subset, not the entire 116-task
paper benchmark. Reuse-only is the default; for optional DroidRun failure
recovery add `--explorer droidrun --explorer-config config.yaml` after installing
that integration. The batch runner assumes Portal has already been prepared.
Optional DroidRun baseline: `python -m benchmarks.androidworld.baselines.droidrun.cli --task ...`.
The previous `execdroid_tester.py` and `main.py` commands remain CLI wrappers.

## Validation and release notes

```bash
python -m unittest discover -s tests -v
```

See [decoupling notes](docs/droidrun_decoupling.md) for the implementation scope,
validation limits, and outstanding hardware/benchmark regression tests.

## Repository layout

See [repository layout](docs/repository_layout.md). Android is the only implemented
platform; `execdroid/device/ios/` is reserved for future work.

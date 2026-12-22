# ExecDroid

**ExecDroid: A State-Aware Compilation and Execution Framework for Efficient Mobile Automation**

AAAI-27 · Main Technical Track

ExecDroid is a device–cloud collaborative framework that compiles successful mobile interaction trajectories into reusable **Agentic Execution Programs (AEPs)**. Rather than invoking a multimodal large language model at every interaction step, ExecDroid retrieves and instantiates an existing AEP and executes its state-aware control flow on the device. An optional Explorer can handle unfamiliar tasks and record corrective trajectories for subsequent refinement.

## Overview

- **Asynchronous Compiler:** abstracts interaction trajectories into parameterized programs with structured control flow and state constraints.
- **Retriever:** retrieves relevant AEPs and instantiates their task-specific parameters.
- **Reflexive Executor:** observes the current UI, executes program actions, and adapts to state-dependent branches and loops.
- **Error-driven refinement:** supports collecting corrective trajectories with an external Explorer and provides compilation and correction interfaces. Automatic recompilation and library-update scheduling are not enabled end to end in this release.
- **Independent runtime:** the Android device backend does not require DroidRun or AndroidWorld. Both are optional integrations.

```mermaid
flowchart TD
    Q[User query] --> R[Retriever]
    L[(AEP Library)] --> R
    R -->|Match| X[Reflexive Executor]
    X <--> D[Android device and Portal]
    R -->|No match| E[Optional Explorer]
    X -->|Failure| E
    E --> T[Interaction / corrective trajectory]
    T --> C[Compiler / Corrector]
    C --> L
```

The diagram describes the framework lifecycle. The public runtime exposes the individual stages; recovery records a trajectory but does not automatically trigger recompilation.

## Installation

Use Python 3.12 (the reference research environment) and run the following commands from the repository root. Android SDK Platform Tools (`adb`) are required for device interaction.

```bash
git clone https://github.com/zjn-astonishe/ExecDroid.git
cd ExecDroid
conda create -n execdroid python=3.12 -y
conda activate execdroid
python -m pip install -e .
```

All core and optional Python dependencies are declared in `pyproject.toml`. Use an editable installation from the repository root: the APKs and precompiled AEP library are repository assets, not installed wheel resources.

| Mode | Installation |
| --- | --- |
| Core runtime | `python -m pip install -e .` |
| AndroidWorld benchmark | `python -m pip install -e '.[androidworld]'` |
| DroidRun Explorer | `python -m pip install -e .deps/droidrun -e '.[droidrun]'` |
| Full benchmark + Explorer | `python -m pip install -e .deps/droidrun -e '.[androidworld,droidrun]'` |

For the optional modes, prepare the external checkouts as described below **before** running the corresponding install command. The DroidRun extra alone would install the unmodified PyPI distribution, which is not the research integration.

### Model resources

Download the retrieval models and the spaCy English model. The current implementation expects these relative paths.

```bash
hf download sentence-transformers/all-MiniLM-L6-v2 \
  --local-dir model/sentence-transformers/all-MiniLM-L6-v2
hf download cross-encoder/ms-marco-MiniLM-L-6-v2 \
  --local-dir model/cross-encoder/ms-marco-MiniLM-L-6-v2
python -m spacy download en_core_web_sm
```

### Device preparation

Connect an authorized Android device or start an emulator. Android is currently implemented; iOS is reserved for future support. Install the customized Portal bundled in `app/portal.apk` rather than substituting an upstream APK.

```bash
adb devices
python -c 'import asyncio; from execdroid.device.android.setup import setup_portal; asyncio.run(setup_portal(device="emulator-5554"))'
```

Replace `emulator-5554` with your device serial as needed. On devices that restrict accessibility settings, enable the Portal accessibility service manually. The setup preserves other enabled accessibility services and does not uninstall conflicting APKs. Use a dedicated test device; AEPs interact with real apps and can modify their data.

### LLM configuration

The benchmark CLI and Python examples below use the following environment variables. Use a model identifier and OpenAI-compatible endpoint supported by your provider. `EXECDROID_API_BASE` can be omitted for the default OpenAI endpoint. `OPENAI_API_KEY` is accepted as a fallback for `EXECDROID_API_KEY`.

```bash
export EXECDROID_LLM_MODEL="your-model"
export EXECDROID_API_BASE="https://your-provider.example/v1"
export EXECDROID_API_KEY="your-api-key"
```

DroidRun has a separate configuration template at `config/config.yaml.template`; copy it to `config/config.yaml` before using the integration. See the DroidRun setup below. Do not commit credentials or private endpoints.

## Quick start: reuse an existing AEP

The repository includes a library of precompiled workflow AEPs under `output/aeps/`, with the associated metadata and scripts. The target application must be installed and the required UI state available.

```python
import asyncio
import os
from execdroid import AEPLibrary

async def main():
    library = AEPLibrary(
        device_serial="emulator-5554",
        llm_model=os.environ["EXECDROID_LLM_MODEL"],
        llm_api_key=os.environ.get("EXECDROID_API_KEY") or os.environ["OPENAI_API_KEY"],
        llm_api_base=os.environ.get("EXECDROID_API_BASE"),
    )
    result, token_cost, elapsed = await library.execute(
        query="Create a contact named Alice with phone number 5551234567",
        enable_error_correction=False,
    )
    print("AEP success:", result.success)
    print("Token cost:", token_cost, "Elapsed (s):", elapsed)

if __name__ == "__main__":
    asyncio.run(main())
```

This example uses the default library paths and requires the Contacts app. Retrieval and parameter instantiation still use a model; ordinary execution of the selected program does not require an online agent at every step. `result.success` is the AEP execution status, not independent task-level verification. The runtime updates library metadata; preserve a copy of the initial library for reproducible experiments.

## Compile trajectories into AEPs

Supply a compatible trajectory directory containing `trajectory.json`, `macro.json`, UI-state snapshots and screenshots as required by the loader. The DroidRun integration below provides the research trajectory format; other Explorers can implement the same contract.

### Command line

From the repository root, install the core package, configure the LLM environment variables above, and prepare the local MiniLM embedding and spaCy English models. No running Android device, Web server, DroidRun, AndroidWorld or cross-encoder model is required for offline compilation.

```bash
# Compile one recorded task into a new library.
python -m execdroid.compile output/trajectories/your-trajectory -o output/my_aeps

# Compile all trajectory directories under a parent directory, recursively.
python -m execdroid.compile output/trajectories -o output/my_aeps

# Preview discovered trajectories without making LLM calls or writing AEPs.
python -m execdroid.compile output/trajectories -o output/my_aeps --dry-run
```

The input may also be the path to a single `trajectory.json`. The output directory defaults to `output/aeps`; choose another directory to build a separate library. Each successful compilation publishes the complete specification, condition, Python program and retrieval indexes under `documents/`, `scripts/` and `library/` in the selected directory. Use that same library root when running the Web application (`--library-root output/my_aeps`).

Provide only successful, full-task trajectories: compilation does not execute or independently verify the recorded task. Recovery directories containing `memory.json` are rejected because correction requires the source AEP and version. Batch compilation is sequential, continues after individual failures, and exits with a nonzero status if any trajectory fails. Same-name AEPs are not overwritten unless `--overwrite` is explicitly supplied. Do not run multiple processes that write the same AEP library concurrently. The library index records the selected document paths; keep the output at its chosen location.

The existing logging options (`--log-level`, `--log-dir`, `--no-file-logs`) are supported; by default logs are stored in `output/logs`.

### Python API

With an initialized `AEPLibrary` instance, call the compiler in an async function:

```python
success = await library.generate_aeps(
    trajectory_path="output/trajectories/your-trajectory",
    overwrite=False,
)
```

See the [Explorer interface](execdroid/interfaces/explorer.py) and the [trajectory loader](execdroid/trajectory/loader.py) for format details.

## Optional: AndroidWorld benchmark

AndroidWorld is an external, **unmodified** checkout. ExecDroid supplies its compatible Python dependency set through the `androidworld` extra; there is no AndroidWorld source or requirements patch.

```bash
mkdir -p .deps
git clone https://github.com/google-research/android_world.git .deps/android_world
git -C .deps/android_world checkout 55ddaf5edc6f6c25673aed343907d5b9dca66f84
export ANDROID_WORLD_PATH="$(pwd)/.deps/android_world"
python -m pip install -e '.[androidworld]'
(cd "$ANDROID_WORLD_PATH" && python setup.py generate_protos)
```

Follow the [AndroidWorld setup instructions](https://github.com/google-research/android_world) to configure the emulator and install benchmark apps. The original research used a Pixel 6 emulator with Android 13 (API 33) and an AVD launched with `-no-snapshot -grpc 8554`. The two APKs are in `app/`: the customized Portal and a local copy of Accessibility Forwarder. AndroidEnv downloads, installs and starts Accessibility Forwarder by default; no AndroidWorld or AndroidEnv patch is required when this succeeds. If the download is unavailable, see the [Android APK guide](app/README.md) for optional local-APK workarounds. Prepare the customized Portal before running batch evaluations. Record the AndroidWorld revision (`git -C "$ANDROID_WORLD_PATH" rev-parse HEAD`) for your experiments; the exact tested upstream revision is not recorded in this archive. Do not install upstream `requirements.txt` on top of the extra unless you intentionally want to change the dependency resolution.

### Run evaluations

```bash
# A single task
python -m benchmarks.androidworld.runner --task ContactsAddContact --device emulator-5554

# A selected group
python -m benchmarks.androidworld.runner --tasks ContactsAddContact SimpleCalendarAddOneEvent

# All tasks in the released subset
python -m benchmarks.androidworld.runner \
  --tasks-file benchmarks/androidworld/task_sets/supported_tasks.json \
  --device emulator-5554
```

The benchmark runner defaults to AEP reuse without Explorer recovery. Results are written under `output/execdroid_test_results/`. AndroidWorld evaluates actual task outcomes separately from AEP execution status.

The included manifest covers 84 Android task templates from the released library, not the full 116-task AndroidWorld benchmark evaluated in the paper. This is not an exact snapshot of all experimental runs or a reproduction of every paper baseline.

See [benchmark documentation](benchmarks/androidworld/README.md) for additional details.

## Optional: DroidRun Explorer and baseline

DroidRun is used for online exploration, recovery, and the optional ReAct baseline. The reference integration requires the research modifications to DroidRun 0.4.26, distributed as a Git patch. The core runtime does not import DroidRun.

```bash
mkdir -p .deps
git clone https://github.com/droidrun/mobilerun.git .deps/droidrun
git -C .deps/droidrun checkout 960973124d72f99c3cacff7afe512692a1995584
PATCH="$(pwd)/integrations/droidrun/patches/droidrun-v0.4.26.patch"
git -C .deps/droidrun apply --check "$PATCH"
git -C .deps/droidrun apply --whitespace=nowarn "$PATCH"

# Install the patched checkout, not the stock PyPI package.
python -m pip install -e .deps/droidrun -e '.[droidrun]'
```

For the benchmark and Explorer together, use `python -m pip install -e .deps/droidrun -e '.[androidworld,droidrun]'` after preparing AndroidWorld as above. Do not apply the patch twice. Copy the sanitized config template to `config/config.yaml` (if you have not configured it already) and configure its LLM profiles and provider credentials, then verify the loaded source. For the shipped OpenAILike profiles, also set `OPENAI_API_KEY` to the appropriate provider key (the ExecDroid-specific variable is not used by DroidRun):

```bash
cp config/config.yaml.template config/config.yaml
export OPENAI_API_KEY="your-droidrun-api-key"
python -c 'import droidrun; print(droidrun.__file__)'
```

Use `--explorer droidrun --explorer-config config/config.yaml` to enable recovery in the ExecDroid benchmark:

```bash
python -m benchmarks.androidworld.runner --task ContactsAddContact \
  --explorer droidrun --explorer-config config/config.yaml
```

Run the DroidRun baseline (requires both optional integrations):

```bash
python -m benchmarks.androidworld.baselines.droidrun.cli \
  --task ContactsAddContact --device emulator-5554 \
  --config config/config.yaml
```

Recovery records a corrective trajectory when available. The returned AEP result still describes the original execution attempt; automatic recompilation is not scheduled by the runner. For the adapter API and installation details, see [DroidRun integration](integrations/droidrun/README.md).

## Repository structure

```text
ExecDroid/
├── execdroid/             # AEP representation, compilation, retrieval and execution
│   ├── device/
│   │   ├── android/       # Independent Android driver, GUI actions, Portal
│   │   └── ios/           # Reserved (not implemented)
│   ├── interfaces/        # Explorer contract
│   └── ...
├── benchmarks/androidworld/ # Task loading, evaluation, task manifest and baseline
├── integrations/droidrun/  # Optional Explorer and fixed-revision patch
├── config/                 # DroidRun configuration
│   └── config.yaml.template
├── app/                    # Android APKs
│   ├── portal.apk
│   └── accessibility_forwarder.apk
├── output/aeps/            # Released AEP library and executable scripts
├── pyproject.toml          # Core and optional dependencies
└── README.md
```

## Installation and device checks

```bash
python -m pip check
python -c 'import execdroid; print(execdroid.__version__)'
```

After preparing Portal, check device connectivity and UI-state retrieval from the repository root:

```bash
python - <<'PYCODE'
import asyncio
from execdroid.device.android import AndroidDevice

async def main():
    device = AndroidDevice(serial="emulator-5554")
    await device.connect()
    _, _, tree, phone_state = await device.get_state()
    print("UI elements:", len(tree))
    print("Phone state:", phone_state)

asyncio.run(main())
PYCODE
```

Then run a representative AndroidWorld task if the benchmark is installed. The dependency compatibility ranges are not a fully locked experiment environment; record installed versions and external commits for reproducibility.

## Citation and third-party components

If you use ExecDroid in research, please cite **ExecDroid: A State-Aware Compilation and Execution Framework for Efficient Mobile Automation**, AAAI-27. A formal BibTeX entry can be added when the proceedings metadata is available.

The project integrates [AndroidWorld](https://github.com/google-research/android_world) and [DroidRun](https://github.com/droidrun/mobilerun). The Android device implementation adapts portions of the customized DroidRun 0.4.26 research source; the upstream MIT copyright and permission notice is reproduced below. The supplied APKs are unchanged research assets; their full build provenance has not been audited. The project-level license and APK redistribution rights must be finalized by the authors before public distribution.

<details>
<summary>DroidRun upstream MIT notice</summary>

```text
MIT License

Copyright (c) 2025 Niels Schmidt

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:
The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

</details>

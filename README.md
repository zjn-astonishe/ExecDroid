<div align="center">

# ExecDroid

### A State-Aware Compilation and Execution Framework for Efficient Mobile Automation

Jianning Zhang · Shengyuan Ye · LieKang Zeng · Xu Chen

**AAAI-27 (Main Technical Track)**

[Paper](https://arxiv.org/abs/2612.36465) · [Demo](#demo) · [Overview](#overview) · [Results](#results) · [Installation](#installation) · [Usage](#usage) · [Evaluation](#evaluation) · [AEP Compilation](#aep-compilation) · [Trajectory Maintenance](#trajectory-maintenance) · [Citation](#citation)

</div>

## Demo

Preview the local Web application from the repository root after [installing ExecDroid](#1-install-execdroid):

```bash
python -m execdroid.web --demo
```

Open <http://127.0.0.1:8765>. Demo mode needs no Android device, model downloads, or API credentials. It uses simulated adapters and an isolated library; no real AEP is executed or modified.

## Overview

ExecDroid is a device–cloud framework for mobile GUI automation. It compiles successful interaction trajectories into **Agentic Execution Programs (AEPs)**: reusable Python workflows that encode task parameters, control flow, UI conditions, and return values.

```mermaid
flowchart LR
    Q[Task request] --> R[Retriever]
    L[(AEP library)] --> R
    R -->|Match| X[Reflexive Executor]
    X <-->|Observe and act| D[Android device]
    X --> V[Result / Reflector]
    R -->|Miss| E[Explorer]
    X -->|Failure| E
    V -->|Verification failure| E
    E <-->|Explore or recover| D
    E -->|Successful trajectory| C[Asynchronous Compiler]
    C -->|Publish or refine| L
```

| Component | Responsibility |
| --- | --- |
| Retriever | Select an existing AEP and bind its parameters to the request. |
| Reflexive Executor | Drive the program through UI observations, actions, branches, loops, and pre/postcondition checks. |
| Explorer | Solve unfamiliar tasks or recover from execution failures when enabled. |
| Reflector | Optionally verify the task outcome independently of the executor. |
| Asynchronous Compiler | Generate new AEPs from successful trajectories or revise existing programs using corrective traces. |

The Android runtime is independent of DroidRun and AndroidWorld, which are optional integrations.

## Highlights

- **Compile once, reuse across requests.** An AEP represents executable task logic instead of a fixed sequence of screen coordinates.
- **State-aware execution.** After retrieval and parameter binding, the program reacts to the current UI without an online LLM decision at every action.
- **Continual evolution.** Successful exploration and recovery can feed background compilation or correction.
- **Local application and programmable interfaces.** Run tasks, manage and inspect programs, collect trajectories, and evaluate on AndroidWorld from a Web interface or Python.

## Results

The following numbers are from our [paper](https://arxiv.org/html/2612.36465v1), not a fresh evaluation of this repository.

| Method | Success rate | Avg. execution time | Avg. tokens |
| --- | ---: | ---: | ---: |
| DroidRun (ReAct) | **91.4%** | 374 s | 258K |
| ExecDroid | 88.8% | **62 s** | **659** |

AEP reuse saves over **83% latency** and **99% tokens** relative to DroidRun. With a 2B model for retrieval and instantiation, ExecDroid achieves 81.3% success.

Success rates are the best reported rates over five evaluation rounds on 116 AndroidWorld task templates (Table 1 and Appendix D). Efficiency numbers average successful executions and exclude initial exploration, compilation, and failure recovery; ExecDroid's reuse measurement includes retrieval, instantiation, and execution (Figure 5 and Table 5).

> [!NOTE]
> The paper begins with 106 compiled AEPs. The public release includes 84 AEPs and a corresponding benchmark manifest of 84 task templates, not the complete historical experiment library. The refactored implementation, released library, and current fixed seed are intended for practical reuse and new evaluations rather than exact reconstruction of every paper run.

## AEP Library

The precompiled library lives under [`output/aeps/`](output/aeps/). For example, the contact-creation program is organized as follows:

```text
output/aeps/
├── documents/
│   └── create_new_contact/
│       ├── aep.json
│       └── condition.json
├── scripts/
│   └── create_new_contact/
│       └── create_new_contact.py
└── library/
    ├── metadata.json
    └── category/
```

The specification holds the program metadata, parameters, plan and return contract; the condition file holds UI-state constraints. Python generator functions implement the executable workflow. Keep the documents, scripts and index together. AEP execution updates statistics, and compilation can change the library, so keep a separate copy when running controlled comparisons.

## Repository Layout

```text
ExecDroid/
├── execdroid/
│   ├── core/                 # AEP representation, parameters, conditions
│   ├── library/              # Retrieval, indexing, publication
│   ├── execution/            # Reflexive execution
│   ├── generator/            # Metadata / script generation and compilation
│   ├── corrector/            # AEP refinement
│   ├── trajectory/           # Recorded interaction format and loading
│   ├── device/android/       # Android driver and Portal
│   ├── interfaces/           # Explorer and Reflector contracts
│   ├── web/                  # Local application
│   ├── runtime.py            # Task lifecycle
│   └── compile.py            # Offline compilation CLI
├── benchmarks/androidworld/  # Task initialization, scoring, DroidRun baseline
├── integrations/droidrun/    # Explorer adapter and pinned-source patch
├── app/                      # Portal and Accessibility Forwarder APKs
├── config/                   # DroidRun configuration template
├── output/aeps/              # Precompiled library
└── pyproject.toml
```

External checkouts, local model weights, credentials, trajectories, reports, and logs are prepared or generated locally.

## Installation

Use a Linux host, [Android SDK Platform Tools](https://developer.android.com/tools/releases/platform-tools) for device access, and Python 3.12 (recommended). The core requires Python 3.11 or newer. Run commands from the repository root in the same Python environment.

### 1. Install ExecDroid

```bash
git clone https://github.com/zjn-astonishe/ExecDroid.git
cd ExecDroid
conda create -n execdroid python=3.12 -y
conda activate execdroid
python -m pip install -e '.[web]'
```

The editable installation retains access to the bundled APKs and library. For headless core use, `python -m pip install -e .` is sufficient. At this point, the [Demo](#demo) can run without the remaining setup.

### 2. Prepare model resources

```bash
hf download sentence-transformers/all-MiniLM-L6-v2 \
  --local-dir model/sentence-transformers/all-MiniLM-L6-v2
hf download cross-encoder/ms-marco-MiniLM-L-6-v2 \
  --local-dir model/cross-encoder/ms-marco-MiniLM-L-6-v2
python -m spacy download en_core_web_sm
```

These local paths are used by the embedding and reranking components. Set the LLM used for AEP retrieval, parameter instantiation and compilation:

```bash
export EXECDROID_LLM_MODEL="your-model-name"
export EXECDROID_API_BASE="https://your-provider.example/v1"
export EXECDROID_API_KEY="your-api-key"
```

Use an OpenAI-compatible endpoint and its corresponding model identifier/key. Omit `EXECDROID_API_BASE` to use the default OpenAI endpoint. `OPENAI_API_KEY` is accepted as a fallback key. Offline AEP compilation needs the embedding model and spaCy but not the cross-encoder.

### 3. Prepare the Android device

Enable USB debugging and authorize ADB on an Android phone, or start an emulator. For AndroidWorld, use the dedicated emulator setup in [Evaluation](#evaluation) before initializing Portal.

```bash
adb devices
export DEVICE_SERIAL=emulator-5554  # replace with the authorized serial

python - <<'PY'
import asyncio
import os
from execdroid.device.android.setup import setup_portal
asyncio.run(setup_portal(device=os.environ["DEVICE_SERIAL"]))
PY
```

ExecDroid uses the customized `app/portal.apk`. Keep the device unlocked, and enable the Portal accessibility service manually if required by Android. The target apps must already be installed. AEPs perform real device actions, so use a test device and restore your preferred keyboard afterwards if the driver switches it.

### 4. Install the optional GUI Explorer

Skip this step for AEP-only execution. The reference Explorer and ReAct baseline use a modified DroidRun 0.4.26 checkout rather than the stock PyPI release. Store external repositories in the ignored `.deps/` directory.

```bash
mkdir -p .deps
git clone https://github.com/droidrun/mobilerun.git .deps/droidrun
git -C .deps/droidrun checkout 960973124d72f99c3cacff7afe512692a1995584

PATCH="$(pwd)/integrations/droidrun/patches/droidrun-v0.4.26.patch"
git -C .deps/droidrun apply --check "$PATCH"
git -C .deps/droidrun apply --whitespace=nowarn "$PATCH"

python -m pip install -e .deps/droidrun -e '.[web,droidrun]'
cp -n config/config.yaml.template config/config.yaml
export OPENAI_API_KEY="your-droidrun-provider-key"
python -c 'import droidrun; print(droidrun.__file__)'
```

Apply the patch only once. The reported module path should resolve inside `.deps/droidrun`. In `config/config.yaml`, configure the active `llm_profiles` (manager, executor, text manipulator) with the appropriate provider, model and endpoint, including a vision-capable model where required. To retain compilation inputs and avoid competing console displays, keep:

```yaml
agent:
  streaming: false
logging:
  save_trajectory: step
  trajectory_path: output/trajectories
  rich_text: false
```

These are fields to edit in the existing YAML, not a replacement configuration. Set DroidRun's own API credentials; the ExecDroid-specific key is not automatically passed to it. See the [integration guide](integrations/droidrun/README.md).

## Usage

### Web application

```bash
# AEP reuse only
python -m execdroid.web --device "$DEVICE_SERIAL"

# Reuse, online exploration, failure recovery and background compilation
python -m execdroid.web --device "$DEVICE_SERIAL" \
  --explorer droidrun --explorer-config config/config.yaml
```

Open <http://127.0.0.1:8765>. Go to **Tasks (任务)**, enter a request such as `Create a contact named Alice with phone number 5551234567`, and submit it. Enable exploration/recovery only if an Explorer is configured. Inspect the execution route, result, returned values and any background compilation job.

For ordinary Web tasks, successful AEP reuse needs no Explorer call or compilation. With exploration/recovery and background compilation enabled, a successful full exploration can generate a new AEP (internalization), while successful recovery can refine the failed AEP (evolution). AndroidWorld Benchmark uses a separate, independently evaluated path with post-run compilation controls, described below.

| Page | Function |
| --- | --- |
| Tasks / History | Submit, cancel, inspect or remove task records. |
| AEP Library | Inspect programs, parameters, conditions and execution statistics. |
| Benchmark | Run AndroidWorld cases when enabled (see below). |
| Logs | Inspect runtime, benchmark and compilation diagnostics. |
| Device & Settings | View the selected device and runtime options. |

Useful launch flags: `--library-root output/my_aeps`, `--port 8766`, `--no-auto-compile`, `--log-level DEBUG`. Run `python -m execdroid.web --help` for all options.

The application binds to localhost. For a remote host, use SSH port forwarding (`ssh -N -L 8765:127.0.0.1:8765 user@remote-host`). Do not share the device across simultaneous foreground sessions. Removing a history entry does not undo device actions or reverse AEP statistics.

#### History and runtime logs

In live mode, task and compilation history is saved to `output/web_history/`
(`--history-dir`), and AndroidWorld reports to
`output/execdroid_test_results/web/` (`--benchmark-results`). Restarting the
server restores these records without executing tasks, resuming compilation
jobs or updating AEP statistics from history. Unfinished records are displayed
as interrupted; completed benchmark cases are retained. Demo history remains
temporary. Use one Web process per history, report and log directory.

Deleting a history record also removes its saved snapshot. For benchmark
history, the existing option to retain the JSON report keeps the report on disk
but hides the entry across restarts. Previous ordinary task histories that
were stored only in memory cannot be recovered.

Each Web **server startup** clears the previous `execdroid.log`, `error.log`,
`events.jsonl` and their numbered rotations in `--log-dir` (default:
`output/logs`), including when `--no-file-logs` is selected. A browser reload
does not clear logs or interrupt running work. History, AEP assets, trajectories
and unrelated files are not removed. Use a separate `--log-dir` to isolate Web
logs from CLI logs.

### Python API

```python
import asyncio
import os
from execdroid import AEPLibrary, ExecDroidRuntime

async def main():
    library = AEPLibrary(
        device_serial=os.environ.get("DEVICE_SERIAL", "emulator-5554"),
        llm_model=os.environ["EXECDROID_LLM_MODEL"],
        llm_api_base=os.getenv("EXECDROID_API_BASE"),
        llm_api_key=os.getenv("EXECDROID_API_KEY") or os.environ["OPENAI_API_KEY"],
    )
    async with ExecDroidRuntime(library) as runtime:
        result = await runtime.run(
            "Create a contact named Alice with phone number 5551234567",
            enable_exploration=False,
        )
        print(result.to_dict())

asyncio.run(main())
```

Supply an [Explorer](execdroid/interfaces/explorer.py) for exploration or recovery and an optional [Reflector](execdroid/interfaces/reflector.py) for independent goal verification. Set `auto_compile=True` on the Runtime to enable background compilation (enabled by default in Web). Without a Reflector, the normal task status is reported by the Executor/Explorer, not an independent benchmark oracle.

## Evaluation

### 1. Install AndroidWorld

AndroidWorld supplies task initialization and scoring. It is not bundled or patched; use the pinned checkout below and the compatible dependencies declared in ExecDroid.

```bash
mkdir -p .deps
git clone https://github.com/google-research/android_world.git .deps/android_world
git -C .deps/android_world checkout 55ddaf5edc6f6c25673aed343907d5b9dca66f84
export ANDROID_WORLD_PATH="$(pwd)/.deps/android_world"

# Web benchmark, AEP-only
python -m pip install -e '.[web,androidworld]'

# OR: full Web benchmark (after the DroidRun setup in Installation Step 4)
python -m pip install -e .deps/droidrun -e '.[web,androidworld,droidrun]'

# Required after either installation
(cd "$ANDROID_WORLD_PATH" && python setup.py generate_protos)
```

Do not install the upstream requirements again on top of these compatibility dependencies. For an SQLite build without FTS4 (e.g., `no such module: fts4`), install `python -m pip install pysqlite3-binary` and restart the process. The adapter selects the fallback before importing AndroidWorld when necessary.

### 2. Initialize the emulator

Create a Pixel 6 AVD with Android 13 (API 33) following the [AndroidWorld setup guide](https://github.com/google-research/android_world/tree/55ddaf5edc6f6c25673aed343907d5b9dca66f84). For a typical Linux SDK installation:

```bash
export ANDROID_HOME="$HOME/Android/Sdk"
export PATH="$ANDROID_HOME/platform-tools:$ANDROID_HOME/emulator:$PATH"
emulator -list-avds
emulator -avd YOUR_AVD_NAME -no-snapshot -grpc 8554
```

In another terminal, from the ExecDroid root, activate the same environment and export the SDK, AndroidWorld path and model credentials again if necessary. After Android has booted:

```bash
adb devices
export DEVICE_SERIAL=emulator-5554
export ANDROID_WORLD_PATH="$(pwd)/.deps/android_world"

# One-time setup of a fresh benchmark emulator
python - <<'PY'
import os
import shutil
import sys
from benchmarks.androidworld.sqlite_compat import ensure_fts4

ensure_fts4()
sys.path.insert(0, os.environ["ANDROID_WORLD_PATH"])
from android_world.env import env_launcher

env = env_launcher.load_and_setup_env(
    console_port=int(os.environ["DEVICE_SERIAL"].split("-")[-1]),
    emulator_setup=True,
    adb_path=shutil.which("adb"),
)
env.close()
PY
```

Then initialize Portal on that emulator using [Installation Step 3](#3-prepare-the-android-device). AndroidEnv normally downloads and installs Accessibility Forwarder automatically. The local backup in `app/accessibility_forwarder.apk` is optional; see the [APK guide](app/README.md#accessibility-forwarder) if the download fails.

> [!IMPORTANT]
> AndroidWorld resets app state and data for each case. Use a dedicated emulator, not a personal phone. Wait for the initial setup to finish before starting an evaluation. Do not reset or control that emulator from another session while evaluation is running.

### 3. Run the Web benchmark

```bash
# AEP-only benchmark
python -m execdroid.web --androidworld --device "$DEVICE_SERIAL"

# All evaluation modes, including GUI-agent exploration
python -m execdroid.web --androidworld --device "$DEVICE_SERIAL" \
  --explorer droidrun --explorer-config config/config.yaml
```

Open <http://127.0.0.1:8765> and select **Benchmark**. Choose a task family, task templates, repetitions, and seed (explicitly set **43** for the current release configuration).

| Mode | Execution path |
| --- | --- |
| AEP only (仅 AEP) | Select and execute a reusable AEP, without Explorer fallback. |
| AEP + GUI Agent | Execute the selected AEP, explore on a retrieval miss, or recover from a failed AEP. A successful AEP execution does not trigger Explorer. |
| GUI Agent only (仅 GUI Agent) | Skip AEP retrieval and execution and run the configured Explorer directly. |

Use the released-task filter to restrict evaluation to the supplied manifest. The official AndroidWorld verdict is computed after Runtime execution and does not trigger an additional Explorer call, even if the final verdict disagrees with the AEP's reported success.

The benchmark form also provides two independent options:

| Option | Effect after a normally completed run |
| --- | --- |
| 自动内化 (Automatic internalization) | Queue verified full-task exploration traces to generate new AEPs. Available in both Explorer-enabled modes. |
| 自动进化 (Automatic evolution) | Queue verified recovery traces to refine the failed AEPs. Available in AEP + GUI Agent mode. |

Both options are **off by default**. No AEP is compiled or evolved between cases in the same batch. Leave the options unchecked to avoid automatic post-run program updates; execution statistics are still recorded. Once the run ends, use the per-case or batch [compilation actions](#2-compile-from-web-or-cli) to update the library intentionally. Download the JSON report to inspect execution routes, independent evaluations and compilation job status.

### 4. Run command-line evaluations

```bash
# One task, using the released library
python -m benchmarks.androidworld.runner \
  --task ContactsAddContact --device "$DEVICE_SERIAL" --seed 43

# Evaluate the released task manifest
python -m benchmarks.androidworld.runner \
  --tasks-file benchmarks/androidworld/task_sets/supported_tasks.json \
  --device "$DEVICE_SERIAL" --seed 43

# AEP reuse with GUI Agent fallback
python -m benchmarks.androidworld.runner \
  --task ContactsAddContact --device "$DEVICE_SERIAL" --seed 43 \
  --explorer droidrun --explorer-config config/config.yaml

# Collect complete GUI-Agent trajectories without reusing AEPs
python -m benchmarks.androidworld.runner \
  --task ContactsAddContact --device "$DEVICE_SERIAL" --seed 43 \
  --explorer droidrun --explorer-config config/config.yaml --gui-agent-only

# Optional reference DroidRun baseline
python -m benchmarks.androidworld.baselines.droidrun.cli \
  --task ContactsAddContact --device "$DEVICE_SERIAL" --config config/config.yaml
```

The CLI writes JSON results to `output/execdroid_test_results/`; Web benchmark reports default to its `web/` subdirectory.

> [!NOTE]
> The benchmark never compiles or updates AEP programs during evaluation. The CLI does not automatically enqueue jobs; Web can optionally queue internalization and evolution after a normally completed run. Preserve the starting library, model endpoints, checkout revisions, model settings, task manifests/parameters, and device configuration when comparing runs. The baseline has its own CLI; check the recorded inputs rather than assuming its task parameters match those generated by the ExecDroid runner. See [benchmark documentation](benchmarks/androidworld/README.md).

## AEP Compilation

ExecDroid does not require model fine-tuning to build its program library. The compilation pipeline uses recorded interactions and LLM-based program generation with local publication checks.

### 1. Collect interaction trajectories

Use the GUI Agent-only benchmark mode to collect successful full-task traces, or use a compatible external Explorer following [the interface](execdroid/interfaces/explorer.py) and [trajectory loader](execdroid/trajectory/loader.py).

```text
output/trajectories/
└── <trajectory-id>/
    ├── trajectory.json
    ├── macro.json
    └── UI snapshots and screenshots
```

Supply complete, successful episodes. A corrective trace containing `memory.json` requires the source AEP and its version and should go through the recovery/correction lifecycle instead of new-program generation.

### 2. Compile from Web or CLI

For AndroidWorld Web Benchmark, finish the run before updating the library:

| Execution route and outcome | Compilation action |
| --- | --- |
| Direct AEP execution succeeds (`aep`) | None. |
| Full GUI Agent exploration succeeds (`exploration`) | **内化 (Internalize)** — generate a new AEP without overwriting an existing one. |
| A selected AEP fails and GUI Agent recovery succeeds (`recovery`) | **进化 (Evolve)** — refine the original AEP through the correction pipeline. |
| Runtime fails, AndroidWorld evaluation fails or is unavailable, or required evidence is missing | None. |

Both internalization and evolution require runtime success, a positive AndroidWorld verdict and a saved `trajectory.json`. Evolution additionally requires the failed AEP name, its execution version, `memory.json` and a corrective trajectory registered against that version in the library. Recovery is not treated as a complete exploration episode. If the source version is no longer current, the compiler skips the correction instead of overwriting a newer AEP. Multiple traces from an outdated version are not automatically merged or replayed against the updated program.

Select **内化** or **进化** on an eligible case, or **内化全部成功探索** (Internalize all successful explorations) / **进化全部成功恢复** (Evolve all successful recoveries) for batch submission. If the corresponding automatic option was selected, jobs are queued after the entire benchmark batch and its cleanup complete normally. For failed or cancelled batches, individually passed cases can still be submitted manually after the run ends. Compilation status is saved in the JSON report without changing measured execution times or evaluation scores. Restarting the Web service restores history but does not resume or automatically resubmit compilation jobs.

These actions require the Web compiler to be enabled (omit `--no-auto-compile`). Keep the necessary trajectory files and source AEP version available until publication finishes. See [Trajectory Maintenance](#trajectory-maintenance) before deleting evidence.

For offline generation, prepare the embedding model, spaCy and the ExecDroid endpoint in [Installation Step 2](#2-prepare-model-resources). No emulator, Web server or DroidRun installation is required for this step.

```bash
# Discover compatible trajectory directories without LLM calls
python -m execdroid.compile output/trajectories -o output/my_aeps --dry-run

# Compile a single episode
python -m execdroid.compile output/trajectories/YOUR_TRAJECTORY -o output/my_aeps

# Compile a directory of episodes recursively
python -m execdroid.compile output/trajectories -o output/my_aeps
```

The CLI also accepts a single `trajectory.json`. Recovery episodes containing `memory.json` are excluded from new-program compilation; use the evolution path instead. Use `--overwrite` only for deliberate replacement of an existing same-name AEP. By default, existing AEPs are preserved. Batch compilation continues after individual failures and returns a nonzero status if any fail. It does not run or independently verify the recorded tasks.

### 3. Reuse the generated library

Point Web or the benchmark runner at the same library root:

```bash
python -m execdroid.web --device "$DEVICE_SERIAL" --library-root output/my_aeps

python -m benchmarks.androidworld.runner --task ContactsAddContact \
  --device "$DEVICE_SERIAL" --library-root output/my_aeps --seed 43
```

A newly generated AEP is available for reuse after publication succeeds. Choose tasks covered by the new library. Keep its documents, scripts and index together at the selected location. Do not allow concurrent processes to write to the same library.

For continual evolution outside a controlled benchmark, enable Explorer recovery and background compilation in ordinary Web tasks. Successful corrective traces can then refine the source AEP through the same version-checked correction interface without waiting for an AndroidWorld batch.

## Trajectory Maintenance

Successful compilation and correction record source trajectories and publication
versions in each AEP's library metadata. Historical traces are evidence, not
runtime dependencies of a published AEP. Stop Web, benchmark and compilation
processes before cleanup; concurrent writers are not supported.

```bash
# Preview unreferenced episodes older than 30 days (default)
python -m execdroid.cleanup output/trajectories

# Delete one episode and its corresponding library references
python -m execdroid.cleanup output/trajectories/TRAJECTORY_ID --apply

# Delete all recognized episodes, including referenced ones, and their links
python -m execdroid.cleanup output/trajectories --older-than-days 0 --include-referenced --apply

# Only prune empty or missing references, without deleting existing episodes
python -m execdroid.cleanup output/trajectories --prune-missing --references-only --apply
```

Sibling AEP libraries and libraries under `output/` are discovered automatically.
Include any other libraries using repeated `--library-root PATH` options. Cleanup
updates `trajectory_path`, `trajectory_versions` and `evolution_history` in the
affected metadata indexes. AEP programs, conditions, tags, embeddings and
success/failure counters remain unchanged. Older AEPs may lack initial source
references; their provenance cannot be inferred retroactively. Back up the
trajectory directory before intentionally deleting referenced evidence.
The CLI skips unrecognized and nested directories; select their episode parent
explicitly. Previously recorded execution/benchmark reports and logs are not
deleted. History is retained for audit and is not automatically fed into prompts.

## Troubleshooting

```bash
python -m pip check
python -c 'import execdroid; print(execdroid.__version__)'
python -m execdroid.web --help
python -m execdroid.compile --help
adb devices
```

| Issue | Check |
| --- | --- |
| Portal error or missing UI tree | Verify the bundled Portal, accessibility service, device authorization and unlock state. |
| Pre/postcondition mismatch | Verify the expected app and actual screen; inspect the similarity/condition logs. Allow the emulator and app to settle. |
| AndroidWorld import error | Check `ANDROID_WORLD_PATH`, dependencies, protobuf generation, and the active interpreter. |
| Missing FTS4 | Install `pysqlite3-binary` and restart. |
| Explorer unavailable | Verify the patched checkout, YAML profiles and credentials. |
| Model load / endpoint error | Check the local model paths and ExecDroid / DroidRun credentials separately. |
| No benchmark internalization or evolution action | Ensure the run is finished, both runtime execution and AndroidWorld evaluation succeeded, the appropriate trajectory is present and the compiler is enabled. For evolution, check the recovery memory, source AEP name/version and library registration. |

Check `output/logs/execdroid.log`, `error.log`, and `events.jsonl`; add `--log-level DEBUG` for detailed diagnostics. Logs and trajectories may contain private app data.

## Citation

If you find ExecDroid useful, please cite:

```bibtex
@article{zhang2026execdroid,
  title   = {ExecDroid: A State-Aware Compilation and Execution Framework for Efficient Mobile Automation},
  author  = {Zhang, Jianning and Ye, Shengyuan and Zeng, LieKang and Chen, Xu},
  journal = {arXiv preprint arXiv:2612.36465},
  year    = {2026}
}
```

## Third-Party Components

ExecDroid integrates [DroidRun](https://github.com/droidrun/mobilerun) and [AndroidWorld](https://github.com/google-research/android_world). Parts of the Android backend originate from the adapted DroidRun research source. The APKs retain their original terms; the maintainers should confirm redistribution rights and finalize the project-level license before public distribution.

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

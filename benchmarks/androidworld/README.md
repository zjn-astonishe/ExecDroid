# AndroidWorld benchmark

This adapter uses the official AndroidWorld task registry, initialization and scoring code. The upstream source is not bundled or patched. Run all commands from the ExecDroid root.

```bash
mkdir -p .deps
git clone https://github.com/google-research/android_world.git .deps/android_world
git -C .deps/android_world checkout 55ddaf5edc6f6c25673aed343907d5b9dca66f84
export ANDROID_WORLD_PATH="$(pwd)/.deps/android_world"
python -m pip install -e '.[androidworld]'
(cd "$ANDROID_WORLD_PATH" && python setup.py generate_protos)
```

Do not install the upstream requirements file separately: the `androidworld` extra in `pyproject.toml` includes compatible Python dependencies. Follow the upstream emulator and app installation instructions; record the checkout revision for reproducibility. The reference environment is Python 3.12, Pixel 6, Android 13 (API 33). The exact tested AndroidWorld revision is not recorded in this archive. Dependency ranges are proposed compatibility bounds, not a validated lockfile.

Download the retrieval models, configure the LLM environment variables and prepare Portal as described in the [root README](../../README.md).

```bash
python -m benchmarks.androidworld.runner --task ContactsAddContact --device emulator-5554
python -m benchmarks.androidworld.runner --tasks-file benchmarks/androidworld/task_sets/supported_tasks.json
```

The task manifest contains 84 released task templates rather than the complete 116-task paper benchmark. The runner defaults to reuse-only; the AEP status and AndroidWorld evaluation score are distinct. Batch runs assume Portal is already prepared. Results are saved in `output/execdroid_test_results/`.

### SQLite FTS4 compatibility (Conda)

If AndroidWorld reports `no such module: fts4`, install the optional backend
in the same Python environment:

```bash
python -m pip install pysqlite3-binary
```

The adapter probes native SQLite and only selects pysqlite3 when FTS4 is
missing. This applies to CLI, Web and the DroidRun baseline through the task
loader and evaluator, before their AndroidWorld imports. Restart the process
after installation. The alias is process-wide and does not update references
held by modules that imported SQLite earlier. No upstream source changes are
required. If a binary wheel is unavailable, use an FTS4-enabled SQLite build.

### GUI Agent-only execution and manual compilation

Select **GUI Agent only** on the Web Benchmark page, or use the CLI:

```bash
python -m benchmarks.androidworld.runner --task ContactsAddContact \
  --explorer droidrun --explorer-config config/config.yaml --gui-agent-only --seed 43
```

This mode calls the configured Explorer directly without AEP retrieval, instantiation, execution or AEP-attempt statistics. AndroidWorld initialization and independent final evaluation remain identical to the default runner. Uncheck the supported-task filter in Web to explore other registered task templates. The Explorer must be configured and able to save trajectories.

Benchmark runs never automatically compile. In Web, after a run has finished, use **编译** on an eligible case or **编译全部成功轨迹** to queue the asynchronous compiler. Eligibility requires both Explorer success and a positive AndroidWorld verdict, with a saved full exploration trajectory. Failed, unavailable and partial recovery trajectories are excluded. Compilation does not change benchmark scores or execution times, and existing AEP names are not overwritten. Manual compilation requires the Web compiler to be enabled (do not use `--no-auto-compile`); its status appears in the case and saved report. CLI runs save the trajectory path in their reports but do not enqueue compilation.

The optional DroidRun baseline requires the patched checkout and both extras; see [DroidRun setup](../../integrations/droidrun/README.md). Configure `config/config.yaml` from `config/config.yaml.template` as described in that guide before running the baseline.

```bash
python -m benchmarks.androidworld.baselines.droidrun.cli --task ContactsAddContact --config config/config.yaml
```

## Accessibility Forwarder

AndroidEnv downloads, installs and starts Accessibility Forwarder automatically by default. No AndroidWorld or AndroidEnv patch is required when the download succeeds. The bundled local backup is located at `app/accessibility_forwarder.apk` (relative to the repository root). Its presence does not override the default download. For offline usage, see the [Android APK guide](../../app/README.md).


### Opt-in Runtime Reflector

To use AndroidWorld goal checks during the full Runtime lifecycle, bind the
existing evaluator to the initialized task (rather than creating/resetting the
environment in the Reflector):

```python
from execdroid import ExecDroidRuntime
from benchmarks.androidworld.reflector import AndroidWorldReflector

# After loading the task and initializing evaluator.env, as in runner.py:
reflector = AndroidWorldReflector(evaluator, task_instance, metadata)
result = await ExecDroidRuntime(library, reflector=reflector).run(task_goal)
print(result.success, result.verified)
```

This is an opt-in SDK path. The existing benchmark CLI and DroidRun baseline
keep their original evaluation flow and reporting semantics. Do not evaluate or
reset the same device concurrently. The adapter uses the existing synchronous
AndroidWorld evaluator (including its settling delay); it is not a new LLM call.

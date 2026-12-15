# AndroidWorld benchmark

This adapter uses the official AndroidWorld task registry, initialization and scoring code. The upstream source is not bundled or patched. Run all commands from the ExecDroid root.

```bash
mkdir -p .deps
git clone https://github.com/google-research/android_world.git .deps/android_world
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

The optional DroidRun baseline requires the patched checkout and both extras; see [DroidRun setup](../../integrations/droidrun/README.md).

```bash
python -m benchmarks.androidworld.baselines.droidrun.cli --task ContactsAddContact --config config/config.local.yaml
```

`assets/accessibility_forwarder.apk` is the original research asset. See the third-party notices before public redistribution.

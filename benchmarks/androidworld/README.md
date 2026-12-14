# AndroidWorld benchmark (optional)

From the ExecDroid repository root, clone and configure AndroidWorld following
the root README. No upstream AndroidWorld source is bundled here.

```bash
mkdir -p .deps
git clone https://github.com/google-research/android_world.git .deps/android_world
export ANDROID_WORLD_PATH="$(pwd)/.deps/android_world"
python -m pip install -r "$ANDROID_WORLD_PATH/requirements.txt"
python -m benchmarks.androidworld.runner --tasks-file benchmarks/androidworld/task_sets/supported_tasks.json
```

Configure model credentials in `runner.py` locally as before. The task list is
the original 84-entry released subset, not the full paper benchmark.
`assets/accessibility_forwarder.apk` is the unchanged research APK; follow the
upstream setup instructions and verify redistribution rights before release.
DroidRun baseline commands require the optional reference integration.

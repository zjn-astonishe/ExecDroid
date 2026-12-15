# Android APKs

This directory contains the APKs used in the original ExecDroid research implementation.

| APK | Purpose |
| --- | --- |
| `portal.apk` | Customized Portal for ExecDroid Android interaction and UI state retrieval. |
| `accessibility_forwarder.apk` | Local backup of the Accessibility Forwarder used by AndroidWorld through AndroidEnv. |

## Portal

Portal is required for ExecDroid's Android device backend. From the repository root, install and initialize the local APK on the target device:

```bash
python -c 'import asyncio; from execdroid.device.android.setup import setup_portal; asyncio.run(setup_portal(device="emulator-5554"))'
```

Replace `emulator-5554` with your device serial if necessary. The default APK path is `app/portal.apk`.

## Accessibility Forwarder

Accessibility Forwarder is used by AndroidWorld to collect accessibility information via gRPC. It is not required for standalone ExecDroid execution.

By default, AndroidWorld relies on AndroidEnv to download, install, and start this application. **No patch is required for AndroidWorld or AndroidEnv when the download succeeds.** The bundled APK is provided as a local alternative for environments where the download is unavailable; its presence in this directory does not automatically change AndroidEnv's behavior.

The AndroidEnv version specified by ExecDroid's `androidworld` extra is `1.2.3`. Its [A11yGrpcWrapper](https://github.com/google-deepmind/android_env/blob/v1.2.3/android_env/wrappers/a11y_grpc_wrapper.py) obtains the APK from the [official download URL](https://storage.googleapis.com/android_env-tasks/2024.05.13-accessibility_forwarder.apk) using `_get_accessibility_forwarder_apk()`. Manually installing the APK with ADB does not necessarily prevent the wrapper from attempting this download.

### Optional: use the local APK instead of downloading it

The following workaround changes only the APK source. It leaves AndroidWorld's task initialization and evaluation code, as well as AndroidEnv's APK installation and gRPC setup, unchanged. Use the local APK only if it is compatible with the expected Accessibility Forwarder version.

#### Option A: temporary override (no source changes)

From the ExecDroid repository root, with the AndroidWorld environment already configured, run:

```bash
python - <<'PY'
from pathlib import Path
from unittest.mock import patch
import runpy
import sys

from android_env.wrappers import a11y_grpc_wrapper

apk = Path("app/accessibility_forwarder.apk").resolve(strict=True)
module = "benchmarks.androidworld.runner"
sys.argv = [module, "--task", "ContactsAddContact", "--device", "emulator-5554"]

with patch.object(a11y_grpc_wrapper, "_get_accessibility_forwarder_apk", apk.read_bytes):
    runpy.run_module(module, run_name="__main__", alter_sys=True)
PY
```

The override applies only to this Python process. Adjust the task and device arguments as needed. No third-party files are edited.

#### Option B: persistent, configurable local APK support

For repeated use, locate the installed AndroidEnv wrapper:

```bash
python -c 'from android_env.wrappers import a11y_grpc_wrapper as m; print(m.__file__)'
```

In that file (`android_env/wrappers/a11y_grpc_wrapper.py`), replace only the existing `_get_accessibility_forwarder_apk()` function with the following implementation:

```python
def _get_accessibility_forwarder_apk() -> bytes:
    import os
    from pathlib import Path
    from urllib.request import urlopen

    local_apk = os.environ.get("ACCESSIBILITY_FORWARDER_APK")
    if local_apk:
        return Path(local_apk).expanduser().read_bytes()

    url = (
        "https://storage.googleapis.com/android_env-tasks/"
        "2024.05.13-accessibility_forwarder.apk"
    )
    with urlopen(url) as response:
        return response.read()
```

Then, from the ExecDroid repository root:

```bash
export ACCESSIBILITY_FORWARDER_APK="$(pwd)/app/accessibility_forwarder.apk"
python -m benchmarks.androidworld.runner --task ContactsAddContact --device emulator-5554
```

When the variable is unset, the wrapper uses the official download as before. An invalid local path raises an error rather than silently downloading another APK. `ACCESSIBILITY_FORWARDER_APK` is introduced by this optional modification; it is not a built-in AndroidEnv setting. Reinstalling AndroidEnv may overwrite the local modification.

### Verification

For either workaround, check that AndroidWorld initializes successfully, the accessibility service is installed and enabled, and a benchmark task completes with the expected evaluation result. The workarounds target AndroidEnv 1.2.3 and are not required for the standard installation. They have not been validated end to end on an Android device in this documentation update.

See the [AndroidWorld benchmark guide](../benchmarks/androidworld/README.md) for environment setup.

## Provenance

The APKs are retained without binary modifications. The Android application source is not included. Verify build provenance, compatibility, and redistribution terms before public distribution. Byte-for-byte equivalence between the bundled Accessibility Forwarder and the official remote APK has not been established.

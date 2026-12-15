# DroidRun integration (optional)

The independent ExecDroid runtime requires no DroidRun installation. This adapter supplies online exploration and failure recovery using the research trajectory format; the optional baseline is located in `benchmarks/androidworld/baselines/droidrun/`.

## Install the reference Explorer

From the repository root, clone the official repository, check out the commit corresponding to DroidRun 0.4.26, and apply the included patch exactly once.

```bash
mkdir -p .deps
git clone https://github.com/droidrun/mobilerun.git .deps/droidrun
git -C .deps/droidrun checkout 960973124d72f99c3cacff7afe512692a1995584
PATCH="$(pwd)/integrations/droidrun/patches/droidrun-v0.4.26.patch"
git -C .deps/droidrun apply --check "$PATCH"
git -C .deps/droidrun apply --whitespace=nowarn "$PATCH"
python -m pip install -e .deps/droidrun -e '.[droidrun]'
python -c 'import droidrun; print(droidrun.__file__)'
```

The extra declares version 0.4.26; installing the patched local source in the same pip invocation satisfies this requirement. The patch preserves the original trajectory, state, recovery and statistics modifications. Installing the stock PyPI release alone will not reproduce these interfaces. No `PYTHONPATH` override is required.

For AndroidWorld evaluation, also prepare the external AndroidWorld repository and install both extras:

```bash
python -m pip install -e .deps/droidrun -e '.[androidworld,droidrun]'
```

## Configuration and usage

Copy `config/config.yaml` to the ignored `config/config.local.yaml`. Set the LLM profiles (provider, model and endpoint) and provider credentials for your environment. For the shipped OpenAILike profiles, set `OPENAI_API_KEY` in the environment or configure the provider credentials in the local profile. The ExecDroid-specific `EXECDROID_API_KEY` is not automatically forwarded to DroidRun. Do not commit the local configuration. Prepare Portal and retrieval models following the root README.

```python
import os
from execdroid import AEPLibrary
from integrations.droidrun import DroidRunExplorer

explorer = DroidRunExplorer("config/config.local.yaml", device_serial="emulator-5554")
library = AEPLibrary(
    device_serial="emulator-5554",
    explorer=explorer,
    llm_model=os.environ["EXECDROID_LLM_MODEL"],
    llm_api_key=os.environ.get("EXECDROID_API_KEY") or os.environ["OPENAI_API_KEY"],
    llm_api_base=os.environ.get("EXECDROID_API_BASE"),
)
# In an async function:
# result, tokens, elapsed = await library.execute(query, enable_error_correction=True)
```

Recovery continues from the current state. Successful recovery records a trajectory and `memory.json`; the returned result is still the original AEP attempt. Automatic recompilation is not scheduled in this release. For the standalone trajectory analysis utility, run `python -m integrations.droidrun.time_analysis` with the patched checkout installed.

## Benchmark commands

```bash
python -m benchmarks.androidworld.runner --task ContactsAddContact --explorer droidrun --explorer-config config/config.local.yaml
python -m benchmarks.androidworld.baselines.droidrun.cli --task ContactsAddContact --config config/config.local.yaml
```

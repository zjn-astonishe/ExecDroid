# Optional DroidRun integration

DroidRun is not imported by the ExecDroid package. The reference integration is
needed only for optional exploration/recovery, baseline experiments, and the
legacy trajectory-time analysis. The original project used a locally modified
DroidRun source tree together with the `droidrun==0.4.26` installed distribution.
The PyPI distribution by itself is not guaranteed to emit the same trajectories.

1. Install the original distribution's dependencies: `python -m pip install -r integrations/droidrun/requirements.txt`.
2. Keep the customized DroidRun source outside this repository. For the original
   research implementation, extract the `droidrun/` directory from the original
   Code and Data Supplement ZIP (or the separate reference-source ZIP supplied
   with this refactor). Set `PYTHONPATH` to its **parent directory**, not to the
   `droidrun/` directory itself. Run `python -c 'import droidrun; print(droidrun.__file__)'`
   to verify that the customized tree is loaded.
3. Configure `config.yaml` with your own model endpoint/key. The adapter sets the
   device serial if supplied and assumes Portal has already been prepared.

```python
from execdroid import AEPLibrary
from integrations.droidrun import DroidRunExplorer

explorer = DroidRunExplorer("config.yaml", device_serial="emulator-5554")
library = AEPLibrary(device_serial="emulator-5554", explorer=explorer,
                     llm_api_key="YOUR_KEY", llm_api_base="YOUR_ENDPOINT")
# In an async function:
# result, tokens, latency = await library.execute(query, enable_error_correction=True)
```

Recovery continues from the device's current state. Successful recovery records
its trajectory and `memory.json` using the existing library logic; the returned
`ExecutionResult` still describes the original AEP attempt. This refactor does
not introduce automatic recompilation, which remains a separate lifecycle task.

Legacy baseline commands (`python main.py ...`) delegate to
`benchmarks.androidworld.baselines.droidrun.cli`. Baseline and time-analysis dependencies
are intentionally separate from ExecDroid's runtime dependencies. Do not place
the optional source tree back under ExecDroid's root when verifying independence.

# ExecDroid core

The core implements Agentic Execution Programs (AEPs): parameterized executable task abstractions with state constraints and structured control flow. See the [root README](../README.md) for installation, model resources and runnable examples.

| Module | Responsibility |
| --- | --- |
| `core/` | AEP representation, parameters and conditions |
| `trajectory/` | Load and merge interaction trajectories |
| `generator/` | Generate AEP metadata, workflows and scripts |
| `corrector/` | Refine AEP metadata and scripts |
| `library/` | Index, retrieve, instantiate and manage AEPs |
| `execution/` | State-aware execution and execution results |
| `analysis/` | UI-state similarity |
| `agent/` | Recovery context and supporting agents |
| `device/android/` | Independent Android device backend |
| `device/ios/` | Reserved; not implemented |
| `interfaces/` | External Explorer protocol |
| `utils/` | Embeddings, keyword extraction and OCR |

Core code does not import DroidRun or AndroidWorld. External integrations and benchmark-specific evaluation live outside the core. Public entry points include `AEPLibrary`, `AEPExecutor`, `AEPGenerator` and the `Explorer` protocol. The release contains workflow and reasoning assets; the existence of additional abstraction levels in the API is not a claim that arbitrary composition is implemented.

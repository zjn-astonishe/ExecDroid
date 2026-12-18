"""Reference adapter for the customized research version of DroidRun."""
from pathlib import Path
from execdroid.interfaces import ExplorationResult


class DroidRunExplorer:
    def __init__(self, config_path: str | Path = "./config/config.yaml", device_serial: str | None = None):
        self.config_path = Path(config_path)
        self.device_serial = device_serial

    async def explore(self, query: str, context: str | None = None) -> ExplorationResult:
        # Only needed when an exploration is actually requested.
        try:
            from droidrun import DroidAgent
            from droidrun.config_manager import ConfigLoader
        except ImportError as exc:
            raise RuntimeError("Install the optional reference Explorer; see integrations/droidrun/README.md") from exc
        config = ConfigLoader().load(str(self.config_path))
        if self.device_serial is not None:
            config.device.serial = self.device_serial
        agent = DroidAgent(query, config)
        if context is not None:
            agent.shared_state.knowledge = context
        result = await agent.run()
        structured = getattr(result, "structured_output", None)
        values = structured.model_dump(mode="json") if hasattr(structured, "model_dump") else (
            structured if isinstance(structured, dict) else None
        )
        return ExplorationResult(
            success=bool(result.success),
            trajectory_path=getattr(result, "trajectory_path", None),
            error=None if result.success else getattr(result, "reason", None),
            return_values=values if result.success else None,
            message=getattr(result, "reason", None) if result.success else None,
        )

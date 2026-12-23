"""Compile one executable AEP from a successful trajectory."""
from pathlib import Path
from typing import Any, Dict, Optional

from execdroid.core.aep import AEP
from execdroid.generator.metadata_generator import MetadataGenerator
from execdroid.trajectory.loader import TrajectoryLoader


class AEPGenerator:
    def __init__(self, llm_api_key: str, llm_api_base: str,
                 llm_model: str = "gpt-4", embedding_model: Optional[Any] = None):
        self.metadata_generator = MetadataGenerator(llm_api_key, llm_api_base, llm_model)

    async def generate_aep(self, trajectory_path: str,
                           task_description: Optional[str] = None) -> AEP:
        loader = TrajectoryLoader(Path(trajectory_path), use_ocr=False)
        trajectory = loader.load_trajectory()
        goal = task_description or loader.get_goal(trajectory)
        events = trajectory["events"]
        examples = loader.load_action_examples(events)
        if not examples:
            raise ValueError(f"No actions in trajectory: {trajectory_path}")
        app = loader.load_application_info(events)
        condition = loader.load_boundary_conditions()
        # The entire reusable specification and high-level plan come from one call.
        metadata = await self.metadata_generator.generate_metadata(goal, examples)
        name = metadata["name"]
        aep = AEP(name=name, description=metadata["description"],
                   app=app, action_examples=examples, tags=set(metadata["tags"]),
                   parameters=metadata["parameters"], returns_value=metadata["returns_value"],
                   plan=metadata["plan"], history=[goal] if goal else [],
                   script_path=f"{name}/{name}.py", condition=condition)
        # Transient script prompt context, excluded from AEP.to_dict().
        aep._script_ui_elements = loader.script_ui_elements
        return aep

    @staticmethod
    def save_aep(aep: AEP, documents_path: str) -> Path:
        directory = Path(documents_path) / aep.name
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "aep.json"
        aep.save(str(path))
        return path

    async def save_aeps(self, trajectory_path: str, output_dir: str,
                        task_description: Optional[str] = None) -> Dict[str, Any]:
        """Generate and save the specification; use AEPLibrary for complete compilation."""
        aep = await self.generate_aep(trajectory_path, task_description)
        path = self.save_aep(aep, Path(output_dir) / "documents")
        return {"aep": aep, "saved_files": [str(path)], "errors": []}


async def generate_aeps_from_trajectory(
    trajectory_path: str, output_dir: str, task_description: Optional[str] = None,
    llm_api_key: Optional[str] = None, llm_api_base: Optional[str] = None,
    llm_model: str = "gpt-4",
) -> Dict[str, Any]:
    generator = AEPGenerator(llm_api_key, llm_api_base, llm_model)
    return await generator.save_aeps(trajectory_path, output_dir, task_description)

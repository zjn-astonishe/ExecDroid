"""Compile one executable AEP from a successful trajectory."""
from pathlib import Path
from typing import Any, Dict, Optional

from execdroid.core.aep import AEP
from execdroid.core.condition import AEPCondition, ScreenCondition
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
        ui_states, _ = loader.load_all_ui_states()
        subgoals = loader.load_subgoals(trajectory["events"], ui_states)
        if not subgoals:
            raise ValueError(f"No actions in trajectory: {trajectory_path}")
        examples = [{"description": step.description, "action": step.action} for step in subgoals]
        metadata = await self.metadata_generator.generate_metadata(goal, examples)
        name = metadata["name"]
        app = {key: list(dict.fromkeys(step.app_state[key] for step in subgoals))
               for key in ("package_name", "activity_name")}
        # Preserve the existing condition extraction policy; verification is a separate change.
        condition = AEPCondition(
            precondition=ScreenCondition.from_dict(subgoals[0].app_state),
            postcondition=ScreenCondition.from_dict(subgoals[-1].app_state),
        )
        return AEP(name=name, description=metadata["description"],
                   app=app, action_examples=examples, tags=set(metadata["tags"]),
                   parameters=metadata["parameters"], returns_value=metadata["returns_value"],
                   plan=metadata["plan"], history=[goal] if goal else [],
                   script_path=f"{name}/{name}.py", condition=condition)

    @staticmethod
    def save_aep(aep: AEP, documents_path: str) -> Path:
        directory = Path(documents_path) / aep.name
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "aep.json"
        aep.save(str(path))
        aep.condition.save_condition(str(directory))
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

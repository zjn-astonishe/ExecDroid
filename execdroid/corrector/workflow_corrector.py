"""
Executable AEP correction.

Refines AEPs based on execution feedback and errors.
"""

import logging

from execdroid.core.aep import AEP
from execdroid.corrector.metadata_corrector import MetadataCorrector
from execdroid.trajectory.loader import TrajectoryLoader

logger = logging.getLogger("ExecDroid.corrector.workflow_corrector")


class WorkflowCorrector:
    """Correct AEPs based on execution feedback."""
    
    def __init__(
        self,
        llm_api_key: str,
        llm_api_base: str,
        llm_model: str = "gpt-4",
    ):
        self.metadata_corrector = MetadataCorrector(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model
        )

    async def correct_workflow_aep(
        self,
        aep: AEP,
        trajectory_path: str,
    ) -> AEP:
        """Correct a workflow aep based on execution errors."""
        logger.debug(f"Correcting workflow aep: {aep.name}")

        loader = TrajectoryLoader(trajectory_path)
        trajectory = loader.load_trajectory()
        memory = loader.load_memory()
        ui_states, final_ui_state = loader.load_all_ui_states()
        subgoals = loader.load_subgoals(trajectory['events'], ui_states)
        logger.debug(f"Loaded {len(subgoals)} subgoals")

        if not subgoals:
            logger.warning(f"No subgoals found in trajectory: {trajectory_path}")
            return None

        workflow = []
        
        for subgoal in subgoals:
            tmp = {
                "description": subgoal.description,
                "action": subgoal.action,
            }
            workflow.append(tmp)
        
        original = aep.to_dict()
        current_metadata = {key: original[key] for key in
                            ("name", "description", "tags", "parameters", "returns_value", "plan")}
        query = memory.get("query", "")
        corrected_metadata = await self.metadata_corrector.refine_metadata(current_metadata, query, workflow)
        history = list(aep.history)
        if query and query not in history:
            history.append(query)
        name = corrected_metadata["name"]
        corrected_aep = AEP(
            name=name,
            description=corrected_metadata["description"],
            app=aep.app, action_examples=workflow,
            parameters=corrected_metadata["parameters"],
            tags=set(corrected_metadata["tags"]),
            returns_value=corrected_metadata["returns_value"],
            version=str(round(float(aep.version) + 0.1, 1)),
            condition=aep.condition, history=history,
            plan=corrected_metadata["plan"],
            script_path=f"{name}/{name}.py",
        )

        logger.debug(
            f"Corrected workflow aep '{corrected_aep.name}' "
            f"({len(corrected_aep.parameters)} parameters)"
        )

        return corrected_aep

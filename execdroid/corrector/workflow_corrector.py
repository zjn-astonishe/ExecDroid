"""
Workflow and reasoning aep correction.

Refines workflow and reasoning aeps based on execution feedback and errors.
"""

import logging

from execdroid.core.aep import AEP, AEPLevel
from execdroid.corrector.metadata_corrector import MetadataCorrector
from execdroid.trajectory.loader import TrajectoryLoader

logger = logging.getLogger("ExecDroid.corrector.workflow_corrector")


class WorkflowCorrector:
    """Correct workflow and reasoning aeps based on execution feedback."""
    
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
        if aep.aep_level != AEPLevel.WORKFLOW:
            raise ValueError(f"Expected WORKFLOW aep, got {aep.aep_level}")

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
        
        # Extract current metadata
        current_metadata = {
            "name": aep.name,
            "description": aep.description,
            "parameters": aep.parameters,
            "tags": aep.tags,
            "returns_value": aep.returns_value,
        }
        corrected_metadata = await self.metadata_corrector.correct_workflow_metadata(current_metadata, memory.get("query", ""))
        query = memory.get("query", "")
        if query not in aep.history:
            aep.history.append(query)
        print(f"aep name: {aep.name}, aep script: {aep.script_path}")
        corrected_aep = AEP(
            name=aep.name,  # Use original aep name instead of corrected metadata
            description=corrected_metadata["description"],
            aep_level=AEPLevel.WORKFLOW,
            app=aep.app,
            action_examples=workflow,  # Keep original workflow steps
            parameters=corrected_metadata["parameters"],
            tags=aep.tags,
            returns_value=corrected_metadata.get("returns_value", []),
            version=str(float(aep.version) + 0.1),
            dependencies=aep.dependencies,
            condition=aep.condition,  # Keep original condition
            history=aep.history,
            plan=aep.plan,
            script_path=aep.script_path,
        )

        logger.debug(
            f"Corrected workflow aep '{corrected_aep.name}' "
            f"({len(corrected_aep.parameters)} parameters)"
        )

        return corrected_aep
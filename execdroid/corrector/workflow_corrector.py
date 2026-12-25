"""
Executable AEP correction.

Refines AEPs based on execution feedback and errors.
"""

import logging

from execdroid.core.aep import AEP
from execdroid.core.condition import AEPCondition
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
        workflow = loader.load_action_examples(trajectory["events"])
        logger.debug(f"Loaded {len(workflow)} action examples")
        completion = next((event for event in reversed(trajectory["events"])
                           if event.get("type") == "ManagerPlanDetailsEvent"), {})
        # A read-only recovery can succeed without another GUI action.
        if not workflow and completion.get("success") is not True:
            logger.warning(f"No actions found in trajectory: {trajectory_path}")
            return None

        original = aep.to_dict()
        current_metadata = {key: original[key] for key in
                            ("name", "description", "tags", "parameters", "returns_value", "plan")}
        query = memory.get("query", "")
        corrected_metadata = await self.metadata_corrector.refine_metadata(current_metadata, query, workflow)
        history = list(aep.history)
        if query and query not in history:
            history.append(query)
        name = corrected_metadata["name"]
        # A correction can start at the failure point, not the original start.
        # Only replace the postcondition with a usable observation from a
        # trajectory that explicitly reports successful completion.
        postcondition = aep.condition.postcondition
        if completion.get("success") is True:
            observed = loader.load_boundary_conditions()
            if observed.postcondition is not None:
                postcondition = observed.postcondition
        condition = AEPCondition(precondition=aep.condition.precondition,
                                 postcondition=postcondition)
        corrected_aep = AEP(
            name=name,
            description=corrected_metadata["description"],
            app=aep.app, action_examples=workflow,
            parameters=corrected_metadata["parameters"],
            tags=set(corrected_metadata["tags"]),
            returns_value=corrected_metadata["returns_value"],
            version=str(round(float(aep.version) + 0.1, 1)),
            condition=condition, history=history,
            plan=corrected_metadata["plan"],
            script_path=f"{name}/{name}.py",
        )

        # Reuse the same transient locator evidence as initial compilation.
        corrected_aep._script_ui_elements = getattr(loader, "script_ui_elements", None)

        logger.debug(
            f"Corrected workflow aep '{corrected_aep.name}' "
            f"({len(corrected_aep.parameters)} parameters)"
        )

        return corrected_aep

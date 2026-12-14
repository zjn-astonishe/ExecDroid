"""
Workflow and reasoning aep generation.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from execdroid.core.aep import AEP, AEPLevel
from execdroid.core.condition import ScreenCondition, AEPCondition
from execdroid.trajectory.loader import TrajectoryLoader
from execdroid.generator.metadata_generator import MetadataGenerator

logger = logging.getLogger("ExecDroid.generator.workflow_generator")


class WorkflowGenerator:
    """Generate workflow and reasoning aeps."""
    
    def __init__(
        self,
        llm_api_key: str,
        llm_api_base: str,
        llm_model: str = "gpt-4",
    ):
        self.metadata_generator = MetadataGenerator(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model
        )
        self._existing_names = set()

    async def _ensure_unique_name(self, base_name: str) -> str:
        """Ensure the aep name is unique."""
        if base_name not in self._existing_names:
            self._existing_names.add(base_name)
            return base_name
        
        counter = 1
        while True:
            new_name = f"{base_name}_{counter}"
            if new_name not in self._existing_names:
                self._existing_names.add(new_name)
                return new_name
            counter += 1

    async def generate_workflow_aep(
        self,
        aep_name: str,
        tags: List[str],
        trajectory_path: str,
        task_description: Optional[str] = None,
    ) -> Optional[AEP]:
        """Generate a workflow aep from a sequence of composite aeps."""
        try:
            loader = TrajectoryLoader(Path(trajectory_path), use_ocr=False)
            trajectory = loader.load_trajectory()
            ui_states, final_ui_state = loader.load_all_ui_states()
            subgoals = loader.load_subgoals(trajectory['events'], ui_states)
            logger.debug(f"Loaded {len(subgoals)} subgoals")

            if not subgoals:
                logger.warning(f"No subgoals found in trajectory: {trajectory_path}")
                return None

            pkgs = []
            apps = []
            workflow = []
            
            for subgoal in subgoals:
                tmp = {
                    "description": subgoal.description,
                    "action": subgoal.action,
                }
                pkg = subgoal.app_state["package_name"]
                app = subgoal.app_state["activity_name"]

                workflow.append(tmp)
                if pkg not in pkgs:
                    pkgs.append(pkg)
                if app not in apps:
                    apps.append(app)

            workflow_metadata = await self.metadata_generator.generate_workflow_metadata(aep_name, task_description)
            # unique_name = await self._ensure_unique_name(aep_name)
            unique_name = aep_name
            
            # Create the aep with initialized condition
            workflow_aep = AEP(
                name=unique_name,
                description=workflow_metadata["description"],
                aep_level=AEPLevel.WORKFLOW,
                action_examples=workflow,
                parameters=workflow_metadata["parameters"],
                dependencies=[],
                tags=set(tags),
                app={"package_name": pkgs, "activity_name": apps},
                history=[task_description] if task_description else [],
                condition=AEPCondition()  # Initialize with empty AEPCondition
            )
            
            # Now safely set the precondition and postcondition
            workflow_aep.condition.precondition = ScreenCondition.from_dict(subgoals[0].app_state)
            workflow_aep.condition.postcondition = ScreenCondition.from_dict(subgoals[-1].app_state)

            logger.debug(
                f"Generated workflow aep '{workflow_aep.name}' with {len(workflow)} actions, "
                f"{len(workflow_metadata['parameters'])} parameters"
            )

            return workflow_aep
        except Exception as e:
            logger.error(f"Failed to generate workflow aep from {trajectory_path}: {e}", exc_info=True)
            return None

    async def generate_reasoning_aep(
        self,
        merged_result: Dict[str, Any],
        task_description: Optional[str] = None,
    ) -> Optional[AEP]:
        """Generate a reasoning aep from merged trajectory result."""
        try:
            # Extract steps from merged_result to use as reasoning data
            steps = merged_result.get("steps", [])
            
            if not steps:
                logger.warning("No steps found in merged result")
                return None
            
            # Pass both reasoning_data (steps) and task_description to the metadata generator
            merged_metadata = await self.metadata_generator.generate_reasoning_metadata(steps, task_description)
            unique_name = await self._ensure_unique_name(merged_metadata["name"])
            # unique_name = merged_metadata["name"]

            reasoning_aep = AEP(
                name=unique_name,
                description=merged_metadata["description"],
                aep_level=AEPLevel.REASONING,
                action_examples=steps,  # Use the steps from merged result
                parameters=[],  # Reasoning aeps typically don't have parameters
                dependencies=[],
                tags=set(merged_metadata.get("tags", [])),
                app={"package_name": ["unknown"], "activity_name": ["unknown"]},  # Placeholder values
                history=[task_description] if task_description else [],
                plan=merged_metadata.get("plan", ""),  # Add plan field for reasoning aeps
                condition=AEPCondition()  # Initialize with empty AEPCondition
            )

            # Set postcondition if available - need to construct proper dict with all required fields
            final_ui_state = merged_result.get("final_ui_state")
            if final_ui_state:
                # Get the last step's app_state to extract package_name and activity_name
                last_step = steps[-1]
                app_state = last_step.get("app_state", {})
                
                # Construct complete postcondition dict
                # Handle case where final_ui_state might be a list or dict
                if isinstance(final_ui_state, list):
                    # final_ui_state is just the UI elements list
                    final_app_state = {
                        "package_name": app_state.get("package_name", "unknown"),
                        "activity_name": app_state.get("activity_name", "unknown"),
                        "screen_width": app_state.get("screen_width", 0),
                        "screen_height": app_state.get("screen_height", 0),
                        "ui_state": final_ui_state
                    }
                else:
                    # final_ui_state is already a complete dict
                    final_app_state = final_ui_state
                
                reasoning_aep.condition.postcondition = ScreenCondition.from_dict(final_app_state)

            logger.debug(f"Generated reasoning aep '{reasoning_aep.name}' with reasoning logic")

            return reasoning_aep
        except Exception as e:
            logger.error(f"Failed to generate reasoning aep: {e}", exc_info=True)
            return None

"""
Composite aep generation from merged trajectory groups.
"""

import logging
from pathlib import Path
from typing import Any, Dict, List

from execdroid.core.aep import AEP, AEPLevel
from execdroid.core.condition import ScreenCondition
from execdroid.trajectory.merger import TrajectoryMerger
from execdroid.generator.metadata_generator import MetadataGenerator

logger = logging.getLogger("ExecDroid.generator.subaep_generator")


class SubAEPGenerator:
    """Generate composite aeps from merged groups."""
    
    def __init__(
        self,
        llm_api_key: str,
        llm_api_base: str,
        llm_model: str = "gpt-4",
        embedding_model: Any = None,
    ):
        self.merger = TrajectoryMerger(
            embedding_model=embedding_model,
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model
        )
        self.metadata_generator = MetadataGenerator(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model
        )
        self._existing_names = set()

    async def _ensure_unique_name(self, base_name: str) -> str:
        """Ensure the aep name is unique by appending a counter if needed."""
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

    async def generate_subaep(
        self,
        merged_group: Dict[str, Any],
        group_index: int,
    ) -> AEP:
        """Generate a composite aep from a merged group of atomic operations."""
        steps = merged_group.get("steps", [])
        if not steps:
            raise ValueError(f"Group {group_index}: Merged group contains no steps")

        logger.debug(f"Group {group_index}: Processing {len(steps)} steps")

        step_actions_list = []
        for step_idx, step in enumerate(steps):
            if "step" in step:
                continue
            
            step_data = step
            description = step_data.get("description", "")
            action = step_data.get("action")

            if not description and not action:
                logger.warning(f"Group {group_index}, step {step_idx}: No description or action")
                continue
            
            step_actions_list.append({
                "description": description,
                "action": action,
            })

        aep_metadata = await self.metadata_generator.generate_subaep_metadata(
            step_actions_list, group_index
        )

        app_state = merged_group.get("app_state", {})
        app_context = {
            "package_name": app_state.get("package_name", "unknown_package"),
            "activity_name": app_state.get("activity_name", "unknown_activity"),
        }

        unique_name = await self._ensure_unique_name(aep_metadata["name"])
        aep = AEP(
            name=unique_name,
            description=aep_metadata["description"],
            aep_level=AEPLevel.COMPOSITE,
            app=app_context,
            action_examples=step_actions_list,
            parameters=aep_metadata.get("parameters", []),
            tags=set(aep_metadata.get("tags", [])),
            returns_value=aep_metadata.get("returns_value", []),
        )

        logger.debug(
            f"Generated composite aep '{aep.name}' with {len(step_actions_list)} actions, "
            f"{len(aep.parameters)} parameters"
        )

        return aep

    async def generate_subaeps(
        self, 
        trajectory_path: str
    ) -> Dict[str, Any]:
        """Generate composite aeps from merged groups in the trajectory."""
        logger.debug(f"Generating subaeps from trajectory: {trajectory_path}")

        try:
            merged_result = await self.merger.process_trajectory(trajectory_path)
        except Exception as e:
            logger.error(f"Failed to process trajectory: {e}")
            raise

        steps = merged_result.get("steps", [])
        final_ui_state = merged_result.get("final_ui_state", {})
        
        if not steps:
            raise ValueError("No steps found in merged trajectory")

        logger.debug(f"Found {len(steps)} merged groups")

        aeps_set = []
        errors = []

        for i, step in enumerate(steps):
            try:
                step_type = step.get("type", "unknown")
                logger.debug(f"Processing group {i} of type '{step_type}'")
                app_state = step.get("app_state", {})

                index = len(aeps_set)
                if index > 0:
                    aeps_set[index-1].condition.postcondition = ScreenCondition.from_dict(app_state)

                if step_type == "merged":
                    step_data = step.get("steps", [])
                    if not step_data:
                        error_msg = f"Group {i}: Merged group has no steps"
                        logger.warning(error_msg)
                        errors.append({"group_index": i, "error": error_msg})
                        continue

                    logger.debug(f"Group {i}: Processing merged group with {len(step_data)} steps")
                    aep = await self.generate_subaep(
                        {"steps": step_data, "app_state": app_state}, 
                        i
                    )
                    aep.condition.precondition = ScreenCondition.from_dict(app_state)
                    if index > 0:
                        aep.dependencies.append(aeps_set[index - 1].name)
                    aeps_set.append(aep)
                    
                elif step_type == "standalone":
                    logger.debug(f"Group {i}: Skip standalone step")
                    continue
                else:
                    error_msg = f"Group {i}: Unknown step type '{step_type}'"
                    logger.warning(error_msg)
                    errors.append({"group_index": i, "error": error_msg})

            except ValueError as e:
                error_msg = f"Group {i}: Validation error - {str(e)}"
                logger.warning(error_msg)
                errors.append({"group_index": i, "error": error_msg})
            except Exception as e:
                error_msg = f"Group {i}: Unexpected error - {str(e)}"
                logger.error(error_msg, exc_info=True)
                errors.append({"group_index": i, "error": error_msg})

        if aeps_set:
            final_aep = aeps_set[-1]
            final_app_state = {
                "package_name": final_aep.app["package_name"],
                "activity_name": final_aep.app["activity_name"],
                "ui_state": final_ui_state
            }
            aeps_set[-1].condition.postcondition = ScreenCondition.from_dict(final_app_state)
            
        logger.debug(f"Generated {len(aeps_set)} composite aeps (with {len(errors)} errors)")

        if errors:
            logger.warning(f"Encountered {len(errors)} errors during aep generation:")
            for error in errors:
                logger.warning(f"  - {error['error']}")

        return {
            "aeps_set": aeps_set,
            "merged_groups": steps,
            "final_ui_state": final_ui_state,
            "errors": errors,
        }

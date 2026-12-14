"""
AEP generator for creating composite and workflow aeps from trajectories.

This module coordinates the generation of aeps at different levels:
1. Composite aeps from merged groups
2. Workflow aeps from complete task sequences
3. Reasoning aeps from execution patterns
"""

import json
import logging
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

from execdroid.core.aep import AEP
from execdroid.generator.subaep_generator import SubAEPGenerator
from execdroid.generator.workflow_generator import WorkflowGenerator

logger = logging.getLogger("ExecDroid.generator.aep_generator")


class AEPGenerator:
    """
    Main aep generator coordinating all aep generation processes.
    
    Orchestrates:
    - Composite aep generation (SubAEPGenerator)
    - Workflow aep generation (WorkflowGenerator)
    - Reasoning aep generation (WorkflowGenerator)
    """
    
    def __init__(
        self,
        llm_api_key: str,
        llm_api_base: str,
        llm_model: str = "gpt-4",
        embedding_model: Optional[Any] = None,
    ):
        """Initialize the aep generator with required dependencies."""
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model
        
        self.subaep_generator = SubAEPGenerator(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model,
            embedding_model=embedding_model
        )
        
        self.workflow_generator = WorkflowGenerator(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model
        )

    async def _generate_aeps(
        self,
        trajectory_path: str,
        task_description: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Complete pipeline: Generate composite, workflow, and reasoning aeps from trajectory."""
        
        logger.info(f"\nStarting aep generation from trajectory: {trajectory_path}")
        errors = []

        # Step 1: Process trajectory to get merged result (subgoal segmentation)
        logger.info("Step 1: Processing trajectory and merging subgoals...")
        try:
            merged_result = await self.subaep_generator.merger.process_trajectory(trajectory_path)
            merged_groups = merged_result.get("steps", [])
            final_ui_state = merged_result.get("final_ui_state", {})
            logger.info(f"Merged trajectory into {len(merged_groups)} groups")
        except Exception as e:
            error_msg = f"Failed to process trajectory: {str(e)}"
            logger.error(error_msg)
            raise

        # Step 2: Generate reasoning aep from merged result
        reasoning_aep = None
        logger.info("Step 2: Generating reasoning aep...")
        try:
            reasoning_aep = await self.workflow_generator.generate_reasoning_aep(
                merged_result, 
                task_description
            )
            if reasoning_aep:
                logger.info(f"Generated reasoning aep: {reasoning_aep.name}")
            else:
                logger.warning("Failed to generate reasoning aep, got None")
        except Exception as e:
            error_msg = f"Failed to generate reasoning aep: {str(e)}"
            logger.warning(error_msg)
            errors.append({"error": error_msg})

        # Step 3: Generate composite aeps from merged groups
        # logger.info("Step 3: Generating composite aeps from merged groups...")
        aeps_set = []
        # try:
        #     for i, step in enumerate(merged_groups):
        #         try:
        #             step_type = step.get("type", "unknown")
        #             logger.debug(f"Processing group {i} of type '{step_type}'")
        #             app_state = step.get("app_state", {})

        #             index = len(aeps_set)
        #             if index > 0:
        #                 from execdroid.core.condition import ScreenCondition
        #                 aeps_set[index-1].condition.postcondition = ScreenCondition.from_dict(app_state)

        #             if step_type == "merged":
        #                 step_data = step.get("steps", [])
        #                 if not step_data:
        #                     error_msg = f"Group {i}: Merged group has no steps"
        #                     logger.warning(error_msg)
        #                     errors.append({"group_index": i, "error": error_msg})
        #                     continue

        #                 logger.debug(f"Group {i}: Processing merged group with {len(step_data)} steps")
        #                 aep = await self.subaep_generator.generate_subaep(
        #                     {"steps": step_data, "app_state": app_state}, 
        #                     i
        #                 )
        #                 from execdroid.core.condition import ScreenCondition
        #                 aep.condition.precondition = ScreenCondition.from_dict(app_state)
        #                 if index > 0:
        #                     aep.dependencies.append(aeps_set[index - 1].name)
        #                 aeps_set.append(aep)
                        
        #                 # Add to reasoning aep dependencies if it exists
        #                 if reasoning_aep:
        #                     reasoning_aep.dependencies.append(aep.name)
                        
        #             elif step_type == "standalone":
        #                 logger.debug(f"Group {i}: Skip standalone step")
        #                 continue
        #             else:
        #                 error_msg = f"Group {i}: Unknown step type '{step_type}'"
        #                 logger.warning(error_msg)
        #                 errors.append({"group_index": i, "error": error_msg})

        #         except ValueError as e:
        #             error_msg = f"Group {i}: Validation error - {str(e)}"
        #             logger.warning(error_msg)
        #             errors.append({"group_index": i, "error": error_msg})
        #         except Exception as e:
        #             error_msg = f"Group {i}: Unexpected error - {str(e)}"
        #             logger.error(error_msg, exc_info=True)
        #             errors.append({"group_index": i, "error": error_msg})

        #     # Set final postcondition
        #     if aeps_set:
        #         from execdroid.core.condition import ScreenCondition
        #         final_aep = aeps_set[-1]
        #         final_app_state = {
        #             "package_name": final_aep.app["package_name"],
        #             "activity_name": final_aep.app["activity_name"],
        #             "ui_state": final_ui_state
        #         }
        #         aeps_set[-1].condition.postcondition = ScreenCondition.from_dict(final_app_state)
                
        #     logger.info(f"Generated {len(aeps_set)} composite aeps")
            
        # except Exception as e:
        #     logger.error(f"Failed to generate composite aeps: {e}")
        #     raise

        # Generate workflow aep
        workflow_aep = None
        try:
            workflow_aep = await self.workflow_generator.generate_workflow_aep(
                reasoning_aep.name, reasoning_aep.tags, trajectory_path, task_description
            )
            if workflow_aep:  # Only process if workflow_aep is not None
                logger.debug(f"Generated workflow aep: {workflow_aep.name}")
            else:
                logger.warning("Failed to generate workflow aep, got None")
        except Exception as e:
            error_msg = f"Failed to generate workflow aep: {str(e)}"
            logger.error(error_msg, exc_info=True)
            errors.append({"error": error_msg})

        # Set script paths
        if workflow_aep:
            for aep in aeps_set:
                aep.script_path = f"{workflow_aep.name}/{aep.name}.py"
                workflow_aep.dependencies.append(aep.name)
            
            workflow_aep.script_path = f"{workflow_aep.name}/{workflow_aep.name}.py"
            
            if reasoning_aep:
                reasoning_aep.script_path = f"{workflow_aep.name}/{reasoning_aep.name}.py"

        return {
            "aeps_set": aeps_set,
            "workflow_aep": workflow_aep,
            "reasoning_aep": reasoning_aep,
            "merged_groups": merged_groups,
            "errors": errors,
        }
        
    async def save_aeps(
        self, 
        trajectory_path: str,
        output_dir: str,
        task_description: str,
    ) -> Dict[str, Any]:
        """Generate and save all aeps to disk."""
        result = await self._generate_aeps(
            trajectory_path=trajectory_path, 
            task_description=task_description,
        )
        output_path = Path(output_dir)
        saved_files = []

        # Save composite aeps
        for aep in result["aeps_set"]:
            package_name = aep.app.get("package_name", "unknown_package")
            clean_package = package_name.replace(" ", "_").replace("/", "_").replace(".", "_")
            
            aep_dir = output_path / "documents" / "composite" / clean_package / aep.name
            aep_dir.mkdir(parents=True, exist_ok=True)
            
            file_path = aep_dir / "aep.json"
            aep.save(str(file_path))
            saved_files.append(str(file_path))
            aep.condition.save_condition(str(aep_dir))

        # Save workflow aep
        if result["workflow_aep"]:
            workflow_dir = output_path / "documents" / "workflow" / result['workflow_aep'].name
            workflow_dir.mkdir(parents=True, exist_ok=True)
            
            file_path = workflow_dir / "aep.json"
            logger.info(f"Saving workflow aep: {result['workflow_aep']}")
            
            result["workflow_aep"].save(str(file_path))
            result["workflow_aep"].condition.save_condition(str(workflow_dir))
            saved_files.append(str(file_path))

        # Save reasoning aep
        if result["reasoning_aep"]:
            reasoning_dir = output_path / "documents" / "reasoning" / result['reasoning_aep'].name
            reasoning_dir.mkdir(parents=True, exist_ok=True)
            
            file_path = reasoning_dir / "aep.json"
            logger.info(f"Saving reasoning aep: {result['reasoning_aep'].name}")
            
            result["reasoning_aep"].save(str(file_path))
            saved_files.append(str(file_path))

        logger.debug(f"Saved {len(saved_files)} aeps to {output_dir}")

        return {**result, "saved_files": saved_files}

async def generate_aeps_from_trajectory(
    trajectory_path: str,
    output_dir: str,
    task_description: Optional[str] = None,
    llm_api_key: Optional[str] = None,
    llm_api_base: Optional[str] = None,
    llm_model: str = "gpt-4",
) -> Dict[str, Any]:
    """Convenience function to generate aeps from a trajectory."""
    
    generator = AEPGenerator(
        llm_api_key=llm_api_key,
        llm_api_base=llm_api_base,
        llm_model=llm_model,
    )

    return await generator.save_aeps(
        trajectory_path=trajectory_path,
        output_dir=output_dir,
        task_description=task_description or "",
    )


async def generate_reasoning_aep_from_merged(
    merged_trajectory_path: str,
    output_dir: str,
    task_description: Optional[str] = None,
    llm_api_key: Optional[str] = None,
    llm_api_base: Optional[str] = None,
    llm_model: str = "gpt-4",
) -> AEP:
    """Generate only reasoning-level aep from existing merged_trajectory.json."""
    merged_path = Path(merged_trajectory_path)
    if not merged_path.exists():
        raise FileNotFoundError(f"Merged trajectory not found: {merged_trajectory_path}")
    
    with open(merged_path, 'r', encoding='utf-8') as f:
        merged_result = json.load(f)
    
    logger.info(f"Loaded merged trajectory from: {merged_trajectory_path}")
    
    workflow_generator = WorkflowGenerator(
        llm_api_key=llm_api_key,
        llm_api_base=llm_api_base,
        llm_model=llm_model,
    )
    
    try:
        reasoning_aep = await workflow_generator.generate_reasoning_aep(
            merged_result,
            task_description
        )
        if not reasoning_aep:
            raise Exception("Failed to generate reasoning aep, received None")
        logger.info(f"Generated reasoning aep: {reasoning_aep.name}")
    except Exception as e:
        logger.error(f"Failed to generate reasoning aep: {e}")
        raise
    
    output_path = Path(output_dir)
    reasoning_dir = output_path / "documents" / "reasoning" / reasoning_aep.name
    reasoning_dir.mkdir(parents=True, exist_ok=True)
    
    file_path = reasoning_dir / "aep.json"
    reasoning_aep.save(str(file_path))
    logger.info(f"Saved reasoning aep to: {file_path}")
    
    return reasoning_aep


async def batch_generate_reasoning_aeps(
    trajectories_base_dir: str = "output/trajectories",
    output_dir: str = "output/aeps",
    llm_api_key: Optional[str] = None,
    llm_api_base: Optional[str] = None,
    llm_model: str = "gpt-4",
) -> Dict[str, Any]:
    """Batch generate reasoning aeps from all trajectories with merged_trajectory.json."""
    base_path = Path(trajectories_base_dir)
    if not base_path.exists():
        raise FileNotFoundError(f"Trajectories directory not found: {trajectories_base_dir}")
    
    trajectory_dirs = []
    for item in base_path.iterdir():
        if item.is_dir():
            merged_file = item / "merged_trajectory.json"
            if merged_file.exists():
                trajectory_dirs.append(item)
    
    if not trajectory_dirs:
        logger.warning(f"No trajectories with merged_trajectory.json found in {trajectories_base_dir}")
        return {"successful": [], "failed": [], "total": 0}
    
    logger.info(f"Found {len(trajectory_dirs)} trajectories with merged_trajectory.json")
    
    successful = []
    failed = []
    
    for traj_dir in trajectory_dirs:
        traj_name = traj_dir.name
        merged_file = traj_dir / "merged_trajectory.json"
        
        try:
            task_desc = None
            traj_file = traj_dir / "trajectory.json"
            if traj_file.exists():
                with open(traj_file, 'r', encoding='utf-8') as f:
                    traj_data = json.load(f)
                    task_desc = traj_data.get("goal", traj_data.get("task"))
            
            reasoning_aep = await generate_reasoning_aep_from_merged(
                merged_trajectory_path=str(merged_file),
                output_dir=output_dir,
                task_description=task_desc,
                llm_api_key=llm_api_key,
                llm_api_base=llm_api_base,
                llm_model=llm_model,
            )
            
            successful.append(traj_name)
            logger.info(f"✓ {traj_name}: Generated '{reasoning_aep.name}'")
            
        except Exception as e:
            error_msg = str(e)
            failed.append({"trajectory": traj_name, "error": error_msg})
            logger.error(f"✗ {traj_name}: {error_msg}")
    
    logger.info(f"\n{'='*60}")
    logger.info(f"Reasoning AEP Generation Summary")
    logger.info(f"{'='*60}")
    logger.info(f"Total trajectories: {len(trajectory_dirs)}")
    logger.info(f"Successful: {len(successful)}")
    logger.info(f"Failed: {len(failed)}")
    
    if failed:
        logger.info(f"\nFailed trajectories:")
        for fail in failed:
            logger.info(f"  - {fail['trajectory']}: {fail['error']}")
    
    return {
        "successful": successful,
        "failed": failed,
        "total": len(trajectory_dirs),
    }

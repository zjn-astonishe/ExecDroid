"""Refine executable AEP metadata and regenerate its program."""
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from execdroid.core.aep import AEP
from execdroid.corrector.workflow_corrector import WorkflowCorrector
from execdroid.corrector.script_corrector import ScriptCorrector

logger = logging.getLogger("ExecDroid.corrector.aep_corrector")


class AEPCorrector:
    """Coordinate metadata and script correction."""

    def __init__(
        self,
        llm_api_key: str,
        llm_api_base: str,
        llm_model: str = "gpt-4",
    ):
        """Initialize the aep corrector with required dependencies."""
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model
        
        self.workflow_corrector = WorkflowCorrector(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model
        )
        
        self.script_corrector = ScriptCorrector(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model
        )

    async def correct_aep(
        self,
        aep: AEP,
        trajectory_paths: List[str],
    ) -> Dict[str, Any]:
        """
        Correct multiple aeps based on error reports.
        
        Args:
            aep: aep to correct
            goal: goal of the aep
            memory: memory of the aep
            
        Returns:
            Dictionary containing corrected aeps, scripts, and error information
        """
        
        if not trajectory_paths:
            raise ValueError("No corrective trajectories supplied")
        for trajectory_path in trajectory_paths:
            corrected_aep = await self.workflow_corrector.correct_workflow_aep(
                aep=aep,
                trajectory_path=trajectory_path
            )
            if corrected_aep is None:
                raise ValueError("No usable corrective trajectory")
            corrected_script = await self.script_corrector.correct_script(
                aep=corrected_aep,
                trajectory_path=trajectory_path
            )
            aep = corrected_aep

        return {
            "aep": corrected_aep,
            "script": corrected_script,
        }

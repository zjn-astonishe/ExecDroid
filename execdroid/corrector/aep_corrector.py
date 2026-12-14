"""
AEP corrector for refining composite and workflow aeps based on execution feedback.

This module coordinates the correction of aeps at different levels:
1. Composite aeps from execution errors
2. Workflow aeps from runtime feedback
3. Reasoning aeps from execution patterns
4. Script corrections from error analysis
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from execdroid.core.aep import AEP, AEPLevel
from execdroid.corrector.workflow_corrector import WorkflowCorrector
from execdroid.corrector.script_corrector import ScriptCorrector

logger = logging.getLogger("ExecDroid.corrector.aep_corrector")


class AEPCorrector:
    """
    Main aep corrector coordinating all aep correction processes.
    
    Orchestrates:
    - Composite aep correction (SubaepCorrector)
    - Workflow aep correction (WorkflowCorrector)
    - Reasoning aep correction (WorkflowCorrector)
    - Script correction (ScriptCorrector)
    """
    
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
        
        for trajectory_path in trajectory_paths:
            corrected_aep = await self.workflow_corrector.correct_workflow_aep(
                aep=aep,
                trajectory_path=trajectory_path
            )
            corrected_script = await self.script_corrector.correct_script(
                aep=aep,
                trajectory_path=trajectory_path
            )
            
        return {
            "aep": corrected_aep,
            "script": corrected_script,
        }

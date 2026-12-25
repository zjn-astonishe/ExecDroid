"""
Script corrector for refining executable Python code based on execution errors.

This module uses LLM to analyze execution failures and generate corrected
generator functions that fix identified issues.
"""

import re
import json
import logging
from pathlib import Path
from openai import AsyncOpenAI
from typing import List, Optional, Dict, Any

from execdroid.core.aep import AEP
from execdroid.generator.prompts import (
    ATOMIC_ACTION_SIGNATURES, SCRIPT_CORRECTION_PROMPT, function_specification,
)
from execdroid.trajectory.loader import TrajectoryLoader

logger = logging.getLogger("ExecDroid.corrector.script_corrector")


class ScriptCorrector:
    """
    Correct and refine executable Python scripts (generator functions) based on errors.
    """
    
    ATOMIC_ACTION_SIGNATURES = ATOMIC_ACTION_SIGNATURES

    def __init__(
        self,
        llm_api_key: str = None,
        llm_api_base: str = None,
        llm_model: str = "gpt-4",
    ):
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model

        try:
            self.client = AsyncOpenAI(api_key=llm_api_key, base_url=llm_api_base)
        except Exception as e:
            logger.error(f"Failed to initialize AsyncOpenAI client: {e}")
            self.client = None

    async def correct_script(
        self,
        aep: AEP,
        trajectory_path: str,
    ) -> str:
        """Correct a Python generator function based on execution errors."""
        if self.client is None:
            raise RuntimeError("LLM client not initialized. Please provide valid API key and base URL.")

        loader = TrajectoryLoader(trajectory_path)
        memory = loader.load_memory()
        
        try:
            results = memory.get("results")
            results = results if isinstance(results, dict) else {}
            context = results.get("context")
            context = context if isinstance(context, dict) else {}
            observed = memory.get("failure_observation")
            if isinstance(observed, dict) and observed.get("ui_state"):
                failure_state = {"source": "fresh_before_recovery", "state": observed}
            else:
                failure_state = {
                    "source": "last_observed_may_be_stale",
                    "state": context.get("device_state", []),
                }
            system_prompt = SCRIPT_CORRECTION_PROMPT
            payload = {
                "task_description": memory.get("query", ""),
                "function_specification": function_specification(aep),
                "original_script": memory.get("aep_code", ""),
                "error": str(results.get("error", "")),
                "execution_params": memory.get("execution_params", {}),
                "successful_actions": results.get("successful_actions", []),
                "failed_actions": results.get("failed_action", []),
                "corrective_actions": aep.action_examples,
                "device_state_at_failure": failure_state,
            }
            # Use exactly the trajectory-derived locators supplied by normal compilation.
            locators = getattr(aep, "_script_ui_elements", None)
            if locators:
                payload["available_ui_elements"] = locators
            user_prompt = json.dumps(payload, ensure_ascii=False)

            logger.debug("Requesting script correction from LLM")
            response = await self.client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                max_tokens=8192,
            )
            corrected_code = response.choices[0].message.content.strip()
            logger.debug("Received corrected script (%d characters)", len(corrected_code))
            
        except Exception as e:
            logger.error("LLM API call failed during correction: %s", e)
            raise RuntimeError(f"Failed to correct code with LLM: {e}")

        # Remove possible markdown code fences
        corrected_code = re.sub(r'^```python\s*\n?', '', corrected_code, flags=re.MULTILINE)
        corrected_code = re.sub(r'\n?```\s*$', '', corrected_code, flags=re.MULTILINE)

        return corrected_code
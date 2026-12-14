"""
LLM-based Error Correction Agent for ExecDroid (enhanced with aep code & screen state).
"""

import json
import logging
from openai import AsyncOpenAI
from typing import Dict, Any, Optional, List, Tuple
from dataclasses import dataclass
from pathlib import Path

from execdroid.execution.result import ExecutionResult

logger = logging.getLogger("ExecDroid.error_correction.llm")


@dataclass
class CorrectionResult:
    success: bool
    action: Optional[Dict[str, Any]]
    strategy: str          # "retry", "skip", "abort", "replace"
    explanation: str
    error: Optional[str] = None


class LLMErrorCorrectionAgent:
    """
    LLM-powered agent that uses aep source code, failed action, and screen state
    to suggest corrective actions.
    """

    DEFAULT_SYSTEM_PROMPT = """
You are an expert in Android UI automation and error recovery.

You will be given:
1. The query/task description.
2. The full source code of a aep (a Python function that yields actions).
3. The specific action that failed.
4. The error message from that action.
5. The current UI state (accessibility tree elements or screenshot).

Your task: Analyze why the action failed and propose a corrected action or strategy.

Available action types: click, long_press, type, swipe, system_button, wait, open_app, read.

Output **only** valid JSON with these fields:
{
    "strategy": "retry|abort",
    "action": { ... } ,   // only if strategy is "retry"
    "explanation": "brief reasoning"
}

Common failure patterns:
- Element not found: try more robust selector (different resource_id, class_name, or fuzzy text matching).
- Stale UI: suggest waiting or refreshing before retry.
- Swipe/gesture failed: adjust coordinates.
- Typing failed: try clearing first or tapping input field again.

If you cannot correct, set strategy to "abort" and explain why.
Do not output anything else.
"""

    def __init__(
        self,
        llm_api_key: str = None,
        llm_api_base: str = None,
        llm_model: str = "gpt-4o",
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 800,
        include_ui_summary: bool = True,
        include_screenshot: bool = False,      # set True to include base64 screenshot (costly)
        tools_instance: Optional[Any] = None,
    ):
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.model_name = llm_model
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        self.include_ui_summary = include_ui_summary
        self.include_screenshot = include_screenshot
        self.tools_instance = tools_instance

    async def analyze_error(
        self,
        aep_code: str,
        result: List[ExecutionResult],
    ) -> CorrectionResult:
        """
        context must contain:
            - "aep": AEP object (or script_path + aep_name) to extract source code
            - "device_state": list of UI elements (accessibility tree)
            - optionally "recent_actions", "return_values"
        """

        client = AsyncOpenAI(api_key=self.llm_api_key, base_url=self.llm_api_base)

        # Build prompt
        user_prompt = self._build_prompt(
            result=result,
            aep_code=aep_code,
        )

        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        try:
            response_text = await client.chat.completions.create(
                model=self.model_name,
                messages=messages,
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            return self._parse_response(response_text)
        except Exception as e:
            logger.exception("LLM correction failed")
            return CorrectionResult(
                success=False,
                action=None,
                strategy="abort",
                explanation=f"LLM error: {str(e)}",
                error=str(e),
            )

    def _build_prompt(
        self,
        result: List[ExecutionResult],
        aep_code: str,
    ) -> str:
        lines = []

        # 1. AEP code
        lines.append("=== AEP SOURCE CODE ===\n")
        lines.append(aep_code)
        lines.append("\n=== END AEP CODE ===\n")

        # 2. Recent actions
        lines.append("=== RECENT ACTION HISTORY ===")
        # 2.1 Successful actions
        lines.append(f"Successful actions: {result[-1].successful_actions}")
        # 2.2 Failed action
        for r in result:  
            lines.append(f"Failed action: {r.failed_action}")
            lines.append(f"Error message: {r.error}\n")
            lines.append(f"Return values: {r.return_values}\n")
        lines.append("=== END HISTORY ===\n")

        # 4. Current UI state
        for r in result:
            if self.include_ui_summary:
                device_state = r.context.get("device_state", [])
                lines.append("=== CURRENT UI STATE (Accessibility Tree) ===")
                lines.append(device_state)
                lines.append("=== END UI STATE ===\n")

        # 5. Screenshot (optional, as base64)
        if self.include_screenshot:
            screenshot_b64 = self.tools_instance.take_screenshot()
            lines.append(f"{screenshot_b64}")

        lines.append("Please analyze and provide a corrected action in JSON format.")
        return "\n".join(lines)

    def _parse_response(self, response_text: str) -> CorrectionResult:
        response_text = response_text.strip()
        # remove markdown code fences
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()

        try:
            data = json.loads(response_text)
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON from LLM: {response_text[:200]}")
            return CorrectionResult(
                success=False,
                action=None,
                strategy="abort",
                explanation="Invalid JSON response",
                error=str(e),
            )

        strategy = data.get("strategy", "abort")
        if strategy not in ("retry", "abort"):
            strategy = "abort"

        action_data = data.get("action")
        if strategy in ("retry") and (not action_data or not isinstance(action_data, dict)):
            return CorrectionResult(
                success=False,
                action=None,
                strategy="abort",
                explanation="Missing or invalid action in LLM response",
            )

        return CorrectionResult(
            success=True,
            action=action_data,
            strategy=strategy,
            explanation=data.get("explanation", ""),
        )

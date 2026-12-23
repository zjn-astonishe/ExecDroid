"""
Script generator for converting AEPs into executable Python code (generator-based).

This module now requires LLM to produce **generator functions** that yield actions
one by one and can consume execution results via `result = yield action`.
"""

import re
import json
import logging
from pathlib import Path
from openai import AsyncOpenAI
from typing import List, Optional, Dict, Any

from execdroid.core.aep import AEP
from execdroid.generator.prompts import (
    ATOMIC_ACTION_SIGNATURES, SCRIPT_GENERATION_PROMPT, function_specification,
)

logger = logging.getLogger(__name__)


class ScriptGenerator:
    """
    Generate executable Python scripts (generator functions) from AEP objects.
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
        self._all_aeps: Optional[Dict[str, AEP]] = None

        try:
            self.client = AsyncOpenAI(api_key=llm_api_key, base_url=llm_api_base)
        except Exception as e:
            logger.error(f"Failed to initialize AsyncOpenAI client: {e}")
            self.client = None

    def _extract_response_text(self, completion: Any) -> str:
        """Extract raw text from OpenAI Responses or chat completion outputs."""
        output_text = getattr(completion, "output_text", None)
        if isinstance(output_text, str):
            return output_text.strip()

        output_items = getattr(completion, "output", None)
        if output_items:
            texts = []
            try:
                for item in output_items:
                    item_content = getattr(item, "content", None)
                    if item_content is None and isinstance(item, dict):
                        item_content = item.get("content")
                    if not item_content:
                        continue
                    if isinstance(item_content, list):
                        for part in item_content:
                            text_val = getattr(part, "text", None)
                            if text_val is None and isinstance(part, dict):
                                text_val = part.get("text")
                            if text_val:
                                texts.append(text_val)
                    else:
                        text_val = getattr(item_content, "text", None)
                        if text_val is None and isinstance(item_content, dict):
                            text_val = item_content.get("text")
                        if text_val:
                            texts.append(text_val)
                if texts:
                    return "".join(texts).strip()
            except Exception:
                logger.debug("Failed to parse completion.output", exc_info=True)

        choices = getattr(completion, "choices", None)
        if choices:
            try:
                first_choice = choices[0]
                text_attr = getattr(first_choice, "text", None)
                if text_attr is None and isinstance(first_choice, dict):
                    text_attr = first_choice.get("text")
                if isinstance(text_attr, str):
                    return text_attr.strip()

                message = getattr(first_choice, "message", None)
                if message is None and isinstance(first_choice, dict):
                    message = first_choice.get("message")
                if message:
                    message_content = getattr(message, "content", None)
                    if message_content is None and isinstance(message, dict):
                        message_content = message.get("content")
                    if isinstance(message_content, str):
                        return message_content.strip()
                    if isinstance(message_content, list):
                        parts = []
                        for part in message_content:
                            text_val = getattr(part, "text", None)
                            if text_val is None and isinstance(part, dict):
                                text_val = part.get("text")
                            if text_val:
                                parts.append(text_val)
                        if parts:
                            return "".join(parts).strip()
            except Exception:
                logger.debug("Failed to parse choices message content", exc_info=True)

        content_attr = getattr(completion, "content", None)
        if isinstance(content_attr, str):
            return content_attr.strip()

        raise ValueError("Could not extract text from LLM response")

    async def generate_script(
        self,
        aep: AEP,
        task_description: str,
        output_dir: str,
        plan: str = "",
    ) -> Path:
        """Generate a Python generator function for a single aep."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        code = await self._generate_script_with_llm(aep, task_description, plan)
        import ast
        tree = ast.parse(code)
        if not any(isinstance(node, ast.FunctionDef) and node.name == aep.name for node in tree.body):
            raise ValueError("Generated function does not match AEP name")
        compile(tree, f"{aep.name}.py", "exec")

        file_path = output_path / f"{aep.name}.py"
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(code)

        logger.debug(f"✅ Generated script: {file_path}")
        return file_path

    async def generate_all(
        self,
        aeps: List[AEP],
        output_dir: str,
        task_description: str = "",
        plan: str = "",
    ) -> Dict[str, Path]:
        """Generate scripts for multiple aeps."""
        self._all_aeps = {aep.name: aep for aep in aeps}
        results: Dict[str, Path] = {}
        for aep in aeps:
            try:
                path = await self.generate_script(aep, task_description, output_dir, plan)
                results[aep.name] = path
            except Exception as e:
                logger.error("Failed to generate script for aep '%s': %s", aep.name, e)
        self._all_aeps = None
        return results

    async def _generate_script_with_llm(
        self,
        aep: AEP,
        task_description: str = "",
        plan: str = "",
    ) -> str:
        """LLM-based generator function generation."""
        if self.client is None:
            raise RuntimeError("LLM client not initialized. Please provide valid API key and base URL.")

        try:
            system_prompt = SCRIPT_GENERATION_PROMPT
            payload = {
                "task_description": task_description,
                "function_specification": function_specification(aep, plan),
                "action_examples": aep.action_examples,
            }
            locators = getattr(aep, "_script_ui_elements", None)
            if locators:
                payload["available_ui_elements"] = locators
            user_prompt = json.dumps(payload, ensure_ascii=False)
            response = await self.client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                max_tokens=8192,
            )
            code = self._extract_response_text(response)
        except Exception as e:
            logger.error("LLM API call failed: %s", e)
            raise RuntimeError(f"Failed to generate code with LLM: {e}")

        # Remove possible markdown code fences
        code = re.sub(r'^```python\s*\n?', '', code, flags=re.MULTILINE)
        code = re.sub(r'\n?```\s*$', '', code, flags=re.MULTILINE)

        return code


async def generate_script_from_aep(
    generator: ScriptGenerator,
    aep: AEP,
    output_dir: str,
    task_description: str = "",
    plan: str = "",
) -> Path:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    code = await generator._generate_script_with_llm(aep, task_description, plan)
    file_path = output_path / f"{aep.name}.py"
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(code)
    logger.debug(f"✅ Generated script: {file_path}")
    return file_path


async def generate_scripts_from_aeps(
    aeps: List[AEP],
    output_dir: str,
    llm_api_key: Optional[str] = None,
    llm_api_base: Optional[str] = None,
    llm_model: str = "gpt-4",
    task_description: str = "",
    plan: str = "",
) -> Dict[str, Path]:
    generator = ScriptGenerator(
        llm_api_key=llm_api_key,
        llm_api_base=llm_api_base,
        llm_model=llm_model,
    )
    generator._all_aeps = {aep.name: aep for aep in aeps}
    results: Dict[str, Path] = {}
    for aep in aeps:
        try:
            path = await generate_script_from_aep(
                generator=generator,
                aep=aep,
                output_dir=output_dir,
                task_description=task_description,
                plan=plan,
            )
            results[aep.name] = path
        except Exception as e:
            logger.error("Failed to generate script for aep '%s': %s", aep.name, e)
    generator._all_aeps = None
    return results

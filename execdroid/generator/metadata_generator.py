"""
LLM-based metadata generation for aeps.

Generates aep names, descriptions, parameters, and tags using language models.
"""

import json
import logging
import re
from openai import AsyncOpenAI
from typing import Any, Dict, List

from execdroid.core.aep import AEPParameter, ParameterType

logger = logging.getLogger("ExecDroid.generator.metadata_generator")


class MetadataGenerator:
    """Generate aep metadata using LLM."""
    
    def __init__(
        self,
        llm_api_key: str,
        llm_api_base: str,
        llm_model: str = "gpt-4",
    ):
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model

    def _extract_response_text(self, completion: Any) -> str:
        """Extract raw text from OpenAI chat/completions or responses API outputs."""
        # Prefer the Responses API unified output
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
                logger.debug("Failed to parse response.output", exc_info=True)

        # Fallback to chat/completions message content
        choices = getattr(completion, "choices", None)
        if choices:
            try:
                first_choice = choices[0]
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
    
    async def generate_metadata(
        self,
        task_description: str,
        action_examples: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """Generate the reusable specification and compilation hints in one call."""
        system_prompt = """You are a workflow analyzer compiling a successful mobile GUI trajectory.
Return ONLY a JSON object with these fields:
- name: concise, reusable snake_case Python function identifier, without task-specific values.
- description: generic, reusable sentence describing the task goal.
- tags: list of relevant searchable keywords, without task-specific values.
- parameters: list of objects with name, description, param_type, default_value.
  Parameter types: string, integer, boolean, float, coordinate, list, dict.
  list[T] means a homogeneous list of any length; list[T1,T2,...] with two or more types means a fixed-length list matching types by position. Nested types are allowed.
  dict[K,V] constrains keys and values. Use bare list or dict for untyped containers.
  Extract parameters EXCLUSIVELY from the task description. Defaults are concrete JSON values explicitly mentioned in
  that description, matching the declared types. Do not invent parameters.
  Return an empty list if no customizable input exists.
- returns_value: list of objects with name and description for required task outputs.
- plan: a concise high-level plan as a string, abstracted from the recorded actions;
  capture reusable navigation, state-dependent branches, loops and verification when
  supported by the trace. Use parameter names rather than hard-coded task values.
The recorded actions are evidence for the plan, not additional user parameters.
Do not return code, extra fields, or markdown."""
        client = AsyncOpenAI(api_key=self.llm_api_key, base_url=self.llm_api_base)
        completion = await client.chat.completions.create(
            model=self.llm_model,
            messages=[{"role": "system", "content": system_prompt},
                      {"role": "user", "content": json.dumps({
                          "task_description": task_description,
                          "action_examples": action_examples,
                      }, ensure_ascii=False)}],
            temperature=0.2,
            max_tokens=4096,
        )
        response = self._extract_response_text(completion)
        response = re.sub(r"^```(?:json)?\s*|\s*```$", "", response.strip())
        return self.parse_metadata(json.loads(response))

    @staticmethod
    def parse_metadata(metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Validate the shared generation/refinement specification."""
        import keyword
        name = metadata["name"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-z_][a-z0-9_]*", name) or keyword.iskeyword(name):
            raise ValueError(f"Invalid AEP name: {name!r}")
        for key in ("description", "plan"):
            if not isinstance(metadata[key], str) or not metadata[key].strip():
                raise ValueError(f"Invalid {key}")
        if not isinstance(metadata["tags"], list) or not all(isinstance(t, str) for t in metadata["tags"]):
            raise ValueError("Tags must be a list of strings")
        if not isinstance(metadata["parameters"], list) or not isinstance(metadata["returns_value"], list):
            raise ValueError("Parameters and return values must be lists")
        parameters = []
        names = set()
        for p in metadata["parameters"]:
            param = AEPParameter(name=p["name"], description=p["description"],
                                 param_type=p["param_type"], default_value=p["default_value"])
            if not re.fullmatch(r"[a-z_][a-z0-9_]*", param.name) or keyword.iskeyword(param.name) or param.name in names:
                raise ValueError(f"Invalid or duplicate parameter: {param.name}")
            valid, error = param.validate(param.default_value)
            if not valid:
                raise ValueError(f"Invalid default for {param.name}: {error}")
            names.add(param.name)
            parameters.append(param)
        for item in metadata["returns_value"]:
            if not isinstance(item["name"], str) or not isinstance(item["description"], str):
                raise ValueError("Invalid return value")
        return {**metadata, "parameters": parameters}

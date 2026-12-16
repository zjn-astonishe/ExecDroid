"""Refine the same metadata schema used during initial compilation."""
import json
import re
from typing import Any, Dict
from openai import AsyncOpenAI
from execdroid.generator.metadata_generator import MetadataGenerator


class MetadataCorrector:
    def __init__(self, llm_api_key: str, llm_api_base: str, llm_model: str = "gpt-4"):
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model

    async def refine_metadata(self, original_metadata: Dict[str, Any], task_description: str,
                              action_examples: list) -> Dict[str, Any]:
        prompt = """Refine a reusable AEP specification using the original metadata, user task,
and corrective action examples. Preserve fields that are already appropriate.
Return ONLY JSON with name, description, tags, parameters, returns_value, plan.
Name must be a reusable snake_case Python identifier. Change it only when necessary.
Parameters must have name, description, param_type, default_value. Preserve valid
existing inputs; add inputs only when implied by the user task, not trace literals.
list[T] means a homogeneous list of any length; list[T1,T2,...] with two or more types means a fixed-length list matching types by position. Nested types are allowed.
Bare list and dict are untyped; dict[K,V] constrains keys and values.
Return values must have name and description. Tags are searchable keywords.
Plan is a high-level string, updated using the corrective actions where needed.
No code or markdown."""
        client = AsyncOpenAI(api_key=self.llm_api_key, base_url=self.llm_api_base)
        response = await client.chat.completions.create(
            model=self.llm_model, temperature=0.2, max_tokens=4096,
            messages=[{"role": "system", "content": prompt},
                      {"role": "user", "content": json.dumps({"original_metadata": original_metadata,
                          "task_description": task_description, "corrective_actions": action_examples}, ensure_ascii=False)}])
        raw = response.choices[0].message.content.strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
        return MetadataGenerator.parse_metadata(json.loads(raw))

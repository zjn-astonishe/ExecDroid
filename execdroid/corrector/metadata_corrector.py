"""Refine the same metadata schema used during initial compilation."""
import json
import re
from typing import Any, Dict
from openai import AsyncOpenAI
from execdroid.generator.metadata_generator import MetadataGenerator
from execdroid.generator.prompts import METADATA_CORRECTION_PROMPT


class MetadataCorrector:
    def __init__(self, llm_api_key: str, llm_api_base: str, llm_model: str = "gpt-4"):
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model

    async def refine_metadata(self, original_metadata: Dict[str, Any], task_description: str,
                              action_examples: list) -> Dict[str, Any]:
        prompt = METADATA_CORRECTION_PROMPT
        client = AsyncOpenAI(api_key=self.llm_api_key, base_url=self.llm_api_base)
        response = await client.chat.completions.create(
            model=self.llm_model, temperature=0.2, max_tokens=4096,
            messages=[{"role": "system", "content": prompt},
                      {"role": "user", "content": json.dumps({"original_metadata": original_metadata,
                          "task_description": task_description, "corrective_actions": action_examples}, ensure_ascii=False)}])
        raw = response.choices[0].message.content.strip()
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw)
        return MetadataGenerator.parse_metadata(json.loads(raw))

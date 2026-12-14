"""
LLM-based metadata correction for aeps.

Refines aep names, descriptions, parameters, and tags based on execution feedback
and error analysis.
"""

import json
import logging
import re
from openai import AsyncOpenAI
from typing import Any, Dict, List, Optional

from execdroid.core.aep import AEPParameter, ParameterType

logger = logging.getLogger("ExecDroid.corrector.metadata_corrector")


class MetadataCorrector:
    """Correct and refine aep metadata using LLM."""
    
    def __init__(
        self,
        llm_api_key: str,
        llm_api_base: str,
        llm_model: str = "gpt-4",
    ):
        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model
    
 
    async def correct_workflow_metadata(
        self,
        original_metadata: Dict[str, Any],
        task_description: str
    ) -> Dict[str, Any]:
        """Correct workflow aep metadata."""
        try:
            task_context = f"Task description: {task_description}, extract the **primary goal**." if task_description else ""
            
            # Format original parameters
            orig_params = []
            for param in original_metadata.get("parameters", []):
                if isinstance(param, AEPParameter):
                    orig_params.append({
                        "name": param.name,
                        "description": param.description,
                        "param_type": param.param_type if isinstance(param.param_type, str) else param.param_type.value,
                        "default_value": param.default_value
                    })
                else:
                    orig_params.append(param)

            system_prompt = """
You are an expert at evaluating and refining workflow metadata.

Given:
1. Original workflow metadata (description, parameters, returns_value)
2. A task description (which includes the user's primary goal)

YOUR TASK:
First, **decide whether the original metadata is already correct and suitable** for the given task description.
- If it is already correct (generic description, proper parameter types, clear parameter descriptions, no missing parameters), return it **unchanged**.
- If it needs correction (too specific, missing parameters, wrong types, unclear descriptions), return the corrected version.

CORRECTION PATTERNS (only apply when needed):

1. **Description Too Specific** → Make it generic and reusable
   - Bad: "Set alarm for 7:30 AM"
   - Good: "Set an alarm at a specified time"

2. **Missing Parameters** → Add parameters that should be configurable
3. **Wrong Parameter Types** → Fix type specifications
4. **Unclear Parameter Descriptions** → Make them more specific

CRITICAL RULES:
- **Preserve the original metadata if it is already appropriate** – do not modify unnecessarily.
- Description must be generic (no hardcoded values).
- Parameters must match what's actually needed.
- Return values should capture important outputs.
- Keep the overall structure intact.

Return **ONLY** the final metadata as a JSON object with fields: "description", "parameters", "returns_value".
Do NOT add extra text, markdown code fences, or comments.
"""
            user_prompt = f"""
## ORIGINAL METADATA

```json
{json.dumps({
    "description": original_metadata.get("description"),
    "parameters": orig_params,
    "returns_value": original_metadata.get("returns_value", [])
}, indent=2)}
```

## TASK DESCRIPTION
{task_context}

Generate the corrected metadata.
"""
            logger.info(f"System prompt: {system_prompt}")
            logger.info(f"User prompt: {user_prompt}")
            client = AsyncOpenAI(api_key=self.llm_api_key, base_url=self.llm_api_base)
            completion = await client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
                max_tokens=500,
            )
            
            response_text = completion.choices[0].message.content.strip()
            response_text = re.sub(r"^```json\s*\n?", "", response_text, flags=re.MULTILINE)
            response_text = re.sub(r"\n?```\s*$", "", response_text, flags=re.MULTILINE)
            logger.info(f"LLM response: {response_text}")

            corrected_metadata = json.loads(response_text)

            # Convert parameters
            parameters = []
            for param in corrected_metadata.get("parameters", []):
                default_val = param.get("default_value")
                
                param_type_str = param["param_type"]
                if isinstance(param_type_str, str) and '[' in param_type_str:
                    param_type = param_type_str
                else:
                    try:
                        param_type = ParameterType(param_type_str)
                    except ValueError:
                        logger.warning(f"Unknown parameter type '{param_type_str}', keeping as string")
                        param_type = param_type_str
                
                parameters.append(
                    AEPParameter(
                        name=param["name"],
                        description=param["description"],
                        param_type=param_type,
                        default_value=default_val,
                    )
                )
            corrected_metadata["parameters"] = parameters

            logger.debug(f"Corrected workflow metadata")
            return corrected_metadata

        except Exception as e:
            logger.error(f"Failed to correct workflow metadata with LLM: {e}")
            return original_metadata
        
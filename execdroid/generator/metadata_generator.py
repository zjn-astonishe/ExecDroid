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
    
    async def generate_subaep_metadata(
        self,
        step_actions_list: List[Dict[str, Any]],
        group_index: int,
    ) -> Dict[str, Any]:
        """Generate composite aep metadata from step actions."""
        try:
            steps_desc = []
            for i, action in enumerate(step_actions_list, 1):
                desc = action.get("description", "")
                steps_desc.append(f"Step {i}:\ndescription: {desc}")

            system_prompt = """
You are an expert at understanding complex workflows and creating clear abstractions.

Given a sequence of high-level step descriptions, define a reusable aep.

Analyze this sequence of UI operations (each with an intent description and corresponding actions) and create a reusable composite aep.

Generate a JSON object with the following fields:

1. "name": A concise function name in snake_case derived from the task description (e.g., "set_recurring_alarm").
2. "description": A clear, high-level sentence summarising the workflow.
3. "tags": A list of relevant category tags (e.g., ["alarm", "settings"]).
4. "parameters": A list of parameters that a user would need to provide to execute this workflow. Each parameter must be a JSON object with:
   - "name": snake_case parameter name
   - "description": What this parameter represents
   - "param_type": One of "string", "integer", "boolean", "float", "list[]", "dict[,]"
        * "list[]": optional subtype inside brackets (e.g., "list[string]", "list[integer]")
        * "dict[,]": optional key-value types inside brackets (e.g., "dict[string,integer]")
   - "default_value": (ONLY include this field if a concrete value is EXPLICITLY mentioned in the task description. DO NOT include this field if no specific value is mentioned. NEVER set this to null.)
5. "returns_value": List of what this aep returns (if anything):
    - "name": snake_case identifier
    - "description": What this return value represents

CRITICAL RULES:
- Parameters MUST be extracted exclusively from the task description.
- DO NOT invent parameters not implied by the task description.
- If no customisable values are present, return an empty list for "parameters".
- Always use the field names exactly as specified: "name", "description", "param_type".
- For "default_value": ONLY include this field if the task description EXPLICITLY mentions a specific value. If no concrete value is mentioned, DO NOT include the "default_value" field in that parameter object. NEVER set "default_value" to null.
- If there is a number or string on the screen or user interface element that needs to be remembered in the "thought" section, please save it as a return value and describe it in the "Return Value" field.

Return ONLY the JSON object, without markdown code fences or any other text.
"""
            user_prompt = f"""
Sequence of steps:
{chr(10).join(steps_desc)}
"""

            logger.debug(f"Group {group_index}: Generating metadata with LLM")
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

            response_text = self._extract_response_text(completion)
            response_text = re.sub(r"^```json\s*\n?", "", response_text, flags=re.MULTILINE)
            response_text = re.sub(r"\n?```\s*$", "", response_text, flags=re.MULTILINE)

            metadata = json.loads(response_text)
            logger.debug(f"LLM generated metadata: {metadata.get('name')}")

            # Convert parameter format
            parameters = []
            for param in metadata.get("parameters", []):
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
            metadata["parameters"] = parameters

            return metadata

        except Exception as e:
            logger.warning(f"Failed to generate metadata with LLM: {e}")
            return {
                "name": "default_workflow",
                "description": "A default workflow generated due to an error in LLM processing",
                "parameters": [],
                "tags": ["default"],
                "returns_value": []
            }
    
    async def generate_workflow_metadata(
        self,
        aep_name: str,
        task_description: str = None,
    ) -> Dict[str, Any]:
        """Generate workflow aep metadata from task description."""
        try:
            task_context = f"Task description: {task_description}, extract the **primary goal**." if task_description else ""

            system_prompt = """
You are a workflow analyzer. Given a high-level task description, define a reusable workflow aep.

YOUR JOB:
Generate a JSON object with the following fields:

1. "description": A GENERIC, reusable sentence summarising the workflow's purpose. DO NOT include specific values from the task description. Instead, use general terms that describe what the workflow does.
   - Example: Instead of "Add a location marker for Malbun, Liechtenstein in the OsmAnd maps app", write "Add a location marker in the OsmAnd maps app"
   - Example: Instead of "Set an alarm for 7:30 AM", write "Set an alarm at a specified time"
2. "parameters": A list of parameters that a user would need to provide to execute this workflow. Each parameter must be a JSON object with:
   - "name": snake_case parameter name
   - "description": What this parameter represents
   - "param_type": One of "string", "integer", "boolean", "float", "list[]", "dict[,]"
        * "list[]": optional subtype inside brackets (e.g., "list[string]", "list[integer]")
        * "dict[,]": optional key-value types inside brackets (e.g., "dict[string,integer]")
   - "default_value": a concrete value that is **explicitly mentioned** in the task description.  
        * The `default_value` must be a valid JSON literal matching the declared `param_type`.  
        * For `list[]`: e.g., `["item1", "item2"]` for `list[string]`, `[1, 2, 3]` for `list[integer]`.  
        * For `dict[,]`: e.g., `{"key1": "value1", "key2": "value2"}` for `dict[string,string]`, `{"a": 1, "b": 2}` for `dict[string,integer]`.  
        Do **not** use placeholders like `...`, `example`, or `[]` unless the task explicitly allows them; the default must be ready to use as-is.
3. "returns_value": List of what this aep returns (if anything):
    - "name": snake_case identifier
    - "description": What this return value represents

CRITICAL RULES:
- The "description" field MUST be generic and reusable. Replace specific values with general descriptions.
- Parameters MUST be extracted exclusively from the task description.
- DO NOT invent parameters not implied by the task description.
- If no customisable values are present, return an empty list for "parameters".
- Always use the field names exactly as specified: "name", "description", "param_type".
- If there is number or string on the screen or user interface element that needs to be remembered in the "thought" section, please save it as a return value and describe it in the "Return Value" field.

Return ONLY the JSON object, without markdown code fences or any other text.
"""

            user_prompt = f"""
AEP name: {aep_name}
Task description:
{task_context if task_context else "No specific task description provided."}
"""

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

            # completion = await client.responses.create(
            #     # model="qwen3.6-plus",
            #     model = self.llm_model,
            #     input=[
            #         {"role": "system", "content": system_prompt},
            #         {"role": "user", "content": user_prompt},
            #     ],
            #     max_output_tokens=4096,
            # )

            response_text = self._extract_response_text(completion)
            response_text = re.sub(r"^```json\s*\n?", "", response_text, flags=re.MULTILINE)
            response_text = re.sub(r"\n?```\s*$", "", response_text, flags=re.MULTILINE)

            metadata = json.loads(response_text)

            # Convert parameters
            parameters = []
            for param in metadata.get("parameters", []):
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
            metadata["parameters"] = parameters

            logger.debug(f"Generated workflow metadata: {aep_name}")
            return metadata

        except Exception as e:
            logger.error(f"Failed to generate workflow metadata with LLM: {e}")
            return {
                "name": "default_workflow",
                "description": "A default workflow generated due to an error in LLM processing",
                "parameters": [],
                "tags": ["default"]
            }
    
    async def generate_reasoning_metadata(
        self,
        reasoning_data: List[Dict[str, Any]],
        task_description: str = None,
    ) -> Dict[str, Any]:
        """Generate reasoning aep metadata from reasoning patterns."""
        try:
            reasoning_context = []
            for idx, entry in enumerate(reasoning_data, 1):
                type = entry.get("type", "")
                if type == "standalone":
                    thought = entry["step"].get("description", "")
                elif type == "merged":
                    thought = ""
                    for step in entry["steps"]:
                        thought += f"{step.get('description', '')} "
                context_entry = f"Step {idx} ({type}): "
                if thought:
                    context_entry += f"{thought}"
                reasoning_context.append(context_entry)

            task_context = f"Task: {task_description}, extract the **primary goal**." if task_description else "No specific task description provided"
            
            system_prompt = """
You are an expert at extracting practical experience-based knowledge from task execution traces.

Your job: Given a sequence of thoughts and descriptions from a completed task execution, extract the **essential steps** needed to achieve it.

Generate a JSON object that captures the high-level step-by-step instructions for solving this task. Include:

1. "name": A concise identifier in snake_case that reflects the **primary goal** of the task.
2. "description": A very short, one-sentence summary of the core insight or outcome.
3. "tags": Relevant category tags for this task (e.g., ["time_management", "ui_navigation", "settings"]).
4. "plan": A numbered list of steps (1., 2., 3., ...) as a single string with line breaks. Each step must be a **short, high-level action phrase**.

Return ONLY the JSON object with fields "name", "description", "tags", and "plan", without markdown code fences or any other text.
"""
            user_prompt = f"""
{task_context}

Given a sequence of thoughts and descriptions from a completed task execution, extract the **essential steps** needed to achieve it.

Execution reasoning patterns:
{chr(10).join(reasoning_context)}
"""
            # print(f"Generating reasoning metadata with prompt:\n{prompt}")
            client = AsyncOpenAI(api_key=self.llm_api_key, base_url=self.llm_api_base)
            logger.debug("Generating reasoning metadata with LLM")
            
            completion = await client.chat.completions.create(
                model="qwen3.6-plus",
                # model = "deepseek-coder",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.3,
                max_tokens=512,
            )
            # completion = await client.responses.create(
            #     # model="qwen3.6-plus",
            #     model = self.llm_model,
            #     input=[
            #         {"role": "system", "content": system_prompt},
            #         {"role": "user", "content": user_prompt},
            #     ],
            #     max_output_tokens=512,
            # )

            response_text = self._extract_response_text(completion)
            response_text = re.sub(r"^```json\s*\n?", "", response_text, flags=re.MULTILINE)
            response_text = re.sub(r"\n?```\s*$", "", response_text, flags=re.MULTILINE)
            print(f"{response_text}")
            metadata = json.loads(response_text)
            # print(f"Generated reasoning metadata:\n{json.dumps(metadata, indent=2)}")
            logger.debug(f"Generated reasoning metadata: {metadata['name']}")
            return metadata
            
        except Exception as e:
            logger.error(f"Failed to generate reasoning metadata with LLM: {e}", exc_info=True)
            return {
                "name": "default_reasoning",
                "description": "Default reasoning pattern due to generation error",
                "tags": ["default"],
                "plan": ""
            }

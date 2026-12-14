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

from execdroid.core.aep import AEP, AEPLevel

logger = logging.getLogger(__name__)


class ScriptGenerator:
    """
    Generate executable Python scripts (generator functions) from AEP objects.
    """
    ATOMIC_ACTION_SIGNATURES = {
        "click": {
            "arguments": ["resource_id", "class_name", "content"],
            "description": 'Click the point on the screen with specified index.', 
            "example": '{"action": "click", "resource_id": resource_id, "class_name": className, "content": content}',
        },
        "long_press": {
            "arguments": ["resource_id", "class_name", "content"],
            "description": 'Long press on the position with specified index.', 
            "example": '{"action": "long_press", "resource_id": resource_id, "class_name": className, "content": content}',
        },
        "type": {
            "arguments": ["text", "resource_id", "class_name", "content", "clear"],
            "description": 'Type text into an input box or text field.', 
            "example": '{"action": "type", "text": "example.com", "resource_id": resource_id, "class_name": className, "content": content, "clear": false}',
        },
        "system_button": {
            "arguments": ["button"],
            "description": 'Press a system button, including back, home, and enter.' ,
            "example": '{"action": "system_button", "button": "Home"}',
        },
        "swipe": {
            "arguments": ["coordinate1", "coordinate2", "duration=1.0"],
            "description": 'Scroll from the position with coordinate1 to the position with coordinate2. Duration is in seconds (default: 1.0).' ,
            "example": '{"action": "swipe", "coordinate1": [x1, y1], "coordinate2": [x2, y2], "duration": 1.5}',
        },
        "wait": {
            "arguments": ["duration"],
            "description": 'Wait for a specified duration in seconds. Useful for waiting for animations, page loads, or other time-based operations.' ,
            "example": '{"action": "wait", "duration": 2.0}',
        },
    }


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
        self.workflow_script = ""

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
        if aep.aep_level == AEPLevel.COMPOSITE:
            output_path = Path(output_dir) / f"composite"
        elif aep.aep_level == AEPLevel.WORKFLOW:
            output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        code = await self._generate_script_with_llm(aep, task_description, plan)
        if aep.aep_level == AEPLevel.WORKFLOW:
            self.workflow_script = code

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
            task_context = f"Task description: {task_description}" if task_description else ""

            workflow_str = "\n".join([
                f"Step {i+1}: {step.get('description', '')} -> Action: {step.get('action', {})}"
                for i, step in enumerate(aep.action_examples)
            ])

            params_str = ""
            if aep.parameters:
                params_list = []
                for param in aep.parameters:
                    param_type = param.param_type if isinstance(param.param_type, str) else param.param_type.value
                    default = f", default={param.default_value}" if param.default_value is not None else ""
                    params_list.append(f"  - {param.name}: {param_type} - {param.description}{default}")
                params_str = "\n".join(params_list)

            returns_str = ""
            if aep.returns_value:
                returns_list = []
                for ret_val in aep.returns_value:
                    returns_list.append(f"  - {ret_val['name']}: {ret_val['description']}")
                returns_str = "\n".join(returns_list)
            
            if aep.aep_level == AEPLevel.COMPOSITE:
                workflow_template = f"\nFull workflow script: \n```python\n{self.workflow_script}\n```\n"
            else:
                workflow_template = f"\nPlan: \n{plan}\n"

            system_prompt = """
You are an expert Python developer generating mobile automation scripts as generator functions.

## 1. INPUT SPECIFICATION

You will receive a user message containing:
1. **TASK CONTEXT**: High-level task description
2. **FUNCTION SPECIFICATION**: Target function details
   - Name: Function name to generate
   - Description: What the function should accomplish
   - Parameters: Input arguments with types, descriptions, and defaults
   - Return Values: Expected return dictionary structure
3. **Workflow Steps**: Sequential action examples demonstrating the intended behavior

**Your goal:** Generate a Python generator function that implements the specified function by:
- Following the workflow steps as a reference blueprint
- Using atomic actions to interact with the mobile UI
- Incorporating parameters into the logic
- Returning the specified return values
- Applying the patterns and best practices defined below

## 2. ATOMIC ACTIONS

{ATOMIC_ACTION_SIGNATURES}

## 3. GENERATOR STRUCTURE

Functions must use `yield` to emit actions and receive responses:

```python
def function_name(...):
    \"\"\"Docstring\"\"\"
    response = yield action_dict
    if response.get('success'):
        value = response.get('value')
    return {"return_values": {...}}
```

**Response format:** `{"success": bool, "error": str, "value": Any}`
- For 'read' actions: `value` is a List[str] of all matching element texts

## 4. READ ACTIONS (CRITICAL)

⚠️ **MANDATORY RULE: NEVER use 'read' without using its returned value in subsequent logic!**

Reading without using the value is pointless and wasteful. Every read MUST be followed by logic that uses `response.get('value')`.

**When to read:**
1. **Before type operations** - Read current EditText content to use as 'content' for accurate element location
2. **To extract return values** - Read TextView/EditText/AutoCompleteTextView to get displayed data for return_values
3. **To find dynamic content before click/long_press** - Read TextView to get actual text, then use it in 'content' field
4. **For conditional logic** - Read TextView to check element state/text and branch logic accordingly

**Standard read pattern (with mandatory value usage):**
```python
# Step 1: Read the element(s)
response = yield {
    'action_type': 'read',
    'resource_id': 'com.example:id/field',  # Cannot be ''
    'class_name': 'TextView',  # TextView/EditText/AutoCompleteTextView (required), ImageView (only if task requires)
    'content': '',  # Empty = read all matching elements
    'content_type': 'text'  # 'text' or 'picture'
}

# Step 2: Handle errors
if not response.get('success'):
    return {"return_values": {"error": response.get('error')}}

# Step 3: Extract and STORE the value (mandatory!)
captured_texts = response.get('value', [])  # ["Item 1", "Item 2", "Item 3"]

# Step 4: USE the captured value (required! At least one of these patterns):
# Pattern A: Use in subsequent action's 'content' field
yield {'action_type': 'click', 'resource_id': 'com.example:id/field', 'class_name': 'TextView', 'content': captured_texts[0]}

# Pattern B: Use for conditional logic
if "Expected" in captured_texts:
    # Do something based on read value
    pass

# Pattern C: Use for return values
return {"return_values": {"extracted_data": captured_texts}}

# Pattern D: Use for iteration
for text in captured_texts:
    # Process each item
    pass
```

**Example 1: Type operation (read before type to get current content):**
```python
# Read current content to use as 'content' locator
resp = yield {
    'action_type': 'read',
    'resource_id': 'com.example:id/search_box',
    'class_name': 'EditText',
    'content': '',
    'content_type': 'text'
}

if not resp.get('success'):
    return {"return_values": {"error": resp.get('error')}}

# USE the read value as 'content' for accurate element location
current_text = resp.get('value', [])[0] if resp.get('value') else ''
yield {
    'action_type': 'type',
    'resource_id': 'com.example:id/search_box',
    'class_name': 'EditText',
    'content': current_text,  # Using read value here!
    'input_text': 'new search',
    'clear': True
}
```

**Example 2: Click operation (read to verify element text before clicking):**
```python
# Read to get actual button text
resp = yield {
    'action_type': 'read',
    'resource_id': 'com.example:id/button',
    'class_name': 'TextView',
    'content': '',
    'content_type': 'text'
}

if not resp.get('success'):
    return {"return_values": {"error": resp.get('error')}}

# USE the read value to ensure we click the correct element
button_text = resp.get('value', [])[0] if resp.get('value') else ''
yield {
    'action_type': 'click',
    'resource_id': 'com.example:id/button',
    'class_name': 'TextView',
    'content': button_text  # Using read value as 'content'!
}
```

**Example 3: Extract for return values:**
```python
# Read data to return
resp = yield {
    'action_type': 'read',
    'resource_id': 'com.example:id/status',
    'class_name': 'TextView',
    'content': '',
    'content_type': 'text'
}

if not resp.get('success'):
    return {"return_values": {"error": resp.get('error')}}

# USE the read value in return statement
status_text = resp.get('value', [])[0] if resp.get('value') else ''
return {"return_values": {"status": status_text}}  # Using read value!
```

**Strict Rules:**
- Only read `TextView`, `EditText`, and `AutoCompleteTextView` (mandatory for most cases)
- Read `ImageView` ONLY when task explicitly requires extracting information from images
- Never read when `resource_id: ''`
- Never read Button, Switch or other class_names
- Always use `content: ''` (empty) to read all matching elements
- Response `value` is always a list
- **CRITICAL: After reading, you MUST use `response.get('value')` in one of these ways:**
  1. As 'content' field in the next action (click/type/long_press)
  2. In conditional logic (if/while statements)
  3. In return_values dictionary
  4. In iteration loops
- Use `content_type: 'text'` for text content, `content_type: 'picture'` for image content

## 5. SWIPE PATTERN (CRITICAL)

⚠️ NEVER swipe blindly! Convert consecutive swipes to try-swipe-retry loops.

**Single target pattern:**
```python
# Try first, then swipe if needed
result = yield {'action_type': 'click', 'content': 'Target'}
swipe_count = 0

while not result.get('success'):
    swipe_count += 1
    yield {'action_type': 'swipe', 'coordinate1': [x1,y1], 'coordinate2': [x2,y2], 'duration': 1.0}
    result = yield {'action_type': 'click', 'content': 'Target'}
    if swipe_count >= 10:
        break
```

**Multiple targets pattern:**
```python
for target in target_list:
    # Find target
    result = yield {'action_type': 'click', 'content': target}
    swipe_count = 0
    while not result.get('success'):
        swipe_count += 1
        yield {'action_type': 'swipe', 'coordinate1': [x1,y1], 'coordinate2': [x2,y2], 'duration': 1.0}
        result = yield {'action_type': 'click', 'content': target}
    
    # Perform operations...
    
    # CRITICAL: Scroll back to starting position
    for i in range(swipe_count):
        yield {'action_type': 'swipe', 'coordinate1': [x2,y2], 'coordinate2': [x1,y1], 'duration': 1.0}
```

## 6. CODE QUALITY

- Include comprehensive docstring
- Use descriptive variable names (`event_title`, not `x`)
- Add comments explaining WHY each 'read' was inserted
- NEVER hardcode dynamic screen content
- Always check `response.get('success')` before using `value`
- End with `return {"return_values": {...}}`

## 7. OUTPUT FORMAT

Return ONLY raw Python code - no markdown fences, no extra text.
"""

#             system_prompt = """
# You are an expert Python developer specializing in UI automation. Generate a Python function based on the user's routine specification. Follow these requirements exactly:
# - Function name must be exactly as provided (replace hyphens with underscores if needed).
# - Include type hints for all parameters (use `List[str]` for lists, etc.).
# - Include a detailed docstring describing the function, each parameter, and the return value (list of dicts).
# - The function should return a list of action dictionaries, exactly as shown in Actions, but with parameter values substituted.
# - Use clear variable names and add comments where helpful.
# - The code must be self-contained and ready to use. Do not include any explanations outside the code block.
# - Return only the Python code, no extra text.
# """

            user_prompt = f"""
## TASK CONTEXT
{task_context}
{workflow_template}

## FUNCTION SPECIFICATION

**Name:** {aep.name}
**Description:** {aep.description}

**Parameters:**
{params_str if params_str else "  (No parameters)"}

**Return Values:**
{returns_str if returns_str else "  (No specific return values)"}

**Workflow Steps ({len(aep.action_examples)} total):**
{workflow_str}
"""
            # print(f"user_prompt: {user_prompt}")
            response = await self.client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                max_tokens=4096,
            )
            # response = await self.client.responses.create(
            #     # model="qwen3.6-plus",
            #     model = self.llm_model,
            #     input=[
            #         {"role": "system", "content": system_prompt},
            #         {"role": "user", "content": user_prompt},
            #     ],
            #     max_output_tokens=4096,
            # )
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

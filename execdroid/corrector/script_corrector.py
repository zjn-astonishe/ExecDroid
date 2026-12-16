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
from execdroid.trajectory.loader import TrajectoryLoader

logger = logging.getLogger("ExecDroid.corrector.script_corrector")


class ScriptCorrector:
    """
    Correct and refine executable Python scripts (generator functions) based on errors.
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
            error = memory.get("results", {}).get("error", "")
            aep_code = memory.get("aep_code", "")
            execution_params = memory.get("execution_params", {})
            device_state = memory.get("results", {}).get("context", {}).get("device_state", [])
            
            # Extract error type and message
            error_message = str(error)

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
                
            successful_actions = memory.get("results", {}).get("successful_actions", [])
            failed_action = memory.get("results", {}).get("failed_action", [])

            system_prompt = """
You are an expert Python debugger specializing in mobile automation scripts.

## YOUR TASK

You will receive:
1. **FUNCTION SPECIFICATION**: What the function should accomplish
2. **ORIGINAL SCRIPT**: A Python generator function that has execution errors
3. **ERROR INFORMATION**: Details about what went wrong
4. **EXECUTION LOG**: Runtime output showing the failure

YOUR JOB: Generate a CORRECTED version of the script that fixes the identified issues.
```

## CORRECTION GUIDELINES

1. **Preserve Working Code**: Only fix the problematic parts
2. **Add Error Handling**: Check success before proceeding
3. **Use Read Results**: If you read, you must use the data
4. **Validate Parameters**: Match the supplied function name and parameter signature exactly, and ensure all action fields are correct
5. **Handle Edge Cases**: Check for None, empty lists, etc.
6. **Keep Structure**: Maintain the generator pattern with yield
7. **Return Properly**: Always end with `return {"return_values": {...}}`

## OUTPUT FORMAT

Return ONLY the corrected Python code - no markdown fences, no explanations, just the code.
"""

            user_prompt = f"""
## FUNCTION SPECIFICATION

**Name:** {aep.name}
**Description:** {aep.description}
**High-level Plan:** {aep.plan}

**Parameters:**
{params_str if params_str else "  (No parameters)"}

**Return Values:**
{returns_str if returns_str else "  (No specific return values)"}

## ORIGINAL SCRIPT

```python
{aep_code}
```

## ERROR INFORMATION

{error_message}

## EXECUTION LOG
### EXECUTION PARAMETERS

{json.dumps(execution_params, indent=2)}

### Successful Actions

{successful_actions}

### Failure Actions

{failed_action}

### Correction Actions

{workflow_str}

### DEVICE STATE AT FAILURE

{json.dumps(device_state, indent=2)}
"""

            logger.info(f"System prompt: {system_prompt}")
            logger.info(f"User prompt: {user_prompt}")
            response = await self.client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.1,
                max_tokens=4096,
            )
            corrected_code = response.choices[0].message.content.strip()
            logger.info(f"corrected_code: {corrected_code}")
            
        except Exception as e:
            logger.error("LLM API call failed during correction: %s", e)
            raise RuntimeError(f"Failed to correct code with LLM: {e}")

        # Remove possible markdown code fences
        corrected_code = re.sub(r'^```python\s*\n?', '', corrected_code, flags=re.MULTILINE)
        corrected_code = re.sub(r'\n?```\s*$', '', corrected_code, flags=re.MULTILINE)

        return corrected_code
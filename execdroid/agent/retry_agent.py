"""
Retry Until Success Agent Module.

This module provides an agent that persistently retries task execution until completion,
handling errors and failures by using a GUI agent to continue working on the task.
"""

from typing import Optional, Dict, Any
import logging
from execdroid.execution.result import ExecutionResult

from execdroid.interfaces import Explorer, ExplorationResult

logger = logging.getLogger(__name__)


class RetryUntilSuccessAgent:
    """
    Retry Until Success Agent that persistently executes tasks until completion.
    
    This agent handles execution errors and failures by continuing to work on the task
    using a GUI agent (like DroidAgent) until the task is successfully completed.
    It does not give up when encountering errors, instead it keeps trying until success.
    
    Attributes:
        explorer: The external GUI exploration provider
    """
    
    def __init__(
        self,
        query: str,
        aep_code: str,
        execution_params:Dict[str, Any],
        results: ExecutionResult,
        explorer: Explorer,
    ):
        """
        Initialize retry until success agent.
        
        Args:
            query: The task query to execute until completion
        """
        self.explorer = explorer
        self.aep_code = aep_code
        self.execution_params = execution_params
        self.results = results
        self.query = query
        self.failure_observation: Optional[Dict[str, Any]] = None
    
    def build_memory(self) -> str:
        """
        Build memory string for the agent based on aep code, execution parameters, and results.
        
        Returns:
            str: The constructed memory string to be used by the agent
        """
        memory = f"""
The task objective is '{self.query}'. However, the automated script did not complete the task successfully. Now, you need to analyze the progress of the task and proceed to complete the entire task based on the following information:

SCRIPT INFORMATION:
Function name: {self.results.aep_name}
Function code: {self.aep_code}
Function parameters: {self.execution_params}

Previous successful actions: {self.results.successful_actions}
Current state: Inspect the current device state and verify which parts of the task remain incomplete before taking further actions.
Failure details: {self.results.error}
Failed action: {self.results.failed_action}
"""
        return memory
    
    def save_memory(self, path: str) -> None:
        """
        Save the agent's memory to a file.
        """
        import json
        import os
        
        def make_serializable(obj):
            """Convert non-serializable objects to serializable form."""
            if isinstance(obj, dict):
                return {key: make_serializable(value) for key, value in obj.items()}
            elif isinstance(obj, list):
                return [make_serializable(item) for item in obj]
            elif hasattr(obj, '__dict__'):
                # For custom objects, extract their __dict__ attributes recursively
                return make_serializable(obj.__dict__)
            elif callable(getattr(obj, '__str__', None)):
                # For other non-serializable objects, convert to string representation
                return str(obj)
            else:
                return obj
        
        # Ensure the directory exists
        os.makedirs(path, exist_ok=True)
        
        # Define the actual file path for memory
        memory_file_path = os.path.join(path, "memory.json")
        
        # Get the memory from the base agent and make it serializable
        memory_data = {
            'query': self.query,
            'failure_observation': self.failure_observation,
            'aep_code': self.aep_code,
            'execution_params': make_serializable(self.execution_params),
            'results': make_serializable(self.results.__dict__) if self.results else None,
        }
        
        logger.debug("Prepared recovery memory")
        
        # Write the memory data to the memory.json file
        with open(memory_file_path, 'w', encoding='utf-8') as f:
            json.dump(memory_data, f, ensure_ascii=False, indent=2)
    
    async def run(self) -> ExplorationResult:
        """Pass recovery context to the configured external Explorer."""
        return await self.explorer.explore(self.query, self.build_memory())

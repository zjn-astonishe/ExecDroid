"""
AEP class for representing parameterized, reusable action sequences.

Enhanced with Claude-like agent aep patterns:
- Context awareness and state management
- Enhanced error handling and recovery
"""

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from execdroid.core.parameter import AEPParameter, ParameterType
from execdroid.core.condition import AEPCondition

logger = logging.getLogger("execdroid")


@dataclass
class AEP:
    """
    Enhanced aep representing a reusable sequence of actions.
    
    Features:
    - Context-aware execution
    - Enhanced error recovery
    """

    name: str
    description: str
    app: Dict[str, List[str]] | Dict[str, str]
    action_examples: List[Dict[str, Any]]
    tags: Set[str] = field(default_factory=set)
    version: str = "1.0"
    parameters: List[AEPParameter] = field(default_factory=list)
    returns_value: List[Dict[str, Any]] = field(default_factory=list)
    script_path: str = ""

    condition: AEPCondition = field(default_factory=AEPCondition)
    
    
    # Task history tracking
    history: List[str] = field(default_factory=list)
    plan: str = ""

    def validate_parameters(self, param_values: Dict[str, Any]) -> Dict[str, Any]:
        """Validate parameter values against parameter definitions."""
        if not isinstance(param_values, dict):
            return {"valid": False, "errors": ["Parameters must be a dictionary"]}

        errors = []
        definitions = {param.name: param for param in self.parameters}
        for name in definitions:
            if name not in param_values:
                errors.append(f"Missing required parameter '{name}'")

        for param_name, param_value in param_values.items():
            param = definitions.get(param_name)
            if param is None:
                errors.append(f"Unknown parameter '{param_name}'")
                continue

            is_valid, error_msg = param.validate(param_value)
            if not is_valid:
                errors.append(f"Parameter '{param_name}': {error_msg}")

        return {"valid": not errors, "errors": errors}

    def to_dict(self) -> Dict[str, Any]:
        """Convert aep to dictionary format for serialization."""
        return {
            "name": self.name,
            "description": self.description,
            "tags": list(self.tags),
            "app": self.app,
            "script_path": self.script_path,
            "version": self.version,
            "parameters": [
                {
                    "name": p.name,
                    "description": p.description,
                    "param_type": p.param_type.value if isinstance(p.param_type, ParameterType) else p.param_type,
                    "default_value": p.default_value,
                }
                for p in self.parameters
            ],
            "returns_value": [
                {
                    "name": r.get("name", ""),
                    "description": r.get("description", ""),
                }
                for r in self.returns_value
            ],
            "action_examples": self.action_examples,
            "history": self.history,
            "plan": self.plan,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AEP":
        """Create a aep from dictionary format."""
        parameters = []
        for p in data.get("parameters", []):
            param_type_str = p["param_type"]
            if isinstance(param_type_str, str) and '[' in param_type_str:
                param_type = param_type_str
            else:
                try:
                    param_type = ParameterType(param_type_str)
                except ValueError:
                    param_type = param_type_str
            
            parameters.append(
                AEPParameter(
                    name=p["name"],
                    description=p["description"],
                    param_type=param_type,
                    default_value=p["default_value"],
                )
            )
        
        returns_value = []
        for r in data.get("returns_value", []):
            returns_value.append(
                {
                    "name": r.get("name", ""),
                    "description": r.get("description", ""),
                }
            )


        return cls(
            name=data["name"],
            description=data["description"],
            action_examples=data["action_examples"],
            parameters=parameters,
            returns_value=returns_value,
            script_path=data["script_path"],
            version=data.get("version", "1.0"),
            tags=set(data.get("tags", [])),
            app=data.get("app", {}),
            history=data.get("history", []),
            plan=data.get("plan", ""),
        )

    def save(self, filepath: str) -> None:
        """Save the AEP and its separate canonical condition file."""
        filepath = Path(filepath)
        with filepath.open("w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
        self.condition.save_condition(str(filepath.parent))
        logger.info(f"💾 Saved aep '{self.name}' to {filepath}")

    @classmethod
    def load(cls, filepath: str) -> "AEP":
        """Load the AEP and its separately stored conditions."""
        filepath = Path(filepath)
        with filepath.open("r", encoding="utf-8") as f:
            data = json.load(f)
        aep = cls.from_dict(data)
        condition_path = filepath.parent / "condition.json"
        if condition_path.exists():
            aep.condition = AEPCondition.load_condition(str(condition_path))
        else:
            logger.warning("Condition file missing for AEP '%s': %s", aep.name, condition_path)
        logger.info(f"📖 Loaded aep '{data['name']}' from {filepath}")
        return aep

    def get_summary(self) -> str:
        """Get a human-readable summary of the aep."""
        summary = [
            f"AEP: {self.name}",
            f"Description: {self.description}",
            f"Version: {self.version}",
        ]
        

        if self.parameters:
            summary.append(f"\nParameters ({len(self.parameters)}):")
            for param in self.parameters:
                summary.append(
                    f"  - {param.name} ({param.param_type.value if isinstance(param.param_type, ParameterType) else param.param_type}): {param.description}"
                )
        
        if self.returns_value:
            summary.append(f"\nReturns ({len(self.returns_value)}):")
            for ret in self.returns_value:
                summary.append(f"  - {ret['name']}: {ret['description']}")

        return "\n".join(summary)

    def __str__(self) -> str:
        return self.get_summary()

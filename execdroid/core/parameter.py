import re
import math
from dataclasses import dataclass
from enum import Enum
from typing import Any, List, Optional, Tuple, Union

class ParameterType(str, Enum):
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    COORDINATE = "coordinate"
    LIST = "list"
    DICT = "dict"


@dataclass
class AEPParameter:
    name: str
    description: str
    param_type: Union[ParameterType, str]  # Can be enum or string like "list[list[string]]"
    default_value: Optional[Any] = None

    def _parse_type(self, type_str: str) -> Tuple[str, Optional[List[Any]]]:
        """
        Recursively parse a type string into a base type and a list of inner parsed types.
        Returns (base_type, inner_types) where inner_types is a list of tuples (base, inners).
        For non-generic types, inner_types is None.
        """
        type_str = type_str.strip()
        match = re.fullmatch(r"(\w+)(?:\[(.*)\])?", type_str)
        if not match:
            raise ValueError(f"Invalid parameter type '{type_str}'")

        base_type, inner_part = match.groups()
        if base_type not in {item.value for item in ParameterType}:
            raise ValueError(f"Unknown parameter type '{base_type}'")
        if inner_part is None:
            return base_type, None
        if base_type not in ("list", "dict"):
            raise ValueError(f"Type '{base_type}' does not accept type arguments")

        # Bare list and dict are the supported untyped container declarations.
        # Split generic arguments only at the outermost comma.
        inner_type_strs = []
        bracket_depth = 0
        current = []
        for ch in inner_part:
            if ch == '[':
                bracket_depth += 1
            elif ch == ']':
                bracket_depth -= 1
                if bracket_depth < 0:
                    raise ValueError(f"Unbalanced brackets in '{type_str}'")
            elif ch == ',' and bracket_depth == 0:
                inner_type_strs.append(''.join(current).strip())
                current = []
                continue
            current.append(ch)
        if bracket_depth != 0:
            raise ValueError(f"Unbalanced brackets in '{type_str}'")
        inner_type_strs.append(''.join(current).strip())

        if not all(inner_type_strs):
            raise ValueError(f"Type '{base_type}' requires nonempty type arguments")
        if base_type == "dict" and len(inner_type_strs) != 2:
            raise ValueError("Type 'dict' requires exactly two type arguments")

        return base_type, [self._parse_type(item) for item in inner_type_strs]

    def _validate_value(self, value: Any, parsed_type: Tuple[str, Optional[List[Any]]]) -> Tuple[bool, Optional[str]]:
        """Validate a value against a parsed type (base_type, inner_types)."""
        base_type, inner_types = parsed_type

        if base_type == "string":
            if not isinstance(value, str):
                return False, f"Expected string, got {type(value).__name__}"
        elif base_type == "integer":
            if not isinstance(value, int) or isinstance(value, bool):
                return False, f"Expected integer, got {type(value).__name__}"
        elif base_type == "float":
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                return False, f"Expected float, got {type(value).__name__}"
            if isinstance(value, float) and not math.isfinite(value):
                return False, "Expected finite float"
        elif base_type == "boolean":
            if not isinstance(value, bool):
                return False, f"Expected boolean, got {type(value).__name__}"
        elif base_type == "coordinate":
            if not isinstance(value, (list, tuple)) or len(value) != 2:
                return False, "Expected coordinate [x, y]"
            if not all(
                isinstance(x, (int, float)) and not isinstance(x, bool)
                and (not isinstance(x, float) or math.isfinite(x))
                for x in value
            ):
                return False, "Coordinate elements must be finite numbers"
        elif base_type == "list":
            if not isinstance(value, list):
                return False, f"Expected list, got {type(value).__name__}"
            if inner_types:
                # One subtype describes a homogeneous list of any length.
                # Multiple subtypes describe a fixed-length positional list.
                if len(inner_types) == 1:
                    expected_types = [inner_types[0]] * len(value)
                else:
                    if len(value) != len(inner_types):
                        return False, f"Expected list of length {len(inner_types)}, got {len(value)}"
                    expected_types = inner_types
                for i, (item, expected_type) in enumerate(zip(value, expected_types)):
                    ok, err = self._validate_value(item, expected_type)
                    if not ok:
                        return False, f"List element at index {i}: {err}"
        elif base_type == "dict":
            if not isinstance(value, dict):
                return False, f"Expected dict, got {type(value).__name__}"
            if inner_types:
                key_type, val_type = inner_types
                for k, v in value.items():
                    ok, err = self._validate_value(k, key_type)
                    if not ok:
                        return False, f"Dict key '{k}': {err}"
                    ok, err = self._validate_value(v, val_type)
                    if not ok:
                        return False, f"Dict value for key '{k}': {err}"
        else:
            return False, f"Unknown parameter type '{base_type}'"

        return True, None

    def validate(self, value: Any) -> Tuple[bool, Optional[str]]:
        """Validate a parameter value, supporting nested generic types."""
        type_str = self.param_type.value if isinstance(self.param_type, ParameterType) else str(self.param_type)
        try:
            parsed = self._parse_type(type_str)
        except (ValueError, RecursionError) as exc:
            return False, str(exc)
        return self._validate_value(value, parsed)

import re
import logging
from dataclasses import dataclass
from enum import Enum
from typing import Any, List, Optional, Tuple, Union

logger = logging.getLogger("execdroid")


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
        # Match generic pattern: TypeName[Inner1, Inner2, ...]
        match = re.match(r'^(\w+)\[([\w\s,\[\]]+)\]$', type_str)
        if not match:
            # Base type (string, integer, etc.)
            return type_str, None

        base_type = match.group(1)
        inner_part = match.group(2)

        # Split inner types by commas, but careful: inner types may contain brackets
        # We'll split at top-level commas (not inside brackets)
        inner_type_strs = []
        bracket_depth = 0
        current = []
        for ch in inner_part:
            if ch == '[':
                bracket_depth += 1
            elif ch == ']':
                bracket_depth -= 1
            elif ch == ',' and bracket_depth == 0:
                inner_type_strs.append(''.join(current).strip())
                current = []
                continue
            current.append(ch)
        if current:
            inner_type_strs.append(''.join(current).strip())

        # Recursively parse each inner type
        inner_parsed = [self._parse_type(it.strip()) for it in inner_type_strs]
        return base_type, inner_parsed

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
        elif base_type == "boolean":
            if not isinstance(value, bool):
                return False, f"Expected boolean, got {type(value).__name__}"
        elif base_type == "coordinate":
            if not isinstance(value, (list, tuple)) or len(value) != 2:
                return False, "Expected coordinate [x, y]"
            if not all(isinstance(x, (int, float)) for x in value):
                return False, "Coordinate elements must be numbers"
        elif base_type == "list":
            if not isinstance(value, list):
                return False, f"Expected list, got {type(value).__name__}"
            if inner_types:
                # Expect one inner type for list (e.g., list[int] or list[list[string]])
                expected_item_type = inner_types[0]
                for i, item in enumerate(value):
                    ok, err = self._validate_value(item, expected_item_type)
                    if not ok:
                        return False, f"List element at index {i}: {err}"
        elif base_type == "dict":
            if not isinstance(value, dict):
                return False, f"Expected dict, got {type(value).__name__}"
            if inner_types:
                # Two inner types: key type and value type (e.g., dict[string, list[int]])
                # If only one is given, assume it applies to keys only? The original code did that,
                # but we'll follow the documented pattern: dict[key_type, value_type]
                if len(inner_types) >= 2:
                    key_type = inner_types[0]
                    val_type = inner_types[1]
                    for k, v in value.items():
                        ok, err = self._validate_value(k, key_type)
                        if not ok:
                            return False, f"Dict key '{k}': {err}"
                        ok, err = self._validate_value(v, val_type)
                        if not ok:
                            return False, f"Dict value for key '{k}': {err}"
                elif len(inner_types) == 1:
                    # Legacy: only key type specified
                    key_type = inner_types[0]
                    for k in value.keys():
                        ok, err = self._validate_value(k, key_type)
                        if not ok:
                            return False, f"Dict key '{k}': {err}"
        else:
            logger.warning(f"Unknown parameter type '{base_type}', skipping validation")

        return True, None

    def validate(self, value: Any) -> Tuple[bool, Optional[str]]:
        """Validate a parameter value, supporting nested generic types."""
        type_str = self.param_type.value if isinstance(self.param_type, ParameterType) else str(self.param_type)
        parsed = self._parse_type(type_str)
        return self._validate_value(value, parsed)

"""JSON projection for application adapters."""
import math
from typing import Any

def json_safe(value: Any) -> Any:
    """Make selected runtime values JSON-compatible even for custom adapters."""
    ancestors: set[int] = set()

    def stringify(item):
        try:
            return str(item)
        except Exception:
            return "[Unserializable value]"

    def clean(item, depth=0):
        if isinstance(item, float) and not math.isfinite(item):
            return None
        if item is None or isinstance(item, (str, int, float, bool)):
            return item
        if depth >= 25:
            return "[Maximum output depth]"
        if isinstance(item, (dict, tuple, list, set)):
            identity = id(item)
            if identity in ancestors:
                return "[Circular reference]"
            ancestors.add(identity)
            try:
                if isinstance(item, dict):
                    return {stringify(k): clean(v, depth + 1) for k, v in item.items()}
                return [clean(v, depth + 1) for v in item]
            finally:
                ancestors.remove(identity)
        return stringify(item)

    return clean(value)

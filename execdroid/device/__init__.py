"""Platform-specific device backends. Android is currently implemented."""
from .android import AndroidDevice

__all__ = ["AndroidDevice"]

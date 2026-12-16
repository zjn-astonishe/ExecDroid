"""
Core AEP definitions and data structures.

This package contains the fundamental classes for defining and managing AEPs:
- AEP: Main AEP class with metadata and actions
- AEPParameter: Parameter definitions with type validation
- AEPCondition: Pre/post execution conditions
"""

from execdroid.core.aep import AEP
from execdroid.core.parameter import AEPParameter, ParameterType
from execdroid.core.condition import AEPCondition, ScreenCondition, UICondition

__all__ = [
    "AEP",
    "AEPParameter",
    "AEPCondition",
    "ParameterType",
    "ScreenCondition",
    "UICondition",
]

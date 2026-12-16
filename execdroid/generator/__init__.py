"""
AEP generation module for ExecDroid.

This module provides tools for generating aeps from trajectories and
creating executable scripts from aep definitions.
"""

from execdroid.generator.aep_generator import (
    AEPGenerator,
    generate_aeps_from_trajectory,
)
from execdroid.generator.script_generator import (
    ScriptGenerator,
    generate_scripts_from_aeps,
    generate_script_from_aep,
)
from execdroid.generator.metadata_generator import MetadataGenerator

__all__ = [
    "AEPGenerator",
    "generate_aeps_from_trajectory",
    "ScriptGenerator",
    "generate_scripts_from_aeps",
    "generate_script_from_aep",
    "MetadataGenerator",
]

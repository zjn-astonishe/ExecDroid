"""
ExecDroid - Enhanced Mobile AEP Abstraction System.

This package provides a complete framework for managing mobile automation AEPs:

Core Components:
- AEP: Parameterized, reusable action sequences
- AEPParameter: Parameter definitions with type validation
- AEPCondition: UI state validation (pre/post conditions)
- AEPLevel: Three-tier hierarchy (COMPOSITE, WORKFLOW, REASONING)

Management:
- AEPLibrary: Organize and search AEPs
- AEPExecutor: Execute AEPs with context awareness
- AEPGenerator: Generate AEPs from trajectories
- ScriptGenerator: Generate executable Python scripts

Trajectory Analysis:
- TrajectoryLoader: Load and parse trajectory data
- TrajectoryMerger: Merge similar actions into higher-level workflows
- ScreenSimilarityComputer: Compute UI similarity metrics

Utilities:
- OllamaEmbedding: Text embedding for semantic similarity
- KeywordExtractor: Extract keywords from text
- OCRTextExtractor: Extract text from UI elements using OCR
"""

from execdroid.interfaces import Explorer, ExplorationResult

# Core classes
from execdroid.core.aep import AEP, AEPLevel
from execdroid.core.parameter import AEPParameter, ParameterType
from execdroid.core.condition import UICondition, ScreenCondition, AEPCondition

# Management classes
from execdroid.library import AEPLibrary, AEPMetadata
from execdroid.execution import AEPExecutor, ExecutionContext, ExecutionResult
from execdroid.generator import (
    AEPGenerator,
    generate_aeps_from_trajectory,
    batch_generate_reasoning_aeps,
    ScriptGenerator,
    generate_scripts_from_aeps,
    generate_script_from_aep,
)

# Trajectory processing
from execdroid.trajectory import (
    TrajectoryLoader,
    TrajectoryMerger,
    Action,
    SubGoal,
)

from execdroid.analysis import ScreenSimilarityComputer

# Utilities
from execdroid.utils import (
    OllamaEmbedding,
    LocalHuggingFaceEmbedding,
    KeywordExtractor,
    OCRTextExtractor,
    ocr_extract,
)

__version__ = "2.0.0"

__all__ = [
    "Explorer",
    "ExplorationResult",
    # Core
    "AEP",
    "AEPLevel",
    "AEPParameter",
    "AEPCondition",
    "AEPLibrary",
    "AEPMetadata",
    "AEPExecutor",
    "AEPGenerator",
    "ParameterType",
    "UICondition",
    "ScreenCondition",
    
    # Management
    "AEPLibrary",
    "AEPMetadata",
    "AEPExecutor",
    "AEPGenerator",
    "ScriptGenerator",
    
    # Execution
    "ExecutionContext",
    "ExecutionResult",
    
    # Trajectory
    "TrajectoryLoader",
    "TrajectoryMerger",
    "ScreenSimilarityComputer",
    "Action",
    "SubGoal",
    
    # Utilities
    "OllamaEmbedding",
    "LocalHuggingFaceEmbedding",
    "KeywordExtractor",
    "OCRTextExtractor",
    "ocr_extract",
    
    # Convenience functions
    "generate_aeps_from_trajectory",
    "batch_generate_reasoning_aeps",
    "generate_scripts_from_aeps",
    "generate_script_from_aep",
]

# ExecDroid - Mobile AEP Management System

A refactored and modularized AEP management system for mobile automation, formerly known as the routine system.

## Architecture Overview

ExecDroid is organized into several key modules:

### Core Module (`core/`)
- **aep.py**: Main AEP class definition with parameter validation and hierarchy support
- **parameter.py**: Parameter types and validation logic
- **condition.py**: UI state conditions for AEP preconditions and postconditions

### Trajectory Module (`trajectory/`)
- **loader.py**: Load trajectory data from recorded sessions
- **merger.py**: Merge similar actions to create higher-level workflows
- **actions.py**: Action and SubGoal dataclasses

### Analysis Module (`analysis/`)
- **screen_similarity.py**: Compute UI state similarity using various algorithms

### Generator Module (`generator/`)
- **aep_generator.py**: Generate AEPs from trajectories using LLM
- **script_generator.py**: Convert AEPs into executable Python scripts

### Execution Module (`execution/`)
- **executor.py**: Execute AEPs with context awareness and error handling
- **context.py**: Execution context management
- **result.py**: Execution result tracking

### Library Module (`library/`)
- **library.py**: Manage and organize AEPs, search and retrieval

### Utils Module (`utils/`)
- **embedding.py**: Text embedding utilities for semantic similarity
- **keywords.py**: Keyword extraction for search
- **ocr.py**: OCR text extraction from UI elements

## Key Changes from Routine System

1. **Terminology**: All "routine" references replaced with "AEP"
2. **Modularization**: Large files split into focused modules
3. **Better Organization**: Clear separation of concerns
4. **Improved Imports**: Cleaner import paths and dependencies

## AEP Hierarchy

ExecDroid supports a three-tier AEP hierarchy:

1. **COMPOSITE**: Single-screen multi-step operations
2. **WORKFLOW**: Complete task sequences across multiple screens  
3. **REASONING**: Task execution text summaries for guiding LLM reasoning

## Usage Example

```python
from execdroid import AEP, AEPLibrary, AEPExecutor

# Create or load AEPs
library = AEPLibrary()

# Search for AEPs
results = library.search_aeps("set alarm")

# Execute an AEP
executor = AEPExecutor()
result = await executor.execute(aep, parameters)
```

## Migration Notes

If you're migrating from the old routine system:

- Replace `from droidrun.routine` with `from execdroid`
- Replace `Routine` with `AEP`
- Replace `RoutineLibrary` with `AEPLibrary`
- Replace `RoutineExecutor` with `AEPExecutor`
- Replace `RoutineGenerator` with `AEPGenerator`

The standalone Android device backend is now in `device/android/`; `device/ios/` is an unimplemented placeholder; the external Explorer contract is in `interfaces/`. See the root README for setup and the optional DroidRun integration.

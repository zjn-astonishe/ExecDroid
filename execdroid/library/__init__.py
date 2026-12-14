"""
AEP library management module.

This module provides tools for:
- Organizing and managing aeps
- Searching and retrieving aeps
- Tracking aep execution statistics
- Building and maintaining aep indices
"""

from execdroid.library.metadata import AEPMetadata
from execdroid.library.library import AEPLibrary
from execdroid.library.indexing import AEPIndexManager
from execdroid.library.search import AEPSearchEngine
from execdroid.library.cache import AEPCache

__all__ = [
    "AEPMetadata",
    "AEPLibrary",
    "AEPIndexManager",
    "AEPSearchEngine",
    "AEPCache",
]

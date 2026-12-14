"""
Utility modules for ExecDroid.

This package contains helper classes and functions:
- embedding: Text embedding utilities for semantic similarity
- keywords: Keyword extraction from text
- ocr: OCR text extraction from UI elements
"""

from execdroid.utils.embedding import OllamaEmbedding, LocalHuggingFaceEmbedding
from execdroid.utils.keywords import KeywordExtractor
from execdroid.utils.ocr import OCRTextExtractor, ocr_extract

__all__ = [
    "OllamaEmbedding",
    "LocalHuggingFaceEmbedding",
    "KeywordExtractor",
    "OCRTextExtractor",
    "ocr_extract",
]

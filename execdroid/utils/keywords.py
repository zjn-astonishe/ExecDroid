"""
Keyword extraction utilities for aep tagging and search.

This module provides tools for extracting meaningful keywords from text
for categorization and search functionality.
"""

import spacy
from typing import List

class KeywordExtractor:
    """Extract keywords from text using NLP."""
    
    def __init__(self):
        """Initialize the keyword extractor with spaCy model."""
        self.nlp = spacy.load("en_core_web_sm")

    def extract(self, text: str) -> List[str]:
        """Extract keywords from text.
        
        Args:
            text: Input text to extract keywords from
            
        Returns:
            List of extracted keywords
        """
        doc = self.nlp(text)
        keywords = []
        for token in doc:
            if token.is_stop or token.is_punct:
                continue
            keywords.append(token.text)
        return keywords

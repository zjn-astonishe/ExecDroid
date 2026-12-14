"""
Embedding utilities for semantic similarity calculations.

This module provides tools for:
- Ollama embedding API wrapper
- Text similarity calculations
- Semantic vector representations
"""

import logging
import numpy as np
import requests
from typing import List, Optional

# Optional import for local HuggingFace models
try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    SENTENCE_TRANSFORMERS_AVAILABLE = False

logger = logging.getLogger(__name__)

class OllamaEmbedding:
    """Wrapper for Ollama embedding API."""
    
    def __init__(self, 
            base_url: str = "http://localhost:11434", model_name: str = "all-minilm:l6-v2"
        ):
        """Initialize Ollama embedding client.
        
        Args:
            base_url: Ollama server base URL
            model_name: Name of the embedding model deployed in Ollama
        """
        self.base_url = base_url.rstrip('/')
        self.model_name = model_name
        self.embed_url = f"{self.base_url}/api/embeddings"
        logger.debug(f"Initialized Ollama embedding client: {self.embed_url}, model: {self.model_name}")
    
    def encode(self, texts: List[str], show_progress_bar: bool = False) -> np.ndarray:
        """Encode texts to embeddings using Ollama API.
        
        Args:
            texts: List of texts to encode
            show_progress_bar: Whether to show progress (ignored for compatibility)
            
        Returns:
            Array of embeddings
        """
        if not texts:
            return np.array([])
        
        embeddings = []
        for text in texts:
            try:
                response = requests.post(
                    self.embed_url,
                    json={
                        "model": self.model_name,
                        "prompt": text
                    },
                    timeout=30
                )
                response.raise_for_status()
                embedding = response.json().get("embedding", [])
                embeddings.append(np.array(embedding))
            except Exception as e:
                logger.warning(f"Failed to get embedding from Ollama for text '{text[:30]}...': {e}")
                # Return zero vector as fallback
                embeddings.append(np.zeros(384))  # all-minilm-l6-v2 has 384 dimensions
        
        return np.array(embeddings)
    
    def similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate similarity between two vectors using cosine similarity.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Similarity score between -1.0 and 1.0
        """
        return self._cosine_similarity(vec1, vec2)

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two vectors.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Similarity score between -1.0 and 1.0
        """
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)


class LocalHuggingFaceEmbedding:
    """Wrapper for local HuggingFace embedding models using sentence-transformers.
    
    This class allows you to use locally downloaded HuggingFace models for embeddings
    without requiring an external API service like Ollama.
    
    Example:
        # Using a local model
        embedder = LocalHuggingFaceEmbedding(model_name="all-MiniLM-L6-v2")
        
        # Using a model from a custom path
        embedder = LocalHuggingFaceEmbedding(model_path="/path/to/local/model")
    """
    
    def __init__(self, 
            model_name: str = "all-MiniLM-L6-v2",
            model_path: Optional[str] = None,
            device: Optional[str] = None
        ):
        """Initialize local HuggingFace embedding client.
        
        Args:
            model_name: Name of the HuggingFace model (e.g., "all-MiniLM-L6-v2")
            model_path: Optional local path to the model. If provided, loads from this path
                       instead of downloading from HuggingFace
            device: Device to run the model on ('cpu', 'cuda', 'mps', etc.). 
                   If None, automatically detects the best available device
                   
        Raises:
            ImportError: If sentence-transformers is not installed
        """
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            raise ImportError(
                "sentence-transformers is required for LocalHuggingFaceEmbedding. "
                "Install it with: pip install sentence-transformers"
            )
        
        # Load model from local path or HuggingFace
        model_source = model_path if model_path else model_name
        
        try:
            self.model = SentenceTransformer(model_source, device=device)
            self.model_name = model_name
            self.model_path = model_path
            logger.info(f"Initialized local HuggingFace embedding model: {model_source}")
        except Exception as e:
            logger.error(f"Failed to load model '{model_source}': {e}")
            raise
    
    def encode(self, texts: List[str], show_progress_bar: bool = False) -> np.ndarray:
        """Encode texts to embeddings using local HuggingFace model.
        
        Args:
            texts: List of texts to encode
            show_progress_bar: Whether to show progress bar during encoding
            
        Returns:
            Array of embeddings
        """
        if not texts:
            return np.array([])
        
        try:
            embeddings = self.model.encode(
                texts,
                show_progress_bar=show_progress_bar,
                convert_to_numpy=True
            )
            return embeddings
        except Exception as e:
            logger.error(f"Failed to encode texts: {e}")
            # Return zero vectors as fallback
            embedding_dim = self.model.get_sentence_embedding_dimension()
            return np.zeros((len(texts), embedding_dim))
    
    def similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate similarity between two vectors using cosine similarity.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Similarity score between -1.0 and 1.0
        """
        return self._cosine_similarity(vec1, vec2)
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """
        Calculate cosine similarity between two vectors.
        
        Args:
            vec1: First vector
            vec2: Second vector
            
        Returns:
            Similarity score between -1.0 and 1.0
        """
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of the embeddings produced by this model.
        
        Returns:
            Embedding dimension
        """
        return self.model.get_sentence_embedding_dimension()

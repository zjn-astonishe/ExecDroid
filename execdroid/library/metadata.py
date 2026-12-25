"""
AEP metadata for indexing and retrieval.

This module provides lightweight metadata structures for fast aep search and filtering.
"""

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Any, Union
from pathlib import Path

from execdroid.core.aep import AEP
from execdroid.utils.keywords import KeywordExtractor

logger = logging.getLogger(__name__)

@dataclass
class AEPMetadata:
    """
    Lightweight aep metadata for indexing and retrieval.
    Contains only essential information needed for searching and filtering.
    
    Attributes:
        name: Unique identifier for the aep
        tags: Set of searchable keywords
        description: Human-readable description
        app: Application context (package/activity names)
        aep_path: Path to aep JSON file
        script_path: Path to executable script
        embedding: Vector representation for semantic search
        success_counter: Number of successful executions
        failure_counter: Number of failed executions
        reliability_score: Success rate (0.0 to 1.0)
        trajectory_path: Path to the trajectory used for aep updates
    """
    name: str
    tags: Set[str]
    description: str
    app: Union[Dict[str, List[str]], Dict[str, str]]
    aep_path: str
    script_path: str
    embedding: Optional[List[float]] = None
    estimated_duration: Optional[float] = None
    success_counter: int = 0
    failure_counter: int = 0
    reliability_score: float = 1.0
    trajectory_path: List[str] = field(default_factory=list)
    trajectory_versions: Dict[str, str] = field(default_factory=dict)
    evolution_history: List[Dict[str, Any]] = field(default_factory=list)
    
    @classmethod
    def from_aep(cls, aep: AEP, aep_path: Union[str, Path], embedding_model=None) -> "AEPMetadata":
        """
        Create metadata from a full AEP object.
        
        Args:
            aep: The aep to extract metadata from
            aep_path: Path to the aep file
            embedding_model: Optional embedding model for semantic search
            
        Returns:
            AEPMetadata instance
        """
        # Compute embedding
        embedding = cls._compute_embedding(aep, embedding_model)
        
        # Extract and enrich tags
        tags = cls._extract_tags(aep)
        
        return cls(
            name=aep.name,
            app=aep.app,
            tags=tags,
            description=aep.description,
            aep_path=str(aep_path),
            script_path=aep.script_path,
            embedding=embedding,
        )
    
    @staticmethod
    def _compute_embedding(aep: AEP, embedding_model) -> Optional[List[float]]:
        """Compute embedding vector for a aep."""
        if not embedding_model:
            return None
            
        try:
            # Use task history or description
            text = aep.history[-1] if aep.history else aep.description
            embedding_array = embedding_model.encode([text])
            return embedding_array[0].tolist() if len(embedding_array) > 0 else None
        except Exception:
            return None
    
    @staticmethod
    def _extract_tags(aep: AEP) -> Set[str]:
        """Extract and enrich tags from aep."""
        tags = aep.tags.copy()
        keyword_extractor = KeywordExtractor()
        
        # Extract keywords from description
        keywords = keyword_extractor.extract(aep.description)
        
        # Extract keywords from history
        for item in aep.history:
            keywords.extend(keyword_extractor.extract(item))
        
        # Normalize to lowercase and add to tags
        tags.update(kw.lower() for kw in keywords)
        
        return tags
    
    @classmethod
    def from_index_entry(cls, name: str, entry: Dict[str, Any]) -> "AEPMetadata":
        """
        Create metadata from an index entry.
        
        Args:
            name: AEP name
            entry: Dictionary containing aep metadata
            
        Returns:
            AEPMetadata instance
        """
        return cls(
            name=name,
            tags=set(entry.get("tags", [])),
            app=entry.get("app", {}),
            description=entry.get("description", ""),
            aep_path=entry.get("aep_path", ""),
            script_path=entry.get("script_path", ""),
            embedding=entry.get("embedding"),
            estimated_duration=entry.get("estimated_duration", 0),
            success_counter=entry.get("success_counter", 0),
            failure_counter=entry.get("failure_counter", 0),
            reliability_score=entry.get("reliability_score", 1.0),
            trajectory_path=entry.get("trajectory_path", []),
            trajectory_versions=entry.get("trajectory_versions", {}),
            evolution_history=entry.get("evolution_history", []),
        )
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AEPMetadata":
        """
        Create metadata from a dictionary.
        
        Args:
            data: Dictionary containing aep metadata with 'name' key
            
        Returns:
            AEPMetadata instance
        """
        return cls.from_index_entry(data["name"], data)
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert metadata to dictionary for serialization.
        
        Returns:
            Dictionary representation suitable for JSON serialization
        """
        return {
            "name": self.name,
            "tags": sorted(list(self.tags)),  # Sort for consistent output
            "description": self.description,
            "app": self.app,
            "aep_path": self.aep_path,
            "script_path": self.script_path,
            "embedding": self.embedding,
            "estimated_duration": self.estimated_duration,
            "success_counter": self.success_counter,
            "failure_counter": self.failure_counter,
            "reliability_score": self.reliability_score,
            "trajectory_path": self.trajectory_path,
            "trajectory_versions": self.trajectory_versions,
            "evolution_history": self.evolution_history,
        }
    
    def update_reliability(self, success: bool, trajectory_path: str,
                           base_version: Optional[str] = None) -> None:
        """
        Update reliability metrics based on execution result.
        
        Args:
            success: Whether the execution was successful
            trajectory_path: Path to the trajectory used for aep updates
        """
        if success:
            self.success_counter += 1
        else:
            self.failure_counter += 1
            if trajectory_path:
                if trajectory_path not in self.trajectory_path:
                    self.trajectory_path.append(trajectory_path)
                if base_version is not None:
                    self.trajectory_versions[trajectory_path] = base_version
                else:
                    self.trajectory_versions.pop(trajectory_path, None)
                logger.info(f"Added trajectory to aep '{self.name}': {trajectory_path}")
        
        total = self.success_counter + self.failure_counter
        self.reliability_score = self.success_counter / total if total > 0 else 1.0

    def update_estimated_duration(self, duration: float) -> None:
        """
        Update the estimated duration based on new execution data.
        
        Args:
            duration: Duration of the latest execution in seconds
        """
        if self.estimated_duration == 0 or self.estimated_duration is None:
            self.estimated_duration = duration
        else:
            # Simple moving average with a weight of 0.5 for new data
            self.estimated_duration = (self.estimated_duration + duration) / 2

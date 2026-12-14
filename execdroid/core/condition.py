"""
Simplified condition system for aep pre/post UI state validation.

This module provides:
- Extraction of UI state from aep's first action (precondition)
- Extraction of UI state from aep's last action (postcondition)
- Serialization to documents/conditions.json
"""

import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("execdroid.condition")


@dataclass
class UICondition:
    """
    Represents the UI state condition of a aep, including:
    - Resource ID
    - Class name
    - Content description
    - Bounds
    - State (checked, enabled, etc.)
    """
    resource_id: Optional[str] = None
    class_name: Optional[str] = None
    content: Optional[str] = None
    bounds: Optional[str] = None
    state: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "resource_id": self.resource_id,
            "class_name": self.class_name,
            "content": self.content,
            "bounds": self.bounds,
            "state": self.state,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UICondition":
        """Create from dictionary."""
        return cls(
            resource_id=data.get("resourceId"),
            class_name=data.get("className"),
            content=data.get("text"),
            bounds=data.get("bounds"),
            state=data.get("state_desc"),
        )
    
    def __str__(self) -> str:
        parts = []
        if self.resource_id:
            parts.append(f"id={self.resource_id}")
        if self.class_name:
            parts.append(f"class={self.class_name}")
        if self.content:
            parts.append(f"content={self.content}")
        if self.bounds:
            parts.append(f"bounds={self.bounds}")
        if self.state:
            parts.append(f"state={self.state}")
        return ", ".join(parts) if parts else "empty_ui_condition"


@dataclass
class ScreenCondition:
    """
    Represents a aep condition, including:
    - Package name
    - Activity name
    - List of UI conditions (for multiple elements in the screen)
    """
    
    package_name: Optional[str] = None
    activity_name: Optional[str] = None
    screen_width: Optional[int] = None
    screen_height: Optional[int] = None
    ui_state: Optional[List[UICondition]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "package_name": self.package_name,
            "activity_name": self.activity_name,
            "screen_width": self.screen_width,
            "screen_height": self.screen_height,
            "ui_state": [cond.to_dict() for cond in self.ui_state] if self.ui_state else None,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScreenCondition":
        """Create from dictionary."""
        return cls(
            package_name=data.get("package_name"),
            activity_name=data.get("activity_name"),
            screen_width=data.get("screen_width"),
            screen_height=data.get("screen_height"),
            ui_state=[UICondition.from_dict(cond_data) for cond_data in data.get("ui_state", [])] if data.get("ui_state") else None,
        )
    
    def __str__(self) -> str:
        parts = []
        if self.package_name:
            parts.append(f"package={self.package_name}")
        if self.activity_name:
            parts.append(f"activity={self.activity_name}")
        if self.ui_state:
            parts.append(f"ui_state={self.ui_state}")
        return ", ".join(parts) if parts else "empty_screen_condition"
    
    def check(
            self, 
            device_state: Dict[str, Any],
            match_algorithm: str = 'hungarian',
            bounds_metric: str = 'manhattan',
            iou_weight: float = 0.5,
            dist_weight: float = 0.5,
            weights_with_id: Optional[Tuple[float, float, float, float]] = None,
            weights_without_id: Optional[Tuple[float, float, float, float]] = None,
            embedding_cache_size: int = 10000,
            similarity_threshold: float = 0.7,
        ) -> bool:
        """Check if the screen condition is satisfied given the current device state."""
        if self.package_name and device_state.get("package_name") != self.package_name:
            return False
        if self.activity_name and device_state.get("activity_name") != self.activity_name:
            return False
        
        # Import here to avoid circular dependency
        from execdroid.analysis.screen_similarity import ScreenSimilarityComputer
        
        self.similarity_computer = ScreenSimilarityComputer(
            match_algorithm=match_algorithm,
            bounds_metric=bounds_metric,
            iou_weight=iou_weight,
            dist_weight=dist_weight,
            weights_with_id=weights_with_id,
            weights_without_id=weights_without_id,
            embedding_cache_size=embedding_cache_size,
        )
        sim = self.similarity_computer.calculate_ui_similarity(
            ui_state1=self.ui_state, 
            ui_state2=device_state["ui_state"], 
            screen_width1=self.screen_width, 
            screen_height1=self.screen_height, 
            screen_width2=device_state["screen_width"], 
            screen_height2=device_state["screen_height"]
        )

        if sim < similarity_threshold:
            return False

        return True


@dataclass
class AEPCondition:
    """
    Represents a aep condition, including:
    - Precondition (UI state before aep execution)
    - Postcondition (UI state after aep execution)
    """
    precondition: Optional[ScreenCondition] = None
    postcondition: Optional[ScreenCondition] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "precondition": self.precondition.to_dict() if self.precondition else None,
            "postcondition": self.postcondition.to_dict() if self.postcondition else None,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AEPCondition":
        """Create from dictionary."""
        return cls(
            precondition=ScreenCondition.from_dict(data["precondition"]) if data.get("precondition") else None,
            postcondition=ScreenCondition.from_dict(data["postcondition"]) if data.get("postcondition") else None,
        )
    
    def __str__(self) -> str:
        parts = []
        if self.precondition:
            parts.append(f"Pre: [{self.precondition}]")
        if self.postcondition:
            parts.append(f"Post: [{self.postcondition}]")
        return "; ".join(parts) if parts else "empty_aep_condition"

    def save_condition(self, output_path: str) -> None:
        """Save aep conditions to JSON file."""
        output_file = Path(output_path) / "condition.json"
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        data = self.to_dict()
        
        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        
        logger.info(f"💾 Saved aep condition to {output_path}")

    @classmethod
    def load_condition(cls, input_path: str) -> "AEPCondition":
        """Load aep condition from JSON file."""
        input_file = Path(input_path)
        if input_file.is_dir():
            input_file = input_file / "condition.json"
            
        with open(input_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        
        condition = cls.from_dict(data)
        
        logger.info("Loaded aep conditions from %s", input_file)
        return condition

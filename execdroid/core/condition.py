"""
Simplified condition system for aep pre/post UI state validation.

This module provides:
- Extraction of UI state from aep's first action (precondition)
- Extraction of the final observed UI state (postcondition)
- Serialization to condition.json beside aep.json
"""

import json
import logging
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from execdroid.core.condition_matching import anchor_summary, compare_ui_structure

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
        """Deserialize the canonical condition.json format."""
        return cls(
            resource_id=data["resource_id"],
            class_name=data["class_name"],
            content=data["content"],
            bounds=data["bounds"],
            state=data["state"],
        )

    @classmethod
    def from_ui_element(cls, element: Dict[str, Any]) -> "UICondition":
        """Convert a raw accessibility element into a condition."""
        return cls(
            resource_id=element.get("resourceId") or "",
            class_name=element.get("className") or "",
            content=element.get("text") or "",
            bounds=element.get("bounds") or "",
            state=element.get("state_desc") or "",
        )

    def to_ui_element(self) -> Dict[str, Any]:
        """Adapt a condition to ScreenSimilarityComputer's UI input."""
        return {
            "resourceId": self.resource_id or "",
            "className": self.class_name or "",
            "text": self.content or "",
            "bounds": self.bounds or "",
            "state_desc": self.state or "",
        }
    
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
            "ui_state": [cond.to_dict() for cond in self.ui_state] if self.ui_state is not None else None,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ScreenCondition":
        """Deserialize the canonical condition.json format."""
        tree = data["ui_state"]
        if tree is not None and not isinstance(tree, list):
            raise ValueError("Condition ui_state must be a list or null")
        return cls(
            package_name=data["package_name"],
            activity_name=data["activity_name"],
            screen_width=data["screen_width"],
            screen_height=data["screen_height"],
            ui_state=[UICondition.from_dict(element) for element in tree] if tree is not None else None,
        )

    @classmethod
    def from_observation(cls, observation: Dict[str, Any]) -> "ScreenCondition":
        """Construct a condition from one raw UI observation."""
        tree = observation.get("ui_state")
        return cls(
            package_name=observation.get("package_name"),
            activity_name=observation.get("activity_name"),
            screen_width=observation.get("screen_width"),
            screen_height=observation.get("screen_height"),
            ui_state=[UICondition.from_ui_element(element) for element in tree] if tree is not None else None,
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
            weights_with_id: Optional[Tuple[float, float, float, float, float]] = None,
            weights_without_id: Optional[Tuple[float, float, float, float, float]] = None,
            embedding_cache_size: int = 10000,
            similarity_threshold: float = 0.7,
            *,
            similarity_computer=None,
            diagnostics: Optional[Dict[str, Any]] = None,
        ) -> bool:
        """Check screen structure and record the decision when requested."""
        def reject(reason: str) -> bool:
            if diagnostics is not None:
                diagnostics["reason"] = reason
            return False

        if diagnostics is not None:
            diagnostics.clear()
            diagnostics["threshold"] = similarity_threshold

        if device_state is None:
            logger.info("Condition check failed: device state is None")
            return reject("device_state_unavailable")
        if self.package_name and device_state.get("package_name") != self.package_name:
            logger.info("Condition package mismatch: expected=%s actual=%s",
                        self.package_name, device_state.get("package_name"))
            return reject("package_mismatch")
        current_activity = device_state.get("activity_name")
        if self.activity_name and current_activity and current_activity != self.activity_name:
            logger.info("Condition activity mismatch: expected=%s actual=%s",
                        self.activity_name, current_activity)
            return reject("activity_mismatch")
        if diagnostics is not None:
            diagnostics["activity_observed"] = bool(current_activity)

        if not self.ui_state:
            # Missing activity metadata is not positive proof of an
            # activity-only condition. A verified package can suffice.
            satisfied = bool(self.package_name or
                             (self.activity_name and current_activity == self.activity_name))
            if diagnostics is not None:
                diagnostics["reason"] = "metadata_match" if satisfied else "metadata_unverified"
            return satisfied

        tree = device_state.get("ui_state")
        dimensions = (self.screen_width, self.screen_height,
                      device_state.get("screen_width"), device_state.get("screen_height"))
        if not isinstance(tree, list) or not tree or not all(
                isinstance(value, (int, float)) and not isinstance(value, bool)
                and math.isfinite(value) and value > 0
                for value in dimensions):
            logger.info("Condition state unavailable or screen dimensions invalid")
            return reject("invalid_screen_observation")

        reference = [element.to_ui_element() for element in self.ui_state]
        current = [UICondition.from_ui_element(element).to_ui_element() for element in tree]
        match = compare_ui_structure(
            reference, current, reference_size=dimensions[:2], current_size=dimensions[2:]
        )
        logger.info(
            "Condition structure similarity: %.3f (threshold %.3f), "
            "anchors=%.3f (coverage %.3f, matched=%d/%d), layout=%.3f, "
            "collections=%.3f, dynamic=%d/%d, state_conflicts=%d, modal_conflict=%s, body_conflict=%s",
            match.score, similarity_threshold, match.anchor_score, match.anchor_coverage,
            match.matched_count, match.reference_count, match.layout_score,
            match.collection_score, match.reference_dynamic_count, match.current_dynamic_count,
            len(match.state_conflicts), match.modal_conflict, match.body_conflict,
        )
        logger.debug("Condition missing=%s unexpected=%s state_conflicts=%s",
                     anchor_summary(match.missing), anchor_summary(match.unexpected),
                     anchor_summary(match.state_conflicts))
        if diagnostics is not None:
            diagnostics.update(
                score=match.score, anchor_score=match.anchor_score,
                anchor_coverage=match.anchor_coverage,
                layout_score=match.layout_score, collection_score=match.collection_score,
                matched_count=match.matched_count, reference_count=match.reference_count,
                reference_dynamic_count=match.reference_dynamic_count,
                current_dynamic_count=match.current_dynamic_count,
                missing=anchor_summary(match.missing),
                unexpected=anchor_summary(match.unexpected),
                state_conflicts=anchor_summary(match.state_conflicts),
                modal_conflict=match.modal_conflict, body_conflict=match.body_conflict,
                distinctive_count=match.distinctive_count,
            )
        if match.state_conflicts:
            return reject("state_conflict")
        if match.modal_conflict:
            return reject("modal_conflict")
        if match.body_conflict:
            return reject("body_structure_conflict")
        # Generic layout is never enough to compensate for missing identity.
        # Keep a separate coverage floor, including for sparse conditions.
        coverage_floor = min(similarity_threshold, 0.65)
        if match.reference_count and (
                not match.matched_count or match.anchor_coverage < coverage_floor):
            return reject("insufficient_anchor_coverage")
        if match.score < similarity_threshold:
            return reject("low_structure_similarity")
        strong_identity = match.matched_count >= 2 and match.distinctive_count > 0
        if self.activity_name and not current_activity and (
                not self.package_name or not strong_identity):
            # If activity evidence is absent, require at least two UI anchors.
            return reject("activity_unverified_sparse_structure")
        if strong_identity:
            if diagnostics is not None:
                diagnostics["reason"] = "structure_match"
            return True

        # Retain the existing conservative full-screen fallback for sparse
        # screens. No new model or LLM is introduced by structural matching.
        if similarity_computer is None:
            from execdroid.analysis.screen_similarity import ScreenSimilarityComputer
            similarity_computer = ScreenSimilarityComputer(
                match_algorithm=match_algorithm,
                bounds_metric=bounds_metric,
                iou_weight=iou_weight,
                dist_weight=dist_weight,
                weights_with_id=weights_with_id,
                weights_without_id=weights_without_id,
                embedding_cache_size=embedding_cache_size,
            )
        sim = similarity_computer.calculate_ui_similarity(
            ui_state1=reference,
            ui_state2=current,
            screen_width1=self.screen_width,
            screen_height1=self.screen_height,
            screen_width2=device_state["screen_width"],
            screen_height2=device_state["screen_height"],
        )
        logger.info("Condition UI similarity: %.3f (threshold %.3f)", sim, similarity_threshold)
        if diagnostics is not None:
            diagnostics["fallback_score"] = float(sim)
            diagnostics["reason"] = "fallback_match" if sim >= similarity_threshold else "low_fallback_similarity"
        return sim >= similarity_threshold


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
            precondition=ScreenCondition.from_dict(data["precondition"]) if data["precondition"] is not None else None,
            postcondition=ScreenCondition.from_dict(data["postcondition"]) if data["postcondition"] is not None else None,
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

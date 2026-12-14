"""
AEP library indexing management.

Handles building, maintaining and querying hierarchical indexes for fast aep retrieval.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Set
from collections import defaultdict

from execdroid.core.aep import AEP, AEPLevel
from execdroid.library.metadata import AEPMetadata

logger = logging.getLogger("ExecDroid.library.indexing")


class AEPIndexManager:
    """Manages hierarchical indexing for aeps."""
    
    def __init__(self, library_path: Path):
        self.library_path = library_path
        self.tag_index_file = library_path / "category" / "by_tag.json"
        self.app_index_file = library_path / "category" / "by_app.json"
        self.dependency_index_file = library_path / "category" / "dependency_graph.json"
        
        # Metadata files by level
        self.metadata_composite_file = library_path / "metadata_composite.json"
        self.metadata_workflow_file = library_path / "metadata_workflow.json"
        self.metadata_reasoning_file = library_path / "metadata_reasoning.json"
        
        # In-memory indexes
        self._aeps_by_level: Dict[AEPLevel, Set[str]] = {
            AEPLevel.COMPOSITE: set(),
            AEPLevel.WORKFLOW: set(),
            AEPLevel.REASONING: set(),
        }
        self._aeps_by_tag: Dict[str, Set[str]] = defaultdict(set)
        self._aeps_by_app: Dict[str, Dict[str, Set[str]]] = {
            "package_name": defaultdict(set),
            "activity_name": defaultdict(set),
        }
        self._aep_relationships: Dict[str, Dict[str, List[str]]] = defaultdict(
            lambda: {"depends_on": [], "depended_by": []}
        )
        
        # AEP metadata storage - separate by level
        self.aep_metadata_composite: Dict[str, AEPMetadata] = {}
        self.aep_metadata_workflow: Dict[str, AEPMetadata] = {}
        self.aep_metadata_reasoning: Dict[str, AEPMetadata] = {}
    
    def get_aep_metadata(self, aep_name: str) -> List[AEPMetadata]:
        """Get aep metadata by name, checking all level-specific dictionaries."""
        results = []
        if aep_name in self.aep_metadata_composite:
            results.append(self.aep_metadata_composite[aep_name])
        if aep_name in self.aep_metadata_workflow:
            results.append(self.aep_metadata_workflow[aep_name])
        if aep_name in self.aep_metadata_reasoning:
            results.append(self.aep_metadata_reasoning[aep_name])
        return results
    
    def get_all_aep_metadata(self) -> Dict[str, AEPMetadata]:
        """Get all aep metadata as a unified dictionary."""
        all_metadata = {}
        all_metadata.update(self.aep_metadata_composite)
        all_metadata.update(self.aep_metadata_workflow)
        all_metadata.update(self.aep_metadata_reasoning)
        return all_metadata
    
    def get_composite_aep_metadata(self) -> Dict[str, AEPMetadata]:
        """Get metadata for composite aeps."""
        return self.aep_metadata_composite
    
    def get_workflow_aep_metadata(self) -> Dict[str, AEPMetadata]:
        """Get metadata for workflow aeps."""
        return self.aep_metadata_workflow
    
    def get_reasoning_aep_metadata(self) -> Dict[str, AEPMetadata]:
        """Get metadata for reasoning aeps."""
        return self.aep_metadata_reasoning
    
    def set_aep_metadata(self, aep_name: str, metadata: AEPMetadata) -> None:
        """Set aep metadata in the appropriate level-specific dictionary."""
        if metadata.level == AEPLevel.COMPOSITE:
            self.aep_metadata_composite[aep_name] = metadata
        elif metadata.level == AEPLevel.WORKFLOW:
            self.aep_metadata_workflow[aep_name] = metadata
        elif metadata.level == AEPLevel.REASONING:
            self.aep_metadata_reasoning[aep_name] = metadata
    
    def remove_aep_metadata(self, aep_name: str, aep_level: str) -> None:
        """Remove aep metadata from all level-specific dictionaries."""
        if aep_level == AEPLevel.REASONING:
            self.aep_metadata_reasoning.pop(aep_name, None)
        elif aep_level == AEPLevel.WORKFLOW:
            self.aep_metadata_workflow.pop(aep_name, None)
        elif aep_level == AEPLevel.COMPOSITE:
            self.aep_metadata_composite.pop(aep_name, None)
    
    def build_indexes_from_metadata(self, aep_metadata: Dict[str, AEPMetadata]) -> None:
        """Build in-memory indexes from metadata."""
        for aep_name, metadata in aep_metadata.items():
            # Store in level-specific dictionary
            self.set_aep_metadata(aep_name, metadata)
            
            self._aeps_by_level[metadata.level].add(aep_name)
            
            for tag in metadata.tags:
                self._aeps_by_tag[tag].add(aep_name)
            
            package_names = metadata.app.get("package_name", [])
            if isinstance(package_names, str):
                package_names = [package_names]
            for pkg in package_names:
                self._aeps_by_app["package_name"][pkg].add(aep_name)
            
            activity_names = metadata.app.get("activity_name", [])
            if isinstance(activity_names, str):
                activity_names = [activity_names]
            for act in activity_names:
                self._aeps_by_app["activity_name"][act].add(aep_name)
            
            for dep_name in metadata.relationships.get("depends_on", []):
                self._aep_relationships[aep_name]["depends_on"].append(dep_name)
                self._aep_relationships[dep_name]["depended_by"].append(aep_name)
    
    def index_aep(self, aep: AEP) -> None:
        """Add aep to all indexes."""
        self._aeps_by_level[aep.aep_level].add(aep.name)
        
        tags = aep.tags if aep.tags is not None else set()
        if isinstance(tags, (list, tuple)):
            tags = set(tags)
        for tag in tags:
            logger.debug(f"Indexing tag: {tag}")
            if tag not in self._aeps_by_tag:
                self._aeps_by_tag[tag] = set()
            self._aeps_by_tag[tag].add(aep.name)
        
        if "package_name" in aep.app:
            package_names = aep.app["package_name"]
            if isinstance(package_names, str):
                package_names = [package_names]
            for pkg in package_names:
                if pkg not in self._aeps_by_app["package_name"]:
                    self._aeps_by_app["package_name"][pkg] = set()
                self._aeps_by_app["package_name"][pkg].add(aep.name)
        
        if "activity_name" in aep.app:
            activity_names = aep.app["activity_name"]
            if isinstance(activity_names, str):
                activity_names = [activity_names]
            for act in activity_names:
                if act not in self._aeps_by_app["activity_name"]:
                    self._aeps_by_app["activity_name"][act] = set()
                self._aeps_by_app["activity_name"][act].add(aep.name)
        
        for dep in aep.dependencies:
            self._aep_relationships[aep.name]["depends_on"].append(dep)
            self._aep_relationships[dep]["depended_by"].append(aep.name)
    
    def unindex_aep(self, aep_name: str, level) -> None:
        """Remove aep from all indexes."""
        # Get metadata before removing
        metadata_list = self.get_aep_metadata(aep_name)
        metadata = None
        for m in metadata_list:
            if m.level == level:
                metadata = m
                break
        if metadata is None:
            logger.warning(f"AEP '{aep_name}' not found in metadata")
            return
        
        logger.info(f"aep_name:{aep_name}, level:{level}")
        self._aeps_by_level[metadata.level].discard(aep_name)
        
        # Ensure tags is iterable and not None
        tags = metadata.tags if metadata.tags is not None else set()
        # Convert to set if it's a list or other iterable
        if isinstance(tags, (list, tuple)):
            tags = set(tags)
        elif not isinstance(tags, set):
            # Handle edge case where tags might be another type
            tags = set()
        
        for tag in tags:
            if tag in self._aeps_by_tag and aep_name in self._aeps_by_tag[tag]:
                self._aeps_by_tag[tag].discard(aep_name)
                if not self._aeps_by_tag[tag]:
                    del self._aeps_by_tag[tag]
        
        if "package_name" in metadata.app:
            package_names = metadata.app["package_name"]
            if isinstance(package_names, str):
                package_names = [package_names]
            for pkg in package_names:
                self._aeps_by_app["package_name"][pkg].discard(aep_name)
                if not self._aeps_by_app["package_name"][pkg]:
                    del self._aeps_by_app["package_name"][pkg]
        
        if "activity_name" in metadata.app:
            activity_names = metadata.app["activity_name"]
            if isinstance(activity_names, str):
                activity_names = [activity_names]
            for act in activity_names:
                self._aeps_by_app["activity_name"][act].discard(aep_name)
                if not self._aeps_by_app["activity_name"][act]:
                    del self._aeps_by_app["activity_name"][act]
        
        if aep_name in self._aep_relationships:
            for dep_name in self._aep_relationships[aep_name]["depends_on"]:
                if dep_name in self._aep_relationships:
                    dep_list = self._aep_relationships[dep_name]["depended_by"]
                    if aep_name in dep_list:
                        dep_list.remove(aep_name)
            
            for dep_name in self._aep_relationships[aep_name]["depended_by"]:
                if dep_name in self._aep_relationships:
                    dep_list = self._aep_relationships[dep_name]["depends_on"]
                    if aep_name in dep_list:
                        dep_list.remove(aep_name)
            
            del self._aep_relationships[aep_name]
        
        # Remove from metadata storage
        self.remove_aep_metadata(aep_name, level)
    
    def export_indexes(self) -> None:
        """Export indexes to JSON files."""
        # Ensure category directory exists
        self.tag_index_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.tag_index_file, "w", encoding="utf-8") as f:
            aeps_by_tag_serializable = {}
            for tag, aep_names in self._aeps_by_tag.items():
                aeps_by_tag_serializable[tag] = list(aep_names)
            json.dump(aeps_by_tag_serializable, f, indent=2, ensure_ascii=False)

        with open(self.app_index_file, "w", encoding="utf-8") as f:
            aeps_by_app_serializable = {}
            for category, app_dict in self._aeps_by_app.items():
                aeps_by_app_serializable[category] = {}
                for app_name, aep_names in app_dict.items():
                    aeps_by_app_serializable[category][app_name] = list(aep_names)
            json.dump(aeps_by_app_serializable, f, indent=2, ensure_ascii=False)
        
        with open(self.dependency_index_file, "w", encoding="utf-8") as f:
            relationships_serializable = {}
            for aep_name, rels in self._aep_relationships.items():
                relationships_serializable[aep_name] = {
                    "depends_on": rels["depends_on"],
                    "depended_by": rels["depended_by"]
                }
            json.dump(relationships_serializable, f, indent=2, ensure_ascii=False)
    
    def get_aeps_by_level(self, level: AEPLevel) -> Set[str]:
        """Get aep names at a specific level."""
        return self._aeps_by_level.get(level, set())
    
    def get_aeps_by_tag(self, tag: str) -> Set[str]:
        """Get aep names with a specific tag."""
        return self._aeps_by_tag.get(tag, set())
    
    def get_aeps_by_app(self, app_name: str, category: str = None) -> Set[str]:
        """Get aep names associated with an app."""
        aep_names = set()
        
        if category:
            if category in self._aeps_by_app:
                aep_names = self._aeps_by_app[category].get(app_name, set())
        else:
            for cat_dict in self._aeps_by_app.values():
                if app_name in cat_dict:
                    aep_names.update(cat_dict[app_name])
        
        return aep_names
    
    def get_aep_relationships(self, aep_name: str) -> Dict[str, List[str]]:
        """Get relationship information for a aep."""
        return self._aep_relationships.get(
            aep_name,
            {"depends_on": [], "depended_by": []}
        )
    
    def get_aep_dependencies(self, aep_name: str) -> Set[str]:
        """Get all dependencies (direct and transitive) for a aep."""
        dependencies = set()
        to_process = [aep_name]
        processed = set()
        
        while to_process:
            current = to_process.pop()
            if current in processed:
                continue
            processed.add(current)
            
            direct_deps = self._aep_relationships.get(current, {}).get("depends_on", [])
            for dep in direct_deps:
                if dep not in dependencies:
                    dependencies.add(dep)
                    to_process.append(dep)
        
        return dependencies
    
    def load_index(self) -> None:
        """Load indexes from JSON files."""
        try:
            if self.tag_index_file.exists():
                with open(self.tag_index_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._aeps_by_tag = {tag: set(names) for tag, names in data.items()}
            
            if self.app_index_file.exists():
                with open(self.app_index_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for category, app_dict in data.items():
                        self._aeps_by_app[category] = {
                            app: set(names) for app, names in app_dict.items()
                        }
            
            if self.dependency_index_file.exists():
                with open(self.dependency_index_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self._aep_relationships = {
                        aep_name: {
                            "depends_on": rels["depends_on"],
                            "depended_by": rels["depended_by"]
                        }
                        for aep_name, rels in data.items()
                    }
            
            # Load metadata from separate level-specific files
            if self.metadata_composite_file.exists():
                with open(self.metadata_composite_file, "r", encoding="utf-8") as f:
                    metadata_dict = json.load(f)
                    for name, data in metadata_dict.items():
                        metadata = AEPMetadata.from_dict(data)
                        self.aep_metadata_composite[name] = metadata
                        self._aeps_by_level[AEPLevel.COMPOSITE].add(name)
            
            if self.metadata_workflow_file.exists():
                with open(self.metadata_workflow_file, "r", encoding="utf-8") as f:
                    metadata_dict = json.load(f)
                    for name, data in metadata_dict.items():
                        metadata = AEPMetadata.from_dict(data)
                        self.aep_metadata_workflow[name] = metadata
                        self._aeps_by_level[AEPLevel.WORKFLOW].add(name)
            
            if self.metadata_reasoning_file.exists():
                with open(self.metadata_reasoning_file, "r", encoding="utf-8") as f:
                    metadata_dict = json.load(f)
                    for name, data in metadata_dict.items():
                        metadata = AEPMetadata.from_dict(data)
                        self.aep_metadata_reasoning[name] = metadata
                        self._aeps_by_level[AEPLevel.REASONING].add(name)
            
            all_metadata = self.get_all_aep_metadata()
            logger.info(f"Loaded indexes for {len(all_metadata)} aeps")
        except Exception as e:
            logger.warning(f"Failed to load indexes: {e}")
            self.aep_metadata_composite = {}
            self.aep_metadata_workflow = {}
            self.aep_metadata_reasoning = {}
    
    def export_index(self) -> None:
        """Export indexes and metadata to JSON files (alias for export_indexes)."""
        self.export_indexes()
        
        # Export metadata to level-specific files
        self.library_path.mkdir(parents=True, exist_ok=True)
        
        # Export composite metadata
        composite_dict = {
            name: metadata.to_dict()
            for name, metadata in self.aep_metadata_composite.items()
        }
        with open(self.metadata_composite_file, "w", encoding="utf-8") as f:
            json.dump(composite_dict, f, indent=2, ensure_ascii=False)
        
        # Export workflow metadata
        workflow_dict = {
            name: metadata.to_dict()
            for name, metadata in self.aep_metadata_workflow.items()
        }
        with open(self.metadata_workflow_file, "w", encoding="utf-8") as f:
            json.dump(workflow_dict, f, indent=2, ensure_ascii=False)
        
        # Export reasoning metadata
        reasoning_dict = {
            name: metadata.to_dict()
            for name, metadata in self.aep_metadata_reasoning.items()
        }
        with open(self.metadata_reasoning_file, "w", encoding="utf-8") as f:
            json.dump(reasoning_dict, f, indent=2, ensure_ascii=False)
    
    def get_hierarchy_stats(self) -> Dict[str, Any]:
        """Get detailed statistics about the aep hierarchy."""
        all_metadata = self.get_all_aep_metadata()
        stats = {
            "total_aeps": len(all_metadata),
            "by_level": {},
            "by_tag": {},
            "by_app": {},
            "relationships": {
                "total_dependencies": 0,
                "avg_dependencies_per_aep": 0,
                "max_dependency_depth": 0
            }
        }
        
        # Count by level
        for level in [AEPLevel.COMPOSITE, AEPLevel.WORKFLOW, AEPLevel.REASONING]:
            stats["by_level"][level.value] = len(self.get_aeps_by_level(level))
        
        # Count by tag
        for tag, aep_names in self._aeps_by_tag.items():
            stats["by_tag"][tag] = len(aep_names)
        
        # Count by app
        for category, app_dict in self._aeps_by_app.items():
            stats["by_app"][category] = {
                app: len(names) for app, names in app_dict.items()
            }
        
        # Relationship stats
        total_deps = sum(
            len(rels["depends_on"])
            for rels in self._aep_relationships.values()
        )
        stats["relationships"]["total_dependencies"] = total_deps
        if all_metadata:
            stats["relationships"]["avg_dependencies_per_aep"] = (
                total_deps / len(all_metadata)
            )
        
        return stats

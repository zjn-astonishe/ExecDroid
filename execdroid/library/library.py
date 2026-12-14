"""
AEP library for managing and organizing hierarchical aeps.

Supports three-tier aep hierarchy:
1. COMPOSITE: Multi-step operations on single UI screen
2. WORKFLOW: Complete task sequences across multiple screens
3. REASONING: Task execution text summaries for guiding LLM reasoning
"""

import os
import time
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from execdroid.core.aep import AEP, AEPLevel
from execdroid.trajectory.loader import TrajectoryLoader
from execdroid.generator.aep_generator import AEPGenerator
from execdroid.generator.script_generator import ScriptGenerator
from execdroid.execution.executor import AEPExecutor
from execdroid.execution.result import ExecutionResult
from execdroid.corrector.aep_corrector import AEPCorrector
from execdroid.utils.embedding import OllamaEmbedding, LocalHuggingFaceEmbedding
from execdroid.library.metadata import AEPMetadata
from execdroid.library.indexing import AEPIndexManager
from execdroid.library.search import AEPSearchEngine
from execdroid.library.cache import AEPCache

from execdroid.agent.retry_agent import RetryUntilSuccessAgent
from execdroid.interfaces import Explorer

logger = logging.getLogger("ExecDroid.library")

class AEPLibrary:
    """
    Manages a collection of aeps, providing functionality to:
    - Store and retrieve aeps
    - Search for aeps by name or tags
    - List available aeps
    - Import/export aeps
    - Track aep relationships
    - Build and maintain lightweight aep index for fast retrieval
    """

    def __init__(
        self, 
        output_path: str = "output/aeps",
        library_path: str = "output/aeps/library",
        documents_path: str = "output/aeps/documents",
        scripts_path: str = "output/aeps/scripts",
        llm_api_key: str = None,
        llm_api_base: str = None,
        llm_model: str = "qwen3-coder-plus",
        device_serial: str = "emulator-5554",
        *,
        explorer: Optional[Explorer] = None,
        device=None,
    ) -> None:
        """Initialize the aep library with hierarchical organization."""
        self.output_path = Path(output_path)
        self.library_path = Path(library_path)
        self.library_path.mkdir(parents=True, exist_ok=True)
        self.documents_path = Path(documents_path)
        self.scripts_path = Path(scripts_path)
        # self.embedding_model = OllamaEmbedding()
        self.embedding_model = LocalHuggingFaceEmbedding(model_path="./model/sentence-transformers/all-MiniLM-L6-v2")

        self.llm_api_key = llm_api_key
        self.llm_api_base = llm_api_base
        self.llm_model = llm_model

        # Initialize components
        self.indexer = AEPIndexManager(self.library_path)
        self.search_engine = AEPSearchEngine(
            embedding_model=self.embedding_model,
            cross_encoder_path='./model/cross-encoder/ms-marco-MiniLM-L-6-v2',
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=self.llm_model
        )
        self.cache = AEPCache(cache_size=100)
        
        self.aep_generator = AEPGenerator(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=self.llm_model,
            embedding_model=self.embedding_model
        )
        self.script_generator = ScriptGenerator(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=self.llm_model
        )
        self.explorer = explorer
        self.aep_executor = AEPExecutor(device_serial=device_serial, script_path=self.scripts_path, device=device)
        # from execdroid.execution.execute_ablation import AEPExecutorAblation
        # self.aep_executor = AEPExecutorAblation(device_serial=device_serial, script_path=scripts_path)
        
        self.aep_corrector = AEPCorrector(
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=self.llm_model
        )
        
        # Import existing library
        self._import_library()

    def _import_library(self) -> None:
        """Load all aeps' metadata from index file."""
        self.indexer.load_index()
        all_metadata = self.indexer.get_all_aep_metadata()
        logger.info(
            f"📚 Loaded metadata for {len(all_metadata)} aeps "
            f"(Composite: {len(self.indexer.get_aeps_by_level(AEPLevel.COMPOSITE))}, "
            f"Workflow: {len(self.indexer.get_aeps_by_level(AEPLevel.WORKFLOW))})"
        )

    def export_library(self) -> None:
        """Export the entire library to index files."""
        self.indexer.export_index()
        all_metadata = self.indexer.get_all_aep_metadata()
        logger.info(f"📦 Exported {len(all_metadata)} aeps")

    def get_aep(self, name: str, level: AEPLevel) -> Optional[AEP]:
        """Get a aep by name (loads on demand)."""
        metadata_list = self.indexer.get_aep_metadata(name)
        for m in metadata_list:
            if m.level == level:
                return self.cache.load_aep(name, m)

    async def generate_aeps(self, trajectory_path: str, overwrite: bool = False) -> bool:
        """Generate aeps from a trajectory and add them to the library."""
        try:
            loader = TrajectoryLoader(trajectory_dir=trajectory_path, use_ocr=False)
            trajectory = loader.load_trajectory()
            goal = loader.get_goal(trajectory)

            result = await self.aep_generator.save_aeps(
                trajectory_path,
                self.output_path,
                goal
            )
        except Exception as e:
            logger.error(f"Failed to generate aeps from trajectory {trajectory_path}: {e}")
            return False

        aeps_for_adding = []
        for aep in result["aeps_set"]:
            aeps_for_adding.append(aep)
        if result["workflow_aep"]:
            aeps_for_adding.append(result["workflow_aep"])
        if result.get("reasoning_aep"):
            aeps_for_adding.append(result["reasoning_aep"])

        script_path = os.path.join(self.scripts_path, f"{result['workflow_aep'].name}")
        all_success = True
        
        for aep, aep_path in zip(aeps_for_adding, result["saved_files"]):
            try:
                self._add_aep(aep, aep_path, overwrite)
                logger.info(f"Added aep '{aep.name}' to library")                
            except ValueError as e:
                logger.warning(f"Failed to add aep '{aep.name}': {e}")
                all_success = False
            except Exception as e:
                logger.error(f"Unexpected error processing aep '{aep.name}': {e}")
                all_success = False
        
        script_aeps = [result["workflow_aep"]] + result["aeps_set"]
        await self.script_generator.generate_all(script_aeps, script_path, goal, result["reasoning_aep"].plan)
        logger.info(f"Generated scripts for workflow '{result['workflow_aep'].description}' at {script_path}")

        return all_success

    # TODO: rename for same name aeps with same level.
    def _add_aep(self, aep: AEP, aep_path: str, overwrite: bool = False) -> None:
        """Add a aep to the library and update the index.
        
        Allows different aep levels to have the same name by storing them
        in level-specific metadata dictionaries.
        """
        aep_name = aep.name
        aep_level = aep.aep_level
        existing_metadata = None
        
        # Check if aep with same name and level already exists
        existing_metadata_list = self.indexer.get_aep_metadata(aep_name)
        for m in existing_metadata_list:
            if m.level == aep_level:
                existing_metadata = m
                break

        if existing_metadata and existing_metadata.level == aep_level and not overwrite:
            raise ValueError(
                f"AEP '{aep_name}' at level '{aep_level.value}' already exists. "
                f"Use overwrite=True to replace it."
            )
        
        # If overwriting, remove the existing aep at this level
        if existing_metadata and existing_metadata.level == aep_level and overwrite:
            self.indexer.unindex_aep(aep_name, aep_level)
        
        # Create and store metadata (will be stored in level-specific dictionary)
        metadata = AEPMetadata.from_aep(aep, Path(aep_path), embedding_model=self.embedding_model)
        
        # set_aep_metadata will automatically store in the correct level-specific dict
        self.indexer.set_aep_metadata(aep_name, metadata)
        
        # # Add to cache and index
        if aep.aep_level != AEPLevel.REASONING:
            self.cache.add_aep(aep)
        self.indexer.index_aep(aep)
        
        logger.info(f"✅ Added {aep_level.value} aep '{aep_name}' to library")
        
    async def correct_aep(self, aepmeta: AEPMetadata):
        aep = self.get_aep(aepmeta.name, aepmeta.level)
        result = await self.aep_corrector.correct_aep(aep, aepmeta.trajectory_path)
        logger.info(f"Corrected aep '{aep.name}'")
        self.update_aep(aep_name=aepmeta.name, new_aep=result["aep"], aep_code=result["script"])
        

    # TODO: remove aep
    def remove_aep(self, aep_name: str, aep_level: AEPLevel) -> bool:
        """Remove a aep from the library."""
        metadata_list = self.indexer.get_aep_metadata(aep_name)
        metadata = None
        for m in metadata_list:
            if m.level == aep_level:
                metadata = m
                break
        if not metadata:
            logger.warning(f"AEP '{aep_name}' not found in library")
            return False
        self.indexer.unindex_aep(aep_name, metadata.level)

        # Remove aep file from disk
        try:
            aep_file = Path(metadata.aep_path)
            if aep_file.exists():
                aep_file.unlink()
                logger.debug(f"Removed aep file: {aep_file}")
        except Exception as e:
            logger.warning(f"Failed to delete aep file for '{aep_name}': {e}")
        
        if metadata.level != AEPLevel.REASONING:
            try:
                condition_file = Path(metadata.aep_path).parent / "condition.json"
                if condition_file.exists():
                    condition_file.unlink()
                    logger.debug(f"Removed condition file: {condition_file}")
            except Exception as e:
                logger.warning(f"Failed to delete condition file for '{aep_name}': {e}")
            
            try:
                if metadata.script_path:
                    script_file = self.scripts_path / metadata.script_path
                    if script_file.exists():
                        script_file.unlink()
                        logger.debug(f"Removed script file: {script_file}")
            except Exception as e:
                logger.warning(f"Failed to delete script file for '{aep_name}': {e}")

        # Remove the aep directory if it becomes empty
        try:
            aep_dir = Path(metadata.aep_path).parent
            if aep_dir.exists() and aep_dir.is_dir() and aep_dir != self.documents_path:
                # Try to remove empty directory
                aep_dir.rmdir()  # Only succeeds if directory is empty
                logger.debug(f"Removed empty aep directory: {aep_dir}")
        except OSError:
            # Directory not empty, which is fine
            pass
        except Exception as e:
            logger.warning(f"Unexpected error while removing aep directory for '{aep_name}': {e}")
            
        try:
            app_dir = Path(metadata.aep_path).parent.parent
            if app_dir.exists() and app_dir.is_dir() and app_dir != self.documents_path:
                app_dir.rmdir()
                logger.debug(f"Removed empty app directory: {app_dir}")
        except OSError:
            # Directory not empty, which is fine
            pass
        except Exception as e:
            logger.warning(f"Unexpected error while removing app directory for '{aep_name}': {e}")
        
        try:
            if metadata.script_path:
                script_dir = (self.scripts_path / metadata.script_path).parent
                if script_dir.exists() and script_dir.is_dir() and script_dir != self.scripts_path:
                    script_dir.rmdir()
                    logger.debug(f"Removed empty script directory: {script_dir}")
        except OSError:
            # Directory not empty, which is fine
            pass
        except Exception as e:
            logger.warning(f"Unexpected error while removing script directory for '{aep_name}': {e}")

        # Remove from metadata and cache
        self.cache.remove_aep(aep_name)

        logger.info(f"🗑️  Removed aep '{aep_name}' from library")
        self.export_library()
        return True

    def list_aeps(self) -> List[str]:
        """List all aep names in the library."""
        all_metadata = self.indexer.get_all_aep_metadata()
        return list(all_metadata.keys())

    def get_composite_aeps(self) -> List[AEP]:
        """Get all composite aeps."""
        return self._get_aeps_by_level(AEPLevel.COMPOSITE)

    def get_workflow_aeps(self) -> List[AEP]:
        """Get all workflow aeps."""
        return self._get_aeps_by_level(AEPLevel.WORKFLOW)
        
    def get_reasoning_aeps(self) -> List[AEP]:
        """Get all reasoning aeps."""
        return self._get_aeps_by_level(AEPLevel.REASONING)

    def _get_aeps_by_level(self, level: AEPLevel) -> List[AEP]:
        """Get all aeps at a specific hierarchy level."""
        aep_names = self.indexer.get_aeps_by_level(level)
        aeps = []
        for name in aep_names:
            aep = self.get_aep(name, level)
            if aep:
                aeps.append(aep)
        return aeps

    def get_aeps_by_tag(self, tag: str, level: Optional[AEPLevel] = None) -> List[AEP]:
        """Get all aeps with a specific tag.
        
        Args:
            tag: The tag to search for
            level: Optional aep level filter. If None, returns aeps from all levels.
        """
        aep_names = self.indexer.get_aeps_by_tag(tag)
        aeps = []
        for name in aep_names:
            if level:
                aep = self.get_aep(name, level)
                if aep:
                    aeps.append(aep)
            else:
                # Get aeps from all levels
                for lvl in [AEPLevel.COMPOSITE, AEPLevel.WORKFLOW, AEPLevel.REASONING]:
                    aep = self.get_aep(name, lvl)
                    if aep:
                        aeps.append(aep)
        return aeps
    
    def get_aeps_by_app(self, app_name: str, category: str = None, level: Optional[AEPLevel] = None) -> List[AEP]:
        """Get all aeps associated with a specific app.
        
        Args:
            app_name: The app name to search for
            category: Optional category filter (e.g., 'package_name', 'activity_name')
            level: Optional aep level filter. If None, returns aeps from all levels.
        """
        aep_names = self.indexer.get_aeps_by_app(app_name, category)
        aeps = []
        for name in aep_names:
            if level:
                aep = self.get_aep(name, level)
                if aep:
                    aeps.append(aep)
            else:
                # Get aeps from all levels
                for lvl in [AEPLevel.COMPOSITE, AEPLevel.WORKFLOW, AEPLevel.REASONING]:
                    aep = self.get_aep(name, lvl)
                    if aep:
                        aeps.append(aep)
        return aeps

    def get_aep_relationships(self, aep_name: str) -> Dict[str, List[str]]:
        """Get relationship information for a aep."""
        return self.indexer.get_aep_relationships(aep_name)

    def get_aep_dependencies(self, aep_name: str) -> Set[str]:
        """Get all dependencies for a aep."""
        return self.indexer.get_aep_dependencies(aep_name)

    def search_aeps(
        self, 
        query: str, 
        cos_top_k: int = 20,
        rerank_top_k: int = 5,
        similarity_threshold: float = 0.3,
        level: AEPLevel = AEPLevel.WORKFLOW
    ) -> List[Tuple[AEP, float]]:
        """Search for aeps using semantic search.
        
        Args:
            query: The search query
            cos_top_k: Number of top results from cosine similarity
            rerank_top_k: Number of top results after reranking
            similarity_threshold: Minimum similarity threshold
            level: AEP level to search (default: WORKFLOW)
        """
        if level == AEPLevel.COMPOSITE:
            aep_metadata = self.indexer.get_composite_aep_metadata()
        elif level == AEPLevel.WORKFLOW:
            aep_metadata = self.indexer.get_workflow_aep_metadata()
        elif level == AEPLevel.REASONING:
            aep_metadata = self.indexer.get_reasoning_aep_metadata()

        # Create a wrapper function that provides level to get_aep
        def get_aep_with_level(name: str, level: AEPLevel) -> Optional[AEP]:
            return self.get_aep(name, level)

        return self.search_engine.search_aeps(
            query,
            aep_metadata,
            get_aep_with_level,
            cos_top_k,
            rerank_top_k,
            similarity_threshold
        )

    async def execute_aep(self, aep_name: str, parameters: Dict[str, Any], level: AEPLevel = AEPLevel.WORKFLOW) -> List[ExecutionResult]:
        """Execute a aep with given parameters.
        
        Args:
            aep_name: Name of the aep to execute
            parameters: Parameters for the aep execution
            level: AEP level (default: WORKFLOW)
        """
        self.aep_executor.clear_history()  # Clear history before execution
        aep = self.get_aep(aep_name, level)
        if not aep:
            raise ValueError(f"AEP '{aep_name}' at level {level.value} not found")
        results = await self.aep_executor.execute(aep, parameters)

        return results

    async def execute(
        self, 
        query: str,
        enable_error_correction: bool = True,
        level: AEPLevel = AEPLevel.WORKFLOW
    ) -> Tuple[ExecutionResult, Dict[str, Any], float]:
        """Search for a aep and execute it.
        
        Args:
            query: The task query
            enable_error_correction: Whether to enable error correction
            level: AEP level to search and execute (default: WORKFLOW)
        """
        start_time = time.time()
        search_results = self.search_aeps(query, level=level, rerank_top_k=3)
        # all_aeps = self.get_workflow_aeps()
        # search_results = [(aep, 1.0) for aep in all_aeps]
        aep_selector_context = self.build_aep_selector_context(search_results)
        selected_aep, execution_params, token_cost = await self.llm_select_aep_and_params(
            context=aep_selector_context,
            candidates=[s for s, _ in search_results],
            query=query
        )

        if not selected_aep:
            logger.error(f"  ❌  No matching aeps found for query: '{query}'")
            
            # Create a failed result for aep selection failure
            result = ExecutionResult(
                success=False,
                aep_name="aep_selection",
                error=f"No matching aeps found for query: '{query}'",
            )
        else:
            logger.info(f"✅ Found {len(search_results)} matching aeps:")
            for i, (s, score) in enumerate(search_results, 1):
                logger.info(f"   {i}. {s.name} (similarity: {score:.3f})")
            logger.info(f"✅ LLM selected aep '{selected_aep.name}' with parameters: {execution_params}")
            
            # Execute the aep with given parameters
            results = await self.execute_aep(
                aep_name=selected_aep.name,
                parameters=execution_params,
                level=level
            )
            result = results[-1]
         
        logger.info("\n📋 Analyzing execution results...")
        logger.info(f"   Success: {result.success}")
        logger.info(f"   AEP name: {result.aep_name}")
        logger.info(f"   Error: {result.error}")
        logger.info(f"   Successful actions: {result.successful_actions}")
        logger.info(f"   Failed actions: {result.failed_action}")
        
        trajectory_path = ""
        if result.error:
            logger.error(f"   Error: {result.error}")
            
            # Attempt error correction if enabled
            if enable_error_correction and self.explorer is None:
                logger.info("Recovery skipped: no Explorer configured")
            if enable_error_correction and self.explorer is not None:
                if selected_aep:
                    aep_code = Path(self.scripts_path / selected_aep.script_path).read_text()
                else:
                    aep_code = "No matching aeps found"
                
                error_corrector = RetryUntilSuccessAgent(query, aep_code, execution_params, result, explorer=self.explorer)
                
                logger.info("\n🔧 Attempting error correction...")
                
                recovery_result = await error_corrector.run()
                
                # Preserve the original AEP-only result; record successful corrective trajectory.
                if recovery_result.success and recovery_result.trajectory_path:
                    logger.info("✅ Error correction successful")
                    trajectory_path = str(recovery_result.trajectory_path)
                    error_corrector.save_memory(trajectory_path)
                elif recovery_result.success:
                    logger.warning("Explorer reported success without a trajectory; no correction record saved")
        end_time = time.time() - start_time

        if selected_aep:
            metadata = None
            metadata_list = self.indexer.get_aep_metadata(selected_aep.name)
            for m in metadata_list:
                if m.level == selected_aep.aep_level:
                    metadata = m
                    break
            if metadata:
                # Update estimated duration
                if result.success:
                    t = 0
                    for r in results:
                        t += r.execution_time
                    metadata.update_estimated_duration(t)
                # Update reliability only if a aep was selected
                metadata.update_reliability(result.success, trajectory_path if not result.success else "")
                self.indexer.set_aep_metadata(selected_aep.name, metadata)
        
        return result, token_cost, end_time

    def build_aep_selector_context(self, candidates: List[Tuple[AEP, float]]) -> str:
        """Build hierarchical context for LLM aep selection."""
        return self.search_engine.build_aep_selector_context(candidates)

    async def llm_select_aep_and_params(
        self,
        context: str,
        candidates: List[AEP],
        query: str
    ) -> Tuple[Optional[AEP], Dict[str, Any], Dict[str, int]]:
        """Use LLM to select the most appropriate aep and extract parameters."""
        return await self.search_engine.llm_select_aep_and_params(context, candidates, query)
        
    def update_aep(self, aep_name: str, new_aep: AEP, overwrite: bool = True, aep_code: str = None) -> bool:
        """Update an existing aep with new information."""
        metadata_list = self.indexer.get_aep_metadata(aep_name)
        if not metadata_list:
            logger.warning(f"AEP '{aep_name}' not found for update")
            return False
        
        # Find metadata matching the aep level
        metadata = None
        for m in metadata_list:
            if m.level == new_aep.aep_level:
                metadata = m
                break
        
        if not metadata:
            logger.warning(f"AEP '{aep_name}' at level {new_aep.aep_level.value} not found for update")
            return False
        
        try:
            # First save the new aep to disk
            new_aep.save(metadata.aep_path)
            if aep_code:
                print(f"scripts_path: {new_aep.script_path}")
                output_path = self.scripts_path / new_aep.script_path
                with open(output_path, "w", encoding="utf-8") as f:
                    f.write(aep_code)

                logger.debug(f"✅ Generated script: {output_path}")
            # Then update the index and cache using _add_aep
            self._add_aep(new_aep, metadata.aep_path, overwrite=overwrite)
            logger.info(f"Updated aep '{aep_name}' successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to update aep '{aep_name}': {e}")
            return False

    def get_summary(self) -> str:
        """Get a hierarchical summary of the library."""
        all_metadata = self.indexer.get_all_aep_metadata()
        summary = [
            f"AEP Library: {self.library_path}",
            f"Total aeps: {len(all_metadata)}",
            "",
            "📊 Hierarchy Breakdown:",
            f"  🔸 Composite (Level 1): {len(self.indexer.get_aeps_by_level(AEPLevel.COMPOSITE))} aeps",
            f"  🔶 Workflow (Level 2): {len(self.indexer.get_aeps_by_level(AEPLevel.WORKFLOW))} aeps",
            f"  🧠 Reasoning (Level 3): {len(self.indexer.get_aeps_by_level(AEPLevel.REASONING))} aeps",
            "",
        ]
        
        # Group aeps by level for organized display
        level_emoji = {
            AEPLevel.COMPOSITE: "🔸",
            AEPLevel.WORKFLOW: "🔶",
            AEPLevel.REASONING: "🧠",
        }
        
        for level in [AEPLevel.COMPOSITE, AEPLevel.WORKFLOW, AEPLevel.REASONING]:
            aeps = self._get_aeps_by_level(level)
            if aeps:
                summary.append(f"{level_emoji[level]} {level.value.upper()} AEPs:")
                for aep in sorted(aeps, key=lambda s: s.name):
                    tags = list(aep.tags)
                    tag_str = f" [{', '.join(tags)}]" if tags else ""
                    summary.append(
                        f"  - {aep.name}{tag_str}: "
                        f"{aep.description[:50]}..."
                    )
                summary.append("")
        
        # Show tag distribution
        if self.indexer._aeps_by_tag:
            summary.append("🏷️  Tags:")
            for tag, aep_names in sorted(self.indexer._aeps_by_tag.items()):
                summary.append(f"  - {tag}: {len(aep_names)} aeps")
        
        if self.indexer._aeps_by_app:
            summary.append("📦 Applications:")
            for category, app_dict in sorted(self.indexer._aeps_by_app.items()):
                if app_dict:
                    summary.append(f"  {category}:")
                    for app_name, aep_names in sorted(app_dict.items()):
                        summary.append(f"    - {app_name}: {len(aep_names)} aeps")
        
        return "\n".join(summary)

    def get_hierarchy_stats(self) -> Dict[str, Any]:
        """Get detailed statistics about the aep hierarchy."""
        return self.indexer.get_hierarchy_stats()

    def __str__(self) -> str:
        return self.get_summary()

    def __len__(self) -> int:
        all_metadata = self.indexer.get_all_aep_metadata()
        return len(all_metadata)

    def __contains__(self, name: str) -> bool:
        return self.indexer.get_aep_metadata(name) is not None

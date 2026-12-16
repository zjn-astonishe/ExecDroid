"""Library of executable AEPs."""
import time
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from execdroid.core.aep import AEP
from execdroid.generator.aep_generator import AEPGenerator
from execdroid.generator.script_generator import ScriptGenerator
from execdroid.execution.executor import AEPExecutor
from execdroid.execution.result import ExecutionResult
from execdroid.corrector.aep_corrector import AEPCorrector
from execdroid.utils.embedding import LocalHuggingFaceEmbedding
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
        """Initialize the aep library with executable programs."""
        self.output_path = Path(output_path)
        self.library_path = Path(library_path)
        self.library_path.mkdir(parents=True, exist_ok=True)
        self.documents_path = Path(documents_path)
        self.scripts_path = Path(scripts_path)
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
        logger.info(f"Loaded metadata for {len(all_metadata)} AEPs")

    def export_library(self) -> None:
        """Export the entire library to index files."""
        self.indexer.export_index()
        all_metadata = self.indexer.get_all_aep_metadata()
        logger.info(f"📦 Exported {len(all_metadata)} aeps")

    def get_aep(self, name: str) -> Optional[AEP]:
        metadata = self.indexer.get_aep_metadata(name)
        return self.cache.load_aep(name, metadata) if metadata else None

    async def generate_aeps(self, trajectory_path: str, overwrite: bool = False) -> bool:
        """Compile the specification and program, then register the executable AEP."""
        try:
            aep = await self.aep_generator.generate_aep(trajectory_path)
            if self.indexer.get_aep_metadata(aep.name) and not overwrite:
                raise ValueError(f"AEP '{aep.name}' already exists; use overwrite=True")
            goal = aep.history[-1] if aep.history else ""
            await self.script_generator.generate_script(aep, goal, self.scripts_path / aep.name, aep.plan)
            path = self.aep_generator.save_aep(aep, self.documents_path)
            self._add_aep(aep, str(path), overwrite)
            self.export_library()
            return True
        except Exception as e:
            logger.error(f"Failed to compile AEP from {trajectory_path}: {e}", exc_info=True)
            return False

    def _add_aep(self, aep: AEP, aep_path: str, overwrite: bool = False) -> None:
        existing = self.indexer.get_aep_metadata(aep.name)
        if existing and not overwrite:
            raise ValueError(f"AEP '{aep.name}' already exists")
        metadata = AEPMetadata.from_aep(aep, Path(aep_path), embedding_model=self.embedding_model)
        self.indexer.set_aep_metadata(aep.name, metadata)
        self.cache.add_aep(aep)

    async def correct_aep(self, aepmeta: AEPMetadata):
        aep = self.get_aep(aepmeta.name)
        if aep is None:
            raise ValueError(f"Unknown AEP: {aepmeta.name}")
        result = await self.aep_corrector.correct_aep(aep, aepmeta.trajectory_path)
        return self.update_aep(aepmeta.name, result["aep"], aep_code=result["script"])

    def remove_aep(self, aep_name: str) -> bool:
        metadata = self.indexer.get_aep_metadata(aep_name)
        if metadata is None:
            return False
        path = Path(metadata.aep_path)
        path.unlink(missing_ok=True)
        (path.parent / "condition.json").unlink(missing_ok=True)
        if metadata.script_path:
            (self.scripts_path / metadata.script_path).unlink(missing_ok=True)
        self.indexer.unindex_aep(aep_name)
        self.cache.remove_aep(aep_name)
        self.export_library()
        return True

    def list_aeps(self) -> List[str]:
        return list(self.indexer.get_all_aep_metadata())

    def _load_aeps(self, names) -> List[AEP]:
        return [aep for name in sorted(names) if (aep := self.get_aep(name)) is not None]

    def get_all_aeps(self) -> List[AEP]:
        return self._load_aeps(self.list_aeps())

    def get_aeps_by_tag(self, tag: str) -> List[AEP]:
        return self._load_aeps(self.indexer.get_aeps_by_tag(tag))

    def get_aeps_by_app(self, app_name: str, category: str = None) -> List[AEP]:
        return self._load_aeps(self.indexer.get_aeps_by_app(app_name, category))

    def search_aeps(self, query: str, cos_top_k: int = 20, rerank_top_k: int = 5,
                    similarity_threshold: float = 0.3) -> List[Tuple[AEP, float]]:
        return self.search_engine.search_aeps(query, self.indexer.get_all_aep_metadata(),
                                              self.get_aep, cos_top_k, rerank_top_k, similarity_threshold)

    async def execute_aep(self, aep_name: str, parameters: Dict[str, Any]) -> List[ExecutionResult]:
        self.aep_executor.clear_history()
        aep = self.get_aep(aep_name)
        if not aep:
            raise ValueError(f"AEP '{aep_name}' not found")
        return await self.aep_executor.execute(aep, parameters)

    async def execute(
        self, 
        query: str,
        enable_error_correction: bool = True
    ) -> Tuple[ExecutionResult, Dict[str, Any], float]:
        """Search for a aep and execute it.
        
        Args:
            query: The task query
            enable_error_correction: Whether to enable error correction
        """
        start_time = time.time()
        search_results = self.search_aeps(query, rerank_top_k=3)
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
            try:
                results = await self.execute_aep(
                    aep_name=selected_aep.name,
                    parameters=execution_params
                )
                if not results:
                    raise RuntimeError("AEP executor returned no results")
                result = results[-1]
            except Exception as exc:
                logger.exception("AEP execution failed")
                result = ExecutionResult(
                    success=False, aep_name=selected_aep.name,
                    error=f"AEP execution failed: {exc}",
                )
                results = [result]
         
        logger.info("\n📋 Analyzing execution results...")
        logger.info(f"   Success: {result.success}")
        logger.info(f"   AEP name: {result.aep_name}")
        logger.info(f"   Error: {result.error}")
        logger.info(f"   Successful actions: {result.successful_actions}")
        logger.info(f"   Failed actions: {result.failed_action}")
        
        trajectory_path = ""
        if not result.success:
            logger.error("Execution failed: %s", result.error or "No error details")
            
            # Attempt error correction if enabled
            if enable_error_correction and self.explorer is None:
                logger.info("Recovery skipped: no Explorer configured")
            if enable_error_correction and self.explorer is not None:
                try:
                    if selected_aep:
                        try:
                            aep_code = Path(self.scripts_path / selected_aep.script_path).read_text(encoding="utf-8")
                        except (OSError, UnicodeError) as exc:
                            logger.warning("Cannot read script for recovery: %s", exc)
                            aep_code = "AEP script unavailable"
                    else:
                        aep_code = "No matching aeps found"

                    error_corrector = RetryUntilSuccessAgent(
                        query, aep_code, execution_params, result, explorer=self.explorer
                    )
                    logger.info("Attempting error correction")
                    recovery_result = await error_corrector.run()

                    # Keep the original AEP-only result; recovery is a separate
                    # outcome, and only a saved trajectory is eligible for refinement.
                    if recovery_result.success and recovery_result.trajectory_path:
                        candidate_path = str(recovery_result.trajectory_path)
                        error_corrector.save_memory(candidate_path)
                        trajectory_path = candidate_path
                        logger.info("Error correction successful")
                    elif recovery_result.success:
                        logger.warning("Explorer reported success without a trajectory; no correction record saved")
                    else:
                        logger.warning("Explorer recovery failed: %s", recovery_result.error)
                except Exception:
                    logger.exception("Error recovery failed")
        end_time = time.time() - start_time

        if selected_aep:
            metadata = self.indexer.get_aep_metadata(selected_aep.name)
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
        """Build candidate context for LLM aep selection."""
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
        """Replace an AEP; a renamed specification must have a matching new program."""
        old = self.indexer.get_aep_metadata(aep_name)
        if old is None or not overwrite:
            return False
        renamed = aep_name != new_aep.name
        if renamed and (self.indexer.get_aep_metadata(new_aep.name) or not aep_code):
            return False
        try:
            if aep_code:
                import ast
                tree = ast.parse(aep_code)
                if not any(isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == new_aep.name for node in tree.body):
                    raise ValueError("Generated function does not match AEP name")
                new_aep.script_path = f"{new_aep.name}/{new_aep.name}.py"
                path = self.scripts_path / new_aep.script_path
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(aep_code, encoding="utf-8")
            # Conditions are loaded, refined and saved through the AEP object.
            path = self.aep_generator.save_aep(new_aep, self.documents_path)
            self._add_aep(new_aep, str(path), overwrite=overwrite)
            if renamed:
                self.remove_aep(aep_name)
            self.export_library()
            return True
        except Exception as e:
            logger.error(f"Failed to update AEP '{aep_name}': {e}")
            return False

    def get_summary(self) -> str:
        metadata = self.indexer.get_all_aep_metadata()
        return "\n".join([f"AEP Library: {self.library_path}", f"Total AEPs: {len(metadata)}"] +
                         [f"- {name}: {entry.description}" for name, entry in sorted(metadata.items())])

    def get_stats(self) -> Dict[str, Any]:
        return self.indexer.get_stats()

    def __str__(self) -> str:
        return self.get_summary()

    def __len__(self) -> int:
        all_metadata = self.indexer.get_all_aep_metadata()
        return len(all_metadata)

    def __contains__(self, name: str) -> bool:
        return self.indexer.get_aep_metadata(name) is not None

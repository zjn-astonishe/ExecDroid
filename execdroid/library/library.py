"""Library of executable AEPs."""
import asyncio
import hashlib
import tempfile
from copy import deepcopy
from decimal import Decimal
from datetime import datetime, timezone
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
from execdroid.library.publication import replace_bytes, validate_candidate, validate_name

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
        compile_only: bool = False,
    ) -> None:
        """Initialize the library; compile_only skips retrieval and device execution setup."""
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
        self.search_engine = None if compile_only else AEPSearchEngine(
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
        self._execution_lock = asyncio.Lock()
        self._aep_execution_lock = asyncio.Lock()
        self._pending_aep_names: set[str] = set()
        self.aep_executor = None if compile_only else AEPExecutor(
            device_serial=device_serial, script_path=self.scripts_path, device=device)
        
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

    def _asset_paths(self, metadata: AEPMetadata) -> list[Path]:
        document = Path(metadata.aep_path)
        return [path.resolve() for path in (document, document.parent / "condition.json",
                self.scripts_path / metadata.script_path)]

    def get_aep_version(self, name: str) -> Optional[str]:
        """Content fingerprint of the published specification, condition and script."""
        metadata = self.indexer.get_aep_metadata(name)
        if metadata is None:
            return None
        digest = hashlib.sha256()
        for path in self._asset_paths(metadata):
            data = path.read_bytes()
            digest.update(len(data).to_bytes(8, "big"))
            digest.update(data)
        return digest.hexdigest()

    def _busy(self) -> bool:
        return self._execution_lock.locked() or self._aep_execution_lock.locked()

    def _commit_files(self, writes: dict[Path, bytes], deletes: set[Path],
                      metadata: dict[str, AEPMetadata]) -> None:
        """Publish synchronously in the owning event loop, rolling back on errors.

        This is not a crash-safe or multi-process filesystem transaction.
        """
        index_paths = (self.indexer.metadata_file, self.indexer.tag_index_file,
                       self.indexer.app_index_file)
        paths = set(writes) | deletes | set(index_paths)
        before = {path: path.read_bytes() if path.exists() else None for path in paths}
        old_index = self.indexer.get_all_aep_metadata()
        try:
            for path, data in writes.items():
                replace_bytes(path, data)
            for path in deletes:
                path.unlink(missing_ok=True)
            self.indexer.aep_metadata = metadata
            self.indexer._rebuild_indexes()
            self.indexer.export_index()
        except Exception:
            self.indexer.aep_metadata = old_index
            self.indexer._rebuild_indexes()
            for path, data in before.items():
                try:
                    if data is None:
                        path.unlink(missing_ok=True)
                    elif not path.exists() or path.read_bytes() != data:
                        replace_bytes(path, data)
                except Exception:
                    logger.exception("Failed to restore %s during publication rollback", path)
            self.cache.clear()
            raise
        self.cache.clear()

    def _publish(self, aep: AEP, code: str, *, old_name: Optional[str],
                 base_version: Optional[str], source_trajectory: Optional[str] = None,
                 publication_kind: Optional[str] = None) -> bool:
        """Validate and publish a complete candidate; caller owns publication access."""
        candidate = deepcopy(aep)
        validate_candidate(candidate, code)
        existing = self.indexer.get_aep_metadata(candidate.name)
        old = self.indexer.get_aep_metadata(old_name) if old_name else None
        if old_name is not None:
            if old is None or self.get_aep_version(old_name) != base_version:
                raise ValueError("AEP changed while candidate was being prepared")
            if candidate.name != old_name and existing is not None:
                raise ValueError(f"AEP '{candidate.name}' already exists")
            previous = AEP.load(old.aep_path)
            candidate.version = str(Decimal(previous.version) + Decimal("0.1"))
        elif existing is not None:
            raise ValueError(f"AEP '{candidate.name}' already exists")

        candidate.script_path = f"{candidate.name}/{candidate.name}.py"
        document = self.documents_path / candidate.name / "aep.json"
        script = self.scripts_path / candidate.script_path
        targets = [path.resolve() for path in (document, document.parent / "condition.json", script)]
        old_paths = set(self._asset_paths(old)) if old else set()
        if any(path.exists() and path not in old_paths for path in targets):
            raise ValueError("Candidate would overwrite unregistered AEP assets")

        # Round-trip specification and conditions in an isolated directory before publication.
        with tempfile.TemporaryDirectory(prefix="execdroid-candidate-") as folder:
            staged = self.aep_generator.save_aep(candidate, Path(folder))
            AEP.load(staged)
            writes = {targets[0]: staged.read_bytes(),
                      targets[1]: (staged.parent / "condition.json").read_bytes(),
                      targets[2]: code.encode("utf-8")}
        metadata = AEPMetadata.from_aep(candidate, document, embedding_model=self.embedding_model)
        if old is not None:
            metadata.success_counter = old.success_counter
            metadata.failure_counter = old.failure_counter
            metadata.reliability_score = old.reliability_score
            metadata.estimated_duration = old.estimated_duration
            metadata.trajectory_path = list(old.trajectory_path)
            metadata.trajectory_versions = dict(old.trajectory_versions)
            metadata.evolution_history = deepcopy(old.evolution_history)
        if source_trajectory is not None:
            source = Path(source_trajectory).resolve()
            if not (source / "trajectory.json").is_file():
                raise FileNotFoundError(f"Missing publication source: {source}")
            # Prefer a portable project-relative reference; external paths stay absolute.
            try:
                reference = str(source.relative_to(Path.cwd()))
            except ValueError:
                reference = str(source)
            digest = hashlib.sha256()
            for target in targets:
                data = writes[target]
                digest.update(len(data).to_bytes(8, "big"))
                digest.update(data)
            metadata.evolution_history.append({
                "kind": publication_kind,
                "trajectory_path": reference,
                "base_version": base_version,
                "published_version": digest.hexdigest(),
                "published_at": datetime.now(timezone.utc).isoformat(),
            })
        entries = self.indexer.get_all_aep_metadata()
        if old_name is not None:
            entries.pop(old_name, None)
        entries[candidate.name] = metadata
        self._commit_files(writes, old_paths - set(targets), entries)
        self.cache.add_aep(candidate)
        return True

    def _reserve_new_aep_name(self, name: str) -> str:
        """Reserve a unique name before script generation in this event loop."""
        candidate = name
        suffix = 0
        while (candidate in self._pending_aep_names
               or self.indexer.get_aep_metadata(candidate) is not None
               or (self.documents_path / candidate).exists()
               or (self.scripts_path / candidate).exists()):
            suffix += 1
            candidate = f"{name}_{suffix}"
        self._pending_aep_names.add(candidate)
        return candidate

    async def generate_aeps(self, trajectory_path: str, overwrite: bool = False) -> bool:
        """Compile outside the execution lock and publish only a complete candidate."""
        reserved_name = None
        try:
            aep = await self.aep_generator.generate_aep(trajectory_path)
            validate_name(aep.name)
            if not overwrite:
                original_name = aep.name
                reserved_name = self._reserve_new_aep_name(original_name)
                aep.name = reserved_name
                if reserved_name != original_name:
                    logger.info("AEP name collision: %s -> %s", original_name, reserved_name)
                base = None
            else:
                base = self.get_aep_version(aep.name)
            goal = aep.history[-1] if aep.history else ""
            with tempfile.TemporaryDirectory(prefix="execdroid-compile-") as folder:
                script = await self.script_generator.generate_script(aep, goal, Path(folder), aep.plan)
                code = Path(script).read_text(encoding="utf-8")
            async with self._execution_lock, self._aep_execution_lock:
                return self._publish(aep, code, old_name=aep.name if base is not None else None,
                                     base_version=base, source_trajectory=trajectory_path,
                                     publication_kind="initial" if base is None else "recompile")
        except Exception:
            logger.exception("Failed to compile AEP from %s", trajectory_path)
            return False
        finally:
            if reserved_name is not None:
                self._pending_aep_names.discard(reserved_name)

    async def correct_aep(self, aepmeta: AEPMetadata, *, trajectory_path: Optional[str] = None,
                          base_version: Optional[str] = None) -> bool:
        """Correct one trajectory recorded against the currently published version."""
        try:
            name = aepmeta.name
            current = self.indexer.get_aep_metadata(name)
            version = self.get_aep_version(name)
            if current is None or version is None or (base_version is not None and version != base_version):
                raise ValueError("AEP correction is stale or missing")
            eligible = [p for p in current.trajectory_path if current.trajectory_versions.get(p) == version]
            if trajectory_path is None:
                trajectory_path = eligible[-1] if eligible else None
            if trajectory_path not in eligible:
                raise ValueError("No corrective trajectory for the current AEP version")
            # The corrector must never mutate the live cached object.
            aep = AEP.load(current.aep_path)
            result = await self.aep_corrector.correct_aep(aep, [trajectory_path])
            async with self._execution_lock, self._aep_execution_lock:
                return self._publish(result["aep"], result["script"], old_name=name,
                                     base_version=version, source_trajectory=trajectory_path,
                                     publication_kind="correction")
        except Exception:
            logger.exception("Failed to correct AEP %s", aepmeta.name)
            return False

    def remove_aep(self, aep_name: str) -> bool:
        metadata = self.indexer.get_aep_metadata(aep_name)
        if metadata is None or self._busy():
            return False
        try:
            entries = self.indexer.get_all_aep_metadata()
            entries.pop(aep_name)
            self._commit_files({}, set(self._asset_paths(metadata)), entries)
            return True
        except Exception:
            logger.exception("Failed to remove AEP %s", aep_name)
            return False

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
        if self.search_engine is None:
            raise RuntimeError("Retrieval is unavailable in compile-only mode")
        return self.search_engine.search_aeps(query, self.indexer.get_all_aep_metadata(),
                                              self.get_aep, cos_top_k, rerank_top_k, similarity_threshold)

    async def capture_failure_state(self) -> Optional[Dict[str, Any]]:
        """Best-effort observation before recovery changes the device state."""
        if self.aep_executor is None:
            return None
        try:
            async with self._aep_execution_lock:
                state = await asyncio.wait_for(
                    self.aep_executor._get_condition_state(), timeout=12.0
                )
            if not isinstance(state.get("ui_state"), list) or not state["ui_state"]:
                return None
            return state
        except Exception:
            logger.warning("Unable to capture fresh failure UI", exc_info=True)
            return None

    async def execute_aep(self, aep_name: str, parameters: Dict[str, Any]) -> List[ExecutionResult]:
        if self.aep_executor is None:
            raise RuntimeError("Execution is unavailable in compile-only mode")
        async with self._aep_execution_lock:
            self.aep_executor.clear_history()
            aep = self.get_aep(aep_name)
            if not aep:
                raise ValueError(f"AEP '{aep_name}' not found")
            return await self.aep_executor.execute(aep, parameters)

    async def execute(
        self,
        query: str,
        enable_error_correction: bool = True,
    ) -> Tuple[ExecutionResult, Dict[str, Any], float]:
        """Legacy AEP-only tuple; use ExecDroidRuntime.run for task outcomes."""
        from execdroid.runtime import ExecDroidRuntime

        task = await ExecDroidRuntime(self).run(
            query, enable_exploration=enable_error_correction,
        )
        result = task.aep_result
        if result is None:
            result = ExecutionResult(
                success=False, aep_name="aep_selection",
                error=task.error or f"No matching AEP found for query: '{query}'",
            )
        return result, task.retrieval_token_usage, task.execution_time

    def build_aep_selector_context(self, candidates: List[Tuple[AEP, float]]) -> str:
        """Build candidate context for LLM aep selection."""
        if self.search_engine is None:
            raise RuntimeError("Retrieval is unavailable in compile-only mode")
        return self.search_engine.build_aep_selector_context(candidates)

    async def llm_select_aep_and_params(
        self,
        context: str,
        candidates: List[AEP],
        query: str
    ) -> Tuple[Optional[AEP], Dict[str, Any], Dict[str, int]]:
        """Use LLM to select the most appropriate aep and extract parameters."""
        if self.search_engine is None:
            raise RuntimeError("Retrieval is unavailable in compile-only mode")
        return await self.search_engine.llm_select_aep_and_params(context, candidates, query)
        
    def update_aep(self, aep_name: str, new_aep: AEP, overwrite: bool = True,
                   aep_code: str = None, *, base_version: Optional[str] = None) -> bool:
        """Synchronous manual update; refuse publication during a live task."""
        old = self.indexer.get_aep_metadata(aep_name)
        if old is None or not overwrite or self._busy():
            return False
        try:
            if aep_code is None:
                if aep_name != new_aep.name:
                    raise ValueError("Renaming requires a matching new program")
                aep_code = (self.scripts_path / old.script_path).read_text(encoding="utf-8")
            version = self.get_aep_version(aep_name) if base_version is None else base_version
            return self._publish(new_aep, aep_code, old_name=aep_name, base_version=version)
        except Exception:
            logger.exception("Failed to update AEP %s", aep_name)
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

"""Single-level AEP index and derived tag/application indexes."""
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, Optional, Set, Any

from execdroid.core.aep import AEP
from execdroid.library.metadata import AEPMetadata


class AEPIndexManager:
    def __init__(self, library_path: Path):
        self.library_path = Path(library_path)
        self.metadata_file = self.library_path / "metadata.json"
        self.tag_index_file = self.library_path / "category" / "by_tag.json"
        self.app_index_file = self.library_path / "category" / "by_app.json"
        self.aep_metadata: Dict[str, AEPMetadata] = {}
        self._rebuild_indexes()

    def _rebuild_indexes(self):
        self._aeps_by_tag = defaultdict(set)
        self._aeps_by_app = {key: defaultdict(set) for key in ("package_name", "activity_name")}
        for name, metadata in self.aep_metadata.items():
            for tag in metadata.tags:
                self._aeps_by_tag[tag].add(name)
            for key, index in self._aeps_by_app.items():
                values = metadata.app.get(key, [])
                for value in [values] if isinstance(values, str) else values:
                    index[value].add(name)

    def get_aep_metadata(self, aep_name: str) -> Optional[AEPMetadata]:
        return self.aep_metadata.get(aep_name)

    def get_all_aep_metadata(self) -> Dict[str, AEPMetadata]:
        return dict(self.aep_metadata)

    def set_aep_metadata(self, aep_name: str, metadata: AEPMetadata) -> None:
        self.aep_metadata[aep_name] = metadata
        self._rebuild_indexes()

    def unindex_aep(self, aep_name: str) -> None:
        self.aep_metadata.pop(aep_name, None)
        self._rebuild_indexes()

    def get_aeps_by_tag(self, tag: str) -> Set[str]:
        return set(self._aeps_by_tag.get(tag, set()))

    def get_aeps_by_app(self, app_name: str, category: str = None) -> Set[str]:
        if category:
            return set(self._aeps_by_app.get(category, {}).get(app_name, set()))
        return set().union(*(index.get(app_name, set()) for index in self._aeps_by_app.values()))

    def load_index(self) -> None:
        if not self.metadata_file.exists():
            self.aep_metadata = {}
        else:
            data = json.loads(self.metadata_file.read_text(encoding="utf-8"))
            self.aep_metadata = {name: AEPMetadata.from_index_entry(name, entry) for name, entry in data.items()}
        self._rebuild_indexes()

    @staticmethod
    def _save_json(path: Path, data: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        temporary.replace(path)

    def export_indexes(self) -> None:
        self._save_json(self.tag_index_file, {tag: sorted(names) for tag, names in sorted(self._aeps_by_tag.items())})
        self._save_json(self.app_index_file, {key: {app: sorted(names) for app, names in sorted(index.items())}
                                             for key, index in self._aeps_by_app.items()})

    def export_index(self) -> None:
        self._save_json(self.metadata_file, {name: metadata.to_dict() for name, metadata in self.aep_metadata.items()})
        self.export_indexes()

    def get_stats(self) -> Dict[str, Any]:
        return {"total_aeps": len(self.aep_metadata), "total_tags": len(self._aeps_by_tag)}

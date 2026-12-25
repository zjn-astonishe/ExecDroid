"""Local, read-only-on-restore Web history snapshots.

Records are UI history, not executable work or the AEP statistics database.
Only the single Web process may write a given history/report directory.
"""
from __future__ import annotations

import json
import logging
import math
import os
import re
import tempfile
import time
from pathlib import Path

logger = logging.getLogger(__name__)
ACTIVE = {"queued", "running", "cancelling"}
INTERRUPTED = "Web service restarted before completion; not automatically resumed"
_ID = re.compile(r"[0-9a-f]{32}")


class RecordStore:
    """One atomically replaced JSON file per server-generated record ID."""

    def __init__(self, directory: Path | None, key: str):
        self.directory = Path(directory) if directory is not None else None
        self.key = key

    def path(self, record_id: str) -> Path | None:
        if not isinstance(record_id, str) or not _ID.fullmatch(record_id):
            raise ValueError("Invalid history record ID")
        return self.directory / f"{record_id}.json" if self.directory is not None else None

    def save(self, record: dict) -> None:
        path = self.path(record[self.key])
        if path is None:
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.is_symlink():
            raise OSError(f"Refusing to overwrite history symlink: {path}")
        data = json.dumps(record, ensure_ascii=False, indent=2, allow_nan=False)
        fd, temporary = tempfile.mkstemp(prefix=".history-", suffix=".tmp", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, path)
        finally:
            Path(temporary).unlink(missing_ok=True)

    def delete(self, record_id: str) -> None:
        path = self.path(record_id)
        if path is not None:
            if path.is_symlink():
                raise OSError(f"Refusing to delete history symlink: {path}")
            path.unlink(missing_ok=True)

    def load(self) -> list[dict]:
        if self.directory is None or not self.directory.exists():
            return []
        records = []
        for path in self.directory.glob("*.json"):
            if not _ID.fullmatch(path.stem) or path.is_symlink() or not path.is_file():
                continue
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(record, dict) or record.get(self.key) != path.stem:
                    raise ValueError("Mismatched history record ID")
                created = record.get("created_at")
                if type(created) not in (int, float) or not math.isfinite(created):
                    raise ValueError("Invalid creation timestamp")
                records.append(record)
            except (OSError, ValueError, TypeError, OverflowError):
                logger.warning("Ignoring invalid history record: %s", path, exc_info=True)
        return sorted(records, key=lambda record: record["created_at"])


def interrupt_if_unfinished(record: dict) -> bool:
    """Normalize crash snapshots without scheduling work or changing statistics."""
    if record.get("status") not in ACTIVE and record.get("finished_at") is not None:
        return False
    record["status"] = "interrupted"
    record["finished_at"] = time.time()
    record["error"] = record.get("error") or INTERRUPTED
    return True

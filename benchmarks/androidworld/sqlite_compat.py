"""Select an FTS4-capable SQLite before importing AndroidWorld."""

import importlib
import logging
import sys
from contextlib import closing
from threading import Lock

logger = logging.getLogger(__name__)
_lock = Lock()
_ready = False


def _supports_fts4(module):
    with closing(module.connect(":memory:")) as conn:
        try:
            conn.execute("CREATE VIRTUAL TABLE probe USING fts4(content)")
        except module.OperationalError as exc:
            if "no such module: fts4" not in str(exc).lower():
                raise
            return False
    return True


def ensure_fts4():
    """Keep native SQLite when possible; otherwise alias the optional backend."""
    global _ready
    with _lock:
        if _ready:
            return
        native = importlib.import_module("sqlite3")
        if not _supports_fts4(native):
            try:
                replacement = importlib.import_module("pysqlite3")
                dbapi = importlib.import_module("pysqlite3.dbapi2")
            except ImportError as exc:
                raise RuntimeError(
                    "AndroidWorld requires SQLite FTS4. Install the optional "
                    "backend with: python -m pip install pysqlite3-binary"
                ) from exc
            if not _supports_fts4(replacement):
                raise RuntimeError("Installed pysqlite3 does not support FTS4")
            sys.modules["sqlite3"] = replacement
            sys.modules["sqlite3.dbapi2"] = dbapi
            logger.info("Using pysqlite3 for AndroidWorld (SQLite %s)",
                        replacement.sqlite_version)
        _ready = True

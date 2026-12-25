"""Opt-in logging configuration for the ExecDroid entry points.

Runtime context is task-local, not process-global. Reuse the standard logging
API in modules; importing ExecDroid never configures the host application's logs.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import re
import time
from collections import deque
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from uuid import uuid4

_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
_NAMESPACES = ("execdroid", "ExecDroid", "benchmarks.androidworld", "integrations.droidrun", "uvicorn")
_FIELDS = ("task_id", "run_id", "job_id", "device_serial", "benchmark_task", "combination_id")
_context: ContextVar[dict] = ContextVar("execdroid_log_context", default={})
_event_logger = logging.getLogger("execdroid.events")
# RuntimeEvent payloads can contain paths, error messages or returned data.
# Persist only the explicitly selected diagnostic fields, not the full payload.
_EVENT_FIELDS = frozenset({
    "aep_name", "matched", "success", "route", "verified", "recovery", "status",
    "kind", "job_id", "compilation_job_id", "trajectory_available",
    "trajectory_reported", "retrieval_total_tokens",
})


def get_log_context() -> dict:
    return dict(_context.get())


@contextmanager
def log_context(*, replace: bool = False, **fields):
    unknown = set(fields) - set(_FIELDS)
    if unknown:
        raise ValueError(f"Unknown logging context fields: {sorted(unknown)}")
    values = {} if replace else get_log_context()
    values.update(fields)
    token = _context.set(values)
    try:
        yield
    finally:
        _context.reset(token)


class _ContextFilter(logging.Filter):
    def __init__(self, device_serial: str | None):
        super().__init__()
        self.device_serial = device_serial

    def filter(self, record: logging.LogRecord) -> bool:
        values = get_log_context()
        if "device_serial" not in values:
            values["device_serial"] = self.device_serial
        for field in _FIELDS:
            if field not in record.__dict__:
                setattr(record, field, values.get(field))
        return True


class _ProjectFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        # Do not persist external SDK/HTTP debug payloads or access URLs.
        return record.name != "uvicorn.access" and any(
            record.name == prefix or record.name.startswith(prefix + ".")
            for prefix in _NAMESPACES
        )


class _EventFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        return record.name == _event_logger.name and hasattr(record, "event_name")


class _Redactor:
    def __init__(self):
        # Best effort for the credentials used by this application. Arbitrary
        # personal information in third-party exceptions cannot be guaranteed
        # to be removed; logs should still be treated as private.
        self.secrets = sorted({value for key in (
            "EXECDROID_API_KEY", "OPENAI_API_KEY", "DASHSCOPE_API_KEY",
        ) if (value := os.getenv(key)) and len(value) >= 4}, key=len, reverse=True)

    def __call__(self, message: str) -> str:
        for secret in self.secrets:
            message = message.replace(secret, "[REDACTED]")
        return re.sub(r"(?i)(\bBearer\s+)[A-Za-z0-9._~+/=-]+", r"\1[REDACTED]", message)


class _TextFormatter(logging.Formatter):
    converter = time.gmtime

    def __init__(self, redactor: _Redactor):
        super().__init__(
            "%(asctime)s.%(msecs)03dZ %(levelname)s %(name)s "
            "[task=%(task_id)s run=%(run_id)s job=%(job_id)s device=%(device_serial)s "
            "case=%(benchmark_task)s:%(combination_id)s] %(message)s",
            datefmt="%Y-%m-%dT%H:%M:%S",
        )
        self.redact = redactor

    def format(self, record: logging.LogRecord) -> str:
        return self.redact(super().format(record))


class _EventFormatter(logging.Formatter):
    def __init__(self, redactor: _Redactor):
        super().__init__()
        self.redact = redactor

    def format(self, record: logging.LogRecord) -> str:
        data = {
            "timestamp": datetime.fromtimestamp(record.created, timezone.utc).isoformat(),
            "component": record.event_component,
            "event": record.event_name,
            "sequence": record.event_sequence,
            "data": record.event_data,
            **{field: getattr(record, field, None) for field in _FIELDS},
        }
        # Redact individual string values before serialization so the output
        # remains valid JSON even if a credential contains special characters.
        def clean(value):
            if isinstance(value, str):
                return self.redact(value)
            if isinstance(value, dict):
                return {key: clean(item) for key, item in value.items()}
            return value
        return json.dumps(clean(data), ensure_ascii=False, allow_nan=False)


def log_runtime_event(event) -> None:
    """Persist a safe projection of the existing RuntimeEvent, never its raw data."""
    data = {key: value for key, value in event.data.items()
            if key in _EVENT_FIELDS and type(value) in (str, int, bool, type(None))}
    # Timing is stored as an integer millisecond count (no non-finite floats).
    elapsed = event.data.get("execution_seconds")
    if isinstance(elapsed, (int, float)) and 0 <= elapsed < float("inf"):
        data["execution_ms"] = round(elapsed * 1000)
    extra = {
        "task_id": event.task_id, "event_name": event.event,
        "event_component": event.component, "event_sequence": event.sequence,
        "event_data": data,
    }
    if data.get("job_id"):
        extra["job_id"] = data["job_id"]
    _event_logger.info("%s.%s %s", event.component, event.event, data, extra=extra)


def add_logging_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--log-level", choices=_LEVELS, type=str.upper, default="INFO")
    parser.add_argument("--log-dir", type=Path, default=Path("output/logs"))
    parser.add_argument("--no-file-logs", action="store_true", help="Only log to the console")


def close_logging() -> None:
    """Close only handlers installed by configure_logging, not host handlers."""
    root = logging.getLogger()
    for handler in root.handlers[:]:
        if getattr(handler, "_execdroid_owned", False):
            root.removeHandler(handler)
            handler.close()


def reset_run_logs(log_dir: str | Path) -> None:
    """Remove only ExecDroid's owned log files and numbered rotations.

    Web CLI uses this once at startup; the benchmark/compile CLIs keep their
    existing logging behavior. Do not remove unrelated files in log_dir.
    """
    directory = Path(log_dir)
    if not directory.exists():
        return
    if not directory.is_dir():
        raise ValueError(f"Not a log directory: {directory}")
    names = ("execdroid.log", "error.log", "events.jsonl")
    candidates = [path for path in directory.iterdir() if any(
        path.name == name or (path.name.startswith(name + ".")
                             and path.name[len(name) + 1:].isdigit()) for name in names
    )]
    if any(path.is_symlink() or not path.is_file() for path in candidates):
        raise OSError("Unexpected non-regular entry in ExecDroid log files; refusing reset")
    close_logging()
    for path in candidates:
        path.unlink(missing_ok=True)


def configure_logging(level: str = "INFO", log_dir: str | Path | None = "output/logs", *,
                      device_serial: str | None = None, max_bytes: int = 5 * 1024 * 1024,
                      backup_count: int = 3) -> None:
    """Console and rotating file logs for one application process per directory.

    File logs are restricted to project namespaces. Runtime events are persisted
    independently of the general verbosity threshold when file logging is enabled.
    Call from a CLI entry point, never at package import time.
    """
    level = level.upper()
    if level not in _LEVELS or max_bytes <= 0 or backup_count < 1:
        raise ValueError("Invalid logging level or rotation settings")
    severity = getattr(logging, level)
    redactor = _Redactor()
    context_filter = _ContextFilter(device_serial)
    formatter = _TextFormatter(redactor)
    handlers = []

    def attach(handler, *, threshold, file_only=False, events_only=False):
        handlers.append(handler)
        handler.setLevel(threshold)
        handler.addFilter(context_filter)
        if file_only:
            handler.addFilter(_ProjectFilter())
        if events_only:
            handler.addFilter(_EventFilter())
        handler.setFormatter(_EventFormatter(redactor) if events_only else formatter)
        handler._execdroid_owned = True

    try:
        attach(logging.StreamHandler(), threshold=severity)
        if log_dir is not None:
            directory = Path(log_dir)
            directory.mkdir(parents=True, exist_ok=True)
            for name, threshold, events_only in (
                ("execdroid.log", severity, False),
                ("error.log", logging.ERROR, False),
                ("events.jsonl", logging.INFO, True),
            ):
                attach(RotatingFileHandler(directory / name, maxBytes=max_bytes,
                                           backupCount=backup_count, encoding="utf-8"),
                       threshold=threshold, file_only=True, events_only=events_only)
    except Exception:
        for handler in handlers:
            handler.close()
        raise

    close_logging()
    root = logging.getLogger()
    # Third-party libraries remain quiet at DEBUG; project children opt in.
    root.setLevel(logging.WARNING)
    for prefix in _NAMESPACES:
        logging.getLogger(prefix).setLevel(min(severity, logging.ERROR))
    _event_logger.setLevel(logging.INFO)
    for handler in handlers:
        root.addHandler(handler)


class DiagnosticLogBuffer(logging.Handler):
    """Bounded process-local diagnostic history; independent of file logging.

    Reads and writes can originate from different threads. Only already emitted
    project records are captured, so this never increases logger verbosity or
    installs a file handler. Use one buffer per application lifespan.
    """

    def __init__(self, *, device_serial: str | None = None, capacity: int = 2000,
                 message_limit: int = 4096):
        if capacity < 1 or message_limit < 32:
            raise ValueError("Invalid diagnostic buffer limits")
        super().__init__(level=logging.DEBUG)
        self.addFilter(_ContextFilter(device_serial))
        self.addFilter(_ProjectFilter())
        self._redact = _Redactor()
        self._formatter = logging.Formatter()
        self._records = deque(maxlen=capacity)
        self._message_limit = message_limit
        self._sequence = 0
        self._evicted = 0
        self._last_evicted_sequence = 0
        self._cache_revision = 0
        self.stream_id = uuid4().hex

    def _clean(self, value, limit: int):
        if isinstance(value, str):
            value = self._redact(value)
            if len(value) > limit:
                value = value[:limit - 15] + "… [truncated]"
            return value
        return value if type(value) in (int, bool, type(None)) else None

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = record.getMessage()
            if record.exc_info:
                message += "\n" + self._formatter.formatException(record.exc_info)
            if record.stack_info:
                message += "\n" + record.stack_info
            item = {
                "timestamp": record.created,
                "level": self._clean(record.levelname, 64),
                "level_number": record.levelno,
                "module": self._clean(record.name, 256),
                "message": self._clean(message, self._message_limit),
                **{key: self._clean(getattr(record, key, None), 256) for key in _FIELDS},
            }
            with self.lock:
                self._sequence += 1
                item["sequence"] = self._sequence
                if len(self._records) == self._records.maxlen:
                    self._last_evicted_sequence = self._records[0]["sequence"]
                    self._evicted += 1
                self._records.append(item)
        except Exception:
            # A malformed record must not interrupt a device action or an
            # asynchronous compiler job; do not log recursively from a handler.
            return

    def purge(self, *, scope: str, ids: list[str]) -> int:
        """Remove matching cached records without touching file logging.

        Compilation records own their own lifetime. Removing a foreground
        task record does not remove its separately managed job logs, including
        logs of a compiler that may still be running. A benchmark run owns
        all of its case records, so run-scoped deletion removes those too.
        """
        field = {"task": "task_id", "run": "run_id", "job": "job_id"}[scope]
        wanted = set(ids)
        if not wanted:
            return 0
        with self.lock:
            retained = [
                item for item in self._records
                if item[field] not in wanted or (scope == "task" and item["job_id"])
            ]
            removed = len(self._records) - len(retained)
            if removed:
                self._records.clear()
                self._records.extend(retained)
                # Cursors alone cannot convey deletion of previously rendered
                # rows. Invalidate cached client views without resetting IDs.
                self._cache_revision += 1
            return removed

    def _snapshot(self, *, level: str, scope: str, scope_id: str | None,
                  module: str | None) -> tuple[list[dict], int, int, int, int, int]:
        severity = getattr(logging, level)
        field = {"all": None, "task": "task_id", "run": "run_id", "job": "job_id"}[scope]
        if field is not None and not scope_id:
            raise ValueError("A task, run or job ID is required for the selected scope")
        with self.lock:
            records = list(self._records)
            latest = self._sequence
            revision = self._cache_revision
            evicted = self._evicted
            last_evicted = self._last_evicted_sequence
        oldest = records[0]["sequence"] if records else latest + 1
        needle = (module or "").casefold()
        matches = [dict(item) for item in records
                   if item["level_number"] >= severity
                   and (field is None or item[field] == scope_id)
                   and needle in item["module"].casefold()]
        return matches, oldest, latest, revision, evicted, last_evicted

    def read(self, *, level: str = "DEBUG", scope: str = "all", scope_id: str | None = None,
             module: str | None = None, after: int | None = None, limit: int = 250,
             stream_id: str | None = None, cache_revision: int | None = None) -> dict:
        """Initial tail, then incremental records; cursors advance over nonmatches.

        Stream IDs distinguish a server restart from temporary disconnection.
        An evicted cursor reports a gap instead of silently pretending that the
        returned log history is complete.
        """
        if limit < 1:
            raise ValueError("Limit must be positive")
        matches, oldest, latest, revision, evicted, last_evicted = self._snapshot(
            level=level, scope=scope, scope_id=scope_id, module=module)
        restarted = (stream_id is not None and stream_id != self.stream_id) or (
            after is not None and after > latest)
        pruned = cache_revision is not None and cache_revision != revision
        reset = restarted or pruned
        # Intentional deletion is not ring-buffer eviction. Do not imply that
        # older logs were lost to capacity when only a scoped purge happened.
        gap = not reset and after is not None and after < last_evicted
        if after is None or reset:
            selected = matches[-limit:]
            omitted = len(matches) - len(selected)
            more = False
            cursor = latest
        else:
            pending = [item for item in matches if item["sequence"] > after]
            selected = pending[:limit]
            more = len(pending) > limit
            omitted = 0
            cursor = selected[-1]["sequence"] if more else latest
        return {
            "stream_id": self.stream_id, "cache_revision": revision,
            "items": selected, "next_cursor": cursor,
            "oldest_sequence": oldest, "latest_sequence": latest,
            "evicted": evicted, "capacity": self._records.maxlen,
            "gap": gap, "reset": reset,
            "reset_reason": "restart" if restarted else "purge" if pruned else None,
            "omitted": omitted, "has_more": more,
        }

    def export(self, *, level: str = "DEBUG", scope: str = "all", scope_id: str | None = None,
               module: str | None = None) -> str:
        """JSONL snapshot of all retained records matching the same filters."""
        records, *_ = self._snapshot(level=level, scope=scope, scope_id=scope_id,
                                    module=module)
        return "".join(json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n" for item in records)

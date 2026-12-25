"""Offline trajectory cleanup with synchronized AEP index references."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

from execdroid.library.publication import replace_bytes


def _reference_path(value: str) -> Path | None:
    if not isinstance(value, str):
        raise ValueError("Trajectory references must be strings")
    if not value.strip():
        return None
    path = Path(value).expanduser().resolve()
    return path.parent if path.name == "trajectory.json" else path


def _references(entry: dict) -> list[str]:
    history = entry.get("evolution_history", [])
    paths = entry.get("trajectory_path", [])
    versions = entry.get("trajectory_versions", {})
    if not isinstance(history, list) or not isinstance(paths, list) or not isinstance(versions, dict):
        raise ValueError("Invalid trajectory reference fields in metadata")
    if any(not isinstance(record, dict) or "trajectory_path" not in record for record in history):
        raise ValueError("Invalid evolution history entry")
    return paths + list(versions) + [record["trajectory_path"] for record in history]


def _load_indexes(trajectory_root: Path, library_roots: list[Path]) -> dict[Path, tuple[bytes, dict]]:
    """Find sibling/default libraries and any explicitly supplied external libraries."""
    paths = set()
    for parent in {trajectory_root.parent, Path("output").resolve()}:
        if parent.is_dir():
            paths.update(p.resolve() for p in parent.glob("*/library/metadata.json")
                         if p.is_file() and not any(x.is_symlink()
                             for x in (p, p.parent, p.parent.parent)))
    for root in library_roots:
        path = root.expanduser().resolve() / "library" / "metadata.json"
        if not path.is_file():
            raise ValueError(f"Library index not found: {path}")
        paths.add(path.resolve())
    indexes = {}
    for path in sorted(paths):
        raw = path.read_bytes()
        data = json.loads(raw)
        if not isinstance(data, dict) or any(not isinstance(entry, dict) for entry in data.values()):
            raise ValueError(f"Invalid library index: {path}")
        for entry in data.values():
            for reference in _references(entry):
                _reference_path(reference)
        indexes[path] = (raw, data)
    return indexes


def _episode_dirs(source: Path, days: float | None) -> tuple[Path, list[Path], bool]:
    """Only delete actual episode directories, never their containing root."""
    if not source.is_dir():
        raise ValueError(f"Trajectory directory not found: {source}")
    single = (source / "trajectory.json").is_file()
    root = source.parent if single else source
    candidates = [source] if single else sorted(source.iterdir())
    cutoff = time.time() - (days if days is not None else (0 if single else 30)) * 86400
    episodes = []
    for path in candidates:
        marker = path / "trajectory.json"
        if (path.is_symlink() or not path.is_dir() or marker.is_symlink()
                or not marker.is_file()):
            continue
        # Never recursively remove a directory containing another episode.
        if any(p != marker for p in path.rglob("trajectory.json")):
            print(f"Skipping nested episodes: {path}", file=sys.stderr)
            continue
        touched = max(path.stat().st_mtime, marker.stat().st_mtime)
        memory = path / "memory.json"
        if memory.is_file():
            touched = max(touched, memory.stat().st_mtime)
        if touched <= cutoff:
            episodes.append(path)
    return root, episodes, single


def _prune_entry(entry: dict, should_remove) -> int:
    """Remove references only; leave AEP assets, counters and other fields unchanged."""
    count = 0
    for field in ("trajectory_path", "trajectory_versions", "evolution_history"):
        if field not in entry:
            continue
        old = entry[field]
        if field == "trajectory_path":
            new = [ref for ref in old if not should_remove(ref)]
        elif field == "trajectory_versions":
            new = {ref: version for ref, version in old.items() if not should_remove(ref)}
        else:
            new = [record for record in old if not should_remove(record["trajectory_path"])]
        count += len(old) - len(new)
        entry[field] = new
    return count


def _apply(root: Path, episodes: list[Path], updates: dict[Path, tuple[bytes, bytes]]) -> None:
    """Stage directory renames and roll back on normal I/O errors.

    Run offline: this is not a multi-process or crash-safe transaction.
    """
    for path, (before, _) in updates.items():
        if path.read_bytes() != before:
            raise RuntimeError(f"Library index changed; retry offline: {path}")
    staging = Path(tempfile.mkdtemp(prefix=".cleanup-", dir=root)) if episodes else None
    moved = []
    written = []
    try:
        for episode in episodes:
            target = staging / episode.name
            episode.rename(target)
            moved.append((episode, target))
        for path, (before, after) in updates.items():
            if path.read_bytes() != before:
                raise RuntimeError(f"Library index changed; retry offline: {path}")
            replace_bytes(path, after)
            written.append((path, before))
    except BaseException:
        rollback_errors = []
        for path, before in reversed(written):
            try:
                replace_bytes(path, before)
            except OSError as exc:
                rollback_errors.append(f"{path}: {exc}")
        for episode, target in reversed(moved):
            try:
                target.rename(episode)
            except OSError as exc:
                rollback_errors.append(f"{target}: {exc}")
        if staging is not None and not rollback_errors:
            staging.rmdir()
        if rollback_errors:
            raise RuntimeError(
                f"Cleanup rollback incomplete; preserve staging {staging}: {rollback_errors}"
            )
        raise
    if staging is not None:
        # Commit already completed. If disk cleanup fails, the staging directory
        # remains available for manual cleanup; never restore stale references.
        shutil.rmtree(staging)


def cleanup(source: Path, library_roots: list[Path], *, days: float | None = None,
            include_referenced: bool = False, prune_missing: bool = False,
            apply: bool = False, references_only: bool = False) -> None:
    source = source.expanduser()
    if source.is_symlink():
        raise ValueError("Do not select a symbolic link as the trajectory directory")
    source = source.resolve()
    if references_only:
        if source.exists() and not source.is_dir():
            raise ValueError(f"Not a trajectory root: {source}")
        root, episodes, single = source, [], False
    else:
        root, episodes, single = _episode_dirs(source, days)
    indexes = _load_indexes(root, library_roots)
    if not indexes:
        raise ValueError("No AEP index found; specify --library-root to synchronize references")
    refs = set()
    legacy = 0
    for path, (_, data) in indexes.items():
        print(f"Library: {path}")
        if any(path.is_relative_to(episode) for episode in episodes):
            raise ValueError("A trajectory deletion would contain a selected library index")
        for entry in data.values():
            if not any(r.get("kind") in ("initial", "recompile")
                       for r in entry.get("evolution_history", [])):
                legacy += 1
            refs.update(p for r in _references(entry) if (p := _reference_path(r)) is not None)
    if legacy:
        print(f"Warning: {legacy} AEP entries lack recorded initial provenance; "
              "older untracked sources cannot be identified.", file=sys.stderr)
    # A missing reference from another checkout may share the same episode ID.
    # Protect the matching directory in bulk mode, but do not rewrite ambiguous
    # references that point outside the selected trajectory root.
    missing_names = {p.name for p in refs if not p.exists()}
    selected = []
    for episode in episodes:
        referenced = episode in refs or episode.name in missing_names
        if referenced and not (single or include_referenced):
            print(f"KEEP   {episode} (referenced)")
        else:
            selected.append(episode)
            print(f"DELETE {episode}")
    selected_set = set(selected)

    def should_remove(reference: str) -> bool:
        path = _reference_path(reference)
        return (path in selected_set or
                (prune_missing and (path is None or
                 (path.is_relative_to(root) and path != root
                  and not (path / "trajectory.json").is_file()))))

    updates = {}
    removed = 0
    for path, (raw, entries) in indexes.items():
        count = sum(_prune_entry(entry, should_remove) for entry in entries.values())
        if count:
            updates[path] = (raw, json.dumps(entries, indent=2, ensure_ascii=False).encode("utf-8"))
            removed += count
            print(f"UPDATE {path}: remove {count} reference entries")
    print(f"{'Apply' if apply else 'Dry run'}: {len(selected)} trajectories, "
          f"{removed} reference entries in {len(updates)} indexes.")
    if apply:
        _apply(root, selected, updates)
    else:
        print("No files changed. Add --apply to perform cleanup.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trajectory", type=Path, nargs="?", default=Path("output/trajectories"),
                        help="An episode directory or the parent containing episodes")
    parser.add_argument("--library-root", type=Path, action="append", default=[],
                        help="Additional AEP library root; repeat for external libraries")
    parser.add_argument("--older-than-days", type=float,
                        help="Age threshold (default: 30 for bulk, 0 for a single episode)")
    parser.add_argument("--include-referenced", action="store_true",
                        help="Also delete referenced episodes in bulk and remove their index links")
    parser.add_argument("--prune-missing", action="store_true",
                        help="Also remove empty references and missing episodes inside the selected root")
    parser.add_argument("--references-only", action="store_true",
                        help="Prune missing links without deleting any existing episode")
    parser.add_argument("--apply", action="store_true",
                        help="Perform changes; without this flag only preview")
    parser.add_argument("--dry-run", action="store_true", help="Explicit preview (default)")
    args = parser.parse_args(argv)
    if args.references_only and not args.prune_missing:
        parser.error("--references-only requires --prune-missing")
    if args.apply and args.dry_run:
        parser.error("--apply and --dry-run are mutually exclusive")
    if args.older_than_days is not None and not (0 <= args.older_than_days < float("inf")):
        parser.error("--older-than-days must be finite and nonnegative")
    try:
        cleanup(args.trajectory, args.library_root, days=args.older_than_days,
                include_referenced=args.include_referenced, prune_missing=args.prune_missing,
                apply=args.apply, references_only=args.references_only)
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"Cleanup failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

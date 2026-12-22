"""Compile saved, successful full trajectories into a selectable AEP library."""
from __future__ import annotations

import argparse
import asyncio
import logging
import os
from pathlib import Path

from execdroid.utils.logging import add_logging_arguments, close_logging, configure_logging

# Keep the project namespace when launched with python -m.
logger = logging.getLogger("execdroid.compile")


def find_trajectories(source: Path) -> list[Path]:
    """Accept a trajectory.json file, a single trajectory, or a parent directory."""
    source = source.expanduser().resolve()
    if source.is_file():
        if source.name != "trajectory.json":
            raise ValueError("Select a trajectory.json file or a trajectory directory")
        return [source.parent]
    if not source.is_dir():
        raise ValueError(f"Trajectory path does not exist: {source}")
    if (source / "trajectory.json").is_file():
        return [source]
    paths = {path.parent.resolve() for path in source.rglob("trajectory.json") if path.is_file()}
    if not paths:
        raise ValueError(f"No trajectory.json files found under {source}")
    return sorted(paths)


async def compile_trajectories(library, paths: list[Path], *, overwrite: bool = False) -> int:
    """Compile sequentially into one library; keep successful publications on failure."""
    succeeded = 0
    failed = 0
    for i, path in enumerate(paths, start=1):
        logger.info("[%d/%d] Compiling %s", i, len(paths), path)
        # A recovery trace needs the source AEP and its version, not new generation.
        if (path / "memory.json").is_file():
            logger.error("Recovery trajectory cannot be compiled as a new AEP: %s", path)
            failed += 1
            continue
        try:
            success = await library.generate_aeps(str(path), overwrite=overwrite)
        except Exception:
            logger.exception("Compilation failed: %s", path)
            success = False
        if success:
            succeeded += 1
            logger.info("[%d/%d] Succeeded: %s", i, len(paths), path)
        else:
            failed += 1
            logger.error("[%d/%d] Failed: %s", i, len(paths), path)
    logger.info("Compilation complete: %d succeeded, %d failed, %d total",
                succeeded, failed, len(paths))
    return 1 if failed else 0


async def _compile(paths: list[Path], output: Path, *, model: str, api_key: str,
                   api_base: str | None, overwrite: bool) -> int:
    from execdroid.library.library import AEPLibrary

    library = AEPLibrary(
        output_path=str(output),
        library_path=str(output / "library"),
        documents_path=str(output / "documents"),
        scripts_path=str(output / "scripts"),
        llm_model=model,
        llm_api_key=api_key,
        llm_api_base=api_base,
        compile_only=True,
    )
    logger.info("AEP output directory: %s", output)
    return await compile_trajectories(library, paths, overwrite=overwrite)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trajectory", type=Path,
                        help="trajectory.json, a trajectory directory, or a parent directory")
    parser.add_argument("-o", "--output-dir", type=Path, default=Path("output/aeps"),
                        help="Destination AEP library root (default: output/aeps)")
    parser.add_argument("--overwrite", action="store_true",
                        help="Allow transactional replacement of an existing same-name AEP")
    parser.add_argument("--dry-run", action="store_true",
                        help="List discovered trajectories and output path without compiling")
    add_logging_arguments(parser)
    args = parser.parse_args(argv)

    try:
        paths = find_trajectories(args.trajectory)
        output = args.output_dir.expanduser().resolve()
        if output.exists() and not output.is_dir():
            raise ValueError(f"Output must be a directory: {output}")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))

    if args.dry_run:
        print(f"Output directory: {output}")
        for path in paths:
            suffix = " (recovery, will not compile)" if (path / "memory.json").is_file() else ""
            print(f"{path}{suffix}")
        print(f"Found {len(paths)} trajectory director{'y' if len(paths) == 1 else 'ies'}")
        return 0

    model = os.getenv("EXECDROID_LLM_MODEL")
    api_key = os.getenv("EXECDROID_API_KEY") or os.getenv("OPENAI_API_KEY")
    if not model or not api_key:
        parser.error("Set EXECDROID_LLM_MODEL and EXECDROID_API_KEY (or OPENAI_API_KEY)")

    try:
        configure_logging(args.log_level, None if args.no_file_logs else args.log_dir)
    except (OSError, ValueError) as exc:
        parser.error(f"Could not configure logging: {exc}")
    try:
        return asyncio.run(_compile(
            paths, output, model=model, api_key=api_key,
            api_base=os.getenv("EXECDROID_API_BASE") or None,
            overwrite=args.overwrite,
        ))
    except KeyboardInterrupt:
        logger.warning("Compilation interrupted; previously published AEPs are retained")
        return 130
    except Exception:
        logger.exception("Could not initialize or compile the AEP library")
        return 1
    finally:
        close_logging()


if __name__ == "__main__":
    raise SystemExit(main())

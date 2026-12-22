"""Command-line entry for the shared ExecDroid AndroidWorld benchmark."""

import logging
import os
import sys
import asyncio
import json
import argparse
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

from execdroid.library.library import AEPLibrary
from execdroid.interfaces import Explorer
from execdroid.utils.logging import add_logging_arguments, configure_logging
from uuid import uuid4

from execdroid.runtime import ExecDroidRuntime
from benchmarks.androidworld.benchmark import BenchmarkExecutor, BenchmarkRun
from benchmarks.androidworld.web_adapter import AndroidWorldBackend

logger = logging.getLogger("ExecDroid.benchmark")


def _save_test_results(
    results: Dict[str, Any],
    test_type: str = "single",
    output_dir: str = "output/execdroid_test_results"
) -> str:
    """
    Save test results to a JSON file with timestamp.
    
    Args:
        results: Dictionary containing test results
        test_type: Type of test ("single" or "multiple")
        output_dir: Directory to save results
        
    Returns:
        str: Path to the saved results file
    """
    # Create output directory if it doesn't exist
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    filename = f"execdroid_test_{test_type}_{timestamp}.json"
    filepath = output_path / filename
    
    # Add metadata
    results_with_metadata = {
        "test_type": test_type,
        "timestamp": datetime.now().isoformat(),
        "results": results
    }
    
    # Save to file
    try:
        results["report_path"] = str(filepath)
        temporary = filepath.with_suffix(".tmp")
        with open(temporary, 'w', encoding='utf-8') as f:
            json.dump(results_with_metadata, f, indent=2, ensure_ascii=False, allow_nan=False)
        temporary.replace(filepath)
        
        logger.info(f"\n💾 Results saved to: {filepath}")
        return str(filepath)
    except Exception as e:
        logger.error(f"❌ Failed to save results: {e}")
        results["report_path"] = None
        results["report_error"] = str(e)
        return ""


async def run_androidworld_benchmark(
    task_names: List[str],
    device_serial: str = "emulator-5554",
    llm_api_key: str = None,
    llm_api_base: str = None,
    llm_model: str = "qwen3-coder-plus",
    explorer: Optional[Explorer] = None,
    *,
    family: str = "auto",
    seed: int = 43,
    repetitions: int = 1,
    library_root: Path = Path("output/aeps"),
    gui_agent_only: bool = False,
) -> BenchmarkRun:
    """CLI/programmatic entry using exactly the same lifecycle as Web."""
    if device_serial.isdigit():
        device_serial = f"emulator-{device_serial}"
    if not task_names or len(set(task_names)) != len(task_names):
        raise ValueError("Specify unique tasks; use repetitions for repeated tasks")
    if not 0 <= seed <= 4294967295 or not 1 <= repetitions <= 5:
        raise ValueError("seed must be in [0, 4294967295] and repetitions in [1, 5]")
    if gui_agent_only and explorer is None:
        raise ValueError("GUI Agent-only mode requires a configured Explorer")
    backend = AndroidWorldBackend(device_serial)
    if family == "auto":
        available = {task["name"] for items in backend.catalog.values() for task in items}
    else:
        available = {task["name"] for task in backend.catalog.get(family, [])}
    if any(task not in available for task in task_names):
        raise ValueError("Unknown task in the requested AndroidWorld family")
    root = Path(library_root)
    library = AEPLibrary(
        output_path=str(root),
        library_path=str(root / "library"),
        documents_path=str(root / "documents"),
        scripts_path=str(root / "scripts"),
        device_serial=device_serial,
        llm_api_base=llm_api_base,
        llm_api_key=llm_api_key,
        llm_model=llm_model,
        explorer=explorer,
    )
    async with ExecDroidRuntime(library, auto_compile=False) as runtime:
        run = BenchmarkRun(uuid4().hex, family, list(task_names), repetitions,
                           seed, explorer is not None, gui_agent_only=gui_agent_only)
        try:
            await BenchmarkExecutor(runtime, backend).execute(run)
        finally:
            run.finish()
    return run


def _cli_results(run: BenchmarkRun, single: bool) -> Dict[str, Any]:
    """Keep the legacy CLI envelope/aliases; cases are the common schema."""
    data = run.snapshot(detail=True)
    # Preserve historical exit-code policy, without counting unavailable or
    # unexecuted cases as successes. Canonical success rates are also present.
    passed = run.status == "completed" and (
        data["passed"] == 1 if single else data["planned_success_rate"] > 0.5
    )
    data["test_passed"] = passed
    if single:
        case = data["cases"][0] if data["cases"] else {}
        verdict = case.get("evaluation") or {}
        data.update(
            task_name=run.tasks[0], task_goal=case.get("goal"),
            complexity=case.get("complexity"), task_family=case.get("family"),
            aep_result=case.get("aep_result"),
            evaluation=verdict.get("details"),
            token_cost=case.get("retrieval_token_usage", {}),
        )
        # Historical single-task scripts use 'family' for the resolved family.
        data["family"] = case.get("family", run.family)
    else:
        data.update(
            task_names=run.tasks, total_tasks=data["planned"],
            successful_tasks=data["passed"], failed_tasks=data["planned"] - data["passed"],
            task_results=[
                dict(case, task_goal=case["goal"], success=case["status"] == "passed",
                     evaluation=(case.get("evaluation") or {}).get("details"))
                for case in data["cases"]
            ],
        )
    return data


async def _run_and_save(task_names, device_serial, llm_api_key, llm_api_base,
                        llm_model, explorer, *, family, seed, repetitions,
                        library_root, single, gui_agent_only=False):
    try:
        run = await run_androidworld_benchmark(
            task_names, device_serial, llm_api_key, llm_api_base, llm_model, explorer,
            family=family, seed=seed, repetitions=repetitions, library_root=library_root,
            gui_agent_only=gui_agent_only,
        )
        results = _cli_results(run, single)
        _save_test_results(results, test_type="single" if single else "multiple")
        logger.info("Benchmark %s: %d/%d cases passed", run.status,
                    results["passed"], results["planned"])
        return results["test_passed"]
    except Exception:
        logger.exception("AndroidWorld benchmark failed")
        return False


async def test_androidworld_with_aep_library(
    task_name: str = "ContactsAddContact",
    device_serial: str = "emulator-5554",
    llm_api_key: str = None,
    llm_api_base: str = None,
    llm_model: str = "qwen3-coder-plus",
    timeout: int = 300,
    explorer: Optional[Explorer] = None,
    *,
    family: str = "auto",
    seed: int = 43,
    library_root: Path = Path("output/aeps"),
    gui_agent_only: bool = False,
) -> bool:
    # Historical timeout was never enforced. Keep the argument for callers.
    if timeout != 300:
        logger.warning("Legacy timeout argument is not enforced")
    return await _run_and_save(
        [task_name], device_serial, llm_api_key, llm_api_base, llm_model, explorer,
        family=family, seed=seed, repetitions=1, library_root=library_root, single=True,
        gui_agent_only=gui_agent_only,
    )


async def test_multiple_androidworld_tasks_with_aeps(
    task_names: List[str] = None,
    device_serial: str = "emulator-5554",
    llm_api_key: str = None,
    llm_api_base: str = None,
    llm_model: str = "qwen3-coder-plus",
    timeout_per_task: int = 300,
    explorer: Optional[Explorer] = None,
    *,
    family: str = "auto",
    seed: int = 43,
    repetitions: int = 1,
    library_root: Path = Path("output/aeps"),
    gui_agent_only: bool = False,
) -> bool:
    if timeout_per_task != 300:
        logger.warning("Legacy timeout argument is not enforced")
    if task_names is None:
        task_names = ["ContactsAddContact", "SimpleCalculatorEvaluate", "ClockStopWatchRunning"]
    return await _run_and_save(
        task_names, device_serial, llm_api_key, llm_api_base, llm_model, explorer,
        family=family, seed=seed, repetitions=repetitions, library_root=library_root,
        single=False, gui_agent_only=gui_agent_only,
    )


def load_tasks_from_file(file_path: str) -> List[str]:
    """
    Load a list of tasks from a file.
    
    Args:
        file_path: Path to the file containing the list of tasks
        
    Returns:
        List of task names
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Tasks file does not exist: {file_path}")
    
    # Try to parse as JSON first
    try:
        content = path.read_text(encoding='utf-8')
        tasks = json.loads(content)
        if isinstance(tasks, list) and all(isinstance(task, str) for task in tasks):
            logger.info(f"✅ Loaded {len(tasks)} tasks from JSON file: {file_path}")
            return tasks
        else:
            raise ValueError("JSON file does not contain a list of strings")
    except json.JSONDecodeError:
        pass  # Not a valid JSON, continue to try plain text
    
    # Otherwise, treat as plain text with one task per line
    try:
        tasks = []
        with path.open('r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, start=1):
                line = line.strip()
                if line and not line.startswith('#'):  # Skip empty lines and comments
                    tasks.append(line)
        
        logger.info(f"✅ Loaded {len(tasks)} tasks from text file: {file_path}")
        return tasks
    except Exception as e:
        raise ValueError(f"Could not parse tasks from file {file_path}: {e}")


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description='Run Android World tasks using ExecDroid execution',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    # Task selection options
    parser.add_argument('--task', type=str,
                       help='Run a specific task')
    parser.add_argument('--tasks', nargs='+',
                       help='Run multiple specific tasks')
    parser.add_argument('--tasks-file', type=str,
                       help='Path to a file containing a list of tasks to run')

    # Configuration options
    parser.add_argument('--device', type=str, default='emulator-5554',
                       help='Device serial/ID (default: emulator-5554)')
    parser.add_argument('--timeout', type=int, default=300,
                       help='Legacy compatibility option (not enforced)')
    parser.add_argument("--family", default="auto",
                        help="Task family, or auto to search all families")
    parser.add_argument("--seed", type=int, default=43,
                        help="Seed for task parameter generation (default: 43)")
    parser.add_argument("--repetitions", type=int, choices=range(1, 6), default=1)
    parser.add_argument("--library-root", type=Path, default=Path("output/aeps"))

    parser.add_argument("--explorer", choices=["droidrun"], default=None,
                        help="Optional failure-recovery Explorer (default: reuse only)")
    parser.add_argument("--explorer-config", default="./config/config.yaml",
                        help="DroidRun configuration when --explorer droidrun is selected")
    parser.add_argument("--gui-agent-only", action="store_true",
                        help="Bypass AEP retrieval and execution; run the configured Explorer directly")
    add_logging_arguments(parser)
    return parser.parse_args()


def main():
    """Run the benchmark CLI."""
    # Parse command line arguments
    args = parse_arguments()

    try:
        configure_logging(args.log_level, None if args.no_file_logs else args.log_dir,
                          device_serial=args.device)
    except (OSError, ValueError) as exc:
        raise SystemExit(f"Could not configure logging: {exc}") from exc
    logging.getLogger('absl').setLevel(logging.WARNING)

    # Use command line arguments or default values
    device_serial = args.device if not args.device.isdigit() else f"emulator-{args.device}"
    timeout = args.timeout
    llm_model = os.environ.get("EXECDROID_LLM_MODEL")
    llm_api_key = os.environ.get("EXECDROID_API_KEY") or os.environ.get("OPENAI_API_KEY")
    llm_api_base = os.environ.get("EXECDROID_API_BASE") or None
    if args.gui_agent_only and args.explorer is None:
        raise SystemExit("--gui-agent-only requires --explorer droidrun")
    if not llm_model or not llm_api_key:
        raise SystemExit("Set EXECDROID_LLM_MODEL and EXECDROID_API_KEY (or OPENAI_API_KEY).")

    explorer = None
    if args.explorer == "droidrun":
        from integrations.droidrun import DroidRunExplorer
        explorer = DroidRunExplorer(args.explorer_config, device_serial=device_serial)

    try:
        if args.task:
            task_names = [args.task]
        elif args.tasks_file:
            task_file = Path(args.tasks_file)
            if args.tasks_file == "tasks.json" and not task_file.exists():
                task_file = Path(__file__).resolve().parent / "task_sets" / "supported_tasks.json"
            task_names = load_tasks_from_file(str(task_file))
        else:
            task_names = args.tasks or ["ContactsAddContact"]
    except Exception:
        logger.exception("Failed to load task list")
        sys.exit(1)

    config = dict(
        device_serial=device_serial, llm_api_key=llm_api_key,
        llm_api_base=llm_api_base, llm_model=llm_model, explorer=explorer,
        family=args.family, seed=args.seed, library_root=args.library_root,
        gui_agent_only=args.gui_agent_only,
    )
    if args.repetitions == 1 and not (args.tasks or args.tasks_file):
        success = asyncio.run(test_androidworld_with_aep_library(
            task_name=task_names[0], timeout=timeout, **config))
    else:
        success = asyncio.run(test_multiple_androidworld_tasks_with_aeps(
            task_names=task_names, timeout_per_task=timeout,
            repetitions=args.repetitions, **config))

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

"""
Test suite for Android World tasks using ExecDroid execution.

This module demonstrates executing Android World tasks using DroidRun's ExecDroid system,
adapted from routine_tester.py to work with the refactored aep management system.
"""

import logging
import os
import sys
import asyncio
import json
import argparse
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

from execdroid import AEPLibrary, Explorer
from benchmarks.androidworld import (
    AndroidWorldTaskLoader,
    AndroidWorldEvaluator,
    AndroidWorldResultReporter
)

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
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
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
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(results_with_metadata, f, indent=2, ensure_ascii=False)
        
        logger.info(f"\n💾 Results saved to: {filepath}")
        return str(filepath)
    except Exception as e:
        logger.error(f"❌ Failed to save results: {e}")
        return ""


async def test_androidworld_with_aep_library(
    task_name: str = "ContactsAddContact",
    device_serial: str = "emulator-5554",
    llm_api_key: str = None,
    llm_api_base: str = None,
    llm_model: str = "qwen3-coder-plus",
    timeout: int = 300,
    explorer: Optional[Explorer] = None,
) -> bool:
    """
    Test Android World task execution using AEPLibrary.
    
    This test demonstrates:
    1. Loading an Android World task
    2. Executing via AEPLibrary.execute() (which handles search, selection, and execution)
    3. Evaluating with Android World's evaluation logic
    
    Args:
        task_name: Name of the Android World task
        device_serial: Android device serial number
        llm_api_key: API key for LLM service
        llm_api_base: Base URL for LLM API
        llm_model: Model name to use
        timeout: Task timeout in seconds
        
    Returns:
        bool: True if test passed, False otherwise
    """
    logger.info("=" * 60)
    logger.info("Starting Android World ExecDroid Execution Test")
    logger.info("=" * 60)
    
    try:
        # Step 1: Initialize AEPLibrary
        logger.info("\n📋 Step 1: Initializing AEPLibrary...")
        library = AEPLibrary(
            output_path="output/aeps",
            library_path="output/aeps/library",
            documents_path="output/aeps/documents",
            scripts_path="output/aeps/scripts",
            device_serial=device_serial,
            llm_api_base=llm_api_base,
            llm_api_key=llm_api_key,
            llm_model=llm_model,
            explorer=explorer,
        )
        logger.info(f"✅ AEPLibrary initialized with {len(library)} aeps")
        
        # Step 2: Load Android World task
        logger.info(f"\n📋 Step 2: Loading Android World task '{task_name}'...")
        task_loader = AndroidWorldTaskLoader()
        
        try:
            task_goal, task_instance, metadata = task_loader.get_task(task_name)
            logger.info(f"✅ Task loaded successfully")
            logger.info(f"   Goal: {task_goal}")
            logger.info(f"   Family: {metadata.get('family', 'unknown')}")
            logger.info(f"   Complexity: {metadata.get('complexity', 'N/A')}")
            logger.info(f"   Parameters: {metadata.get('params', {})}")
        except Exception as e:
            logger.error(f"❌ Failed to load task: {e}")
            return False
        
        # Step 3: Setup Portal and initialize Android World environment
        logger.info(f"\n📋 Step 3: Setting up Portal and Android World environment...")
        
        # Initialize Android World evaluator
        evaluator = AndroidWorldEvaluator(device_id=device_serial)
        
        if evaluator.env and task_instance:
            try:
                task_instance.initialize_task(evaluator.env)
                logger.info("✅ Android World task initialized in environment")
            except Exception as e:
                logger.warning(f"⚠️  Failed to initialize task: {e}")
        else:
            logger.warning("⚠️  Android World environment not available")

        # Setup Portal (like in main.py)
        try:
            from execdroid.device.android.setup import setup_portal
            await setup_portal(
                path=None,
                device=device_serial,
                debug=False,
                overlay_visible=False
            )
            logger.info("✅ Portal setup completed")
        except Exception as e:
            logger.warning(f"⚠️  Portal setup failed: {e}")
        
        
        # Step 4: Execute task via library.execute (handles search, selection, and execution)
        logger.info(f"\n📋 Step 4: Executing task via library.execute()...")
        logger.info(f"   Query: '{task_goal}'")
        logger.info(f"   This will automatically:")
        logger.info(f"      1. Search for matching aeps")
        logger.info(f"      2. Select the best aep using LLM")
        logger.info(f"      3. Extract parameters from the query")
        logger.info(f"      4. Execute the aep")
        logger.info(f"      5. Handle errors with optional error correction")
        
        result, token_cost, execution_time = await library.execute(
            query=task_goal,
            enable_error_correction=explorer is not None
        )
        library.export_library()
        
        # Step 5: Analyze execution results
        logger.info("\n📋 Step 5: Analyzing execution results...")
        logger.info(f"   Success: {result.success}")
        logger.info(f"   AEP name: {result.aep_name}")
        logger.info(f"   Successful actions: {len(result.successful_actions) if result.successful_actions else 0}")
        logger.info(f"   Failed action: {result.failed_action if result.failed_action else 'None'}")
        logger.info(f"   Execution time: {execution_time:.2f}s")
        
        if result.error:
            logger.error(f"   Error: {result.error}")
        
        # Step 6: Display action summary
        if result.successful_actions:
            logger.info(f"\n📋 Step 6: Action summary...")
            logger.info(f"   Total successful actions: {len(result.successful_actions)}")
            for i, action in enumerate(result.successful_actions[:5], 1):
                logger.info(f"  ✓ Action {i}: {action.get('action_type', 'N/A')}")
            
            if len(result.successful_actions) > 5:
                logger.info(f"  ... and {len(result.successful_actions) - 5} more actions")
        
        # Step 7: Evaluate with Android World
        logger.info("\n📋 Step 7: Evaluating with Android World...")
        
        # Create agent_result dict compatible with evaluator
        # Combine successful actions and failed action for evaluation
        all_actions = result.successful_actions.copy() if result.successful_actions else []
        if result.failed_action:
            all_actions.append(result.failed_action)
        
        agent_result = {
            'finished': result.success,
            'actions': all_actions,
            'execution_time': execution_time,
            'result_message': result.return_values,
            'success': result.success
        }
        
        evaluation = evaluator.evaluate_task(task_instance, agent_result, metadata)
        logger.info(f"   Evaluation success: {evaluation['success']}")
        logger.info(f"   Evaluation score: {evaluation['evaluation_score']:.3f}")
        logger.info(f"   Number of actions: {evaluation['num_actions']}")
        
        if evaluation.get('error'):
            logger.error(f"   Evaluation error: {evaluation['error']}")
        
        # Step 8: Get execution telemetry
        logger.info("\n📋 Step 8: Execution telemetry...")
        telemetry = library.aep_executor.get_telemetry()
        logger.info(f"   Total executions: {telemetry.get('total_executions', 0)}")
        logger.info(f"   Successful: {telemetry.get('successful_executions', 0)}")
        logger.info(f"   Failed: {telemetry.get('failed_executions', 0)}")
        if telemetry.get('total_executions', 0) > 0:
            logger.info(f"   Success rate: {telemetry.get('success_rate', 0):.2%}")
        
        # Step 9: Cleanup
        logger.info("\n📋 Step 9: Cleaning up resources...")
        evaluator.cleanup()
        logger.info("✅ Cleanup completed")
        
        # Step 10: Save results
        logger.info("\n📋 Step 10: Saving test results...")
        test_results = {
            'task_name': task_name,
            'task_goal': task_goal,
            'family': metadata.get('family', 'unknown'),
            'complexity': metadata.get('complexity', 'N/A'),
            'aep_result': {
                'success': result.success,
                'aep_name': result.aep_name,
                'successful_actions_count': len(result.successful_actions) if result.successful_actions else 0,
                'has_failed_action': bool(result.failed_action),
                'execution_time': execution_time,
                'error': result.error,
                'return_values': result.return_values if hasattr(result, 'return_values') else None
            },
            'evaluation': evaluation,
            'telemetry': telemetry,
            'test_passed': evaluation['success'],
            'token_cost': token_cost
        }
        
        _save_test_results(test_results, test_type="single")
        
        # Final summary
        logger.info("\n" + "=" * 60)
        if evaluation['success']:
            logger.info("✅ TEST PASSED: Android World task completed successfully via ExecDroid")
            logger.info(f"   - Task: {task_name}")
            logger.info(f"   - AEP execution: {'Success' if result.success else 'Failed'}")
            logger.info(f"   - Android World evaluation: {evaluation['evaluation_score']:.3f}")
            logger.info(f"   - Successful actions: {len(result.successful_actions) if result.successful_actions else 0}")
            logger.info(f"   - Execution time: {execution_time:.2f}s")
            logger.info("=" * 60)
            return True
        else:
            logger.error("❌ TEST FAILED: Task did not complete successfully")
            logger.error(f"   AEP result: {result.success}")
            logger.error(f"   Evaluation score: {evaluation['evaluation_score']:.3f}")
            logger.info("=" * 60)
            return False
            
    except Exception as e:
        logger.error(f"\n❌ TEST FAILED with exception: {str(e)}")
        logger.exception("Exception details:")
        logger.info("=" * 60)
        return False


async def test_multiple_androidworld_tasks_with_aeps(
    task_names: List[str] = None,
    device_serial: str = "emulator-5554",
    llm_api_key: str = None,
    llm_api_base: str = None,
    llm_model: str = "qwen3-coder-plus",
    timeout_per_task: int = 300,
    explorer: Optional[Explorer] = None,
) -> bool:
    """
    Test multiple Android World tasks using ExecDroid execution.
    
    Args:
        task_names: List of task names to test
        device_serial: Android device serial number
        llm_api_key: API key for LLM service
        llm_api_base: Base URL for LLM API
        llm_model: Model name to use
        timeout_per_task: Timeout per task in seconds
        
    Returns:
        bool: True if majority of tests passed, False otherwise
    """
    logger.info("=" * 60)
    logger.info("Starting Multiple Android World Tasks with ExecDroid")
    logger.info("=" * 60)
    
    if task_names is None:
        task_names = [
            "ContactsAddContact",
            "SimpleCalculatorEvaluate",
            "ClockStopWatchRunning"
        ]
    
    try:
        # Step 1: Initialize components
        logger.info("\n📋 Step 1: Initializing components...")
        library = AEPLibrary(
            device_serial=device_serial,
            llm_api_base=llm_api_base,
            llm_api_key=llm_api_key,
            llm_model=llm_model,
            explorer=explorer,
        )
        task_loader = AndroidWorldTaskLoader()
        evaluator = AndroidWorldEvaluator(device_id=device_serial)
        result_reporter = AndroidWorldResultReporter()
        
        logger.info(f"✅ Components initialized")
        logger.info(f"   Tasks to run: {len(task_names)}")
        
        # Step 2: Process each task
        results = []
        
        for i, task_name in enumerate(task_names, 1):
            logger.info(f"\n{'='*60}")
            logger.info(f"Task {i}/{len(task_names)}: {task_name}")
            logger.info(f"{'='*60}")
            
            try:
                # Load task
                task_goal, task_instance, metadata = task_loader.get_task(task_name)
                logger.info(f"📋 Loaded task: {task_goal}")
                
                # Initialize Android World task
                if evaluator.env and task_instance:
                    task_instance.initialize_task(evaluator.env)
                
                # Execute using library.execute (handles search, selection, and execution)
                logger.info(f"🔍 Executing task with library.execute(): '{task_goal}'")
                result, token_cost, execution_time = await library.execute(
                    query=task_goal,
                    enable_error_correction=explorer is not None
                )
                
                # Evaluate
                # Combine successful actions and failed action for evaluation
                all_actions = result.successful_actions.copy() if result.successful_actions else []
                if result.failed_action:
                    all_actions.append(result.failed_action)
                
                agent_result = {
                    'finished': result.success,
                    'actions': all_actions,
                    'execution_time': result.execution_time,
                    'success': result.success
                }
                
                evaluation = evaluator.evaluate_task(task_instance, agent_result, metadata)
                
                # Record result
                task_result = {
                    'task_name': task_name,
                    'family': metadata.get('family', 'unknown'),
                    'task_goal': task_goal,
                    'metadata': metadata,
                    'aep_result': {
                        'success': result.success,
                        'successful_actions_count': len(result.successful_actions) if result.successful_actions else 0,
                        'execution_time': result.execution_time
                    },
                    'evaluation': evaluation,
                    'success': evaluation['success']
                }
                
                results.append(task_result)
                
                # Print status
                status = "✅" if evaluation['success'] else "❌"
                logger.info(f"{status} {task_name} - Score: {evaluation['evaluation_score']:.3f}")
                
            except Exception as e:
                logger.error(f"❌ Failed to process {task_name}: {e}")
                results.append({
                    'task_name': task_name,
                    'success': False,
                    'error': str(e)
                })
        
        # Step 3: Generate summary
        logger.info("\n" + "=" * 60)
        logger.info("SUMMARY")
        logger.info("=" * 60)
        
        total_tasks = len(results)
        successful_tasks = sum(1 for r in results if r.get('success', False))
        success_rate = successful_tasks / total_tasks if total_tasks > 0 else 0.0
        
        logger.info(f"   Total tasks: {total_tasks}")
        logger.info(f"   Successful: {successful_tasks}")
        logger.info(f"   Failed: {total_tasks - successful_tasks}")
        logger.info(f"   Success rate: {success_rate:.1%}")
        
        # Individual results
        logger.info(f"\n📊 Individual results:")
        for i, result in enumerate(results, 1):
            status = "✅" if result['success'] else "❌"
            score = result.get('evaluation', {}).get('evaluation_score', 0)
            logger.info(f"  {status} {i}. {result['task_name']} - Score: {score:.3f}")
        
        # Step 4: Cleanup
        logger.info("\n📋 Cleaning up resources...")
        evaluator.cleanup()
        logger.info("✅ Cleanup completed")
        
        # Step 5: Save results
        logger.info("\n📋 Step 5: Saving test results...")
        test_results = {
            'task_names': task_names,
            'total_tasks': total_tasks,
            'successful_tasks': successful_tasks,
            'failed_tasks': total_tasks - successful_tasks,
            'success_rate': success_rate,
            'task_results': results,
            'telemetry': library.aep_executor.get_telemetry(),
            'test_passed': success_rate > 0.5
        }
        
        _save_test_results(test_results, test_type="multiple")
        
        # Final result
        logger.info("\n" + "=" * 60)
        if success_rate > 0.5:
            logger.info("✅ TEST PASSED: Majority of tasks completed successfully")
            logger.info("=" * 60)
            return True
        else:
            logger.error("❌ TEST FAILED: Most tasks did not complete successfully")
            logger.info("=" * 60)
            return False
            
    except Exception as e:
        logger.error(f"\n❌ TEST FAILED with exception: {str(e)}")
        logger.exception("Exception details:")
        logger.info("=" * 60)
        return False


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
                       help='Timeout per task in seconds (default: 300)')

    parser.add_argument("--explorer", choices=["droidrun"], default=None,
                        help="Optional failure-recovery Explorer (default: reuse only)")
    parser.add_argument("--explorer-config", default="./config/config.yaml",
                        help="DroidRun configuration when --explorer droidrun is selected")
    return parser.parse_args()


def main():
    """Run the benchmark CLI."""
    # Parse command line arguments
    args = parse_arguments()

    # Set up logging - suppress verbose Android World logs
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Suppress verbose Android World (absl) logs to match main.py behavior
    logging.getLogger('absl').setLevel(logging.WARNING)
    
    # Use command line arguments or default values
    device_serial = args.device
    timeout = args.timeout
    llm_model = os.environ.get("EXECDROID_LLM_MODEL")
    llm_api_key = os.environ.get("EXECDROID_API_KEY") or os.environ.get("OPENAI_API_KEY")
    llm_api_base = os.environ.get("EXECDROID_API_BASE") or None
    if not llm_model or not llm_api_key:
        raise SystemExit("Set EXECDROID_LLM_MODEL and EXECDROID_API_KEY (or OPENAI_API_KEY).")

    explorer = None
    if args.explorer == "droidrun":
        from integrations.droidrun import DroidRunExplorer
        explorer = DroidRunExplorer(args.explorer_config, device_serial=device_serial)

    success = True

    if args.task:
        # Run a single task specified by command line
        logger.info(f"🎯 Running single task: {args.task}")
        success = asyncio.run(test_androidworld_with_aep_library(
            task_name=args.task,
            device_serial=device_serial,
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model,
            timeout=timeout,
            explorer=explorer,
        ))
    elif args.tasks_file:
        # Load tasks from file
        try:
            task_file = Path(args.tasks_file)
            if args.tasks_file == "tasks.json" and not task_file.exists():
                task_file = Path(__file__).resolve().parent / "task_sets" / "supported_tasks.json"
            task_list = load_tasks_from_file(str(task_file))
            logger.info(f"🎯 Running {len(task_list)} tasks from file: {args.tasks_file}")
            success = asyncio.run(test_multiple_androidworld_tasks_with_aeps(
                task_names=task_list,
                device_serial=device_serial,
                llm_api_key=llm_api_key,
                llm_api_base=llm_api_base,
                llm_model=llm_model,
                timeout_per_task=timeout,
                explorer=explorer,
            ))
        except Exception as e:
            logger.error(f"❌ Failed to load tasks from file: {e}")
            sys.exit(1)
    elif args.tasks:
        # Run multiple tasks specified by command line
        logger.info(f"🎯 Running multiple tasks: {args.tasks}")
        success = asyncio.run(test_multiple_androidworld_tasks_with_aeps(
            task_names=args.tasks,
            device_serial=device_serial,
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model,
            timeout_per_task=timeout,
            explorer=explorer,
        ))
    else:
        # Default: run a single task with default value
        logger.info("🎯 Running default task: ContactsAddContact")
        success = asyncio.run(test_androidworld_with_aep_library(
            task_name="ContactsAddContact",
            device_serial=device_serial,
            llm_api_key=llm_api_key,
            llm_api_base=llm_api_base,
            llm_model=llm_model,
            timeout=timeout,
            explorer=explorer,
        ))

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()

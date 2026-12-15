"""Evaluator for Android World tasks using Open-AutoGLM results."""

import sys
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import time
import re

# Add android_world to path
android_world_path = os.path.abspath(os.environ.get('ANDROID_WORLD_PATH', str(Path(__file__).resolve().parents[2] / ".deps" / "android_world")))
if android_world_path not in sys.path:
    sys.path.insert(0, android_world_path)

try:
    from android_world.env import env_launcher
    from android_world.env import interface
except ImportError as e:
    print(f"Warning: Could not import Android World environment modules: {e}")
    env_launcher = None
    interface = None


class AndroidWorldEvaluator:
    """Evaluates Open-AutoGLM task execution using Android World evaluation logic."""
    
    def __init__(self, device_id: str = "5554", adb_path: Optional[str] = None):
        """
        Initialize the evaluator.
        
        Args:
            device_id: Android device ID (console port)
            adb_path: Path to adb executable
        """
        self.device_id = device_id
        # Use default ADB path if none provided
        if env_launcher and hasattr(env_launcher, 'android_world_controller'):
            from android_world.env import android_world_controller
            self.adb_path = adb_path or android_world_controller.DEFAULT_ADB_PATH
        else:
            self.adb_path = adb_path or "adb"  # fallback to system adb
        self.env = None
        self._information_retrieval_base = self._load_information_retrieval_base()
        self._setup_environment()

    def _load_information_retrieval_base(self):
        """Lazily load the InformationRetrieval base class when available."""
        try:
            from android_world.task_evals.information_retrieval import information_retrieval
            return information_retrieval.InformationRetrieval
        except Exception:
            return None
    
    def _setup_environment(self):
        """Setup Android World environment for evaluation."""
        if env_launcher is None:
            print("Warning: Android World environment not available")
            return
        
        try:
            # Setup environment similar to Android World's approach
            if self.device_id.startswith("emulator-"):
                console_port = int(self.device_id.split("-")[-1])
            else:
                console_port = int(self.device_id)
            
            self.env = env_launcher.load_and_setup_env(
                console_port=console_port,
                emulator_setup=False,  # Don't perform setup during evaluation
                adb_path=self.adb_path,
            )
            print(f"Android World environment initialized for device {self.device_id}")
            
        except Exception as e:
            print(f"Warning: Failed to setup Android World environment: {e}")
            self.env = None
    
    def evaluate_task(self, 
                     task_instance: Any, 
                     agent_result: Dict[str, Any],
                     metadata: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evaluate a task using Android World's evaluation logic.
        
        Args:
            task_instance: Android World task instance
            agent_result: Result from Open-AutoGLM agent execution
            metadata: Task metadata
            
        Returns:
            Evaluation result dictionary
        """
        evaluation_result = {
            'task_name': metadata.get('task_name', 'unknown'),
            'success': False,
            'evaluation_score': 0.0,
            'error': None,
            'evaluation_details': {},
            'execution_time': agent_result.get('execution_time', 0),
            'num_actions': len(agent_result.get('actions', [])),
            'agent_finished': agent_result.get('finished', False)
        }
        
        if not self.env:
            evaluation_result['error'] = "⚠️ Android World environment not available"
            return evaluation_result
        
        if not task_instance:
            evaluation_result['error'] = "Task instance not available"
            return evaluation_result
        
        try:
            # DON'T re-initialize the task - this would reset the environment state
            # The task should already be initialized and the agent has completed its actions
            # We just need to evaluate the current state
            
            # Wait a moment for the environment to stabilize after agent actions
            time.sleep(5)

            # For information_retrieval tasks, the evaluator expects the agent's
            # final answer in env.interaction_cache. Open-AutoGLM currently keeps
            # the answer in agent_result, so inject it before running the task
            # evaluator when the cache is empty.
            print(f"{metadata.get('family')}")
            if self._is_information_retrieval_task(task_instance, metadata):
                print(f"{agent_result.get('result_message', 'Task completed')}")
                self._populate_interaction_cache_if_needed(agent_result)
            
            # Use Android World's evaluation logic on the current state
            success_score = task_instance.is_successful(self.env)
            
            # Android World returns different types of success indicators
            if isinstance(success_score, bool):
                evaluation_result['success'] = success_score
                evaluation_result['evaluation_score'] = 1.0 if success_score else 0.0
            elif isinstance(success_score, (int, float)):
                evaluation_result['success'] = success_score > 0
                evaluation_result['evaluation_score'] = float(success_score)
            else:
                # Handle other return types
                evaluation_result['success'] = bool(success_score)
                evaluation_result['evaluation_score'] = 1.0 if success_score else 0.0
            
            # Get additional evaluation details if available
            evaluation_details = self._get_evaluation_details(task_instance, self.env)
            evaluation_result['evaluation_details'] = evaluation_details
            
            print(f"📏 Evaluation result for {metadata.get('task_name', 'unknown')}: "
                  f"Success={evaluation_result['success']}, Score={evaluation_result['evaluation_score']}")
            
        except Exception as e:
            evaluation_result['error'] = f"Evaluation failed: {str(e)}"
            print(f"Error evaluating task {metadata.get('task_name', 'unknown')}: {e}")
            import traceback
            traceback.print_exc()
        
        return evaluation_result

    def _populate_interaction_cache_if_needed(self, agent_result: Dict[str, Any]) -> None:
        """Inject agent's final answer into env.interaction_cache for IR tasks."""
        if not hasattr(self.env, 'interaction_cache'):
            return
        
        current_cache = getattr(self.env, 'interaction_cache', '')
        if current_cache:
            return  # Respect any answer already recorded by the environment
        
        # Log raw agent result for debugging (may be False/None when missing)
        raw_result_message = agent_result.get('result_message', 'Task completed')
        print(f"📝 Agent result: {raw_result_message}")

        def _coerce_answer(value: Any) -> Optional[str]:
            """Normalize potential answer values to a non-empty string."""
            if isinstance(value, str):
                value = value.strip()
                return value if value else None
            if isinstance(value, dict):
                for key in ('answer', 'manager_answer', 'final_answer', 'result_message', 'reason', 'message', 'response'):
                    nested = _coerce_answer(value.get(key))
                    if nested:
                        return nested
                return None
            if value is None or isinstance(value, bool):
                return None
            value = str(value).strip()
            return value if value else None

        # Prefer explicit answer fields, fall back to nested result containers
        answer_fields = ['answer', 'manager_answer', 'final_answer', 'result_message', 'reason', 'message']
        answer_text = None
        for field in answer_fields:
            answer_text = _coerce_answer(agent_result.get(field))
            if answer_text:
                break
        
        # Check common nested containers if top-level fields are empty
        if not answer_text:
            for container_key in ('result', 'response', 'output'):
                answer_text = _coerce_answer(agent_result.get(container_key))
                if answer_text:
                    break
        
        if answer_text:
            plain_answer = self._extract_plain_answer(answer_text)
            if not plain_answer:
                return
            try:
                self.env.interaction_cache = plain_answer
            except Exception:
                pass

    def _is_information_retrieval_task(self, task_instance: Any, metadata: Dict[str, Any]) -> bool:
        """Detect whether a task should use information retrieval evaluation flow."""
        family = metadata.get('family')
        if family == 'information_retrieval':
            return True
        if self._information_retrieval_base and isinstance(task_instance, self._information_retrieval_base):
            return True
        task_class = getattr(task_instance, '__class__', None)
        task_class_name = metadata.get('task_class') or (task_class.__name__ if task_class else '')
        return bool(task_class_name and task_class_name.lower().startswith('informationretrieval'))

    def _extract_plain_answer(self, text: str) -> str:
        """Extract plain answer content from tagged manager output."""
        if not text:
            return ""
        
        # Prefer content inside <request_accomplished> or <answer> tags
        match = re.search(
            r'<(?:request_accomplished|answer)[^>]*>(.*?)</(?:request_accomplished|answer)>',
            text,
            flags=re.DOTALL | re.IGNORECASE,
        )
        if match:
            return match.group(1).strip()
        
        # Fallback: strip other tags and collapse whitespace
        cleaned = re.sub(r'<[^>]+>', ' ', text)
        cleaned = ' '.join(cleaned.split())
        return cleaned.strip()
    
    def _get_evaluation_details(self, task_instance: Any, env: Any) -> Dict[str, Any]:
        """
        Get additional evaluation details from the task instance.
        
        Args:
            task_instance: Android World task instance
            env: Android World environment
            
        Returns:
            Dictionary with evaluation details
        """
        details = {}
        
        try:
            # Try to get additional information from the task
            if hasattr(task_instance, 'get_evaluation_details'):
                details.update(task_instance.get_evaluation_details(env))
            
            # Get current screen state
            if hasattr(env, 'get_state'):
                state = env.get_state()
                details['final_screen_elements'] = len(state.ui_elements) if hasattr(state, 'ui_elements') else 0
            
            # Get task-specific metrics if available
            if hasattr(task_instance, 'complexity'):
                details['task_complexity'] = task_instance.complexity
            
            if hasattr(task_instance, 'goal'):
                details['task_goal'] = str(task_instance.goal)
                
        except Exception as e:
            details['details_error'] = str(e)
        
        return details
    
    def evaluate_task_suite(self, 
                           task_results: List[Tuple[Any, Dict[str, Any], Dict[str, Any]]]) -> Dict[str, Any]:
        """
        Evaluate a suite of tasks.
        
        Args:
            task_results: List of (task_instance, agent_result, metadata) tuples
            
        Returns:
            Aggregated evaluation results
        """
        suite_results = {
            'total_tasks': len(task_results),
            'successful_tasks': 0,
            'failed_tasks': 0,
            'error_tasks': 0,
            'success_rate': 0.0,
            'average_score': 0.0,
            'total_actions': 0,
            'total_execution_time': 0.0,
            'task_results': [],
            'summary_by_family': {},
            'summary_by_complexity': {}
        }
        
        total_score = 0.0
        
        for task_instance, agent_result, metadata in task_results:
            # Evaluate individual task
            eval_result = self.evaluate_task(task_instance, agent_result, metadata)
            suite_results['task_results'].append(eval_result)
            
            # Update aggregated statistics
            if eval_result['error']:
                suite_results['error_tasks'] += 1
            elif eval_result['success']:
                suite_results['successful_tasks'] += 1
            else:
                suite_results['failed_tasks'] += 1
            
            total_score += eval_result['evaluation_score']
            suite_results['total_actions'] += eval_result['num_actions']
            suite_results['total_execution_time'] += eval_result['execution_time']
            
            # Update family-based statistics
            family = metadata.get('family', 'unknown')
            if family not in suite_results['summary_by_family']:
                suite_results['summary_by_family'][family] = {
                    'total': 0, 'successful': 0, 'failed': 0, 'error': 0
                }
            
            family_stats = suite_results['summary_by_family'][family]
            family_stats['total'] += 1
            if eval_result['error']:
                family_stats['error'] += 1
            elif eval_result['success']:
                family_stats['successful'] += 1
            else:
                family_stats['failed'] += 1
            
            # Update complexity-based statistics
            complexity = metadata.get('complexity', 1.0)
            complexity_bucket = self._get_complexity_bucket(complexity)
            if complexity_bucket not in suite_results['summary_by_complexity']:
                suite_results['summary_by_complexity'][complexity_bucket] = {
                    'total': 0, 'successful': 0, 'failed': 0, 'error': 0
                }
            
            complexity_stats = suite_results['summary_by_complexity'][complexity_bucket]
            complexity_stats['total'] += 1
            if eval_result['error']:
                complexity_stats['error'] += 1
            elif eval_result['success']:
                complexity_stats['successful'] += 1
            else:
                complexity_stats['failed'] += 1
        
        # Calculate final statistics
        if suite_results['total_tasks'] > 0:
            suite_results['success_rate'] = suite_results['successful_tasks'] / suite_results['total_tasks']
            suite_results['average_score'] = total_score / suite_results['total_tasks']
        
        # Calculate success rates for each family
        for family_stats in suite_results['summary_by_family'].values():
            if family_stats['total'] > 0:
                family_stats['success_rate'] = family_stats['successful'] / family_stats['total']
        
        # Calculate success rates for each complexity bucket
        for complexity_stats in suite_results['summary_by_complexity'].values():
            if complexity_stats['total'] > 0:
                complexity_stats['success_rate'] = complexity_stats['successful'] / complexity_stats['total']
        
        return suite_results
    
    def _get_complexity_bucket(self, complexity: float) -> str:
        """
        Get complexity bucket for a given complexity score.
        
        Args:
            complexity: Task complexity score
            
        Returns:
            Complexity bucket string
        """
        if complexity <= 1.0:
            return 'low'
        elif complexity <= 2.0:
            return 'medium'
        else:
            return 'high'
    
    def cleanup(self):
        """Clean up resources with proper gRPC server shutdown handling."""
        if self.env:
            try:
                # Give pending gRPC operations time to complete
                print("🧹 Cleaning up Android World environment...")
                time.sleep(2)
                
                # Close the environment if it has a close method
                if hasattr(self.env, 'close'):
                    self.env.close()
                    print("✅ Android World environment closed")
                
                # Wait a bit more for gRPC server to fully shut down
                time.sleep(1)
                
            except Exception as e:
                print(f"⚠️ Warning: Error during cleanup: {e}")
                # Don't let cleanup errors propagate
                import traceback
                if "cannot schedule new futures after shutdown" not in str(e):
                    traceback.print_exc()
            finally:
                self.env = None

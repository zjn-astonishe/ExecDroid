"""
Trajectory data loading and parsing utilities.

This module provides tools for:
- Loading trajectory data from recorded sessions
- Parsing UI states and action sequences
- Mapping actions to UI elements
"""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Tuple
from PIL import Image

from execdroid.trajectory.actions import Action, SubGoal
from execdroid.utils.ocr import OCRTextExtractor

# Configure logging
logger = logging.getLogger(__name__)


class TrajectoryLoader:
    """Load and parse trajectory data from a directory.
    
    Attributes:
        trajectory_dir: Root directory containing trajectory files
        macro_path: Path to macro.json file
        trajectory_path: Path to trajectory.json file
        ui_states_dir: Directory containing UI state snapshots
        screenshots_dir: Directory containing screenshot images
        ocr_extractor: OCR text extractor instance
    """
    
    def __init__(self, trajectory_dir: Path, use_ocr: bool = False):
        """Initialize loader with trajectory directory.
        
        Args:
            trajectory_dir: Path to the trajectory directory
            use_ocr: Whether to use OCR for missing text extraction
            
        Raises:
            FileNotFoundError: If trajectory directory doesn't exist
        """
        self.trajectory_dir = Path(trajectory_dir)
        if not self.trajectory_dir.exists():
            raise FileNotFoundError(f"Trajectory directory not found: {trajectory_dir}")
        
        self.trajectory_path = self.trajectory_dir / "trajectory.json"
        self.macro_path = self.trajectory_dir / "macro.json"
        self.ui_states_dir = self.trajectory_dir / "ui_states"
        self.screenshots_dir = self.trajectory_dir / "screenshots"
        
        # Initialize OCR extractor
        self.ocr_extractor = OCRTextExtractor(use_ocr=use_ocr)
        
        # Load macro.json to get ui_state_index for each action
        self.macro_actions = self._load_macro()
    
    def _load_macro(self) -> List[Dict[str, Any]]:
        """Load macro.json containing action metadata including ui_state_index.
        
        Returns:
            List of macro actions with ui_state_index
        """
        if not self.macro_path.exists():
            logger.warning(f"Macro file not found: {self.macro_path}, will use fallback UI state indexing")
            return []
        
        try:
            with open(self.macro_path, 'r', encoding='utf-8') as f:
                macro_data = json.load(f)
                return macro_data.get('actions', [])
        except json.JSONDecodeError as e:
            logger.warning(f"Invalid JSON in macro file: {e}, will use fallback UI state indexing")
            return []
        except Exception as e:
            logger.warning(f"Error loading macro file: {e}, will use fallback UI state indexing")
            return []
    
    def get_goal(self, trajectory: Dict[str, Any]) -> str:
        """Extract the main goal from trajectory data."""
        return trajectory.get('goal', 'Unknown Goal')

    def load_trajectory(self) -> List[Dict[str, Any]]:
        """Load trajectory.json containing execution events.
        
        Returns:
            List of trajectory events
            
        Raises:
            FileNotFoundError: If trajectory.json doesn't exist
            json.JSONDecodeError: If trajectory.json is invalid
        """
        try:
            with open(self.trajectory_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.warning(f"Trajectory file not found: {self.trajectory_path}")
            return []
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in trajectory file: {e}")
            raise
    
    def load_ui_state(self, step: int, use_ocr: bool = True) -> Dict[str, Any]:
        """Load a specific UI state snapshot and optionally fill missing text with OCR.
        
        Args:
            step: Step number (used to construct filename)
            use_ocr: Whether to use OCR to fill missing text
            
        Returns:
            Dict for UI state, empty if file doesn't exist
        """
        ui_state_path = self.ui_states_dir / f"{step:04d}.json"
        if not ui_state_path.exists():
            return {}
        
        try:
            with open(ui_state_path, 'r', encoding='utf-8') as f:
                ui_state_data = json.load(f)
            
            # Use OCR to fill missing text if enabled and screenshot exists
            if use_ocr and self.ocr_extractor.use_ocr:
                screenshot_path = self.screenshots_dir / f"{step:04d}.png"
                if screenshot_path.exists():
                    try:
                        screenshot = Image.open(screenshot_path)
                        a11y_tree = ui_state_data.get("a11y_tree", [])
                        if a11y_tree:
                            # Fill missing text using OCR
                            self.ocr_extractor.fill_missing_text(a11y_tree, screenshot)
                            logger.debug(f"Applied OCR text extraction to UI state {step}")
                    except Exception as e:
                        logger.warning(f"Failed to apply OCR for step {step}: {e}")
            
            return ui_state_data
        except json.JSONDecodeError as e:
            logger.warning(f"Invalid JSON in UI state {step}: {e}")
            return {}
    
    def load_all_ui_states(self) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """Load all UI state snapshots in sequence.
        
        Returns:
            Tuple of (list of UI states, final UI state)
        """
        ui_states = []
        
        # Determine max steps by checking directory
        if self.ui_states_dir.exists():
            ui_files = sorted(self.ui_states_dir.glob("*.json"))
            max_steps = len(ui_files) - 1
            logger.debug(f"Found {max_steps} UI state files")
        else:
            logger.warning(f"UI states directory not found: {self.ui_states_dir}")
            return ui_states, []
        
        for step in range(max_steps):
            ui_state = self.load_ui_state(step)
            ui_states.append(ui_state)

        final_ui_state = self.load_ui_state(max_steps)
        
        return ui_states, final_ui_state.get("a11y_tree", [])

    def map_action_to_ui_element(self, action_dict: Dict[str, Any], ui_state: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Map action's element_index to UI element's resourceId, className, and text.
        
        Args:
            action_dict: Action dictionary
            ui_state: List of UI elements
            
        Returns:
            Updated action dictionary with mapped UI element information
        """
        # Map the raw action format to our Action class fields
        element_index = action_dict.get('index')
        mapped_action_dict = {
            'action_type': action_dict.get('action', ''),
            'resource_id': '',
            'class_name': '',
            'content': '',
            'state': '',
            'input_text': '',
            'clear': '',
            'package': '',
            'coordinate1': '',
            'coordinate2': '',
            'duration': '',
            'button': '',
        }
            
        action = Action.from_dict(mapped_action_dict)
        if action.action_type == 'open_app':
            action.package = action_dict.get('text', '')
        if action.action_type == 'swipe':
            action.coordinate1 = action_dict.get('coordinate', [])
            action.coordinate2 = action_dict.get('coordinate2', [])
            action.duration = action_dict.get('duration', 1.0)
        if action.action_type == 'system_button':
            action.button = action_dict.get('button', '')
        if action.action_type == 'wait':
            action.duration = action_dict.get('duration', 1.0)
        if action.action_type == 'type':
            action.clear = action_dict.get('clear', '')
            action.input_text = action_dict.get('text', '')

        # Only process if element_index is present
        if element_index is None:
            logger.debug("Action has no element_index")
            return action.to_dict()
        
        # Find element with matching index in provided ui_state
        target_element = None
        for element in ui_state:
            if element.get('index') == element_index:
                target_element = element
                break
        
        if target_element:
            # Update action object with UI element information
            action.resource_id = target_element.get('resourceId', '')
            action.class_name = target_element.get('className', '')
            # Only update element_text if not already set
            if not action.content:
                if target_element.get("hint", "") != "":
                    action.content = target_element.get('hint', '') + '|' + target_element.get('text', '')
                else:
                    action.content = target_element.get('text', '')
            action.state = target_element.get('state_desc', '')
        
        return action.to_dict()
    
    def load_subgoals(self, events: List[Dict[str, Any]], ui_states: List[Dict[str, Any]]) -> List[SubGoal]:
        """
        Combine subgoal in trajectory and action in macro.
        
        Args:
            events: events in trajectory. 
            ui_states: ui_states in trajectory.
            
        Returns:
            subgoals: subgoal list with descriptions and corresponding actions.
        """
        subgoals = []
        
        # Build mapping from executor actions to macro actions (skipping input_text)
        macro_to_executor_map = []
        if self.macro_actions:
            for i, macro_action in enumerate(self.macro_actions):
                action_type = macro_action.get('action_type', '')
                if action_type != 'input_text':
                    macro_to_executor_map.append(i)
        
        executor_action_index = 0
        subgoal_thought = ""

        for step in events:
            if isinstance(step, dict):
                if step.get('type') == 'ManagerPlanDetailsEvent':
                    subgoal_thought = step.get('thought', '')
                if step.get('type') == 'ExecutorContextEvent':
                    subgoal_description = step.get('subgoal', '')
                    if subgoal_description:
                        if self.macro_actions and executor_action_index < len(macro_to_executor_map):
                            macro_idx = macro_to_executor_map[executor_action_index]
                            ui_index = self.macro_actions[macro_idx].get('ui_state_index', len(subgoals))
                        else:
                            ui_index = len(subgoals)
                        
                        current_ui_state = ui_states[ui_index].get("a11y_tree", []) if ui_index < len(ui_states) else []
                        
                        app_state = {
                            'screen_width': ui_states[ui_index].get("width", 0) if ui_index < len(ui_states) else 0,
                            'screen_height': ui_states[ui_index].get("height", 0) if ui_index < len(ui_states) else 0,
                            'package_name': '',
                            'activity_name': '',
                            'ui_state': current_ui_state
                        }
                        
                        subgoals.append(SubGoal(
                            thought=subgoal_thought,
                            description=subgoal_description, 
                            action=None, 
                            app_state=app_state
                        ))
                        
                elif step.get('type') == 'ExecutorActionResultEvent':
                    action = step.get('action', '')
                    if action and subgoals:
                        if isinstance(action, dict):
                            if self.macro_actions and executor_action_index < len(macro_to_executor_map):
                                macro_idx = macro_to_executor_map[executor_action_index]
                                ui_index = self.macro_actions[macro_idx].get('ui_state_index', len(subgoals) - 1)
                                logger.debug(f"Executor action {executor_action_index} -> Macro action {macro_idx} -> ui_state[{ui_index}]")
                            else:
                                ui_index = len(subgoals) - 1
                                logger.debug(f"Using fallback ui_state_index={ui_index} for executor action {executor_action_index}")
                            
                            action = self.map_action_to_ui_element(action, ui_states[ui_index].get("a11y_tree", []))
                        
                        executor_action_index += 1
                        
                        latest_subgoal = subgoals[-1]
                        
                        package_name = step.get('package_name', '')
                        activity_name = step.get('activity_name', '')
                        latest_subgoal.app_state['package_name'] = package_name
                        latest_subgoal.app_state['activity_name'] = activity_name
                        
                        if latest_subgoal.action is not None:
                            existing_action = latest_subgoal.action
                            
                            if isinstance(existing_action, list):
                                latest_subgoal.action = existing_action + [action]
                            else:
                                latest_subgoal.action = [existing_action, action]
                        else:
                            latest_subgoal.action = action
        
        return subgoals


    def load_memory(self) -> Dict[str, Any]:
        """Load memory.json containing execution context and results.
        
        Returns:
            Dict containing memory data, empty if file doesn't exist
        """
        memory_path = self.trajectory_dir / "memory.json"
        if not memory_path.exists():
            logger.debug(f"Memory file not found: {memory_path}")
            return {}
        
        try:
            with open(memory_path, 'r', encoding='utf-8') as f:
                memory_data = json.load(f)
            
            return memory_data
        except json.JSONDecodeError as e:
            logger.warning(f"Invalid JSON in memory file: {e}")
            return {}
        except Exception as e:
            logger.warning(f"Error loading memory file: {e}")
            return {}

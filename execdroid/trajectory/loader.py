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

from execdroid.trajectory.actions import Action
from execdroid.core.condition import AEPCondition, ScreenCondition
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
        self.script_ui_elements = []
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
    
    def load_action_examples(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract one example per recorded action, in execution order.

        The explorer's context text is descriptive evidence, not an execution
        unit. No semantic grouping, task decomposition or model call is made.
        Preserve the existing macro-to-action alignment convention (typing's
        auxiliary input_text macro entries are skipped).
        """
        examples = []
        macro_actions = [action for action in self.macro_actions
                         if action.get("action_type") != "input_text"]
        action_index = 0
        description = ""
        snapshots = {}
        read_screens = {}
        for event in events:
            if not isinstance(event, dict):
                continue
            if event.get("type") == "ExecutorContextEvent":
                # Legacy DroidRun field, retained for trajectory compatibility.
                description = event.get("subgoal") or ""
            elif event.get("type") == "ExecutorActionResultEvent":
                action = event.get("action")
                if not isinstance(action, dict) or not action.get("action"):
                    continue
                # Invalid JSON is not a recorded device action and has no macro.
                if action["action"] == "invalid":
                    continue
                if action_index < len(macro_actions):
                    ui_index = macro_actions[action_index].get("ui_state_index", action_index)
                else:
                    ui_index = action_index
                action_index += 1
                if isinstance(ui_index, int) and not isinstance(ui_index, bool) and ui_index >= 0:
                    if ui_index not in snapshots:
                        snapshots[ui_index] = self.load_ui_state(ui_index)
                    tree = snapshots[ui_index].get("a11y_tree") or []
                    if action["action"] != "open_app":
                        read_screens[ui_index] = snapshots[ui_index]
                else:
                    tree = []
                examples.append({
                    "description": description or event.get("summary") or "",
                    "action": self.map_action_to_ui_element(action, tree),
                })
        self.script_ui_elements = self._read_locators(read_screens.values(), examples)
        return examples

    @staticmethod
    def _read_locators(snapshots, examples):
        """Collect text locators once per compilation, without copying screen values."""
        seen = {(e["action"].get("resource_id"), e["action"].get("class_name"))
                for e in examples if isinstance(e.get("action"), dict)}
        locators = []
        for snapshot in snapshots:
            for node in snapshot.get("a11y_tree") or []:
                if not isinstance(node, dict) or not (node.get("text") or node.get("hint")):
                    continue
                rid, cls = node.get("resourceId"), node.get("className")
                if not all(isinstance(v, str) and v.strip() for v in (rid, cls)):
                    continue
                if (rid, cls) not in seen:
                    seen.add((rid, cls))
                    locators.append({"resource_id": rid, "class_name": cls})
        return locators

    @staticmethod
    def load_application_info(events: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Collect observed application identifiers independently of examples."""
        app = {"package_name": [], "activity_name": []}
        for event in events:
            if not isinstance(event, dict) or event.get("type") != "ExecutorActionResultEvent":
                continue
            for key, values in app.items():
                value = event.get(key)
                if isinstance(value, str) and value and value not in values:
                    values.append(value)
        return app

    @staticmethod
    def _condition_from_snapshot(snapshot: Dict[str, Any], events=(), launched_package=None):
        """Use snapshot identity first; recover legacy identity only with corroboration."""
        tree = snapshot.get("a11y_tree")
        width, height = snapshot.get("width"), snapshot.get("height")
        if not isinstance(tree, list) or not tree or not all(
                isinstance(value, (int, float)) and value > 0 for value in (width, height)):
            return None
        phone = snapshot.get("phone_state") or {}
        if not isinstance(phone, dict):
            phone = {}
        package = snapshot.get("package_name") or phone.get("packageName")
        activity = snapshot.get("activity_name") or phone.get("currentApp")

        # Legacy DroidRun snapshots omit phone_state. Resource namespaces
        # corroborate the visible app, but Android framework IDs alone do not.
        # Action-result identity describes the action's starting state, not
        # necessarily the final screen (e.g. open_app or leaving a file picker).
        if not package:
            namespaces = {
                resource_id.split(":id/", 1)[0]
                for element in tree if isinstance(element, dict)
                if isinstance(resource_id := element.get("resourceId"), str)
                and ":id/" in resource_id
            } - {"", "android"}
            if len(namespaces) == 1:
                candidate = next(iter(namespaces))
                if candidate == launched_package or any(
                    isinstance(event, dict)
                    and event.get("type") == "ExecutorActionResultEvent"
                    and event.get("package_name") == candidate
                    for event in events
                ):
                    package = candidate

        # The historical activity_name field holds the app display name
        # (Portal currentApp), not a Java Activity class or an app registry alias.
        # Recover it only from events belonging to the identified package.
        if package and not activity:
            labels = {
                label for event in events if isinstance(event, dict)
                and event.get("type") == "ExecutorActionResultEvent"
                and event.get("package_name") == package
                and isinstance(label := event.get("activity_name"), str)
                and label.strip() and label.lower() != "unknown"
            }
            if len(labels) == 1:
                activity = next(iter(labels))

        return ScreenCondition.from_observation({
            "package_name": package,
            "activity_name": activity,
            "screen_width": width, "screen_height": height, "ui_state": tree,
        })

    def load_boundary_conditions(self) -> AEPCondition:
        """Extract initial and confirmed post-action snapshots without an LLM.

        Legacy snapshots may recover package/display name from matching
        resource namespaces and recorded app identities. Never substitute an
        action's initial state for the final observation. Without a later
        snapshot, leave postcondition unspecified.
        """
        indices = sorted(int(path.stem) for path in self.ui_states_dir.glob("*.json")
                         if path.stem.isdigit())
        if not indices:
            logger.warning("No UI snapshots available for conditions")
            return AEPCondition()
        action_indices = [action.get("ui_state_index") for action in self.macro_actions]
        known_indices = bool(action_indices) and all(
            isinstance(index, int) and not isinstance(index, bool) and index in indices
            for index in action_indices
        )
        initial_index = min(action_indices) if known_indices else indices[0]
        trajectory = self.load_trajectory()
        events = trajectory.get("events", []) if isinstance(trajectory, dict) else []
        if not isinstance(events, list):
            events = []
        precondition = self._condition_from_snapshot(
            self.load_ui_state(initial_index, use_ocr=False), events)
        postcondition = None
        if known_indices and indices[-1] > max(action_indices):
            last_action = self.macro_actions[-1]
            launched_package = (last_action.get("package")
                                if last_action.get("action_type") == "start_app" else None)
            postcondition = self._condition_from_snapshot(
                self.load_ui_state(indices[-1], use_ocr=False), events, launched_package)
        if precondition is None:
            logger.warning("No usable initial observation for precondition")
        if postcondition is None:
            logger.warning("No confirmed post-action observation; postcondition left unspecified")
        return AEPCondition(precondition=precondition, postcondition=postcondition)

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

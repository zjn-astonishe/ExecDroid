"""
Action execution logic for individual UI operations.
"""

import time
import logging
from typing import Any, Dict, List, Optional, Tuple
from PIL import Image
from io import BytesIO

from execdroid.analysis.screen_similarity import ScreenSimilarityComputer
from execdroid.device.android.actions import (
    click,
    long_press,
    open_app,
    swipe,
    system_button,
    type,
    wait,
)

logger = logging.getLogger("ExecDroid.execution.action_executor")


class ActionExecutor:
    """Handles execution of individual UI actions."""
    
    def __init__(self, tools_instance, action_delay: float = 0.5):
        """
        Initialize action executor.
        
        Args:
            tools_instance: Device backend for device interaction
        """
        self.tools_instance = tools_instance
        self.similarity_computer = ScreenSimilarityComputer()
        self.action_delay = action_delay
        

    async def execute_action(
        self, 
        action_dict: dict, 
        a11y_tree: List[Dict[str, Any]]
    ) -> Tuple[bool, str, str, Any, Optional[List[Dict[str, Any]]]]:
        """
        Execute a single action and return result.
        
        Returns:
            Tuple of (success, error, summary, value, refreshed_tree)
        """
        action_type = action_dict.get("action_type", "unknown")
        logger.info(f"Executing action: {action_dict}")
        
        try:
            if action_type == "read":
                return await self._execute_read(action_dict)
            elif action_type == "click":
                return await self._execute_click(action_dict, a11y_tree)
            elif action_type == "long_press":
                return await self._execute_long_press(action_dict, a11y_tree)
            elif action_type == "type":
                return await self._execute_type(action_dict)
            elif action_type == "system_button":
                return await self._execute_system_button(action_dict)
            elif action_type == "swipe":
                return await self._execute_swipe(action_dict)
            elif action_type == "wait":
                return await self._execute_wait(action_dict)
            elif action_type == "open_app":
                return await self._execute_open_app(action_dict)
            else:
                return (
                    False,
                    f"Unknown action type: {action_type}",
                    f"Failed: unknown action '{action_type}'",
                    None,
                    None,
                )

        except Exception as e:
            logger.error(f"Exception during action execution: {e}", exc_info=True)
            return (
                False,
                f"Exception: {str(e)}",
                f"Failed to execute {action_type}: {str(e)}",
                None,
                None,
            )

    async def _execute_read(
        self, 
        action_dict: dict, 
    ) -> Tuple[bool, str, str, Any, Optional[List[Dict[str, Any]]]]:
        """Execute read action to extract text from UI elements."""
        _, _, fresh_a11y_tree, _ = await self.tools_instance.get_state()
        indices = await self._get_index(action_dict, fresh_a11y_tree, is_read=True)
        
        if indices is None or len(indices) == 0:
            return (
                False,
                "Element not found for read action",
                "Failed: read requires valid index",
                None,
                fresh_a11y_tree,
            )
        
        refreshed_tree = fresh_a11y_tree
        texts = []
        content_type = action_dict.get("content_type")
        
        for index in indices:
            if index < 1 or index > len(fresh_a11y_tree):
                logger.warning(f"Invalid index {index} for read, skipping")
                continue
            
            element = fresh_a11y_tree[index - 1]
            logger.info(f"Reading text from element with index {index}, {element}")
            
            if content_type == "text":
                text = element.get("text", "")
            elif content_type == "picture":
                from execdroid.utils.ocr import ocr_extract
                coords = list(map(int, element.get("bounds", "0,0,0,0").split(",")))
                x1, y1, x2, y2 = coords
                success, screenshot_bytes = await self.tools_instance.take_screenshot()
                if isinstance(screenshot_bytes, bytes):
                    screenshot = Image.open(BytesIO(screenshot_bytes))
                text = ocr_extract(screenshot.crop((x1, y1, x2, y2))) or ""
            else:
                text = element.get("text", "")
            
            if element.get("hint", "") != "":
                    text = element.get("hint", "") + "|" + text

            texts.append(text)
        
        logger.info(f"Read {len(texts)} text values: {texts}")
        return True, "", f"Read {len(texts)} text values from elements", texts, refreshed_tree

    async def _execute_click(
        self, 
        action_dict: dict, 
        a11y_tree: List[Dict[str, Any]]
    ) -> Tuple[bool, str, str, Any, Optional[List[Dict[str, Any]]]]:
        """Execute click action on UI element."""
        refreshed_tree = None
        index = await self._get_index(action_dict, a11y_tree)
        
        if action_dict.get("content", "") == "":
            index = None
            
        if index is None:
            logger.info("Element not found in cached state, refreshing...")
            _, _, fresh_a11y_tree, _ = await self.tools_instance.get_state()
            index = await self._get_index(action_dict, fresh_a11y_tree)
            if index is None:
                return False, "Element not found for click action", "Failed: click requires valid index", None, fresh_a11y_tree
            refreshed_tree = fresh_a11y_tree
        else:
            time.sleep(self.action_delay)
        
        if index == -1:
            return True, "", "State already set, no need to click", None, refreshed_tree
            
        await click(index, tools=self.tools_instance)
        return True, "", f"Clicked element at index {index}", None, refreshed_tree

    async def _execute_long_press(
        self, 
        action_dict: dict, 
        a11y_tree: List[Dict[str, Any]]
    ) -> Tuple[bool, str, str, Any, Optional[List[Dict[str, Any]]]]:
        """Execute long press action on UI element."""
        refreshed_tree = None
        index = await self._get_index(action_dict, a11y_tree)
        
        if index is None:
            logger.info("Element not found in cached state, refreshing...")
            _, _, fresh_a11y_tree, _ = await self.tools_instance.get_state()
            index = await self._get_index(action_dict, fresh_a11y_tree)
            if index is None:
                return False, "Element not found for long_press action", "Failed: long_press requires valid index", None, fresh_a11y_tree
            refreshed_tree = fresh_a11y_tree
        else:
            time.sleep(self.action_delay)
        
        if index == -1:
            return True, "", "State already set, no need to long press", None, refreshed_tree
            
        success = await long_press(index, tools=self.tools_instance)
        if success:
            return True, "", f"Long pressed element at index {index}", None, refreshed_tree
        return False, "Long press failed", f"Failed to long press at index {index}", None, refreshed_tree

    async def _execute_type(
        self, 
        action_dict: dict, 
    ) -> Tuple[bool, str, str, Any, Optional[List[Dict[str, Any]]]]:
        """Execute type action to input text."""
        text = action_dict.get("input_text")
        clear = action_dict.get("clear", False)
        
        if text is None:
            return False, "Missing 'text' parameter", "Failed: type requires text", None, None

        _, _, fresh_a11y_tree, _ = await self.tools_instance.get_state()
        index = await self._get_index(action_dict, fresh_a11y_tree)
            
        if index is None:
            return False, "Element not found for type action", "Failed: type requires valid index", None, fresh_a11y_tree
        
        await type(text, index, clear=clear, tools=self.tools_instance)
        _, _, refreshed_tree, _ = await self.tools_instance.get_state()
        return True, "", f"Typed '{text}' into element at index {index}", None, refreshed_tree

    async def _execute_system_button(
        self, 
        action_dict: dict
    ) -> Tuple[bool, str, str, Any, Optional[List[Dict[str, Any]]]]:
        """Execute system button press."""
        button = action_dict.get("button")
        if button is None:
            return False, "Missing 'button' parameter", "Failed: system_button requires button", None, None
            
        result = await system_button(button, tools=self.tools_instance)
        if "Error" in result:
            return False, result, f"Failed to press {button} button", None, None
        return True, "", f"Pressed {button} button", None, None

    async def _execute_swipe(
        self, 
        action_dict: dict
    ) -> Tuple[bool, str, str, Any, Optional[List[Dict[str, Any]]]]:
        """Execute swipe action."""
        logger.info(f"Performing swipe action with parameters: {action_dict}")
        coordinate = action_dict.get("coordinate1")
        coordinate2 = action_dict.get("coordinate2")
        duration = action_dict.get("duration", 1.0)
        
        logger.info(f"Swipe duration: {duration}, coordinate: {coordinate}, coordinate2: {coordinate2}")
        
        if coordinate is None or coordinate2 is None:
            return False, "Missing coordinate parameters", "Failed: swipe requires coordinates", None, None
        if not isinstance(coordinate, list) or len(coordinate) != 2:
            return False, f"Invalid coordinate: {coordinate}", "Failed: coordinate must be [x, y]", None, None
        if not isinstance(coordinate2, list) or len(coordinate2) != 2:
            return False, f"Invalid coordinate2: {coordinate2}", "Failed: coordinate2 must be [x, y]", None, None
            
        success = await swipe(coordinate, coordinate2, duration, tools=self.tools_instance)
        if success:
            return True, "", f"Swiped from {coordinate} to {coordinate2}", None, None
        return False, "Swipe failed", f"Failed to swipe from {coordinate} to {coordinate2}", None, None

    async def _execute_wait(
        self, 
        action_dict: dict
    ) -> Tuple[bool, str, str, Any, Optional[List[Dict[str, Any]]]]:
        """Execute wait action."""
        duration = action_dict.get("duration")
        if duration is None:
            return False, "Missing 'duration' parameter", "Failed: wait requires duration", None, None
            
        await wait(duration)
        return True, "", f"Waited for {duration} seconds", None, None

    async def _execute_open_app(
        self, 
        action_dict: dict
    ) -> Tuple[bool, str, str, Any, Optional[List[Dict[str, Any]]]]:
        """Execute open app action."""
        package = action_dict.get("package")
        if package is None:
            return False, "Missing 'package' parameter", "Failed: open_app requires package", None, None
            
        await open_app(package, tools=self.tools_instance)
        return True, "", f"Opened app: {package}", None, None

    async def _get_index(
        self,
        action_dict: dict,
        a11y_tree: List[Dict[str, Any]],
        is_read: bool = False,
    ) -> Optional[int] | Optional[List[int]]:
        """Find index of UI element matching resource_id, class_name, content, and optionally state."""
        resource_id = action_dict.get("resource_id", "")
        class_name = action_dict.get("class_name", "")
        content = action_dict.get("content", "")
        state = action_dict.get("state", "")

        best_match_idx = None
        best_similarity = -1
        read_index = []
        
        for i, ui_element in enumerate(a11y_tree):
            if (ui_element.get("resourceId") == resource_id and 
                ui_element.get("className") == class_name):
                if is_read:
                    read_index.append(i+1)
                    continue
                if class_name == "EditText":
                    read_index.append(i+1)
                    continue

                if ui_element.get("hint", "") != "":
                    # logger.info(f"{ui_element.get('hint', '')}")
                    text_similarity  = self.similarity_computer._calculate_text_similarity(
                        ui_element.get("hint", "") + '|' + ui_element.get("text", ""), content
                    )
                else:
                    # logger.info(f"{ui_element}")
                    text_similarity = self.similarity_computer._calculate_text_similarity(
                        ui_element.get("text", ""), content
                    )
                
                # print(f"Checking element index {i+1}: resourceId='{ui_element.get('resourceId')}', className='{ui_element.get('className')}', text='{ui_element.get('text', '')}', similarity={text_similarity}")
                if text_similarity > best_similarity:
                    best_similarity = text_similarity
                    best_match_idx = i + 1
                    
                if text_similarity == 1:
                    break
        
        if is_read:
            return read_index
        
        if read_index != []:
            for idx in read_index:
                if a11y_tree[idx - 1].get("hint", "") != "":
                    text_similarity = self.similarity_computer._calculate_text_similarity(
                        a11y_tree[idx - 1].get("hint", "") + "|" + a11y_tree[idx - 1].get("text", ""), content
                    )
                else:
                    text_similarity = self.similarity_computer._calculate_text_similarity(
                        a11y_tree[idx - 1].get("text", ""), content
                    )
                if text_similarity > best_similarity:
                    best_similarity = text_similarity
                    best_match_idx = idx
                if text_similarity == 1:
                    break

        if best_similarity >= 0.85:
            best_ui_element = a11y_tree[best_match_idx - 1]
            logger.info(f"best_similarity: {best_similarity}, best_match_idx: {best_match_idx}, content: {content}, ui_content: {best_ui_element.get('text', '')}")
            if state.strip() != "":
                logger.info(f"state: {state}, best_ui_element state: {best_ui_element.get('state_desc')}")
                if state == best_ui_element["state_desc"]:
                    return best_match_idx
                else:
                    logger.info("State no need to be checked")
                    return -1
            else:
                return best_match_idx
        else:
            logger.info(f"best_similarity: {best_similarity}")
            # logger.info(f"a11y_tree: {a11y_tree}")
            return None

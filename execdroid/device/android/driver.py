# Adapted from the DroidRun device implementation in the original ExecDroid research archive.
# Upstream MIT copyright and permission notice: see the project README.
"""
UI Actions - Core UI interaction tools for Android device control.
"""

import logging
import os
import time
from typing import Any, Dict, List, Optional, Tuple

from .base import Tools
from .helpers.geometry import find_clear_point, rects_overlap
from .portal_client import PortalClient
from async_adbutils import adb
import asyncio
from .filters import TreeFilter, ConciseFilter, DetailedFilter
from .formatters import TreeFormatter, IndexedFormatter

logger = logging.getLogger(__name__)
PORTAL_DEFAULT_TCP_PORT = 8080


class AndroidDevice(Tools):
    """Core UI interaction tools for Android device control."""

    def __init__(
        self,
        serial: str | None = None,
        use_tcp: bool = False,
        remote_tcp_port: int = PORTAL_DEFAULT_TCP_PORT,
        tree_filter: TreeFilter = None,
        tree_formatter: TreeFormatter = None,
        vision_enabled: bool = True,
    ) -> None:
        """Initialize the AndroidDevice instance.

        Args:
            serial: Device serial number
            use_tcp: Whether to use TCP communication (default: False)
            remote_tcp_port: TCP port for communication on device (default: 8080)
            tree_filter: Filter for accessibility tree (default: None, uses logic based on vision_enabled)
            tree_formatter: Formatter for filtered tree (default: IndexedFormatter)
            vision_enabled: Whether vision is enabled (default: True). Used to select default filter.
        """
        self._serial = serial
        self._use_tcp = use_tcp
        self.device = None
        self.portal = None
        self._connected = False

        self.clickable_elements_cache: List[Dict[str, Any]] = []

        if tree_filter:
            self.tree_filter = tree_filter
        else:
            self.tree_filter = ConciseFilter() if vision_enabled else DetailedFilter()
            logger.debug(
                f"Selected {self.tree_filter.__class__.__name__} (vision_enabled={vision_enabled})"
            )

        self.tree_formatter = tree_formatter or IndexedFormatter()

        # Caches
        self.raw_tree_cache = None
        self.filtered_tree_cache = None

    def reset_connection(self) -> None:
        """Invalidate local state after external device/Portal reconfiguration.

        Call only while the device is reserved and no operations are in flight.
        Existing ADB forwards are intentionally left intact; the next operation
        lazily creates a fresh Portal client and reconfigures the keyboard.
        """
        self._connected = False
        self.device = None
        self.portal = None
        self.raw_tree_cache = None
        self.filtered_tree_cache = None
        self.clickable_elements_cache = []
        self.screen_width = None
        self.screen_height = None
        logger.debug("Device connection and UI caches invalidated")

    async def connect(self) -> None:
        """
        Establish connection to device and portal.
        """
        if self._connected:
            return

        # Connect to device
        self.device = await adb.device(serial=self._serial)
        # Check if device is online
        state = await self.device.get_state()
        if state != "device":
            raise ConnectionError(f"Device is not online. State: {state}")
        # Initialize portal client
        self.portal = PortalClient(self.device, prefer_tcp=self._use_tcp)
        await self.portal.connect()

        # Set up keyboard
        from .setup import setup_keyboard

        await setup_keyboard(self.device)

        self._connected = True

    async def _ensure_connected(self) -> None:
        """Check if connected, raise error if not."""
        if not self._connected:
            await self.connect()

    async def get_date(self) -> str:
        """
        Get the current date and time on device.
        """
        await self._ensure_connected()
        result = await self.device.shell("date")
        return result.strip()


    def _extract_element_coordinates_by_index(self, index: int) -> Tuple[int, int]:
        """
        Extract center coordinates from an element by its index.

        Args:
            index: Index of the element to find and extract coordinates from

        Returns:
            Tuple of (x, y) center coordinates

        Raises:
            ValueError: If element not found, bounds format is invalid, or missing bounds
        """

        def collect_all_indices(elements):
            """Recursively collect all indices from elements and their children."""
            indices = []
            for item in elements:
                if item.get("index") is not None:
                    indices.append(item.get("index"))
                # Check children if present
                children = item.get("children", [])
                indices.extend(collect_all_indices(children))
            return indices

        def find_element_by_index(elements, target_index):
            """Recursively find an element with the given index."""
            for item in elements:
                if item.get("index") == target_index:
                    return item
                # Check children if present
                children = item.get("children", [])
                result = find_element_by_index(children, target_index)
                if result:
                    return result
            return None

        # Check if we have cached elements
        if not self.clickable_elements_cache:
            raise ValueError("No UI elements cached. Call get_state first.")

        # Find the element with the given index (including in children)
        element = find_element_by_index(self.clickable_elements_cache, index)

        if not element:
            # List available indices to help the user
            indices = sorted(collect_all_indices(self.clickable_elements_cache))
            indices_str = ", ".join(str(idx) for idx in indices[:20])
            if len(indices) > 20:
                indices_str += f"... and {len(indices) - 20} more"
            raise ValueError(
                f"No element found with index {index}. Available indices: {indices_str}"
            )

        # Get the bounds of the element
        bounds_str = element.get("bounds")
        if not bounds_str:
            element_text = element.get("text", "No text")
            element_type = element.get("type", "unknown")
            element_class = element.get("className", "Unknown class")
            raise ValueError(
                f"Element with index {index} ('{element_text}', {element_class}, type: {element_type}) has no bounds and cannot be tapped"
            )

        # Parse the bounds (format: "left,top,right,bottom")
        try:
            left, top, right, bottom = map(int, bounds_str.split(","))
        except ValueError as e:
            raise ValueError(
                f"Invalid bounds format for element with index {index}: {bounds_str}"
            ) from e

        # Calculate the center of the element
        x = (left + right) // 2
        y = (top + bottom) // 2

        return x, y

    @Tools.ui_action
    async def tap_by_index(self, index: int) -> str:
        """
        Tap on a UI element by its index.

        This function uses the cached clickable elements
        to find the element with the given index and tap on its center coordinates.

        Args:
            index: Index of the element to tap

        Returns:
            Result message
        """
        await self._ensure_connected()
        try:
            # Extract coordinates using the helper function
            x, y = self._extract_element_coordinates_by_index(index)

            # Get the device and tap at the coordinates
            await self.device.click(x, y)
            logger.debug("Tapped element index %s at (%s, %s)", index, x, y)

            # Emit coordinate action event for trajectory recording

            # Create a descriptive response
            def find_element_by_index(elements, target_index):
                """Recursively find an element with the given index."""
                for item in elements:
                    if item.get("index") == target_index:
                        return item
                    # Check children if present
                    children = item.get("children", [])
                    result = find_element_by_index(children, target_index)
                    if result:
                        return result
                return None

            element = find_element_by_index(self.clickable_elements_cache, index)
            response_parts = []
            response_parts.append(f"Tapped element with index {index}")
            response_parts.append(
                f"Text: '{element.get('text', 'No text') if element else 'No text'}'"
            )
            response_parts.append(
                f"Class: {element.get('className', 'Unknown class') if element else 'Unknown class'}"
            )
            response_parts.append(
                f"Type: {element.get('type', 'unknown') if element else 'unknown'}"
            )

            # Add information about children if present
            if element:
                children = element.get("children", [])
                if children:
                    child_texts = [
                        child.get("text") for child in children if child.get("text")
                    ]
                    if child_texts:
                        response_parts.append(
                            f"Contains text: {' | '.join(child_texts)}"
                        )

            response_parts.append(f"Coordinates: ({x}, {y})")

            return " | ".join(response_parts)
        except ValueError as e:
            return f"Error: {str(e)}"

    @Tools.ui_action
    async def tap_by_coordinates(self, x: int, y: int) -> str:
        """Tap at absolute pixel coordinates."""
        await self._ensure_connected()
        try:

            await self.device.click(x, y)
            return f"Tapped at ({x}, {y})"
        except ValueError as e:
            return f"Error: {str(e)}"

    # Replace the old tap function with the new one
    async def tap(self, index: int) -> str:
        """
        Tap on a UI element by its index.

        This function uses the cached clickable elements from the last get_clickables call
        to find the element with the given index and tap on its center coordinates.

        Args:
            index: Index of the element to tap

        Returns:
            Result message
        """
        await self._ensure_connected()
        return await self.tap_by_index(index)

    @Tools.ui_action
    async def tap_on_index(self, index: int) -> str:
        """Tap on element by index, avoiding overlapping elements."""
        await self._ensure_connected()
        try:

            def find_element_by_index(elements, target_index):
                for item in elements:
                    if item.get("index") == target_index:
                        return item
                    children = item.get("children", [])
                    result = find_element_by_index(children, target_index)
                    if result:
                        return result
                return None

            def collect_all_elements(elements):
                result = []
                for item in elements:
                    result.append(item)
                    result.extend(collect_all_elements(item.get("children", [])))
                return result

            if not self.clickable_elements_cache:
                raise ValueError("No UI elements cached. Call get_state first.")

            element = find_element_by_index(self.clickable_elements_cache, index)
            if not element:
                raise ValueError(f"No element found with index {index}")

            bounds_str = element.get("bounds")
            if not bounds_str:
                raise ValueError(f"Element {index} has no bounds")

            target_bounds = tuple(map(int, bounds_str.split(",")))

            all_elements = collect_all_elements(self.clickable_elements_cache)
            blockers = []
            for el in all_elements:
                el_idx = el.get("index")
                el_bounds_str = el.get("bounds")
                if el_idx is not None and el_idx > index and el_bounds_str:
                    el_bounds = tuple(map(int, el_bounds_str.split(",")))
                    if rects_overlap(target_bounds, el_bounds):
                        blockers.append(el_bounds)

            point = find_clear_point(target_bounds, blockers)
            if not point:
                raise ValueError(
                    f"Element {index} is fully obscured by overlapping elements"
                )

            x, y = point
            await self.device.click(x, y)
            logger.debug("Tapped element index %s at (%s, %s)", index, x, y)


            response_parts = []
            response_parts.append(f"Tapped element with index {index}")
            response_parts.append(f"Text: '{element.get('text', 'No text')}'")
            response_parts.append(f"Class: {element.get('className', 'Unknown class')}")
            response_parts.append(f"Type: {element.get('type', 'unknown')}")

            children = element.get("children", [])
            if children:
                child_texts = [
                    child.get("text") for child in children if child.get("text")
                ]
                if child_texts:
                    response_parts.append(f"Contains text: {' | '.join(child_texts)}")

            response_parts.append(f"Coordinates: ({x}, {y})")

            return " | ".join(response_parts)
        except ValueError as e:
            return f"Error: {str(e)}"

    @Tools.ui_action
    async def swipe(
        self,
        start_x: int,
        start_y: int,
        end_x: int,
        end_y: int,
        duration_ms: float = 1000,
    ) -> bool:
        """
        Performs a straight-line swipe gesture on the device screen.
        To perform a hold (long press), set the start and end coordinates to the same values and increase the duration as needed.
        Args:
            start_x: Starting X coordinate
            start_y: Starting Y coordinate
            end_x: Ending X coordinate
            end_y: Ending Y coordinate
            duration_ms: Duration of swipe in milliseconds
        Returns:
            Bool indicating success or failure
        """
        await self._ensure_connected()
        try:

            await self.device.swipe(
                start_x, start_y, end_x, end_y, float(duration_ms / 1000)
            )
            await asyncio.sleep(duration_ms / 1000)
            logger.debug("Swiped from (%s, %s) to (%s, %s) in %s ms",
                         start_x, start_y, end_x, end_y, duration_ms)
            return True
        except ValueError as e:
            logger.warning("Swipe failed: %s", e)
            return False


    @Tools.ui_action
    async def input_text(self, text: str, index: int = -1, clear: bool = False) -> str:
        """
        Input text on the device.
        Always make sure that the Focused Element is not None before inputting text.

        Args:
            text: Text to input. Can contain spaces, newlines, and special characters including non-ASCII.
            index: Index of the element to input text into. If -1, the focused element will be used.
            clear: Whether to clear the text before inputting.

        Returns:
            Result message
        """
        await self._ensure_connected()
        try:
            if index != -1:
                await self.tap_by_index(index)

            # Use PortalClient for text input (automatic TCP/content provider selection)
            success = await self.portal.input_text(text, clear)


            if success:
                logger.debug("Text input completed (clear=%s)", clear)
                return f"Text input completed (clear={clear}): {text[:50]}{'...' if len(text) > 50 else ''}"
            else:
                return "Error: Text input failed"

        except Exception as e:
            return f"Error sending text input: {str(e)}"

    @Tools.ui_action
    async def back(self) -> str:
        """
        Go back on the current view.
        This presses the Android back button.
        """
        await self._ensure_connected()
        try:
            logger.debug("Pressing key BACK")
            await self.device.keyevent(4)


            return "Pressed key BACK"
        except ValueError as e:
            return f"Error: {str(e)}"

    @Tools.ui_action
    async def press_key(self, keycode: int) -> str:
        """
        Press a key on the Android device.

        Common keycodes:
        - 3: HOME
        - 4: BACK
        - 66: ENTER
        - 67: DELETE

        Args:
            keycode: Android keycode to press
        """
        await self._ensure_connected()
        try:
            key_names = {
                66: "ENTER",
                4: "BACK",
                3: "HOME",
                67: "DELETE",
            }
            key_name = key_names.get(keycode, str(keycode))


            await self.device.keyevent(keycode)
            logger.debug("Pressed key %s", key_name)
            return f"Pressed key {key_name}"
        except ValueError as e:
            return f"Error: {str(e)}"

    @Tools.ui_action
    async def start_app(self, package: str, activity: str | None = None) -> str:
        """
        Start an app on the device.

        Args:
            package: Package name (e.g., "com.android.settings")
            activity: Optional activity name
        """
        await self._ensure_connected()
        try:
            logger.debug(f"Starting app {package} with activity {activity}")
            if not activity:
                dumpsys_output = await self.device.shell(
                    f"cmd package resolve-activity --brief {package}"
                )
                activity = dumpsys_output.splitlines()[1].split("/")[1]


            logger.debug(f"Activity: {activity}")

            await self.device.app_start(package, activity)
            logger.debug(f"App started: {package} with activity {activity}")
            return f"App started: {package} with activity {activity}"
        except Exception as e:
            return f"Error: {str(e)}"

    async def install_app(
        self, apk_path: str, reinstall: bool = False, grant_permissions: bool = True
    ) -> str:
        """
        Install an app on the device.

        Args:
            apk_path: Path to the APK file
            reinstall: Whether to reinstall if app exists
            grant_permissions: Whether to grant all permissions
        """
        await self._ensure_connected()
        try:
            if not os.path.exists(apk_path):
                return f"Error: APK file not found at {apk_path}"

            logger.debug(
                f"Installing app: {apk_path} with reinstall: {reinstall} and grant_permissions: {grant_permissions}"
            )
            result = await self.device.install(
                apk_path,
                nolaunch=True,
                uninstall=reinstall,
                flags=["-g"] if grant_permissions else [],
                silent=True,
            )
            logger.debug(f"Installed app: {apk_path} with result: {result}")
            return result
        except ValueError as e:
            return f"Error: {str(e)}"

    async def take_screenshot(self, hide_overlay: bool = True) -> Tuple[str, bytes]:
        """
        Take a screenshot of the device.
        This function captures the current screen and returns the screenshot data.
        Also stores the screenshot in the screenshots list with timestamp for later GIF creation.

        Args:
            hide_overlay: Whether to hide the Portal overlay elements during screenshot (default: True)

        Returns:
            Tuple of (format, image_bytes) where format is "PNG" and image_bytes is the screenshot data
        """
        await self._ensure_connected()
        try:
            logger.debug("Taking screenshot")

            image_bytes = await self.portal.take_screenshot(hide_overlay)

            return "PNG", image_bytes

        except Exception as e:
            raise ValueError(f"Error taking screenshot: {str(e)}") from e

    async def list_packages(self, include_system_apps: bool = False) -> List[str]:
        """
        List installed packages on the device.

        Args:
            include_system_apps: Whether to include system apps (default: False)

        Returns:
            List of package names (sorted)
        """
        await self._ensure_connected()
        try:
            logger.debug("Listing packages")
            filter_list = [] if include_system_apps else ["-3"]
            packages = await self.device.list_packages(filter_list)
            return packages
        except ValueError as e:
            raise ValueError(f"Error listing packages: {str(e)}") from e

    async def get_apps(self, include_system: bool = True) -> List[Dict[str, str]]:
        """
        Get installed apps with package name and label in human readable format.

        Args:
            include_system: Whether to include system apps (default: True)

        Returns:
            List of dictionaries containing 'package' and 'label' keys
        """
        await self._ensure_connected()
        return await self.portal.get_apps(include_system)




    async def get_state(self, state: str = "all_windows_state_simple") -> Tuple[str, str, List[Dict[str, Any]], Dict[str, Any]]:
        """
        Get device state with configurable filtering.

        Returns:
            Tuple of (formatted_text, focused_text, a11y_tree, phone_state)
        """
        await self._ensure_connected()

        # Wait for UI to stabilize before getting state
        wait_duration = getattr(self, 'wait_for_stable_ui', 0.3)
        if wait_duration > 0:
            logger.debug(f"Waiting {wait_duration}s for UI to stabilize before getting state")
            await asyncio.sleep(wait_duration)

        max_retries = 3
        last_error = None

        for attempt in range(max_retries):
            try:
                logger.debug(f"Getting state (attempt {attempt + 1}/{max_retries})")

                combined_data = await self.portal.get_state(state)

                if "error" in combined_data:
                    raise Exception(
                        f"Portal returned error: "
                        f"{combined_data.get('message') or combined_data.get('error') or 'Unknown error'}"
                    )
                if state == "all_windows_state_simple":
                    required_keys = ["all_windows", "phone_state", "device_context"]
                else:
                    required_keys = ["a11y_tree", "phone_state", "device_context"]
                missing_keys = [
                    key for key in required_keys if key not in combined_data
                ]
                if missing_keys:
                    raise Exception(f"Missing data in state: {', '.join(missing_keys)}")

                # Store screen dimensions for coordinate conversion
                device_context = combined_data["device_context"]
                screen_bounds = device_context.get("screen_bounds", {})
                self.screen_width = screen_bounds.get("width")
                self.screen_height = screen_bounds.get("height")

                # Initialize raw_tree_cache properly for concatenation
                if state == "all_windows_state_simple":
                    # Access windows array correctly: all_windows.windows
                    windows_data = combined_data["all_windows"]["windows"]
                    
                    # Find the active window
                    active_window = None
                    inactive_windows = []
                    
                    for window in windows_data:
                        if window.get("isActive", False):
                            active_window = window
                        else:
                            inactive_windows.append(window)
                    
                    # If we have an active window and some inactive windows, merge them
                    if active_window and inactive_windows:
                        # Start with the active window's tree as the base
                        merged_tree = active_window["tree"]
                        
                        # Ensure the merged_tree has a 'children' field to append to
                        if "children" not in merged_tree:
                            merged_tree["children"] = []
                        
                        # Merge inactive windows' children into the active window's tree
                        for inactive_window in inactive_windows:
                            if "tree" in inactive_window and "children" in inactive_window["tree"]:
                                # Extend the active window's children with inactive window's children
                                merged_tree["children"].extend(inactive_window["tree"]["children"])
                        # Apply the filter to the merged tree
                        self.filtered_tree_cache = self.tree_filter.filter(
                            merged_tree, combined_data["device_context"]
                        )
                        self.raw_tree_cache = merged_tree
                    elif active_window:
                        # If there's only an active window, use it directly
                        self.raw_tree_cache = active_window["tree"]
                        self.filtered_tree_cache = self.tree_filter.filter(
                            self.raw_tree_cache, combined_data["device_context"]
                        )
                        # print(f"Raw tree: {self.raw_tree_cache}")
                        # print(f"Filtered tree: {self.filtered_tree_cache}")
                else:
                    self.raw_tree_cache = combined_data["a11y_tree"]

                    self.filtered_tree_cache = self.tree_filter.filter(
                        self.raw_tree_cache, combined_data["device_context"]
                    )

                # Set formatter screen dimensions for normalized bounds
                self.tree_formatter.screen_width = self.screen_width
                self.tree_formatter.screen_height = self.screen_height
                self.tree_formatter.use_normalized = self.use_normalized

                formatted_text, focused_text, a11y_tree, phone_state = (
                    self.tree_formatter.format(
                        self.filtered_tree_cache, combined_data["phone_state"]
                    )
                )
                # logger.info(f"a11y: {a11y_tree}")
                # logger.info(f"--- Device state retrieved successfully ---")
                self.clickable_elements_cache = a11y_tree

                return (formatted_text, focused_text, a11y_tree, phone_state)

            except Exception as e:
                last_error = str(e)
                logger.warning(f"get_state attempt {attempt + 1} failed: {last_error}")

                if attempt < max_retries - 1:
                    await asyncio.sleep(0.5)
                else:
                    error_msg = f"Failed to get state after {max_retries} attempts: {last_error}"
                    logger.error(error_msg)
                    raise Exception(error_msg)

    async def ping(self) -> Dict[str, Any]:
        """
        Test the Portal connection.

        Returns:
            Dictionary with ping result
        """
        return await self.portal.ping()

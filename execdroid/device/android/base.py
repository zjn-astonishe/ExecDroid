# Adapted from the DroidRun device implementation in the original ExecDroid research archive.
# Upstream MIT license: see LICENSE-DroidRun in this directory or its parent.
import logging
import asyncio
from abc import ABC, abstractmethod
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Tuple

from .helpers.coordinate import to_absolute

# Get a logger for this module
logger = logging.getLogger(__name__)


class Tools(ABC):
    """
    Abstract base class for all tools.
    This class provides a common interface for all tools to implement.
    """

    # Screen dimensions (populated by get_state)
    screen_width: Optional[int] = None
    screen_height: Optional[int] = None

    # Coordinate mode (set from config)
    use_normalized: bool = False
    
    # Sleep durations from agent config
    after_sleep_action: float = 1.0  # Sleep after UI actions
    wait_for_stable_ui: float = 2.5  # Wait before getting state

    def convert_point(self, x: int, y: int) -> tuple[int, int]:
        """Convert point to absolute if normalized mode enabled."""
        if self.use_normalized:
            return to_absolute(x, y, self.screen_width, self.screen_height)
        return x, y

    @staticmethod
    def ui_action(func):
        """
        Decorator for actions that modify the UI.
        Includes sleep after action to allow UI to stabilize.
        """

        @wraps(func)
        async def wrapper(*args, **kwargs):
            self = args[0]
            result = await func(*args, **kwargs)

            # Sleep after action to allow UI to stabilize
            sleep_duration = getattr(self, 'after_sleep_action', 1.0)
            if sleep_duration > 0:
                logger.debug(f"Sleeping {sleep_duration}s after UI action to allow stabilization")
                await asyncio.sleep(sleep_duration)

            return result

        return wrapper

    @abstractmethod
    async def get_state(self) -> Dict[str, Any]:
        """
        Get the current state of the tool.
        """
        pass

    @abstractmethod
    async def get_date(self) -> str:
        """
        Get the current date on device.
        """
        pass

    @abstractmethod
    async def tap_by_index(self, index: int) -> str:
        """
        Tap the element at the given index.
        """
        pass

    @abstractmethod
    async def tap_on_index(self, index: int) -> str:
        """
        Tap at the largest visible region, avoiding overlapping elements.
        """
        pass

    # @abstractmethod
    # async def tap_by_coordinates(self, x: int, y: int) -> bool:
    #    pass

    @abstractmethod
    async def swipe(
        self, start_x: int, start_y: int, end_x: int, end_y: int, duration_ms: int = 300
    ) -> bool:
        """
        Swipe from the given start coordinates to the given end coordinates.
        """
        pass


    @abstractmethod
    async def input_text(self, text: str, index: int = -1, clear: bool = False) -> str:
        """
        Input the given text into a focused input field.
        """
        pass

    @abstractmethod
    async def back(self) -> str:
        """
        Press the back button.
        """
        pass

    @abstractmethod
    async def press_key(self, keycode: int) -> str:
        """
        Enter the given keycode.
        """
        pass

    @abstractmethod
    async def start_app(self, package: str, activity: str = "") -> str:
        """
        Start the given app.
        """
        pass

    @abstractmethod
    async def take_screenshot(self) -> Tuple[str, bytes]:
        """
        Take a screenshot of the device.
        """
        pass

    @abstractmethod
    async def list_packages(self, include_system_apps: bool = False) -> List[str]:
        """
        List all packages on the device.
        """
        pass

    @abstractmethod
    async def get_apps(self, include_system_apps: bool = True) -> List[Dict[str, Any]]:
        """
        List all apps on the device.
        """
        pass




    @abstractmethod
    def _extract_element_coordinates_by_index(self, index: int) -> Tuple[int, int]:
        """
        Extract the coordinates of the element with the given index.
        """
        pass

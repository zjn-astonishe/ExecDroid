# Adapted from the DroidRun device implementation in the original ExecDroid research archive.
# Upstream MIT copyright and permission notice: see the project README.
"""Install only the supplied customized Portal, never download an upstream APK."""
import asyncio
import logging
from pathlib import Path
from async_adbutils import AdbDevice, adb

logger = logging.getLogger(__name__)

DEFAULT_PORTAL_APK = Path(__file__).resolve().parents[3] / "app" / "portal.apk"

PORTAL_PACKAGE_NAME = "com.droidrun.portal"
A11Y_SERVICE_NAME = f"{PORTAL_PACKAGE_NAME}/com.droidrun.portal.service.DroidrunAccessibilityService"

async def enable_portal_accessibility(
    device: AdbDevice, service_name: str = A11Y_SERVICE_NAME
):
    """
    Enable the Portal accessibility service on the device without disabling others.
    
    This function adds the Portal service to the existing list of enabled accessibility
    services, preserving any other services that are already enabled (like Google's
    AccessibilityForwarder).

    Args:
        device: ADB device connection
        service_name: Full accessibility service name (default: Portal service)

    Note:
        This may fail on some devices due to security restrictions.
        Manual enablement may be required.
    """
    # Get current enabled accessibility services
    current_services = await device.shell(
        "settings get secure enabled_accessibility_services"
    )
    current_services = current_services.strip()
    
    # If Portal service is already in the list, no need to add it
    if service_name in current_services:
        # Just make sure accessibility is enabled
        await device.shell("settings put secure accessibility_enabled 1")
        return
    
    # Add Portal service to the list (preserve existing services)
    if current_services and current_services != "null":
        # There are existing services, append Portal to the list
        new_services = f"{current_services}:{service_name}"
    else:
        # No existing services, just set Portal
        new_services = service_name
    
    await device.shell(
        f"settings put secure enabled_accessibility_services {new_services}"
    )
    await device.shell("settings put secure accessibility_enabled 1")


async def check_portal_accessibility(
    device: AdbDevice, service_name: str = A11Y_SERVICE_NAME, debug: bool = False
) -> bool:
    """
    Check if the Portal accessibility service is enabled.

    Args:
        device: ADB device connection
        service_name: Full accessibility service name to check
        debug: Enable debug logging

    Returns:
        True if the accessibility service is enabled, False otherwise
    """
    a11y_services = await device.shell(
        "settings get secure enabled_accessibility_services"
    )
    if service_name not in a11y_services:
        if debug:
            logger.debug("Enabled accessibility services: %s", a11y_services)
        return False

    a11y_enabled = await device.shell("settings get secure accessibility_enabled")
    if a11y_enabled != "1":
        if debug:
            logger.debug("Accessibility enabled: %s", a11y_enabled)
        return False

    return True


async def toggle_overlay(device: AdbDevice, visible: bool, debug: bool = False):
    """Toggle the overlay visibility.

    Args:
        device: Device to toggle the overlay on
        visible: Whether to show the overlay
        debug: Enable debug logging

    throws:
        Exception: If the overlay toggle fails
    """
    try:
        visible_str = "true" if visible else "false"
        # Use list form to properly handle quotes in async_adbutils
        cmd = [
            "content", "insert",
            "--uri", "content://com.droidrun.portal/overlay_visible",
            "--bind", f"visible:b:{visible_str}"
        ]
        
        result = await device.shell(cmd)
        
    except Exception as e:
        raise Exception("Failed to toggle overlay") from e


async def setup_keyboard(device: AdbDevice):
    """
    Set up the DroidRun keyboard as the default input method.
    Simple setup that just switches to DroidRun keyboard without saving/restoring.

    throws:
        Exception: If the keyboard setup fails
    """
    try:
        await device.shell("ime enable com.droidrun.portal/.input.DroidrunKeyboardIME")
        await device.shell("ime set com.droidrun.portal/.input.DroidrunKeyboardIME")
    except Exception as e:
        raise Exception("Error setting up keyboard") from e


async def disable_keyboard(
    device: AdbDevice,
    target_ime: str = "com.droidrun.portal/.input.DroidrunKeyboardIME",
):
    """
    Disable a specific IME (keyboard) and optionally switch to another.
    By default, disables the DroidRun keyboard.

    Args:
        target_ime: The IME package/activity to disable (default: DroidRun keyboard)

    Returns:
        bool: True if disabled successfully, False otherwise
    """
    try:
        await device.shell(f"ime disable {target_ime}")
        return True
    except Exception as e:
        raise Exception("Error disabling keyboard") from e



async def setup_portal(path=None, device=None, debug=False, overlay_visible=False):
    """Explicit setup; preserve other accessibility services and do not auto-upgrade."""
    apk = Path(path) if path else DEFAULT_PORTAL_APK
    if not apk.is_file():
        raise FileNotFoundError(f"Customized Portal APK not found: {apk}")
    if not device:
        devices = await adb.list()
        if not devices:
            raise RuntimeError("No Android device connected")
        if len(devices) != 1:
            raise RuntimeError("Multiple devices connected; specify a serial")
        device = devices[0].serial
    device_obj = await adb.device(device)
    logger.info("Installing/configuring bundled Portal on %s", device)
    # Preserve installed data (unlike the legacy uninstall/reinstall loop).
    await asyncio.wait_for(device_obj.install(str(apk), uninstall=False, flags=["-r", "-g"], silent=not debug), timeout=120)
    await asyncio.sleep(1)
    await enable_portal_accessibility(device_obj)
    logger.info("Portal accessibility configuration completed")
    await toggle_overlay(device_obj, visible=overlay_visible, debug=debug)
    await device_obj.shell("input keyevent KEYCODE_HOME")
    await asyncio.sleep(1)

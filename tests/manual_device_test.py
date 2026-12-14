import asyncio

from execdroid.device.android import AndroidDevice
from execdroid.device.android.actions import (
    open_app,
    system_button,
    wait,
)


async def main():
    device = AndroidDevice(
        serial="emulator-5554"
    )

    await device.connect()

    print("Device connected")

    # Test application launch
    result = await open_app(
        "Markor",
        tools=device
    )
    print("Open app:", result)

    await wait(2)

    # Test state retrieval
    _, _, tree, phone_state = await device.get_state()

    print("UI elements:", len(tree))
    print("Phone state:", phone_state)

    # Test screenshot
    image_format, image_bytes = (
        await device.take_screenshot()
    )

    with open("test_screenshot.png", "wb") as f:
        f.write(image_bytes)

    print("Screenshot:", image_format)

    # Test system button
    await system_button(
        "back",
        tools=device
    )


if __name__ == "__main__":
    asyncio.run(main())
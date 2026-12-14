def enable_wifi_and_open_app(package_name="Contacts"):
    """
    Turn on Wifi, then open app

    This function performs the following steps:
    1. Opens the notification panel by swiping down
    2. Toggles the Internet/Wi-Fi setting to ON
    3. Closes the dialog and returns to home screen
    4. Opens the application
    """
    # Step 1: Swipe down from the top of the screen to open the notification panel and quick settings
    yield {
        'action_type': 'swipe',
        'coordinate1': [540, 0],
        'coordinate2': [540, 800],
        'duration': 0.5
    }

    # Step 2: Tap on the Internet toggle to turn on WiFi
    response = yield {
        'action_type': 'click',
        'resource_id': '',
        'class_name': 'Switch',
        'content': 'On|Internet'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}


    # Step 3: Tap on the Wi-Fi toggle switch to turn on Wi-Fi (if not already done in previous step)
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.android.systemui:id/wifi_toggle',
        'class_name': 'Switch',
        'content': 'Wi-Fi',
        'state': 'OFF'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Return to the home screen
    yield {'action_type': 'system_button', 'button': 'back'}
    yield {'action_type': 'system_button', 'button': 'back'}

    # Step 5: Use open_app action to open the Contacts app
    yield {
        'action_type': 'open_app',
        'package': package_name
    }

    return {"return_values": {}}
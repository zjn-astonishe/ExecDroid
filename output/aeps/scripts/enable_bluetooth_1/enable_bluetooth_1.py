def enable_bluetooth_1():
    """
    Turn bluetooth on by navigating through the settings menu:
    1. Open the Settings app
    2. Click on "Connected devices"
    3. Click on "Connection preferences"
    4. Click on "Bluetooth"
    """
        # Step 1: Open the Settings app
    response = yield {'action_type': 'open_app', 'package': 'Settings'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Click on "Connected devices" to access Bluetooth settings
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': 'Connected devices'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Click on "Connection preferences" to access Bluetooth settings
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': 'Connection preferences'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click on "Bluetooth" to access the Bluetooth settings page
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': 'Bluetooth'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Now we need to toggle Bluetooth off
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/switch_widget',
        'class_name': 'Switch',
        'content': '',
        'state': 'OFF'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
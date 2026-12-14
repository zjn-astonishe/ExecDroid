def toggle_wifi_bluetooth():
    """
    Turn off/on WiFi, then enable/disable Bluetooth
    This function turns off WiFi and then enables Bluetooth through the Settings app
    """
    # Step 1: Open the Settings app
    yield {'action_type': 'open_app', 'package': 'Settings'}

    # Step 2: Click on "Network & internet"
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    network_internet_items = [item for item in response.get('value', []) if 'Network & internet' in item]
    if network_internet_items:
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': network_internet_items[0]
        }

    # Step 3: Click on "Internet"
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    internet_items = [item for item in response.get('value', []) if 'Internet' in item]
    if internet_items:
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': internet_items[0]
        }

    # Step 4: Click the Wi-Fi toggle to turn it off
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/switch_widget',
        'class_name': 'Switch',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the switch that is currently ON (WiFi toggle)
    wifi_toggle_found = False
    for idx, switch_state in enumerate(response.get('value', [])):
        if 'ON' in switch_state.upper() or switch_state == 'true':
            yield {
                'action_type': 'click',
                'resource_id': 'android:id/switch_widget',
                'class_name': 'Switch',
                'state': 'ON'
            }
            wifi_toggle_found = True
            break

    if not wifi_toggle_found:
        # If we couldn't identify which switch is ON, just click the first one
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/switch_widget',
            'class_name': 'Switch',
            'state': 'ON'
        }

    # Step 5: Click the back arrow to return to previous menu
    yield {
        'action_type': 'click',
        'class_name': 'ImageButton',
        'content': 'Navigate up'
    }

    # Step 6: Click the back arrow again to return to main Settings menu
    yield {
        'action_type': 'click',
        'class_name': 'ImageButton',
        'content': 'Navigate up'
    }

    # Step 7: Click on "Connected devices"
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    connected_devices_items = [item for item in response.get('value', []) if 'Connected devices' in item]
    if connected_devices_items:
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': connected_devices_items[0]
        }

    # Step 8: Click on "Connection preferences"
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    connection_pref_items = [item for item in response.get('value', []) if 'Connection preferences' in item]
    if connection_pref_items:
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': connection_pref_items[0]
        }

    # Step 9: Click on "Bluetooth"
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    bluetooth_items = [item for item in response.get('value', []) if 'Bluetooth' in item]
    if bluetooth_items:
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': bluetooth_items[0]
        }

    # Step 10: Click the "Use Bluetooth" toggle to turn it on
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/switch_widget',
        'class_name': 'Switch',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the switch that is currently OFF (Bluetooth toggle)
    bluetooth_toggle_found = False
    for idx, switch_state in enumerate(response.get('value', [])):
        if 'OFF' in switch_state.upper() or switch_state == 'false':
            yield {
                'action_type': 'click',
                'resource_id': 'android:id/switch_widget',
                'class_name': 'Switch',
                'state': 'OFF'
            }
            bluetooth_toggle_found = True
            break

    if not bluetooth_toggle_found:
        # If we couldn't identify which switch is OFF, just click the first one
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/switch_widget',
            'class_name': 'Switch',
            'state': 'OFF'
        }

    return {"return_values": {}}
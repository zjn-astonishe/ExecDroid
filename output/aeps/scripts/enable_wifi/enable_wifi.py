def enable_wifi():
    """
    Turn wifi on through the settings app.

    This function navigates through the Android settings to enable WiFi.
    It opens the Settings app, goes to Network & internet, then Internet,
    and finally enables WiFi.
    """
    # Step 1: Open the Settings app
    response = yield {'action_type': 'open_app', 'package': 'Settings'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Tap on "Network & internet"
    # First read the element to get the exact text content
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the "Network & internet" text in the response
    network_internet_text = None
    for text in response.get('value', []):
        if "Network & internet" in text or "Network" in text:
            network_internet_text = text
            break

    if network_internet_text:
        response = yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': network_internet_text
        }
    else:
        # If we couldn't find the exact text, try clicking with generic content
        response = yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': 'Network & internet'
        }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Tap on "Internet"
    # First read the element to get the exact text content
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the "Internet" text in the response
    internet_text = None
    for text in response.get('value', []):
        if "Internet" in text:
            internet_text = text
            break

    if internet_text:
        response = yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': internet_text
        }
    else:
        # If we couldn't find the exact text, try clicking with generic content
        response = yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': 'Internet'
        }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Tap on the Wi-Fi toggle to turn it on
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/switch_widget',
        'class_name': 'Switch',
        'state': 'OFF'
    }

    return {"return_values": {}}
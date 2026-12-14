def turn_off_wifi_1():
    """
    Turn wifi off through the settings app.
    Opens Settings app, navigates to Network & internet > Internet, and toggles off Wi-Fi.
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

    # Step 4: Tap on the Wi-Fi toggle to turn it off
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/switch_widget',
        'class_name': 'Switch',
        'state': 'ON'
    }

    return {"return_values": {}}
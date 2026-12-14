def maximize_screen_brightness():
    """
    Maximize the screen brightness to the highest value

    This function opens the Settings app, navigates to the Display section,
    and adjusts the brightness slider to the maximum value.
    """
    # Step 1: Open the Settings app
    response = yield {'action_type': 'open_app', 'package': 'Settings'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Find the Display option by scrolling and clicking
    # First, try to find the Display option without swiping
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': 'Display'
    }

    swipe_count = 0
    while not response.get('success'):
        swipe_count += 1
        # Swipe up to reveal more options
        yield {
            'action_type': 'swipe',
            'coordinate1': [540, 800],
            'coordinate2': [540, 300],
            'duration': 1.0
        }

        # Try clicking Display again after swipe
        response = yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': 'Display'
        }

        # Limit swipes to prevent infinite loop
        if swipe_count >= 10:
            break

    if not response.get('success'):
        return {"return_values": {"error": "Could not find Display option"}}

    # Step 3: Drag the brightness slider to the far left to set the brightness to the minimum value
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': 'Brightness level'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    yield {
        'action_type': 'swipe',
        'coordinate1': [42, 212],
        'coordinate2': [1035, 212],
        'duration': 1.0
    }

    return {"return_values": {}}
def enable_bluetooth():
    """
    Turn bluetooth on by opening quick settings and tapping the Bluetooth toggle.
    """
    # Step 1: Swipe down from the top of the screen to open the quick settings menu
    yield {
        'action_type': 'swipe',
        'coordinate1': [540, 100],
        'coordinate2': [540, 1500],
        'duration': 1.0
    }

    # Step 2: Tap the Bluetooth icon to turn it on
    yield {
        'action_type': 'click',
        'class_name': 'Switch',
        'content': 'Off|Bluetooth',
        'state': 'Off'
    }

    return {"return_values": {}}
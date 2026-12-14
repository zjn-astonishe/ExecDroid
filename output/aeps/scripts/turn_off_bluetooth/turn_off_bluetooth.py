def turn_off_bluetooth():
    """
    Turn bluetooth off on the device

    This function opens the quick settings menu by swiping down from the top of the screen,
    then clicks the Bluetooth toggle switch to turn it off.
    """
    # Step 1: Swipe down from the top of the screen to open the quick settings menu
    yield {
        'action_type': 'swipe',
        'coordinate1': [540, 100],
        'coordinate2': [540, 1200],
        'duration': 0.5
    }

    # Step 2: Tap the Bluetooth icon to turn it off
    yield {
        'action_type': 'click',
        'class_name': 'Switch',
        'content': 'On|Bluetooth.',
        'state': 'On, Not connected.'
    }

    return {"return_values": {}}
def set_brightness_to_maximum():
    """
    Set the device brightness to the maximum value by:
    1. Opening the notification shade with a swipe down
    2. Expanding the quick settings panel with another swipe down
    3. Dragging the brightness slider to the far right
    """
    # Step 1: Swipe down from the top of the screen to open the notification shade
    yield {
        'action_type': 'swipe',
        'coordinate1': [540, 100],
        'coordinate2': [540, 1500],
        'duration': 1.0
    }

    # Step 2: Swipe down again to expand the quick settings panel
    yield {
        'action_type': 'swipe',
        'coordinate1': [540, 100],
        'coordinate2': [540, 1500],
        'duration': 1.0
    }

    # Step 3: Drag the brightness slider to the far right to set the brightness to the maximum value
    yield {
        'action_type': 'swipe',
        'coordinate1': [540, 420],
        'coordinate2': [1038, 420],
        'duration': 1.0
    }

    return {"return_values": {}}
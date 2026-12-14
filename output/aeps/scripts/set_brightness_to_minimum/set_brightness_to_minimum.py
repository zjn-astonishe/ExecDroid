def set_brightness_to_minimum():
    """
    Set the device brightness to the minimum value

    This function opens the quick settings panel by swiping down from the top of the screen,
    then drags the brightness slider to the far left to set the brightness to minimum.
    """
    # Step 1: Swipe down from the top of the screen to open the notification shade
    yield {
        'action_type': 'swipe',
        'coordinate1': [540, 100],
        'coordinate2': [540, 1500],
        'duration': 1.0
    }

    # Step 2: Swipe down again from the top of the screen to open the quick settings panel
    yield {
        'action_type': 'swipe',
        'coordinate1': [540, 100],
        'coordinate2': [540, 1500],
        'duration': 1.0
    }

    # Step 3: Drag the brightness slider to the far left to set the brightness to the minimum value
    yield {
        'action_type': 'swipe',
        'coordinate1': [540, 420],
        'coordinate2': [42, 420],
        'duration': 1.0
    }

    return {"return_values": {}}
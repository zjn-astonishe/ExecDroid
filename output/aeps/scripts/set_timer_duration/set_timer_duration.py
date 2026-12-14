def set_timer_duration(hours=17, minutes=39, seconds=37):
    """
    Create a timer with specified duration without starting it

    Args:
        hours: Number of hours for the timer duration (default=17)
        minutes: Number of minutes for the timer duration (default=39)
        seconds: Number of seconds for the timer duration (default=37)
    """
    # Open the Clock app
    yield {'action_type': 'open_app', 'package': 'Clock'}

    # Click on the Timer tab
    yield {
        'action_type': 'click',
        'resource_id': 'com.google.android.deskclock:id/tab_menu_timer',
        'class_name': 'FrameLayout',
        'content': 'Timer'
    }

    # Convert the time values to string and pad with zeros if necessary
    hours_str = f"{hours:02d}"
    minutes_str = f"{minutes:02d}"
    seconds_str = f"{seconds:02d}"

    # Combine all digits into a single sequence
    time_sequence = hours_str + minutes_str + seconds_str

    # Map digits to their corresponding resource IDs
    digit_to_resource_id = {
        '0': 'com.google.android.deskclock:id/timer_setup_digit_0',
        '1': 'com.google.android.deskclock:id/timer_setup_digit_1',
        '2': 'com.google.android.deskclock:id/timer_setup_digit_2',
        '3': 'com.google.android.deskclock:id/timer_setup_digit_3',
        '4': 'com.google.android.deskclock:id/timer_setup_digit_4',
        '5': 'com.google.android.deskclock:id/timer_setup_digit_5',
        '6': 'com.google.android.deskclock:id/timer_setup_digit_6',
        '7': 'com.google.android.deskclock:id/timer_setup_digit_7',
        '8': 'com.google.android.deskclock:id/timer_setup_digit_8',
        '9': 'com.google.android.deskclock:id/timer_setup_digit_9'
    }

    # Enter each digit sequentially
    for digit in time_sequence:
        yield {
            'action_type': 'click',
            'resource_id': digit_to_resource_id[digit],
            'class_name': 'Button',
            'content': digit
        }

    return {"return_values": {}}
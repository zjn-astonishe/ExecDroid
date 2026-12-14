def create_calendar_event_1(event_title="Workshop on Annual Report", event_description="We will plan annual budget. Snacks will be provided.", event_time="13", event_duration=15):
    """
    Create a calendar event with specified title, description, date, time, and duration in a calendar application in two weeks

    Args:
        event_title (str): Title of the calendar event
        event_description (str): Description of the calendar event
        event_time (str): Time when the event starts
        event_duration (int): Duration of the event in minutes
    """
    # Extract hour from event_time parameter
    start_hour = event_time

    # Calculate end hour and minute based on duration
    start_hour_int = int(start_hour)
    end_minute = int(event_duration)

    # Ensure end minute doesn't exceed 59, adjust hour if needed
    if end_minute >= 60:
        end_hour = start_hour_int + (end_minute // 60)
        end_minute = end_minute % 60
    else:
        end_hour = start_hour_int

    # Format end time components with leading zeros if needed
    start_hour_str = f"{start_hour_int}"
    end_hour_str = f"{end_hour}"
    end_minute_str = f"{end_minute:02d}"

    # Open the Simple Calendar Pro app
    yield {'action_type': 'open_app', 'package': 'Simple Calendar Pro'}

    # Click the floating action button to create a new event
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/calendar_fab',
        'class_name': 'ImageButton',
        'content': 'New Event'
    }

    # Click the blue "Event" button in the bottom-right floating menu to open the event creation screen
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/calendar_fab',
        'class_name': 'ImageButton',
        'content': 'New Event'
    }

    # Type the event title into the Title field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_title',
        'class_name': 'EditText',
        'content': 'Title|Title',
        'input_text': event_title,
        'clear': True
    }

    # Click the start date field to open the date picker
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_date',
        'class_name': 'TextView',
        'content': 'October 15 (Sun)'
    }

    # Click the date "29" (October 29, 2023) in the date picker
    response = yield {
        'action_type': 'click',
        'class_name': 'View',
        'content': '29|29 October 2023'
    }

    # Click the "OK" button to confirm the selected date (Oct 29)
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    # Click the start time field to open the time picker
    # First read the current start time to use as content parameter
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_time',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if response.get('success'):
        current_start_time = response.get('value', f"{start_hour}:00")[0]
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_time',
            'class_name': 'TextView',
            'content': current_start_time
        }

        # Click the specified hour in the time picker
        response = yield {
            'action_type': 'click',
            'class_name': 'TextView',
            'content': f'{start_hour_str}|{start_hour_str} hours'
        }

        # Click OK to confirm the start time
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/material_timepicker_ok_button',
            'class_name': 'Button',
            'content': 'OK'
        }

    # Click the end time field to open the time picker
    # First read the current end time to use as content parameter
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_end_time',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if response.get('success'):
        current_end_time = response.get('value', f"{start_hour}:00")[0]
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/event_end_time',
            'class_name': 'TextView',
            'content': current_end_time
        }

        # Click the specified hour in the time picker
        response = yield {
            'action_type': 'click',
            'class_name': 'TextView',
            'content': f'{end_hour_str}|{end_hour_str} hours'
        }

        # Click the minute field to focus it
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/material_minute_tv',
            'class_name': 'View',
            'content': '00|0 minutes'
        }

        # Click the specified end minute in the time picker
        response = yield {
            'action_type': 'click',
            'class_name': 'TextView',
            'content': f'{end_minute_str}|{end_minute_str} minutes'
        }

        # Click OK to confirm the end time
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/material_timepicker_ok_button',
            'class_name': 'Button',
            'content': 'OK'
        }

    # Click the Description field to focus it
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_description',
        'class_name': 'EditText',
        'content': 'Description|Description'
    }

    # Type the event description into the Description field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_description',
        'class_name': 'EditText',
        'content': 'Description|Description',
        'input_text': event_description,
        'clear': True
    }

    # Click the "Save" button to create the event
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/save',
        'class_name': 'Button',
        'content': 'Save'
    }

    return {"return_values": {}}
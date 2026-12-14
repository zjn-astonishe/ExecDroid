def create_calendar_event_3(event_date="2023-10-18", event_time="0", event_title="Appointment for Annual Report", event_description="We will finalize upcoming project milestones.", event_duration=45):
    """
    Create a calendar event with specified date, time, title, description, and duration in Simple Calendar Pro

    Args:
        event_date: Date for the calendar event (default: 2023-10-18)
        event_time: Start time for the calendar event in military format (default: 0h)
        event_title: Title of the calendar event (default: Appointment for Annual Report)
        event_description: Description of the calendar event (default: We will finalize upcoming project milestones.)
        event_duration: Duration of the calendar event in minutes (default: 45)
    """
    # Parse the date to extract day, month, year for UI interaction
    year, month_str, day = event_date.split('-')
    month_names = ['', 'January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
    month_name = month_names[int(month_str)]

    # Calculate end time based on start time and duration
    start_hour = int(event_time)
    total_minutes = start_hour * 60 + event_duration
    end_hour = total_minutes // 60
    end_minute = total_minutes % 60
    end_time_str = f"{end_hour:02d}:{end_minute:02d}"
    start_time_str = f"{start_hour:02d}:00"

    # Open the app
    yield {'action_type': 'open_app', 'package': 'Simple Calendar Pro'}

    # Click the floating action button to create a new event
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/calendar_fab',
        'class_name': 'ImageButton',
        'content': 'New Event'
    }

    # Click the "Event" button in the expanded FAB menu
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/calendar_fab',
        'class_name': 'ImageButton',
        'content': 'New Event'
    }

    # Read the current title field content to use as content parameter
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_title',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    # Type the title into the title field
    if response.get('success'):
        title_content = response.get('value', [event_title])[0]
        yield {
            'action_type': 'type',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/event_title',
            'class_name': 'EditText',
            'content': f'{title_content}|{title_content}',
            'input_text': event_title,
            'clear': True
        }

    # Type the description into the description field
    # First read the current description content to use as content parameter
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_description',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if response.get('success'):
        desc_content = response.get('value', [''])[0]
        yield {
            'action_type': 'type',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/event_description',
            'class_name': 'EditText',
            'content': f'{desc_content}|{desc_content}',
            'input_text': event_description,
            'clear': True
        }

    # Click the start date field to open the date picker
    # First read the current date text to use as content parameter
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_date',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if response.get('success'):
        current_date_text = response.get('value', [f'{month_name} {int(day)}'])[0]
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_date',
            'class_name': 'TextView',
            'content': current_date_text
        }

        # Click the date cell for the specified day
        response = yield {
            'action_type': 'click',
            'class_name': 'View',
            'content': f'{int(day)}|{int(day)} {month_name} {year}'
        }

        # Click OK to confirm the selected date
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
        current_start_time = response.get('value', [start_time_str])[0]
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
            'content': f'{start_hour}|{start_hour} hours'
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
        current_end_time = response.get('value', [start_time_str])[0]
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
            'content': f'{end_hour}|{end_hour} hours'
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
            'content': f'{end_minute:02d}|{end_minute:02d} minutes'
        }

        # Click OK to confirm the end time
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/material_timepicker_ok_button',
            'class_name': 'Button',
            'content': 'OK'
        }

    # Click the save button to save the event
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/save',
        'class_name': 'Button',
        'content': 'Save'
    }

    return {"return_values": {}}
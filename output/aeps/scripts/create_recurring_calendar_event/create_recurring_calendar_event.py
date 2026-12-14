def create_recurring_calendar_event(event_title="Catch up on Budget Planning", start_date="2023-10-18", start_time_hour=21, recurrence_pattern="Weekly", duration_minutes=15, event_description="We will plan business objectives."):
    """
    Create a recurring calendar event with specified title, start date, time, recurrence pattern, duration, and description

    Args:
        event_title: Title of the calendar event
        start_date: Start date of the event in YYYY-MM-DD format
        start_time_hour: Start hour of the event in 24-hour format
        recurrence_pattern: How often the event recurs
        duration_minutes: Duration of each event occurrence in minutes
        event_description: Description of the calendar event
    """
    # Step 1: Open the app
    response = yield {'action_type': 'open_app', 'package': 'Simple Calendar Pro'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Click the FAB to create a new event
    response = yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.calendar.pro:id/calendar_fab', 'class_name': 'ImageButton', 'content': 'New Event'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Click the "Event" button in the FAB menu
    response = yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.calendar.pro:id/calendar_fab', 'class_name': 'ImageButton', 'content': 'New Event'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Type the event title
    # First, read the current title to use as content for accurate location
    resp = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_title',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not resp.get('success'):
        return {"return_values": {"error": resp.get('error')}}
    current_title = resp.get('value', [])[0] if resp.get('value') else ''
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_title',
        'class_name': 'EditText',
        'content': current_title,
        'input_text': event_title,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Click the start date field
    # Read the current start date to use as content
    resp = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_date',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not resp.get('success'):
        return {"return_values": {"error": resp.get('error')}}
    current_start_date = resp.get('value', [])[0] if resp.get('value') else ''
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_date',
        'class_name': 'TextView',
        'content': current_start_date
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 6: Click the date cell for the target start date (October 18, 2023)
    # Parse the start_date parameter to find the day number
    try:
        from datetime import datetime
        target_date = datetime.strptime(start_date, "%Y-%m-%d")
        target_day = str(target_date.day)
    except ValueError:
        return {"return_values": {"error": f"Invalid start_date format: {start_date}. Use YYYY-MM-DD."}}
    response = yield {'action_type': 'click', 'class_name': 'View', 'content': f'{target_day}|{target_day} {target_date.strftime("%B %Y")}'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 7: Click the "OK" button to confirm the date
    response = yield {'action_type': 'click', 'resource_id': 'android:id/button1', 'class_name': 'Button', 'content': 'OK'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 8: Click the start time field
    # Read the current start time to use as content
    resp = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_time',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not resp.get('success'):
        return {"return_values": {"error": resp.get('error')}}
    current_start_time = resp.get('value', [])[0] if resp.get('value') else ''
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_time',
        'class_name': 'TextView',
        'content': current_start_time
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 9: Set the start hour
    # Parse the start_time parameter to get the hour
    try:
        start_hour_int = int(start_time_hour)
    except Exception:
        return {"return_values": {"error": f"Invalid start_time format: {start_time_hour}."}}
    response = yield {'action_type': 'click', 'class_name': 'TextView', 'content': f'{start_hour_int}|{start_hour_int} hours'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 10: Click "OK" to confirm start time
    response = yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.calendar.pro:id/material_timepicker_ok_button', 'class_name': 'Button', 'content': 'OK'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 11: Click the end time field
    # Read the current end time to use as content
    resp = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_end_time',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not resp.get('success'):
        return {"return_values": {"error": resp.get('error')}}
    current_end_time = resp.get('value', [])[0] if resp.get('value') else ''
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_end_time',
        'class_name': 'TextView',
        'content': current_end_time
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 12-14: Set end time to start_time + duration
    # Calculate end hour and minute
    try:
        from datetime import datetime, timedelta
        start_datetime = datetime.strptime(f"{start_date} {start_hour_int}:00", "%Y-%m-%d %H:%M")
        end_datetime = start_datetime + timedelta(minutes=duration_minutes)
        end_hour = end_datetime.hour
        end_minute = end_datetime.minute
    except Exception:
        return {"return_values": {"error": "Failed to calculate end time from start_date and event_duration_minutes."}}

    # Click the hour option (Step 12)
    response = yield {'action_type': 'click', 'class_name': 'TextView', 'content': f'{end_hour}|{end_hour} hours'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the minute field to focus it (Step 13)
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/material_minute_tv',
        'class_name': 'View',
        'content': '00|0 minutes'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the minute option again (Step 14)
    response = yield {'action_type': 'click', 'class_name': 'TextView', 'content': f'{end_minute}|{end_minute} minutes'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 15: Click "OK" to confirm end time
    response = yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.calendar.pro:id/material_timepicker_ok_button', 'class_name': 'Button', 'content': 'OK'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 16: Click the recurrence field
    # Read the current recurrence text to use as content
    resp = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_repetition',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not resp.get('success'):
        return {"return_values": {"error": resp.get('error')}}
    current_repetition = resp.get('value', [])[0] if resp.get('value') else ''
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_repetition',
        'class_name': 'TextView',
        'content': current_repetition
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 17: Click the "Weekly" radio button
    response = yield {'action_type': 'click', 'class_name': 'RadioButton', 'content': recurrence_pattern, 'state': 'not selected'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 18: Click the description field
    # Read the current description to use as content
    resp = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_description',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not resp.get('success'):
        return {"return_values": {"error": resp.get('error')}}
    current_desc = resp.get('value', [])[0] if resp.get('value') else ''
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_description',
        'class_name': 'EditText',
        'content': current_desc
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 19: Type the event description
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_description',
        'class_name': 'EditText',
        'content': current_desc,
        'input_text': event_description,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 20: Click the "Save" button
    response = yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.calendar.pro:id/save', 'class_name': 'Button', 'content': 'Save'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
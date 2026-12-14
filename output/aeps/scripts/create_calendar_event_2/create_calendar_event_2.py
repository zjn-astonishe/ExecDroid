def create_calendar_event_2(event_title="Call with HR", event_description="We will prepare for annual budget.", event_date="October 16, 2023", event_time="19", event_duration=30):
    """
    Create a calendar event with specified title, description, date, time, and duration in Simple Calendar Pro

    Args:
        event_title (str): Title of the calendar event
        event_description (str): Description of the calendar event
        event_date (str): Date for the calendar event
        event_time (str): Start time for the calendar event
        event_duration (int): Duration of the calendar event in minutes
    """
    # Calculate end time based on start time and duration
    start_hour = int(event_time)
    end_hour = start_hour
    end_minute = event_duration

    # If duration exceeds 60 minutes, adjust hours and minutes
    if end_minute >= 60:
        additional_hours = end_minute // 60
        end_hour += additional_hours
        end_minute = end_minute % 60

    # Format the end time string
    end_time_str = f"{end_hour}:{end_minute:02d}"

    # Open the Simple Calendar Pro app
    yield {'action_type': 'open_app', 'package': 'Simple Calendar Pro'}

    # Click the floating action button (FAB) to create a new event
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/calendar_fab',
        'class_name': 'ImageButton',
        'content': 'New Event'
    }

    # Click on the date in the calendar grid to open the event creation interface
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/month_view_background',
        'class_name': 'View'
    }

    # Click the floating action button (FAB) again to open the event creation form
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/calendar_fab',
        'class_name': 'ImageButton',
        'content': 'New Event'
    }

    # Click on the "Event" option in the expanded FAB menu
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/fab_event_label',
        'class_name': 'TextView',
        'content': 'Event'
    }

    # Type the event title into the title field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_title',
        'class_name': 'EditText',
        'content': 'Title|Title',
        'input_text': event_title,
        'clear': True
    }

    # Click on the start date field to open the date picker
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_date',
        'class_name': 'TextView',
        'content': 'October 15 (Sun)'
    }

    # Click on the date in the date picker to select the event date
    response = yield {
        'action_type': 'click',
        'class_name': 'View',
        'content': '16|16 October 2023'
    }

    # Click OK to confirm the selected date
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    # Click on the start time field to open the time picker
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_start_time',
        'class_name': 'TextView',
        'content': '16:00'
    }

    # Click on the hour in the time picker to set the start time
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

    # Click on the end time field to open the time picker
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_end_time',
        'class_name': 'TextView',
        'content': f'{start_hour:02d}:00'
    }

    # Click on the minutes field in the time picker to enable minute selection
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/material_minute_tv',
        'class_name': 'View',
        'content': '00|0 minutes',
        'state': 'not checked'
    }

    # Click on the minute option in the time picker to set the end time
    response = yield {
        'action_type': 'click',
        'class_name': 'TextView',
        'content': f'{end_minute}|{end_minute} minutes'
    }

    # Click OK to confirm the end time
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/material_timepicker_ok_button',
        'class_name': 'Button',
        'content': 'OK'
    }

    # Click on the description field to focus it
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_description',
        'class_name': 'EditText',
        'content': 'Description|Description'
    }

    # Type the event description into the description field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_description',
        'class_name': 'EditText',
        'content': 'Description|Description',
        'input_text': event_description,
        'clear': True
    }

    # Click the Save button to save the event
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/save',
        'class_name': 'Button',
        'content': 'Save'
    }

    return {"return_values": {}}
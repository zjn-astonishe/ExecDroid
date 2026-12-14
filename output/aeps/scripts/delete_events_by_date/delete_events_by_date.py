def delete_events_by_date(target_date="2023-10-24"):
    """
    Delete all calendar events on a specified date in Simple Calendar Pro by navigating to the daily view and using the go to date functionality

    Args:
        target_date (str): The date for which all calendar events should be deleted, default=2023-10-24

    Returns:
        dict: Empty return values dictionary
    """
    # Step 1: Open Simple Calendar Pro app
    yield {'action_type': 'open_app', 'package': 'Simple Calendar Pro'}

    # Step 2: Click the "Change view" button to switch to daily view
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/change_view',
        'class_name': 'Button',
        'content': 'Change view'
    }

    # Step 3: Click "Daily view" option to switch to daily view
    yield {
        'action_type': 'click',
        'class_name': 'RadioButton',
        'content': 'Daily view',
        'state': 'not selected'
    }

    # Step 4: Click "More options" button to open the menu
    yield {
        'action_type': 'click',
        'class_name': 'ImageView',
        'content': 'More options'
    }

    # Step 5: Click "Go to date" option from the menu
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/title',
        'class_name': 'TextView',
        'content': 'Go to date'
    }

    # Step 6: Read the current day value to use in the click action
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/numberpicker_input',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {}}

    current_day = response.get('value', [])[1] if response.get('value') else ''

    # Step 6: Click on the day EditText to modify the day value
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/numberpicker_input',
        'class_name': 'EditText',
        'content': current_day
    }

    # Step 7: Type the target day to set it
    day_part = target_date.split('-')[2]  # Extract day part from date string like "2023-10-24"
    yield {
        'action_type': 'type',
        'resource_id': 'android:id/numberpicker_input',
        'class_name': 'EditText',
        'content': current_day,
        'input_text': day_part,
        'clear': True
    }

    # Step 8: Click on the date field once again as per user instruction
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/numberpicker_input',
        'class_name': 'EditText',
        'content': day_part
    }

    # Step 9: Click 'OK' button to confirm the date
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    # Now we need to delete all events on this date
    # We'll keep trying to delete events until there are none left

    # First, let's read the events to see what's available
    event_holders_response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_item_title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    event_holders = event_holders_response.get('value', [])
    for event_holder in event_holders:

        # Click on the event to open it
        yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/event_item_title',
            'class_name': 'TextView',
            'content': event_holder
        }

        # Click the Delete button
        yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/delete',
            'class_name': 'Button',
            'content': 'Delete'
        }

        # Click "Yes" button to confirm deletion
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/button1',
            'class_name': 'Button',
            'content': 'Yes'
        }

    return {"return_values": {}}
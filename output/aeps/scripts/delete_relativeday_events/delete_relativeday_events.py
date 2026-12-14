def delete_relativeday_events(target_date="October 17, 2023"):
    """
    Delete all events scheduled for a specific day in Simple Calendar Pro.
    Opens the app, switches to daily view, navigates to the target date,
    and deletes all events found on that day.

    Args:
        target_date (str): The date for which to delete all events.
                           Format: "Month Day, Year" (e.g., "October 17, 2023").
                           Default: "October 17, 2023".

    Returns:
        dict: A dictionary with key "return_values". No specific values are returned.
    """
    # Step 1: Open Simple Calendar Pro app
    response = yield {'action_type': 'open_app', 'package': 'Simple Calendar Pro'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Click the "Change view" button to switch from monthly view to daily view
    response = yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.calendar.pro:id/change_view', 'class_name': 'Button', 'content': 'Change view'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Click on "Daily view" radio button to switch to daily view
    response = yield {'action_type': 'click', 'class_name': 'RadioButton', 'content': 'Daily view', 'state': 'not selected'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click on "More options" button (three dots icon) to open the menu
    response = yield {'action_type': 'click', 'class_name': 'ImageView', 'content': 'More options'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Click on "Go to date" option from the More options menu
    response = yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.calendar.pro:id/title', 'class_name': 'TextView', 'content': 'Go to date'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Parse target_date to extract day (e.g., "17" from "October 17, 2023")
    # Assuming format "Month Day, Year"
    try:
        day_str = target_date.split()[1].rstrip(',')
    except (IndexError, AttributeError):
        day_str = "17"  # Fallback to default day

    # Step 6: Click on the day NumberPicker to change the day
    # First, read the current day to use as 'content' for accurate location
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/numberpicker_input',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}
    # USE the read value: get current day text for the click action
    current_day_text = response.get('value', [])[1] if response.get('value') else ''
    response = yield {'action_type': 'click', 'resource_id': 'android:id/numberpicker_input', 'class_name': 'EditText', 'content': current_day_text}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 7: Type the target day
    response = yield {'action_type': 'type', 'resource_id': 'android:id/numberpicker_input', 'class_name': 'EditText', 'content': current_day_text, 'input_text': day_str, 'clear': True}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 8: Click on the date field once more as per user instructions
    # Read again to get the updated day text for the click action
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/numberpicker_input',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}
    # USE the read value: get the typed day text for the click action
    updated_day_text = response.get('value', [])[0] if response.get('value') else ''
    response = yield {'action_type': 'click', 'resource_id': 'android:id/numberpicker_input', 'class_name': 'EditText', 'content': updated_day_text}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 9: Click the "OK" button to confirm the date selection
    response = yield {'action_type': 'click', 'resource_id': 'android:id/button1', 'class_name': 'Button', 'content': 'OK'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 10-13: Loop to delete all events on the target day
    # Step 10: First, let's read the events to see what's available
    event_titles_response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.calendar.pro:id/event_item_title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    event_titles = event_titles_response.get('value', [])
    for event_title in event_titles:

        # Step 11: Click on the event to open it
        yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/event_item_title',
            'class_name': 'TextView',
            'content': event_title
        }

        # Step 12: Click the Delete button
        yield {
            'action_type': 'click',
            'resource_id': 'com.simplemobiletools.calendar.pro:id/delete',
            'class_name': 'Button',
            'content': 'Delete'
        }

        # Step 13: Click "Yes" button to confirm deletion
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/button1',
            'class_name': 'Button',
            'content': 'Yes'
        }

    return {"return_values": {}}
def copy_text_to_clipboard(text_to_copy="Discount code: SAVE20"):
    """
    Copy specified text to the clipboard

    Args:
        text_to_copy (str): The text content to be copied to clipboard, default=Discount code: SAVE20
    """
    # Step 1: Click on the search bar
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.google.android.apps.nexuslauncher:id/search_container_hotseat',
        'class_name': 'FrameLayout',
        'content': 'Search'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Type the text into the search bar
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.google.android.apps.nexuslauncher:id/input',
        'class_name': 'EditText',
        'content': 'Search apps, web and more|Search apps, web and more',
        'input_text': text_to_copy
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Long press on the text to select it
    response = yield {
        'action_type': 'long_press',
        'resource_id': 'com.google.android.apps.nexuslauncher:id/input',
        'class_name': 'EditText',
        'content': f'Search apps, web and more|{text_to_copy}'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click on the "Select all" button
    response = yield {
        'action_type': 'click',
        'class_name': 'LinearLayout',
        'content': 'Select all'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Click on the "Copy" button
    response = yield {
        'action_type': 'click',
        'class_name': 'LinearLayout',
        'content': 'Copy'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
def delete_specific_android_file(file_name="YTCu_fine_queen.mp3", folder_name="Audiobooks", storage_area="sdk_gphone_x86_64"):
    """
    Delete a specific file from the Android filesystem located in folder within the device storage area

    Args:
        file_name: The name of the audio file to delete
        folder_name: The folder where the file is located
        storage_area: The storage area where the folder is located
    """
    # Step 1: Open the "Files" app
    response = yield {'action_type': 'open_app', 'package': 'Files'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Click the "Show roots" button to see the available storage areas
    response = yield {'action_type': 'click', 'class_name': 'ImageButton', 'content': 'Show roots'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Click on the specified storage area
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': storage_area
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click on the specified folder
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': folder_name
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Click on the "Search" button
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.google.android.documentsui:id/option_menu_search',
        'class_name': 'TextView',
        'content': 'Search'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 6: Type the file name into the search bar
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.google.android.documentsui:id/search_src_text',
        'class_name': 'AutoCompleteTextView',
        'content': 'Search…|Search…',
        'input_text': file_name,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 7: Long press on the specified file to select it (found via search)
    response = yield {
        'action_type': 'long_press',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': file_name
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 8: Click the "Delete" button
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.google.android.documentsui:id/action_menu_delete',
        'class_name': 'TextView',
        'content': 'Delete'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 9: Click the "OK" button to confirm the deletion
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
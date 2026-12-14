def move_file_between_folders(source_folder="Audiobooks", destination_folder="DCIM", file_name="nature_pics.jpg", storage_area="sdk_gphone64_x86_64"):
    """
    Move a file from one folder to another within the Android filesystem storage area

    Args:
        source_folder (str): The source folder where the file is located, default=Audiobooks
        destination_folder (str): The destination folder where the file should be moved, default=DCIM
        file_name (str): The name of the file to be moved, default=nature_pics.jpg
        storage_area (str): The storage area where the folders are located, default=sdk_gphone_x86_64
    """
    # Step 1: Open the "Files" app
    yield {'action_type': 'open_app', 'package': 'Files'}

    # Step 2: Click the "Show roots" button to navigate to the storage areas
    yield {'action_type': 'click', 'class_name': 'ImageButton', 'content': 'Show roots'}

    # Step 3: Click on the storage area
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    storage_titles = response.get('value', [])
    target_storage = None
    for title in storage_titles:
        if storage_area.lower() == title.lower():
            target_storage = title
            break

    if target_storage:
        yield {'action_type': 'click', 'resource_id': 'android:id/title', 'class_name': 'TextView', 'content': target_storage}
    else:
        return {"return_values": {"error": f"Storage area {storage_area} not found"}}

    # Step 4: Click on the source folder
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    folder_titles = response.get('value', [])
    if source_folder in folder_titles:
        yield {'action_type': 'click', 'resource_id': 'android:id/title', 'class_name': 'TextView', 'content': source_folder}
    else:
        return {"return_values": {"error": f"Source folder {source_folder} not found"}}

    # Step 5: Click on the "Search" button
    yield {'action_type': 'click', 'resource_id': 'com.google.android.documentsui:id/option_menu_search', 'class_name': 'TextView', 'content': 'Search'}

    # Step 6: Type the file name into the search bar
    yield {
        'action_type': 'type',
        'resource_id': 'com.google.android.documentsui:id/search_src_text',
        'class_name': 'AutoCompleteTextView',
        'content': 'Search…|Search…',
        'input_text': file_name,
        'clear': True
    }

    # Step 7: Long press on the file to select it
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    file_titles = response.get('value', [])
    if file_name in file_titles:
        yield {'action_type': 'long_press', 'resource_id': 'android:id/title', 'class_name': 'TextView', 'content': file_name}
    else:
        return {"return_values": {"error": f"File {file_name} not found in current view"}}

    # Step 8: Tap the "More options" button
    yield {'action_type': 'click', 'class_name': 'ImageView', 'content': 'More options'}

    # Step 9: Tap the "Move to..." option
    yield {'action_type': 'click', 'resource_id': 'com.google.android.documentsui:id/title', 'class_name': 'TextView', 'content': 'Move to…'}

    # Step 10: Click the "Show roots" button
    yield {'action_type': 'click', 'class_name': 'ImageButton', 'content': 'Show roots'}

    # Step 11: Click on the storage area again
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    storage_titles = response.get('value', [])
    target_storage = None
    for title in storage_titles:
        if storage_area.lower() in title.lower():
            target_storage = title
            break

    if target_storage:
        yield {'action_type': 'click', 'resource_id': 'android:id/title', 'class_name': 'TextView', 'content': target_storage}
    else:
        return {"return_values": {"error": f"Storage area {storage_area} not found"}}

    # Step 12: Click on the destination folder
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    folder_titles = response.get('value', [])
    if destination_folder in folder_titles:
        yield {'action_type': 'click', 'resource_id': 'android:id/title', 'class_name': 'TextView', 'content': destination_folder}
    else:
        return {"return_values": {"error": f"Destination folder {destination_folder} not found"}}

    # Step 13: Click the "MOVE" button
    yield {'action_type': 'click', 'resource_id': 'android:id/button1', 'class_name': 'Button', 'content': 'MOVE'}

    # Step 14: Go back to the root of the storage area
    yield {'action_type': 'click', 'class_name': 'ImageButton', 'content': 'Back'}

    # Step 15: Click on the storage area to go back to the root of the storage area
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.google.android.documentsui:id/breadcrumb_text',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    breadcrumb_texts = response.get('value', [])
    target_breadcrumb = None
    for text in breadcrumb_texts:
        if storage_area.lower() in text.lower():
            target_breadcrumb = text
            break

    if target_breadcrumb:
        yield {'action_type': 'click', 'resource_id': 'com.google.android.documentsui:id/breadcrumb_text', 'class_name': 'TextView', 'content': target_breadcrumb}
    else:
        return {"return_values": {"error": f"Storage area {storage_area} not found in breadcrumbs"}}

    # Step 16: Click on the destination folder to verify the move
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    folder_titles = response.get('value', [])
    if destination_folder in folder_titles:
        yield {'action_type': 'click', 'resource_id': 'android:id/title', 'class_name': 'TextView', 'content': destination_folder}
    else:
        return {"return_values": {"error": f"Destination folder {destination_folder} not found"}}

    return {"return_values": {}}
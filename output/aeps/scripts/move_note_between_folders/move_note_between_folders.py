def move_note_between_folders(note_name="warm_unicorn_final.txt", source_folder="MeetingMinutes", destination_folder="DailyNotes"):
    """
    Move a note between folders in the Markor app

    Args:
        note_name: The name of the note file to move
        source_folder: The folder to move the note from
        destination_folder: The folder to move the note to
    """
    # Step 1: Open the Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 2: Click on the source folder to open it
    # First read the folder content to get the exact text
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the source folder in the list
    folder_found = False
    for item in response.get('value', []):
        if f"Folder {source_folder}" in item:
            yield {
                'action_type': 'click',
                'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
                'class_name': 'LinearLayout',
                'content': item
            }
            folder_found = True
            break

    if not folder_found:
        return {"return_values": {"error": f"Source folder {source_folder} not found"}}

    # Step 3: Long-press on the target file to open the context menu
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the note file in the list
    file_found = False
    for item in response.get('value', []):
        if f"File {note_name}" in item:
            yield {
                'action_type': 'long_press',
                'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
                'class_name': 'LinearLayout',
                'content': item
            }
            file_found = True
            break

    if not file_found:
        return {"return_values": {"error": f"Note file {note_name} not found in {source_folder}"}}

    # Step 4: Click the three-dot "More options" button in the top-right corner of the toolbar
    yield {
        'action_type': 'click',
        'class_name': 'ImageView',
        'content': 'More options'
    }

    # Step 5: Click on the "Move" option in the context menu
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/title',
        'class_name': 'TextView',
        'content': 'Move'
    }

    # Step 6: Click on the parent folder to navigate to the parent directory where destination folder resides
    # Read available folders to find the parent directory
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Look for a parent folder like "markor" or similar
    parent_folder_clicked = False
    for item in response.get('value', []):
        if "Folder markor" in item or "/storage/emulated/0/Documents/markor" in item:
            yield {
                'action_type': 'click',
                'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
                'class_name': 'LinearLayout',
                'content': item
            }
            parent_folder_clicked = True
            break

    if not parent_folder_clicked:
        # If we can't find a specific parent folder, just go back to root
        # We'll look for the destination folder directly in the current view
        pass

    # Step 7: Click on the destination folder to select it as the destination
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the destination folder in the list
    dest_folder_found = False
    for item in response.get('value', []):
        if f"Folder {destination_folder}" in item:
            yield {
                'action_type': 'click',
                'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
                'class_name': 'LinearLayout',
                'content': item
            }
            dest_folder_found = True
            break

    if not dest_folder_found:
        return {"return_values": {"error": f"Destination folder {destination_folder} not found"}}

    # Step 8: Click the "SELECT THIS FOLDER" button to confirm and execute the move
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/ui__filesystem_dialog__button_ok',
        'class_name': 'TextView',
        'content': 'SELECT THIS FOLDER'
    }

    return {"return_values": {}}
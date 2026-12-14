def update_and_rename_markdown_file(file_name="2023_09_18_fair_fox.md", new_content="GXlTgymER81ZunTxTyap", new_file_name="strong_vase_copy.md"):
    """
    Update the content of a markdown file and rename it in the Markor app

    Args:
        file_name: The name of the markdown file to update
        new_content: The new content to replace the existing file content
        new_file_name: The new name for the file after updating
    """
    # Step 1: Open the Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 2: Search for the file to locate it
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_search',
        'class_name': 'Button',
        'content': 'Search'
    }

    # Type the file name in the search box
    yield {
        'action_type': 'type',
        'resource_id': '',
        'class_name': 'EditText',
        'content': 'Search|Search',
        'input_text': file_name,
        'clear': True
    }

    # Click on the "OK" button
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    # Click on the searched file to open it
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/text1',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    file_items = response.get('value', [])
    target_file_found = False

    for item in file_items:
        if file_name == item:
            # Found the target file, click on it
            yield {
                'action_type': 'click',
                'resource_id': 'android:id/text1',
                'class_name': 'TextView',
                'content': item
            }
            target_file_found = True
            break

    if not target_file_found:
        return {"return_values": {"error": f"File {file_name} not found"}}

    # Now we're in the editor, need to move cursor to start and update content
    # First, read the current content to understand the editor state
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_editor_content = response.get('value', [])[0] if response.get('value') else ''

    # Type the new content at the beginning of the editor
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': current_editor_content,
        'input_text': new_content,
        'clear': True
    }

    # Step 3: Click the Save button
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_save',
        'class_name': 'Button',
        'content': 'Save'
    }

    # Step 4: Click the "More options" button (three vertical dots)
    yield {
        'action_type': 'click',
        'class_name': 'ImageView',
        'content': 'More options'
    }

    # Step 5: Click on the "File Browser" menu item to return to the file list
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/title',
        'class_name': 'TextView',
        'content': 'File Browser'
    }

    # Step 6: Long-press the file to open the context menu
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    file_items = response.get('value', [])
    target_file_found = False

    for item in file_items:
        if file_name == item.split(' ')[1]:
            # Found the target file, long press on it
            yield {
                'action_type': 'long_press',
                'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
                'class_name': 'LinearLayout',
                'content': item
            }
            target_file_found = True
            break

    if not target_file_found:
        return {"return_values": {"error": f"File {file_name} not found after editing"}}

    # Step 7: Click the Rename button in the toolbar
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_rename_selected_item',
        'class_name': 'Button',
        'content': 'Rename'
    }

    # Read the current filename in the rename dialog
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/new_name',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_filename = response.get('value', [])[0] if response.get('value') else ''

    # Type the new filename
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_name',
        'class_name': 'EditText',
        'content': current_filename,
        'input_text': new_file_name,
        'clear': True
    }

    # Step 8: Click the "OK" button to confirm the rename
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    return {"return_values": {}}
def update_and_rename_markor_note(note_filename="proud_snake_edited.md", text_to_add="oKRLkNGU9fADUuru55Gc", new_filename="27eq_funny_bear.txt"):
    """
    Update a Markor note by adding text at the beginning and rename the file

    Args:
        note_filename: The filename of the Markor note to update
        text_to_add: The text to add at the beginning of the note
        new_filename: The new filename after renaming
    """
    # Open the Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Find and click on the target file to open it for editing
    # First, read the file element to get its exact content
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the specific file in the list
    file_elements = response.get('value', [])
    target_file_content = None
    for element in file_elements:
        if note_filename in element:
            target_file_content = element
            break

    if not target_file_content:
        return {"return_values": {"error": f"File {note_filename} not found"}}

    # Click on the file to open it
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': target_file_content
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Now we're in the editor, need to move cursor to the start and add text
    # First, read the current content to know what we're working with
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_content = response.get('value', [''])[0] if response.get('value') else ''

    # Add the new text with a blank line before the existing content
    updated_content = text_to_add + "\n\n" + current_content

    # Type the updated content (this replaces the entire content)
    response = yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': current_content,
        'input_text': updated_content,
        'clear': True
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the Save button
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_save',
        'class_name': 'Button',
        'content': 'Save'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Press the system Back button to close the editor and return to the file list
    yield {'action_type': 'system_button', 'button': 'Back'}
    yield {'action_type': 'system_button', 'button': 'Back'}

    # Long-press on the file to open context menu
    # First, read the file element again to get its updated content
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the specific file in the list again
    file_elements = response.get('value', [])
    target_file_content = None
    for element in file_elements:
        if note_filename == element.split(' ')[1]:
            target_file_content = element
            break

    if not target_file_content:
        return {"return_values": {"error": f"File {note_filename} not found after saving"}}

    # Long-press on the file to open context menu
    response = yield {
        'action_type': 'long_press',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': target_file_content
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the "Rename" button
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_rename_selected_item',
        'class_name': 'Button',
        'content': 'Rename'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the current filename in the rename dialog to use as content locator
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/new_name',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_filename_in_dialog = response.get('value', [''])[0] if response.get('value') else ''

    # Type the new filename into the rename input field
    response = yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_name',
        'class_name': 'EditText',
        'content': current_filename_in_dialog,
        'input_text': new_filename,
        'clear': True
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the "OK" button to confirm the rename
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
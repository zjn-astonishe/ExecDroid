def edit_markor_note(note_name='note_VkLxB.md', content_to_add='Book club meets next Tuesday to discuss "1984"', edit_type='append'):
    """
    Edit a note in Markor by adding content to the bottom and extracting the primary goal

    Args:
        note_name: The name of the note file to edit
        content_to_add: The content to add to the bottom of the note

    Returns:
        dict: Empty return values dictionary
    """
    # Open the Markor app
    response = yield {
        'action_type': 'open_app',
        'package': 'Markor'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find and click on the target note file to open it for editing
    # First, read the available files to locate our target note
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Look for the specific note file in the returned values
    file_items = response.get('value', [])
    target_file_found = False

    for item in file_items:
        if note_name == item.split(' ')[1]:
            # Click on the target note file
            response = yield {
                'action_type': 'click',
                'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
                'class_name': 'LinearLayout',
                'content': item
            }
            target_file_found = True
            break

    if not target_file_found:
        return {"return_values": {"error": f"Note {note_name} not found"}}

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Now append the content to the end of the note
    # First, read the current content of the note to get the EditText resource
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

    # Add the new content to the existing content
    if edit_type == 'prepend':
        updated_content = content_to_add + '\n' + current_content
    elif edit_type == 'append':
        updated_content = current_content + '\n' + content_to_add
    elif edit_type == 'replace':
        updated_content = current_content

    # Type the updated content into the editor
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

    # Save the changes
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_save',
        'class_name': 'Button',
        'content': 'Save'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
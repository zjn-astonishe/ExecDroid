def merge_markor_notes(source_note_filenames=['k3TK_glad_horse.txt', 'SdSg_fine_violin.md', 'busy_unicorn_final.md'], destination_note_name='0WV0jAmG'):
    """
    Merge the contents of multiple Markor notes into a new note with specified name,
    adding line breaks between each note's content.

    Args:
        source_note_filenames: List of source note filenames to merge in order
        destination_note_name: Name of the new note to create with merged content

    Returns:
        dict: Empty return values dictionary
    """
    # Open the Markor application
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Process the first source note
    first_source = source_note_filenames[0]

    # Find and open the first source note
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Look for the first source note in the file list
    found_first_note = False
    for item in response.get('value', []):
        if first_source in item:
            response = yield {
                'action_type': 'click',
                'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
                'class_name': 'LinearLayout',
                'content': item
            }
            found_first_note = True
            break

    if not found_first_note:
        return {"return_values": {"error": f"Could not find source note: {first_source}"}}

    # Copy the content of the first note
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    first_content = response.get('value', [])[0] if response.get('value') else ''

    # Go back to the file browser twice
    yield {'action_type': 'system_button', 'button': 'back'}

    # Process the second source note
    second_source = source_note_filenames[1]

    # Find and open the first source note
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Look for the first source note in the file list
    found_second_note = False
    for item in response.get('value', []):
        if second_source in item:
            response = yield {
                'action_type': 'click',
                'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
                'class_name': 'LinearLayout',
                'content': item
            }
            found_second_note = True
            break

    if not found_second_note:
        return {"return_values": {"error": f"Could not find source note: {second_source}"}}

    # Copy the content of the second note
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    second_content = response.get('value', [])[0] if response.get('value') else ''

    # Go back to the file browser twice
    yield {'action_type': 'system_button', 'button': 'back'}

    # Process the third source note
    third_source = source_note_filenames[2]

        # Find and open the first source note
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Look for the first source note in the file list
    found_third_note = False
    for item in response.get('value', []):
        if third_source in item:
            response = yield {
                'action_type': 'click',
                'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
                'class_name': 'LinearLayout',
                'content': item
            }
            found_third_note = True
            break

    if not found_third_note:
        return {"return_values": {"error": f"Could not find source note: {third_source}"}}

    # Copy the content of the second note
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    third_content = response.get('value', [])[0] if response.get('value') else ''

    # Go back to the file browser twice
    yield {'action_type': 'system_button', 'button': 'back'}

        # Create a new note with the destination name
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/fab_add_new_item',
        'class_name': 'ImageButton',
        'content': 'Create a new file or folder'
    }

    # Type the destination note name
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': 'Title|Title',
        'input_text': destination_note_name,
        'clear': True
    }

    # Click OK
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    final_cotent = first_content + '\n' + second_content + '\n' + third_content.strip('\n')
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': '',
        'input_text': final_cotent,
        'clear': True
    }

    # Save the merged note
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_save',
        'class_name': 'Button',
        'content': 'Save'
    }

    # Go back to the file browser
    yield {'action_type': 'system_button', 'button': 'back'}
    yield {'action_type': 'system_button', 'button': 'back'}

    return {"return_values": {}}
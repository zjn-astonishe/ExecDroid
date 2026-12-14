def delete_markor_note(note_name="clever_rabbit_backup"):
    """
    Delete a note in the Markor app by name

    Args:
        note_name (str): The name of the note to delete in Markor

    Returns:
        dict: Empty return values dictionary
    """
    # Step 1: Open the Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 2: Read the file list to find the target note with its full content
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
        'class_name': 'LinearLayout',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {}}

    # Find the note with the specified name in the read results
    note_found = None
    for item in response.get('value', []):
        if note_name == item.split(' ')[1]:
            note_found = item
            break

    if note_found:
        # Long press on the found note to open context menu
        response = yield {
            'action_type': 'long_press',
            'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
            'class_name': 'LinearLayout',
            'content': note_found
        }

        if response.get('success'):
            # Step 3: Click the Delete button in the toolbar
            response = yield {
                'action_type': 'click',
                'resource_id': 'net.gsantner.markor:id/action_delete_selected_items',
                'class_name': 'Button',
                'content': 'Delete'
            }

            if response.get('success'):
                # Step 4: Confirm deletion by clicking OK in the dialog
                yield {
                    'action_type': 'click',
                    'resource_id': 'android:id/button1',
                    'class_name': 'Button',
                    'content': 'OK'
                }

    return {"return_values": {}}
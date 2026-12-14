def delete_all_markor_notes():
    """
    Delete all notes in the Markor app

    This function opens the Markor app and deletes all notes by:
    1. Opening the Markor application
    2. Long-pressing each note to select it
    3. Tapping the Delete button in the toolbar
    4. Confirming the deletion in the dialog
    5. Repeating for all remaining notes until none are left
    """
    # Open the Markor app
    response = yield {
        'action_type': 'open_app',
        'package': 'Markor'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Loop to delete all notes until there are none left
    while True:
        # Read all note items to see if any remain
        response = yield {
            'action_type': 'read',
            'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
            'class_name': 'LinearLayout',
            'content': '',
            'content_type': 'text'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        note_elements = response.get('value', [])

        # If no notes found, exit the loop
        if len(note_elements) == 1:
            break

        # Long-press the first note to select it
        first_note_content = note_elements[1]
        response = yield {
            'action_type': 'long_press',
            'resource_id': 'net.gsantner.markor:id/opoc_filesystem_item__root',
            'class_name': 'LinearLayout',
            'content': first_note_content
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        # Click the Delete button in the toolbar
        response = yield {
            'action_type': 'click',
            'resource_id': 'net.gsantner.markor:id/action_delete_selected_items',
            'class_name': 'Button',
            'content': 'Delete'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        # Click the OK button in the confirmation dialog
        response = yield {
            'action_type': 'click',
            'resource_id': 'android:id/button1',
            'class_name': 'Button',
            'content': 'OK'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
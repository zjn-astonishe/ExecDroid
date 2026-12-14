def create_and_save_markor_note(filename="proud_ant_final.md"):
    """
    Create and save a note in Markor with a specified filename and content

    Args:
        filename: The name of the file to create and save (default: proud_ant_final.md)
    """
    # Remove .md extension for typing in the dialog
    filename_without_ext = filename.split('.')[0] if '.' in filename else filename

    # Step 1: Open the Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 2: Click the red "+" floating action button to create a new file
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/fab_add_new_item',
        'class_name': 'ImageButton',
        'content': 'Create a new file or folder'
    }

    # Step 3: Type the filename into the focused Name field
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': 'Title|Title',  # This is the initial content in the field
        'input_text': filename_without_ext,
        'clear': True
    }
    ext = '.' + filename.split('.')[-1]
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__ext',
        'class_name': 'EditText',
        'content': '.md',
        'input_text': ext,
        'clear': True
    }

    # Step 4: Click the "OK" button to create and open the note
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    # Step 5: Long press on the editor area to bring up the paste context menu
    yield {
        'action_type': 'long_press',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': ''  # No specific content needed for long press
    }

    # Step 6: Click the "Paste" option in the context menu
    yield {
        'action_type': 'click',
        'class_name': 'LinearLayout',
        'content': 'Paste'
    }

    # Step 7: Click the Save button in the toolbar to save the note
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_save',
        'class_name': 'Button',
        'content': 'Save'
    }

    return {"return_values": {}}
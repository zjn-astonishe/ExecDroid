def create_markor_note(filename="AIZp_fierce_queen.md", content="Parents' evening at school this Wednesday."):
    """
    Create a new note in Markor with a specified filename and text content

    Args:
        filename: The name of the file to create including extension
        content: The text content to add to the note
    """
    # Step 1: Open the Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 2: Click the red "+" button to create a new file
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/fab_add_new_item',
        'class_name': 'ImageButton',
        'content': 'Create a new file or folder'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Read the current name field content to use as locator
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_name_content = response.get('value', [])[0] if response.get('value') else ''

    # Type the filename (without extension for the input field) into the name field
    filename_without_ext = filename.split('.')[0] if '.' in filename else filename
    response = yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': current_name_content,
        'input_text': filename_without_ext,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    ext = '.' + filename.split('.')[-1]
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__ext',
        'class_name': 'EditText',
        'content': '.md',
        'input_text': ext,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click the "OK" button to create the file
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Read the editor content to use as locator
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

    # Type the specified text into the note
    response = yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': current_editor_content,
        'input_text': content
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 6: Click the save button
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_save',
        'class_name': 'Button',
        'content': 'Save'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 7: Use system back button to return to the File Browser page
    yield {'action_type': 'system_button', 'button': 'Back'}

    return {"return_values": {}}
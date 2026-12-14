def create_markor_folder(folder_name="folder_20260408_171812"):
    """
    Create a new folder in Markor with a specified name

    Args:
        folder_name: The name of the folder to create in Markor, default=folder_20260408_171812
    """
    # Step 1: Open the Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 2: Click the floating action button (FAB) to create a new item
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/fab_add_new_item',
        'class_name': 'ImageButton',
        'content': 'Create a new file or folder'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Type the folder name into the Name field
    # First read the current content to use as 'content' field for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_content = response.get('value', [])[0] if response.get('value') else 'Title|Title'

    response = yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': current_content,
        'input_text': folder_name,
        'clear': True
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click the FOLDER button to set the item type to folder
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/button3',
        'class_name': 'Button',
        'content': 'FOLDER'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
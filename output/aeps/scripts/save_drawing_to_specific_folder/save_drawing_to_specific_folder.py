def save_drawing_to_specific_folder(drawing_name="adipiscing_super_elephant_WQCh.png", folder_path="Pictures", storage_area="sdk_gphone_x86_64"):
    """
    Create a new drawing in Simple Draw Pro and save it to a specified folder with a given filename

    Args:
        drawing_name: The name of the drawing file to create
        folder_path: The folder path where the drawing should be saved
        storage_area: The storage area where the folder is located
    """
    # Open Simple Draw Pro app
    yield {'action_type': 'open_app', 'package': 'Simple Draw Pro'}

    # Click the Save button to initiate the save process
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.draw.pro:id/menu_save',
        'class_name': 'Button',
        'content': 'Save'
    }

    # Read the current filename to use as content for the EditText field
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.draw.pro:id/save_image_filename',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_filename = response.get('value', [])[0] if response.get('value') else 'Filename|image_2023_10_15_15_34_51'

    # Click on the EditText field to select all existing text
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.draw.pro:id/save_image_filename',
        'class_name': 'EditText',
        'content': current_filename
    }

    # Type the new filename to replace the current filename
    yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.draw.pro:id/save_image_filename',
        'class_name': 'EditText',
        'content': current_filename,
        'input_text': drawing_name.split('.')[0],  # Remove extension since app adds it automatically
        'clear': True
    }

    # Click the appropriate image format radio button
    yield {
        'action_type': 'click',
        'resource_id': f'com.simplemobiletools.draw.pro:id/save_image_radio_{drawing_name.split('.')[1]}',
        'class_name': 'RadioButton',
        'content': '.' + drawing_name.split('.')[1],
    }

    # Click the OK button to save the file with the new name
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    # Click the "Show roots" button to open the navigation drawer and access storage locations
    yield {
        'action_type': 'click',
        'class_name': 'ImageButton',
        'content': 'Show roots'
    }

    # Read the available storage areas to find the target storage area
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    storage_areas = response.get('value', [])

    # Find and click on the target storage area
    target_storage_found = False
    for storage in storage_areas:
        if storage_area.lower() in storage.lower():
            yield {
                'action_type': 'click',
                'resource_id': 'android:id/title',
                'class_name': 'TextView',
                'content': storage
            }
            target_storage_found = True
            break

    if not target_storage_found:
        # If exact match not found, try to find similar storage area
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': storage_area
        }

    # Read the folders in the selected storage area
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    folders = response.get('value', [])

    # Find and click on the target folder
    target_folder_found = False
    for folder in folders:
        if folder_path.lower() in folder.lower():
            yield {
                'action_type': 'click',
                'resource_id': 'android:id/title',
                'class_name': 'TextView',
                'content': folder
            }
            target_folder_found = True
            break

    if not target_folder_found:
        # If exact match not found, try to find similar folder
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': folder_path
        }

    # Click the SAVE button to save the file in the selected folder
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'SAVE'
    }

    # Verify the file was saved by opening the Files app and navigating to the same location
    yield {'action_type': 'open_app', 'package': 'Files'}

    # Click the "Show roots" button to open the navigation drawer
    yield {
        'action_type': 'click',
        'class_name': 'ImageButton',
        'content': 'Show roots'
    }

    # Read the available storage areas again in the Files app
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    storage_areas_files = response.get('value', [])

    # Find and click on the target storage area in Files app
    target_storage_found_files = False
    for storage in storage_areas_files:
        if storage_area.lower() in storage.lower():
            yield {
                'action_type': 'click',
                'resource_id': 'android:id/title',
                'class_name': 'TextView',
                'content': storage
            }
            target_storage_found_files = True
            break

    if not target_storage_found_files:
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': storage_area
        }

    # Read the folders in the selected storage area in Files app
    response = yield {
        'action_type': 'read',
        'resource_id': 'android:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    folders_files = response.get('value', [])

    # Find and click on the target folder in Files app
    target_folder_found_files = False
    for folder in folders_files:
        if folder_path.lower() in folder.lower():
            yield {
                'action_type': 'click',
                'resource_id': 'android:id/title',
                'class_name': 'TextView',
                'content': folder
            }
            target_folder_found_files = True
            break

    if not target_folder_found_files:
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/title',
            'class_name': 'TextView',
            'content': folder_path
        }

    return {"return_values": {}}
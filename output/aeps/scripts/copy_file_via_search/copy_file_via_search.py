def copy_file_via_search(source_directory="DCIM", target_directory="Download", file_name="receipt_fancy_banana_copy.jpg"):
    """
    Copy a file from one directory to another using search functionality to locate the target file

    Args:
        source_directory (str): The source directory where the file is located, default=DCIM
        target_directory (str): The target directory where the file copy will be saved, default=Download
        file_name (str): The name of the file to be copied, default=receipt_fancy_banana_copy.jpg
    """
    # Step 1: Open the Simple Gallery Pro app
    yield {'action_type': 'open_app', 'package': 'Simple Gallery Pro'}

    # Step 2: Click on the search icon
    yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.gallery.pro:id/top_toolbar_search_icon', 'class_name': 'ImageView', 'content': 'Back'}

    # Step 3: Type the file name in the search bar
    yield {'action_type': 'type', 'resource_id': 'com.simplemobiletools.gallery.pro:id/top_toolbar_search', 'class_name': 'EditText', 'content': 'Search folders|Search folders', 'input_text': file_name, 'clear': True}

    # Step 4: Click on "Switch to file search across all visible folders"
    yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.gallery.pro:id/directories_switch_searching', 'class_name': 'TextView', 'content': 'Switch to file search across all visible folders'}

    # Step 5: Type the file name again in the search bar after switching to file search
    yield {'action_type': 'type', 'resource_id': 'com.simplemobiletools.gallery.pro:id/top_toolbar_search', 'class_name': 'EditText', 'content': 'Search folders|Search files', 'input_text': file_name, 'clear': True}

    # Step 6: Long press on the image to select it
    yield {'action_type': 'long_press', 'resource_id': 'com.simplemobiletools.gallery.pro:id/media_item_holder', 'class_name': 'RelativeLayout'}

    # Step 7: Click on the "More options" button
    yield {'action_type': 'click', 'class_name': 'ImageView', 'content': 'More options'}

    # Step 8: Click on "Copy to"
    yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.gallery.pro:id/title', 'class_name': 'TextView', 'content': 'Copy to'}

    # Step 9: Click on "Other folder"
    yield {'action_type': 'click', 'resource_id': 'android:id/button3', 'class_name': 'Button', 'content': 'Other folder'}

    # Step 10: Click on "Internal"
    yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.gallery.pro:id/breadcrumb_text', 'class_name': 'TextView', 'content': 'Internal'}

    # Step 11: Click on the radio button for "Internal"
    yield {'action_type': 'click', 'class_name': 'RadioButton', 'content': 'Internal', 'state': 'selected'}

    # Step 12: Click on the target directory folder
    yield {'action_type': 'click', 'resource_id': 'com.simplemobiletools.gallery.pro:id/list_item_name', 'class_name': 'TextView', 'content': target_directory}

    # Step 13: Click "OK" to paste the file
    yield {'action_type': 'click', 'resource_id': 'android:id/button1', 'class_name': 'Button', 'content': 'OK'}

    return {"return_values": {}}
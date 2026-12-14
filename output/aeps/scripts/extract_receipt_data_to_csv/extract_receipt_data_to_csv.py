def extract_receipt_data_to_csv(receipt_image_name="receipt.png", output_file_name="receipt.md"):
    """
    Extract transaction data from a receipt image and create a CSV file with date, item, and amount information

    Args:
        receipt_image_name: Name of the receipt image file to process (default: receipt.png)
        output_file_name: Name of the output markdown file to create (default: receipt.md)
    """
    # Step 1: Open Simple Gallery Pro app to view receipt.png
    yield {'action_type': 'open_app', 'package': 'Simple Gallery Pro'}

    # Step 2: Use the search bar to search for the image file
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/top_toolbar_search',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {}}

    search_content = response.get('value', [])[0] if response.get('value') else 'Search folders|Search folders'
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/top_toolbar_search',
        'class_name': 'EditText',
        'content': search_content
    }

    # Step 3: Type the image file name in the search bar to locate the file
    yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/top_toolbar_search',
        'class_name': 'EditText',
        'content': search_content,
        'input_text': receipt_image_name,
        'clear': True
    }

    # Step 5: Click on the image file to open it
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/medium_name',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {}}

    file_content = response.get('value', [])[0] if response.get('value') else receipt_image_name
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/medium_name',
        'class_name': 'TextView',
        'content': file_content
    }

    # Step 6: Use OCR (read action with content_type "picture") to extract all expense text from the image
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/subsampling_view',
        'class_name': 'ImageView',
        'content': '',
        'content_type': 'picture'
    }
    if not response.get('success'):
        return {"return_values": {}}

    extracted_text = response.get('value', [])

    # Step 6: Open Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 7: Click on the red plus button (fab_add_new_item) to create a new file
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/fab_add_new_item',
        'class_name': 'ImageButton',
        'content': 'Create a new file or folder'
    }

    # Step 8: Type the output file name in the Title field (without extension for now)
    filename_without_ext = output_file_name.replace('.md', '')
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    title_content = response.get('value', [])[0] if response.get('value') else 'Title|Title'
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': title_content,
        'input_text': filename_without_ext,
        'clear': True
    }

    # Step 9: Click OK button to create the file
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    # Step 10: Click on the editor area to focus it
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': ''
    }

    # Step 11: Type the CSV data with the header and transaction information
    csv_data = "Date, Item, Amount\n"
    full_text = "\n".join(extracted_text)
    import re
    pattern = r'\d{4}-\d{2}-\d{2},[^,]+,\$\d+\.\d{2}'
    matches = re.findall(pattern, full_text)
    for m in matches:
        csv_data += m + "\n"
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'input_text': csv_data
    }

    # Step 12: Click the Save button to save the file
    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_save',
        'class_name': 'Button',
        'content': 'Save'
    }

    return {"return_values": {}}
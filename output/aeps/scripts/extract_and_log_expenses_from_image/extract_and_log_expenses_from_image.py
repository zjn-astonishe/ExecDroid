def extract_and_log_expenses_from_image(image_file="expenses.jpg", gallery_app="Simple Gallery Pro", expense_category="pro expense"):
    """
    Extract and log expenses from an image file in Simple Gallery Pro

    Args:
        image_file (str): The image file containing expenses to extract, default=expenses.jpg
        gallery_app (str): The gallery application to use for viewing the image, default=Simple Gallery Pro
        expense_category (str): The category to assign the extracted expenses to, default=pro expense
    """
    # Step 1: Open Simple Gallery Pro app to access expenses.jpg
    yield {'action_type': 'open_app', 'package': gallery_app}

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
        'input_text': image_file,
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

    file_content = response.get('value', [])[0] if response.get('value') else image_file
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

    # Step 7: Open the expense app
    yield {'action_type': 'open_app', 'package': expense_category}

    # Parse the extracted text to identify individual expenses
    # The text contains structured expense information
    expenses = []

    if extracted_text:
        full_text = "\n".join(extracted_text)
        import re

        pattern = r'Expense:\s*(.*?)\s+amount dollars:\s*\$([\d.]+)\s+category_name:\s*(.*?)\s+note:\s*(.*?)(?=\s*Expense:|$)'
        matches = re.findall(pattern, full_text, re.DOTALL)

        expenses = []
        for name, amount_str, category, note in matches:
            expenses.append({
                'name': name.strip(),
                'amount': float(amount_str),
                'category': category.strip(),
                'note': note.strip()
            })

    for expense in expenses:
        name = expense['name']
        amount = str(expense['amount'])
        category = expense['category']
        note = expense['note']

        # Click the floating action button to start adding a new expense
        yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/fb_main_add',
            'class_name': 'ImageButton',
            'content': ''
        }

        # Type the expense name into the Name field
        yield {
            'action_type': 'type',
            'resource_id': 'com.arduia.expense:id/edt_name',
            'class_name': 'EditText',
            'content': 'Name|Name',
            'input_text': name,
            'clear': True
        }

        # Focus and type the amount into the Amount field
        yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/edt_amount',
            'class_name': 'EditText',
            'content': 'Amount|Amount'
        }

        yield {
            'action_type': 'type',
            'resource_id': 'com.arduia.expense:id/edt_amount',
            'class_name': 'EditText',
            'content': 'Amount|Amount',
            'input_text': amount,
            'clear': True
        }

        # Find and select the category, swiping if necessary
        # First, try to find the category directly
        category_found = False
        swipe_count = 0

        # Read available categories to see if the desired one is visible
        response = yield {
            'action_type': 'read',
            'resource_id': 'com.arduia.expense:id/tv_name',
            'class_name': 'TextView',
            'content': '',
            'content_type': 'text'
        }

        if response.get('success'):
            categories = response.get('value', [])
            if category in categories:
                # Category is already visible, click it
                yield {
                    'action_type': 'click',
                    'resource_id': 'com.arduia.expense:id/tv_name',
                    'class_name': 'TextView',
                    'content': category
                }
                category_found = True

        # If category not found, swipe to look for it
        while not category_found and swipe_count < 10:
            # Swipe left to reveal more categories
            yield {
                'action_type': 'swipe',
                'coordinate1': [1000, 820],
                'coordinate2': [200, 820],
                'duration': 1.0
            }

            # Check if the category is now visible after swiping
            response = yield {
                'action_type': 'read',
                'resource_id': 'com.arduia.expense:id/tv_name',
                'class_name': 'TextView',
                'content': '',
                'content_type': 'text'
            }

            if response.get('success'):
                categories = response.get('value', [])
                if category in categories:
                    # Category is now visible, click it
                    yield {
                        'action_type': 'click',
                        'resource_id': 'com.arduia.expense:id/tv_name',
                        'class_name': 'TextView',
                        'content': category
                    }
                    category_found = True
                    break

            swipe_count += 1

        # Focus and type the note into the Note field
        yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/edt_note',
            'class_name': 'EditText',
            'content': 'Note|Note'
        }

        yield {
            'action_type': 'type',
            'resource_id': 'com.arduia.expense:id/edt_note',
            'class_name': 'EditText',
            'content': 'Note|Note',
            'input_text': note,
            'clear': True
        }

        # Click the SAVE button to save the expense
        yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/btn_save',
            'class_name': 'Button',
            'content': 'SAVE'
        }
    return {"return_values": {}}
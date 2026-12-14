def add_multiple_expenses(expenses_data):
    """
    Add multiple expenses to the pro expense tracker with specified details

    Args:
        expenses_data: List of expenses with name, amount, category, and note

    Returns:
        dict: Success status
    """
    # Open the Pro Expense application
    yield {'action_type': 'open_app', 'package': 'pro expense'}

    # Process each expense in the provided list
    for expense in expenses_data:
        name = expense['name']
        amount = str(expense['amount_dollars'])
        category = expense['category_name']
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
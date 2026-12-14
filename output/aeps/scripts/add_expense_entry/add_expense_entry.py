def add_expense_entry(expense_type="Charity", amount_dollars=407.41, category_name="Donation", note="Remember to transfer funds"):
    """
    Add an expense entry to the pro expense tracker with specified details

    Args:
        expense_type: The type or name of the expense
        amount_dollars: The dollar amount of the expense without currency symbol
        category_name: The category for the expense
        note: Additional notes about the expense
    """
    # Open the pro expense app
    response = yield {
        'action_type': 'open_app',
        'package': 'pro expense'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the "+" floating action button at the bottom right to add a new expense
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.arduia.expense:id/fb_main_add',
        'class_name': 'ImageButton',
        'content': ''
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the Name field to get current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.arduia.expense:id/edt_name',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    name_field_content = response.get('value', [])[0] if response.get('value') else 'Name|Name'

    # Type the expense name in the Name field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.arduia.expense:id/edt_name',
        'class_name': 'EditText',
        'content': name_field_content,
        'input_text': expense_type
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click on the Amount field to focus it
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.arduia.expense:id/edt_amount',
        'class_name': 'EditText',
        'content': 'Amount|Amount'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the Amount field to get current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.arduia.expense:id/edt_amount',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    amount_field_content = response.get('value', [])[0] if response.get('value') else 'Amount|Amount'

    # Type the amount in the Amount field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.arduia.expense:id/edt_amount',
        'class_name': 'EditText',
        'content': amount_field_content,
        'input_text': str(amount_dollars),
        'clear': True
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Swipe left on the category list to find the category
    swipe_count = 0
    found_category = False

    while swipe_count < 10 and not found_category:
        # Try to find the category
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/tv_name',
            'class_name': 'TextView',
            'content': category_name
        }

        if response.get('success'):
            found_category = True
        else:
            # Swipe left to look for the category
            yield {
                'action_type': 'swipe',
                'coordinate1': [900, 825],
                'coordinate2': [200, 825],
                'duration': 1.0
            }
            swipe_count += 1

    if not found_category:
        return {"return_values": {"error": f"Category {category_name} not found after swiping"}}

    # Click on the Note field to focus it
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.arduia.expense:id/edt_note',
        'class_name': 'EditText',
        'content': 'Note|Note'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the Note field to get current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.arduia.expense:id/edt_note',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    note_field_content = response.get('value', [])[0] if response.get('value') else 'Note|Note'

    # Type the note in the Note field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.arduia.expense:id/edt_note',
        'class_name': 'EditText',
        'content': note_field_content,
        'input_text': note,
        'clear': True
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the SAVE button to save the expense entry
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.arduia.expense:id/btn_save',
        'class_name': 'Button',
        'content': 'SAVE'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
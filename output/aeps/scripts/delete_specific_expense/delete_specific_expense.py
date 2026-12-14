def delete_specific_expense(expense_name="Public Transit"):
    """
    Delete specific expenses from the Pro Expense application

    Args:
        expense_name (str): The name of the expense to delete, default=Public Transit

    Returns:
        dict: Empty return values dictionary
    """
    # Step 1: Open the Pro Expense app
    yield {'action_type': 'open_app', 'package': 'pro expense'}

    # Step 2: Click on the specific expense entry in the recent list
    # First, read the expense name to make sure we have the exact text for clicking
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.arduia.expense:id/tv_name',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Find the expense with the specified name
    expense_found = False
    expense_texts = response.get('value', [])
    for text in expense_texts:
        if expense_name in text:
            # Click on the specific expense
            response = yield {
                'action_type': 'click',
                'resource_id': 'com.arduia.expense:id/tv_name',
                'class_name': 'TextView',
                'content': text
            }
            expense_found = True
            break

    if not expense_found:
        return {"return_values": {"error": f"Expense '{expense_name}' not found"}}

    # Step 3: Click on the delete button (trash icon) in the detail view
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.arduia.expense:id/btn_delete',
        'class_name': 'ImageView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click the CONFIRM button in the delete confirmation dialog
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.arduia.expense:id/btn_confirm',
        'class_name': 'Button',
        'content': 'CONFIRM'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
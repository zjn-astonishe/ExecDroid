def delete_specific_expenses_1(expense_names=None):
    """
    Delete specific expenses from the pro expense application

    Args:
        expense_names: List of expense names to delete

    Returns:
        dict: Empty return values dictionary
    """

    # Open the pro expense app
    yield {'action_type': 'open_app', 'package': 'pro expense'}

    # Click the hamburger menu icon to open navigation drawer
    yield {'action_type': 'click', 'class_name': 'ImageButton'}

    # Click on Expense Logs in the navigation drawer
    yield {
        'action_type': 'click',
        'resource_id': 'com.arduia.expense:id/design_menu_item_text',
        'class_name': 'CheckedTextView',
        'content': 'Expense Logs'
    }

    # Process each expense to delete
    for expense_name in expense_names:
        # Find the expense item and click its delete icon
        # First, try to find the expense by reading all visible expense items
        swipe_count = 0
        found = False

        while not found and swipe_count < 10:
            # Read all visible expense items to find the target
            response = yield {
                'action_type': 'read',
                'resource_id': 'com.arduia.expense:id/tv_name',
                'class_name': 'TextView',
                'content': '',
                'content_type': 'text'
            }

            if response.get('success'):
                expense_titles = response.get('value', [])

                # Check if the target expense is in the visible list
                if expense_name in expense_titles:
                    # Find the corresponding delete icon for this expense
                    # Click the delete icon for the target expense
                    yield {
                        'action_type': 'click',
                        'resource_id': 'com.arduia.expense:id/tv_name',
                        'class_name': 'TextView',
                        'content': expense_name
                    }

                    # Click the trash bin icon in the Expense Detail modal
                    yield {
                        'action_type': 'click',
                        'resource_id': 'com.arduia.expense:id/btn_delete',
                        'class_name': 'ImageView',
                        'content': ''
                    }

                    # Click the CONFIRM button
                    response = yield {
                        'action_type': 'click',
                        'resource_id': 'com.arduia.expense:id/btn_confirm',
                        'class_name': 'Button',
                        'content': 'CONFIRM'
                    }

                    found = True
                    break

            # If not found, swipe up to see more expenses
            if not found:
                yield {
                    'action_type': 'swipe',
                    'coordinate1': [540, 2000],
                    'coordinate2': [540, 500],
                    'duration': 1.0
                }
                swipe_count += 1

        # Swipe back down to the top
        while swipe_count >  0:
            yield {
                'action_type': 'swipe',
                'coordinate1': [540, 500],
                'coordinate2': [540, 2000],
                'duration': 1.0
            }
            swipe_count -= 1


    return {"return_values": {}}
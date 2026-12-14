def delete_specific_expenses(expense_categories=None):
    """
    Delete specific expense categories from the pro expense system

    Args:
        expense_categories: List of expense categories to delete, default=['Gas', 'Parking Fees', 'Fundraising Events']

    Returns:
        dict: Success status
    """
    if expense_categories is None:
        expense_categories = ['Gas', 'Parking Fees', 'Fundraising Events']

    # Open the Pro Expense application
    yield {'action_type': 'open_app', 'package': 'pro expense'}

    # Iterate through each expense category to delete
    for category in expense_categories:
        # First, try to find and click on the expense entry in the Recent list
        # Need to read the expense name to ensure we're clicking the right one
        response = yield {
            'action_type': 'read',
            'resource_id': 'com.arduia.expense:id/tv_name',
            'class_name': 'TextView',
            'content': '',
            'content_type': 'text'
        }

        if not response.get('success'):
            continue  # Skip this category if we can't read the list

        # Find the specific category in the list of expenses
        expense_found = False
        swipe_count = 0

        # Keep trying to find the expense, swiping if necessary
        while not expense_found and swipe_count < 10:
            response = yield {
                'action_type': 'click',
                'resource_id': 'com.arduia.expense:id/tv_name',
                'class_name': 'TextView',
                'content': category
            }

            if response.get('success'):
                expense_found = True
            else:
                # Swipe down to look for more expenses
                yield {
                    'action_type': 'swipe',
                    'coordinate1': [500, 1500],
                    'coordinate2': [500, 500],
                    'duration': 1.0
                }
                swipe_count += 1

        if not expense_found:
            # If we couldn't find the expense after swiping, continue to next category
            continue

        # Click the delete (trash bin) icon in the expense detail view
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/btn_delete',
            'class_name': 'ImageView',
            'content': '',
            'content_type': 'picture'
        }

        if not response.get('success'):
            continue  # Skip to next category if delete button not found

        # Click the "CONFIRM" button in the Delete Items confirmation dialog
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/btn_confirm',
            'class_name': 'Button',
            'content': 'CONFIRM'
        }

        # If confirm button click failed, we might need to handle differently
        # But generally we just continue to the next category

    return {"return_values": {}}

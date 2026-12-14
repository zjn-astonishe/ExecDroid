def remove_duplicate_expenses():
    """
    Delete duplicate expenses in Pro Expense while keeping at least one instance of each unique expense.
    This function navigates to the expense logs, identifies duplicate entries, and removes the duplicates
    while preserving at least one instance of each unique expense.
    """
    # Step 1: Open the "pro expense" app
    response = yield {
        'action_type': 'open_app',
        'package': 'pro expense'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Click on the hamburger menu icon (top left) to access navigation options
    response = yield {
        'action_type': 'click',
        'class_name': 'ImageButton',
        'resource_id': '',  # Generic ImageButton for hamburger menu
        'content': '',
        'state': ''
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Click on "Expense Logs" to view the complete list of all expenses
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.arduia.expense:id/design_menu_item_text',
        'class_name': 'CheckedTextView',
        'content': 'Expense Logs',
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    last_expenses = []
    new_expenses = []
    while True:
        count = {}
        # Step 4: Read the expense names
        response = yield {
            'action_type': 'read',
            'resource_id': 'com.arduia.expense:id/tv_name',
            'class_name': 'TextView',
            'content': '',
        }
        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}
        new_expenses = response.get('value')

        # Step 5: Check if there are any new expenses
        if new_expenses == last_expenses:
            break

        for expense in new_expenses:
            if expense in count:
                count[expense] += 1
            else:
                count[expense] = 1
        # Step 6: Identify duplicate expenses
        for expense, count in count.items():
            while count > 1:
                response = yield {
                    'action_type': 'click',
                    'resource_id': 'com.arduia.expense:id/tv_name',
                    'class_name': 'TextView',
                    'content': expense,
                    'state': ''
                }
                if not response.get('success'):
                    return {"return_values": {"error": response.get('error')}}

                # Step 7: Click the delete/trash icon in the expense detail view to delete this duplicate Undergarments entry
                response = yield {
                    'action_type': 'click',
                    'resource_id': 'com.arduia.expense:id/btn_delete',
                    'class_name': 'ImageView',
                    'content': '',
                }
                if not response.get('success'):
                    return {"return_values": {"error": response.get('error')}}

                # Step 8: Click the CONFIRM button to delete the duplicate Undergarments entry
                response = yield {
                    'action_type': 'click',
                    'resource_id': 'com.arduia.expense:id/btn_confirm',
                    'class_name': 'Button',
                    'content': 'CONFIRM',
                }
                if not response.get('success'):
                    return {"return_values": {"error": response.get('error')}}
                count -= 1

        # Step 9: Scroll down to view all expenses and identify any other duplicates
        yield {
            'action_type': 'swipe',
            'coordinate1': [517, 832],
            'coordinate2': [517, 275],
            'duration': 1.0
        }

        last_expenses = new_expenses

    return {"return_values": {}}
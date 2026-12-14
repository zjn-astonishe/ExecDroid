def parse_expenses(content, search_term):
    """
    Parse expenses content and extract individual expenses with their attributes.
    Expected format:
    name|amount_dollars|category_name|note
    """
    # Split content by lines to separate different expenses
    lines = content.strip().split('\n')

    # Remove the first line if it contains headers
    if lines and '|' in lines[0]:
        header = lines.pop(0)  # Skip the header line

    parsed_expenses = []

    for line in lines:
        if not line.strip():
            continue

        # Split the line by the | separator
        parts = line.split('|')

        # Check if we have the expected number of fields
        if len(parts) < 4:
            continue

        # Map the parts to the corresponding fields
        name = parts[0].strip()
        amount_dollars = parts[1].strip()
        # Remove dollar sign from the amount if present
        if amount_dollars.startswith('$'):
            amount_dollars = amount_dollars[1:]
        category_name = parts[2].strip()
        note = parts[3].strip()

        # Add to the list if the preparation time matches the search term
        if name and search_term in note:
            # Remove search_term from note
            cleaned_note = note.replace(' ' + search_term + '.', '').strip()
            recipe_dict = {
                "name": name,
                "amount_dollars": amount_dollars,
                "category_name": category_name,
                "note": cleaned_note
            }
            parsed_expenses.append(recipe_dict)

    return parsed_expenses


def log_reimbursable_expenses(source_file_path="my_expenses.txt", target_app="pro expense"):
    """
    Generator function to extract reimbursable transactions from a text file and log them in professional expenses.

    Args:
        source_file_path (str): Path to the source text file containing transactions, default=my_expenses.txt
        application_name (str): Name of the application where the text is located, default=Markor

    Yields:
        dict: Action dictionaries for mobile automation execution
    """
    # Step 1: Open Markor app to access my_expenses.txt file
    yield {'action_type': 'open_app', 'package': "Markor"}

    # Step 2: Click the search icon
    yield {'action_type': 'click', 'resource_id': 'net.gsantner.markor:id/action_search', 'class_name': 'Button', 'content': 'Search'}

    # Step 3: Type the original filename in the search bar
    yield {'action_type': 'type', 'class_name': 'EditText', 'content': 'Search|Search', 'input_text': source_file_path, 'clear': True}

    # Step 4: Click the "OK" button
    yield  {'action_type': 'click', 'resource_id': 'android:id/button1', 'class_name': 'Button', 'content': 'OK'}

    yield {'action_type': 'click', 'resource_id': 'android:id/text1', 'class_name': 'TextView', 'content': source_file_path}

    result = yield {'action_type': 'read', 'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor', 'class_name': 'EditText', 'content': ''}
    if result["success"]:
        content = result["value"]
    content = "\n".join(content)
    expenses = parse_expenses(content, "Reimbursable")

    # Step 7: Open pro expense app
    yield {'action_type': 'open_app', 'package': target_app}

    for expense in expenses:

        # Step 2: Click the floating "+" button to add a new expense/income entry
        yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/fb_main_add',
            'class_name': 'ImageButton'
        }

        # Step 3: Type the expense name into the Name field
        yield {
            'action_type': 'type',
            'resource_id': 'com.arduia.expense:id/edt_name',
            'class_name': 'EditText',
            'content': 'Name|Name',
            'input_text': expense.get('name', ''),
            'clear': True
        }

        # Step 4: Click on the Amount field to focus it
        yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/edt_amount',
            'class_name': 'EditText',
            'content': 'Amount|Amount'
        }

        # Step 5: Type the amount into the currently focused Amount field
        yield {
            'action_type': 'type',
            'resource_id': 'com.arduia.expense:id/edt_amount',
            'class_name': 'EditText',
            'content': 'Amount|Amount',
            'input_text': str(expense.get('amount_dollars', '')),
            'clear': True
        }

        # Step 6: Click the specified category button
        result = yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/tv_name',
            'class_name': 'TextView',
            'content': expense.get('category_name', '')
        }
        while not result.get('success', False):
            yield {'action_type': 'swipe', 'coordinate1': [1000, 820], 'coordinate2': [200, 820], 'duration': 1.0}
            result = yield {
                'action_type': 'click',
                'resource_id': 'com.arduia.expense:id/tv_name',
                'class_name': 'TextView',
                'content': expense.get('category_name', '')
            }

        # Step 7: Click the Note field to focus it
        yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/edt_note',
            'class_name': 'EditText',
            'content': 'Note|Note'
        }

        # Step 8: Type the note into the currently focused Note field
        yield {
            'action_type': 'type',
            'resource_id': 'com.arduia.expense:id/edt_note',
            'class_name': 'EditText',
            'content': 'Note|Note',
            'input_text': expense.get('note', ''),
            'clear': True
        }

        # Step 9: Click the SAVE button
        yield {
            'action_type': 'click',
            'resource_id': 'com.arduia.expense:id/btn_save',
            'class_name': 'Button',
            'content': 'SAVE'
        }

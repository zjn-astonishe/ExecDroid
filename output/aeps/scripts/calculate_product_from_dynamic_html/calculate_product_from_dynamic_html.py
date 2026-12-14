def calculate_product_from_dynamic_html(interaction_count: int = 5):
    """
    Calculate the product of numbers extracted from dynamic UI elements after repeated interactions

    Args:
        interaction_count: Number of times to repeat the interaction with the UI element, default=5

    Returns:
        dict: Result of the operation
    """
    # Step 1: Open the Files app (file manager) to access the Downloads folder
    yield {'action_type': 'open_app', 'package': 'Files'}

    # Step 2: Click on task.html file to open it
    yield {'action_type': 'click', 'resource_id': 'android:id/title', 'class_name': 'TextView', 'content': 'task.html'}

    # Step 3: Click "Just once" to open task.html with Chrome
    yield {'action_type': 'click', 'resource_id': 'android:id/button_once', 'class_name': 'Button', 'content': 'Just once'}

    # Step 4: Click "Accept & continue" to proceed past Chrome welcome screen
    response = yield {'action_type': 'click', 'resource_id': 'com.android.chrome:id/terms_accept', 'class_name': 'Button', 'content': 'Accept & continue'}
    
    # Step 5: Click "No thanks" to skip Chrome sync setup
    if response.get('success'):
        yield {'action_type': 'click', 'resource_id': 'com.android.chrome:id/negative_button', 'class_name': 'Button', 'content': 'No thanks'}
        yield {'action_type': 'click', 'resource_id': 'com.android.chrome:id/negative_button', 'class_name': 'Button', 'content': 'No thanks'}
    else:
        yield {'action_type': 'click', 'resource_id': 'com.android.chrome:id/signin_fre_dismiss_button', 'class_name': 'Button', 'content': 'Use without an account'}
        yield {'action_type': 'click', 'resource_id': 'com.android.chrome:id/signin_fre_dismiss_button', 'class_name': 'Button', 'content': 'Use without an account'}
    
    # Step 6: Click on task.html file to open it again (if needed)
    yield {'action_type': 'click', 'resource_id': 'android:id/title', 'class_name': 'TextView', 'content': 'task.html'}

    # Step 7: Click "Just once" to open task.html with Chrome again
    yield {'action_type': 'click', 'resource_id': 'android:id/button_once', 'class_name': 'Button', 'content': 'Just once'}

    # Step 8: Click "Keep Google"
    yield {'action_type': 'click', 'resource_id': 'com.android.chrome:id/button_secondary', 'class_name': 'Button', 'content': 'Keep Google'}

    # Collect the numbers by interacting with the UI
    numbers = []

    # Step 9: Read the initial number displayed on the page
    response = yield {'action_type': 'read', 'resource_id': 'number', 'class_name': 'TextView', 'content': '', 'content_type': 'text'}
    if response.get('success') and response.get('value'):
        # Extract the initial number
        initial_number_str = response.get('value')[0]
        try:
            initial_number = int(initial_number_str)
            numbers.append(initial_number)
        except ValueError:
            # If conversion fails, just append the string as is
            numbers.append(initial_number_str)

    # Steps 10-17: Interact with the button and read numbers repeatedly
    for i in range(interaction_count - 1):  # We already have the first number
        # Step 10, 12, 14, 16: Click the "Click Me" button
        yield {'action_type': 'click', 'resource_id': 'button', 'class_name': 'Button', 'content': 'Click Me'}

        # Step 11, 13, 15, 17: Read the current number displayed
        response = yield {'action_type': 'read', 'resource_id': 'number', 'class_name': 'TextView', 'content': '', 'content_type': 'text'}
        if response.get('success') and response.get('value'):
            current_number_str = response.get('value')[0]
            try:
                current_number = int(current_number_str)
                numbers.append(current_number)
            except ValueError:
                # If conversion fails, just append the string as is
                numbers.append(current_number_str)
    yield {'action_type': 'click', 'resource_id': 'button', 'class_name': 'Button', 'content': 'Click Me'}

    # Calculate the product of all collected numbers
    product = 1
    for num in numbers:
        if isinstance(num, int):
            product *= num
        else:
            try:
                product *= int(num)
            except ValueError:
                # Skip non-numeric values
                continue

    # Step 18: Click on the input field "Enter the product" to focus it
    yield {'action_type': 'click', 'resource_id': 'answer', 'class_name': 'EditText', 'content': 'Enter the product'}

    # Step 19: Type the calculated product into the focused input field
    yield {
        'action_type': 'type',
        'resource_id': 'answer',
        'class_name': 'EditText',
        'content': 'Enter the product',
        'input_text': str(product),
        'clear': True
    }

    # Step 20: Click the "Submit" button to submit the form
    yield {'action_type': 'click', 'class_name': 'Button', 'content': 'Submit'}

    return {"return_values": {}}
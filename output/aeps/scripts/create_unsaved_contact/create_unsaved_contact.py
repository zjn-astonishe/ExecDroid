def create_unsaved_contact(first_name="Eva", last_name="Harris", phone_number="450-441-5971", phone_label="Home"):
    """
    Create a new unsaved contact entry with specified details in the Contacts app

    Args:
        first_name: The first name of the contact (default: Eva)
        last_name: The last name of the contact (default: Harris)
        phone_number: The phone number of the contact (default: 450-441-5971)
        phone_label: The label for the phone number (default: Home)

    Returns:
        dict: Empty return values as per specification
    """
    # Step 1: Open the "Contacts" app
    yield {'action_type': 'open_app', 'package': 'Contacts'}

    # Step 2: Click the "Create contact" button
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.google.android.contacts:id/floating_action_button',
        'class_name': 'ImageButton',
        'content': 'Create contact'
    }

    # Step 3: Type the first name into the First name field
    response = yield {
        'action_type': 'type',
        'class_name': 'EditText',
        'content': 'First name|First name',
        'input_text': first_name,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Type the last name into the Last name field
    response = yield {
        'action_type': 'type',
        'class_name': 'EditText',
        'content': 'Last name|Last name',
        'input_text': last_name,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Type the phone number into the Phone field
    response = yield {
        'action_type': 'type',
        'class_name': 'EditText',
        'content': 'Phone|Phone',
        'input_text': phone_number,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 6: Click the "Mobile" button to change the phone label
    response = yield {
        'action_type': 'click',
        'class_name': 'Spinner',
        'content': 'Label|Mobile|Mobile Phone'
    }

    # Step 7: Click the "Home" option
    # We need to find the "Home" option after clicking the spinner
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/text1',
        'class_name': 'CheckedTextView',
        'content': phone_label
    }

    # Alternative approach if the above doesn't work - try clicking anywhere to select the option
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
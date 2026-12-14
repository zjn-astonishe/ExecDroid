def create_new_contact(contact_name="Sarah Liu", phone_number="+12345817039"):
    """
    Create a new contact in the Contacts app with specified name and phone number

    Args:
        contact_name: The name of the contact to create (default: Sarah Liu)
        phone_number: The phone number of the contact to create (default: +12345817039)
    """
    # Split the contact name into first and last name
    name_parts = contact_name.split(" ")
    first_name = name_parts[0] if len(name_parts) > 0 else ""
    last_name = name_parts[1] if len(name_parts) > 1 else ""

    # Step 1: Open the Contacts app
    response = yield {'action_type': 'open_app', 'package': 'Contacts'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Tap the "Create contact" (+) floating action button
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.google.android.contacts:id/floating_action_button',
        'class_name': 'ImageButton',
        'content': 'Create contact'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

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

    # Step 6: Tap the Save button
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.google.android.contacts:id/toolbar_button',
        'class_name': 'Button',
        'content': 'Save'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
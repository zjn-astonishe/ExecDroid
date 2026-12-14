def send_sms_appointment_reminder(phone_number="+18253074398", message="Your dentist appointment is scheduled for 2 PM on Thursday."):
    """
    Send an SMS appointment reminder to a specified phone number with a custom message

    Args:
        phone_number: The phone number to send the SMS reminder to
        message: The appointment reminder message to send
    """
    # Step 1: Open the Simple SMS Messenger app
    yield {'action_type': 'open_app', 'package': 'Simple SMS Messenger'}

    # Step 2: Create a new message
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/conversations_fab',
        'class_name': 'ImageButton'
    }

    # Step 3: Read the current content in the address field to use as 'content' for typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_address',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Get the placeholder text to use in the type action
    address_placeholder = response.get('value', [])[0] if response.get('value') else 'Add Contact or Number…'

    # Enter the recipient's phone number
    yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_address',
        'class_name': 'EditText',
        'content': address_placeholder,
        'input_text': phone_number
    }

    # Step 4: Confirm the phone number
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_confirm',
        'class_name': 'ImageView'
    }

    # Step 5: Read the current content in the message field to use as 'content' for typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Get the placeholder text to use in the type action
    message_placeholder = response.get('value', [])[0] if response.get('value') else 'Type a message…'

    # Enter the message
    yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': message_placeholder,
        'input_text': message
    }

    # Step 6: Read the send button text to use as 'content' for clicking
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_send_message',
        'class_name': 'Button',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Get the button text to use in the click action
    send_button_text = response.get('value', [])[0] if response.get('value') else 'SMS'

    # Send the message
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_send_message',
        'class_name': 'Button',
        'content': send_button_text
    }

    return {"return_values": {}}
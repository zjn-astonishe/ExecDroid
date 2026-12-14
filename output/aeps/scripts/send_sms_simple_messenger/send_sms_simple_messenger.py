def send_sms_simple_messenger(phone_number="+15356245210", message="The cake is a lie."):
    """
    Send a text message using Simple SMS Messenger to a specified phone number with a specified message

    Args:
        phone_number (str): The phone number to send the SMS to
        message (str): The text message content to send
    """
    # Step 1: Open the Simple SMS Messenger app
    response = yield {'action_type': 'open_app', 'package': 'Simple SMS Messenger'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Tap the New conversation button
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/conversations_fab',
        'class_name': 'ImageButton'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Read the recipient field to get its current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_address',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Get the placeholder text to use as content for the type action
    recipient_field_content = response.get('value', [])[0] if response.get('value') else 'Add Contact or Number…'

    # Now type the phone number into the recipient field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_address',
        'class_name': 'EditText',
        'content': recipient_field_content,
        'input_text': phone_number
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Tap the checkmark icon to confirm the recipient
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_confirm',
        'class_name': 'ImageView'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Read the message field to get its current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Get the placeholder text to use as content for the type action
    message_field_content = response.get('value', [])[0] if response.get('value') else 'Type a message…'

    # Now type the message into the message field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': message_field_content,
        'input_text': message
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 6: Tap the Send button
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_send_message',
        'class_name': 'Button',
        'content': 'SMS|OK'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
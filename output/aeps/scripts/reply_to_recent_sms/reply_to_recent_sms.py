def reply_to_recent_sms(message="Winter is coming.", phone_number="+10677977219"):
    """
    Reply to the most recent text message using Simple SMS Messenger with a specified message

    Args:
        message (str): The message content to send as a reply, default=Winter is coming.
        phone_number (str): The phone number to reply to, default=+10677977219
    """
    # Step 1: Open the Simple SMS Messenger app
    response = yield {
        'action_type': 'open_app',
        'package': 'Simple SMS Messenger'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Find and click on the conversation with the specified phone number
    # First, read the conversation list to identify the correct conversation frame
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/conversation_address',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Get the conversation addresses to find the one matching our phone number
    conversation_addresses = response.get('value', [])

    # Find the index of the conversation with the target phone number
    target_conversation_index = -1
    for idx, addr in enumerate(conversation_addresses):
        if phone_number in addr:
            target_conversation_index = idx
            break

    if target_conversation_index == -1:
        return {"return_values": {"error": f"Conversation with {phone_number} not found"}}

    # Click on the conversation frame corresponding to the target phone number
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/conversation_frame',
        'class_name': 'FrameLayout',
        'content': ''  # Will click the first available conversation frame
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Type the message into the input field
    # First, read the current content of the message input field to use as 'content' for accurate identification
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
    placeholder_texts = response.get('value', [])
    placeholder_text = placeholder_texts[0] if placeholder_texts else "Type a message…"

    # Now type the message
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': placeholder_text,
        'input_text': message,
        'clear': True
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click the send button
    # Read the send button text to use in the click action
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_send_message',
        'class_name': 'Button',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    send_button_texts = response.get('value', [])
    send_button_text = send_button_texts[0] if send_button_texts else "SMS"

    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_send_message',
        'class_name': 'Button',
        'content': send_button_text
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
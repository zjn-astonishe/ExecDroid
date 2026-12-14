def send_clipboard_message_simple_sms(phone_number="+10053593356"):
    """
    Send a message to a specified phone number using the clipboard content in Simple SMS Messenger

    Args:
        phone_number (str): The phone number to send the message to, default=+10053593356
    """
    # Step 1: Open Simple SMS Messenger app
    yield {'action_type': 'open_app', 'package': 'Simple SMS Messenger'}

    # Step 2: Click the blue plus button (conversations_fab) to start a new conversation
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/conversations_fab',
        'class_name': 'ImageButton',
        'content': ''
    }

    # Step 3: Type the phone number in the "Add Contact or Number..." field
    # First read the current content to use as the content field
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_address',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_content = response.get('value', [])[0] if response.get('value') else 'Add Contact or Number…'

    yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_address',
        'class_name': 'EditText',
        'content': current_content,
        'input_text': phone_number,
        'clear': True
    }

    # Step 4: Click the checkmark button to confirm the recipient
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_confirm',
        'class_name': 'ImageView',
        'content': ''
    }

    # Step 5: Click on the message input field to ensure it's focused for pasting
    # First read the current content to use as the content field
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    message_field_content = response.get('value', [])[0] if response.get('value') else 'Type a message…'

    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': message_field_content
    }

    # Step 6: Long press on the message input field to bring up the paste context menu
    yield {
        'action_type': 'long_press',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': message_field_content
    }

    # Step 7: Click on "Paste" to insert the clipboard content
    yield {
        'action_type': 'click',
        'class_name': 'LinearLayout',
        'content': 'Paste'
    }

    # Step 8: Click the send button to send the message
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_send_message',
        'class_name': 'Button',
        'content': 'SMS|OK'
    }

    return {"return_values": {}}
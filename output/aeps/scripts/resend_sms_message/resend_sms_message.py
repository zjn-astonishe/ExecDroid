def resend_sms_message(contact_name="Charlie Gonzalez", phone_number="+19278913542", message_content="When in Rome, do as the Romans do."):
    """
    Resend a message to a contact in Simple SMS Messenger

    Args:
        contact_name: Name of the contact to resend message to
        phone_number: Phone number of the contact
        message_content: Content of the message to resend
    """
    # Step 1: Open the Simple SMS Messenger app
    response = yield {
        'action_type': 'open_app',
        'package': 'Simple SMS Messenger'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Click on the conversation with the contact
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/conversation_address',
        'class_name': 'TextView',
        'content': contact_name
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Long-press the specific message
    response = yield {
        'action_type': 'long_press',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_message_body',
        'class_name': 'TextView',
        'content': message_content
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click on the "More options" button
    response = yield {
        'action_type': 'click',
        'class_name': 'ImageView',
        'content': 'More options'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Click on the "Forward" option
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/title',
        'class_name': 'TextView',
        'content': 'Forward'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 6: Click on the contact name in the contacts list
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/item_contact_name',
        'class_name': 'TextView',
        'content': contact_name
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 7: Click the "Send" button
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_send_message',
        'class_name': 'Button',
        'content': 'SMS|OK'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
def forward_event_address_via_sms(recipient_name="Liam Garcia", sender_name="Sofia Ahmed", recipient_phone_number="+19363088772"):
    """
    Forward an event address via SMS to a specified contact using the Simple SMS Messenger app

    Args:
        recipient_name: Name of the recipient to forward the address to
        sender_name: Name of the person who originally sent the address
        recipient_phone_number: Phone number of the recipient
    """
    # Step 1: Open Simple SMS Messenger app
    response = yield {'action_type': 'open_app', 'package': 'Simple SMS Messenger'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Click on the search bar to search for Sofia Ahmed's message
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/top_toolbar_search',
        'class_name': 'EditText',
        'content': 'Search|Search'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Type the sender's name in the search bar to search for the conversation
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/top_toolbar_search',
        'class_name': 'EditText',
        'content': 'Search|Search',
        'input_text': sender_name,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 4: Click on the sender's search result to open the conversation
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/search_result_title',
        'class_name': 'TextView',
        'content': sender_name
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Long press on the message containing the address to access message options
    response = yield {
        'action_type': 'long_press',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_message_body',
        'class_name': 'TextView',
        'content': '968 Spruce St, Hartford, CT, 06103'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 6: Click on the "Share" button to forward the selected message
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/cab_share',
        'class_name': 'Button',
        'content': 'Share'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 7: Click on "SMS Messenger" option in the share dialog
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/text1',
        'class_name': 'TextView',
        'content': 'SMS Messenger'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 8: Click on the recipient's contact entry to select them as the recipient
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/item_contact_frame',
        'class_name': 'ViewGroup'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 9: Click the send button to send the message with the address to the recipient
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_send_message',
        'class_name': 'Button',
        'content': 'SMS|OK'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
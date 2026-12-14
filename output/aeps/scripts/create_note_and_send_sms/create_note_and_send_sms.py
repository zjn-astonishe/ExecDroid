def create_note_and_send_sms(note_filename="fancy_fish_cx7h.txt", note_content="It's a bird, it's a plane.", phone_number="+10257761707"):
    """
    Create a new note in Markor with specified content and share the entire content via SMS
    to a specified phone number using Simple SMS Messenger

    Args:
        note_filename (str): The filename for the new note in Markor
        note_content (str): The text content to be written in the note
        phone_number (str): The phone number to send the SMS to
    """
    # Step 1: Open the Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 2: Click the red floating action button to create a new file
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/fab_add_new_item',
        'class_name': 'ImageButton',
        'content': 'Create a new file or folder'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Type the filename (without extension) into the Name field
    # First read the current content to use as locator
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_name_content = response.get('value', [])[0] if response.get('value') else 'Title|Title'

    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__name',
        'class_name': 'EditText',
        'content': current_name_content,
        'input_text': note_filename.replace('.txt', ''),
        'clear': True
    }

    # Step 4: Click on the extension field to change ".md" to ".txt"
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__ext',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_ext_content = response.get('value', [])[0] if response.get('value') else '.md ...|.md'

    yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__ext',
        'class_name': 'EditText',
        'content': current_ext_content
    }

    # Step 5: Type ".txt" into the extension field
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/new_file_dialog__ext',
        'class_name': 'EditText',
        'content': current_ext_content,
        'input_text': '.txt',
        'clear': True
    }

    # Step 6: Click the "OK" button to create the file
    response = yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'OK'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 7: Click on the editor area to focus
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'content': ''
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 8: Type the note content into the editor
    yield {
        'action_type': 'type',
        'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor',
        'class_name': 'EditText',
        'input_text': note_content
    }

    # Step 9: Click the "Save" button to save the note
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.gsantner.markor:id/action_save',
        'class_name': 'Button',
        'content': 'Save'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 10: Open Simple SMS Messenger
    yield {'action_type': 'open_app', 'package': 'Simple SMS Messenger'}

    # Step 11: Click the blue floating action button to start a new conversation
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/conversations_fab',
        'class_name': 'ImageButton',
        'content': ''
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 12: Type the phone number into the address field
    # First read the current content to use as locator
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_address',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_address_content = response.get('value', [])[0] if response.get('value') else 'Add Contact or Number…|Add Contact or Number…'

    yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_address',
        'class_name': 'EditText',
        'content': current_address_content,
        'input_text': phone_number
    }

    # Step 13: Click the checkmark icon to confirm the phone number
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/new_conversation_confirm',
        'class_name': 'ImageView',
        'content': ''
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 14: Type the message content into the message input field
    # First read the current content to use as locator
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_message_content = response.get('value', [])[0] if response.get('value') else 'Type a message…|Type a message…'

    yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_type_message',
        'class_name': 'EditText',
        'content': current_message_content,
        'input_text': note_content
    }

    # Step 15: Click the send button to send the SMS
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.smsmessenger:id/thread_send_message',
        'class_name': 'Button',
        'content': 'SMS|OK'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
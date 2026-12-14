def record_and_save_audio(file_name="conference_edited.m4a"):
    """
    Record an audio clip and save it with a specified name using the Audio Recorder app

    Args:
        file_name (str): The name to save the recorded audio file as, default=conference_edited.m4a
    """
    # Step 1: Launch the Audio Recorder app
    yield {'action_type': 'open_app', 'package': 'Audio Recorder'}

    # Step 2: Tap the RECORD button to start recording
    yield {
        'action_type': 'click',
        'resource_id': 'com.dimowner.audiorecorder:id/btn_record',
        'class_name': 'Button',
        'content': 'RECORD|Record'
    }

    # Step 3: Tap the STOP button (same control as the record button)
    yield {
        'action_type': 'click',
        'resource_id': 'com.dimowner.audiorecorder:id/btn_record',
        'class_name': 'Button',
        'content': 'STOP|Record'
    }

    # Step 4: Tap the FINISH button to end and prompt save
    yield {
        'action_type': 'click',
        'resource_id': 'com.dimowner.audiorecorder:id/btn_record_stop',
        'class_name': 'Button',
        'content': 'FINISH|Finish'
    }

    # Step 5: Type the specified file name into the name field
    # First read the current content to use as the content locator
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.dimowner.audiorecorder:id/input_name',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    current_content = ""
    if response.get('success'):
        current_content = response.get('value', [])[0] if response.get('value') else ""

    yield {
        'action_type': 'type',
        'resource_id': 'com.dimowner.audiorecorder:id/input_name',
        'class_name': 'EditText',
        'content': current_content,
        'input_text': file_name,
        'clear': True
    }

    # Step 6: Tap the Save button to confirm saving the recording
    yield {
        'action_type': 'click',
        'resource_id': 'com.dimowner.audiorecorder:id/dialog_positive_btn',
        'class_name': 'Button',
        'content': 'Save'
    }

    return {"return_values": {}}
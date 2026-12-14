def record_video():
    """
    Take a video recording after switching to video mode

    This function opens the camera app, switches to video mode by swiping
    and clicking the video selector, then starts and stops the recording.
    """
    # Step 1: Open the Camera app
    response = yield {'action_type': 'open_app', 'package': 'Camera'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Swipe from left to right to switch to video mode
    response = yield {'action_type': 'swipe', 'coordinate1': [200, 1200], 'coordinate2': [880, 1200], 'duration': 1.0}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Tap on "Video" to switch to video mode
    # First read the current text to make sure we're clicking the right element
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.android.camera2:id/selector_text',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Get the text value to use in the click action
    video_selector_texts = response.get('value', [])
    video_text = None
    for text in video_selector_texts:
        if 'Video' in text or text.lower() == 'video':
            video_text = text
            break

    if video_text:
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.android.camera2:id/selector_text',
            'class_name': 'TextView',
            'content': video_text
        }
        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}
    else:
        # If we couldn't find the exact video text, just click the element
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.android.camera2:id/selector_text',
            'class_name': 'TextView',
            'content': 'Video'
        }
        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

    # Step 4: Tap the record button to start recording
    # Read the shutter button to confirm its state before clicking
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.android.camera2:id/shutter_button',
        'class_name': 'ImageView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    response = yield {
        'action_type': 'click',
        'resource_id': 'com.android.camera2:id/shutter_button',
        'class_name': 'ImageView',
        'content': 'Shutter'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Wait a moment for recording to start (in real implementation, we might need a delay)
    import time
    time.sleep(2)  # Brief pause to allow recording to start

    # Step 5: Tap the stop button to stop recording
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.android.camera2:id/shutter_button',
        'class_name': 'ImageView',
        'content': 'Shutter'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
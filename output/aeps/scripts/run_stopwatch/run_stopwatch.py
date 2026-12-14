def run_stopwatch():
    """
    Run a stopwatch and extract the primary goal

    Opens the Clock app, navigates to the Stopwatch tab, and starts the stopwatch.
    """
    # Step 1: Open the Clock app
    response = yield {
        'action_type': 'open_app',
        'package': 'Clock'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Navigate to the Stopwatch tab
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.google.android.deskclock:id/tab_menu_stopwatch',
        'class_name': 'FrameLayout',
        'content': 'Stopwatch'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Start the stopwatch
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.google.android.deskclock:id/fab',
        'class_name': 'Button',
        'content': 'Start'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
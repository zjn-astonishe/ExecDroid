def save_osmand_route_as_track(waypoints=None):
    """
    Save a track with specified waypoints in the OsmAnd maps app in a given order

    Args:
        waypoints: List of locations to include in the track in the specified order,
                  default=['Malbun, Liechtenstein', 'Balzers, Liechtenstein']
    """
    if waypoints is None:
        waypoints = ['Malbun, Liechtenstein', 'Balzers, Liechtenstein']

    # Validate that we have at least 2 waypoints (start and end)
    if len(waypoints) < 2:
        return {"return_values": {"error": "At least 2 waypoints required (start and end)"}}

    start_point = waypoints[0]
    end_point = waypoints[-1]
    via_points = waypoints[1:-1]  # intermediate points

    # Step 1: Open OsmAnd using the open_app action
    response = yield {'action_type': 'open_app', 'package': 'OsmAnd'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Tap "Route" to open route planning
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/map_route_info_button',
        'class_name': 'FrameLayout',
        'content': 'Route'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 3: Tap "From: My Position" to change start point
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/fromText',
        'class_name': 'TextView',
        'content': 'My Position'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # ----- Set start point via search -----
    # Step 4: Tap "Search" in the start point selection panel
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/first_title',
        'class_name': 'TextView',
        'content': 'Search'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 5: Type the start point in the search box
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.osmand.plus:id/searchEditText',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {}}

    current_content = response.get('value', [])[0] if response.get('value') else 'Type to search all'
    response = yield {
        'action_type': 'type',
        'resource_id': 'net.osmand.plus:id/searchEditText',
        'class_name': 'EditText',
        'content': current_content,
        'input_text': start_point,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 6: Read search results to find the start point
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.osmand.plus:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    search_results = response.get('value', [])
    target_start = None
    start_name = start_point.split(',')[0].strip().lower()
    for result in search_results:
        if start_name == result.lower():
            target_start = result
            break

    if target_start:
        response = yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/title',
            'class_name': 'TextView',
            'content': target_start
        }
    else:
        # If exact match not found, just click the first result
        response = yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/title',
            'class_name': 'TextView',
            'content': search_results[0] if search_results else 'Malbun'
        }
    if not response.get('success'):
        return {"return_values": {"error": "Failed to select start point"}}

    # Step 7: Tap SELECT button to confirm the start point
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/buttonToolbarTitle',
        'class_name': 'TextView',
        'content': f'SELECT {start_name.upper()}'
    }
    if not response.get('success'):
        return {"return_values": {"error": f"Failed to confirm start point selection {start_name}"}}

    # ----- Set destination (end point) -----
    # Step 8: Tap "To: Set destination"
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/toText',
        'class_name': 'TextView',
        'content': 'Set destination'
    }
    if not response.get('success'):
        return {"return_values": {"error": "Failed to open destination picker"}}

    # Step 9: Tap "Search" in the destination panel
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/first_title',
        'class_name': 'TextView',
        'content': 'Search'
    }
    if not response.get('success'):
        return {"return_values": {"error": "Failed to tap Search for destination"}}

    # Step 10: Type the end point in the search box
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.osmand.plus:id/searchEditText',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {}}

    current_content = response.get('value', [])[0] if response.get('value') else 'Type to search all'
    response = yield {
        'action_type': 'type',
        'resource_id': 'net.osmand.plus:id/searchEditText',
        'class_name': 'EditText',
        'content': current_content,
        'input_text': end_point,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": "Failed to type destination"}}

    # Step 11: Read search results and select the end point
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.osmand.plus:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": "Failed to read search results for destination"}}

    search_results = response.get('value', [])
    target_end = None
    end_name = end_point.split(',')[0].strip().lower()
    for result in search_results:
        if end_name == result.lower():
            target_end = result
            break

    if target_end:
        response = yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/title',
            'class_name': 'TextView',
            'content': target_end
        }
    else:
        # If exact match not found, just click the first result
        response = yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/title',
            'class_name': 'TextView',
            'content': search_results[0] if search_results else 'Balzers'
        }
    if not response.get('success'):
        return {"return_values": {"error": "Failed to select destination"}}

    # Step 12: Tap SELECT button to confirm the destination
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/buttonToolbarTitle',
        'class_name': 'TextView',
        'content': f'SELECT {end_name.upper()}'
    }
    if not response.get('success'):
        return {"return_values": {"error": f"Failed to confirm destination selection {end_name}"}}

    # ----- Add intermediate waypoints (via points) -----
    for i, via in enumerate(via_points):
        # Step 13 (repeated for each via): Tap "Add waypoint" button
        response = yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/to_button',
            'class_name': 'FrameLayout',
            'content': 'Add'
        }
        if not response.get('success'):
            return {"return_values": {"error": f"Could not find Add button for {via}"}}

        # Step 14: Tap "Search" in the waypoint selection panel
        response = yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/first_title',
            'class_name': 'TextView',
            'content': 'Search'
        }
        if not response.get('success'):
            return {"return_values": {"error": f"Failed to tap Search for via point {via}"}}

        # Step 15: Type the via point name
        response = yield {
            'action_type': 'read',
            'resource_id': 'net.osmand.plus:id/searchEditText',
            'class_name': 'EditText',
            'content': '',
            'content_type': 'text'
        }
        if not response.get('success'):
            return {"return_values": {}}

        current_content = response.get('value', [])[0] if response.get('value') else 'Type to search all'
        response = yield {
            'action_type': 'type',
            'resource_id': 'net.osmand.plus:id/searchEditText',
            'class_name': 'EditText',
            'content': current_content,
            'input_text': via,
            'clear': True
        }
        if not response.get('success'):
            return {"return_values": {"error": f"Failed to type {via}"}}

        # Step 16: Read search results and select the via point
        response = yield {
            'action_type': 'read',
            'resource_id': 'net.osmand.plus:id/title',
            'class_name': 'TextView',
            'content': '',
            'content_type': 'text'
        }
        if not response.get('success'):
            return {"return_values": {"error": f"Failed to read search results for {via}"}}

        search_results = response.get('value', [])
        target_via = None
        via_name = via.split(',')[0].strip().lower()
        for result in search_results:
            if via_name == result.lower():
                target_via = result
                break

        if target_via:
            response = yield {
                'action_type': 'click',
                'resource_id': 'net.osmand.plus:id/title',
                'class_name': 'TextView',
                'content': target_via
            }
        else:
            # If exact match not found, just click the first result
            response = yield {
                'action_type': 'click',
                'resource_id': 'net.osmand.plus:id/title',
                'class_name': 'TextView',
                'content': search_results[0] if search_results else 'Malbun'
            }
        if not response.get('success'):
            return {"return_values": {"error": f"Failed to select via point {via}"}}

        # Step 17: Tap "SELECT" to confirm the via point
        response = yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/buttonToolbarTitle',
            'class_name': 'TextView',
            'content': f'SELECT {via_name.upper()}'
        }
        if not response.get('success'):
            return {"return_values": {"error": f"Failed to confirm via point selection {via}"}}

    # ----- Save the route as a GPX track -----
    # Step 18: Tap "Details"
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/button_text',
        'class_name': 'TextView',
        'content': 'Details'
    }
    if not response.get('success'):
        return {"return_values": {"error": "Failed to tap Details"}}

    # Step 19: Tap the "Save as new track file" (GPX) icon
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/save_as_gpx',
        'class_name': 'ImageView',
        'content': 'Save as new track file'
    }
    if not response.get('success'):
        return {"return_values": {"error": "Failed to tap Save as GPX"}}

    # Step 20: Tap "Save" in the confirmation dialog
    response = yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/button_text',
        'class_name': 'TextView',
        'content': 'Save'
    }
    if not response.get('success'):
        return {"return_values": {"error": "Failed to confirm save"}}

    return {"return_values": {}}
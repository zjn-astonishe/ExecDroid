def add_location_marker_osmand(location_name="Malbun, Liechtenstein"):
    """
    Add a location marker in the OsmAnd maps app

    Args:
        location_name: The name of the location to add as a marker (default: "Malbun, Liechtenstein")

    Returns:
        dict: Empty return values dictionary
    """
    # Step 1: Open the OsmAnd app
    yield {'action_type': 'open_app', 'package': 'OsmAnd'}

    # Step 2: Click the search button
    yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/map_search_button',
        'class_name': 'FrameLayout',
        'content': 'Search'
    }

    # Step 3: Type the location name into the search bar
    # First read the current content to use as the content field for accurate typing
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

    yield {
        'action_type': 'type',
        'resource_id': 'net.osmand.plus:id/searchEditText',
        'class_name': 'EditText',
        'content': current_content,
        'input_text': location_name,
        'clear': True
    }

    # Step 4: Select the search result for the location
    # Read the title to confirm it matches our location name before clicking
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.osmand.plus:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {}}

    title_texts = response.get('value', [])

    # Look for the matching location in the search results
    found_location = None
    for title in title_texts:
        if location_name.split(',')[0].strip() == title:
            found_location = title
            break

    if found_location:
        yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/title',
            'class_name': 'TextView',
            'content': found_location
        }
    else:
        # If exact match not found, just click the first result
        yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/title',
            'class_name': 'TextView',
            'content': title_texts[0] if title_texts else 'Malbun'
        }

    # Step 5: Click the "SHOW [LOCATION] ON THE MAP" button
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.osmand.plus:id/buttonToolbarTitle',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {}}

    show_on_map_text = response.get('value', [])[0] if response.get('value') else 'SHOW MALBUN ON THE MAP'

    yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/buttonToolbarTitle',
        'class_name': 'TextView',
        'content': show_on_map_text
    }

    # Step 6: Click the "Marker" button
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.osmand.plus:id/text',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {}}

    marker_texts = response.get('value', [])

    # Find the "Marker" button text
    marker_text = None
    for text in marker_texts:
        if 'marker' in text.lower():
            marker_text = text
            break

    if marker_text:
        yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/text',
            'class_name': 'TextView',
            'content': marker_text
        }
    else:
        # Fallback to clicking the first available text element with content "Marker"
        yield {
            'action_type': 'click',
            'resource_id': 'net.osmand.plus:id/text',
            'class_name': 'TextView',
            'content': 'Marker'
        }

    return {"return_values": {}}
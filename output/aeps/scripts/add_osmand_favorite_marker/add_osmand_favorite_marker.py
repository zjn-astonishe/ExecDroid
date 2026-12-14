def add_osmand_favorite_marker(latitude=47.1784977, longitude=47.1784977):
    """
    Add a favorite location marker in the OsmAnd maps app

    Args:
        latitude (float): The latitude coordinate for the favorite location
        longitude (float): The longitude coordinate for the favorite location
    """
    # Step 1: Open the OsmAnd app
    yield {'action_type': 'open_app', 'package': 'OsmAnd'}

    # Step 2: Tap the search button
    yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/map_search_button',
        'class_name': 'FrameLayout',
        'content': 'Search'
    }

    # Step 3: Type the coordinates into the search bar
    # First read the current content to use as the content field for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.osmand.plus:id/searchEditText',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }

    current_content = ""
    if response.get('success'):
        current_content = response.get('value', [])[0] if response.get('value') else ""

    yield {
        'action_type': 'type',
        'resource_id': 'net.osmand.plus:id/searchEditText',
        'class_name': 'EditText',
        'content': current_content,
        'input_text': f"{latitude}, {longitude}",
        'clear': True
    }

    # Step 4: Tap the search result to view the location on the map
    # Read the search result title to confirm the coordinates match
    response = yield {
        'action_type': 'read',
        'resource_id': 'net.osmand.plus:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {}}

    search_result_title = response.get('value', [])[0] if response.get('value') else ""

    yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/title',
        'class_name': 'TextView',
        'content': search_result_title
    }

    # Step 5: Tap the "Add" button
    yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/text',
        'class_name': 'TextView',
        'content': 'Add'
    }

    # Step 6: Tap the "Save" button
    yield {
        'action_type': 'click',
        'resource_id': 'net.osmand.plus:id/button_text',
        'class_name': 'TextView',
        'content': 'Save'
    }

    return {"return_values": {}}
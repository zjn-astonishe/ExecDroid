def delete_recipes_with_ingredient(app_name="Broccoli", ingredient="Caesar dressing"):
    """
    Delete recipes from an app that contain a specific ingredient in the directions

    Args:
        app_name (str): The name of the recipe app to search in
        ingredient (str): The ingredient to search for in recipe directions
    """
    # Step 1: Open the Broccoli app
    yield {'action_type': 'open_app', 'package': app_name}

    # Step 2: Click on the search button
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.flauschcode.broccoli:id/action_search',
        'class_name': 'Button',
        'content': 'Search'
    }

    # Step 3: Type the ingredient in the search field
    # First, read the current search field content to use as 'content' for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/search_src_text',
        'class_name': 'AutoCompleteTextView',
        'content': '',
        'content_type': 'text'
    }

    if response.get('success'):
        current_content = response.get('value', [])[0] if response.get('value') else ''
        yield {
            'action_type': 'type',
            'resource_id': 'com.flauschcode.broccoli:id/search_src_text',
            'class_name': 'AutoCompleteTextView',
            'content': current_content,
            'input_text': ingredient,
            'clear': True
        }

    # Step 4: Read all recipe titles to iterate through them
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {}}

    recipe_titles = response.get('value', [])

    # Step 5: Iterate through each recipe to check directions and potentially delete
    for title in recipe_titles:
        # Step 6: Click on the recipe to open it
        yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
            'class_name': 'TextView',
            'content': title
        }

        # Step 7: Click the "More options" button
        yield {
            'action_type': 'click',
            'class_name': 'ImageView',
            'content': 'More options'
        }

        # Step 8: Click the "Delete" option in the menu
        yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/title',
            'class_name': 'TextView',
            'content': 'Delete'
        }

        # Step 9: Click the "DELETE" button to confirm the deletion
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/button1',
            'class_name': 'Button',
            'content': 'DELETE'
        }

    return {"return_values": {}}
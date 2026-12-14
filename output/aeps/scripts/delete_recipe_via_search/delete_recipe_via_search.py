def delete_recipe_via_search(recipe_name="Garlic Butter Shrimp"):
    """
    Delete a recipe from the Broccoli app using search functionality to locate the target recipe

    Args:
        recipe_name (str): Name of the recipe to be deleted, default=Garlic Butter Shrimp
    """
    # Step 1: Open the Broccoli app
    yield {'action_type': 'open_app', 'package': 'Broccoli'}

    # Step 2: Click the search icon to open the search interface
    yield {
        'action_type': 'click',
        'resource_id': 'com.flauschcode.broccoli:id/action_search',
        'class_name': 'Button',
        'content': 'Search'
    }

    # Step 3: Type the recipe name into the search bar
    # First read the current content of the search bar to use as 'content' field
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/search_src_text',
        'class_name': 'AutoCompleteTextView',
        'content': '',
        'content_type': 'text'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    current_content = response.get('value', [])[0] if response.get('value') else ''

    yield {
        'action_type': 'type',
        'resource_id': 'com.flauschcode.broccoli:id/search_src_text',
        'class_name': 'AutoCompleteTextView',
        'content': current_content,
        'input_text': recipe_name,
        'clear': True
    }

    # Step 4: Click on the target recipe card from search results
    # Read the recipe title to ensure we click the correct one
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # If the recipe exists in the search results, click on it
    if recipe_name in response.get('value', []):
        yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
            'class_name': 'TextView',
            'content': recipe_name,
        }
    else:
        # If recipe not found, return error
        return {"return_values": {"error": f"Recipe {recipe_name} not found in search results"}}

    # Step 5: Click the "More options" button
    yield {
        'action_type': 'click',
        'class_name': 'ImageView',
        'content': 'More options'
    }

    # Step 6: Click the "Delete" option in the menu
    yield {
        'action_type': 'click',
        'resource_id': 'com.flauschcode.broccoli:id/title',
        'class_name': 'TextView',
        'content': 'Delete'
    }

    # Step 7: Click the "DELETE" button to confirm the deletion
    yield {
        'action_type': 'click',
        'resource_id': 'android:id/button1',
        'class_name': 'Button',
        'content': 'DELETE'
    }

    return {"return_values": {}}
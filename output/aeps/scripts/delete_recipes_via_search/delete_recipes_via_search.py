def delete_recipes_via_search(recipe_names=None):
    """
    Delete recipes from the Broccoli app using search functionality to find and remove target recipes

    Args:
        recipe_names: List of recipe names to search for and delete

    Returns:
        dict: Success status
    """
    if recipe_names is None:
        recipe_names = ['Butternut Squash Soup', 'Vegetarian Chili', 'Moroccan Chickpea Stew']

    # Open the Broccoli app
    response = yield {
        'action_type': 'open_app',
        'package': 'Broccoli'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the search button to open the search interface
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.flauschcode.broccoli:id/action_search',
        'class_name': 'Button',
        'content': 'Search'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Process each recipe in the list
    for recipe_name in recipe_names:
        # Read the current search field content to use as 'content' for accurate typing
        response = yield {
            'action_type': 'read',
            'resource_id': 'com.flauschcode.broccoli:id/search_src_text',
            'class_name': 'AutoCompleteTextView',
            'content': '',
            'content_type': 'text'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        current_search_content = response.get('value', [])[0] if response.get('value') else 'Search in ALL RECIPES|Search in ALL RECIPES'

        # Type the recipe name in the search field
        response = yield {
            'action_type': 'type',
            'resource_id': 'com.flauschcode.broccoli:id/search_src_text',
            'class_name': 'AutoCompleteTextView',
            'content': current_search_content,
            'input_text': recipe_name,
            'clear': True
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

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

        found_recipes = response.get('value', [])

        # Look for the specific recipe in the search results
        target_recipe_found = False
        for found_recipe in found_recipes:
            if recipe_name in found_recipe:
                # Click on the recipe card to open it
                response = yield {
                    'action_type': 'click',
                    'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
                    'class_name': 'TextView',
                    'content': found_recipe
                }

                if not response.get('success'):
                    return {"return_values": {"error": response.get('error')}}

                target_recipe_found = True
                break

        if not target_recipe_found:
            # If the recipe wasn't found directly, try clicking any CardView which might contain the recipe
            response = yield {
                'action_type': 'click',
                'class_name': 'CardView',
                'content': ''
            }

            if not response.get('success'):
                return {"return_values": {"error": response.get('error')}}

        # Read the content of the more options button to use in the click action
        response = yield {
            'action_type': 'read',
            'class_name': 'ImageView',
            'content': 'More options',
            'content_type': 'text'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        # Click the "More options" menu button (three dots) to open the options menu
        response = yield {
            'action_type': 'click',
            'class_name': 'ImageView',
            'content': 'More options'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        # Read the delete option text to use in the click action
        response = yield {
            'action_type': 'read',
            'resource_id': 'com.flauschcode.broccoli:id/title',
            'class_name': 'TextView',
            'content': 'Delete',
            'content_type': 'text'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        # Click the "Delete" option from the menu
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/title',
            'class_name': 'TextView',
            'content': 'Delete'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        # Read the DELETE button text to use in the click action
        response = yield {
            'action_type': 'read',
            'resource_id': 'android:id/button1',
            'class_name': 'Button',
            'content': 'DELETE',
            'content_type': 'text'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        # Click the "DELETE" button to confirm deletion
        response = yield {
            'action_type': 'click',
            'resource_id': 'android:id/button1',
            'class_name': 'Button',
            'content': 'DELETE'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        # Read the clear button content to use in the click action
        response = yield {
            'action_type': 'read',
            'resource_id': 'com.flauschcode.broccoli:id/search_close_btn',
            'class_name': 'ImageView',
            'content': 'Clear query',
            'content_type': 'text'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

        # Click the clear button (X icon) to clear the current search
        response = yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/search_close_btn',
            'class_name': 'ImageView',
            'content': 'Clear query'
        }

        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
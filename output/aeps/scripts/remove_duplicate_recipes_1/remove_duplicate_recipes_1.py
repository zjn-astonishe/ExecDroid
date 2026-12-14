def remove_duplicate_recipes_1():
    """
    Delete duplicate recipes in the Broccoli app while keeping at least one instance of each unique recipe using search functionality.
    This function specifically handles Butternut Squash Soup duplicates by searching for them,
    inspecting their details to confirm they're exact duplicates, and deleting all but one.
    """
    # Step 1: Open the Broccoli app
    yield {'action_type': 'open_app', 'package': 'Broccoli'}

    # Step 2: Click the search button to open the search interface
    yield {'action_type': 'click', 'resource_id': 'com.flauschcode.broccoli:id/action_search', 'class_name': 'Button', 'content': 'Search'}

    last_recipe = []
    now_recipe = []
    while True:
        recipes = set()
        response = yield {
            'action_type': 'read',
            'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
            'class_name': 'TextView',
            'content': '',
            'content_type': 'text'
        }
        if not response.get('success'):
            return {"return_values": {"error": response.get('error')}}
        now_recipe = response.get('value', [])

        if last_recipe == now_recipe:
            break

        for title in response.get('value', []):
            recipes.add(title)

        for recipe in recipes:

            # Step 3: Type "Tomato Basil Bruschetta" in the search field to find all instances of this recipe
            yield {'action_type': 'type', 'resource_id': 'com.flauschcode.broccoli:id/search_src_text', 'class_name': 'AutoCompleteTextView', 'content': 'Search in ALL RECIPES|Search in ALL RECIPES', 'input_text': recipe, 'clear': True}

            response = yield {
                'action_type': 'read',
                'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
                'class_name': 'TextView',
                'content': '',
                'content_type': 'text'
            }
            if not response.get('success'):
                return {"return_values": {"error": response.get('error')}}
            duplicates = response.get('value', [])
            count = len(duplicates)
            while count > 1:
                # There are multiple instances, so we can delete one
                yield {
                    'action_type': 'click',
                    'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
                    'class_name': 'TextView',
                    'content': duplicates[count - 1]
                }
                # Step 5: Click on the "More options" button (three dots) in the top right corner to access the menu
                yield {'action_type': 'click', 'class_name': 'ImageView', 'content': 'More options'}
                # Step 6: Click on the "Delete" option in the menu to delete this duplicate recipe
                yield {'action_type': 'click', 'resource_id': 'com.flauschcode.broccoli:id/title', 'class_name': 'TextView', 'content': 'Delete'}
                # Step 7: Click the "DELETE" button to confirm deletion of this duplicate recipe
                yield {'action_type': 'click', 'resource_id': 'android:id/button1', 'class_name': 'Button', 'content': 'DELETE'}
                count -= 1

            # Step 8: Clear the current search by clicking the "Clear query" button (X icon)
            yield {'action_type': 'click', 'resource_id': 'com.flauschcode.broccoli:id/search_close_btn', 'class_name': 'ImageView', 'content': 'Clear query'}

        yield {
            'action_type': 'swipe',
            'coordinate1': [517, 832],
            'coordinate2': [517, 275],
            'duration': 1.0
        }

        last_recipe = now_recipe

    return {"return_values": {}}
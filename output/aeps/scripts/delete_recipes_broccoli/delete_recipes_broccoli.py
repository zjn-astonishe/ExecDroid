def delete_recipes_broccoli(recipe_names=None):
    """
    Delete specified recipes from the Broccoli app

    Args:
        recipe_names: List of recipe names to delete from the app

    Returns:
        dict: Success status with return values
    """
    if recipe_names is None:
        recipe_names = ['Thai Peanut Noodle Salad', 'Chicken Alfredo Pasta', 'Salmon with Dill Sauce']

    # Open the Broccoli app
    yield {'action_type': 'open_app', 'package': 'Broccoli'}

    for recipe_name in recipe_names:
        # First, try to find the recipe by clicking on it directly
        # Read the recipe title to ensure we have the exact text
        response = yield {
            'action_type': 'read',
            'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
            'class_name': 'TextView',
            'content': '',
            'content_type': 'text'
        }

        if response.get('success'):
            # Look for the specific recipe in the available titles
            found_recipe = False
            for title in response.get('value', []):
                if recipe_name in title:
                    # Click on the recipe card to open it
                    response_click = yield {
                        'action_type': 'click',
                        'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
                        'class_name': 'TextView',
                        'content': title
                    }

                    if response_click.get('success'):
                        found_recipe = True
                        break

            # If not found by direct click, try long-press method
            if not found_recipe:
                # Try to long press on the recipe card
                response_long_press = yield {
                    'action_type': 'long_press',
                    'class_name': 'CardView',
                    'content': recipe_name
                }

                if not response_long_press.get('success'):
                    # If long press doesn't work, try finding the recipe again with swipe
                    swipe_count = 0
                    while not found_recipe and swipe_count < 10:
                        response_swipe = yield {
                            'action_type': 'swipe',
                            'coordinate1': [500, 1500],
                            'coordinate2': [500, 500],
                            'duration': 1.0
                        }

                        response = yield {
                            'action_type': 'read',
                            'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
                            'class_name': 'TextView',
                            'content': '',
                            'content_type': 'text'
                        }

                        if response.get('success'):
                            for title in response.get('value', []):
                                if recipe_name in title:
                                    # Click on the recipe card to open it
                                    response_click = yield {
                                        'action_type': 'click',
                                        'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
                                        'class_name': 'TextView',
                                        'content': title
                                    }

                                    if response_click.get('success'):
                                        found_recipe = True
                                        break

                        swipe_count += 1

        # Now that we're on the recipe page, click on more options
        response_options = yield {
            'action_type': 'click',
            'class_name': 'ImageView',
            'content': 'More options'
        }

        # Click on "Delete" option in the menu
        response_delete = yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/title',
            'class_name': 'TextView',
            'content': 'Delete'
        }

        # Click on "DELETE" button to confirm deletion
        response_confirm = yield {
            'action_type': 'click',
            'resource_id': 'android:id/button1',
            'class_name': 'Button',
            'content': 'DELETE'
        }

    return {"return_values": {}}
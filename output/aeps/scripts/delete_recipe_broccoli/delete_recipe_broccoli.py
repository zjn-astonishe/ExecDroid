def delete_recipe_broccoli(recipe_names=None):
    """
    Delete specified recipes from the Broccoli app

    Args:
        recipe_names: List of recipe names to delete from the app, default=['Salmon with Dill Sauce']

    Returns:
        dict: Empty return values dictionary
    """
    if recipe_names is None:
        recipe_names = ['Salmon with Dill Sauce']

    # Step 1: Open the Broccoli app
    yield {'action_type': 'open_app', 'package': 'Broccoli'}

    # Process each recipe name in the list
    for recipe_name in recipe_names:
        # Step 2: Click on the recipe card to open it
        # First, read the recipe title to ensure we have the exact text
        response = yield {
            'action_type': 'read',
            'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
            'class_name': 'TextView',
            'content': '',
            'content_type': 'text'
        }

        if response.get('success'):
            # Find the recipe card with the matching title
            found_recipe = False
            for title in response.get('value', []):
                if recipe_name in title:
                    yield {
                        'action_type': 'click',
                        'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
                        'class_name': 'TextView',
                        'content': title
                    }
                    found_recipe = True
                    break

            if not found_recipe:
                # If the recipe wasn't found on the current screen, we might need to scroll
                # Try to find and click the recipe after scrolling if needed
                swipe_count = 0
                while not found_recipe and swipe_count < 10:
                    yield {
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
                                yield {
                                    'action_type': 'click',
                                    'resource_id': 'com.flauschcode.broccoli:id/card_text_view_title',
                                    'class_name': 'TextView',
                                    'content': title
                                }
                                found_recipe = True
                                break
                    swipe_count += 1

        # Step 3: Click on the "More options" button (three dots) in the top right corner
        response = yield {
            'action_type': 'read',
            'resource_id': '',
            'class_name': 'ImageView',
            'content': 'More options',
            'content_type': 'text'
        }

        if response.get('success') and response.get('value'):
            yield {
                'action_type': 'click',
                'class_name': 'ImageView',
                'content': 'More options'
            }
        else:
            # Alternative resource ID for more options button
            yield {
                'action_type': 'click',
                'resource_id': 'com.flauschcode.broccoli:id/action_menu',
                'class_name': 'ImageView',
                'content': ''
            }

        # Step 4: Click on the "Delete" option in the menu
        yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/title',
            'class_name': 'TextView',
            'content': 'Delete'
        }

        # Step 5: Click the "DELETE" button to confirm the deletion
        yield {
            'action_type': 'click',
            'resource_id': 'android:id/button1',
            'class_name': 'Button',
            'content': 'DELETE'
        }

    return {"return_values": {}}
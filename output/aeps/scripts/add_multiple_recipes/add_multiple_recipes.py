def add_multiple_recipes(recipes):
    """
    Add multiple recipes to the Broccoli app with their details including name, description,
    servings, preparation time, ingredients, and directions

    Args:
        recipes: List of dictionaries containing recipe details to add

    Returns:
        dict: Dictionary with return values (currently empty as per specification)
    """
    # Open the Broccoli app
    yield {'action_type': 'open_app', 'package': 'Broccoli'}

    # Iterate through each recipe in the provided list
    for recipe in recipes:
        # Click the "New Recipe" FAB button to open the recipe creation form
        yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/fab_recipes',
            'class_name': 'ImageButton',
            'content': 'New Recipe'
        }

        # Fill in the recipe details
        # Title
        yield {
            'action_type': 'type',
            'resource_id': 'com.flauschcode.broccoli:id/new_title',
            'class_name': 'EditText',
            'content': 'Title|Title',
            'input_text': recipe.get('recipe_name', ''),
            'clear': True
        }

        # Description
        yield {
            'action_type': 'type',
            'resource_id': 'com.flauschcode.broccoli:id/new_description',
            'class_name': 'EditText',
            'content': 'Description|Description',
            'input_text': recipe.get('description', ''),
            'clear': True
        }

        # Servings
        yield {
            'action_type': 'type',
            'resource_id': 'com.flauschcode.broccoli:id/new_servings',
            'class_name': 'EditText',
            'content': 'Servings|Servings',
            'input_text': str(recipe.get('servings', '')) + " servings",
            'clear': True
        }

        # Preparation time
        yield {
            'action_type': 'type',
            'resource_id': 'com.flauschcode.broccoli:id/new_preparation_time',
            'class_name': 'EditText',
            'content': 'Time|Time',
            'input_text': recipe.get('preparation_time', ''),
            'clear': True
        }

        # Swipe up on the form to reveal the Ingredients and Directions fields
        yield {
            'action_type': 'swipe',
            'coordinate1': [540, 700],
            'coordinate2': [540, 300],
            'duration': 1.0
        }

        # Ingredients
        yield {
            'action_type': 'type',
            'resource_id': 'com.flauschcode.broccoli:id/new_ingredients',
            'class_name': 'EditText',
            'content': 'Ingredients|Ingredients',
            'input_text': recipe.get('ingredients', ''),
            'clear': True
        }

        # Directions
        yield {
            'action_type': 'type',
            'resource_id': 'com.flauschcode.broccoli:id/new_directions',
            'class_name': 'EditText',
            'content': 'Directions|Directions',
            'input_text': recipe.get('directions', ''),
            'clear': True
        }

        # Click the SAVE button to save the recipe
        yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/button_save_recipe',
            'class_name': 'Button',
            'content': 'SAVE'
        }

        # Click the back button to return to the main recipes list
        yield {
            'action_type': 'click',
            'class_name': 'ImageButton',
            'content': 'Navigate up'
        }

    # Return empty return values as per specification
    return {"return_values": {}}
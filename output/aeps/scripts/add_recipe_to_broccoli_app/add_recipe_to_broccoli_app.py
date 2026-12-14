def add_recipe_to_broccoli_app(recipe_name="Sausage and Peppers AEPet",
                               description="A quick and easy meal, perfect for busy weekdays.",
                               servings=8,
                               preparation_time="4 hrs",
                               ingredients="see directions",
                               directions="Sauté sliced sausage, bell peppers, and onions until browned. Serve with mustard or on a hoagie roll. Garnish with fresh herbs for a more vibrant taste."):
    """
    Add a recipe to the Broccoli app with specified details including name, description,
    servings, preparation time, ingredients, and directions

    Args:
        recipe_name: Name of the recipe to add
        description: Description of the recipe
        servings: Number of servings for the recipe
        preparation_time: Preparation time for the recipe
        ingredients: List of ingredients for the recipe
        directions: Cooking directions for the recipe
    """
    # Open the Broccoli app
    response = yield {'action_type': 'open_app', 'package': 'Broccoli'}
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the "New Recipe" FAB button (green + icon at bottom right)
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.flauschcode.broccoli:id/fab_recipes',
        'class_name': 'ImageButton',
        'content': 'New Recipe'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the title field to get its current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/new_title',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}
    title_content = response.get('value', [])[0] if response.get('value') else 'Title|Title'

    # Type the recipe name into the title field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.flauschcode.broccoli:id/new_title',
        'class_name': 'EditText',
        'content': title_content,
        'input_text': recipe_name,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the description field to get its current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/new_description',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}
    description_content = response.get('value', [])[0] if response.get('value') else 'Description|Description'

    # Type the description into the description field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.flauschcode.broccoli:id/new_description',
        'class_name': 'EditText',
        'content': description_content,
        'input_text': description,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the servings field to get its current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/new_servings',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}
    servings_content = response.get('value', [])[0] if response.get('value') else 'Servings|Servings'

    # Type the servings into the servings field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.flauschcode.broccoli:id/new_servings',
        'class_name': 'EditText',
        'content': servings_content,
        'input_text': f"{servings} servings",
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the preparation time field to get its current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/new_preparation_time',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}
    time_content = response.get('value', [])[0] if response.get('value') else 'Time|Time'

    # Type the preparation time into the time field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.flauschcode.broccoli:id/new_preparation_time',
        'class_name': 'EditText',
        'content': time_content,
        'input_text': preparation_time,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Scroll down to reveal the Ingredients and Directions fields
    response = yield {
        'action_type': 'swipe',
        'coordinate1': [540, 700],
        'coordinate2': [540, 300],
        'duration': 1.0
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the ingredients field to get its current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/new_ingredients',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}
    ingredients_content = response.get('value', [])[0] if response.get('value') else 'Ingredients|Ingredients'

    # Type the ingredients into the ingredients field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.flauschcode.broccoli:id/new_ingredients',
        'class_name': 'EditText',
        'content': ingredients_content,
        'input_text': ingredients,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Read the directions field to get its current content for accurate typing
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.flauschcode.broccoli:id/new_directions',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}
    directions_content = response.get('value', [])[0] if response.get('value') else 'Directions|Directions'

    # Type the directions into the directions field
    response = yield {
        'action_type': 'type',
        'resource_id': 'com.flauschcode.broccoli:id/new_directions',
        'class_name': 'EditText',
        'content': directions_content,
        'input_text': directions,
        'clear': True
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Click the SAVE button to save the recipe
    response = yield {
        'action_type': 'click',
        'resource_id': 'com.flauschcode.broccoli:id/button_save_recipe',
        'class_name': 'Button',
        'content': 'SAVE'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    return {"return_values": {}}
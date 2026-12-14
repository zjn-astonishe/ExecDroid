def add_recipes_from_image(image_filename="recipes.jpg"):
    """
    Add recipes from an image file in Simple Gallery Pro to the Broccoli recipe app

    Args:
        image_filename (str): The filename of the image containing recipes to be added, default=recipes.jpg
    """
    # Step 1: Open Simple Gallery Pro app
    yield {'action_type': 'open_app', 'package': 'Simple Gallery Pro'}

    # Step 2: Click on the search field in Simple Gallery Pro to activate it
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/top_toolbar_search',
        'class_name': 'EditText',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    search_content = response.get('value', [])[0] if response.get('value') else 'Search folders|Search folders'
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/top_toolbar_search',
        'class_name': 'EditText',
        'content': search_content
    }

    # Step 3: Type the image filename in the search field to find the image
    yield {
        'action_type': 'type',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/top_toolbar_search',
        'class_name': 'EditText',
        'content': search_content,
        'input_text': image_filename,
        'clear': True
    }

    # Step 4: Click on the image file to open it
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/medium_name',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }
    if not response.get('success'):
        return {"return_values": {}}

    file_content = response.get('value', [])[0] if response.get('value') else image_filename
    yield {
        'action_type': 'click',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/medium_name',
        'class_name': 'TextView',
        'content': file_content
    }

    # Step 5: Use OCR (read action with content_type "picture") to extract all expense text from the image
    response = yield {
        'action_type': 'read',
        'resource_id': 'com.simplemobiletools.gallery.pro:id/subsampling_view',
        'class_name': 'ImageView',
        'content': '',
        'content_type': 'picture'
    }
    if not response.get('success'):
        return {"return_values": {}}

    extracted_text = response.get('value', [])
    recipes = "\n".join(extracted_text)
    import re
    pattern = r'Recipe:(\S+?)\s+description:(.*?)\s+servings:(.*?)\s+preparationTime:(.*?)\s+ingredients:(.*?)\s+directions:(.*?)(?=\s+Recipe:|$)'
    matches = re.findall(pattern, recipes, re.DOTALL)

    recipes = []
    for name, desc, servings, prep_time, ingredients, directions in matches:
        recipes.append({
            'name': name.strip(),
            'description': desc.strip(),
            'servings': servings.strip(),
            'preparationTime': prep_time.strip(),
            'ingredients': ingredients.strip(),
            'directions': directions.strip()
        })

    # Step 6: Open the Broccoli app
    yield {'action_type': 'open_app', 'package': 'Broccoli'}

    # Iterate through each recipe in the provided list
    for recipe in recipes:
        # Step 7: Click the "New Recipe" FAB button to open the recipe creation form
        yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/fab_recipes',
            'class_name': 'ImageButton',
            'content': 'New Recipe'
        }

        # Step 8: Fill in the recipe details
        # Title
        yield {
            'action_type': 'type',
            'resource_id': 'com.flauschcode.broccoli:id/new_title',
            'class_name': 'EditText',
            'content': 'Title|Title',
            'input_text': recipe.get('name', ''),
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
            'input_text': recipe.get('servings', ''),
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

        # Step 9: Click the SAVE button to save the recipe
        yield {
            'action_type': 'click',
            'resource_id': 'com.flauschcode.broccoli:id/button_save_recipe',
            'class_name': 'Button',
            'content': 'SAVE'
        }

        # Step 10: Click the back button to return to the main recipes list
        yield {
            'action_type': 'click',
            'class_name': 'ImageButton',
            'content': 'Navigate up'
        }


    return {"return_values": {}}
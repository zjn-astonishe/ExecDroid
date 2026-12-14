def parse_recipes(content, search_term):
    """
    Parse recipe content and extract individual recipes with their attributes.
    Expected format:
    title|description|servings|preparationTime|ingredients|directions
    """
    # Split content by lines to separate different recipes
    lines = content.strip().split('\n')

    # Remove the first line if it contains headers
    if lines and '|' in lines[0]:
        header = lines.pop(0)  # Skip the header line

    parsed_recipes = []

    for line in lines:
        if not line.strip():
            continue

        # Split the line by the | separator
        parts = line.split('|')

        # Check if we have the expected number of fields
        if len(parts) < 6:
            continue

        # Map the parts to the corresponding fields
        title = parts[0].strip()
        description = parts[1].strip()
        servings = parts[2].strip()
        preparation_time = parts[3].strip()
        ingredients = parts[4].strip()
        directions = parts[5].strip()

        # Add to the list if the preparation time matches the search term
        if title and preparation_time == search_term:
            recipe_dict = {
                "title": title,
                "description": description,
                "servings": servings,
                "preparation_time": preparation_time,
                "ingredients": ingredients,
                "directions": directions
            }
            parsed_recipes.append(recipe_dict)

    return parsed_recipes

def transfer_recipes_by_preparation_time(source_file="recipes.txt", preparation_time="1 hrs", target_app="Broccoli recipe app"):
    """
    Transfer recipes from a text file that match a specified preparation time into a recipe app

    Args:
        source_file: The text file containing recipes to search through
        preparation_time: The preparation time to filter recipes by
        target_app: The recipe app to add the filtered recipes to
    """
    # Extract package name from target_app by removing " recipe app" suffix if present
    app_package = target_app.replace(" recipe app", "").lower()

    # Step 1: Open the Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 2: Click the search button in Markor to search for "recipes.txt"
    yield {'action_type': 'click', 'resource_id': 'net.gsantner.markor:id/action_search', 'class_name': 'Button', 'content': 'Search'}

    # Step 3: Type "recipes.txt" in the search field
    yield {'action_type': 'type', 'class_name': 'EditText', 'content': 'Search|Search', 'input_text': source_file, 'clear': True}

    # Step 4: Click OK button to execute the search for "recipes.txt"
    yield {'action_type': 'click', 'resource_id': 'android:id/button1', 'class_name': 'Button', 'content': 'OK'}

    # Step 5: Click on "recipes.txt" in the search results to open the file
    yield {'action_type': 'click', 'resource_id': 'android:id/text1', 'class_name': 'TextView', 'content': source_file}

    result = yield {'action_type': 'read', 'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor', 'class_name': 'EditText', 'content': ''}
    if result["success"]:
        content = result["value"]

    # Parse the recipes from the content
    content = "\n".join(content)
    recipes = parse_recipes(content, preparation_time)

    # Step 5: Open the Broccoli recipe app
    yield {'action_type': 'open_app', 'package': app_package}

    # Loop through each recipe and add it to the Broccoli app
    for recipe in recipes:
        # Step 7: Click the "New Recipe" FAB button to start adding the recipe
        yield {'action_type': 'click', 'resource_id': 'com.flauschcode.broccoli:id/fab_recipes', 'class_name': 'ImageButton', 'content': 'New Recipe'}

        # Step 8: Click Title field and type the recipe title
        yield {'action_type': 'type', 'resource_id': 'com.flauschcode.broccoli:id/new_title', 'class_name': 'EditText', 'content': 'Title|Title', 'input_text': recipe.get('title', ''), 'clear': True}

        # Step 9: Click Description field and type the recipe description
        yield {'action_type': 'type', 'resource_id': 'com.flauschcode.broccoli:id/new_description', 'class_name': 'EditText', 'content': 'Description|Description', 'input_text': recipe.get('description', ''), 'clear': True}

        # Step 10: Click Servings field and type the recipe servings
        yield {'action_type': 'type', 'resource_id': 'com.flauschcode.broccoli:id/new_servings', 'class_name': 'EditText', 'content': 'Servings|Servings', 'input_text': recipe.get('servings', ''), 'clear': True}

        # Step 11: Click Time field and type the recipe preparation time
        yield {'action_type': 'type', 'resource_id': 'com.flauschcode.broccoli:id/new_preparation_time', 'class_name': 'EditText', 'content': 'Time|Time', 'input_text': recipe.get('preparation_time', ''), 'clear': True}

        # Step 12: Scroll down to reveal Ingredients and Directions fields
        yield {'action_type': 'swipe', 'coordinate1': [540, 772], 'coordinate2': [540, 386], 'duration': 1.0}

        # Step 13: Click Ingredients field and type the recipe ingredients
        yield {'action_type': 'type', 'resource_id': 'com.flauschcode.broccoli:id/new_ingredients', 'class_name': 'EditText', 'content': 'Ingredients|Ingredients', 'input_text': recipe.get('ingredients', ''), 'clear': True}

        # Step 14: Click Directions field and type the recipe directions
        yield {'action_type': 'type', 'resource_id': 'com.flauschcode.broccoli:id/new_directions', 'class_name': 'EditText', 'content': 'Directions|Directions', 'input_text': recipe.get('directions', ''), 'clear': True}

        # Step 15: Click SAVE button to save the recipe
        yield {'action_type': 'click', 'resource_id': 'com.flauschcode.broccoli:id/button_save_recipe', 'class_name': 'Button', 'content': 'SAVE'}

        # Step 16: Click the back arrow button to return to the main recipe list
        yield {'action_type': 'click', 'class_name': 'ImageButton', 'content': 'Navigate up'}

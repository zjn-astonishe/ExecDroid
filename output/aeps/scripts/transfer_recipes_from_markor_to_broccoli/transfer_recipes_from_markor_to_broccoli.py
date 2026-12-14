def parse_recipes(content):
    """
    Parse recipe content and extract individual recipes with their attributes.
    Expected format:
    Recipe: <Title>
    description: <Description>
    servings: <Servings>
    preparationTime: <Preparation Time>
    ingredients: <Ingredients>
    directions: <Directions>
    """
    # Split content by "Recipe:" to separate different recipes
    recipe_parts = content.strip().split("Recipe:")

    # Remove the first part if it's empty (before the first "Recipe:")
    recipe_parts = [part.strip() for part in recipe_parts if part.strip()]

    parsed_recipes = []

    for part in recipe_parts:
        # Extract title (first line after "Recipe:")
        lines = [line.strip() for line in part.split('\n') if line.strip()]

        if not lines:
            continue

        # Get the title from the first line
        title = lines[0].strip()

        # Create a dictionary for the current recipe
        recipe_dict = {"title": title}

        # Process remaining lines to extract attributes
        for i in range(1, len(lines)):
            line = lines[i]

            if line.startswith("description:"):
                recipe_dict["description"] = line[len("description:"):].strip()
            elif line.startswith("servings:"):
                recipe_dict["servings"] = line[len("servings:"):].strip()
            elif line.startswith("preparationTime:"):
                recipe_dict["preparation_time"] = line[len("preparationTime:"):].strip()
            elif line.startswith("ingredients:"):
                recipe_dict["ingredients"] = line[len("ingredients:"):].strip()
            elif line.startswith("directions:"):
                recipe_dict["directions"] = line[len("directions:"):].strip()

        # Add to the list if we have a title
        if recipe_dict.get("title"):
            parsed_recipes.append(recipe_dict)

    return parsed_recipes

def transfer_recipes_from_markor_to_broccoli(source_file_name="recipes.txt"):
    """
    Transfer recipes from a text file in Markor to the Broccoli recipe app

    Args:
        source_file_name (str): Name of the source file containing recipes in Markor, default=recipes.txt
    """
    # Step 1: Open Markor app
    yield {'action_type': 'open_app', 'package': 'Markor'}

    # Step 2: Click the search button in Markor
    yield {'action_type': 'click', 'resource_id': 'net.gsantner.markor:id/action_search', 'class_name': 'Button', 'content': 'Search'}

    # Step 3: Type the source file name in the search field
    yield {'action_type': 'type', 'class_name': 'EditText', 'content': 'Search|Search', 'input_text': source_file_name, 'clear': True}

    # Step 4: Click OK button to execute the search
    yield {'action_type': 'click', 'resource_id': 'android:id/button1', 'class_name': 'Button', 'content': 'OK'}

    # Step 5: Click on the source file in the search results to open it
    yield {'action_type': 'click', 'resource_id': 'android:id/text1', 'class_name': 'TextView', 'content': source_file_name}

    result = yield {'action_type': 'read', 'resource_id': 'net.gsantner.markor:id/document__fragment__edit__highlighting_editor', 'class_name': 'EditText', 'content': ''}
    if result["success"]:
        content = result["value"]
    # Parse the recipes from the content
    content = "\n".join(content)
    recipes = parse_recipes(content)

    # Step 6: Open Broccoli app using open_app action
    yield {'action_type': 'open_app', 'package': 'Broccoli'}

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
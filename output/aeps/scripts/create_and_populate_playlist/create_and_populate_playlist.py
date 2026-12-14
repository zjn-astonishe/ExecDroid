def create_and_populate_playlist(playlist_name="Rock Anthems 77", songs_list=['Orbiting Stars', 'Forever Young', 'Mystic Journey']):
    """
    Create a playlist in Retro Music with specified name and populate it with given songs in order

    Args:
        playlist_name (str): Name of the playlist to create
        songs_list (list): List of songs to add to the playlist in order
    """
    # Step 1: Open the Retro Music app
    yield {'action_type': 'open_app', 'package': 'Retro Music'}

    # Step 2: Click on the "Playlists" tab in the bottom navigation bar
    yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/action_playlist', 'class_name': 'FrameLayout', 'content': 'Playlists'}

    # Step 3: Click on the "More options" button (three dots) in the top right corner
    yield {'action_type': 'click', 'class_name': 'ImageView', 'content': 'More options'}

    # Step 4: Click on "New playlist" option from the menu
    yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/title', 'class_name': 'TextView', 'content': 'New playlist'}

    # Step 5: Click on the "Playlist name" text field to activate it
    yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/actionNewPlaylist', 'class_name': 'EditText', 'content': 'Playlist name'}

    # Step 6: Type the playlist name into the focused "Playlist name" text field
    yield {'action_type': 'type', 'resource_id': 'code.name.monkey.retromusic:id/actionNewPlaylist', 'class_name': 'EditText', 'content': 'Playlist name', 'input_text': playlist_name, 'clear': True}

    # Step 7: Click the "Create" button to create the playlist
    yield {'action_type': 'click', 'resource_id': 'android:id/button1', 'class_name': 'Button', 'content': 'Create'}

    # Step 8: Click on the "Songs" tab in the bottom navigation bar
    yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/action_song', 'class_name': 'FrameLayout', 'content': 'Songs'}

    # Step 9: Click on the search icon at the top left to open search
    yield {'action_type': 'click', 'class_name': 'ImageButton', 'content': 'Navigate up'}

    # Add each song to the playlist
    for song in songs_list:
        # Find and click the three-dot menu button for the current song
        # Note: This implementation assumes we can find the song by its name
        # In a real implementation, we might need to scroll through the list or search

        # Step 10: Type the song name in the search field
        yield {'action_type': 'type', 'resource_id': 'code.name.monkey.retromusic:id/searchView', 'class_name': 'EditText', 'content': 'Search|Search', 'input_text': song, 'clear': True}

        # Step 11: Click on the three-dot menu button next to the song
        yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/menu', 'class_name': 'ImageView'}

        # Step 12: Click on "Add to playlist" option from the context menu
        yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/title', 'class_name': 'TextView', 'content': 'Add to playlist'}

        # Step 13: Click on the playlist name in the playlist selection dialog
        yield {'action_type': 'click', 'resource_id': 'android:id/text1', 'class_name': 'TextView', 'content': playlist_name}

        # Step 14: Clear the current search text by clicking the clear button (X)
        yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/clearText', 'class_name': 'ImageView'}

    # Step 15: Click on the "Playlists" tab in the bottom navigation bar
    yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/action_playlist', 'class_name': 'FrameLayout', 'content': 'Playlists'}

    # Step 16: Click on the created playlist card to open it and view the songs
    yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/title', 'class_name': 'TextView', 'content': playlist_name}

    # Return success status
    return {"return_values": {}}
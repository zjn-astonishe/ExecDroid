def add_songs_to_queue(song_list=None, app_name="Retro music"):
    """
    Add specified songs in order to the playing queue in a music app

    Args:
        song_list: List of song names to add to the queue
        app_name: Name of the music application
    """
    if song_list is None:
        song_list = ['Endless Summer', 'Distant Memories']

    # Open the Retro music app
    yield {'action_type': 'open_app', 'package': app_name}

    # Click on the "Songs" tab in the bottom navigation bar
    yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/action_song', 'class_name': 'FrameLayout', 'content': 'Songs'}

    # Click on the search icon at the top left to open search
    yield {'action_type': 'click', 'class_name': 'ImageButton', 'content': 'Navigate up'}

    # Process each song in the list
    for song_name in song_list:
        # Type the song name in the search field
        yield {'action_type': 'type', 'resource_id': 'code.name.monkey.retromusic:id/searchView', 'class_name': 'EditText', 'content': 'Search|Search', 'input_text': song_name, 'clear': True}

        # Click the three-dot menu next to the song to open options
        response = yield {
            'action_type': 'click',
            'resource_id': 'code.name.monkey.retromusic:id/menu',
            'class_name': 'ImageView',
            'content': '',
        }

        # Wait briefly for the menu to appear
        yield {'action_type': 'wait', 'duration': 0.5}

        # Click "Add to playing queue" option
        response = yield {
            'action_type': 'click',
            'resource_id': 'code.name.monkey.retromusic:id/title',
            'class_name': 'TextView',
            'content': 'Add to playing queue'
        }

        # Wait briefly after adding to queue
        yield {'action_type': 'wait', 'duration': 0.5}

        # Clear the current search text by clicking the clear button (X)
        yield {'action_type': 'click', 'resource_id': 'code.name.monkey.retromusic:id/clearText', 'class_name': 'ImageView'}

    # Click the queue/playlist icon at the bottom right to view the playing queue
    response = yield {
        'action_type': 'click',
        'resource_id': 'code.name.monkey.retromusic:id/action_playlist',
        'class_name': 'FrameLayout',
        'content': 'Playlists'
    }

    # Click on the mini player to expand to the full now-playing screen
    response = yield {
        'action_type': 'click',
        'resource_id': 'code.name.monkey.retromusic:id/miniPlayerFragment',
        'class_name': 'LinearLayout',
        'content': ''
    }

    # Click the "Now playing queue" button to view the queue
    response = yield {
        'action_type': 'click',
        'resource_id': 'code.name.monkey.retromusic:id/now_playing',
        'class_name': 'Button',
        'content': 'Now playing queue'
    }

    return {"return_values": {}}
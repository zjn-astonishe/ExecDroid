def create_vlc_playlist_with_search(playlist_title="Documentary Insights Marathon", folder_path="Internal Memory/VLCVideos", file_names=['77p4_recording_67_raw.mp4', 'episode_90_export_2VEj.mp4']):
    """
    Create a playlist in VLC with specified files located in a designated folder, using search functionality to locate the files

    Args:
        playlist_title (str): The title of the playlist to be created
        folder_path (str): The path where the video files are located
        file_names (list): List of file names to include in the playlist
    """
    # Step 1: Open VLC app
    yield {'action_type': 'open_app', 'package': 'VLC'}

    # Step 2: Click the search button to open search functionality
    yield {
        'action_type': 'click',
        'resource_id': 'org.videolan.vlc:id/ml_menu_filter',
        'class_name': 'Button',
        'content': 'Search…'
    }

    # Process each file in the list
    for idx, filename in enumerate(file_names):
        # Remove extension for searching
        search_term = filename.rsplit('.', 1)[0]  # Get filename without extension

        # Step: Clear any existing search
        yield {
            'action_type': 'click',
            'resource_id': 'org.videolan.vlc:id/search_close_btn',
            'class_name': 'ImageView',
            'content': 'Clear query'
        }

        # Step: Type search term in the search field
        yield {
            'action_type': 'type',
            'resource_id': 'org.videolan.vlc:id/search_src_text',
            'class_name': 'AutoCompleteTextView',
            'content': '   Search in current list|   Search in current list',
            'input_text': search_term,
            'clear': True
        }

        # Step: Click the three-dot menu button (More Actions) on the found video
        # First, read the video title to ensure we're clicking the right one
        response = yield {
            'action_type': 'read',
            'resource_id': 'org.videolan.vlc:id/ml_item_title',
            'class_name': 'TextView',
            'content': '',
            'content_type': 'text'
        }

        if not response.get('success'):
            continue

        # Find the video with the search term in its title
        video_titles = response.get('value', [])
        target_video = None
        for title in video_titles:
            if search_term.lower() in title.lower() or title.lower() in search_term.lower():
                target_video = title
                break

        if target_video:
            # Click the more options button for this specific video
            yield {
                'action_type': 'click',
                'resource_id': 'org.videolan.vlc:id/item_more',
                'class_name': 'ImageView',
                'content': 'More Actions'
            }

            # Step: Click "Add to playlist" option from the context menu
            yield {
                'action_type': 'click',
                'resource_id': 'org.videolan.vlc:id/context_option_title',
                'class_name': 'TextView',
                'content': 'Add to playlist'
            }

            # If this is the first file, create a new playlist
            if idx == 0:
                # Step: Type playlist name in the playlist name field
                yield {
                    'action_type': 'type',
                    'class_name': 'EditText',
                    'content': 'Playlist name|Playlist name',
                    'input_text': playlist_title,
                    'clear': True
                }

                # Step: Click the CREATE button to create the playlist with the first file
                yield {
                    'action_type': 'click',
                    'resource_id': 'org.videolan.vlc:id/dialog_playlist_create',
                    'class_name': 'Button',
                    'content': 'CREATE'
                }
            else:
                # For subsequent files, select the existing playlist
                # Read available playlists to find our playlist
                response = yield {
                    'action_type': 'read',
                    'resource_id': 'org.videolan.vlc:id/textView16',
                    'class_name': 'TextView',
                    'content': '',
                    'content_type': 'text'
                }

                if response.get('success'):
                    playlist_titles = response.get('value', [])
                    target_playlist = None
                    for title in playlist_titles:
                        if playlist_title.lower() in title.lower():
                            target_playlist = title
                            break

                    if target_playlist:
                        # Click on the existing playlist
                        yield {
                            'action_type': 'click',
                            'resource_id': 'org.videolan.vlc:id/textView16',
                            'class_name': 'TextView',
                            'content': target_playlist
                        }

            # Step: Click the SAVE button to add the file to the playlist
            yield {
                'action_type': 'click',
                'resource_id': 'org.videolan.vlc:id/dialog_playlist_save',
                'class_name': 'Button',
                'content': 'SAVE'
            }

    # Step: Navigate to the PLAYLISTS tab to verify the playlist
    yield {
        'action_type': 'click',
        'resource_id': 'org.videolan.vlc:id/tab_title',
        'class_name': 'TextView',
        'content': 'PLAYLISTS'
    }

    # Step: Click on the created playlist to view its contents
    # Read playlist names to find our created playlist
    response = yield {
        'action_type': 'read',
        'resource_id': 'org.videolan.vlc:id/title',
        'class_name': 'TextView',
        'content': '',
        'content_type': 'text'
    }

    if response.get('success'):
        playlist_titles = response.get('value', [])
        target_playlist = None
        for title in playlist_titles:
            if playlist_title.lower() in title.lower():
                target_playlist = title
                break

        if target_playlist:
            yield {
                'action_type': 'click',
                'resource_id': 'org.videolan.vlc:id/title',
                'class_name': 'TextView',
                'content': target_playlist
            }

    return {"return_values": {}}
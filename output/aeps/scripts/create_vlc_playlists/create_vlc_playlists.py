def create_vlc_playlists(playlist_titles, video_files, folder_path="Internal Memory/VLCVideos"):
    """
    Create playlists in VLC with specified titles and video files from a designated folder,
    using search functionality to locate the files.

    Args:
        playlist_titles (list of str): List of playlist titles, corresponding to video_files in order.
        video_files (list of list of str): List of lists, each containing video file names for one playlist.
        folder_path (str): Path to the folder containing the video files, default="Internal Memory/VLCVideos".
    """
    # Step 1: Open VLC app
    response = yield {
        'action_type': 'open_app',
        'package': 'VLC'
    }

    if not response.get('success'):
        return {"return_values": {"error": response.get('error')}}

    # Step 2: Click the search button to open search functionality
    yield {
        'action_type': 'click',
        'resource_id': 'org.videolan.vlc:id/ml_menu_filter',
        'class_name': 'Button',
        'content': 'Search…'
    }

    index = 0
    for file_names in video_files:
        playlist_title = playlist_titles[index]

        # Process each file in the current playlist
        for idx, filename in enumerate(file_names):
            # Remove extension to use as search term
            search_term = filename.rsplit('.', 1)[0]

            # Step 3: Type search term into the search field
            yield {
                'action_type': 'type',
                'resource_id': 'org.videolan.vlc:id/search_src_text',
                'class_name': 'AutoCompleteTextView',
                'content': '   Search in current list|   Search in current list',
                'input_text': search_term,
                'clear': True
            }

            # Step 4: Read video titles from search results to locate the target video
            response = yield {
                'action_type': 'read',
                'resource_id': 'org.videolan.vlc:id/ml_item_title',
                'class_name': 'TextView',
                'content': '',
                'content_type': 'text'
            }

            if not response.get('success'):
                continue

            video_titles = response.get('value', [])
            target_video = None
            for title in video_titles:
                if search_term.lower() in title.lower() or title.lower() in search_term.lower():
                    target_video = title
                    break

            if target_video:
                # Step 5: Click the "More Actions" button (three-dot menu) for this video
                yield {
                    'action_type': 'click',
                    'resource_id': 'org.videolan.vlc:id/item_more',
                    'class_name': 'ImageView',
                    'content': 'More Actions'
                }

                # Step 6: Select "Add to playlist" from the context menu
                yield {
                    'action_type': 'click',
                    'resource_id': 'org.videolan.vlc:id/context_option_title',
                    'class_name': 'TextView',
                    'content': 'Add to playlist'
                }

                # If this is the first file for this playlist, create a new playlist
                if idx == 0:
                    # Step 7: Enter the playlist name
                    yield {
                        'action_type': 'type',
                        'class_name': 'EditText',
                        'content': 'Playlist name|Playlist name',
                        'input_text': playlist_title,
                        'clear': True
                    }

                    # Step 8: Click CREATE to create the playlist with the first file
                    yield {
                        'action_type': 'click',
                        'resource_id': 'org.videolan.vlc:id/dialog_playlist_create',
                        'class_name': 'Button',
                        'content': 'CREATE'
                    }
                else:
                    # For subsequent files, select the existing playlist
                    response = yield {
                        'action_type': 'read',
                        'resource_id': 'org.videolan.vlc:id/textView16',
                        'class_name': 'TextView',
                        'content': '',
                        'content_type': 'text'
                    }

                    if response.get('success'):
                        titles = response.get('value', [])
                        target_playlist = None
                        for title in titles:
                            if playlist_title.lower() in title.lower():
                                target_playlist = title
                                break

                        if target_playlist:
                            # Step 9: Click on the existing playlist
                            yield {
                                'action_type': 'click',
                                'resource_id': 'org.videolan.vlc:id/textView16',
                                'class_name': 'TextView',
                                'content': target_playlist
                            }

                # Step 10: Click SAVE to add the current file to the selected playlist
                yield {
                    'action_type': 'click',
                    'resource_id': 'org.videolan.vlc:id/dialog_playlist_save',
                    'class_name': 'Button',
                    'content': 'SAVE'
                }

                # Step 11: Clear any existing search query
                yield {
                    'action_type': 'click',
                    'resource_id': 'org.videolan.vlc:id/search_close_btn',
                    'class_name': 'ImageView',
                    'content': 'Clear query'
                }

        index += 1

    return {"return_values": {}}
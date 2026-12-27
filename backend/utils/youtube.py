"""Look up a YouTube video without exposing the API key to browsers."""
import os
import re
from functools import lru_cache

import requests


@lru_cache(maxsize=2048)
def get_youtube_embed_url(band_name: str, album_name: str) -> str | None:
    api_key = os.getenv('YOUTUBE_API_KEY')
    if not api_key:
        raise RuntimeError('YouTube search is not configured')

    try:
        response = requests.get(
            'https://www.googleapis.com/youtube/v3/search',
            params={
                'key': api_key,
                'q': f'{band_name} {album_name} official',
                'part': 'id',
                'maxResults': 1,
                'type': 'video',
            },
            timeout=8,
        )
        response.raise_for_status()
    except requests.RequestException:
        # requests exceptions can include the URL, which contains the API key.
        raise RuntimeError('YouTube lookup failed') from None
    items = response.json().get('items', [])
    video_id = items[0].get('id', {}).get('videoId') if items else None
    if not isinstance(video_id, str) or not re.fullmatch(r'[A-Za-z0-9_-]{11}', video_id):
        return None
    return f'https://www.youtube-nocookie.com/embed/{video_id}'

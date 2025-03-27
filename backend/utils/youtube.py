from googleapiclient.discovery import build
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def get_youtube_embed_url(band_name, album_name):
    """
    Search for a YouTube video using the band name and album name.
    Returns the embed URL of the first result.
    """
    try:
        # Get YouTube API key
        api_key = os.getenv('YOUTUBE_API_KEY')
        if not api_key:
            print("Warning: YOUTUBE_API_KEY not found in environment variables")
            return None
            
        # Create YouTube API client
        youtube = build('youtube', 'v3', developerKey=api_key)
        
        # Create search query
        search_query = f"{band_name} {album_name} official"
        
        # Search for videos
        search_response = youtube.search().list(
            q=search_query,
            part='id,snippet',
            maxResults=1,
            type='video',
            order='relevance'
        ).execute()
        
        # Get the video ID from the first result
        if search_response['items']:
            video_id = search_response['items'][0]['id']['videoId']
            return f'https://www.youtube.com/embed/{video_id}'
        return None
        
    except Exception as e:
        print(f"Error searching YouTube: {e}")
        return None 
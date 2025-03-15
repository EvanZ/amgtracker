#!/usr/bin/env python3
"""
Script to test updating a single album with Apple Music data.
This will find an album in the database and attempt to update it using the Apple Music API.
"""
import sys
import logging
from sqlalchemy import create_engine, text
from src.db.database import db, Album, Song, Genre
from backend.api.apple_music import AppleMusicClient

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def get_album_to_update():
    """Get an album to update from the database."""
    try:
        # Try to find an album without Apple Music ID first
        album = db.session.query(Album).filter(Album.apple_music_id == None).first()
        
        # If no albums without Apple Music ID, just get any album
        if not album:
            album = db.session.query(Album).first()
            
        if album:
            logger.info(f"Found album to update: {album.band_name} - {album.album_name}")
            return album
        else:
            logger.error("No albums found in the database!")
            return None
    except Exception as e:
        logger.error(f"Error finding album to update: {e}")
        return None

def update_album_with_apple_music(album, client):
    """Update an album with data from Apple Music."""
    try:
        # Search for the album on Apple Music
        logger.info(f"Searching Apple Music for: {album.band_name} - {album.album_name}")
        search_query = f"{album.band_name} {album.album_name}"
        search_results = client.search_album(search_query)
        
        if not search_results or 'results' not in search_results or not search_results['results'].get('albums', {}).get('data'):
            logger.warning(f"No results found on Apple Music for: {search_query}")
            return False
        
        # Get the first result
        first_result = search_results['results']['albums']['data'][0]
        album_id = first_result['id']
        
        # Get album details
        logger.info(f"Getting details for Apple Music album ID: {album_id}")
        album_details = client.get_album_details(album_id)
        
        if not album_details or 'data' not in album_details or not album_details['data']:
            logger.warning(f"Could not get details for Apple Music album ID: {album_id}")
            return False
        
        # Extract album data
        album_data = album_details['data'][0]['attributes']
        artist = album_data.get('artistName')
        album_name = album_data.get('name')
        artwork_url = None
        
        # Get artwork URL
        if 'artwork' in album_data:
            artwork = album_data['artwork']
            artwork_url = artwork.get('url').replace('{w}', '1200').replace('{h}', '1200')
        
        # Get release date
        release_date = album_data.get('releaseDate')
        
        # Get genres
        genres = []
        if 'genreNames' in album_data:
            genres = album_data['genreNames']
        
        # Get tracks
        tracks = []
        if 'tracks' in album_data and 'data' in album_data['tracks']:
            for track in album_data['tracks']['data']:
                track_attrs = track.get('attributes', {})
                track_data = {
                    'name': track_attrs.get('name'),
                    'track_number': track_attrs.get('trackNumber'),
                    'disc_number': track_attrs.get('discNumber', 1),
                    'duration': track_attrs.get('durationInMillis'),
                    'preview_url': track_attrs.get('previews', [{}])[0].get('url') if track_attrs.get('previews') else None,
                    'id': track.get('id')
                }
                tracks.append(track_data)
        
        # Prepare data for update
        apple_music_data = {
            'id': album_id,
            'name': album_name,
            'artist': artist,
            'artistId': album_data.get('artistId'),
            'artwork_url': artwork_url,
            'url': album_data.get('url'),
            'release_date': release_date,
            'copyright': album_data.get('copyright'),
            'recordLabel': album_data.get('recordLabel'),
            'trackCount': album_data.get('trackCount'),
            'genres': genres,
            'tracks': tracks
        }
        
        # Update the album
        logger.info(f"Updating album {album.id} with Apple Music data")
        updated_album = db.update_album_from_apple_music(album.id, apple_music_data)
        
        if updated_album:
            logger.info(f"Successfully updated album: {updated_album['band_name']} - {updated_album['album_name']}")
            return True
        else:
            logger.warning(f"Failed to update album {album.id}")
            return False
        
    except Exception as e:
        logger.error(f"Error updating album with Apple Music data: {e}")
        return False

if __name__ == "__main__":
    # Initialize Apple Music client
    try:
        client = AppleMusicClient()
        logger.info("Apple Music client initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize Apple Music client: {e}")
        sys.exit(1)
    
    # Get an album to update
    album = get_album_to_update()
    if not album:
        logger.error("No album found to update. Exiting.")
        sys.exit(1)
    
    # Update the album
    success = update_album_with_apple_music(album, client)
    
    if success:
        logger.info("Album update completed successfully!")
        sys.exit(0)
    else:
        logger.error("Album update failed.")
        sys.exit(1) 
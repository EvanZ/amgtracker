#!/usr/bin/env python

import sys
import os
import json
import logging

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# Add the parent directory to the path to import modules properly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from backend.api.apple_music import AppleMusicClient

def check_apple_music():
    """Check the Apple Music API response for an album."""
    print("Checking Apple Music API response...")
    
    try:
        # Initialize Apple Music client
        client = AppleMusicClient()
        
        # Test connection
        success, message = client.test_connection()
        print(f"Connection test: {success}, {message}")
        
        if not success:
            print("Failed to connect to Apple Music API")
            return
        
        # Get album details
        album_id = "1785240891"  # Nite - Cult of the Serpent Sun
        print(f"Getting details for album ID: {album_id}")
        
        album = client.get_album_details(album_id)
        
        if not album:
            print("Failed to get album details")
            return
        
        # Print album details
        print("\nAlbum Details:")
        print(f"ID: {album.get('id')}")
        print(f"Name: {album.get('name')}")
        print(f"Artist: {album.get('artist')}")
        print(f"Artist ID: {album.get('artistId')}")
        print(f"URL: {album.get('url')}")
        print(f"Release Date: {album.get('release_date')}")
        print(f"Genres: {', '.join(album.get('genreNames', []))}")
        print(f"Copyright: {album.get('copyright')}")
        print(f"Record Label: {album.get('recordLabel')}")
        print(f"Track Count: {album.get('trackCount')}")
        
        # Print tracks
        tracks = album.get('tracks', [])
        print(f"\nTracks ({len(tracks)}):")
        for track in tracks:
            print(f"  {track.get('track_number')}. {track.get('name')} - {track.get('duration')} ms")
        
        # Print raw response for debugging
        print("\nRaw Response:")
        print(json.dumps(album, indent=2))
        
    except Exception as e:
        print(f"Error checking Apple Music API: {e}")

if __name__ == "__main__":
    check_apple_music() 
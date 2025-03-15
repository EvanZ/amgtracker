#!/usr/bin/env python3
"""
Test Apple Music API album details retrieval.
This script tests the get_album_details function of the AppleMusicClient.
"""

import os
import sys
import logging
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

# Add project root to path
sys.path.append('.')

# Import AppleMusicClient
from backend.api.apple_music import AppleMusicClient

# Configure logging
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

def main():
    # Initialize client
    client = AppleMusicClient()
    
    # Test connection
    print("Testing connection:")
    result, msg = client.test_connection()
    print(f"Connection test: {result}, {msg}")
    
    if not result:
        print("Connection test failed, cannot proceed")
        return
    
    # Test album search
    print("\nTesting album search:")
    artist = "Cradle of Filth"
    album = "The Screaming of the Valkyries"
    
    print(f"Searching for: {artist} - {album}")
    search_result = client.search_album(artist, album)
    
    if search_result:
        print(f"Found: {search_result['artist']} - {search_result['name']} (ID: {search_result['id']})")
        album_id = search_result['id']
    else:
        print("Search failed, using hardcoded album ID")
        album_id = "1785262819"  # Known album ID for testing
    
    # Test get album details
    print(f"\nGetting details for album ID: {album_id}")
    try:
        details = client.get_album_details(album_id)
        
        if details:
            print(f"Successfully retrieved album details:")
            print(f"  Album: {details['name']}")
            print(f"  Artist: {details['artist']}")
            print(f"  Release Date: {details['release_date']}")
            print(f"  Tracks: {len(details['tracks'])}")
        else:
            print("Failed to retrieve album details")
            
    except Exception as e:
        import traceback
        print(f"Error retrieving album details: {e}")
        print(traceback.format_exc())

if __name__ == "__main__":
    main() 
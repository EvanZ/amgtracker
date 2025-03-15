#!/usr/bin/env python3
"""
Test script for Apple Music API integration.

This script tests the Apple Music API integration by:
1. Checking the configuration
2. Testing connection to the API
3. Searching for a metal album
4. Getting album details
5. Creating a playlist (requires user token)
"""

import os
import sys
import json
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add the project root to the path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

# Import the Apple Music client
from backend.api.apple_music import apple_music

def test_setup():
    """Test if the Apple Music client is properly set up."""
    print("\n=== Testing Apple Music API Setup ===")
    
    # Check if the client is configured
    is_configured = apple_music.is_configured()
    if is_configured:
        print("✅ Apple Music client is configured")
    else:
        print("❌ Apple Music client is not configured")
        print("Please run setup_apple_music.py to configure the client")
        return False
    
    # Test connection
    print("\nTesting connection to Apple Music API...")
    success, message = apple_music.test_connection()
    if success:
        print(f"✅ {message}")
    else:
        print(f"❌ {message}")
        return False
    
    return True

def test_search():
    """Test searching for an album."""
    print("\n=== Testing Album Search ===")
    
    # Define some metal bands and albums to search for
    test_albums = [
        ("Metallica", "Master of Puppets"),
        ("Iron Maiden", "The Number of the Beast"),
        ("Black Sabbath", "Paranoid"),
        ("Slayer", "Reign in Blood"),
        ("Megadeth", "Rust in Peace")
    ]
    
    success_count = 0
    
    for band, album in test_albums:
        print(f"\nSearching for: {band} - {album}")
        result = apple_music.search_album(band, album)
        
        if result:
            success_count += 1
            print(f"✅ Found: {result['artist']} - {result['name']}")
            print(f"   ID: {result['id']}")
            print(f"   URL: {result['url']}")
            print(f"   Artwork: {result['artwork_url']}")
            print(f"   Track Count: {result['track_count']}")
            print(f"   Release Date: {result['release_date']}")
        else:
            print(f"❌ No results found for {band} - {album}")
    
    print(f"\nFound {success_count} out of {len(test_albums)} albums")
    return success_count > 0

def test_album_details():
    """Test getting detailed information about an album."""
    print("\n=== Testing Album Details ===")
    
    # First search for an album
    band = "Metallica"
    album = "Master of Puppets"
    search_result = apple_music.search_album(band, album)
    
    if not search_result:
        print(f"❌ Could not find {band} - {album} to test details")
        return False
    
    # Get the album details
    album_id = search_result['id']
    print(f"Getting details for album: {album_id}")
    details = apple_music.get_album_details(album_id)
    
    if details:
        print(f"✅ Got details for: {details['artist']} - {details['name']}")
        print(f"   Genre: {details['genre']}")
        print(f"   Release Date: {details['release_date']}")
        print(f"   Tracks: {len(details['tracks'])}")
        
        print("\n   Track List:")
        for track in details['tracks']:
            print(f"   {track['track_number']}. {track['name']} ({track['duration']/1000:.2f}s)")
        
        return True
    else:
        print(f"❌ Could not get details for album {album_id}")
        return False

def test_playlist():
    """Test playlist functionality (requires user token)."""
    print("\n=== Testing Playlist Functionality ===")
    
    if not apple_music.user_token:
        print("❌ No user token available. Skipping playlist test.")
        return False
    
    # Get or create a playlist for the current year
    current_year = 2025
    print(f"Getting or creating playlist for {current_year}...")
    playlist = apple_music.get_or_create_yearly_playlist(current_year)
    
    if not playlist:
        print("❌ Could not get or create playlist")
        return False
    
    print(f"✅ {'Found' if playlist['exists'] else 'Created'} playlist: {playlist['name']} (ID: {playlist['id']})")
    
    # Try to add an album to the playlist
    band = "Metallica"
    album = "Master of Puppets"
    search_result = apple_music.search_album(band, album)
    
    if not search_result:
        print(f"❌ Could not find {band} - {album} to add to playlist")
        return False
    
    album_id = search_result['id']
    print(f"Adding album {album_id} to playlist {playlist['id']}...")
    success = apple_music.add_album_to_playlist(playlist['id'], album_id)
    
    if success:
        print(f"✅ Successfully added {band} - {album} to playlist")
        return True
    else:
        print(f"❌ Failed to add {band} - {album} to playlist")
        return False

def main():
    """Main function to test Apple Music API functionality."""
    print("====================================")
    print("Apple Music API Test")
    print("====================================")
    
    # Test setup
    if not test_setup():
        print("\n❌ Setup test failed. Please fix the issues and try again.")
        return
    
    # Test search
    if not test_search():
        print("\n❌ Search test failed. Please fix the issues and try again.")
    
    # Test album details
    test_album_details()
    
    # Test playlist functionality
    test_playlist()
    
    print("\n====================================")
    print("Test Complete!")
    print("====================================")

if __name__ == "__main__":
    main() 
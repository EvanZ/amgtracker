#!/usr/bin/env python
import requests
import json
import sys
from pprint import pprint

# Base URL for API
BASE_URL = "http://localhost:8000"

def test_apple_music_filter():
    """Test the hasAppleMusic filter to verify it correctly filters albums."""
    print("Testing Apple Music Filter API functionality...\n")

    # First get a list of all albums without any filter
    response = requests.get(f"{BASE_URL}/albums?size=100")
    if response.status_code != 200:
        print(f"Error: Failed to fetch albums. Status code: {response.status_code}")
        print(response.text)
        return False
        
    all_albums = response.json()["items"]
    total_albums = len(all_albums)
    
    print(f"Total albums in database: {total_albums}")
    
    # Count how many albums have apple_music_id
    albums_with_apple_music = [a for a in all_albums if a.get("apple_music_id") is not None]
    count_with_id = len(albums_with_apple_music)
    
    print(f"Albums with apple_music_id: {count_with_id}")
    print(f"Albums without apple_music_id: {total_albums - count_with_id}")
    
    # Now test the API with hasAppleMusic=true filter
    response = requests.get(f"{BASE_URL}/albums?size=100&hasAppleMusic=true")
    if response.status_code != 200:
        print(f"Error: Failed to fetch filtered albums. Status code: {response.status_code}")
        print(response.text)
        return False
        
    filtered_albums = response.json()["items"]
    filtered_count = len(filtered_albums)
    
    print(f"\nFiltered albums with hasAppleMusic=true: {filtered_count}")
    
    # Check the filtered results to verify all have apple_music_id
    for album in filtered_albums:
        if album.get("apple_music_id") is None:
            print(f"ERROR: Album without apple_music_id was returned in filtered results: {album['id']} - {album['band_name']} - {album['album_name']}")
            return False
            
    # Verify count matches our count from all albums
    if filtered_count != count_with_id:
        print(f"ERROR: Filter returned {filtered_count} albums, but we found {count_with_id} albums with apple_music_id")
        return False
    
    print("\nAPI filtering is working correctly! All filtered albums have apple_music_id")
    
    # Now get a sample album with apple_music_id to check format
    sample_album = albums_with_apple_music[0] if albums_with_apple_music else None
    if sample_album:
        print(f"\nSample album with apple_music_id: {sample_album['id']} - {sample_album['band_name']} - {sample_album['album_name']}")
        print(f"apple_music_id: {sample_album['apple_music_id']} (type: {type(sample_album['apple_music_id']).__name__})")
    
    return True

if __name__ == "__main__":
    success = test_apple_music_filter()
    sys.exit(0 if success else 1) 
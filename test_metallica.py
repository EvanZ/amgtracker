#!/usr/bin/env python3
"""
Test script to fetch and display metadata for Metallica's "Master of Puppets" album from Apple Music API.
This script will also demonstrate the units used for the total_runtime field.
"""

import os
import sys
import json
import logging
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

# Add project root to path
sys.path.append('.')

# Import AppleMusicClient
from backend.api.apple_music import AppleMusicClient
from src.db.database import Album, db

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def format_milliseconds(ms):
    """Convert milliseconds to a human-readable format (HH:MM:SS)."""
    total_seconds = ms // 1000
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    
    if hours > 0:
        return f"{hours}:{minutes:02d}:{seconds:02d}"
    else:
        return f"{minutes}:{seconds:02d}"

def main():
    # Initialize client
    client = AppleMusicClient()
    
    # Test connection
    logger.info("Testing Apple Music API connection...")
    result, msg = client.test_connection()
    if not result:
        logger.error(f"Connection test failed: {msg}")
        return
    logger.info(f"Connection test successful: {msg}")
    
    # Search for Metallica's Master of Puppets
    artist = "Metallica"
    album = "Master of Puppets"
    logger.info(f"Searching for: {artist} - {album}")
    
    search_result = client.search_album(artist, album)
    
    if not search_result:
        logger.error("Search failed, no results found")
        return
    
    logger.info(f"Found: {search_result['artist']} - {search_result['name']} (ID: {search_result['id']})")
    
    # Get detailed album info
    album_id = search_result['id']
    logger.info(f"Fetching detailed information for album ID: {album_id}")
    
    details = client.get_album_details(album_id)
    
    if not details:
        logger.error("Failed to retrieve album details")
        return
    
    # Print all metadata in a structured format
    print("\n===== ALBUM METADATA FROM APPLE MUSIC =====\n")
    print(f"Album: {details.get('name')}")
    print(f"Artist: {details.get('artist')}")
    print(f"Release Date: {details.get('release_date')}")
    print(f"Apple Music ID: {details.get('id')}")
    print(f"URL: {details.get('url')}")
    print(f"Artwork URL: {details.get('artwork_url')}")
    
    # Calculate total runtime in milliseconds
    total_runtime_ms = 0
    if 'tracks' in details:
        for track in details['tracks']:
            if 'duration' in track and track['duration']:
                total_runtime_ms += track['duration']
    
    # Format and display total runtime
    print(f"\nTotal Runtime: {total_runtime_ms} milliseconds")
    print(f"Total Runtime (formatted): {format_milliseconds(total_runtime_ms)}")
    
    # Print track information
    print("\n===== TRACK INFORMATION =====\n")
    if 'tracks' in details:
        for track in details['tracks']:
            duration_formatted = format_milliseconds(track.get('duration', 0)) if track.get('duration') else "N/A"
            print(f"{track.get('track_number', 'N/A')}. {track.get('name')} - {duration_formatted} ({track.get('duration', 'N/A')} ms)")
    
    # Check the Album table schema to confirm total_runtime units
    print("\n===== DATABASE SCHEMA INFORMATION =====\n")
    try:
        # Get a sample album with runtime info
        sample_album = db.session.query(Album).filter(Album.total_runtime != None).first()
        if sample_album:
            print(f"Sample album from database: {sample_album.band_name} - {sample_album.album_name}")
            print(f"Total runtime in database: {sample_album.total_runtime} (assumed to be milliseconds)")
            print(f"Formatted runtime: {format_milliseconds(sample_album.total_runtime)}")
            print(f"Album.format_total_runtime() method: {sample_album.format_total_runtime()}")
        else:
            print("No albums with runtime information found in the database")
    except Exception as e:
        print(f"Error accessing database: {str(e)}")
    
    # Print some example conversion calculations
    print("\n===== RUNTIME CONVERSION EXAMPLES =====\n")
    example_ms = 3_540_000  # Example: 59 minutes
    print(f"Example milliseconds: {example_ms}")
    print(f"Converted to minutes:seconds: {format_milliseconds(example_ms)}")
    
    print("\nExample runtime values:")
    examples = [
        60_000,       # 1 minute
        3_600_000,    # 1 hour
        5_400_000,    # 1 hour 30 minutes
        2_730_000     # 45 minutes 30 seconds
    ]
    
    for ex in examples:
        print(f"{ex} ms = {format_milliseconds(ex)}")

if __name__ == "__main__":
    main() 
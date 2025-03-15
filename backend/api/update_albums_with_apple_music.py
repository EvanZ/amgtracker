#!/usr/bin/env python3
"""
Script to update existing albums in the database with Apple Music information.

This script will:
1. Connect to the database
2. Get all albums that don't have Apple Music URLs
3. Search for each album on Apple Music
4. Update the database with the Apple Music information
"""

import os
import sys
import logging
import time
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add the project root to the path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Import the Apple Music client
from backend.api.apple_music import apple_music

def get_albums_without_apple_music():
    """Get all albums that don't have Apple Music URLs."""
    conn = None
    try:
        # Connect to the database
        conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        
        # Query for albums without Apple Music URLs
        cursor.execute("""
            SELECT id, band_name, album_name, genre
            FROM albums
            WHERE apple_music_url IS NULL
            ORDER BY id
        """)
        
        albums = cursor.fetchall()
        logger.info(f"Found {len(albums)} albums without Apple Music URLs")
        return albums
        
    except Exception as e:
        logger.error(f"Error getting albums: {e}")
        return []
        
    finally:
        if conn:
            conn.close()

def update_album_with_apple_music(album_id, band_name, album_name):
    """Search for an album on Apple Music and update the database."""
    try:
        # Search for the album
        result = apple_music.search_album(band_name, album_name)
        
        if not result:
            logger.info(f"No Apple Music result found for {band_name} - {album_name}")
            return False
        
        # Update the database
        conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE albums
            SET apple_music_url = %s,
                updated_at = NOW()
            WHERE id = %s
        """, (result['url'], album_id))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        logger.info(f"Updated album {band_name} - {album_name} with Apple Music URL: {result['url']}")
        return True
        
    except Exception as e:
        logger.error(f"Error updating album {band_name} - {album_name}: {e}")
        return False

def process_albums_batch(albums, batch_size=10, delay=1):
    """Process a batch of albums with a delay between API calls."""
    success_count = 0
    total_count = len(albums)
    
    logger.info(f"Processing {total_count} albums in batches of {batch_size}")
    
    for i, album in enumerate(albums):
        album_id = album['id']
        band_name = album['band_name']
        album_name = album['album_name']
        
        logger.info(f"Processing {i+1}/{total_count}: {band_name} - {album_name}")
        
        success = update_album_with_apple_music(album_id, band_name, album_name)
        if success:
            success_count += 1
        
        # Add delay between API calls to avoid rate limiting
        if (i + 1) % batch_size == 0 and i < total_count - 1:
            logger.info(f"Processed {i+1} albums. Pausing for {delay} seconds...")
            time.sleep(delay)
    
    return success_count

def main():
    """Main function to update albums with Apple Music information."""
    print("====================================")
    print("Updating Albums with Apple Music")
    print("====================================")
    
    # Check if Apple Music client is configured
    if not apple_music.is_configured():
        logger.error("Apple Music client is not configured")
        print("❌ Apple Music client is not configured")
        print("Please run setup_apple_music.py to configure the client")
        return
    
    # Get albums without Apple Music URLs
    albums = get_albums_without_apple_music()
    if not albums:
        print("✅ No albums found without Apple Music URLs")
        return
    
    print(f"Found {len(albums)} albums without Apple Music URLs")
    
    # Process the albums
    success_count = process_albums_batch(albums)
    
    print(f"\n✅ Updated {success_count} out of {len(albums)} albums with Apple Music information")
    
    print("\n====================================")
    print("Update Complete!")
    print("====================================")

if __name__ == "__main__":
    main() 
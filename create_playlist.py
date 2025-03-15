#!/usr/bin/env python3
"""
Script to create a playlist of the top metal albums for a specified year.

This script will:
1. Connect to the database
2. Get the top-rated albums for the specified year
3. Create a playlist on Apple Music
4. Add the albums to the playlist
"""

import os
import sys
import argparse
import logging
import psycopg2
import psycopg2.extras
from datetime import datetime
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
try:
    from backend.api.apple_music import apple_music
except ImportError:
    logger.error("Could not import Apple Music client. Make sure you're in the project root directory.")
    sys.exit(1)

def get_top_albums_for_year(year, limit=25, min_rating=3.5):
    """Get the top-rated albums for a specific year."""
    conn = None
    try:
        # Connect to the database
        conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
        cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        
        # Query for top-rated albums with Apple Music URLs
        cursor.execute("""
            SELECT a.id, a.band_name, a.album_name, a.genre, a.apple_music_url, 
                   AVG(r.rating) AS avg_rating, COUNT(r.id) AS review_count
            FROM albums a
            JOIN reviews r ON a.id = r.album_id
            WHERE EXTRACT(YEAR FROM a.release_date) = %s
            AND a.apple_music_url IS NOT NULL
            GROUP BY a.id, a.band_name, a.album_name, a.genre, a.apple_music_url
            HAVING AVG(r.rating) >= %s
            ORDER BY avg_rating DESC
            LIMIT %s
        """, (year, min_rating, limit))
        
        albums = cursor.fetchall()
        logger.info(f"Found {len(albums)} top-rated albums for {year}")
        return albums
        
    except Exception as e:
        logger.error(f"Error getting top albums: {e}")
        return []
        
    finally:
        if conn:
            conn.close()

def create_yearly_playlist(year, albums):
    """Create a playlist for the specified year and add albums."""
    if not apple_music.is_configured():
        logger.error("Apple Music client is not configured.")
        return False
    
    if not apple_music.user_token:
        logger.error("No Apple Music user token found.")
        return False
    
    # Get or create the playlist
    playlist = apple_music.get_or_create_yearly_playlist(year)
    if not playlist:
        logger.error(f"Failed to get or create playlist for {year}")
        return False
    
    logger.info(f"{'Found existing' if playlist['exists'] else 'Created new'} playlist: {playlist['name']} (ID: {playlist['id']})")
    
    # Add each album to the playlist
    success_count = 0
    for album in albums:
        # Extract the Apple Music ID from the URL
        apple_music_url = album['apple_music_url']
        album_id = None
        
        if '/album/' in apple_music_url:
            album_id = apple_music_url.split('/album/')[1].split('/')[1]
        
        if not album_id:
            logger.warning(f"Could not extract album ID from URL: {apple_music_url}")
            continue
        
        logger.info(f"Adding album: {album['band_name']} - {album['album_name']} (Rating: {album['avg_rating']:.1f})")
        
        try:
            # Add the album to the playlist
            success = apple_music.add_album_to_playlist(playlist['id'], album_id)
            if success:
                logger.info(f"✅ Successfully added {album['band_name']} - {album['album_name']} to playlist")
                success_count += 1
            else:
                logger.error(f"❌ Failed to add {album['band_name']} - {album['album_name']} to playlist")
        except Exception as e:
            logger.error(f"Error adding album to playlist: {e}")
    
    logger.info(f"Added {success_count} out of {len(albums)} albums to the playlist")
    return success_count > 0

def main():
    """Main function to create a playlist of top metal albums."""
    parser = argparse.ArgumentParser(description='Create an Apple Music playlist of top metal albums for a year')
    parser.add_argument('--year', type=int, default=datetime.now().year,
                        help='Year to create playlist for (default: current year)')
    parser.add_argument('--limit', type=int, default=25,
                        help='Maximum number of albums to include (default: 25)')
    parser.add_argument('--min-rating', type=float, default=3.5,
                        help='Minimum average rating to include (default: 3.5)')
    
    args = parser.parse_args()
    year = args.year
    limit = args.limit
    min_rating = args.min_rating
    
    print("====================================")
    print(f"Creating Top Metal Albums {year} Playlist")
    print("====================================")
    
    # Get top albums for the year
    albums = get_top_albums_for_year(year, limit, min_rating)
    if not albums:
        print(f"No albums found for {year} with a rating of {min_rating} or higher.")
        return
    
    print(f"Found {len(albums)} top-rated albums for {year}:")
    print("-" * 50)
    
    for i, album in enumerate(albums, 1):
        print(f"{i}. {album['band_name']} - {album['album_name']}")
        print(f"   Genre: {album['genre']}")
        print(f"   Rating: {album['avg_rating']:.1f} ({album['review_count']} reviews)")
        print(f"   Apple Music: {album['apple_music_url']}")
        print("-" * 50)
    
    # Ask for confirmation
    print(f"\nDo you want to create a playlist with these {len(albums)} albums? (y/n)")
    choice = input("> ").strip().lower()
    
    if choice != 'y':
        print("Cancelled.")
        return
    
    # Create the playlist
    success = create_yearly_playlist(year, albums)
    
    print("\n====================================")
    if success:
        print(f"✅ Playlist 'Best Metal Albums {year}' created successfully!")
    else:
        print(f"❌ Failed to create playlist.")
    print("====================================")

if __name__ == "__main__":
    main() 
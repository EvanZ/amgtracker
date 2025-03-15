#!/usr/bin/env python3
"""
Update Album Database with Apple Music API

This script processes albums in the database and enriches them with data from Apple Music API:
- Album metadata (release date, record label, copyright, etc.)
- Track listings with durations and preview URLs
- Genre classifications
- High-quality album artwork (saved locally)
- Apple Music embed codes

It can be run in different modes:
- Update all albums (default)
- Update only albums missing Apple Music data
- Update a specific album by ID

Usage:
    python backend/update_with_apple_music.py [options]

Options:
    --id ID              Update a specific album by ID
    --missing-only       Only update albums without Apple Music data
    --limit N            Limit the number of albums to process
    --force              Force update even if album already has Apple Music data
    --dry-run            Show what would be updated without making changes
    --artwork-only       Only download artwork for albums that have Apple Music data but no local artwork
"""

import os
import sys
import time
import logging
import argparse
import progressbar
import getpass
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load .env file before importing database module
try:
    from dotenv import load_dotenv
    logger.info("Loading environment variables from .env file with override=True")
    load_dotenv(override=True)
    # Log database connection settings (from .env)
    logger.info("Database connection settings from environment:")
    logger.info(f"  DB_USER: {os.getenv('DB_USER', '(not set)')}")
    logger.info(f"  DB_NAME: {os.getenv('DB_NAME', '(not set)')}")
    logger.info(f"  DB_HOST: {os.getenv('DB_HOST', 'localhost')}")
    logger.info(f"  DB_PORT: {os.getenv('DB_PORT', '5432')}")
except ImportError:
    logger.warning("python-dotenv not installed. Using environment variables directly.")
    logger.info("Database connection will use environment variables or defaults")

# Add the project root to the path so we can import our modules
sys.path.append(os.path.abspath(os.path.dirname(os.path.dirname(__file__))))

from src.db.database import db, Album, Song, Genre
from backend.api.apple_music import AppleMusicClient

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Update albums with data from Apple Music API')
    parser.add_argument('--id', type=int, help='Update a specific album by ID')
    parser.add_argument('--missing-only', action='store_true', help='Only update albums without Apple Music data')
    parser.add_argument('--limit', type=int, default=0, help='Limit the number of albums to process')
    parser.add_argument('--force', action='store_true', help='Force update even if album already has Apple Music data')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be updated without making changes')
    parser.add_argument('--artwork-only', action='store_true', help='Only download artwork for albums that have Apple Music data but no local artwork')
    parser.add_argument('--sleep', type=float, default=1.0, help='Sleep time between API calls in seconds')
    return parser.parse_args()

def update_album_artwork(args):
    """Update album artwork for albums that have Apple Music data but no local artwork."""
    query = db.session.query(Album).filter(
        Album.apple_music_id != None,  # Has Apple Music data
        (Album.local_art_path == None) | (Album.local_art_path == '')  # No local artwork
    )
    
    if args.limit > 0:
        albums = query.limit(args.limit).all()
    else:
        albums = query.all()
    
    logger.info(f"Found {len(albums)} albums with Apple Music data but no local artwork")
    
    if not albums:
        return 0
    
    success_count = 0
    with progressbar.ProgressBar(max_value=len(albums)) as bar:
        for i, album in enumerate(albums):
            logger.info(f"Processing artwork for {album.band_name} - {album.album_name} (ID: {album.id})")
            
            if not album.album_art_url:
                logger.warning(f"Album ID {album.id} has no artwork URL")
                bar.update(i + 1)
                continue
            
            # If it's a dry run, just show what we would update
            if args.dry_run:
                logger.info(f"DRY RUN: Would download artwork from {album.album_art_url}")
                success_count += 1
                bar.update(i + 1)
                continue
            
            # Download and save the artwork
            local_path = db.save_album_artwork(album.id, album.album_art_url)
            if local_path:
                logger.info(f"Saved artwork for album ID {album.id} to {local_path}")
                success_count += 1
            else:
                logger.warning(f"Failed to save artwork for album ID {album.id}")
            
            # Sleep between API calls to avoid rate limits
            if i < len(albums) - 1:  # Don't sleep after the last album
                time.sleep(args.sleep)
            
            bar.update(i + 1)
    
    logger.info(f"Processed {len(albums)} albums. Successfully updated {success_count} artworks.")
    return success_count

def update_embed_codes(args):
    """Update Apple Music embed codes for albums that have Apple Music ID but no embed code."""
    albums = db.session.query(Album).filter(
        Album.apple_music_id != None,  # Has Apple Music ID
        (Album.embed_code == None) | (Album.embed_code == '')  # No embed code
    ).all()
    
    logger.info(f"Found {len(albums)} albums with Apple Music ID but no embed code")
    
    if not albums:
        return 0
    
    success_count = 0
    for album in albums:
        # Generate Apple Music embed code
        embed_code = f'<iframe allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write" frameborder="0" height="450" style="width:100%;max-width:660px;overflow:hidden;background:transparent;" sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation" src="https://embed.music.apple.com/us/album/{album.apple_music_id}"></iframe>'
        
        logger.info(f"Updating embed code for {album.band_name} - {album.album_name} (ID: {album.id})")
        
        # If it's a dry run, just show what we would update
        if args.dry_run:
            logger.info(f"DRY RUN: Would update embed code for album ID {album.id}")
            success_count += 1
            continue
        
        # Update the embed code
        album.embed_code = embed_code
        db.session.commit()
        success_count += 1
    
    logger.info(f"Updated {success_count} embed codes")
    return success_count

def update_albums_with_apple_music(args):
    """Update albums with data from Apple Music."""
    # Initialize Apple Music client
    try:
        apple_music_client = AppleMusicClient()
        test_result, message = apple_music_client.test_connection()
        if not test_result:
            logger.error(f"Apple Music API connection test failed: {message}")
            return 0
        logger.info(f"Apple Music API connection successful: {message}")
    except Exception as e:
        logger.error(f"Error initializing Apple Music client: {e}")
        return 0

    # Query for a specific album if ID is provided
    if args.id:
        album = db.session.query(Album).filter(Album.id == args.id).first()
        if not album:
            logger.error(f"No album found with ID {args.id}")
            return 0
        albums = [album]
        logger.info(f"Found album: {album.band_name} - {album.album_name} (ID: {album.id})")
    else:
        # Query for albums to update
        query = db.session.query(Album)
        
        if args.missing_only:
            query = query.filter(Album.apple_music_id == None)
        
        # Apply limit if specified
        if args.limit > 0:
            albums = query.limit(args.limit).all()
        else:
            albums = query.all()
        
        logger.info(f"Found {len(albums)} albums to process")
    
    if not albums:
        return 0
    
    success_count = 0
    with progressbar.ProgressBar(max_value=len(albums)) as bar:
        for i, album in enumerate(albums):
            logger.info(f"Processing {album.band_name} - {album.album_name} (ID: {album.id})")
            
            # Skip if album already has Apple Music data and force is not set
            if album.apple_music_id and not args.force:
                logger.info(f"Album ID {album.id} already has Apple Music data. Use --force to update anyway.")
                bar.update(i + 1)
                continue
                
            search_query = f"{album.band_name} {album.album_name}"
            logger.info(f"Searching Apple Music for: {search_query}")
            
            # Search for the album on Apple Music
            search_results = apple_music_client.search_album(album.band_name, album.album_name)
            
            if not search_results:
                logger.warning(f"No results found for {search_query}")
                bar.update(i + 1)
                continue
            
            # Get detailed album information
            album_id_on_apple = search_results['id']
            logger.info(f"Getting detailed information for album ID {album_id_on_apple}")
            
            try:
                apple_album_details = apple_music_client.get_album_details(album_id_on_apple)
                
                if not apple_album_details:
                    logger.warning(f"Could not get detailed information for Apple Music album ID {album_id_on_apple}")
                    bar.update(i + 1)
                    continue
                
                # Log the details we received for debugging
                logger.info(f"Successfully retrieved album details from Apple Music:")
                logger.info(f"  Album: {apple_album_details.get('name')}")
                logger.info(f"  Artist: {apple_album_details.get('artist')}")
                logger.info(f"  Release Date: {apple_album_details.get('release_date')}")
                logger.info(f"  Tracks: {len(apple_album_details.get('tracks', []))}")
                
                # Extract all genres, not just the first one
                genres = []
                if 'genreNames' in apple_album_details:
                    genres = apple_album_details['genreNames']
                elif 'genre' in apple_album_details and apple_album_details['genre']:
                    genres = [apple_album_details['genre']]
                
                # Log the genres for debugging
                if genres:
                    logger.info(f"  Genres: {', '.join(genres)}")
                else:
                    # Try to get genres from the tracks
                    for track in apple_album_details.get('tracks', []):
                        if 'genreNames' in track and track['genreNames']:
                            genres = track['genreNames']
                            logger.info(f"  Genres (from track): {', '.join(genres)}")
                            break
                    if not genres:
                        logger.warning(f"  No genres found for this album")
                
                # Format data for our database
                formatted_data = {
                    'id': album_id_on_apple,
                    'name': apple_album_details.get('name'),
                    'artist': apple_album_details.get('artist'),
                    'artistId': search_results.get('artistId', ''),
                    'url': apple_album_details.get('url', search_results.get('url', '')),
                    'artwork_url': apple_album_details.get('artwork_url', search_results.get('artwork_url', '')),
                    'release_date': apple_album_details.get('release_date'),
                    'copyright': apple_album_details.get('copyright', ''),
                    'recordLabel': apple_album_details.get('recordLabel', ''),
                    'trackCount': len(apple_album_details.get('tracks', [])),
                    'genres': genres,  # Use the complete genres list
                    'tracks': apple_album_details.get('tracks', [])
                }
                
                logger.info(f"Found Apple Music match: {formatted_data['artist']} - {formatted_data['name']} "
                            f"({formatted_data['release_date']})")
                
                # If it's a dry run, just show what we would update
                if args.dry_run:
                    logger.info("DRY RUN: Would update album with Apple Music data")
                    logger.info(f"  Genres to add: {', '.join(formatted_data.get('genres', []))}")
                    success_count += 1
                    bar.update(i + 1)
                    continue
                
                # Update the album in the database
                updated_album = db.update_album_from_apple_music(album.id, formatted_data)
                if updated_album:
                    logger.info(f"Updated album ID {album.id} with Apple Music data")
                    # Verify genres were saved
                    try:
                        # Check if updated_album is a dict or an Album object
                        if isinstance(updated_album, dict):
                            # If it's a dict, check if genres info is in the dict
                            if 'genres' in updated_album:
                                logger.info(f"  Saved genres: {', '.join(updated_album['genres'])}")
                            else:
                                # If not in dict, try getting the album from the database
                                updated_db_album = db.session.query(Album).filter(Album.id == album.id).first()
                                if updated_db_album and updated_db_album.genres:
                                    logger.info(f"  Saved genres: {', '.join([g.name for g in updated_db_album.genres])}")
                                else:
                                    logger.warning(f"  No genres were saved for this album")
                        elif hasattr(updated_album, 'genres') and updated_album.genres:
                            # If it's an object with genres attribute
                            logger.info(f"  Saved genres: {', '.join([g.name for g in updated_album.genres])}")
                        else:
                            logger.warning(f"  Could not verify if genres were saved")
                    except Exception as e:
                        logger.warning(f"  Error checking saved genres: {e}")
                    
                    success_count += 1
                else:
                    logger.warning(f"Failed to update album ID {album.id}")
                
                # Sleep between API calls to avoid rate limits
                if i < len(albums) - 1:  # Don't sleep after the last album
                    time.sleep(args.sleep)
                
            except Exception as e:
                import traceback
                logger.error(f"Error processing album {album.band_name} - {album.album_name}: {e}")
                logger.error(traceback.format_exc())
                
            bar.update(i + 1)
    
    logger.info(f"Processed {len(albums)} albums. Successfully updated {success_count} albums.")
    return success_count

def main():
    """Main function to run the script."""
    args = parse_arguments()
    
    # Create covers directory if it doesn't exist
    covers_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(__file__)), 'covers'))
    os.makedirs(covers_dir, exist_ok=True)
    
    # Report on current album stats
    total_albums = db.session.query(Album).count()
    albums_with_apple_music = db.session.query(Album).filter(Album.apple_music_id != None).count()
    albums_with_artwork = db.session.query(Album).filter(
        (Album.local_art_path != None) & (Album.local_art_path != '')
    ).count()
    
    logger.info(f"Database stats:")
    logger.info(f"  Total albums: {total_albums}")
    logger.info(f"  Albums with Apple Music data: {albums_with_apple_music}/{total_albums} ({albums_with_apple_music/total_albums*100:.1f}%)")
    logger.info(f"  Albums with local artwork: {albums_with_artwork}/{total_albums} ({albums_with_artwork/total_albums*100:.1f}%)")
    
    # Handle artwork-only mode
    if args.artwork_only:
        logger.info("Running in artwork-only mode")
        update_album_artwork(args)
        update_embed_codes(args)
        return
    
    # Update albums with Apple Music data
    update_albums_with_apple_music(args)
    
    # After updating albums, make sure all albums have artwork
    if not args.dry_run:
        logger.info("Checking for albums that need artwork downloaded...")
        update_album_artwork(args)
        logger.info("Checking for albums that need embed codes updated...")
        update_embed_codes(args)
    
    logger.info("All tasks completed successfully!")

if __name__ == "__main__":
    main() 
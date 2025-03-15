#!/usr/bin/env python3
import os
import sys
import argparse
import logging
from datetime import datetime
import time

# Add the src directory to the path so we can import our modules
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from src.db.database import db, Album
from backend.api.apple_music import AppleMusicClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('apple_music_update.log')
    ]
)
logger = logging.getLogger(__name__)

def setup_argparse():
    """Set up argument parsing for the script."""
    parser = argparse.ArgumentParser(description='Update album information using Apple Music API')
    parser.add_argument('--all', action='store_true', help='Update all albums in the database')
    parser.add_argument('--album-id', type=int, help='Update a specific album by ID')
    parser.add_argument('--missing-only', action='store_true', help='Only update albums missing Apple Music data')
    parser.add_argument('--sleep', type=float, default=1.0, help='Sleep time between API calls (default: 1.0 seconds)')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be updated without making changes')
    parser.add_argument('--force', action='store_true', help='Force update even if album already has Apple Music data')
    
    return parser.parse_args()

def update_album_with_apple_music(album_id, apple_music_client, dry_run=False, force=False):
    """Update a single album with data from Apple Music."""
    album = db.session.query(Album).filter(Album.id == album_id).first()
    
    if not album:
        logger.error(f"Album ID {album_id} not found in database")
        return False
    
    # Skip if album already has Apple Music data and force is not set
    if album.apple_music_id and not force:
        logger.info(f"Album ID {album_id} already has Apple Music data. Use --force to update anyway.")
        return False
    
    search_query = f"{album.band_name} {album.album_name}"
    logger.info(f"Searching Apple Music for: {search_query}")
    
    # Search for the album on Apple Music
    search_results = apple_music_client.search_album(search_query)
    
    if not search_results or 'results' not in search_results or 'albums' not in search_results['results']:
        logger.warning(f"No results found for {search_query}")
        return False
    
    album_results = search_results['results']['albums']['data']
    
    if not album_results:
        logger.warning(f"No album results found for {search_query}")
        return False
    
    # Get the first result - in a production app, you might want to implement a smarter matching algorithm
    # or allow user selection from multiple matches
    top_result = album_results[0]
    
    # Get detailed album information
    album_id_on_apple = top_result['id']
    apple_album_details = apple_music_client.get_album_details(album_id_on_apple)
    
    if not apple_album_details or 'data' not in apple_album_details or not apple_album_details['data']:
        logger.warning(f"Could not get detailed information for Apple Music album ID {album_id_on_apple}")
        return False
    
    # Extract album details
    album_data = apple_album_details['data'][0]['attributes']
    
    # Format data for our database
    formatted_data = {
        'id': album_id_on_apple,
        'name': album_data.get('name'),
        'artist': album_data.get('artistName'),
        'artistId': album_data.get('artistId', ''),
        'url': album_data.get('url', ''),
        'artwork_url': album_data.get('artwork', {}).get('url', '').replace('{w}', '1200').replace('{h}', '1200'),
        'release_date': album_data.get('releaseDate'),
        'copyright': album_data.get('copyright', ''),
        'recordLabel': album_data.get('recordLabel', ''),
        'trackCount': album_data.get('trackCount', 0),
        'genres': [genre for genre in album_data.get('genreNames', []) if genre != 'Music'],
    }
    
    # Get track details
    tracks = []
    if 'relationships' in album_data and 'tracks' in album_data['relationships']:
        track_data = album_data['relationships']['tracks']['data']
        for track in track_data:
            track_attrs = track['attributes']
            tracks.append({
                'id': track.get('id'),
                'name': track_attrs.get('name'),
                'track_number': track_attrs.get('trackNumber'),
                'disc_number': track_attrs.get('discNumber', 1),
                'duration': track_attrs.get('durationInMillis'),
                'preview_url': track_attrs.get('previews', [{}])[0].get('url') if track_attrs.get('previews') else None
            })
    
    formatted_data['tracks'] = tracks
    
    # Log what we found
    logger.info(f"Found Apple Music match: {formatted_data['artist']} - {formatted_data['name']} "
                f"({formatted_data['release_date']})")
    logger.info(f"Genres: {', '.join(formatted_data['genres'])}")
    logger.info(f"Tracks: {len(tracks)}")
    
    # If it's a dry run, just show what we would update
    if dry_run:
        logger.info("DRY RUN: Would update album with Apple Music data")
        return True
    
    # Update the album in the database
    db.update_album_from_apple_music(album_id, formatted_data)
    logger.info(f"Updated album ID {album_id} with Apple Music data")
    
    return True

def main():
    """Main function for updating album data with Apple Music."""
    args = setup_argparse()
    
    # Check if the Apple Music client can be initialized
    try:
        apple_music_client = AppleMusicClient()
        test_result = apple_music_client.test_connection()
        if not test_result:
            logger.error("Apple Music API connection test failed")
            return 1
        logger.info("Apple Music API connection successful")
    except Exception as e:
        logger.error(f"Error initializing Apple Music client: {e}")
        return 1
    
    # Process a single album
    if args.album_id:
        logger.info(f"Updating album ID {args.album_id}")
        result = update_album_with_apple_music(
            args.album_id, apple_music_client, args.dry_run, args.force
        )
        return 0 if result else 1
    
    # Process all albums or missing only
    query = db.session.query(Album)
    
    if args.missing_only:
        query = query.filter(Album.apple_music_id == None)
    
    albums = query.all()
    logger.info(f"Found {len(albums)} albums to process")
    
    success_count = 0
    for album in albums:
        logger.info(f"Processing {album.band_name} - {album.album_name} (ID: {album.id})")
        if update_album_with_apple_music(album.id, apple_music_client, args.dry_run, args.force):
            success_count += 1
        
        # Sleep between API calls to avoid rate limits
        if not args.dry_run and album != albums[-1]:  # Don't sleep after the last album
            time.sleep(args.sleep)
    
    logger.info(f"Processed {len(albums)} albums. Successfully updated {success_count} albums.")
    return 0

if __name__ == "__main__":
    sys.exit(main()) 
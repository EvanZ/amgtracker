#!/usr/bin/env python3
import os
import sys
import argparse
import logging
from datetime import datetime
import time
import progressbar

# Add the src directory to the path so we can import our modules
sys.path.append(os.path.join(os.path.dirname(__file__), '../'))

from src.db.database import db, Album, Song, Genre
from backend.api.apple_music import AppleMusicClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('update_albums.log')
    ]
)
logger = logging.getLogger(__name__)

def setup_argparse():
    """Set up argument parsing for the script."""
    parser = argparse.ArgumentParser(description='Update existing albums with Apple Music data')
    parser.add_argument('--all', action='store_true', help='Update all albums in the database')
    parser.add_argument('--missing-only', action='store_true', help='Only update albums missing Apple Music data')
    parser.add_argument('--artwork-only', action='store_true', help='Only download artwork for albums that have an artwork URL but no local path')
    parser.add_argument('--sleep', type=float, default=1.0, help='Sleep time between API calls (default: 1.0 seconds)')
    parser.add_argument('--limit', type=int, default=0, help='Limit the number of albums to process (0 means all)')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be updated without making changes')
    parser.add_argument('--force', action='store_true', help='Force update even if album already has Apple Music data')
    
    return parser.parse_args()

def download_missing_artwork():
    """Download artwork for albums that have an artwork URL but no local path."""
    # Query for albums with an artwork URL but no local path
    albums = db.session.query(Album).filter(
        Album.album_art_url != None,
        (Album.local_art_path == None) | (Album.local_art_path == '')
    ).all()
    
    logger.info(f"Found {len(albums)} albums with missing local artwork")
    
    if not albums:
        return 0
    
    count = 0
    with progressbar.ProgressBar(max_value=len(albums)) as bar:
        for i, album in enumerate(albums):
            logger.info(f"Downloading artwork for {album.band_name} - {album.album_name}")
            local_path = db.save_album_artwork(album.id, album.album_art_url)
            if local_path:
                count += 1
            bar.update(i + 1)
            time.sleep(0.1)  # Small delay to avoid overwhelming the file system
    
    logger.info(f"Downloaded {count} artworks successfully")
    return count

def update_albums_with_apple_music(args):
    """Update albums with data from Apple Music."""
    # Initialize Apple Music client
    try:
        apple_music_client = AppleMusicClient()
        test_result = apple_music_client.test_connection()
        if not test_result:
            logger.error("Apple Music API connection test failed")
            return 0
        logger.info("Apple Music API connection successful")
    except Exception as e:
        logger.error(f"Error initializing Apple Music client: {e}")
        return 0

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
            search_results = apple_music_client.search_album(search_query)
            
            if not search_results or 'results' not in search_results or 'albums' not in search_results['results']:
                logger.warning(f"No results found for {search_query}")
                bar.update(i + 1)
                continue
            
            album_results = search_results['results']['albums']['data']
            
            if not album_results:
                logger.warning(f"No album results found for {search_query}")
                bar.update(i + 1)
                continue
            
            # Get the first result - in a production app, you might want to implement a smarter matching algorithm
            # or allow user selection from multiple matches
            top_result = album_results[0]
            
            # Get detailed album information
            album_id_on_apple = top_result['id']
            apple_album_details = apple_music_client.get_album_details(album_id_on_apple)
            
            if not apple_album_details or 'data' not in apple_album_details or not apple_album_details['data']:
                logger.warning(f"Could not get detailed information for Apple Music album ID {album_id_on_apple}")
                bar.update(i + 1)
                continue
            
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
            
            logger.info(f"Found Apple Music match: {formatted_data['artist']} - {formatted_data['name']} "
                        f"({formatted_data['release_date']})")
            logger.info(f"Genres: {', '.join(formatted_data['genres'])}")
            logger.info(f"Tracks: {len(tracks)}")
            
            # If it's a dry run, just show what we would update
            if args.dry_run:
                logger.info("DRY RUN: Would update album with Apple Music data")
                success_count += 1
                bar.update(i + 1)
                continue
            
            # Update the album in the database
            db.update_album_from_apple_music(album.id, formatted_data)
            logger.info(f"Updated album ID {album.id} with Apple Music data")
            success_count += 1
            
            # Sleep between API calls to avoid rate limits
            if i < len(albums) - 1:  # Don't sleep after the last album
                time.sleep(args.sleep)
            
            bar.update(i + 1)
    
    logger.info(f"Processed {len(albums)} albums. Successfully updated {success_count} albums.")
    return success_count

def update_embed_codes():
    """Update embed codes for albums that have an Apple Music ID but no embed code."""
    # Query for albums with an Apple Music ID but no embed code
    albums = db.session.query(Album).filter(
        Album.apple_music_id != None,
        (Album.embed_code == None) | (Album.embed_code == '')
    ).all()
    
    logger.info(f"Found {len(albums)} albums missing embed codes")
    
    if not albums:
        return 0
    
    count = 0
    with progressbar.ProgressBar(max_value=len(albums)) as bar:
        for i, album in enumerate(albums):
            # Create embed code
            embed_code = f'<iframe allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write" frameborder="0" height="450" style="width:100%;max-width:660px;overflow:hidden;background:transparent;" sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation" src="https://embed.music.apple.com/us/album/{album.apple_music_id}"></iframe>'
            
            # Update album record
            album.embed_code = embed_code
            db.session.commit()
            
            logger.info(f"Updated embed code for {album.band_name} - {album.album_name}")
            count += 1
            bar.update(i + 1)
    
    logger.info(f"Updated {count} embed codes successfully")
    return count

def main():
    """Main function for updating album data."""
    args = setup_argparse()
    
    # Create covers directory if it doesn't exist
    covers_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../covers'))
    os.makedirs(covers_dir, exist_ok=True)
    
    # If artwork-only flag is set, only download missing artwork
    if args.artwork_only:
        logger.info("Downloading missing artwork only")
        return download_missing_artwork() > 0
    
    # Update embed codes for albums with Apple Music IDs
    updated_embed_codes = update_embed_codes()
    
    # Update albums with Apple Music data if requested
    if args.all or args.missing_only or args.force:
        updated_albums = update_albums_with_apple_music(args)
        
        # After updating, download any missing artwork
        updated_artwork = download_missing_artwork()
        
        if updated_albums > 0 or updated_embed_codes > 0 or updated_artwork > 0:
            return 0
        else:
            logger.warning("No albums were updated")
            return 1
    else:
        logger.info("No update actions were specified")
        logger.info("Please use --all, --missing-only, or --artwork-only to specify what to update")
        return 1

if __name__ == "__main__":
    sys.exit(main()) 
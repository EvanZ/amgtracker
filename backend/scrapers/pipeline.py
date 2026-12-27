import sys
import os
import datetime
import logging
import traceback
import json
import asyncio
from urllib.parse import urljoin, urlparse
from datetime import datetime
import requests
import shutil

from backend.api.main import manager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add the parent directory to the path so we can import the database module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

try:
    from src.db.database import db
    from backend.api.apple_music import AppleMusicClient
except ImportError as e:
    logger.error(f"Failed to import database or Apple Music client: {e}")
    sys.exit(1)

# Determine API base URL (honors API_URL, then API_HOST/API_PORT, then defaults)
API_BASE_URL = os.getenv(
    "API_URL",
    f"http://{os.getenv('API_HOST', 'localhost')}:{os.getenv('API_PORT', '8080')}"
).rstrip("/")


class MetalAlbumPipeline:
    """
    Pipeline for processing metal album items.
    
    This pipeline handles:
    1. Checking if albums and reviews already exist
    2. Enriching new albums with Apple Music data
    3. Adding new albums, reviews, and songs to the database
    4. Updating existing albums with new information
    5. Saving album artwork
    """
    
    def __init__(self):
        """Initialize the pipeline with an Apple Music client if enabled."""
        self.enable_apple_music = os.environ.get('ENABLE_APPLE_MUSIC', 'true').lower() == 'true'
        self.apple_music_client = None
        
        # Create an event loop for async operations
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        
        # Stats tracking
        self.stats = {
            'albums_added': 0,
            'reviews_added': 0,
            'start_time': datetime.now()
        }
        
        # Initialize Apple Music client if enabled
        if self.enable_apple_music:
            try:
                self.apple_music_client = AppleMusicClient()
                test_result = self.apple_music_client.test_connection()
                
                # Unpack the result correctly - test_connection returns a tuple of (success, message)
                success, message = test_result
                if success:
                    logger.info("Apple Music API connection successful")
                else:
                    logger.warning(f"Apple Music API connection test failed: {message}, continuing without Apple Music integration")
                    self.enable_apple_music = False
            except Exception as e:
                logger.error(f"Error initializing Apple Music client: {e}")
                self.enable_apple_music = False
    
    def _get_album_art_url(self, item):
        """
        Get the album art URL, using Apple Music as primary source and AMG as fallback.
        
        Args:
            item (MetalAlbumItem): The item containing album information.
            
        Returns:
            str: The album art URL, or None if not available.
        """
        # First priority: Apple Music artwork if available
        if "album" in item and item["album"].get("album_art_url"):
            return item["album"]["album_art_url"]
        
        # Second priority: AMG artwork as fallback
        if "album" in item and item["album"].get("amg_artwork_url"):
            logger.info(f"Using AMG artwork as fallback for {item['album']['band_name']} - {item['album']['album_name']}")
            return item["album"]["amg_artwork_url"]
        
        # No artwork available
        return None

    def process_item(self, item, spider):
        """Process a scraped album item and save it to the database."""
        try:
            logger.info(f"Processing item: {item['album']['band_name']} - {item['album']['album_name']}")
            
            # Check for review duplicates first
            if self._is_duplicate_review(item):
                return item
                
            # Extract album and review data
            album_item = item['album']
            review_item = item['review']
            
            # Check if the album already exists in the database
            existing_album = db.get_album_by_band_and_name(
                album_item['band_name'], 
                album_item['album_name']
            )
            
            if existing_album:
                logger.info(f"Album {album_item['band_name']} - {album_item['album_name']} already exists, adding review only.")
                
                # Add the review to the existing album
                review_data = {
                    "album_id": existing_album["id"],
                    "source": review_item["source"],
                    "author": review_item["author"],
                    "rating": review_item["rating"],
                    "review_text": review_item["review_text"],
                    "review_url": review_item["review_url"],
                    "review_date": review_item["review_date"],
                    "external_review_id": review_item["external_review_id"]
                }
                
                db.add_review(review_data)
                logger.info(f"Added review for existing album {album_item['band_name']} - {album_item['album_name']}")
                
                # Increment review counter
                self.stats['reviews_added'] += 1
                
                return item
            
            # Album doesn't exist, search for it on Apple Music if enabled
            if self.enable_apple_music:
                logger.info(f"Searching for {album_item['band_name']} - {album_item['album_name']} on Apple Music")
                self._enrich_with_apple_music(item)
            
            # Get the appropriate album art URL (Apple Music or AMG fallback)
            album_art_url = self._get_album_art_url(item)
            
            # Create the album entry
            album_data = {
                "band_name": album_item['band_name'],
                "album_name": album_item['album_name'],
                "genre": album_item.get('genre'),
                "release_date": album_item.get('release_date'),
                "apple_music_id": album_item.get('apple_music_id'),
                "apple_music_url": album_item.get('apple_music_url'),
                "album_art_url": album_art_url,  # Use the original URL directly
                "record_label": album_item.get('record_label'),
                "total_runtime": album_item.get('total_runtime'),
                "embed_code": album_item.get('embed_code')
            }
            
            # Add album to database first to get the real album ID
            new_album = db.add_album(album_data)
            
            # Increment album counter when a new album is successfully added
            if new_album:
                self.stats['albums_added'] += 1
                logger.info(f"Album counter incremented to: {self.stats['albums_added']}")
            
            # Download artwork with the correct album ID if URL is available
            local_art_path = None
            if album_art_url and new_album:
                try:
                    # Download the artwork with the real album ID
                    local_art_path = self._download_album_artwork(new_album["id"], album_art_url, album_item['band_name'], album_item['album_name'])
                    if local_art_path:
                        logger.info(f"Downloaded artwork for {album_item['band_name']} - {album_item['album_name']} to {local_art_path}")
                        # Update the album with the local_art_path
                        db.update_album(new_album["id"], {"local_art_path": local_art_path})
                except Exception as e:
                    logger.error(f"Error downloading artwork: {e}")
            
            # Add the review
            review_data = {
                "album_id": new_album["id"],
                "source": review_item["source"],
                "author": review_item["author"],
                "rating": review_item["rating"],
                "review_text": review_item["review_text"],
                "review_url": review_item["review_url"],
                "review_date": review_item["review_date"],
                "external_review_id": review_item["external_review_id"]
            }
            
            db.add_review(review_data)
            
            # Add songs to album if available
            if item.get('songs'):
                for song_item in item['songs']:
                    song_data = {
                        "album_id": new_album["id"],
                        "track_number": song_item["track_number"],
                        "title": song_item["title"],
                        "duration": song_item["duration"]
                    }
                    db.add_song(song_data)
                logger.info(f"Added {len(item['songs'])} songs to album {album_item['band_name']} - {album_item['album_name']}")
            
            self._send_new_album_notification(new_album["id"], album_item['band_name'], album_item['album_name'])
            
            message = f"Processed item for {item['album']['band_name']} - {item['album']['album_name']}"
            logger.info(message)
            

        except Exception as e:
            logger.error(f"Error processing item: {e}")
            logger.exception(e)
            
        return item
    
    def _enrich_with_apple_music(self, item):
        """Enrich the album item with data from Apple Music."""
        try:
            if not self.enable_apple_music or not self.apple_music_client:
                return
                
            band_name = item['album']['band_name']
            album_name = item['album']['album_name']
            
            apple_music_album = self.search_apple_music(band_name, album_name)
            if apple_music_album:
                # Prepare update data with all fields except album_art_url
                update_data = {
                    'apple_music_id': apple_music_album.get('id'),
                    'apple_music_artist_id': apple_music_album.get('artistId'),
                    'apple_music_url': apple_music_album.get('url'),
                    'release_date': datetime.strptime(apple_music_album.get('release_date'), '%Y-%m-%d').date() if apple_music_album.get('release_date') else None,
                    'genre': ', '.join(apple_music_album.get('genres', [])),
                    'copyright': apple_music_album.get('copyright'),
                    'record_label': apple_music_album.get('recordLabel'),
                    'track_count': apple_music_album.get('trackCount'),
                    'total_runtime': apple_music_album.get('total_runtime'),
                    'embed_code': apple_music_album.get('embed_code'),
                    'genres': apple_music_album.get('genres', [])
                }
                
                # Only add album_art_url if it's not None
                if apple_music_album.get('artwork_url'):
                    update_data['album_art_url'] = apple_music_album.get('artwork_url')
                
                # Update album item with Apple Music data
                item['album'].update(update_data)
                
                # Add songs if available
                if 'tracks' in apple_music_album:
                    songs = []
                    for track in apple_music_album['tracks']:
                        song_item = {
                            'album_band_name': band_name,
                            'album_name': album_name,
                            'track_number': track.get('track_number'),
                            'disc_number': track.get('disc_number', 1),
                            'title': track.get('name'),
                            'duration': track.get('duration'),
                            'apple_music_id': track.get('id'),
                            'preview_url': track.get('preview_url')
                        }
                        songs.append(song_item)
                    item['songs'] = songs
                
        except Exception as e:
            logger.error(f"Error enriching with Apple Music: {e}")
            logger.error(traceback.format_exc())
    
    def search_apple_music(self, band_name, album_name):
        """
        Search for an album on Apple Music.
        
        Args:
            band_name (str): The name of the band
            album_name (str): The name of the album
            
        Returns:
            dict: Formatted album data from Apple Music, or None if not found
        """
        if not self.enable_apple_music or not self.apple_music_client:
            return None
        
        try:
            search_query = f"{band_name} {album_name}"
            logger.info(f"Searching Apple Music for: {search_query}")
            
            # Search for the album on Apple Music
            search_results = self.apple_music_client.search_album(band_name, album_name)
            
            if not search_results:
                logger.warning(f"No results found for {search_query}")
                return None
            
            # Get detailed album info if available
            if 'id' in search_results:
                detailed_album = self.apple_music_client.get_album_details(search_results['id'])
                if detailed_album:
                    search_results = detailed_album
            
            # Format data for our database
            # Calculate total runtime from tracks if available
            total_runtime = 0
            if 'tracks' in search_results:
                for track in search_results['tracks']:
                    if 'duration' in track and track['duration']:
                        total_runtime += track['duration']
            
            # Generate embed code
            embed_code = None
            if 'id' in search_results:
                embed_code = f'<iframe allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write" frameborder="0" height="450" style="width:100%;max-width:660px;overflow:hidden;background:transparent;" sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation" src="https://embed.music.apple.com/us/album/{search_results["id"]}?app=music&amp;showPlaylistButton=true"></iframe>'
            
            # Extract artist ID if available
            artist_id = None
            if 'relationships' in search_results and 'artists' in search_results['relationships']:
                artists_data = search_results['relationships']['artists']['data']
                if artists_data and len(artists_data) > 0:
                    artist_id = artists_data[0]['id']
            
            formatted_data = {
                'id': search_results.get('id'),
                'name': search_results.get('name'),
                'artist': search_results.get('artist'),
                'artistId': artist_id,
                'url': search_results.get('url'),
                'artwork_url': search_results.get('artwork_url'),
                'release_date': search_results.get('release_date'),
                'genres': search_results.get('genreNames', []),
                'copyright': search_results.get('copyright'),
                'recordLabel': search_results.get('recordLabel'),
                'trackCount': search_results.get('trackCount'),
                'total_runtime': total_runtime,
                'embed_code': embed_code,
                'tracks': search_results.get('tracks', [])
            }
            
            logger.info(f"Found Apple Music match: {formatted_data.get('artist', 'Unknown')} - {formatted_data.get('name', 'Unknown')} "
                       f"({formatted_data.get('release_date', 'Unknown')})")
            
            # Log more details for debugging
            logger.info(f"Album ID: {formatted_data.get('id')}")
            logger.info(f"Artist ID: {formatted_data.get('artistId')}")
            logger.info(f"Genres: {', '.join(formatted_data.get('genres', []))}")
            logger.info(f"Total runtime: {formatted_data.get('total_runtime')} ms")
            logger.info(f"Record label: {formatted_data.get('recordLabel')}")
            
            if 'tracks' in formatted_data:
                logger.info(f"Tracks: {len(formatted_data['tracks'])}")
            
            return formatted_data
            
        except Exception as e:
            logger.error(f"Error searching Apple Music: {e}")
            return None
    
    def _is_duplicate_review(self, item):
        """Check if a review already exists in the database."""
        try:
            if 'review' in item and 'external_review_id' in item['review'] and 'source' in item['review']:
                external_id = item['review']['external_review_id']
                source = item['review']['source']
                
                # Check for existing review
                existing_review = db.get_review_by_external_id(source, external_id)
                if existing_review:
                    logger.info(f"Review already exists in database (ID: {existing_review.id})")
                    return True
            return False
        except Exception as e:
            logger.error(f"Error checking for duplicate review: {e}")
            return False
    
    def _process_album(self, item):
        """Process album data and add to database if it doesn't exist."""
        try:
            album_data = item['album']
            
            # Check if album already exists
            band_name = album_data['band_name']
            album_name = album_data['album_name']
            
            existing_album = db.get_album_by_band_and_name(band_name, album_name)
            
            if existing_album:
                # Album exists, update if needed
                album_id = existing_album['id']
                logger.info(f"Using existing album: {band_name} - {album_name} (ID: {album_id})")
                
                # Only update if we have additional data
                if 'apple_music_id' in album_data or 'genre' in album_data:
                    # Create update data dict with only fields that need updating
                    update_data = {}
                    for key, value in album_data.items():
                        if key in existing_album and existing_album[key] != value and value is not None:
                            update_data[key] = value
                            
                    if update_data:
                        db.update_album(album_id, update_data)
                        logger.info(f"Updated album ID {album_id} with data: {update_data}")
                
                return album_id
            else:
                # Add new album
                album_dict = dict(album_data)
                
                # Extract genres from album data for proper handling
                genres = None
                if 'genres' in album_dict:
                    genres = album_dict.pop('genres')
                
                # Add the album
                album = db.add_album(album_dict)
                album_id = album['id']
                logger.info(f"Added new album: {band_name} - {album_name} (ID: {album_id})")
                
                # If we have genres, update the album with them
                if genres:
                    db.update_album(album_id, {'genres': genres})
                
                return album_id
                
        except Exception as e:
            logger.error(f"Error processing album: {e}")
            logger.error(traceback.format_exc())
            return None
    
    def _process_review(self, item, album_id):
        """Process review data and add to database."""
        try:
            if 'review' in item and album_id:
                review_data = dict(item['review'])
                
                # Add album_id to review data
                review_data['album_id'] = album_id
                
                # Remove band_name and album_name as they're not needed in review table
                if 'band_name' in review_data:
                    del review_data['band_name']
                if 'album_name' in review_data:
                    del review_data['album_name']
                
                # Add the review
                db.add_review(review_data)
                logger.info(f"Added review for album ID {album_id} from {review_data.get('source', 'unknown')}")
                
        except Exception as e:
            logger.error(f"Error processing review: {e}")
            logger.error(traceback.format_exc())
    
    def _process_songs(self, item, album_id):
        """Process song data and add to database."""
        try:
            if 'songs' in item and album_id:
                for song_item in item['songs']:
                    song_data = dict(song_item)
                    
                    # Add album_id
                    song_data['album_id'] = album_id
                    
                    # Remove album references as they're not needed
                    if 'album_band_name' in song_data:
                        del song_data['album_band_name']
                    if 'album_name' in song_data:
                        del song_data['album_name']
                    
                    # Check if song already exists
                    track_number = song_data.get('track_number')
                    if track_number:
                        existing_song = db.get_song_by_album_and_track(album_id, track_number)
                        if not existing_song:
                            db.add_song(song_data)
                            logger.debug(f"Added song: {song_data.get('title')} to album ID {album_id}")
                
                logger.info(f"Processed {len(item['songs'])} songs for album ID {album_id}")
                
        except Exception as e:
            logger.error(f"Error processing songs: {e}")
            logger.error(traceback.format_exc())
    
    def _save_artwork(self, item, album_id):
        """Save album artwork if available."""
        try:
            if 'album' in item and 'album_art_url' in item['album'] and item['album']['album_art_url'] and album_id:
                artwork_url = item['album']['album_art_url']
                db.save_album_artwork(album_id, artwork_url)
                logger.info(f"Saved artwork for album ID {album_id}")
                
        except Exception as e:
            logger.error(f"Error saving artwork: {e}")
            logger.error(traceback.format_exc())
    
    def _send_new_album_notification(self, album_id, band_name, album_name):
        """Send a notification about a new album using the HTTP API endpoint."""
        try:
            # Check if the album has a high rating (>=4.0) review
            high_rating = None
            try:
                # Get the album details which include reviews
                album_details = db.get_album_details(album_id)
                if album_details and 'reviews' in album_details:
                    # Find the highest rated review
                    reviews = album_details['reviews']
                    if reviews:
                        # Get reviews with ratings
                        rated_reviews = [r for r in reviews if r.get('rating') is not None]
                        if rated_reviews:
                            # Get the highest rating
                            highest_review = max(rated_reviews, key=lambda r: r.get('rating', 0))
                            if highest_review and highest_review.get('rating', 0) >= 4.0:
                                high_rating = highest_review.get('rating')
                                logger.info(f"Album has high rating: {high_rating}")
            except Exception as e:
                logger.error(f"Error checking for high rating: {e}")
                logger.error(traceback.format_exc())
            
            # Use the HTTP endpoint instead of direct WebSocket access
            api_url = f"{API_BASE_URL}/notifications/send"
            payload = {
                "type": "new_album",
                "album_id": album_id,
                "band_name": band_name,
                "album_name": album_name,
                "timestamp": datetime.now().isoformat(),
                "has_high_rating": high_rating is not None,
                "rating": high_rating
            }
            
            # Make a POST request to the API endpoint
            response = requests.post(
                api_url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                logger.info(f"Successfully sent notification for new album: {band_name} - {album_name}")
                if high_rating:
                    logger.info(f"Album has high rating: {high_rating}")
            else:
                logger.warning(f"Failed to send notification. Status code: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            logger.error(f"Error sending notification: {e}")
            logger.error(traceback.format_exc())
            
    def _send_scraping_finished_notification(self, spider_name, stats=None):
        """Send a notification that scraping has finished."""
        try:
            # Use the HTTP endpoint for notifications
            api_url = f"{API_BASE_URL}/notifications/send"
            
            # Calculate duration
            duration_seconds = 0
            if self.stats.get('start_time'):
                end_time = datetime.now()
                duration = end_time - self.stats.get('start_time')
                duration_seconds = int(duration.total_seconds())
            
            # Use class stats if none provided
            if not stats:
                stats = {
                    "albums_added": self.stats.get('albums_added', 0),
                    "reviews_added": self.stats.get('reviews_added', 0),
                    "duration_seconds": duration_seconds
                }
            
            # Create payload
            payload = {
                "type": "scraping_finished",
                "spider_name": spider_name,
                "stats": stats,
                "timestamp": datetime.now().isoformat()
            }
            
            # Make a POST request to the API endpoint
            response = requests.post(
                api_url,
                json=payload,
                headers={"Content-Type": "application/json"}
            )
            
            if response.status_code == 200:
                logger.info(f"Successfully sent scraping finished notification for {spider_name} with stats: {stats}")
            else:
                logger.warning(f"Failed to send scraping finished notification. Status code: {response.status_code}, Response: {response.text}")
                
        except Exception as e:
            logger.error(f"Error sending scraping finished notification: {e}")
            logger.error(traceback.format_exc())
            
    def close_spider(self, spider):
        """Close the database connection and event loop when the spider finishes."""
        logger.info(f"Spider {spider.name} finished")
        
        # Send notification that scraping has finished
        self._send_scraping_finished_notification(spider.name)
        
        # Close the event loop
        if self.loop and self.loop.is_running():
            self.loop.stop()
        if self.loop and not self.loop.is_closed():
            self.loop.close()

    def _download_album_artwork(self, album_id, artwork_url, band_name, album_name):
        """
        Download album artwork from the given URL and return the local path.
        
        Args:
            album_id (int): Album ID to use in the filename
            artwork_url (str): URL to download artwork from
            band_name (str): Band name for the filename
            album_name (str): Album name for the filename
            
        Returns:
            str: Local path to the saved artwork, or None if download failed
        """
        if not artwork_url:
            logger.warning(f"No artwork URL provided for {band_name} - {album_name}")
            return None
        
        try:
            # Create covers directory if it doesn't exist
            covers_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../covers'))
            os.makedirs(covers_dir, exist_ok=True)
            
            # Generate filename based on artist, album name, and ID
            safe_artist = "".join(c for c in band_name if c.isalnum() or c == ' ').strip().replace(' ', '_')
            safe_album = "".join(c for c in album_name if c.isalnum() or c == ' ').strip().replace(' ', '_')
            
            filename = f"{safe_artist}_{safe_album}_{album_id}.jpg"
            filepath = os.path.join(covers_dir, filename)
            
            # Download the image
            response = requests.get(artwork_url, stream=True)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                response.raw.decode_content = True
                shutil.copyfileobj(response.raw, f)
            
            # Return the relative path to be stored in the database
            relative_path = os.path.join('covers', filename)
            logger.info(f"Downloaded artwork to {filepath}")
            return relative_path
            
        except Exception as e:
            logger.error(f"Error downloading artwork for {band_name} - {album_name}: {e}")
            logger.error(traceback.format_exc())
            return None

import sys
import os
import datetime
import logging
import psycopg2
import psycopg2.extras
import traceback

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
except ImportError as e:
    logger.error(f"Failed to import database: {e}")
    sys.exit(1)

class MetalAlbumPipeline:
    def process_item(self, item, spider):
        """Process a scraped album item and save it to the database."""
        try:
            # Prepare album data
            album_data = {
                'band_name': item['band_name'],
                'album_name': item['album_name'],
                'genre': item.get('genre'),
                'album_art_url': item.get('album_art_url')
            }

            try:
                # First check if the album already exists
                existing_album = self.get_existing_album(item['band_name'], item['album_name'])
                
                if existing_album:
                    # Use the existing album
                    album_id = existing_album['id']
                    logger.info(f"Using existing album: {item['band_name']} - {item['album_name']} (ID: {album_id})")
                    
                    # Update the album data if needed (e.g., genre, album art)
                    self.update_album_if_needed(album_id, album_data, existing_album)
                else:
                    # Insert new album
                    album = db.add_album(album_data)
                    album_id = album['id']
                    logger.info(f"Added new album: {item['band_name']} - {item['album_name']} (ID: {album_id})")
                
                # Check if this item contains review data
                if item.get('source'):
                    # Check if review already exists
                    existing_review = self.get_existing_review(album_id, item['source'], item.get('external_review_id'))
                    
                    review_data = {
                        'album_id': album_id,
                        'source': item['source'],
                        'author': item.get('author'),
                        'rating': item.get('rating'),
                        'review_text': item.get('review_text'),
                        'review_date': item.get('publication_date'),
                        'review_url': item.get('url'),
                        'external_review_id': item.get('external_review_id')
                    }
                    
                    # Log the review data for debugging
                    logger.debug(f"Review data: {review_data}")
                    
                    if existing_review:
                        # Update existing review
                        self.update_review(existing_review['id'], review_data)
                        logger.info(f"Updated existing review from {item['source']} for {item['band_name']} - {item['album_name']}")
                    else:
                        # Add new review
                        try:
                            db.add_review(review_data)
                            logger.info(f"Added new review from {item['source']} for {item['band_name']} - {item['album_name']}")
                        except Exception as e:
                            logger.error(f"Error adding review: {e}")
                            logger.error(traceback.format_exc())
                else:
                    logger.warning("No review data found in item")
                
                # If the item contains songs, add them to the database
                if item.get('songs'):
                    for song_data in item.get('songs', []):
                        song_data['album_id'] = album_id
                        try:
                            # Check if song already exists
                            existing_song = self.get_existing_song(album_id, song_data['track_number'])
                            if not existing_song:
                                db.add_song(song_data)
                                logger.debug(f"Added song: {song_data.get('title')}")
                        except Exception as e:
                            logger.error(f"Error adding song: {e}")
                
            except Exception as e:
                logger.error(f"Error processing album/review: {e}")
                logger.error(traceback.format_exc())
                
        except Exception as e:
            logger.error(f"Error processing item: {e}")
            logger.error(traceback.format_exc())
        
        return item

    def get_existing_album(self, band_name, album_name):
        """Check if an album already exists in the database."""
        try:
            conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
            cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
            cursor.execute("""
                SELECT id, band_name, album_name, genre, album_art_url
                FROM albums
                WHERE band_name = %s AND album_name = %s
            """, (band_name, album_name))
            album = cursor.fetchone()
            cursor.close()
            conn.close()
            return album
        except Exception as e:
            logger.error(f"Error checking for existing album: {e}")
            return None
            
    def update_album_if_needed(self, album_id, new_data, existing_data):
        """Update album data if the new data has values that the existing data doesn't."""
        try:
            # Check if there are any differences that need to be updated
            updates = {}
            if new_data.get('genre') and new_data['genre'] != existing_data['genre']:
                updates['genre'] = new_data['genre']
                
            if new_data.get('album_art_url') and (not existing_data['album_art_url'] or 
                                                existing_data['album_art_url'] != new_data['album_art_url']):
                updates['album_art_url'] = new_data['album_art_url']
                
            if updates:
                conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
                cursor = conn.cursor()
                
                # Build the SQL update statement dynamically
                sql = "UPDATE albums SET "
                sql += ", ".join([f"{key} = %s" for key in updates])
                sql += " WHERE id = %s"
                
                # Build the values tuple
                values = list(updates.values())
                values.append(album_id)
                
                cursor.execute(sql, tuple(values))
                conn.commit()
                cursor.close()
                conn.close()
                logger.info(f"Updated album ID {album_id} with new data: {updates}")
        except Exception as e:
            logger.error(f"Error updating album: {e}")
            
    def get_existing_review(self, album_id, source, external_review_id=None):
        """Check if a review already exists in the database."""
        try:
            conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
            cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
            
            if external_review_id:
                cursor.execute("""
                    SELECT id, album_id, source, author, rating, review_text, review_date, review_url, external_review_id
                    FROM reviews
                    WHERE album_id = %s AND source = %s AND external_review_id = %s
                """, (album_id, source, external_review_id))
            else:
                cursor.execute("""
                    SELECT id, album_id, source, author, rating, review_text, review_date, review_url, external_review_id
                    FROM reviews
                    WHERE album_id = %s AND source = %s
                """, (album_id, source))
                
            review = cursor.fetchone()
            cursor.close()
            conn.close()
            return review
        except Exception as e:
            logger.error(f"Error checking for existing review: {e}")
            return None
            
    def update_review(self, review_id, new_data):
        """Update an existing review with new data."""
        try:
            conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
            cursor = conn.cursor()
            
            # Remove album_id from update data (we don't want to change the album association)
            if 'album_id' in new_data:
                del new_data['album_id']
                
            # Build the SQL update statement dynamically
            sql = "UPDATE reviews SET "
            sql += ", ".join([f"{key} = %s" for key in new_data if new_data[key] is not None])
            sql += ", updated_at = NOW() WHERE id = %s"
            
            # Build the values tuple (only include non-None values)
            values = [new_data[key] for key in new_data if new_data[key] is not None]
            values.append(review_id)
            
            cursor.execute(sql, tuple(values))
            conn.commit()
            cursor.close()
            conn.close()
            logger.info(f"Updated review ID {review_id}")
        except Exception as e:
            logger.error(f"Error updating review: {e}")
            
    def get_existing_song(self, album_id, track_number):
        """Check if a song already exists in the database."""
        try:
            conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
            cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
            cursor.execute("""
                SELECT id, album_id, track_number, title
                FROM songs
                WHERE album_id = %s AND track_number = %s
            """, (album_id, track_number))
            song = cursor.fetchone()
            cursor.close()
            conn.close()
            return song
        except Exception as e:
            logger.error(f"Error checking for existing song: {e}")
            return None

    def close_spider(self, spider):
        """Close the database connection when the spider finishes."""
        logger.info(f"Spider {spider.name} finished")

#!/usr/bin/env python3
import os
import sys
import json
import logging
import datetime
from pathlib import Path

# Add the current directory to the path to be able to import modules
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

# Configure logging
logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Find the most recent test data file
def find_latest_test_data():
    test_output_dir = Path("test_output")
    if not test_output_dir.exists():
        logger.error(f"Test output directory not found: {test_output_dir}")
        return None
        
    json_files = list(test_output_dir.glob("angrymetalguy_final_test_*.json"))
    if not json_files:
        logger.error("No test JSON files found")
        return None
        
    # Sort by modification time (most recent first)
    latest_file = max(json_files, key=lambda f: f.stat().st_mtime)
    logger.info(f"Found latest test data file: {latest_file}")
    return latest_file

def populate_database():
    """Populate the database with test data from Angry Metal Guy reviews."""
    logger.info("Starting database population with test review data...")
    
    # Find the latest test data file
    latest_file = find_latest_test_data()
    if not latest_file:
        return
    
    # Load the test data
    try:
        with open(latest_file, 'r', encoding='utf-8') as f:
            test_data = json.load(f)
        logger.info(f"Loaded {len(test_data)} reviews from test data file")
    except Exception as e:
        logger.error(f"Error loading test data file: {e}")
        return
    
    # Import the database module
    try:
        from src.db.database import db
        logger.info("Connected to database")
    except Exception as e:
        logger.error(f"Error connecting to database: {e}")
        return
    
    # Process each album
    for album_data in test_data:
        try:
            # Extract album details
            band_name = album_data.get('band_name')
            album_name = album_data.get('album_name')
            
            if not band_name or not album_name:
                logger.warning(f"Skipping album with missing band or album name: {album_data}")
                continue
                
            logger.info(f"Processing album: {band_name} - {album_name}")
            
            # Convert release_date string to date object if needed
            release_date = album_data.get('release_date')
            if release_date and isinstance(release_date, str):
                try:
                    release_date = datetime.date.fromisoformat(release_date)
                except ValueError:
                    logger.warning(f"Invalid release date format: {release_date}, setting to None")
                    release_date = None
            
            # Prepare album data dict
            album_dict = {
                'band_name': band_name,
                'album_name': album_name,
                'release_date': release_date,
                'genre': album_data.get('genre'),
                'album_art_url': album_data.get('album_art_url'),
                'apple_music_url': album_data.get('apple_music_url')
            }
            
            # Add album to database
            try:
                album_result = db.add_album(album_dict)
                album_id = album_result.get('id')
                logger.info(f"Album added with ID: {album_id}")
            except Exception as e:
                logger.error(f"Failed to add album: {e}")
                continue
            
            if not album_id:
                logger.warning(f"Failed to add album: {band_name} - {album_name}")
                continue
            
            # Process reviews for this album
            reviews = album_data.get('reviews', [])
            for review in reviews:
                try:
                    # Extract review details
                    source = review.get('source', 'Angry Metal Guy')
                    author = review.get('author')
                    rating = review.get('rating')
                    review_text = review.get('review_text')
                    review_url = review.get('review_url')
                    
                    # Convert review_date string to date object if needed
                    review_date = review.get('review_date')
                    if review_date and isinstance(review_date, str):
                        try:
                            review_date = datetime.date.fromisoformat(review_date)
                        except ValueError:
                            logger.warning(f"Invalid review date format: {review_date}, setting to None")
                            review_date = None
                    
                    # Add review to database
                    review_dict = {
                        'album_id': album_id,
                        'source': source,
                        'author': author,
                        'rating': rating,
                        'review_text': review_text,
                        'review_url': review_url,
                        'review_date': review_date
                    }
                    
                    try:
                        review_result = db.add_review(review_dict)
                        review_id = review_result.get('id')
                        logger.info(f"Added review by {author} with ID: {review_id}")
                    except Exception as e:
                        logger.error(f"Failed to add review: {e}")
                        continue
                    
                except Exception as e:
                    logger.error(f"Error processing review: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error processing album {album_data.get('band_name')}: {e}")
            continue
    
    logger.info("Database population completed successfully!")

if __name__ == "__main__":
    try:
        populate_database()
    except Exception as e:
        logger.error(f"Database population failed with error: {e}")
        sys.exit(1) 
#!/usr/bin/env python

import os
import sys
import logging
import datetime
import json
from pathlib import Path
import tempfile
import time
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# Add the project root to the Python path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

# Import the spider and database modules
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
from src.db.database import db

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

def scrape_angry_metal_guy_2025():
    """
    Run the Angry Metal Guy spider to scrape reviews from 2025 and save to a temporary file
    """
    logger.info("Starting Angry Metal Guy spider for 2025 reviews...")
    
    # Create a temporary directory to store the output
    temp_dir = tempfile.mkdtemp()
    output_file = os.path.join(temp_dir, "angrymetalguy_2025.json")
    
    # Configure the spider settings
    settings = {
        'FEED_FORMAT': 'json',
        'FEED_URI': f'file://{output_file}',
        'LOG_LEVEL': 'INFO',
        # Add other settings as needed
    }
    
    # Run the spider
    process = CrawlerProcess(settings)
    
    # Configure the spider to only scrape 2025 reviews - this is handled by the spider's start_urls
    # which already target the site's page for the current year
    process.crawl(AngryMetalGuySpider)
    process.start()  # This will block until the crawling is finished
    
    logger.info(f"Spider completed. Output saved to {output_file}")
    return output_file

def populate_database(data_file):
    """
    Populate the database with data from the scraped reviews
    """
    logger.info(f"Starting database population with data from {data_file}")
    
    try:
        # Load the crawled data
        with open(data_file, 'r') as f:
            reviews_data = json.load(f)
        
        logger.info(f"Loaded {len(reviews_data)} reviews from scraped data")
        
        # Connect to the database
        logger.info("Connecting to database...")
        if db:
            logger.info("Connected to database")
        else:
            logger.error("Failed to connect to database")
            return False
        
        # Process each album and its reviews
        albums_added = 0
        reviews_added = 0
        
        for review_data in reviews_data:
            # Fix for the data structure issue - handle both formats
            band_name = review_data.get('band') or review_data.get('band_name')
            album_name = review_data.get('album') or review_data.get('album_name')
            
            if not band_name or not album_name:
                logger.warning(f"Missing band or album name in review data")
                continue
            
            logger.info(f"Processing album: {band_name} - {album_name}")
            
            # Convert release_date string to date object if needed
            release_date = review_data.get('release_date')
            if release_date and isinstance(release_date, str):
                try:
                    release_date = datetime.date.fromisoformat(release_date)
                except ValueError:
                    logger.warning(f"Invalid release date format: {release_date}, setting to None")
                    release_date = None
            
            # Extract genre - it might be in odd format or position
            genre = review_data.get('genre')
            if genre and isinstance(genre, str) and len(genre) > 50:
                # If genre is too long, it's probably not a real genre
                genre = None
                logger.warning(f"Invalid genre data for {band_name} - {album_name}, setting to None")
            
            # Prepare album data dict
            album_dict = {
                'band_name': band_name,
                'album_name': album_name,
                'release_date': release_date,
                'genre': genre,
                'album_art_url': review_data.get('album_art_url', None),
                'apple_music_url': review_data.get('apple_music_url', None)
            }
            
            # Add album to database
            try:
                album_result = db.add_album(album_dict)
                album_id = album_result.get('id')
                logger.info(f"Album added with ID: {album_id}")
                albums_added += 1
            except Exception as e:
                logger.error(f"Failed to add album: {e}")
                continue
            
            if not album_id:
                logger.warning(f"Failed to add album: {band_name} - {album_name}")
                continue
            
            # Process reviews for this album - could be in different formats
            reviews_list = []
            if 'reviews' in review_data and isinstance(review_data['reviews'], list):
                reviews_list = review_data['reviews']
            else:
                # If reviews are not in a list, treat the current data as a single review
                reviews_list = [review_data]
            
            for review in reviews_list:
                try:
                    # Extract author from the review
                    author = review.get('author')
                    if not author and 'reviews' in review_data:
                        # Try to extract author from the main review data
                        author = review_data.get('author')
                    
                    # Convert review_date string to date object if needed
                    review_date = review.get('review_date') or review.get('date')
                    if review_date and isinstance(review_date, str):
                        try:
                            review_date = datetime.date.fromisoformat(review_date)
                        except ValueError:
                            logger.warning(f"Invalid review date format: {review_date}, setting to None")
                            review_date = None
                    
                    # Get review source
                    source = review.get('source', 'Angry Metal Guy')
                    
                    # Get rating and text
                    rating = review.get('rating')
                    review_text = review.get('review_text', '')
                    review_url = review.get('review_url', '')
                    
                    # Prepare review data dict
                    review_dict = {
                        'album_id': album_id,
                        'source': source,
                        'author': author if author else 'Unknown',
                        'rating': rating,
                        'review_text': review_text,
                        'review_url': review_url,
                        'review_date': review_date
                    }
                    
                    # Add review to database
                    try:
                        review_result = db.add_review(review_dict)
                        review_id = review_result.get('id')
                        logger.info(f"Added review by {review_dict['author']} with ID: {review_id}")
                        reviews_added += 1
                    except Exception as e:
                        logger.error(f"Failed to add review: {e}")
                        continue
                    
                except Exception as e:
                    logger.error(f"Error processing review: {e}")
                    continue
        
        logger.info(f"Database population completed. Added {albums_added} albums and {reviews_added} reviews.")
        return True
        
    except Exception as e:
        logger.error(f"Error populating database: {e}")
        return False

def main():
    """
    Main function to scrape reviews and populate the database
    """
    try:
        # Step 1: Scrape reviews from Angry Metal Guy
        data_file = scrape_angry_metal_guy_2025()
        
        # Step 2: Populate database with scraped data
        if os.path.exists(data_file):
            success = populate_database(data_file)
            if success:
                logger.info("Successfully scraped and populated database with Angry Metal Guy 2025 reviews")
            else:
                logger.error("Failed to populate database")
        else:
            logger.error(f"Scraped data file not found: {data_file}")
            
    except Exception as e:
        logger.error(f"Error in main process: {e}")
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 
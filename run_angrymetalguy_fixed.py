#!/usr/bin/env python3

import os
import sys
import logging
import datetime
import psycopg2
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)

# Database connection
DB_URL = "postgresql://localhost/metal_albums_db"

def clean_up_reviews():
    """
    Delete existing Angry Metal Guy reviews from the database.
    """
    logger.info("Cleaning up Angry Metal Guy reviews...")
    
    try:
        conn = psycopg2.connect(DB_URL)
        cur = conn.cursor()
        
        # Get all Angry Metal Guy reviews
        cur.execute("SELECT id, album_id FROM reviews WHERE source = %s", ("Angry Metal Guy",))
        reviews = cur.fetchall()
        
        if not reviews:
            logger.info("No Angry Metal Guy reviews found to clean up.")
            return
            
        logger.info(f"Found {len(reviews)} Angry Metal Guy reviews")
        
        # Delete all reviews
        cur.execute("DELETE FROM reviews WHERE source = %s", ("Angry Metal Guy",))
        logger.info(f"Deleted {len(reviews)} reviews")
        
        # Get album IDs to check which ones can be deleted
        album_ids = [r[1] for r in reviews]
        
        # For each album, check if it has any other reviews
        for album_id in album_ids:
            cur.execute("SELECT COUNT(*) FROM reviews WHERE album_id = %s", (album_id,))
            review_count = cur.fetchone()[0]
            
            if review_count == 0:
                # No more reviews for this album, delete it
                cur.execute("SELECT band_name, album_name FROM albums WHERE id = %s", (album_id,))
                album_info = cur.fetchone()
                if album_info:
                    band_name, album_name = album_info
                    logger.info(f"Deleting album with no remaining reviews: {band_name} - {album_name} (ID: {album_id})")
                    cur.execute("DELETE FROM albums WHERE id = %s", (album_id,))
        
        conn.commit()
        logger.info("Angry Metal Guy cleanup completed successfully.")
        
    except Exception as e:
        logger.error(f"Error cleaning up reviews: {e}")
        if 'conn' in locals():
            conn.rollback()
    finally:
        if 'cur' in locals():
            cur.close()
        if 'conn' in locals():
            conn.close()

def run_spider():
    """
    Run the Angry Metal Guy spider with proper settings.
    """
    logger.info("Starting Angry Metal Guy spider...")
    
    # Set environment variable to limit pages
    os.environ['SCRAPY_LIMIT_PAGES'] = '3'  # Limit to 3 pages for testing
    
    # Configure Scrapy settings
    settings = {
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'ROBOTSTXT_OBEY': False,
        'LOG_LEVEL': 'INFO',
        'DATABASE_URL': DB_URL,
        
        # Configure item pipelines to save data to the database
        'ITEM_PIPELINES': {
            'backend.scrapers.pipelines.MetalAlbumsPipeline': 300,
        },
        
        # Other settings
        'DOWNLOAD_DELAY': 1.0,
        'CONCURRENT_REQUESTS': 8,
        'COOKIES_ENABLED': False,
    }
    
    # Configure and run the spider
    process = CrawlerProcess(settings)
    process.crawl(AngryMetalGuySpider)
    process.start()
    
    logger.info("Spider completed.")

def main():
    """
    Main function to run the Angry Metal Guy refresh process.
    """
    logger.info("=== Angry Metal Guy Refresh Process ===")
    logger.info("This script will:")
    logger.info("1. Delete all existing Angry Metal Guy reviews")
    logger.info("2. Re-scrape Angry Metal Guy reviews")
    
    # Step 1: Clean up existing reviews
    logger.info("\nStep 1: Deleting existing Angry Metal Guy reviews...")
    clean_up_reviews()
    
    # Step 2: Run the spider
    logger.info("\nStep 2: Starting to scrape Angry Metal Guy reviews...")
    run_spider()
    
    logger.info("\nRefresh process completed!")
    logger.info("You should now be able to see Angry Metal Guy reviews in the website.")

if __name__ == "__main__":
    main() 
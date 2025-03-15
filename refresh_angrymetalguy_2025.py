#!/usr/bin/env python3
import os
import sys
import logging
import datetime
import time
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
import importlib

# Add the current directory to the path to be able to import modules
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

# Import the cleanup function
from cleanup_angrymetalguy import cleanup_angrymetalguy

# Configure logging
logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def run_angry_metal_guy_from_2025():
    """Run the Angry Metal Guy spider to scrape reviews from January 1, 2025.
    
    This script configures the Angry Metal Guy spider to crawl more pages
    and focuses on extracting reviews published from January 1, 2025 onwards.
    """
    logger.info("Starting Angry Metal Guy review scraping process from January 1, 2025...")
    
    # Set up specific environment variables for this run
    # Increase the number of pages to crawl to ensure we get all 2025 reviews
    os.environ['SCRAPY_LIMIT_PAGES'] = '10'  # Crawl more pages
    
    # Load Scrapy settings
    try:
        settings_module = importlib.import_module('backend.scrapers.settings')
        settings = get_project_settings()
        settings.setmodule(settings_module)
        
        # Override certain settings
        settings.update({
            'LOG_LEVEL': 'INFO',
            'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'ROBOTSTXT_OBEY': True,
            'DOWNLOAD_DELAY': 2.0,  # Be respectful with the crawl speed
            'CONCURRENT_REQUESTS': 1,  # Only one request at a time
        })
    except ImportError as e:
        logger.error(f"Failed to import settings: {e}")
        return
    
    # Create Scrapy process
    process = CrawlerProcess(settings)
    
    # Import and add the Angry Metal Guy spider
    try:
        from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
        
        # Custom spider class to filter reviews from January 1, 2025
        class AngryMetalGuyFrom2025Spider(AngryMetalGuySpider):
            name = "angrymetalguy_from_2025"
            
            def parse_review(self, response):
                """Override to filter for reviews from January 1, 2025 onwards."""
                # Extract publication date
                pub_date = None
                pub_date_elem = response.css('time.entry-date::attr(datetime)').get()
                if pub_date_elem:
                    try:
                        pub_date = datetime.datetime.fromisoformat(pub_date_elem.replace('Z', '+00:00')).date()
                    except ValueError:
                        pass
                
                # If we didn't get it from the list page, try the meta tag
                if not pub_date:
                    meta_date = response.css('meta[property="article:published_time"]::attr(content)').get()
                    if meta_date:
                        try:
                            pub_date = datetime.datetime.fromisoformat(meta_date.replace('Z', '+00:00')).date()
                        except ValueError:
                            pass
                
                # Only process reviews from January 1, 2025 onwards
                target_date = datetime.date(2025, 1, 1)
                if pub_date and pub_date >= target_date:
                    logger.info(f"Found review from 2025+: {response.url} (published on {pub_date})")
                    # Call the parent class's parse_review method to extract and process the review
                    yield from super().parse_review(response)
                else:
                    if pub_date:
                        logger.debug(f"Skipping review before 2025-01-01: {response.url} (published on {pub_date})")
                    else:
                        logger.debug(f"Skipping review with unknown date: {response.url}")
        
        # Crawl with the specialized 2025 spider
        process.crawl(AngryMetalGuyFrom2025Spider)
        logger.info("Added Angry Metal Guy spider (from 2025-01-01) to the crawl queue")
    except ImportError as e:
        logger.error(f"Failed to import Angry Metal Guy spider: {e}")
        return
    
    # Start crawling
    logger.info("Starting the crawling process for reviews from 2025-01-01...")
    process.start()
    logger.info("Crawling process completed!")
    logger.info("Metal album reviews from January 1, 2025 have been scraped and saved to the database.")

def main():
    """Run the complete refresh process: cleanup old data and scrape new data."""
    print("=== Angry Metal Guy Refresh Process ===")
    print("This script will:")
    print("1. Delete all existing Angry Metal Guy reviews")
    print("2. Re-scrape Angry Metal Guy reviews from January 1, 2025")
    print("")
    
    # Step 1: Cleanup existing Angry Metal Guy reviews
    print("Step 1: Deleting existing Angry Metal Guy reviews...")
    try:
        cleanup_angrymetalguy()
        print("\nCleanup completed successfully.")
        print("")
    except Exception as e:
        print(f"Error during cleanup: {e}")
        sys.exit(1)
    
    # Add a small delay to ensure database transactions are complete
    time.sleep(2)
    
    # Step 2: Re-scrape Angry Metal Guy reviews from January 1, 2025
    print("Step 2: Starting to scrape Angry Metal Guy reviews from January 1, 2025...")
    try:
        run_angry_metal_guy_from_2025()
        print("\n=== Refresh process completed successfully! ===")
        print("All Angry Metal Guy reviews have been refreshed with data from January 1, 2025 onwards.")
    except Exception as e:
        print(f"Error during scraping: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main() 
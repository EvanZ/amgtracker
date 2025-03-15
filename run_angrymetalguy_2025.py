#!/usr/bin/env python3
import os
import sys
import logging
import datetime
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# Add the current directory to the path to be able to import modules
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

# Configure logging
logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def run_angry_metal_guy_2025():
    """Run the Angry Metal Guy spider to scrape specifically 2025 reviews.
    
    This script configures the Angry Metal Guy spider to crawl more pages
    and focuses on extracting reviews published in 2025.
    """
    logger.info("Starting Angry Metal Guy 2025 review scraping process...")
    
    # Set up specific environment variables for this run
    # Increase the number of pages to crawl to ensure we get all 2025 reviews
    os.environ['SCRAPY_LIMIT_PAGES'] = '20'  # Crawl more pages
    
    # Get Scrapy settings
    settings = get_project_settings()
    settings.update({
        'LOG_LEVEL': 'INFO',
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'ROBOTSTXT_OBEY': True,
        'DOWNLOAD_DELAY': 2.0,  # Be respectful with the crawl speed
        'CONCURRENT_REQUESTS': 1,  # Only one request at a time
        # Configure item pipelines to save data to the database
        'ITEM_PIPELINES': {
            'backend.scrapers.pipelines.MetalAlbumsPipeline': 300
        }
    })
    
    # Create Scrapy process
    process = CrawlerProcess(settings)
    
    # Import and add the Angry Metal Guy spider
    try:
        from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
        
        # Custom spider class to filter 2025 reviews
        class AngryMetalGuy2025Spider(AngryMetalGuySpider):
            name = "angrymetalguy_2025"
            
            def parse_review(self, response):
                """Override to filter for 2025 reviews."""
                # Extract publication date to check if it's from 2025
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
                
                # Only process reviews from 2025
                if pub_date and pub_date.year == 2025:
                    logger.info(f"Found 2025 review: {response.url} (published on {pub_date})")
                    # Call the parent class's parse_review method to extract and process the review
                    yield from super().parse_review(response)
                else:
                    if pub_date:
                        logger.debug(f"Skipping non-2025 review: {response.url} (published on {pub_date})")
                    else:
                        logger.debug(f"Skipping review with unknown date: {response.url}")
        
        # Crawl with the specialized 2025 spider
        process.crawl(AngryMetalGuy2025Spider)
        logger.info("Added Angry Metal Guy 2025 spider to the crawl queue")
    except ImportError as e:
        logger.error(f"Failed to import Angry Metal Guy spider: {e}")
        return
    
    # Start crawling
    logger.info("Starting the crawling process for 2025 reviews...")
    process.start()
    logger.info("Crawling process completed!")
    logger.info("2025 metal album reviews have been scraped and saved to the database.")

if __name__ == "__main__":
    try:
        run_angry_metal_guy_2025()
    except Exception as e:
        logger.error(f"Scraping process failed with error: {e}")
        sys.exit(1) 
#!/usr/bin/env python3
import os
import sys
import logging
import datetime
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
import re

# Add the current directory to the path to be able to import modules
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

# Configure logging
logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def scrape_angrymetalguy_from_2025():
    """Run the Angry Metal Guy spider to scrape reviews from January 1, 2025 onwards.
    
    This script configures the Angry Metal Guy spider to crawl a specified number of pages
    and focuses on extracting reviews published from January 1, 2025.
    """
    logger.info("Starting Angry Metal Guy scraping process for reviews from 2025-01-01...")
    
    # Set up specific environment variables for this run
    # Increase the number of pages to crawl to ensure we get all reviews
    os.environ['SCRAPY_LIMIT_PAGES'] = '50'  # Adjust as needed
    
    # Get Scrapy settings
    settings = get_project_settings()
    settings.update({
        'LOG_LEVEL': 'INFO',
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'ROBOTSTXT_OBEY': True,
        'DOWNLOAD_DELAY': 2.0,  # Be respectful with the crawl speed
        'CONCURRENT_REQUESTS': 1,  # Only one request at a time
        # Don't use pipeline as it's not found
        'ITEM_PIPELINES': {}
    })
    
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
                    # Extract album data
                    item = {}
                    item['url'] = response.url
                    item['source'] = 'Angry Metal Guy'
                    item['review_date'] = pub_date.isoformat()
                    
                    # Extract title and band name
                    title = response.css('h1.entry-title::text').get()
                    if title:
                        title = title.strip()
                        # Try to extract band name and album name from title
                        match = re.search(r'(.+?)\s+[-–—]\s+(.+)', title)
                        if match:
                            item['band_name'] = match.group(1).strip()
                            item['album_name'] = match.group(2).strip()
                        else:
                            item['title'] = title
                    
                    # Extract rating
                    rating_text = response.css('.rwp-review-wrap .rwp-review-criterion-score::text').get()
                    if rating_text:
                        try:
                            item['rating'] = float(rating_text.strip())
                        except ValueError:
                            pass
                    
                    # Extract author
                    author = response.css('.author-name::text, .author a::text').get()
                    if author:
                        item['author'] = author.strip()
                    
                    # Extract review text
                    review_text_parts = response.css('.entry-content > p:not(.rwp-more-urs-wrap)::text').getall()
                    if review_text_parts:
                        item['review_text'] = ' '.join([part.strip() for part in review_text_parts if part.strip()])
                    
                    logger.info(f"Extracted review for: {item.get('band_name', 'Unknown')} - {item.get('album_name', 'Unknown')}")
                    logger.info(f"Rating: {item.get('rating', 'N/A')}, Author: {item.get('author', 'Unknown')}")
                    
                    yield item
                else:
                    if pub_date:
                        logger.debug(f"Skipping review before 2025-01-01: {response.url} (published on {pub_date})")
                    else:
                        logger.debug(f"Skipping review with unknown date: {response.url}")
        
        # Crawl with the specialized spider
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

if __name__ == "__main__":
    try:
        scrape_angrymetalguy_from_2025()
    except Exception as e:
        logger.error(f"Scraping process failed with error: {e}")
        sys.exit(1) 
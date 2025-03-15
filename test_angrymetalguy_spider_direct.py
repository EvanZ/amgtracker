#!/usr/bin/env python
import os
import sys
import json
import logging
import datetime
from pathlib import Path
import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Add the backend directory to the path so we can import the spider
backend_dir = Path(__file__).resolve().parent / 'backend'
sys.path.append(str(backend_dir))
from scrapers.angrymetalguy_spider import AngryMetalGuySpider

class TestSpider(AngryMetalGuySpider):
    """A test version of the AngryMetalGuySpider that only crawls a few pages."""
    name = "test_angrymetalguy"
    max_pages = 1
    
    # Override the start_urls to use specific test URLs
    start_urls = [
        "https://www.angrymetalguy.com/devin-townsend-lightwork-review/",
        "https://www.angrymetalguy.com/warbringer-weapons-of-tomorrow-review/",
        "https://www.angrymetalguy.com/ghost-impera-review/"
    ]
    
    def parse(self, response):
        """Override the parse method to directly call parse_review."""
        return self.parse_review(response)

def main():
    """Run the test spider."""
    logger.info("Starting test of AngryMetalGuySpider")
    
    # Create output directory
    os.makedirs("test_output", exist_ok=True)
    
    # Set up the crawler process
    settings = get_project_settings()
    settings.update({
        'LOG_LEVEL': 'DEBUG',
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'ROBOTSTXT_OBEY': False,
        'DOWNLOAD_DELAY': 1.0,
    })
    
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join("test_output", f"angrymetalguy_spider_test_{timestamp}.json")
    
    process = CrawlerProcess(settings)
    process.crawl(TestSpider)
    
    # Start the crawl
    process.start()  # This will block until the crawl is finished
    
    logger.info(f"Test completed. Check {output_file} for results.")

if __name__ == "__main__":
    main() 
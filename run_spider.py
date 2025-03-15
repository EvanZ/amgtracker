#!/usr/bin/env python3

import os
import sys
import logging
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)

def run_spider():
    """Run the Angry Metal Guy spider directly."""
    logger.info("Starting Angry Metal Guy spider...")
    
    # Set environment variable to limit pages
    os.environ['SCRAPY_LIMIT_PAGES'] = '3'  # Limit to 3 pages for testing
    
    # Configure and run the spider
    process = CrawlerProcess(get_project_settings())
    process.crawl(AngryMetalGuySpider)
    process.start()
    
    logger.info("Spider completed.")

if __name__ == "__main__":
    run_spider() 
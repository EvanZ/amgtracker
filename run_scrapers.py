#!/usr/bin/env python3
import os
import sys
import time
import logging
import importlib
import argparse
import datetime
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# Add the parent directory to the path to be able to import modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Configure logging
logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

def run_spiders(spider=None, debug=False, cutoff_date=None, start_url=None):
    """Run metal album scraping spiders.
    
    Args:
        spider (str, optional): Name of the specific spider to run. If None, run all spiders.
        debug (bool, optional): If True, enable debug logging.
        cutoff_date (str, optional): Cutoff date in YYYY-MM-DD format. Only scrape reviews published on or after this date.
        start_url (str, optional): Specific URL to start crawling from.
    """
    if debug:
        logger.setLevel(logging.DEBUG)
        logging.getLogger().setLevel(logging.DEBUG)
        
    logger.info("Starting metal album scraping process...")
    
    if cutoff_date:
        logger.info(f"Using cutoff date: {cutoff_date}")
        # Convert string date to datetime.date object
        try:
            cutoff_date_obj = datetime.datetime.strptime(cutoff_date, "%Y-%m-%d").date()
            # Set environment variable for spiders to use
            os.environ['SCRAPY_CUTOFF_DATE'] = cutoff_date
            logger.info(f"Cutoff date set to: {cutoff_date_obj.isoformat()}")
        except ValueError as e:
            logger.error(f"Invalid date format: {e}")
            return
    
    # Load Scrapy settings
    try:
        settings_module = importlib.import_module('backend.scrapers.settings')
        settings = get_project_settings()
        settings.setmodule(settings_module)
    except ImportError as e:
        logger.error(f"Failed to import settings: {e}")
        return
    
    # Create Scrapy process
    process = CrawlerProcess(settings)
    
    # Add Metal Injection spider
    if spider is None or spider.lower() == 'metalinjection':
        try:
            from backend.scrapers.metalinjection_spider import MetalInjectionSpider
            process.crawl(MetalInjectionSpider)
            logger.info("Added Metal Injection spider to the crawl queue")
        except ImportError as e:
            logger.error(f"Failed to import Metal Injection spider: {e}")
    
    # Add Metal Storm spider
    if spider is None or spider.lower() == 'metalstorm':
        try:
            from backend.scrapers.metalstorm_spider import MetalStormSpider
            process.crawl(MetalStormSpider)
            logger.info("Added Metal Storm spider to the crawl queue")
        except ImportError as e:
            logger.error(f"Failed to import Metal Storm spider: {e}")
    
    # Add Angry Metal Guy spider
    if spider is None or spider.lower() == 'angrymetalguy':
        try:
            from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
            if start_url:
                logger.info(f"Using start URL: {start_url}")
                process.crawl(AngryMetalGuySpider, start_urls=[start_url])
            else:
                process.crawl(AngryMetalGuySpider)
            logger.info("Added Angry Metal Guy spider to the crawl queue")
        except ImportError as e:
            logger.error(f"Failed to import Angry Metal Guy spider: {e}")
    
    # Start crawling
    logger.info("Starting the crawling process...")
    process.start()
    logger.info("Crawling process completed!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Run metal album scraping spiders')
    parser.add_argument('--spider', type=str, help='Name of the specific spider to run (metalinjection, metalstorm, or angrymetalguy)')
    parser.add_argument('--debug', action='store_true', help='Enable debug logging')
    parser.add_argument('--cutoff-date', type=str, help='Cutoff date in YYYY-MM-DD format. Only scrape reviews published on or after this date.')
    parser.add_argument('--start-url', type=str, help='Specific URL to start crawling from')
    
    args = parser.parse_args()
    
    try:
        run_spiders(spider=args.spider, debug=args.debug, cutoff_date=args.cutoff_date, start_url=args.start_url)
    except Exception as e:
        logger.error(f"Scraping process failed with error: {e}")
        sys.exit(1) 
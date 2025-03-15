#!/usr/bin/env python3
"""
Script to run all metal album scrapers.
"""

import os
import sys
import logging
import datetime
import argparse
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def run_scrapers(cutoff_date=None):
    """Run all scrapers with the specified cutoff date."""
    logger.info(f"Starting scraper with cutoff date: {cutoff_date}")
    
    # Add the project root to the Python path
    project_root = os.path.abspath(os.path.dirname(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    # Add the backend directory to the Python path
    backend_dir = os.path.join(project_root, 'backend')
    if os.path.exists(backend_dir) and backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    
    # Set the PYTHONPATH environment variable
    os.environ['PYTHONPATH'] = os.pathsep.join([project_root, backend_dir])
    
    # Set environment variables for the spiders
    if cutoff_date:
        os.environ['SCRAPY_CUTOFF_DATE'] = cutoff_date
    
    # Set a reasonable default for page limits
    os.environ['SCRAPY_LIMIT_PAGES'] = '10'
    
    # Set up a Scrapy process with our settings
    process = CrawlerProcess(get_project_settings())
    
    # Add all our spiders
    for spider_name in ['angrymetalguy', 'metalinjection', 'metalstorm']:
        try:
            process.crawl(spider_name)
            logger.info(f"Added {spider_name} to the crawler")
        except Exception as e:
            logger.error(f"Error adding {spider_name}: {e}")
    
    # Start the crawl
    logger.info("Starting the crawlers")
    process.start()  # This will block until all spiders are finished
    
    logger.info("All spiders have finished")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run metal album scrapers")
    parser.add_argument("--cutoff-date", help="Cutoff date in YYYY-MM-DD format")
    args = parser.parse_args()
    
    cutoff_date = args.cutoff_date
    if not cutoff_date:
        # Default to one month ago
        one_month_ago = datetime.datetime.now() - datetime.timedelta(days=30)
        cutoff_date = one_month_ago.strftime("%Y-%m-%d")
    
    run_scrapers(cutoff_date)

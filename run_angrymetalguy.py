#!/usr/bin/env python3
"""
Script to run the Angry Metal Guy spider directly.
"""

import os
import sys
import logging
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    """Run the Angry Metal Guy spider."""
    # Add the project root to the Python path
    project_root = os.path.abspath(os.path.dirname(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    # Set environment variables
    os.environ['SCRAPY_LIMIT_PAGES'] = '3'
    os.environ['SCRAPY_CUTOFF_DATE'] = '2025-01-01'
    
    # Set up a Scrapy process with our settings
    settings = get_project_settings()
    
    # Explicitly set the spider modules
    settings.set('SPIDER_MODULES', ['backend.scrapers'])
    settings.set('NEWSPIDER_MODULE', 'backend.scrapers')
    settings.set('ITEM_PIPELINES', {'backend.scrapers.pipeline.MetalAlbumPipeline': 300})
    
    process = CrawlerProcess(settings)
    
    # Import the spider directly
    from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
    
    # Add the spider
    process.crawl(AngryMetalGuySpider)
    
    # Start the crawl
    logger.info("Starting the Angry Metal Guy spider")
    process.start()  # This will block until the crawl is finished
    
    logger.info("Angry Metal Guy spider finished")

if __name__ == "__main__":
    main() 
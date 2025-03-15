#!/usr/bin/env python3
import os
import sys
import logging

# Configure logging
logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
    level=logging.DEBUG
)
logger = logging.getLogger(__name__)

# Set environment variable to limit pages
os.environ['SCRAPY_LIMIT_PAGES'] = '1'

# Add the parent directory to the path to be able to import modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import necessary modules
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider

# Create Scrapy process with settings
settings = get_project_settings()
process = CrawlerProcess(settings)

# Define the target URL
target_url = 'https://www.angrymetalguy.com/cradle-of-filth-the-screaming-of-the-valkyries-review/'

# Create the spider with the specific URL
process.crawl(AngryMetalGuySpider, start_urls=[target_url])

# Start the crawling process
process.start() 
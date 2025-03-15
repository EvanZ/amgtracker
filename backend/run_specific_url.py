#!/usr/bin/env python3
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from scrapy.crawler import CrawlerProcess
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
from scrapy.utils.project import get_project_settings
import importlib
import logging

# Configure logging
logging.basicConfig(
    format='%(asctime)s [%(levelname)s] %(message)s',
    level=logging.DEBUG
)

# Set environment variable to limit pages
os.environ['SCRAPY_LIMIT_PAGES'] = '1'

# Load Scrapy settings
settings_module = importlib.import_module('backend.scrapers.settings')
settings = get_project_settings()
settings.setmodule(settings_module)

# Create Scrapy process
process = CrawlerProcess(settings)

# Create spider with specific URL
spider = AngryMetalGuySpider()
spider.start_urls = ['https://www.angrymetalguy.com/cradle-of-filth-the-screaming-of-the-valkyries-review/']

# Start crawling
process.crawl(spider)
process.start() 
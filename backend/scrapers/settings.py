import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Scrapy settings for scrapers
BOT_NAME = 'metal_albums'

SPIDER_MODULES = ['backend.scrapers']
NEWSPIDER_MODULE = 'backend.scrapers'

# Crawl responsibly by identifying yourself
USER_AGENT = 'MetalAlbumTracker/1.0 (+http://localhost; Research Project)'

# Obey robots.txt rules - disabled for Metal Storm
ROBOTSTXT_OBEY = False

# Configure maximum concurrent requests performed by Scrapy
CONCURRENT_REQUESTS = 8

# Configure a delay for requests for the same website
DOWNLOAD_DELAY = 1.5
RANDOMIZE_DOWNLOAD_DELAY = True

# Disable cookies
COOKIES_ENABLED = False

# Set the pipeline
ITEM_PIPELINES = {
    'backend.scrapers.pipeline.MetalAlbumPipeline': 300,
}

# Enable and configure the AutoThrottle extension
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 5
AUTOTHROTTLE_MAX_DELAY = 60
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0
AUTOTHROTTLE_DEBUG = False

# Set settings specific to our metal scraper
LOG_LEVEL = 'DEBUG'  # Set to DEBUG to see more information
RETRY_TIMES = 3
RETRY_HTTP_CODES = [500, 502, 503, 504, 408, 429]

# For debugging: don't filter duplicate requests
DUPEFILTER_DEBUG = True

# Limit the number of items for testing
# CLOSESPIDER_ITEMCOUNT = 50 
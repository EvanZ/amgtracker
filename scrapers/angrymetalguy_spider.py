import scrapy
import re
import datetime
import logging
import os
from urllib.parse import urljoin

class AngryMetalGuySpider(scrapy.Spider):
    name = "angrymetalguy"
    allowed_domains = ["angrymetalguy.com"]
    # Restore original start URL
    start_urls = ["https://www.angrymetalguy.com/category/reviews/"]
    
    # Limit how many pages to crawl
    MAX_PAGES = 30
    current_page = 0
    
    # Flag to track if we should stop due to reaching cutoff date
    stop_scraping = False
    
    # Define metal genres for better extraction
    METAL_GENRES = [
        'heavy metal', 'power metal', 'thrash metal', 'death metal', 'black metal',
        'doom metal', 'gothic metal', 'folk metal', 'viking metal', 'progressive metal',
        'symphonic metal', 'industrial metal', 'nu metal', 'metalcore', 'deathcore',
        'djent', 'sludge metal', 'stoner metal', 'post-metal', 'avant-garde metal',
        'alternative metal', 'groove metal', 'grindcore', 'mathcore', 'hardcore',
        'technical death metal', 'melodic death metal', 'brutal death metal',
        'atmospheric black metal', 'depressive black metal', 'blackened death metal',
        'funeral doom', 'drone metal', "black'n'roll", 'crossover thrash'
    ]
    
    def __init__(self, *args, **kwargs):
        super(AngryMetalGuySpider, self).__init__(*args, **kwargs)
        # Override MAX_PAGES from environment variable if available
        if os.environ.get('SCRAPY_LIMIT_PAGES'):
            self.MAX_PAGES = int(os.environ.get('SCRAPY_LIMIT_PAGES'))
            
        # Get cutoff date from environment variable if available
        self.cutoff_date = None
        if os.environ.get('SCRAPY_CUTOFF_DATE'):
            try:
                cutoff_date_str = os.environ.get('SCRAPY_CUTOFF_DATE')
                self.cutoff_date = datetime.datetime.strptime(cutoff_date_str, "%Y-%m-%d").date()
                self.logger.info(f"Using cutoff date: {self.cutoff_date.isoformat()}")
            except ValueError as e:
                self.logger.error(f"Invalid cutoff date format: {e}")
                
        # Override start_urls if provided in kwargs
        if 'start_urls' in kwargs:
            self.start_urls = kwargs.get('start_urls')
            self.logger.debug(f"Using custom start URLs: {self.start_urls}")
    
    def parse(self, response):
        """Parse the review list page and follow links to individual reviews."""
        # If we already determined we should stop, don't process more pages
        if self.stop_scraping:
            return
        
        # For testing with a direct review URL, go straight to parse_review
        if response.url.startswith("https://www.angrymetalguy.com/") and "/review/" in response.url:
            self.logger.debug(f"Direct review URL detected: {response.url}")
            yield scrapy.Request(response.url, callback=self.parse_review)
            return
            
        # ... rest of the parse method ... 
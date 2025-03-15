#!/usr/bin/env python3
import os
import sys
import logging
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings
from scrapy import signals
import scrapy
import re
import datetime
from urllib.parse import urljoin

# Configure logging
logging.basicConfig(level=logging.DEBUG, 
                   format='%(asctime)s [%(levelname)s] %(message)s')

# Set environment variable to limit pages
os.environ['SCRAPY_LIMIT_PAGES'] = '1'

# Add the parent directory to the path to allow imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import the original spider for reference
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider

# Define the target URL
target_url = "https://www.angrymetalguy.com/cradle-of-filth-the-screaming-of-the-valkyries-review/"

# Create a custom spider that inherits from the original but adds debug output
class DebugSpider(AngryMetalGuySpider):
    name = "debug_spider"
    
    def parse(self, response):
        """Override parse to directly call parse_review for our specific URL."""
        logging.info(f"Parsing URL: {response.url}")
        return self.parse_review(response)
    
    def parse_review(self, response):
        """Override parse_review to add debug output."""
        logging.info("=" * 80)
        logging.info("PARSING REVIEW")
        logging.info("=" * 80)
        
        # Extract title
        title = response.css('h1.entry-title::text').get()
        logging.info(f"Title: {title}")
        
        # Extract band name and album name from title
        band_name, album_name = self._extract_band_and_album_from_title(title)
        logging.info(f"Band: {band_name}, Album: {album_name}")
        
        # Extract album art URL
        album_art_url = self._extract_album_art_url(response)
        logging.info(f"Album art URL: {album_art_url}")
        
        # Extract review text
        article = response.css('div.entry-content')
        paragraphs = []
        for p in article.css('p'):
            p_texts = p.css('::text').getall()
            if p_texts:
                paragraph_text = ' '.join([text.strip() for text in p_texts if text.strip()])
                paragraphs.append(paragraph_text)
        
        review_text = '\n'.join(paragraphs)
        logging.info(f"Review text (first 200 chars): {review_text[:200]}...")
        
        # Extract genre
        genres = self._extract_genre_from_text(review_text)
        genre_str = ', '.join(genres) if genres else None
        logging.info(f"Genres: {genre_str}")
        
        # Extract rating
        rating = self._extract_rating(response)
        logging.info(f"Rating: {rating}")
        
        # Extract author
        author = self._extract_author(response)
        logging.info(f"Author: {author}")
        
        # Extract publication date
        pub_date = self._extract_publication_date(response)
        logging.info(f"Publication date: {pub_date}")
        
        # Create the item
        item = {
            'band_name': band_name,
            'album_name': album_name,
            'genre': genre_str,
            'album_art_url': album_art_url,
            'source': 'Angry Metal Guy',
            'author': author,
            'rating': rating,
            'review_text': review_text,
            'publication_date': pub_date,
            'url': response.url
        }
        
        logging.info("=" * 80)
        logging.info("ITEM CREATED")
        logging.info("=" * 80)
        
        yield item

# Get Scrapy settings
settings = get_project_settings()

# Load settings from the scrapers module
settings_module_path = 'backend.scrapers.settings'
settings.setmodule(settings_module_path)

# Disable the default item pipeline
settings['ITEM_PIPELINES'] = {}

# Create a crawler process
process = CrawlerProcess(settings)

# Create a list to store items
items = []

# Define a function to handle the item scraped signal
def item_scraped(item, response, spider):
    logging.info("Item scraped!")
    logging.info("-" * 50)
    logging.info(f"Band: {item.get('band_name')}")
    logging.info(f"Album: {item.get('album_name')}")
    logging.info(f"Genre: {item.get('genre')}")
    logging.info(f"Rating: {item.get('rating')}")
    logging.info(f"Author: {item.get('author')}")
    logging.info(f"Publication Date: {item.get('publication_date')}")
    logging.info(f"URL: {item.get('url')}")
    logging.info(f"Album Art URL: {item.get('album_art_url')}")
    logging.info("Review Text (excerpt):")
    review_text = item.get('review_text', '')
    logging.info(review_text[:200] + "..." if len(review_text) > 200 else review_text)
    logging.info("-" * 50)
    items.append(item)
    return item

# Configure the crawler to use our item_scraped handler
crawler = process.create_crawler(DebugSpider)
crawler.signals.connect(item_scraped, signal=signals.item_scraped)

# Start the crawling process with the target URL
logging.info(f"Starting spider for URL: {target_url}")
process.crawl(crawler, start_urls=[target_url])
process.start()

# After crawling is done, print a summary
logging.info(f"Crawling completed. Found {len(items)} items.") 
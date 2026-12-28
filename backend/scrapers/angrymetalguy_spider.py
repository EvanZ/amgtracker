import scrapy
import re
import datetime
import logging
import os
from urllib.parse import urljoin, urlparse
import sys
import json
from bs4 import BeautifulSoup
from datetime import datetime

# Add the src directory to the path so we can import our modules
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from backend.scrapers.items import AlbumItem, ReviewItem, SongItem, MetalAlbumItem

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AngryMetalGuySpider(scrapy.Spider):
    name = "angrymetalguy"
    allowed_domains = ["angrymetalguy.com"]
    start_urls = ["https://www.angrymetalguy.com/category/reviews/"]
    
    # Limit how many pages to crawl
    MAX_PAGES = 3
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
    
    def __init__(self, start_url=None, *args, **kwargs):
        """
        Initialize the spider.
        
        Args:
            start_url (str, optional): Specific URL to start scraping.
        """
        super(AngryMetalGuySpider, self).__init__(*args, **kwargs)
        
        self.start_url = start_url
        
        # Initialize counters and flags
        self.current_page = 0
        self.stop_scraping = False
        self.page_limit_reached = False
        
        # Override MAX_PAGES from environment variable if available
        if os.environ.get('SCRAPY_LIMIT_PAGES'):
            self.MAX_PAGES = int(os.environ.get('SCRAPY_LIMIT_PAGES'))
            logger.info(f"Setting MAX_PAGES to {self.MAX_PAGES} from environment variable")
            
        # Get cutoff date from environment variable if available
        self.cutoff_date = None
        if os.environ.get('SCRAPY_CUTOFF_DATE'):
            try:
                cutoff_date_str = os.environ.get('SCRAPY_CUTOFF_DATE')
                self.cutoff_date = datetime.strptime(cutoff_date_str, "%Y-%m-%d").date()
                logger.info(f"Using cutoff date: {self.cutoff_date.isoformat()}")
            except ValueError as e:
                logger.error(f"Invalid cutoff date format: {e}")
    
    async def start(self):
        for request in self.start_requests():
            yield request

    def start_requests(self):
        """Start the scraping process."""
        # If a specific URL is provided, start with that
        if self.start_url:
            logger.info(f"Starting with specific URL: {self.start_url}")
            yield scrapy.Request(
                url=self.start_url,
                callback=self.parse_review
            )
        else:
            # Otherwise, start with the reviews list
            for url in self.start_urls:
                logger.info(f"Starting with URL: {url}")
                yield scrapy.Request(
                    url=url,
                    callback=self.parse
                )
    
    def parse(self, response):
        """Parse the list of reviews."""
        logger.info(f"Parsing page {self.current_page + 1} of review list")
        
        # Find all review links on the page
        review_links = response.css('article h2.entry-title a::attr(href)').getall()
        logger.info(f"Found {len(review_links)} review links on page")
        
        # Process each review link
        for link in review_links:
            logger.info(f"Found review link: {link}")
            yield scrapy.Request(
                url=link,
                callback=self.parse_review,
                errback=self.handle_error
            )
        
        # Follow pagination if we haven't reached the page limit and 
        # haven't encountered a review older than the cutoff date
        next_page = response.css('a.next.page-numbers::attr(href)').get()
        self.current_page += 1
        
        if next_page and self.current_page < self.MAX_PAGES and not self.stop_scraping:
            logger.info(f"Moving to next page: {next_page}")
            yield scrapy.Request(
                url=next_page,
                callback=self.parse,
                errback=self.handle_error
            )
        else:
            if next_page and self.current_page >= self.MAX_PAGES and not self.stop_scraping:
                self.page_limit_reached = True
            if self.stop_scraping:
                logger.info("Stopping scraping as we've reached the cutoff date")
            elif self.current_page >= self.MAX_PAGES:
                logger.info(f"Stopping scraping as we've reached the maximum number of pages ({self.MAX_PAGES})")
            else:
                logger.info("No more pages to scrape")
    
    def handle_error(self, failure):
        """Handle request errors."""
        logger.error(f"Request failed: {failure}")
    
    def parse_review(self, response):
        """Parse a single review page and yield a basic item."""
        # Get the review URL for reference
        review_url = response.url
        logger.info(f"Parsing review at {review_url}")
        
        # Extract review data
        try:
            # The review title often contains the band and album name
            title = response.css('h1.entry-title::text').get()
            title = title.strip() if title else ""
            
            # Extract band name and album name from the title
            # Format is typically "Band Name – Album Name Review"
            title_parts = re.split(r'\s[–—]\s|\s-\s', title, maxsplit=1)
            band_name = title_parts[0].strip() if len(title_parts) > 0 else ""
            
            # Remove "Review" from the album name if it exists
            album_name = title_parts[1].strip() if len(title_parts) > 1 else ""
            album_name = re.sub(r'Review\s*$', '', album_name).strip()
            
            # New approach for extracting the review date from the entry-meta
            meta_text = response.css('.entry-meta').get()
            date_str = None
            if meta_text:
                # Look for the pattern "<i>on</i> March 12, 2025 <i>in</i>"
                date_match = re.search(r'<i>on</i>\s+([\w\s,]+)\s+<i>in</i>', meta_text)
                if date_match:
                    date_str = date_match.group(1).strip()
                    logger.debug(f"Extracted date string: {date_str}")
            
            review_date = None
            if date_str:
                try:
                    # Parse date string to datetime object
                    review_date = datetime.strptime(date_str, '%B %d, %Y').date()
                    logger.debug(f"Parsed review date: {review_date}")
                except ValueError as e:
                    logger.warning(f"Could not parse date: {date_str}, error: {e}")
            
            # Check if this review is older than our cutoff date
            # If so, mark that we should stop scraping after this page
            if self.cutoff_date and review_date and review_date < self.cutoff_date:
                logger.info(f"Review date {review_date} is older than cutoff date {self.cutoff_date}")
                self.stop_scraping = True
                logger.info("Will stop scraping after processing current page")
                # Skip this review since it's older than our cutoff date
                return
            
            # Generate a unique external review ID from the URL
            path = urlparse(review_url).path
            external_review_id = path.strip('/').split('/')[-1]
            
            # Extract the author from the entry-meta
            author = response.css('.entry-meta .authorname a::text').get()
            author = author.strip() if author else "Unknown"
            logger.debug(f"Extracted author: {author}")
            
            # Look for rating in the tags
            rating_tags = response.css('.post-tags a::text').getall()
            rating = None
            for tag in rating_tags:
                # Look for numeric tags that might be ratings (e.g., "3.5")
                tag = tag.strip()
                if re.match(r'^\d+(\.\d+)?$', tag) and float(tag) <= 5.0:
                    rating = float(tag)
                    logger.debug(f"Found rating in tags: {rating}")
                    break
            
            # If rating not found in tags, try the old method with strong tags
            if rating is None:
                rating_text = response.css('strong:contains("Rating:") + strong::text').get()
                if not rating_text:
                    rating_text = response.xpath('//strong[contains(text(), "Rating")]/following-sibling::strong[1]/text()').get()
                    
                if rating_text:
                    rating_match = re.search(r'(\d+\.\d+)(?:/5\.0)?', rating_text)
                    if rating_match:
                        rating = float(rating_match.group(1))
                        logger.debug(f"Found rating with old method: {rating}")
            
            # Extract the review text
            review_text = ''
            content_elements = response.css('div.entry-content > p')
            
            # Skip promotional elements and process actual review text
            for p in content_elements:
                text = p.css('::text').getall()
                text = ' '.join(text).strip()
                if text and not text.startswith('['):  # Skip promotional tags like [Visit website]
                    review_text += text + '\n\n'
            
            review_text = review_text.strip()
            
            # Extract album artwork URL from the review page
            amg_artwork_url = None
            
            # First try images directly inside the content area
            for img in response.css('div.entry-content img'):
                img_class = img.css('::attr(class)').get() or ''
                img_src = img.css('::attr(src)').get()
                
                # Filter out icons, banners, and advertisements
                if img_src and 'icon' not in img_class.lower() and 'banner' not in img_class.lower():
                    amg_artwork_url = img_src
                    break
            
            # If no suitable image found in the content, try the featured image
            if not amg_artwork_url:
                featured_img = response.css('img.wp-post-image::attr(src)').get()
                if featured_img:
                    amg_artwork_url = featured_img
            
            if amg_artwork_url:
                logger.info(f"Found artwork URL from AMG: {amg_artwork_url}")
            
            logger.info(f"Extracted review data: {band_name} - {album_name}, Rating: {rating}, Date: {review_date}, Author: {author}")
                        
            # Create Album item
            album_item = AlbumItem(
                band_name=band_name,
                album_name=album_name,
                genre=None,  # Will be populated by pipeline if needed
                release_date=None,  # Will be populated by pipeline if needed
                amg_artwork_url=amg_artwork_url  # Add the AMG artwork URL
            )
            
            # Create Review item
            review_item = ReviewItem(
                band_name=band_name,
                album_name=album_name,
                source='AngryMetalGuy',
                author=author,
                rating=rating,
                review_text=review_text,
                review_url=review_url,
                review_date=review_date,
                external_review_id=external_review_id
            )
            
            # Create a container item - songs will be populated by the pipeline if needed
            metal_album_item = MetalAlbumItem(
                album=album_item,
                review=review_item,
                songs=[]
            )
            
            # Yield the basic item to be processed by the pipeline
            yield metal_album_item
            
        except Exception as e:
            logger.error(f"Error parsing review at {response.url}: {e}")

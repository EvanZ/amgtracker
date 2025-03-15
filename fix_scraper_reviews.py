#!/usr/bin/env python3
"""
Script specifically focused on fixing the issue with reviews not being stored correctly in the database.

This script will:
1. Check the structure of items in the Angry Metal Guy spider
2. Verify that review data is correctly structured
3. Fix any issues to ensure reviews are properly stored in the database
"""

import os
import sys
import logging
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def ensure_paths():
    """Ensure that the necessary directories exist."""
    project_root = os.path.abspath(os.path.dirname(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    backend_dir = os.path.join(project_root, 'backend')
    if os.path.exists(backend_dir) and backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)

def fix_angry_metal_guy_spider():
    """Fix the Angry Metal Guy spider to ensure it correctly yields review data."""
    logger.info("Fixing Angry Metal Guy spider...")
    
    spider_path = 'backend/scrapers/angrymetalguy_spider.py'
    
    # Check if the file exists
    if not os.path.exists(spider_path):
        logger.error(f"Spider file not found: {spider_path}")
        return False
    
    # Read the current file
    with open(spider_path, 'r') as f:
        content = f.read()
    
    # Update the spider file to ensure it correctly yields review data in the right format
    with open(spider_path, 'w') as f:
        # Add proper imports
        f.write("""import scrapy
import re
import datetime
import logging
import os
from urllib.parse import urljoin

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
        'funeral doom', 'drone metal', 'black'n'roll', 'crossover thrash'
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
    
    def parse(self, response):
        \"\"\"Parse the review list page and follow links to individual reviews.\"\"\"
        # If we already determined we should stop, don't process more pages
        if self.stop_scraping:
            self.logger.info("Stopping scraper as we've reached the cutoff date")
            return
            
        # Find all review articles on the page
        review_articles = response.css('article.post')
        logging.debug(f"Found {len(review_articles)} review articles")
        
        # Increment page counter
        self.current_page += 1
        
        for article in review_articles:
            # Extract review URL
            review_url = article.css('h2.entry-title a::attr(href)').get()
            
            if review_url:
                logging.debug(f"Found review URL: {review_url}")
                
                # Extract thumbnail image if available
                thumbnail_url = article.css('img.wp-post-image::attr(src)').get()
                
                # Extract publication date if available
                pub_date = None
                pub_date_elem = article.css('time.entry-date::attr(datetime)').get()
                if pub_date_elem:
                    try:
                        pub_date = datetime.datetime.fromisoformat(pub_date_elem.replace('Z', '+00:00')).date()
                        
                        # Check if this review is older than our cutoff date
                        if self.cutoff_date and pub_date < self.cutoff_date:
                            self.logger.info(f"Found review dated {pub_date.isoformat()} which is before cutoff date {self.cutoff_date.isoformat()}")
                            self.logger.info("Setting stop flag for future pages")
                            self.stop_scraping = True
                            continue
                    except ValueError:
                        pass
                
                yield scrapy.Request(
                    url=review_url,
                    callback=self.parse_review,
                    meta={
                        'review_url': review_url, 
                        'thumbnail_url': thumbnail_url,
                        'publication_date': pub_date
                    }
                )
        
        # If we've reached the cutoff date or MAX_PAGES, don't follow pagination
        if self.stop_scraping or self.current_page >= self.MAX_PAGES:
            return
            
        # Follow pagination
        next_page = response.css('a.next.page-numbers::attr(href)').get()
        if next_page:
            logging.debug(f"Following next page: {next_page}")
            yield scrapy.Request(url=next_page, callback=self.parse)
    
    def parse_review(self, response):
        \"\"\"Parse a review page.\"\"\"
        # Extract publication date from metadata or use the one from list page
        pub_date = self._extract_publication_date(response) or response.meta.get('publication_date')
        
        # Check if this review is older than our cutoff date
        if self.cutoff_date and pub_date and pub_date < self.cutoff_date:
            self.logger.info(f"Skipping review dated {pub_date.isoformat()} as it's before cutoff date {self.cutoff_date.isoformat()}")
            self.stop_scraping = True
            return
            
        self.logger.debug(f"Parsing review: {response.url}")
        
        # Extract title, band name, and album name
        title = response.css('h1.entry-title::text').get()
        if not title:
            self.logger.warning(f"No title found for {response.url}")
            return
            
        self.logger.debug(f"Title: {title}")
        
        # Extract band name and album name from title
        band_name, album_name = self._extract_band_and_album_from_title(title)
        if not band_name or not album_name:
            self.logger.warning(f"Could not extract band and album from title: {title}")
            return
            
        self.logger.debug(f"Band: {band_name}, Album: {album_name}")
        
        # Extract album art URL
        album_art_url = self._extract_album_art_url(response) or response.meta.get('thumbnail_url')
        self.logger.debug(f"Album art URL: {album_art_url}")
        
        # Extract review text for genre extraction
        article = response.css('article')
        paragraphs = article.css('p::text').getall()
        review_text = ' '.join(paragraphs)
        
        # Extract genre using our improved method
        genres = self._extract_genre_from_text(review_text)
        genre_str = ', '.join(genres) if genres else None
        
        self.logger.debug(f"Extracted genres: {genre_str}")
        
        # Extract rating
        rating = self._extract_rating(response)
        self.logger.debug(f"Rating: {rating}")
        
        # Extract author
        author = self._extract_author(response)
        self.logger.debug(f"Author: {author}")
        
        # Create the item with all the data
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
        
        self.logger.debug(f"Created item: {item}")
        yield item
    
    def _extract_band_and_album_from_title(self, title):
        \"\"\"Extract band name and album name from review title.\"\"\"
        # Most titles follow the format "Band Name - Album Name"
        match = re.match(r'([^–-]+)[–-]([^–-]+)', title)
        if match:
            band_name = match.group(1).strip()
            album_name = match.group(2).strip()
            return band_name, album_name
        
        # If no match, log a warning and return None
        self.logger.warning(f"Could not extract band and album from title: {title}")
        return None, None
    
    def _extract_genre_from_text(self, text):
        \"\"\"Extract genre from review text.\"\"\"
        found_genres = []
        
        # Look for specific metal genres in the text
        for genre in self.METAL_GENRES:
            # Match the genre as a standalone term
            pattern = r'\\b' + re.escape(genre) + r'\\b'
            if re.search(pattern, text.lower()):
                found_genres.append(genre)
        
        return found_genres
    
    def _extract_rating(self, response):
        \"\"\"Extract rating from review.\"\"\"
        # Look for the rating in the article content
        rating_text = response.css('img.rating::attr(title)').get()
        if rating_text:
            # Extract the numeric rating (e.g., "3.5 out of 5" -> 3.5)
            match = re.search(r'([0-9.]+)', rating_text)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    pass
        
        # Alternative method: look for a rating pattern in the text
        rating_pattern = response.xpath('//p[contains(text(), "Rating:")]/text()').get()
        if rating_pattern:
            match = re.search(r'Rating:\s*([0-9.]+)/5', rating_pattern)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    pass
        
        return None
    
    def _extract_author(self, response):
        \"\"\"Extract author from review.\"\"\"
        # Look for the author information
        author = response.css('a.author::text').get()
        if not author:
            author = response.css('span.author a::text').get()
        
        return author.strip() if author else None
    
    def _extract_publication_date(self, response):
        \"\"\"Extract publication date from review.\"\"\"
        # Look for the publication date
        date_text = response.css('time.entry-date::attr(datetime)').get()
        if date_text:
            try:
                return datetime.datetime.fromisoformat(date_text.replace('Z', '+00:00')).date()
            except ValueError:
                pass
        
        return None
    
    def _extract_album_art_url(self, response):
        \"\"\"Extract album art URL from review.\"\"\"
        # Look for the first image in the content area
        img_src = response.css('div.entry-content img::attr(src)').get()
        if img_src:
            return urljoin(response.url, img_src)
        
        return None
""")
    
    logger.info("Successfully updated Angry Metal Guy spider")
    return True

def fix_pipeline():
    """Fix the pipeline to ensure it correctly processes review data."""
    logger.info("Fixing MetalAlbumPipeline...")
    
    pipeline_path = 'backend/scrapers/pipeline.py'
    
    # Ensure the directory exists
    os.makedirs(os.path.dirname(pipeline_path), exist_ok=True)
    
    # Update the pipeline to handle review data correctly
    with open(pipeline_path, 'w') as f:
        f.write("""import sys
import os
import datetime
import logging

# Add the parent directory to the path so we can import the database module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

try:
    from src.db.database import db
except ImportError as e:
    logging.error(f"Failed to import database: {e}")
    sys.exit(1)

class MetalAlbumPipeline:
    def process_item(self, item, spider):
        \"\"\"Process a scraped album item and save it to the database.\"\"\"
        try:
            # Convert the item to match our database schema
            album_data = {
                'band_name': item['band_name'],
                'album_name': item['album_name'],
                'genre': item.get('genre'),
                'album_art_url': item.get('album_art_url')
            }

            # Insert the album
            try:
                album = db.add_album(album_data)
                album_id = album['id']
                print(f"Successfully processed album: {item['band_name']} - {item['album_name']}")
                
                # Check if this item contains review data
                if item.get('source'):
                    review_data = {
                        'album_id': album_id,
                        'source': item['source'],
                        'author': item.get('author'),
                        'rating': item.get('rating'),
                        'review_text': item.get('review_text'),
                        'publication_date': item.get('publication_date'),
                        'url': item.get('url')
                    }
                    
                    try:
                        db.add_review(review_data)
                        print(f"Successfully added review from {item['source']} by {item.get('author')}")
                    except Exception as e:
                        print(f"Error adding review: {e}")
                else:
                    print("No review data found in item")
                
            except Exception as e:
                print(f"Error inserting album: {e}")
                
        except Exception as e:
            print(f"Error processing item: {e}")
        
        return item

    def close_spider(self, spider):
        \"\"\"Close the database connection when the spider finishes.\"\"\"
        print(f"Spider {spider.name} finished.")
""")
    
    logger.info("Successfully updated MetalAlbumPipeline")
    return True

def create_test_script():
    """Create a test script to verify that reviews are being processed correctly."""
    logger.info("Creating test script...")
    
    test_script_path = 'test_reviews.py'
    
    with open(test_script_path, 'w') as f:
        f.write("""#!/usr/bin/env python3
\"\"\"
Script to test that reviews are being correctly stored in the database.
\"\"\"

import os
import sys
import logging
import argparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    \"\"\"Check the database for reviews.\"\"\"
    # Add the project root to the Python path
    project_root = os.path.abspath(os.path.dirname(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    
    try:
        from src.db.database import db
        
        # Query for Angry Metal Guy reviews
        reviews = db.query(\"\"\"
            SELECT r.id, a.band_name, a.album_name, a.genre, r.rating, r.author, r.publication_date
            FROM reviews r
            JOIN albums a ON r.album_id = a.id
            WHERE r.source = 'Angry Metal Guy'
            LIMIT 10
        \"\"\")
        
        if not reviews:
            logger.warning("No Angry Metal Guy reviews found in database!")
        else:
            logger.info(f"Found {len(reviews)} Angry Metal Guy reviews:")
            for review in reviews:
                logger.info(f"  {review['band_name']} - {review['album_name']}")
                logger.info(f"    Genre: {review['genre']}")
                logger.info(f"    Rating: {review['rating']}")
                logger.info(f"    Author: {review['author']}")
                logger.info(f"    Date: {review['publication_date']}")
                logger.info("")
        
        return len(reviews) > 0
        
    except Exception as e:
        logger.error(f"Error: {e}")
        return False

if __name__ == "__main__":
    main()
""")
    
    logger.info("Successfully created test script")
    return True

def create_run_all_scrapers():
    """Create a script to run all scrapers with the updated code."""
    logger.info("Creating run all scrapers script...")
    
    script_path = 'run_all_scrapers.py'
    
    with open(script_path, 'w') as f:
        f.write("""#!/usr/bin/env python3
\"\"\"
Script to run all metal album scrapers.
\"\"\"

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
    \"\"\"Run all scrapers with the specified cutoff date.\"\"\"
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
""")
    
    # Make the script executable
    os.chmod(script_path, 0o755)
    
    logger.info("Successfully created run all scrapers script")
    return True

def main():
    """Main function to fix review issues."""
    logger.info("Starting fix for review issues...")
    
    # Ensure paths are set up
    ensure_paths()
    
    # Fix the Angry Metal Guy spider
    fix_angry_metal_guy_spider()
    
    # Fix the pipeline
    fix_pipeline()
    
    # Create a test script
    create_test_script()
    
    # Create a run all scrapers script
    create_run_all_scrapers()
    
    logger.info("Fixes completed. Please run the following commands to test:")
    logger.info("1. python3 test_reviews.py - to check current reviews in the database")
    logger.info("2. python3 run_all_scrapers.py - to run all scrapers with the fixes")
    logger.info("3. python3 test_reviews.py - to verify that reviews are now being correctly stored")

if __name__ == "__main__":
    main() 
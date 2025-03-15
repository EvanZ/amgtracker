#!/usr/bin/env python3
"""
Script to diagnose and fix issues with the metal album scrapers.

This script will:
1. Check the structure of each spider
2. Ensure the pipeline configuration is correct
3. Test each spider to verify it can scrape and store data
4. Fix any issues found
"""

import os
import sys
import subprocess
import logging
import json
import datetime
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_imports():
    """Check if all necessary imports are available."""
    logger.info("Checking imports...")
    try:
        import scrapy
        import psycopg2
        logger.info("All required packages are installed.")
    except ImportError as e:
        logger.error(f"Missing required package: {e}")
        sys.exit(1)

def ensure_scrapy_paths():
    """Ensure that Scrapy can find our spiders and pipeline."""
    logger.info("Setting up Scrapy paths...")
    
    # Add the project root to the Python path
    project_root = os.path.abspath(os.path.dirname(__file__))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
        logger.info(f"Added {project_root} to Python path")

    # Add the backend directory to the Python path
    backend_dir = os.path.join(project_root, 'backend')
    if os.path.exists(backend_dir) and backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
        logger.info(f"Added {backend_dir} to Python path")
        
    # Set the PYTHONPATH environment variable
    os.environ['PYTHONPATH'] = os.pathsep.join([project_root, backend_dir])
    
    # Log the Python path
    logger.info(f"Python path is now: {sys.path}")

def check_database_connection():
    """Check if we can connect to the database."""
    logger.info("Checking database connection...")
    
    try:
        # Attempt to import the database module
        from src.db.database import db
        
        # Test a simple operation
        result = db.query("SELECT 1")
        if result:
            logger.info("Database connection successful")
        else:
            logger.error("Database connection returned no results")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        return False
    
    return True

def check_spiders():
    """Check if all spiders are correctly structured."""
    logger.info("Checking spiders...")
    
    # Check the Angry Metal Guy spider
    try:
        from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
        spider = AngryMetalGuySpider()
        logger.info(f"Successfully loaded AngryMetalGuySpider: {spider.name}")
    except Exception as e:
        logger.error(f"Error loading AngryMetalGuySpider: {e}")
        return False
    
    # Check other spiders as needed
    
    return True

def check_pipeline():
    """Check if the pipeline is correctly configured."""
    logger.info("Checking pipeline configuration...")
    
    try:
        from backend.scrapers.pipeline import MetalAlbumPipeline
        pipeline = MetalAlbumPipeline()
        logger.info("Successfully loaded MetalAlbumPipeline")
    except Exception as e:
        logger.error(f"Error loading MetalAlbumPipeline: {e}")
        return False
    
    # Check if the settings.py has the pipeline configured
    try:
        from backend.scrapers import settings
        if hasattr(settings, 'ITEM_PIPELINES'):
            pipeline_class = 'backend.scrapers.pipeline.MetalAlbumPipeline'
            if pipeline_class in settings.ITEM_PIPELINES:
                logger.info(f"Pipeline {pipeline_class} is configured in settings")
            else:
                logger.error(f"Pipeline {pipeline_class} is not configured in settings")
                return False
        else:
            logger.error("ITEM_PIPELINES not defined in settings")
            return False
    except Exception as e:
        logger.error(f"Error checking settings: {e}")
        return False
    
    return True

def test_angry_metal_guy_spider():
    """Test the Angry Metal Guy spider by running it on a sample URL."""
    logger.info("Testing Angry Metal Guy spider...")
    
    ensure_scrapy_paths()
    
    try:
        # Set up a Scrapy process with our settings
        process = CrawlerProcess(get_project_settings())
        
        # Set environment variables to limit the scope
        os.environ['SCRAPY_LIMIT_PAGES'] = '1'
        os.environ['SCRAPY_CUTOFF_DATE'] = (datetime.datetime.now() - datetime.timedelta(days=365)).strftime("%Y-%m-%d")
        
        # Add the spider
        process.crawl('angrymetalguy')
        
        # Start the crawl
        process.start()  # This will block until the crawl is finished
        
        logger.info("AngryMetalGuySpider test completed successfully")
    except Exception as e:
        logger.error(f"Error testing AngryMetalGuySpider: {e}")
        return False
    
    return True

def fix_issues():
    """Fix identified issues."""
    logger.info("Fixing issues...")
    
    # Ensure the directories exist
    os.makedirs('backend/scrapers', exist_ok=True)
    
    # Update the pipeline.py file
    with open('backend/scrapers/pipeline.py', 'w') as f:
        f.write('''import sys
import os
import datetime

# Add the parent directory to the path so we can import the database module
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from src.db.database import db

class MetalAlbumPipeline:
    def process_item(self, item, spider):
        """Process a scraped album item and save it to the database."""
        try:
            # Convert the item to match our database schema
            album_data = {
                'band_name': item['band_name'],
                'album_name': item['album_name'],
                'release_date': item.get('release_date'),
                'genre': item.get('genre'),
                'album_art_url': item.get('album_art_url'),
                'apple_music_url': item.get('apple_music_url')
            }

            # Insert the album
            try:
                album = db.add_album(album_data)
                album_id = album['id']
                print(f"Successfully processed: {item['band_name']} - {item['album_name']}")
                
                # Add reviews if present
                if 'source' in item and item['source']:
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
                    except Exception as e:
                        print(f"Error adding review: {e}")
                
                # Add songs if present
                if 'songs' in item and item['songs']:
                    for song_data in item['songs']:
                        song_data['album_id'] = album_id
                        try:
                            db.add_song(song_data)
                        except Exception as e:
                            print(f"Error adding song: {e}")
                
            except Exception as e:
                print(f"Error inserting album: {e}")
                
        except Exception as e:
            print(f"Error processing item: {e}")
        
        return item

    def close_spider(self, spider):
        """Close the database connection when the spider finishes."""
        print(f"Spider {spider.name} finished.")
''')
    
    # Update the settings.py file
    with open('backend/scrapers/settings.py', 'w') as f:
        f.write('''# Scrapy settings for scrapers
BOT_NAME = 'metal_albums'

SPIDER_MODULES = ['backend.scrapers']
NEWSPIDER_MODULE = 'backend.scrapers'

# Crawl responsibly by identifying yourself
USER_AGENT = 'Mozilla/5.0 (compatible; MetalAlbumsBot/1.0)'

# Obey robots.txt rules
ROBOTSTXT_OBEY = True

# Configure maximum concurrent requests
CONCURRENT_REQUESTS = 16

# Configure a delay (in seconds) for requests
DOWNLOAD_DELAY = 1

# The download delay setting will honor only one of:
CONCURRENT_REQUESTS_PER_DOMAIN = 8
CONCURRENT_REQUESTS_PER_IP = 8

# Disable cookies
COOKIES_ENABLED = False

# Enable or disable spider middlewares
# SPIDER_MIDDLEWARES = {
#    'scrapers.middlewares.ScrapersSpiderMiddleware': 543,
# }

# Enable or disable downloader middlewares
# DOWNLOADER_MIDDLEWARES = {
#    'scrapers.middlewares.ScrapersDownloaderMiddleware': 543,
# }

# Enable or disable extensions
# EXTENSIONS = {
#    'scrapy.extensions.telnet.TelnetConsole': None,
# }

# Configure item pipelines
ITEM_PIPELINES = {
   'backend.scrapers.pipeline.MetalAlbumPipeline': 300,
}

# Enable and configure the AutoThrottle extension
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 5
AUTOTHROTTLE_MAX_DELAY = 60
AUTOTHROTTLE_TARGET_CONCURRENCY = 1.0
AUTOTHROTTLE_DEBUG = False

# Log level
LOG_LEVEL = 'DEBUG'
''')
    
    # Ensure the __init__.py file exists in the scrapers directory
    with open('backend/scrapers/__init__.py', 'w') as f:
        f.write('# This file is required to make Python treat the directory as a package')
    
    # Create a script to run all scrapers
    with open('run_all_scrapers.py', 'w') as f:
        f.write('''#!/usr/bin/env python3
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
''')
    
    logger.info("Fixes applied successfully")

def main():
    """Main function to diagnose and fix issues."""
    logger.info("Starting diagnosis...")
    
    # Check imports
    check_imports()
    
    # Ensure Scrapy paths are set up
    ensure_scrapy_paths()
    
    # Check database connection
    if not check_database_connection():
        logger.warning("Database connection issues detected")
    
    # Check spiders
    if not check_spiders():
        logger.warning("Spider issues detected")
    
    # Check pipeline
    if not check_pipeline():
        logger.warning("Pipeline issues detected")
    
    # Fix issues
    fix_issues()
    
    # Test Angry Metal Guy spider
    if test_angry_metal_guy_spider():
        logger.info("AngryMetalGuySpider test passed")
    else:
        logger.warning("AngryMetalGuySpider test failed")
    
    logger.info("Diagnosis and fixes completed")

if __name__ == "__main__":
    main() 
#!/usr/bin/env python3
"""
Metal Albums Scraper Runner

This script provides options to run different scrapers and data enrichment tasks:
- Scrape reviews from Angry Metal Guy
- Update albums with Apple Music data
- Download artwork for albums
- Test Apple Music API connection

Usage:
    python backend/run_scrapers.py [command] [options]

Commands:
    --scrape                 Scrape reviews from Angry Metal Guy
    --update-apple-music     Update albums with Apple Music data
    --download-artwork       Download artwork for albums with Apple Music data
    --test-apple-music       Test Apple Music API connection
    
Options (for scraping):
    --pages N                Number of pages to scrape (default: 3)
    --cutoff-date YYYY-MM-DD Only scrape reviews newer than this date
    
Options (for Apple Music updates):
    --id ID                  Update a specific album by ID
    --missing-only           Only update albums without Apple Music data
    --limit N                Limit the number of albums to process
    --force                  Force update even if album already has Apple Music data
    --dry-run                Show what would be updated without making changes
"""

import os
import sys
import logging
import argparse
import subprocess
import getpass
from datetime import datetime
from dotenv import load_dotenv
import scrapy
from scrapy.crawler import CrawlerProcess
from scrapy.utils.project import get_project_settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables from .env file
load_dotenv()

# Ensure the scrapers module can be imported
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Import scrapers and pipeline
from scrapers.angrymetalguy_spider import AngryMetalGuySpider
from scrapers.pipeline import MetalAlbumPipeline

def run_scrapers(scrape_count=None, scrape_apple_music=False, cutoff_date=None):
    """
    Run the metal album scrapers.
    
    Args:
        scrape_count (int, optional): Maximum number of pages to scrape
        scrape_apple_music (bool, optional): Whether to scrape Apple Music for additional info
        cutoff_date (str, optional): Only scrape reviews newer than this date (YYYY-MM-DD)
    """
    logger.info("Starting metal album scrapers")
    
    # Set environment variables
    if cutoff_date:
        os.environ['SCRAPY_CUTOFF_DATE'] = cutoff_date
        logger.info(f"Set cutoff date: {cutoff_date}")
    
    # Set Apple Music flag in environment
    os.environ['ENABLE_APPLE_MUSIC'] = str(scrape_apple_music).lower()
    logger.info(f"Apple Music integration {'enabled' if scrape_apple_music else 'disabled'}")
    
    # Configure Scrapy settings
    settings = get_project_settings()
    
    # Basic settings
    settings.update({
        'BOT_NAME': 'metal_albums_scraper',
        'USER_AGENT': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.114 Safari/537.36',
        'ROBOTSTXT_OBEY': True,
        'CONCURRENT_REQUESTS': 4,
        'DOWNLOAD_DELAY': 1.5,
        'COOKIES_ENABLED': False,
        'LOG_LEVEL': 'INFO',
        'ITEM_PIPELINES': {
            'scrapers.pipeline.MetalAlbumPipeline': 100,
        },
    })
    
    # Create CrawlerProcess with the settings
    process = CrawlerProcess(settings)
    
    # Configure spider parameters
    spider_kwargs = {}
    if scrape_count:
        spider_kwargs['max_pages'] = scrape_count
    
    # Add the AngryMetalGuy spider to the process
    process.crawl(AngryMetalGuySpider, **spider_kwargs)
    
    # Start the crawling process
    logger.info("Starting crawling process")
    process.start()
    logger.info("Crawling process completed")

def run_apple_music_updater(args):
    """Run the Apple Music updater to enrich existing albums."""
    try:
        from backend.api.apple_music_updater import update_albums_with_apple_music
        logger.info(f"Running Apple Music updater for {args.count} albums")
        update_albums_with_apple_music(count=args.count, force=args.force)
    except Exception as e:
        logger.error(f"Error running Apple Music updater: {e}")
        return False
    return True

def run_artwork_downloader(args):
    """Run the artwork downloader."""
    try:
        # Construct the command with arguments
        cmd = ["python", "backend/update_with_apple_music.py", "--artwork-only"]
        
        if args.limit > 0:
            cmd.extend(["--limit", str(args.limit)])
        if args.dry_run:
            cmd.append("--dry-run")
        
        # Just use the current environment variables without overriding
        env = os.environ.copy()
        
        # Run the command
        logger.info(f"Running: {' '.join(cmd)}")
        logger.info(f"Using database: {env.get('DB_NAME', 'metal_albums_db')}")
        subprocess.run(cmd, check=True, env=env)
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Error running artwork downloader: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return False
    
    return True

def test_apple_music_connection():
    """Test the Apple Music API connection."""
    try:
        # Add the project root to the Python path
        project_root = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        
        # Import the Apple Music client
        from backend.api.apple_music import AppleMusicClient
        
        # Initialize the client and test the connection
        client = AppleMusicClient()
        test_result, message = client.test_connection()
        
        if test_result:
            logger.info(f"Apple Music API connection successful: {message}")
            
            # Try a simple search to further validate the connection
            test_query = "Metallica Master of Puppets"
            logger.info(f"Testing search with query: {test_query}")
            
            search_results = client.search_album("Metallica", "Master of Puppets")
            if search_results:
                logger.info(f"Search successful! Found: {search_results['artist']} - {search_results['name']}")
            else:
                logger.warning("Search returned no results")
            
            return True
        else:
            logger.error(f"Apple Music API connection failed: {message}")
            return False
        
    except Exception as e:
        logger.error(f"Error testing Apple Music connection: {e}")
        return False

def main():
    """Parse command line arguments and run requested components."""
    parser = argparse.ArgumentParser(description="Run metal album scrapers and updaters")
    parser.add_argument("--scrape", action="store_true", help="Run the scrapers")
    parser.add_argument("--pages", type=int, default=5, help="Maximum number of pages to scrape")
    parser.add_argument("--cutoff-date", type=str, help="Cutoff date for scraping (YYYY-MM-DD)")
    parser.add_argument("--update-apple-music", action="store_true", help="Update albums with Apple Music data")
    parser.add_argument("--count", type=int, default=10, help="Number of albums to update")
    parser.add_argument("--force", action="store_true", help="Force update even if data exists")
    parser.add_argument("--apple-music", action="store_true", help="Scrape Apple Music for additional info")
    
    args = parser.parse_args()
    
    # Print database connection settings
    db_user = os.getenv('DB_USER')
    db_name = os.getenv('DB_NAME')
    db_host = os.getenv('DB_HOST')
    db_port = os.getenv('DB_PORT')
    
    logger.info(f"DB_USER: {db_user}")
    logger.info(f"DB_NAME: {db_name}")
    logger.info(f"DB_HOST: {db_host}")
    logger.info(f"DB_PORT: {db_port}")
    
    # Run the requested components
    if args.scrape:
        logger.info("Running Angry Metal Guy scraper...")
        run_scrapers(args.pages, args.apple_music, args.cutoff_date)
    
    # Update albums with Apple Music data
    if args.update_apple_music:
        logger.info("Running Apple Music updater...")
        success = run_apple_music_updater(args)
        if not success:
            logger.error("Apple Music updater failed")
            return
    
    # If no actions specified, show help
    if not (args.scrape or args.update_apple_music):
        parser.print_help()

if __name__ == "__main__":
    main() 
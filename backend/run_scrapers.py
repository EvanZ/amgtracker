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

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load .env file before running any scripts
try:
    from dotenv import load_dotenv
    logger.info("Loading environment variables from .env file with override=True")
    load_dotenv(override=True)
    # Log database connection settings (from .env)
    logger.info("Database connection settings from environment:")
    logger.info(f"  DB_USER: {os.getenv('DB_USER', '(not set)')}")
    logger.info(f"  DB_NAME: {os.getenv('DB_NAME', '(not set)')}")
    logger.info(f"  DB_HOST: {os.getenv('DB_HOST', 'localhost')}")
    logger.info(f"  DB_PORT: {os.getenv('DB_PORT', '5432')}")
except ImportError:
    logger.warning("python-dotenv not installed. Using environment variables directly.")
    logger.info("Database connection will use environment variables or defaults")

def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(description='Metal Albums Scraper Runner')
    
    # Main commands
    parser.add_argument('--scrape', action='store_true', help='Scrape reviews from Angry Metal Guy')
    parser.add_argument('--update-apple-music', action='store_true', help='Update albums with Apple Music data')
    parser.add_argument('--download-artwork', action='store_true', help='Download artwork for albums with Apple Music data')
    parser.add_argument('--test-apple-music', action='store_true', help='Test Apple Music API connection')
    
    # Scraper options
    parser.add_argument('--pages', type=int, default=3, help='Number of pages to scrape (default: 3)')
    parser.add_argument('--cutoff-date', type=str, help='Only scrape reviews newer than this date (YYYY-MM-DD)')
    
    # Apple Music update options
    parser.add_argument('--id', type=int, help='Update a specific album by ID')
    parser.add_argument('--missing-only', action='store_true', help='Only update albums without Apple Music data')
    parser.add_argument('--limit', type=int, default=0, help='Limit the number of albums to process')
    parser.add_argument('--force', action='store_true', help='Force update even if album already has Apple Music data')
    parser.add_argument('--dry-run', action='store_true', help='Show what would be updated without making changes')
    
    return parser.parse_args()

def run_angrymetalguy_scraper(args):
    """Run the Angry Metal Guy scraper."""
    # Set environment variables for the scraper
    os.environ['SCRAPY_LIMIT_PAGES'] = str(args.pages)
    if args.cutoff_date:
        os.environ['SCRAPY_CUTOFF_DATE'] = args.cutoff_date
        logger.info(f"Set cutoff date: {args.cutoff_date}")
    
    try:
        # Add the project root to the Python path
        project_root = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        
        # Import the scraper
        from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
        
        # Import Scrapy components
        from scrapy.crawler import CrawlerProcess
        from scrapy.utils.project import get_project_settings
        
        # Set up Scrapy settings
        settings = get_project_settings()
        settings.update({
            'LOG_LEVEL': 'INFO',
            'USER_AGENT': 'Mozilla/5.0 (compatible; MetalAlbumsBot/1.0)',
            'ROBOTSTXT_OBEY': True,
            'DOWNLOAD_DELAY': 2.0,
            'CONCURRENT_REQUESTS': 1,
            'ITEM_PIPELINES': {'backend.scrapers.pipeline.MetalAlbumPipeline': 300}
        })
        
        logger.info(f"Starting Angry Metal Guy spider with pages={args.pages}, cutoff_date={args.cutoff_date}")
        
        # Create and run the crawler
        process = CrawlerProcess(settings)
        process.crawl(AngryMetalGuySpider)
        logger.info("Starting the Angry Metal Guy spider")
        process.start()
        logger.info("Angry Metal Guy spider finished")
        
    except Exception as e:
        logger.error(f"Error running Angry Metal Guy scraper: {e}")
        return False
    
    return True

def run_apple_music_updater(args):
    """Run the Apple Music updater."""
    try:
        # Construct the command with arguments
        cmd = ["python", "backend/update_with_apple_music.py"]
        
        if args.id:
            cmd.extend(["--id", str(args.id)])
        if args.missing_only:
            cmd.append("--missing-only")
        if args.limit > 0:
            cmd.extend(["--limit", str(args.limit)])
        if args.force:
            cmd.append("--force")
        if args.dry_run:
            cmd.append("--dry-run")
        
        # Just use the current environment variables without overriding
        env = os.environ.copy()
        
        # Run the command
        logger.info(f"Running: {' '.join(cmd)}")
        logger.info(f"Using database: {env.get('DB_NAME', 'metal_albums_db')}")
        subprocess.run(cmd, check=True, env=env)
        
    except subprocess.CalledProcessError as e:
        logger.error(f"Error running Apple Music updater: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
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
    """Main function to run the script."""
    args = parse_arguments()
    
    # If no command is specified, print help and exit
    if not (args.scrape or args.update_apple_music or args.download_artwork or args.test_apple_music):
        logger.error("No command specified. Please specify a command.")
        print(__doc__)
        return
    
    # Test Apple Music API connection
    if args.test_apple_music:
        logger.info("Testing Apple Music API connection...")
        success = test_apple_music_connection()
        if not success:
            logger.error("Apple Music API connection test failed")
            return
    
    # Scrape reviews from Angry Metal Guy
    if args.scrape:
        logger.info("Running Angry Metal Guy scraper...")
        success = run_angrymetalguy_scraper(args)
        if not success:
            logger.error("Angry Metal Guy scraper failed")
            return
    
    # Update albums with Apple Music data
    if args.update_apple_music:
        logger.info("Updating albums with Apple Music data...")
        success = run_apple_music_updater(args)
        if not success:
            logger.error("Apple Music update failed")
            return
    
    # Download artwork for albums
    if args.download_artwork:
        logger.info("Downloading artwork for albums...")
        success = run_artwork_downloader(args)
        if not success:
            logger.error("Artwork download failed")
            return
    
    logger.info("All tasks completed successfully!")

if __name__ == "__main__":
    main() 
#!/usr/bin/env python3
"""
Test script for the refactored scraper architecture.
This will run a small scrape operation and log the results.
"""

import os
import sys
import logging
import argparse
import traceback
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Make sure the current directory is in the path
current_dir = os.path.dirname(os.path.abspath(__file__))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

def run_test_scrape(page_count=1, cutoff_date=None, use_apple_music=False):
    """Run a test scrape with the refactored architecture."""
    try:
        # Import here to ensure path is set up correctly
        from backend.run_scrapers import run_scrapers
        
        logger.info("Starting test scrape with the refactored architecture")
        logger.info(f"Scraping {page_count} page{'s' if page_count > 1 else ''}")
        if cutoff_date:
            logger.info(f"Using cutoff date: {cutoff_date}")
        logger.info(f"Apple Music integration: {'enabled' if use_apple_music else 'disabled'}")
        
        # Run the scrapers with the specified parameters
        run_scrapers(scrape_count=page_count, scrape_apple_music=use_apple_music, cutoff_date=cutoff_date)
        
        logger.info("Test scrape completed successfully!")
        return True
    except Exception as e:
        logger.error(f"Test scrape failed: {e}")
        logger.error(traceback.format_exc())
        return False

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test the refactored scraper architecture")
    parser.add_argument("--pages", type=int, default=1, help="Number of pages to scrape")
    parser.add_argument("--cutoff-date", type=str, default="2025-01-01", 
                        help="Only scrape reviews newer than this date (YYYY-MM-DD)")
    parser.add_argument("--apple-music", action="store_true", 
                        help="Enable Apple Music integration for enriching album data")
    
    args = parser.parse_args()
    
    # Run the test
    success = run_test_scrape(args.pages, args.cutoff_date, args.apple_music)
    
    # Exit with appropriate code
    sys.exit(0 if success else 1) 
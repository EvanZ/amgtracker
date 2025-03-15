#!/usr/bin/env python3

import requests
import logging
import re
from bs4 import BeautifulSoup
from datetime import datetime
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)

# Test URLs
TEST_URLS = [
    "https://www.angrymetalguy.com/sadist-something-to-pierce-review/",
    "https://www.angrymetalguy.com/brainstorm-plague-of-rats-review/",
    "https://www.angrymetalguy.com/drugs-of-faith-asymmetrical-review/"
]

def extract_album_art_url(html_text, url):
    """Extract album art URL from HTML content."""
    soup = BeautifulSoup(html_text, 'html.parser')
    
    # Try different selectors for album art
    img_selectors = [
        'article .entry-content img',  # Main content images
        'article img.wp-post-image',   # Featured images
        '.article-featured-image img',  # Another featured image selector
        'article figure img'          # Images in figure elements
    ]
    
    for selector in img_selectors:
        images = soup.select(selector)
        if images:
            # Typically the first image is the album cover
            src = images[0].get('src')
            if src:
                logger.info(f"Album art URL from selector '{selector}': {src}")
                return src
                
    # If we can't find a suitable image, try to find any image in the article
    all_images = soup.select('article img')
    if all_images:
        src = all_images[0].get('src')
        if src:
            logger.info(f"Album art URL from any image: {src}")
            return src
            
    # If all else fails, return None
    logger.warning(f"No album art URL found for {url}")
    return None

def process_review(url):
    """Process a single review URL."""
    logger.info(f"Testing album art extraction on {url}")
    
    try:
        # Fetch the review page
        response = requests.get(url)
        if response.status_code != 200:
            logger.error(f"Failed to fetch {url}: {response.status_code}")
            return None
        
        logger.info(f"Successfully fetched page with status code {response.status_code}")
        
        # Extract album art URL
        album_art_url = extract_album_art_url(response.text, url)
        
        # Parse the HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract title
        title = soup.select_one('h1.entry-title').get_text() if soup.select_one('h1.entry-title') else None
        logger.info(f"Title: {title}")
        
        # Create result object
        result = {
            'url': url,
            'title': title,
            'album_art_url': album_art_url
        }
        
        return result
    
    except Exception as e:
        logger.error(f"Error processing {url}: {e}")
        return None

def main():
    logger.info("Starting test of album art extraction")
    
    results = []
    for url in TEST_URLS:
        result = process_review(url)
        if result:
            results.append(result)
    
    # Print results in a formatted way
    logger.info("\n" + "="*80)
    logger.info("ALBUM ART EXTRACTION RESULTS:")
    logger.info("="*80)
    
    for result in results:
        logger.info(f"URL: {result['url']}")
        logger.info(f"TITLE: {result['title']}")
        logger.info(f"ALBUM ART URL: {result['album_art_url']}")
        logger.info("-"*80)
    
    # Write to a JSON file for reference
    with open(f'album_art_extraction_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    logger.info("Test completed. Results saved to JSON file.")

if __name__ == "__main__":
    main() 
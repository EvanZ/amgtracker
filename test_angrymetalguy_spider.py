#!/usr/bin/env python
import os
import sys
import logging
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
import scrapy
from scrapy.http import TextResponse, Request

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

def main():
    """Test the Angry Metal Guy spider with mock responses."""
    logger.info("Testing Angry Metal Guy spider")
    
    # Create a spider instance
    spider = AngryMetalGuySpider()
    
    # Create a mock HTML response that includes the "Releases Worldwide" text
    body = '''\
    <html>
    <head><title>Test Page</title></head>
    <body>
        <h1 class='entry-title'>Band Name – Album Name Review</h1>
        <span class='uppercase'>
            <a href='/category/reviews/'>Reviews</a>, 
            <a href='/tag/thrash-metal/'>Thrash Metal</a>
        </span>
        <div class='entry-content'>
            <p>Some review text</p>
            <p>More text</p>
            <p>Rating: 4.0/5.0</p>
            <p>Label: Test Label</p>
            <p>Releases Worldwide: March 7th, 2025</p>
        </div>
    </body>
    </html>
    '''
    
    # Create the mock response using the Request class
    url = 'https://example.com'
    request = Request(url=url, meta={'review_url': url})
    response = TextResponse(url=url, body=body.encode('utf-8'), encoding='utf-8', request=request)
    
    # Process the response with the spider
    logger.info("Processing mock response")
    results = list(spider.parse_review(response))
    
    # Print the results
    if results:
        for item in results:
            logger.info(f'Band: {item["band_name"]}')
            logger.info(f'Album: {item["album_name"]}')
            logger.info(f'Genre: {item["genre"]}')
            logger.info(f'Release Date: {item["release_date"]}')
            logger.info(f'Label: {item["label"]}')
    else:
        logger.info("No results returned from spider")
    
    return 0

if __name__ == "__main__":
    main() 
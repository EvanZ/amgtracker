#!/usr/bin/env python
import os
import sys
import json
import logging
import datetime
import requests
import re
from bs4 import BeautifulSoup
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# Add the backend directory to the path so we can import the spider
backend_dir = Path(__file__).resolve().parent / 'backend'
sys.path.append(str(backend_dir))
from scrapers.angrymetalguy_spider import AngryMetalGuySpider

# Sample reviews to test
SAMPLE_REVIEWS = [
    "https://www.angrymetalguy.com/devin-townsend-lightwork-review/",
    "https://www.angrymetalguy.com/warbringer-weapons-of-tomorrow-review/",
    "https://www.angrymetalguy.com/ghost-impera-review/"
]

class MockResponse:
    """Mock a scrapy response object for testing."""
    def __init__(self, url, html_content):
        self.url = url
        self.text = html_content
        self.content = html_content.encode('utf-8')
        self.meta = {}
        
    def css(self, selector):
        """Implement a simplified css selector."""
        soup = BeautifulSoup(self.text, 'html.parser')
        if 'title::text' in selector:
            return MockSelector([soup.title.string] if soup.title else [])
        elif 'h1.entry-title::text' in selector:
            h1 = soup.find('h1', class_='entry-title')
            return MockSelector([h1.get_text()] if h1 else [])
        elif 'div.entry-content p' in selector:
            paragraphs = soup.select('div.entry-content p')
            return [MockElement(p) for p in paragraphs]
        elif 'meta[property="article:published_time"]::attr(content)' in selector:
            meta = soup.find('meta', property='article:published_time')
            return MockSelector([meta['content']] if meta and meta.has_attr('content') else [])
        elif 'meta[property="article:author"]::attr(content)' in selector:
            meta = soup.find('meta', property='article:author')
            return MockSelector([meta['content']] if meta and meta.has_attr('content') else [])
        elif 'span.author::text' in selector:
            span = soup.find('span', class_='author')
            return MockSelector([span.get_text()] if span else [])
        elif '.tags a::text' in selector:
            tags = soup.select('.tags a')
            return MockSelector([tag.get_text() for tag in tags])
        elif 'div.entry-content img::attr(src)' in selector:
            img = soup.select_one('div.entry-content img')
            return MockSelector([img['src']] if img and img.has_attr('src') else [])
        elif 'div.rating, span.rating, span.rating-value' in selector:
            rating_elem = soup.select_one('div.rating, span.rating, span.rating-value')
            return MockSelector([rating_elem.get_text()] if rating_elem else [])
        elif 'a.next.page-numbers::attr(href)' in selector:
            next_page = soup.select_one('a.next.page-numbers')
            return MockSelector([next_page['href']] if next_page and next_page.has_attr('href') else [])
        else:
            return MockSelector([])

class MockSelector:
    """Mock a scrapy selector result."""
    def __init__(self, items):
        self.items = items
        
    def get(self):
        return self.items[0] if self.items else None
        
    def getall(self):
        return self.items
        
    def xpath(self, selector):
        """Support for xpath method that returns the same selector for chaining."""
        return self

class MockElement:
    """Mock a scrapy element."""
    def __init__(self, element):
        self.element = element
        
    def xpath(self, selector):
        """Implement a simplified xpath selector that just returns the text."""
        if 'string()' in selector:
            return MockSelector([self.element.get_text()])
        return MockSelector([])

def fetch_review(url):
    """Fetch a review from the URL and return a mock scrapy response."""
    logger.info(f"Fetching review: {url}")
    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
    
    try:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        return MockResponse(url, response.text)
    except Exception as e:
        logger.error(f"Error fetching {url}: {e}")
        return None

def test_spider():
    """Test the AngryMetalGuySpider with our sample reviews."""
    spider = AngryMetalGuySpider()
    results = []
    
    for url in SAMPLE_REVIEWS:
        mock_response = fetch_review(url)
        if mock_response:
            mock_response.meta['review_url'] = url
            
            # Debug print for label/genre extraction
            soup = BeautifulSoup(mock_response.text, 'html.parser')
            paragraphs = soup.select('div.entry-content p')
            logger.info(f"Looking for metadata in {len(paragraphs)} paragraphs")
            
            for i, p in enumerate(paragraphs[:5]):
                text = p.get_text()
                logger.info(f"Paragraph {i}: {text[:50]}...")
                
                # Check for label
                label_match = re.search(r'label:?\s*([^,.;|]+)', text, re.IGNORECASE)
                if label_match:
                    logger.info(f"Found potential label: {label_match.group(1).strip()}")
                    
                # Check for genre
                genre_match = re.search(r'genre:?\s*([^,.;|]+)', text, re.IGNORECASE)
                if genre_match:
                    logger.info(f"Found potential genre: {genre_match.group(1).strip()}")
            
            # Process the review with the spider
            album_data = next(spider.parse_review(mock_response))
            if album_data:
                # Convert datetime objects to strings for JSON serialization
                for review in album_data.get('reviews', []):
                    if isinstance(review.get('review_date'), datetime.date):
                        review['review_date'] = review['review_date'].isoformat()
                
                results.append(album_data)
                logger.info(f"Processed review: {url}")
                logger.info(f"Band: {album_data.get('band_name')}, Album: {album_data.get('album_name')}")
                logger.info(f"Author: {album_data.get('reviews', [{}])[0].get('author')}")
                logger.info(f"Genre: {album_data.get('genre')}")
                logger.info(f"Label: {album_data.get('label', 'Not Found')}")
                logger.info(f"Release Date: {album_data.get('release_date')}")
                logger.info(f"Rating: {album_data.get('reviews', [{}])[0].get('rating')}")
                logger.info("-" * 50)
    
    # Save results to JSON
    if results:
        os.makedirs("test_output", exist_ok=True)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join("test_output", f"angrymetalguy_final_test_{timestamp}.json")
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
            
        logger.info(f"Results saved to {output_file}")
        
        # Verify the saved data
        with open(output_file, 'r', encoding='utf-8') as f:
            saved_data = json.load(f)
            
        logger.info(f"Saved {len(saved_data)} reviews.")
        for i, album in enumerate(saved_data):
            logger.info(f"Album {i+1}: {album.get('band_name')} - {album.get('album_name')}")
            logger.info(f"  Author: {album.get('reviews', [{}])[0].get('author')}")
            logger.info(f"  Genre: {album.get('genre')}")
            logger.info(f"  Label: {album.get('label', 'Not Found')}")
            logger.info(f"  Release Date: {album.get('release_date')}")
    else:
        logger.warning("No reviews were processed successfully.")

if __name__ == "__main__":
    test_spider()
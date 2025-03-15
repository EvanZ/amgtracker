import requests
import logging
import re
from bs4 import BeautifulSoup
import json
import sys
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)

# Test URLs
TEST_URLS = [
    "https://www.angrymetalguy.com/sadist-something-to-pierce-review/",
    "https://www.angrymetalguy.com/brainstorm-plague-of-rats-review/",
    "https://www.angrymetalguy.com/drugs-of-faith-asymmetrical-review/"
]

def extract_band_and_album(title):
    """Extract band name and album name from title."""
    match = re.match(r"(.+?)\s*[–-]\s*(.+?)\s*(?:Review)?$", title)
    if match:
        band_name = match.group(1).strip()
        album_name = match.group(2).strip()
        return band_name, album_name
    return None, None

def extract_genre_from_text(text):
    """Extract genre information from review text."""
    if not text:
        return []

    # Define common metal genres that we want to extract
    metal_genres = [
        'death metal', 'black metal', 'doom metal', 'thrash metal', 'heavy metal',
        'power metal', 'progressive metal', 'folk metal', 'gothic metal', 'symphonic metal',
        'industrial metal', 'sludge metal', 'stoner metal', 'groove metal', 'djent',
        'metalcore', 'deathcore', 'grindcore', 'post-metal', 'nu-metal', 'avant-garde metal',
        'tech death', 'technical death metal', 'melodic death metal', 'melodeath',
        'blackened death metal', 'atmospheric black metal', 'raw black metal', 'dsbm',
        'funeral doom', 'death doom', 'drone metal', 'speed metal', 'nwobhm',
        'crossover thrash', 'blackened thrash', 'traditional heavy metal', 'prog metal',
        'extreme metal', 'brutal death metal', 'slam', 'mathcore', 'post-hardcore',
        'hardcore', 'crust punk', 'goregrind', 'pornogrind', 'brutal death', 'viking metal',
        'pagan metal', 'black\'n\'roll', 'blackgaze', 'shoegaze metal', 'ambient black metal',
        'melodic black metal', 'blackened doom', 'funeral doom metal', 'epic doom metal',
        'traditional doom', 'stoner doom', 'sludge', 'progressive', 'technical', 'avant-garde'
    ]

    found_genres = []
    
    # For each genre, check if it appears as a standalone term
    for genre in metal_genres:
        # Create a regex pattern that matches the genre when it's a standalone term
        pattern = r'\b' + re.escape(genre) + r'\b'
        
        matches = re.findall(pattern, text.lower())
        if matches:
            logger.debug(f"Found genre: {genre} (matches: {matches})")
            found_genres.append(genre)
    
    # Remove duplicates while preserving order
    unique_genres = []
    for genre in found_genres:
        if genre not in unique_genres:
            unique_genres.append(genre)
    
    return unique_genres

def extract_rating(html_text):
    """Extract rating from HTML."""
    soup = BeautifulSoup(html_text, 'html.parser')
    
    # Method 1: Direct CSS selectors
    rating_elem = soup.select_one('div.rating, span.rating, span.rating-value')
    if rating_elem:
        rating_text = rating_elem.get_text()
        rating_match = re.search(r'(\d+\.?\d*)', rating_text)
        if rating_match:
            return float(rating_match.group(1))
    
    # Method 2: Look for ratings in review text
    for p in soup.find_all('p'):
        text = p.get_text()
        # Common rating patterns
        rating_patterns = [
            r'(\d+\.?\d*)\s*\/\s*5\.?0?',      # e.g., "4.5/5" or "4 / 5.0"
            r'score:?\s*(\d+\.?\d*)',          # e.g., "Score: 4.0"
            r'rating:?\s*(\d+\.?\d*)',         # e.g., "Rating: 3.5"
            r'(\d+\.?\d*)/5(?:\.0)?\s+overwhelming',  # e.g., "4.0/5.0 Overwhelming"
            r'([0-9](?:\.[0-9])?)(?:\s+out\s+of|\s*/\s*)5'  # e.g., "3 out of 5" or "3/5"
        ]
        
        for pattern in rating_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return float(match.group(1))
                except ValueError:
                    continue
    
    # Try to find rating images (sometimes they use images for ratings)
    rating_img = soup.select_one('img[src*="rating"], img[alt*="rating"]')
    if rating_img:
        alt_text = rating_img.get('alt', '')
        src_text = rating_img.get('src', '')
        
        # Check alt text for rating
        alt_match = re.search(r'(\d+\.?\d*)', alt_text)
        if alt_match:
            return float(alt_match.group(1))
            
        # Check src path for rating
        src_match = re.search(r'(\d+\.?\d*)', src_text)
        if src_match:
            return float(src_match.group(1))
    
    return None

def process_review(url):
    """Process a single review URL."""
    logger.info(f"Testing on {url}")
    
    try:
        # Fetch the review page
        response = requests.get(url)
        if response.status_code != 200:
            logger.error(f"Failed to fetch {url}: {response.status_code}")
            return None
        
        logger.info(f"Successfully fetched page with status code {response.status_code}")
        
        # Parse the HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract title
        title = soup.select_one('h1.entry-title').get_text() if soup.select_one('h1.entry-title') else None
        
        # Extract band name and album name
        band_name, album_name = extract_band_and_album(title) if title else (None, None)
        logger.info(f"Title: {title}")
        logger.info(f"Band: {band_name}, Album: {album_name}")
        
        # Extract the article content
        article = soup.find('article')
        if not article:
            logger.error("Could not find article content")
            return None
        
        # Extract the review text
        paragraphs = article.find_all('p')
        review_text = ' '.join([p.get_text() for p in paragraphs])
        
        logger.info(f"Extracted {len(review_text)} characters of review text")
        
        # Extract genres
        genres = extract_genre_from_text(review_text)
        genre_str = ', '.join(genres) if genres else None
        
        logger.info(f"Extracted genres: {genre_str}")
        
        # Extract rating
        rating = extract_rating(response.text)
        logger.info(f"Rating: {rating}")
        
        # Create result object
        result = {
            'url': url,
            'band_name': band_name,
            'album_name': album_name,
            'genres': genres,
            'genre_str': genre_str,
            'rating': rating
        }
        
        return result
    
    except Exception as e:
        logger.error(f"Error processing {url}: {e}")
        return None

def main():
    logger.info("Starting test of genre extraction")
    
    results = []
    for url in TEST_URLS:
        result = process_review(url)
        if result:
            results.append(result)
    
    # Print results in a formatted way
    logger.info("\n" + "="*80)
    logger.info("EXTRACTION RESULTS:")
    logger.info("="*80)
    
    for result in results:
        logger.info(f"URL: {result['url']}")
        logger.info(f"BAND: {result['band_name']}")
        logger.info(f"ALBUM: {result['album_name']}")
        logger.info(f"GENRES: {result['genre_str']}")
        logger.info(f"RATING: {result['rating']}")
        logger.info("-"*80)
    
    # Write to a JSON file for reference
    with open(f'genre_extraction_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    logger.info("Test completed. Results saved to JSON file.")

if __name__ == "__main__":
    main() 
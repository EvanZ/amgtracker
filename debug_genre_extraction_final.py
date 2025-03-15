import logging
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)

# URL of a review to test
TEST_URL = "https://www.angrymetalguy.com/sadist-something-to-pierce-review/"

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
    
    logger.debug("Looking for genres in text")
    
    # Print the first 500 characters of the text for debugging
    logger.debug(f"Text sample: {text[:500]}...")
    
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
    
    logger.debug(f"Found genres: {unique_genres}")
    return unique_genres

def main():
    logger.info(f"Testing genre extraction on {TEST_URL}")
    
    # Fetch the review page
    response = requests.get(TEST_URL)
    if response.status_code != 200:
        logger.error(f"Failed to fetch {TEST_URL}: {response.status_code}")
        return
    
    logger.info(f"Successfully fetched page with status code {response.status_code}")
    
    # Parse the HTML
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Extract the article content
    article = soup.find('article')
    if not article:
        logger.error("Could not find article content")
        return
    
    # Extract the review text
    paragraphs = article.find_all('p')
    review_text = ' '.join([p.get_text() for p in paragraphs])
    
    logger.info(f"Extracted {len(review_text)} characters of review text")
    
    # Extract genres
    genres = extract_genre_from_text(review_text)
    
    logger.info(f"Final extracted genres: {genres}")

if __name__ == "__main__":
    main() 
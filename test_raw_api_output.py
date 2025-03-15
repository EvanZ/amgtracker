#!/usr/bin/env python3

import sys
import json
import logging
import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def get_album_raw_data(album_id):
    """Fetch album details directly from the API and print raw output."""
    try:
        # Assuming API is running on localhost:8000
        api_url = f"http://localhost:8000/albums/{album_id}"
        logger.info(f"Requesting from API: {api_url}")
        
        response = requests.get(api_url)
        
        if response.status_code != 200:
            logger.error(f"API returned error status code: {response.status_code}")
            logger.error(f"Response text: {response.text}")
            return None
        
        # Print the raw response text
        logger.info("Raw response text:")
        print(response.text)
        
        # Parse as JSON and print formatted
        data = response.json()
        logger.info("Parsed JSON data:")
        print(json.dumps(data, indent=2))
        
        # Check for specific fields
        logger.info("Checking for Apple Music fields:")
        logger.info(f"apple_music_id in response: {'apple_music_id' in data}")
        logger.info(f"embed_code in response: {'embed_code' in data}")
        
        return data
    except Exception as e:
        logger.error(f"Error requesting from API: {e}")
        return None

if __name__ == "__main__":
    # Default to album ID 2252 (Nite) or use command line argument
    album_id = 2252
    if len(sys.argv) > 1:
        album_id = int(sys.argv[1])
    
    logger.info(f"Testing API for album ID: {album_id}")
    get_album_raw_data(album_id) 
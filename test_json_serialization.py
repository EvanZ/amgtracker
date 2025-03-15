#!/usr/bin/env python
import os
import json
import logging
import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

def main():
    """Test JSON serialization with sample data."""
    # Create test output directory if it doesn't exist
    os.makedirs("test_output", exist_ok=True)
    
    # Create sample data with the fields we're having trouble with
    test_data = [
        {
            "url": "https://www.angrymetalguy.com/devin-townsend-lightwork-review/",
            "band_name": "Devin Townsend",
            "album_name": "Lightwork",
            "author": "GardensTale",
            "publication_date": "2022-11-05",
            "release_date": "2022-11-04",  # Test this field
            "genre": "Progressive Rock",    # Test this field
            "label": "InsideOut Music",     # Test this field
            "rating": 4.0,
            "album_art_url": "https://www.angrymetalguy.com/wp-content/uploads/2022/11/Cover-500x500.jpg",
            "songs": [],
            "review_text_length": 4272
        },
        {
            "url": "https://www.angrymetalguy.com/warbringer-weapons-of-tomorrow-review/",
            "band_name": "Warbringer",
            "album_name": "Weapons of Tomorrow",
            "author": "Steel Druhm",
            "publication_date": "2020-04-24",
            "release_date": "2020-04-24",   # Test this field
            "genre": "Thrash Metal",        # Test this field
            "label": "Napalm",              # Test this field
            "rating": 8.0,
            "album_art_url": "https://www.angrymetalguy.com/wp-content/uploads/2020/04/Warbringer_Weapons-of-Tomorrow-300x300.jpg",
            "songs": [],
            "review_text_length": 4922
        },
        {
            "url": "https://www.angrymetalguy.com/ghost-impera-review/",
            "band_name": "Ghost",
            "album_name": "IMPERA",
            "author": "Felagund",
            "publication_date": "2022-03-21",
            "release_date": "2022-03-11",   # Test this field
            "genre": "Occult Rock",         # Test this field
            "label": "Loma Vista Recordings", # Test this field
            "rating": 7.0,
            "album_art_url": "https://www.angrymetalguy.com/wp-content/uploads/2022/03/a1585235061_10.jpg",
            "songs": [],
            "review_text_length": 4585
        }
    ]
    
    # Log the data before serialization
    for i, item in enumerate(test_data):
        logger.info(f"Item {i} before serialization:")
        logger.info(f"  release_date: {item.get('release_date')}")
        logger.info(f"  genre: {item.get('genre')}")
        logger.info(f"  label: {item.get('label')}")
    
    # Save to JSON file
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_file = os.path.join("test_output", f"test_json_serialization_{timestamp}.json")
    
    with open(output_file, 'w') as f:
        json.dump(test_data, f, indent=2)
    logger.info(f"Test data saved to {os.path.abspath(output_file)}")
    
    # Read back and verify
    with open(output_file, 'r') as f:
        saved_data = json.load(f)
    
    logger.info("Data read back from file:")
    for i, item in enumerate(saved_data):
        logger.info(f"Item {i} after serialization:")
        logger.info(f"  release_date: {item.get('release_date')}")
        logger.info(f"  genre: {item.get('genre')}")
        logger.info(f"  label: {item.get('label')}")

if __name__ == "__main__":
    main() 
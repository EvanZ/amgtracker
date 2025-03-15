import os
import sys
import datetime
import logging

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

try:
    import requests
    # Try to send a request to the API
    response = requests.get('http://localhost:8000/albums')
    if response.status_code == 200:
        data = response.json()
        logger.info(f"API is working. {len(data['items'])} albums found")
        logger.info(f"Data: {data}")
    else:
        logger.error(f"API returned {response.status_code}: {response.text}")
except Exception as e:
    logger.error(f"Error checking API: {str(e)}")

# Let's also check database directly
try:
    # Import database module
    from src.db.database import db, Base, engine, Album
    
    # Create all tables
    Base.metadata.create_all(engine)
    
    # Check if DB has tables
    tables = db.list_tables()
    logger.info(f"Tables in database: {tables}")
    
    # Check if we have albums
    albums = db.get_albums()
    logger.info(f"Found {len(albums)} albums in database")
    
    # If no albums, add some sample data
    if len(albums) == 0:
        logger.info("Adding sample album data to database")
        
        # Sample data
        sample_albums = [
            {
                "band_name": "Exhumed", 
                "album_name": "Morbid Sphere", 
                "release_date": datetime.date(2023, 10, 13), 
                "album_art_url": "https://f4.bcbits.com/img/a1409748190_10.jpg", 
                "genre": "Death Metal"
            },
            {
                "band_name": "Obituary", 
                "album_name": "The End of Everything", 
                "release_date": datetime.date(2023, 9, 15), 
                "album_art_url": "https://f4.bcbits.com/img/a0271728072_10.jpg", 
                "genre": "Death Metal"
            },
            {
                "band_name": "Death", 
                "album_name": "Spiritual Healing", 
                "release_date": datetime.date(1990, 2, 16), 
                "album_art_url": "https://f4.bcbits.com/img/a1198446253_10.jpg", 
                "genre": "Death Metal"
            },
            {
                "band_name": "Meshuggah", 
                "album_name": "The Nihilist", 
                "release_date": datetime.date(2023, 10, 27), 
                "album_art_url": "https://i.scdn.co/image/ab67616d0000b27399c2d501c3cd92ae8c136c92", 
                "genre": "Technical Metal"
            },
            {
                "band_name": "Mastodon", 
                "album_name": "Remission", 
                "release_date": datetime.date(2002, 5, 28), 
                "album_art_url": "https://f4.bcbits.com/img/a1299017126_10.jpg", 
                "genre": "Progressive Metal"
            }
        ]
        
        for album_data in sample_albums:
            db.add_album(album_data)
            
        logger.info(f"Added {len(sample_albums)} sample albums to database")
        
except Exception as e:
    logger.error(f"Database error: {str(e)}") 
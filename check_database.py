#!/usr/bin/env python3
import logging
import sys
from src.db.database import db, using_postgres, engine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_database_tables():
    """Check if all required tables exist in the database."""
    try:
        # List all tables in the database
        inspector = db.list_tables()
        
        logger.info(f"Using database type: {'PostgreSQL' if using_postgres else 'SQLite'}")
        logger.info(f"Tables in database: {', '.join(inspector)}")
        
        # Check for required tables
        required_tables = ['albums', 'songs', 'reviews', 'genres', 'album_genres']
        missing_tables = [table for table in required_tables if table not in inspector]
        
        if missing_tables:
            logger.warning(f"Missing tables: {', '.join(missing_tables)}")
            logger.info("Creating missing tables...")
            
            # Force create all tables
            from src.db.database import Base
            Base.metadata.create_all(engine)
            
            # Check again
            inspector = db.list_tables()
            logger.info(f"Tables after creation: {', '.join(inspector)}")
        else:
            logger.info("All required tables exist!")
        
        return True
    except Exception as e:
        logger.error(f"Error checking database tables: {e}")
        return False

def check_basic_operations():
    """Check if basic database operations work."""
    try:
        # Try to get all albums (should work even if empty)
        albums = db.get_albums(limit=5)
        logger.info(f"Successfully queried albums. Found {len(albums)} albums.")
        
        # Try to count albums
        count = db.count_albums()
        logger.info(f"Total album count: {count}")
        
        # Try to get review sources
        sources = db.get_review_sources()
        logger.info(f"Review sources: {sources}")
        
        # Get genres
        genres = db.get_all_genres()
        logger.info(f"Found {len(genres)} genres")
        
        return True
    except Exception as e:
        logger.error(f"Error performing basic database operations: {e}")
        return False

def create_test_data():
    """Create a test album with songs and reviews if the database is empty."""
    try:
        # Check if we already have albums
        if db.count_albums() > 0:
            logger.info("Database already has data, skipping test data creation.")
            return True
        
        logger.info("Creating test album data...")
        
        # Create a test album
        test_album = {
            "band_name": "Test Band",
            "album_name": "Test Album",
            "release_date": "2023-01-01",
            "genre": "Heavy Metal, Progressive Metal",
            "genres": ["Heavy Metal", "Progressive Metal"]
        }
        
        album_data = db.add_album(test_album)
        album_id = album_data["id"]
        logger.info(f"Created test album with ID {album_id}")
        
        # Add some songs
        for i in range(1, 6):
            song_data = {
                "album_id": album_id,
                "track_number": i,
                "disc_number": 1,
                "title": f"Test Song {i}",
                "duration": 180000 + (i * 30000)  # 3:00 to 5:30 in milliseconds
            }
            db.add_song(song_data)
        
        # Add a review
        review_data = {
            "album_id": album_id,
            "source": "Test Source",
            "author": "Test Reviewer",
            "rating": 8.5,
            "review_text": "This is a test review for a test album.",
            "review_url": "http://example.com/test-review",
            "review_date": "2023-01-10"
        }
        db.add_review(review_data)
        
        logger.info("Test data created successfully!")
        return True
    except Exception as e:
        logger.error(f"Error creating test data: {e}")
        return False

if __name__ == "__main__":
    logger.info("Checking database status...")
    
    if not check_database_tables():
        logger.error("Database table check failed.")
        sys.exit(1)
    
    if not check_basic_operations():
        logger.error("Basic database operations failed.")
        sys.exit(1)
    
    if not create_test_data():
        logger.error("Test data creation failed.")
        sys.exit(1)
    
    logger.info("Database check completed successfully!")
    logger.info(f"Using {'PostgreSQL' if using_postgres else 'SQLite'} database.")
    if not using_postgres:
        logger.info("SQLite is being used as a fallback. You can switch to PostgreSQL later by fixing the connection issues.") 
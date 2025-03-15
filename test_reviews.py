#!/usr/bin/env python3
"""
Script to test that reviews are being correctly stored in the database.
"""

import os
import sys
import logging
import psycopg2
import psycopg2.extras

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def get_db_connection():
    """Get a connection to the database."""
    # Use the same database URL as in src/db/database.py
    db_url = "postgresql://localhost/metal_albums_db"
    
    try:
        conn = psycopg2.connect(db_url)
        conn.autocommit = True
        return conn
    except Exception as e:
        logger.error(f"Error connecting to database: {e}")
        sys.exit(1)

def main():
    """Check the database for reviews."""
    conn = get_db_connection()
    cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    try:
        # First, let's check the schema of the reviews table
        cursor.execute("""
            SELECT column_name
            FROM information_schema.columns
            WHERE table_name = 'reviews'
        """)
        
        columns = [row['column_name'] for row in cursor.fetchall()]
        logger.info(f"Reviews table columns: {columns}")
        
        # Now query for Angry Metal Guy reviews with the correct columns
        cursor.execute("""
            SELECT r.id, a.band_name, a.album_name, a.genre, r.rating, r.author, r.review_url, r.review_date
            FROM reviews r
            JOIN albums a ON r.album_id = a.id
            WHERE r.source = 'Angry Metal Guy'
            LIMIT 10
        """)
        
        reviews = cursor.fetchall()
        
        if not reviews:
            logger.warning("No Angry Metal Guy reviews found in database!")
        else:
            logger.info(f"Found {len(reviews)} Angry Metal Guy reviews:")
            for review in reviews:
                logger.info(f"  {review['band_name']} - {review['album_name']}")
                logger.info(f"    Genre: {review['genre']}")
                logger.info(f"    Rating: {review['rating']}")
                logger.info(f"    Author: {review['author']}")
                logger.info(f"    URL: {review['review_url']}")
                logger.info(f"    Date: {review['review_date']}")
                logger.info("")
        
        # Check for reviews from other sources
        cursor.execute("""
            SELECT r.source, COUNT(*) as count
            FROM reviews r
            GROUP BY r.source
        """)
        
        sources = cursor.fetchall()
        if sources:
            logger.info("Review counts by source:")
            for source in sources:
                logger.info(f"  {source['source']}: {source['count']} reviews")
        
        return len(reviews) > 0
        
    except Exception as e:
        logger.error(f"Error: {e}")
        return False
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    main()

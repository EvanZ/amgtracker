#!/usr/bin/env python3

import logging
import os
import json
import psycopg2
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)

# Database connection
db_url = "postgresql://localhost/metal_albums_db"

# Test review data
TEST_REVIEWS = [
    {
        "band_name": "Sadist",
        "album_name": "Something to Pierce",
        "genre": "death metal, progressive, technical",
        "rating": 3.0,
        "author": "Dolphin Whisperer",
        "review_date": "2025-03-07",
        "review_url": "https://www.angrymetalguy.com/sadist-something-to-pierce-review/",
    },
    {
        "band_name": "Brainstorm",
        "album_name": "Plague of Rats",
        "genre": "death metal, heavy metal",
        "rating": 3.5,
        "author": "Steel Druhm",
        "review_date": "2025-02-25",
        "review_url": "https://www.angrymetalguy.com/brainstorm-plague-of-rats-review/",
    },
    {
        "band_name": "Drugs of Faith",
        "album_name": "Asymmetrical",
        "genre": "grindcore, hardcore",
        "rating": 2.5,
        "author": "El Cuervo",
        "review_date": "2025-02-19",
        "review_url": "https://www.angrymetalguy.com/drugs-of-faith-asymmetrical-review/",
    }
]

def add_test_reviews():
    """Add test reviews to the database."""
    logger.info("Connecting to database...")
    try:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        
        for review_data in TEST_REVIEWS:
            band_name = review_data["band_name"]
            album_name = review_data["album_name"]
            genre = review_data["genre"]
            rating = review_data["rating"]
            author = review_data["author"]
            review_date = review_data["review_date"]
            review_url = review_data["review_url"]
            
            logger.info(f"Adding review for {band_name} - {album_name}")
            
            # First, check if the album already exists
            cur.execute(
                "SELECT id FROM albums WHERE band_name = %s AND album_name = %s",
                (band_name, album_name)
            )
            album_result = cur.fetchone()
            
            album_id = None
            if album_result:
                album_id = album_result[0]
                logger.info(f"Album already exists with ID: {album_id}")
                
                # Update the genre since we have better info now
                cur.execute(
                    "UPDATE albums SET genre = %s WHERE id = %s",
                    (genre, album_id)
                )
            else:
                # Add the album
                cur.execute(
                    """
                    INSERT INTO albums 
                    (band_name, album_name, genre, created_at, updated_at) 
                    VALUES (%s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (band_name, album_name, genre, datetime.now(), datetime.now())
                )
                album_id = cur.fetchone()[0]
                logger.info(f"Created new album with ID: {album_id}")
            
            # Next, check if the review already exists
            cur.execute(
                "SELECT id FROM reviews WHERE album_id = %s AND source = %s",
                (album_id, "Angry Metal Guy")
            )
            review_result = cur.fetchone()
            
            if review_result:
                review_id = review_result[0]
                logger.info(f"Review already exists with ID: {review_id}")
                
                # Update the review with our improved data
                cur.execute(
                    """
                    UPDATE reviews 
                    SET rating = %s, author = %s, review_date = %s, updated_at = %s
                    WHERE id = %s
                    """,
                    (rating, author, review_date, datetime.now(), review_id)
                )
            else:
                # Add the review
                cur.execute(
                    """
                    INSERT INTO reviews 
                    (album_id, source, author, rating, review_url, review_date, created_at, updated_at) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (album_id, "Angry Metal Guy", author, rating, review_url, review_date, datetime.now(), datetime.now())
                )
                review_id = cur.fetchone()[0]
                logger.info(f"Created new review with ID: {review_id}")
            
            conn.commit()
            logger.info(f"Successfully added/updated review for {band_name} - {album_name}")
        
        logger.info("Test reviews added successfully!")
        
    except Exception as e:
        logger.error(f"Error adding test reviews: {e}")
        if 'conn' in locals() and conn:
            conn.rollback()
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    add_test_reviews() 
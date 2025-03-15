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

# Database connection details
db_url = os.environ.get('DATABASE_URL')
if not db_url:
    # Use the same URL as defined in the project
    db_url = "postgresql://localhost/metal_albums_db"

# Manually specified genre updates (based on our test script results)
GENRE_UPDATES = [
    {
        "band_name": "Sadist",
        "album_name": "Something to Pierce",
        "genre": "death metal, progressive, technical"
    },
    {
        "band_name": "Brainstorm",
        "album_name": "Plague of Rats",
        "genre": "death metal, heavy metal"
    },
    {
        "band_name": "Drugs of Faith",
        "album_name": "Asymmetrical",
        "genre": "grindcore, hardcore"
    }
]

def update_genres():
    """Update genres for existing Angry Metal Guy reviews."""
    logger.info("Connecting to database...")
    try:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        
        for update in GENRE_UPDATES:
            band_name = update["band_name"]
            album_name = update["album_name"]
            genre = update["genre"]
            
            logger.info(f"Updating genre for {band_name} - {album_name} to '{genre}'")
            
            # First, get the album ID
            cur.execute(
                "SELECT id FROM albums WHERE band_name = %s AND album_name = %s",
                (band_name, album_name)
            )
            result = cur.fetchone()
            
            if result:
                album_id = result[0]
                logger.info(f"Found album ID: {album_id}")
                
                # Update the genre in the albums table
                cur.execute(
                    "UPDATE albums SET genre = %s WHERE id = %s",
                    (genre, album_id)
                )
                
                # Commit the update
                conn.commit()
                logger.info(f"Successfully updated genre for {band_name} - {album_name}")
            else:
                logger.warning(f"Album not found: {band_name} - {album_name}")
        
        # Report success
        logger.info("Genre updates completed successfully!")
        
    except Exception as e:
        logger.error(f"Error updating genres: {e}")
        if 'conn' in locals() and conn:
            conn.rollback()
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    update_genres() 
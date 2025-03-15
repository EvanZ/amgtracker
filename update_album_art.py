#!/usr/bin/env python3

import logging
import os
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

# Album art URL updates for our test albums
ALBUM_ART_UPDATES = [
    {
        "band_name": "Sadist",
        "album_name": "Something to Pierce",
        "album_art_url": "https://www.angrymetalguy.com/wp-content/uploads/2025/03/Sadist-Something-to-Pierce-01-350x350.jpg"
    },
    {
        "band_name": "Brainstorm",
        "album_name": "Plague of Rats",
        "album_art_url": "https://www.angrymetalguy.com/wp-content/uploads/2025/02/Brainstorm_Plague-of-Rats-01-350x350.jpg"
    },
    {
        "band_name": "Drugs of Faith",
        "album_name": "Asymmetrical",
        "album_art_url": "https://www.angrymetalguy.com/wp-content/uploads/2025/02/332932.jpg"
    }
]

def update_album_art():
    """Update album art URLs for test albums in the database."""
    logger.info("Connecting to database...")
    try:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        
        for update in ALBUM_ART_UPDATES:
            band_name = update["band_name"]
            album_name = update["album_name"]
            album_art_url = update["album_art_url"]
            
            logger.info(f"Updating album art for {band_name} - {album_name}")
            
            # Get the album ID
            cur.execute(
                "SELECT id FROM albums WHERE band_name = %s AND album_name = %s",
                (band_name, album_name)
            )
            result = cur.fetchone()
            
            if result:
                album_id = result[0]
                logger.info(f"Found album with ID: {album_id}")
                
                # Update the album_art_url
                cur.execute(
                    """
                    UPDATE albums 
                    SET album_art_url = %s, updated_at = %s
                    WHERE id = %s
                    """,
                    (album_art_url, datetime.now(), album_id)
                )
                
                conn.commit()
                logger.info(f"Successfully updated album art for {band_name} - {album_name}")
            else:
                logger.warning(f"Album not found: {band_name} - {album_name}")
        
        logger.info("Album art updates completed successfully!")
        
    except Exception as e:
        logger.error(f"Error updating album art: {e}")
        if 'conn' in locals() and conn:
            conn.rollback()
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    update_album_art() 
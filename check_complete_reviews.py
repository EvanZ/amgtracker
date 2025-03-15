#!/usr/bin/env python3

import logging
import psycopg2
import os
from datetime import datetime
from tabulate import tabulate

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)

# Database connection
db_url = "postgresql://localhost/metal_albums_db"

def check_reviews():
    """Check complete review information for Angry Metal Guy reviews."""
    logger.info("Connecting to database...")
    try:
        conn = psycopg2.connect(db_url)
        cur = conn.cursor()
        
        logger.info("Checking Angry Metal Guy reviews in the database...")
        
        # Get all Angry Metal Guy reviews with complete information
        cur.execute("""
            SELECT 
                a.id, 
                a.band_name, 
                a.album_name, 
                a.genre, 
                a.album_art_url,
                r.rating, 
                r.author, 
                r.review_date 
            FROM 
                albums a 
                JOIN reviews r ON a.id = r.album_id 
            WHERE 
                r.source = 'Angry Metal Guy'
            ORDER BY 
                r.review_date DESC
        """)
        
        rows = cur.fetchall()
        
        if not rows:
            logger.info("No Angry Metal Guy reviews found in the database.")
            return
            
        logger.info(f"Found {len(rows)} Angry Metal Guy reviews")
        
        # Prepare data for tabulate
        headers = ["ID", "Band", "Album", "Genre", "Rating", "Album Art URL", "Complete?"]
        table_data = []
        
        for row in rows:
            album_id, band_name, album_name, genre, album_art_url, rating, author, review_date = row
            
            # Check if all required fields are present
            is_complete = (
                band_name is not None and
                album_name is not None and
                genre is not None and
                album_art_url is not None and
                rating is not None
            )
            
            # Add to table data
            table_data.append([
                album_id,
                band_name,
                album_name,
                genre,
                rating,
                album_art_url[:30] + "..." if album_art_url and len(album_art_url) > 30 else album_art_url,
                "✅" if is_complete else "❌"
            ])
        
        # Display table
        print("\n" + tabulate(table_data, headers=headers, tablefmt="grid"))
        
        # Count complete vs incomplete reviews
        complete_reviews = sum(1 for row in table_data if row[-1] == "✅")
        incomplete_reviews = len(rows) - complete_reviews
        
        print(f"\nSummary:")
        print(f"  - Complete reviews: {complete_reviews}")
        print(f"  - Incomplete reviews: {incomplete_reviews}")
        print(f"  - Total reviews: {len(rows)}")
        
    except Exception as e:
        logger.error(f"Error checking reviews: {e}")
    finally:
        if 'cur' in locals() and cur:
            cur.close()
        if 'conn' in locals() and conn:
            conn.close()

if __name__ == "__main__":
    check_reviews() 
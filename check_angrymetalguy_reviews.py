#!/usr/bin/env python3
"""
Script to check the Angry Metal Guy reviews in the database.
"""

import psycopg2
import psycopg2.extras

def main():
    """Check the Angry Metal Guy reviews in the database."""
    # Connect to the database
    conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
    cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    try:
        # Query for Angry Metal Guy reviews
        cursor.execute("""
            SELECT a.band_name, a.album_name, a.genre, r.rating, r.author, r.review_url
            FROM albums a
            JOIN reviews r ON a.id = r.album_id
            WHERE r.source = 'Angry Metal Guy'
            LIMIT 10
        """)
        
        reviews = cursor.fetchall()
        
        if not reviews:
            print("No Angry Metal Guy reviews found in database!")
        else:
            print(f"Found {len(reviews)} Angry Metal Guy reviews:")
            for review in reviews:
                print(f"  {review['band_name']} - {review['album_name']}")
                print(f"    Genre: {review['genre']}")
                print(f"    Rating: {review['rating']}")
                print(f"    Author: {review['author']}")
                print(f"    URL: {review['review_url']}")
                print("")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        cursor.close()
        conn.close()

if __name__ == "__main__":
    main() 
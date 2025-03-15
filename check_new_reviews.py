#!/usr/bin/env python3
"""
Script to check the newly scraped reviews in the database.
"""

import psycopg2
import psycopg2.extras

def main():
    """Check the newly scraped reviews in the database."""
    # Connect to the database
    conn = psycopg2.connect("postgresql://localhost/metal_albums_db")
    cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
    
    try:
        # Query for newly scraped reviews
        cursor.execute("""
            SELECT a.band_name, a.album_name, a.genre, r.rating, r.author, r.review_url
            FROM albums a
            JOIN reviews r ON a.id = r.album_id
            WHERE r.source = 'Angry Metal Guy'
            AND (a.band_name = 'Venomous Echoes' OR a.band_name = 'Aspaarn' OR a.band_name = 'Arion' OR a.band_name = 'Brainstorm' OR a.band_name = 'Ruinous Power')
        """)
        
        reviews = cursor.fetchall()
        
        if not reviews:
            print("No newly scraped reviews found in database!")
        else:
            print(f"Found {len(reviews)} newly scraped reviews:")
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
#!/usr/bin/env python

from src.db.database import db, Review, Album

def cleanup_angrymetalguy():
    """Delete all Angry Metal Guy reviews and their associated albums if no other reviews exist."""
    print("Cleaning up Angry Metal Guy reviews...")
    
    try:
        # Find all Angry Metal Guy reviews
        reviews = db.session.query(Review).filter(Review.source == 'Angry Metal Guy').all()
        print(f"Found {len(reviews)} Angry Metal Guy reviews")
        
        # Delete each review
        deleted_reviews = 0
        deleted_albums = 0
        
        for review in reviews:
            album_id = review.album_id
            db.session.delete(review)
            deleted_reviews += 1
            
            # Check if the album has any other reviews
            other_reviews = db.session.query(Review).filter(Review.album_id == album_id, Review.id != review.id).count()
            if other_reviews == 0:
                # No other reviews, delete the album and its songs
                album = db.session.query(Album).filter(Album.id == album_id).first()
                if album:
                    print(f"Deleting album with no remaining reviews: {album.band_name} - {album.album_name} (ID: {album.id})")
                    db.session.delete(album)
                    deleted_albums += 1
        
        # Commit the changes
        db.session.commit()
        print(f"Angry Metal Guy cleanup completed successfully:")
        print(f"- Deleted {deleted_reviews} reviews")
        print(f"- Deleted {deleted_albums} albums with no remaining reviews")
        
    except Exception as e:
        db.session.rollback()
        print(f"Error during cleanup: {e}")

if __name__ == "__main__":
    cleanup_angrymetalguy() 
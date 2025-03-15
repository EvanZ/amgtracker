#!/usr/bin/env python
import sys
import logging
from src.db.database import db, Review, Album

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

def main():
    try:
        # Get a list of all review sources in the database
        sources = db.get_review_sources()
        logger.info(f"Current review sources in database: {sources}")
        
        # Define the sources we want to remove
        sources_to_remove = ['Metal Storm', 'Metal Injection']
        
        # Query to get reviews from the sources we want to remove
        reviews_to_delete = db.session.query(Review).filter(
            Review.source.in_(sources_to_remove)
        ).all()
        
        logger.info(f"Found {len(reviews_to_delete)} reviews to delete from {', '.join(sources_to_remove)}")
        
        if not reviews_to_delete:
            logger.info("No reviews to delete. Exiting.")
            return
        
        # Confirm with user
        confirm = input(f"Are you sure you want to delete {len(reviews_to_delete)} reviews from {', '.join(sources_to_remove)}? (y/n): ")
        
        if confirm.lower() != 'y':
            logger.info("Operation cancelled.")
            return
            
        # Delete the reviews
        for review in reviews_to_delete:
            logger.info(f"Deleting review ID {review.id} from {review.source} for album: {review.album.band_name} - {review.album.album_name}")
            db.session.delete(review)
        
        # Commit changes
        db.session.commit()
        logger.info(f"Successfully deleted {len(reviews_to_delete)} reviews from {', '.join(sources_to_remove)}")
        
        # Check if any albums have no reviews left
        albums_without_reviews = db.session.query(Album).filter(~Album.reviews.any()).all()
        logger.info(f"Found {len(albums_without_reviews)} albums with no reviews")
        
        # Optionally delete albums with no reviews
        if albums_without_reviews:
            delete_empty = input(f"Do you want to delete {len(albums_without_reviews)} albums with no reviews? (y/n): ")
            if delete_empty.lower() == 'y':
                for album in albums_without_reviews:
                    logger.info(f"Deleting album with no reviews: {album.band_name} - {album.album_name}")
                    db.session.delete(album)
                db.session.commit()
                logger.info(f"Successfully deleted {len(albums_without_reviews)} albums with no reviews")
        
        # Verify review sources after cleanup
        remaining_sources = db.get_review_sources()
        logger.info(f"Remaining review sources in database: {remaining_sources}")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        db.session.rollback()
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main()) 
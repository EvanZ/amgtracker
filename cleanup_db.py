#!/usr/bin/env python

import sys
import os
import shutil

# Add the parent directory to the path to import modules properly
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.db.database import db, Album, Review, Song, Genre, album_genres

def cleanup_database():
    """Delete all data from the database and associated cover art files, respecting foreign key constraints."""
    print("Cleaning up database...")
    
    try:
        # First, delete all album cover art files
        print("Deleting album cover art files...")
        delete_album_covers()
        
        # Delete records in the correct order to avoid foreign key constraint violations
        
        # Delete all reviews
        print("Deleting reviews...")
        db.session.query(Review).delete()
        
        # Delete all songs
        print("Deleting songs...")
        db.session.query(Song).delete()
        
        # Clear the album_genres junction table
        print("Clearing album-genre relationships...")
        db.session.execute(album_genres.delete())
        
        # Delete all albums
        print("Deleting albums...")
        db.session.query(Album).delete()
        
        # Finally, delete all genres
        print("Deleting genres...")
        db.session.query(Genre).delete()
        
        # Commit the changes
        db.session.commit()
        print("Database cleanup complete.")
    except Exception as e:
        db.session.rollback()
        print(f"Error during cleanup: {e}")
        print(f"Exception type: {type(e).__name__}")
        print(f"Exception details: {str(e)}")

def delete_album_covers():
    """Delete all album cover art files."""
    # Get the covers directory path
    covers_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), 'covers'))
    
    if os.path.exists(covers_dir):
        # Option 1: Delete and recreate the entire covers directory
        try:
            print(f"Deleting all files in {covers_dir}")
            shutil.rmtree(covers_dir)
            os.makedirs(covers_dir, exist_ok=True)
            print(f"Recreated empty covers directory")
        except Exception as e:
            print(f"Error deleting covers directory: {e}")
    else:
        print(f"Covers directory not found at {covers_dir}")
        # Create it for future use
        os.makedirs(covers_dir, exist_ok=True)
        print(f"Created new covers directory")

if __name__ == "__main__":
    cleanup_database() 
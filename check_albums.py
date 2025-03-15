#!/usr/bin/env python

import sys
import os
import json
from sqlalchemy import text

# Add the parent directory to the path to import modules properly
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from src.db.database import db, Album, Review, Song, Genre

def check_albums():
    """Check all albums in the database and print their details."""
    print("Checking albums in the database...")
    
    try:
        # Get all albums
        albums = db.session.query(Album).all()
        print(f"Found {len(albums)} albums:")
        
        for album in albums:
            print(f"\nID: {album.id}")
            print(f"Band: {album.band_name}")
            print(f"Album: {album.album_name}")
            print(f"Release Date: {album.release_date}")
            print(f"Apple Music ID: {album.apple_music_id}")
            print(f"Apple Music Artist ID: {album.apple_music_artist_id}")
            print(f"Total Runtime: {album.total_runtime}")
            print(f"Track Count: {album.track_count}")
            print(f"Copyright: {album.copyright}")
            print(f"Record Label: {album.record_label}")
            print(f"Embed Code: {'Yes' if album.embed_code else 'No'}")
            
            # Get songs
            songs = db.session.query(Song).filter(Song.album_id == album.id).all()
            print(f"Songs: {len(songs)}")
            
            # Get reviews
            reviews = db.session.query(Review).filter(Review.album_id == album.id).all()
            print(f"Reviews: {len(reviews)}")
            
            # Get genres
            genres = db.session.query(Genre).join(Album.genres).filter(Album.id == album.id).all()
            print(f"Genres: {', '.join([g.name for g in genres])}")
            
    except Exception as e:
        print(f"Error checking albums: {e}")

if __name__ == "__main__":
    check_albums() 
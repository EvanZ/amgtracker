#!/usr/bin/env python3

import os
import sys
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(override=True)

# Import database models directly from database.py
sys.path.append('.')  # Ensure the root directory is in path
from src.db.database import Session, Album, Genre, album_genres

# Create a database session
session = Session()

# Query for the Nite album with ID 2252
album = session.query(Album).filter(Album.id == 2252).first()

if album:
    print(f"\n===== Album Details for ID 2252 =====")
    print(f"Band Name: {album.band_name}")
    print(f"Album Name: {album.album_name}")
    print(f"Apple Music ID: {album.apple_music_id}")
    print(f"Apple Music URL: {album.apple_music_url}")
    
    # Check embed code
    if album.embed_code:
        print(f"Embed Code Present: Yes (Length: {len(album.embed_code)})")
        print(f"Embed Code Preview: {album.embed_code[:150]}...")
    else:
        print(f"Embed Code Present: No")
    
    # Check genres
    if album.genres:
        print(f"Genres: {', '.join([g.name for g in album.genres])}")
    else:
        print("Genres: None found")
    
    # Print raw genre column from album table
    print(f"Raw genre field: {album.genre}")
else:
    print("Album with ID 2252 not found in the database.") 
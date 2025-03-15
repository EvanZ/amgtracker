#!/usr/bin/env python3

import os
import sys
import json
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(override=True)

# Import database models directly from database.py
sys.path.append('.')  # Ensure the root directory is in path
from src.db.database import Session, Album

# Create a database session
session = Session()

# Query for the Nite album with ID 2252
album = session.query(Album).filter(Album.id == 2252).first()

if album:
    print(f"\n===== Album Details for Frontend (ID 2252) =====")
    
    # Convert to the dictionary format that would be sent to frontend
    album_dict = album.to_dict()
    
    # Print key Apple Music fields
    print(f"apple_music_id: {json.dumps(album_dict.get('apple_music_id'))}")
    print(f"apple_music_url: {json.dumps(album_dict.get('apple_music_url'))}")
    
    # Print embed code - first directly from database object, then from dict
    print("\nEmbed Code from DB object:", album.embed_code is not None)
    if album.embed_code:
        print(f"Embed Code Length: {len(album.embed_code)}")
        print(f"Embed Code Preview: {album.embed_code[:100]}...")
    
    print("\nEmbed Code from to_dict():", album_dict.get('embed_code') is not None)
    if album_dict.get('embed_code'):
        print(f"Dict Embed Code Length: {len(album_dict.get('embed_code'))}")
        print(f"Dict Embed Code Preview: {album_dict.get('embed_code')[:100]}...")
    
    # Check if there could be escaping issues with the embed code
    if album.embed_code:
        print("\nEmbed Code Character Analysis:")
        problematic_chars = ["<", ">", "&", "'", '"']
        for char in problematic_chars:
            count = album.embed_code.count(char)
            print(f"  '{char}' appears {count} times")
    
    # Print embed code as it would appear in JSON
    print("\nEmbed Code as it would appear in JSON:")
    embed_json = json.dumps(album.embed_code)
    print(embed_json[:150])
else:
    print("Album with ID 2252 not found in the database.") 
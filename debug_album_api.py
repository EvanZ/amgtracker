#!/usr/bin/env python3

import os
import sys
import json
import requests
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv(override=True)

# Import database models directly from database.py
sys.path.append('.')  # Ensure the root directory is in path
from src.db.database import Session, Album

def check_database_album(album_id):
    """Fetch album directly from the database."""
    session = Session()
    album = session.query(Album).filter(Album.id == album_id).first()
    
    if not album:
        print(f"Album with ID {album_id} not found in database")
        return None
    
    print("\n===== ALBUM IN DATABASE =====")
    print(f"ID: {album.id}")
    print(f"Band: {album.band_name}")
    print(f"Album: {album.album_name}")
    print(f"Apple Music ID: {album.apple_music_id}")
    print(f"Apple Music URL: {album.apple_music_url}")
    print(f"Embed Code Present: {album.embed_code is not None}")
    if album.embed_code:
        print(f"Embed Code Length: {len(album.embed_code)}")
    
    # Get the raw dictionary representation
    album_dict = album.to_dict()
    
    print("\n===== ALBUM DICTIONARY REPRESENTATION =====")
    print(f"apple_music_id in dict keys: {'apple_music_id' in album_dict}")
    print(f"apple_music_id value: {album_dict.get('apple_music_id')}")
    print(f"embed_code in dict keys: {'embed_code' in album_dict}")
    print(f"embed_code present: {album_dict.get('embed_code') is not None}")
    
    return album_dict

def check_api_album(album_id):
    """Fetch album from the API endpoint."""
    try:
        # Assuming API is running on localhost:8000
        api_url = f"http://localhost:8000/albums/{album_id}"
        
        print(f"\n===== REQUESTING FROM API: {api_url} =====")
        response = requests.get(api_url)
        
        if response.status_code != 200:
            print(f"API returned error status code: {response.status_code}")
            print(f"Response text: {response.text}")
            return None
        
        data = response.json()
        
        print("\n===== ALBUM FROM API =====")
        print(f"ID: {data.get('id')}")
        print(f"Band: {data.get('band_name')}")
        print(f"Album: {data.get('album_name')}")
        print(f"apple_music_id in response keys: {'apple_music_id' in data}")
        print(f"Apple Music ID: {data.get('apple_music_id')}")
        print(f"Apple Music URL: {data.get('apple_music_url')}")
        print(f"embed_code in response keys: {'embed_code' in data}")
        print(f"Embed Code Present: {data.get('embed_code') is not None}")
        if data.get('embed_code'):
            print(f"Embed Code Length: {len(data.get('embed_code'))}")
        
        return data
    except Exception as e:
        print(f"Error requesting from API: {e}")
        return None

def compare_data(db_data, api_data):
    """Compare database data with API response data."""
    if not db_data or not api_data:
        print("\n⚠️ Cannot compare data - missing either database or API data")
        return
    
    print("\n===== DATA COMPARISON =====")
    
    # Key fields to check
    fields = [
        'id', 'band_name', 'album_name', 'apple_music_id', 
        'apple_music_url', 'embed_code'
    ]
    
    for field in fields:
        db_value = db_data.get(field)
        api_value = api_data.get(field)
        
        if field == 'embed_code':
            db_present = db_value is not None
            api_present = api_value is not None
            if db_present != api_present:
                print(f"⚠️ Mismatch for field '{field}': DB has it: {db_present}, API has it: {api_present}")
            else:
                print(f"✓ Match for field '{field}': Both {('missing' if not db_present else 'present')}")
        else:
            if db_value != api_value:
                print(f"⚠️ Mismatch for field '{field}':")
                print(f"   DB: {db_value}")
                print(f"   API: {api_value}")
            else:
                print(f"✓ Match for field '{field}': {db_value}")

def main():
    # Check album with ID 2252 (Nite)
    album_id = 2252
    print(f"Checking album data flow for ID: {album_id}")
    
    # Step 1: Get album from database
    db_data = check_database_album(album_id)
    
    # Step 2: Get album from API
    api_data = check_api_album(album_id)
    
    # Step 3: Compare the data
    compare_data(db_data, api_data)
    
    # Output recommendations
    print("\n===== DIAGNOSIS =====")
    if db_data and 'apple_music_id' in db_data and db_data['apple_music_id']:
        print("✓ Database has Apple Music ID")
    else:
        print("⚠️ Database is missing Apple Music ID")
    
    if api_data and 'apple_music_id' in api_data and api_data['apple_music_id']:
        print("✓ API response has Apple Music ID")
    else:
        print("⚠️ API response is missing Apple Music ID")
    
    if db_data and api_data:
        if 'apple_music_id' in db_data and db_data['apple_music_id'] and ('apple_music_id' not in api_data or not api_data['apple_music_id']):
            print("\n🔍 DIAGNOSIS: The data is in the database but not being returned by the API")
            print("ACTION: Check the API endpoint code to ensure it includes Apple Music fields in the response")
        elif 'apple_music_id' not in db_data or not db_data['apple_music_id']:
            print("\n🔍 DIAGNOSIS: The Apple Music data is not in the database")
            print("ACTION: Check if the data was properly saved in the database")

if __name__ == "__main__":
    main() 
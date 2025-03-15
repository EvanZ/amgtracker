#!/usr/bin/env python3
"""
Script to examine the raw JSON response from Apple Music API for genre information.
"""

import os
import sys
import json
import logging
import pprint
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

# Add project root to path
sys.path.append('.')

# Import modules
import requests
from backend.api.apple_music import AppleMusicClient

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def main():
    # Initialize client
    client = AppleMusicClient()
    
    # Make sure client is initialized
    if not client.is_configured():
        logger.error("Apple Music client is not properly configured")
        return
    
    # Test connection
    logger.info("Testing Apple Music API connection...")
    result, msg = client.test_connection()
    if not result:
        logger.error(f"Connection test failed: {msg}")
        return
    logger.info(f"Connection test successful: {msg}")
    
    # Search for Metallica's Master of Puppets
    artist = "Metallica"
    album = "Master of Puppets"
    logger.info(f"Searching for: {artist} - {album}")
    
    search_result = client.search_album(artist, album)
    
    if not search_result:
        logger.error("Search failed, no results found")
        return
    
    logger.info(f"Found: {search_result['artist']} - {search_result['name']} (ID: {search_result['id']})")
    
    # Get the album ID
    album_id = search_result['id']
    
    # Make a direct API request to see the raw response
    logger.info(f"Making direct API request for album ID: {album_id}")
    
    try:
        headers = {
            'Authorization': f'Bearer {client.developer_token}'
        }
        
        # Request the album details directly to see full JSON response
        url = f'https://api.music.apple.com/v1/catalog/us/albums/{album_id}'
        logger.info(f"Requesting URL: {url}")
        
        response = requests.get(url, headers=headers)
        
        if response.status_code != 200:
            logger.error(f"API request failed: {response.status_code} - {response.text}")
            return
        
        # Parse the JSON response
        data = response.json()
        
        # Print the full response
        print("\n===== FULL RAW JSON RESPONSE =====\n")
        print(json.dumps(data, indent=2))
        
        # Check if 'data' exists in the response
        if 'data' in data and len(data['data']) > 0:
            album_data = data['data'][0]
            attrs = album_data['attributes']
            
            # Print the album attributes
            print("\n===== ALBUM ATTRIBUTES =====\n")
            print(json.dumps(attrs, indent=2))
            
            # Check for genre information
            print("\n===== GENRE INFORMATION =====\n")
            if 'genreNames' in attrs:
                print(f"genreNames field found: {attrs['genreNames']}")
            else:
                print("genreNames field not found in attributes")
            
            if 'genres' in attrs:
                print(f"genres field found: {attrs['genres']}")
            else:
                print("genres field not found in attributes")
                
            # Look for any field that might contain genre info
            print("\n===== SEARCHING FOR GENRE-RELATED FIELDS =====\n")
            for key in attrs:
                if 'genre' in key.lower():
                    print(f"Potential genre field found: {key} = {attrs[key]}")
            
            # Check for relationships
            print("\n===== RELATIONSHIPS =====\n")
            if 'relationships' in album_data:
                print(f"Available relationships: {list(album_data['relationships'].keys())}")
                
                # Check for genres relationship
                if 'genres' in album_data['relationships']:
                    print("\nGenres relationship found:")
                    print(json.dumps(album_data['relationships']['genres'], indent=2))
                else:
                    print("\nNo 'genres' relationship found")
            else:
                print("No relationships found in album data")
            
            # Try a different endpoint for genre information
            print("\n===== TRYING CATALOG GENRE ENDPOINT =====\n")
            genre_url = 'https://api.music.apple.com/v1/catalog/us/genres'
            logger.info(f"Requesting URL: {genre_url}")
            
            genre_response = requests.get(genre_url, headers=headers)
            
            if genre_response.status_code != 200:
                logger.error(f"Genre API request failed: {genre_response.status_code} - {genre_response.text}")
            else:
                genre_data = genre_response.json()
                
                if 'data' in genre_data:
                    print(f"Available genres in catalog: {len(genre_data['data'])}")
                    print("Sample genres:")
                    for i, genre in enumerate(genre_data['data'][:10]):  # Just show first 10
                        print(f"  {genre.get('id')}: {genre.get('attributes', {}).get('name')}")
                    
                    # Look for metal genre
                    metal_genres = [g for g in genre_data['data'] if 'metal' in g.get('attributes', {}).get('name', '').lower()]
                    if metal_genres:
                        print("\nMetal-related genres found:")
                        for genre in metal_genres:
                            print(f"  {genre.get('id')}: {genre.get('attributes', {}).get('name')}")
                    else:
                        print("\nNo metal-related genres found")
                else:
                    print("No genre data found in response")
        else:
            logger.error("No album data found in response")
        
    except Exception as e:
        logger.error(f"Error making direct API request: {e}")
    
if __name__ == "__main__":
    main() 
#!/usr/bin/env python3
"""
Standalone script to update an album with Apple Music data.
This script doesn't rely on imports from the project.
"""
import os
import sys
import logging
import json
import requests
import getpass
from datetime import datetime
from sqlalchemy import create_engine, text, MetaData, Table, Column, Integer, String, Float, Date, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Get system username for database connection
SYSTEM_USERNAME = getpass.getuser()

# Database configuration
DB_USER = SYSTEM_USERNAME
DB_PASSWORD = ""
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "metal_albums_db"

# Create SQLAlchemy engine
logger.info(f"Connecting to PostgreSQL database at {DB_HOST}:{DB_PORT}/{DB_NAME} as {DB_USER}")
DB_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
engine = create_engine(DB_URL)

# Create session
Session = sessionmaker(bind=engine)
session = Session()

# Apple Music API credentials - read from .env file if available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    logger.warning("python-dotenv not installed. Using environment variables directly.")

APPLE_MUSIC_TEAM_ID = os.environ.get("APPLE_MUSIC_TEAM_ID")
APPLE_MUSIC_KEY_ID = os.environ.get("APPLE_MUSIC_KEY_ID")
APPLE_MUSIC_PRIVATE_KEY_PATH = os.environ.get("APPLE_MUSIC_PRIVATE_KEY")
APPLE_MUSIC_USER_TOKEN = os.environ.get("APPLE_MUSIC_USER_TOKEN")

# Read private key from file
APPLE_MUSIC_PRIVATE_KEY = None
if APPLE_MUSIC_PRIVATE_KEY_PATH and os.path.exists(APPLE_MUSIC_PRIVATE_KEY_PATH):
    try:
        with open(APPLE_MUSIC_PRIVATE_KEY_PATH, 'r') as f:
            APPLE_MUSIC_PRIVATE_KEY = f.read()
        logger.info(f"Read Apple Music private key from {APPLE_MUSIC_PRIVATE_KEY_PATH}")
    except Exception as e:
        logger.error(f"Error reading private key file: {e}")
else:
    logger.warning(f"Private key file not found at {APPLE_MUSIC_PRIVATE_KEY_PATH}")

def get_album_to_update():
    """Get an album to update from the database."""
    try:
        # Get a list of albums to try
        result = session.execute(text("SELECT id, band_name, album_name FROM albums LIMIT 10"))
        albums = result.fetchall()
        
        if not albums:
            logger.error("No albums found in the database!")
            return None
            
        # Try to find a well-known band that's likely on Apple Music
        # Common metal bands that are likely to be on Apple Music
        known_bands = ['metallica', 'iron maiden', 'black sabbath', 'slayer', 'megadeth', 
                      'judas priest', 'pantera', 'tool', 'opeth', 'meshuggah']
        
        for album in albums:
            band_name = album[1].lower()
            if any(known_band in band_name for known_band in known_bands):
                logger.info(f"Found well-known band: {album[1]} - {album[2]}")
                return {
                    "id": album[0],
                    "band_name": album[1],
                    "album_name": album[2]
                }
        
        # If no well-known band is found, just use the first album
        logger.info(f"Using album: {albums[0][1]} - {albums[0][2]}")
        return {
            "id": albums[0][0],
            "band_name": albums[0][1],
            "album_name": albums[0][2]
        }
    except Exception as e:
        logger.error(f"Error finding album to update: {e}")
        return None

def update_album_artwork(album_id, artwork_url):
    """Download and save album artwork locally."""
    if not artwork_url:
        logger.warning(f"No artwork URL provided for album ID {album_id}")
        return None
        
    # Get album details
    result = session.execute(text(f"SELECT band_name, album_name FROM albums WHERE id = {album_id}"))
    album = result.fetchone()
    if not album:
        logger.warning(f"No album found with ID {album_id}")
        return None
        
    # Create covers directory if it doesn't exist
    covers_dir = os.path.abspath(os.path.join(os.getcwd(), 'covers'))
    os.makedirs(covers_dir, exist_ok=True)
    
    # Generate filename based on artist and album name
    safe_artist = "".join(c for c in album[0] if c.isalnum() or c == ' ').strip().replace(' ', '_')
    safe_album = "".join(c for c in album[1] if c.isalnum() or c == ' ').strip().replace(' ', '_')
    
    filename = f"{safe_artist}_{safe_album}_{album_id}.jpg"
    filepath = os.path.join(covers_dir, filename)
    
    try:
        # Download the image
        response = requests.get(artwork_url, stream=True)
        response.raise_for_status()
        
        with open(filepath, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
                
        # Update the album record with the local path
        relative_path = os.path.join('covers', filename)
        session.execute(text(f"UPDATE albums SET local_art_path = '{relative_path}' WHERE id = {album_id}"))
        session.commit()
        
        logger.info(f"Saved artwork for album '{album[0]} - {album[1]}' to {filepath}")
        return relative_path
    except Exception as e:
        logger.error(f"Error saving artwork for album ID {album_id}: {e}")
        return None

def update_album_from_apple_music(album, apple_music_data):
    """Update an album with data from Apple Music."""
    try:
        album_id = album["id"]
        
        # Extract album metadata
        apple_music_id = apple_music_data.get('id')
        band_name = apple_music_data.get('artist', album["band_name"])
        album_name = apple_music_data.get('name', album["album_name"])
        artist_id = apple_music_data.get('artistId')
        artwork_url = apple_music_data.get('artwork_url')
        apple_music_url = apple_music_data.get('url')
        release_date = apple_music_data.get('release_date')
        copyright = apple_music_data.get('copyright')
        record_label = apple_music_data.get('recordLabel')
        track_count = apple_music_data.get('trackCount')
        genres = apple_music_data.get('genres', [])
        
        # Update album in database
        query = f"""
        UPDATE albums SET
            apple_music_id = '{apple_music_id}',
            band_name = '{band_name.replace("'", "''")}',
            album_name = '{album_name.replace("'", "''")}',
            apple_music_artist_id = '{artist_id or ""}',
            album_art_url = '{artwork_url or ""}',
            apple_music_url = '{apple_music_url or ""}',
            copyright = '{copyright.replace("'", "''") if copyright else ""}',
            record_label = '{record_label.replace("'", "''") if record_label else ""}',
            track_count = {track_count or 0}
        """
        
        # Add release date if available
        if release_date:
            query += f", release_date = '{release_date}'"
            
        # Add genre if available
        if genres:
            genre_str = ", ".join(genres).replace("'", "''")
            query += f", genre = '{genre_str}'"
            
        # Create embed code
        if apple_music_id:
            embed_code = f'<iframe allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write" frameborder="0" height="450" style="width:100%;max-width:660px;overflow:hidden;background:transparent;" sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation" src="https://embed.music.apple.com/us/album/{apple_music_id}"></iframe>'
            query += f", embed_code = '{embed_code}'"
            
        # Complete the query
        query += f" WHERE id = {album_id}"
        
        # Execute the update
        session.execute(text(query))
        session.commit()
        
        # Save artwork locally
        if artwork_url:
            update_album_artwork(album_id, artwork_url)
        
        # Update or create songs
        tracks = apple_music_data.get('tracks', [])
        if tracks:
            # Calculate total runtime
            total_runtime = sum((track.get('duration', 0) or 0) for track in tracks)
            
            # Update album total runtime
            session.execute(text(f"UPDATE albums SET total_runtime = {total_runtime} WHERE id = {album_id}"))
            session.commit()
            
            # Get existing songs
            result = session.execute(text(f"SELECT id, track_number FROM songs WHERE album_id = {album_id}"))
            existing_songs = {row[1]: row[0] for row in result.fetchall()}
            
            # Track which songs we've processed
            processed_songs = set()
            
            for track in tracks:
                track_num = track.get('track_number')
                if not track_num:
                    continue
                    
                track_name = track.get('name', '').replace("'", "''")
                track_duration = track.get('duration', 0) or 0
                track_disc = track.get('disc_number', 1) or 1
                track_id = track.get('id', '')
                preview_url = track.get('preview_url', '')
                
                # Check if song exists
                if track_num in existing_songs:
                    # Update existing song
                    song_id = existing_songs[track_num]
                    session.execute(text(f"""
                    UPDATE songs SET
                        title = '{track_name}',
                        duration = {track_duration},
                        disc_number = {track_disc},
                        apple_music_id = '{track_id}',
                        preview_url = '{preview_url}'
                    WHERE id = {song_id}
                    """))
                else:
                    # Create new song
                    session.execute(text(f"""
                    INSERT INTO songs (
                        album_id, track_number, title, duration, disc_number, 
                        apple_music_id, preview_url, created_at, updated_at
                    ) VALUES (
                        {album_id}, {track_num}, '{track_name}', {track_duration}, {track_disc},
                        '{track_id}', '{preview_url}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP
                    )
                    """))
                
                processed_songs.add(track_num)
            
            # Remove songs that weren't in the Apple Music data
            for track_num, song_id in existing_songs.items():
                if track_num not in processed_songs:
                    session.execute(text(f"DELETE FROM songs WHERE id = {song_id}"))
            
            session.commit()
            
        # Update genres (if genres table exists)
        if genres:
            try:
                # Check if genres table exists
                result = session.execute(text("SELECT 1 FROM information_schema.tables WHERE table_name = 'genres'"))
                genres_table_exists = result.scalar() is not None
                
                if genres_table_exists:
                    # Check if album_genres table exists
                    result = session.execute(text("SELECT 1 FROM information_schema.tables WHERE table_name = 'album_genres'"))
                    album_genres_table_exists = result.scalar() is not None
                    
                    if album_genres_table_exists:
                        # Clear existing genres
                        session.execute(text(f"DELETE FROM album_genres WHERE album_id = {album_id}"))
                        
                        # Add new genres
                        for genre_name in genres:
                            # Escape single quotes
                            safe_genre_name = genre_name.replace("'", "''")
                            
                            # Get or create genre
                            result = session.execute(text(f"SELECT id FROM genres WHERE name = '{safe_genre_name}'"))
                            genre = result.fetchone()
                            
                            if not genre:
                                # Create genre
                                session.execute(text(f"""
                                INSERT INTO genres (name, created_at, updated_at)
                                VALUES ('{safe_genre_name}', CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                                RETURNING id
                                """))
                                result = session.execute(text(f"SELECT id FROM genres WHERE name = '{safe_genre_name}'"))
                                genre = result.fetchone()
                            
                            # Associate genre with album
                            if genre:
                                genre_id = genre[0]
                                session.execute(text(f"""
                                INSERT INTO album_genres (album_id, genre_id)
                                VALUES ({album_id}, {genre_id})
                                ON CONFLICT DO NOTHING
                                """))
                        
                        session.commit()
            except Exception as e:
                logger.warning(f"Error updating genres: {e}")
                session.rollback()
        
        logger.info(f"Successfully updated album {album_id} with Apple Music data")
        return True
    except Exception as e:
        logger.error(f"Error updating album with Apple Music data: {e}")
        session.rollback()
        return False

def generate_developer_token():
    """Generate an Apple Music developer token."""
    if not all([APPLE_MUSIC_TEAM_ID, APPLE_MUSIC_KEY_ID, APPLE_MUSIC_PRIVATE_KEY]):
        logger.error("Missing Apple Music API credentials")
        return None
    
    try:
        import jwt
        import time
        
        # Use the private key directly from the file
        private_key = APPLE_MUSIC_PRIVATE_KEY
        
        # Prepare token headers and payload
        headers = {
            'alg': 'ES256',
            'kid': APPLE_MUSIC_KEY_ID
        }
        
        payload = {
            'iss': APPLE_MUSIC_TEAM_ID,
            'iat': int(time.time()),
            'exp': int(time.time()) + 15777000  # 6 months in seconds
        }
        
        # Generate the token
        token = jwt.encode(payload, private_key, algorithm='ES256', headers=headers)
        logger.info("Generated Apple Music developer token")
        return token
    except Exception as e:
        logger.error(f"Error generating developer token: {e}")
        return None

def search_apple_music(query, developer_token):
    """Search for an album on Apple Music."""
    if not developer_token:
        logger.error("No developer token provided")
        return None
    
    try:
        # Construct the API URL
        import urllib.parse
        safe_query = urllib.parse.quote(query)
        url = f"https://api.music.apple.com/v1/catalog/us/search?term={safe_query}&types=albums&limit=5"
        
        # Make the request
        headers = {
            'Authorization': f'Bearer {developer_token}',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        return response.json()
    except Exception as e:
        logger.error(f"Error searching Apple Music: {e}")
        return None

def get_album_details(album_id, developer_token):
    """Get detailed information about an album from Apple Music."""
    if not developer_token:
        logger.error("No developer token provided")
        return None
    
    try:
        # Construct the API URL
        url = f"https://api.music.apple.com/v1/catalog/us/albums/{album_id}?include=tracks"
        
        # Make the request
        headers = {
            'Authorization': f'Bearer {developer_token}',
            'Content-Type': 'application/json'
        }
        
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        
        return response.json()
    except Exception as e:
        logger.error(f"Error getting album details: {e}")
        return None

def update_album_with_apple_music(album):
    """Update an album with data from Apple Music."""
    # Generate developer token
    developer_token = generate_developer_token()
    if not developer_token:
        logger.error("Failed to generate developer token")
        return False
    
    try:
        # Search for the album on Apple Music
        logger.info(f"Searching Apple Music for: {album['band_name']} - {album['album_name']}")
        search_query = f"{album['band_name']} {album['album_name']}"
        search_results = search_apple_music(search_query, developer_token)
        
        if not search_results or 'results' not in search_results or not search_results['results'].get('albums', {}).get('data'):
            logger.warning(f"No results found on Apple Music for: {search_query}")
            return False
        
        # Get the first result
        first_result = search_results['results']['albums']['data'][0]
        album_id = first_result['id']
        
        # Get album details
        logger.info(f"Getting details for Apple Music album ID: {album_id}")
        album_details = get_album_details(album_id, developer_token)
        
        if not album_details or 'data' not in album_details or not album_details['data']:
            logger.warning(f"Could not get details for Apple Music album ID: {album_id}")
            return False
        
        # Extract album data
        album_data = album_details['data'][0]['attributes']
        artist = album_data.get('artistName')
        album_name = album_data.get('name')
        artwork_url = None
        
        # Get artwork URL
        if 'artwork' in album_data:
            artwork = album_data['artwork']
            artwork_url = artwork.get('url').replace('{w}', '1200').replace('{h}', '1200')
        
        # Get release date
        release_date = album_data.get('releaseDate')
        
        # Get genres
        genres = []
        if 'genreNames' in album_data:
            genres = album_data['genreNames']
        
        # Get tracks
        tracks = []
        if 'tracks' in album_data and 'data' in album_data['tracks']:
            for track in album_data['tracks']['data']:
                track_attrs = track.get('attributes', {})
                track_data = {
                    'name': track_attrs.get('name'),
                    'track_number': track_attrs.get('trackNumber'),
                    'disc_number': track_attrs.get('discNumber', 1),
                    'duration': track_attrs.get('durationInMillis'),
                    'preview_url': track_attrs.get('previews', [{}])[0].get('url') if track_attrs.get('previews') else None,
                    'id': track.get('id')
                }
                tracks.append(track_data)
        
        # Prepare data for update
        apple_music_data = {
            'id': album_id,
            'name': album_name,
            'artist': artist,
            'artistId': album_data.get('artistId'),
            'artwork_url': artwork_url,
            'url': album_data.get('url'),
            'release_date': release_date,
            'copyright': album_data.get('copyright'),
            'recordLabel': album_data.get('recordLabel'),
            'trackCount': album_data.get('trackCount'),
            'genres': genres,
            'tracks': tracks
        }
        
        # Update the album
        logger.info(f"Updating album {album['id']} with Apple Music data")
        success = update_album_from_apple_music(album, apple_music_data)
        
        if success:
            logger.info(f"Successfully updated album: {album['band_name']} - {album['album_name']}")
            return True
        else:
            logger.warning(f"Failed to update album {album['id']}")
            return False
        
    except Exception as e:
        logger.error(f"Error updating album with Apple Music data: {e}")
        return False

def demo_update():
    """Demonstrate the Apple Music API functionality with a well-known album."""
    try:
        # Generate developer token
        developer_token = generate_developer_token()
        if not developer_token:
            logger.error("Failed to generate developer token")
            return False
            
        # Use a well-known album for demonstration
        demo_band = "Metallica"
        demo_album = "Master of Puppets"
        
        logger.info(f"Using demo album: {demo_band} - {demo_album}")
        
        # Search for the album on Apple Music
        logger.info(f"Searching Apple Music for: {demo_band} - {demo_album}")
        search_query = f"{demo_band} {demo_album}"
        search_results = search_apple_music(search_query, developer_token)
        
        if not search_results or 'results' not in search_results or not search_results['results'].get('albums', {}).get('data'):
            logger.warning(f"No results found on Apple Music for: {search_query}")
            return False
            
        # Get the first result
        first_result = search_results['results']['albums']['data'][0]
        album_id = first_result['id']
        
        # Get album details
        logger.info(f"Getting details for Apple Music album ID: {album_id}")
        album_details = get_album_details(album_id, developer_token)
        
        if not album_details or 'data' not in album_details or not album_details['data']:
            logger.warning(f"Could not get details for Apple Music album ID: {album_id}")
            return False
            
        # Print album info
        album_data = album_details['data'][0]['attributes']
        logger.info("\nDemo Album Information:")
        logger.info(f"  Artist: {album_data.get('artistName')}")
        logger.info(f"  Album: {album_data.get('name')}")
        logger.info(f"  Release Date: {album_data.get('releaseDate')}")
        logger.info(f"  Genres: {', '.join(album_data.get('genreNames', []))}")
        
        # Print track info
        if 'tracks' in album_data and 'data' in album_data['tracks']:
            logger.info("\nTracks:")
            
            for track in album_data['tracks']['data']:
                track_attrs = track.get('attributes', {})
                logger.info(f"  {track_attrs.get('trackNumber')}. {track_attrs.get('name')} - {track_attrs.get('durationInMillis')//1000} seconds")
                
        return True
    except Exception as e:
        logger.error(f"Error in demo update: {e}")
        return False

if __name__ == "__main__":
    # Test database connection
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.scalar()
            logger.info(f"Connected to PostgreSQL {version}")
    except Exception as e:
        logger.error(f"Database connection failed: {e}")
        sys.exit(1)
    
    # Check for Apple Music credentials
    if not all([APPLE_MUSIC_TEAM_ID, APPLE_MUSIC_KEY_ID, APPLE_MUSIC_PRIVATE_KEY]):
        logger.error("Missing Apple Music API credentials. Please set them in the .env file:")
        logger.error("  APPLE_MUSIC_TEAM_ID=your_team_id")
        logger.error("  APPLE_MUSIC_KEY_ID=your_key_id")
        logger.error("  APPLE_MUSIC_PRIVATE_KEY=your_private_key")
        sys.exit(1)
    
    # Try normal flow
    album = get_album_to_update()
    if album:
        logger.info(f"Attempting to update album: {album['band_name']} - {album['album_name']}")
        success = update_album_with_apple_music(album)
        
        if success:
            logger.info("Album update completed successfully!")
            sys.exit(0)
        else:
            logger.warning("Regular album update failed, trying demo mode...")
    else:
        logger.warning("No albums found for update, trying demo mode...")
    
    # Try demo mode
    logger.info("\n=== DEMO MODE ===")
    success = demo_update()
    
    if success:
        logger.info("Demo completed successfully!")
        sys.exit(0)
    else:
        logger.error("Demo update failed.")
        sys.exit(1) 
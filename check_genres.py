#!/usr/bin/env python3
"""
Check what genres are actually stored in the database.
"""

import os
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv(override=True)

# Add project root to path
sys.path.append('.')

# Import database models
from src.db.database import Album, Genre, db

def main():
    # Check specific album (Cradle of Filth)
    album = db.session.query(Album).filter(Album.id == 2190).first()
    
    if not album:
        print("Album with ID 2190 not found")
        return
    
    print(f'Album: {album.band_name} - {album.album_name}')
    print(f'Apple Music ID: {album.apple_music_id}')
    print(f'Genre column: {album.genre}')
    
    print('Genres relationship:')
    if album.genres:
        print('  ' + '\n  '.join([f'{g.id}: {g.name}' for g in album.genres]))
    else:
        print('  None')
    
    # Check all genres in database
    print('\nAll genres in database:')
    genres = db.session.query(Genre).all()
    
    if genres:
        for g in genres:
            print(f'{g.id}: {g.name}')
            
        # Count albums per genre
        print('\nAlbums per genre:')
        for genre in genres:
            album_count = db.session.query(Album).filter(Album.genres.any(id=genre.id)).count()
            print(f'{genre.name}: {album_count} albums')
    else:
        print('No genres found in database')
    
    # Check Weed Demon album
    print('\nChecking another album (Weed Demon):')
    weed_demon = db.session.query(Album).filter(Album.id == 2209).first()
    
    if weed_demon:
        print(f'Album: {weed_demon.band_name} - {weed_demon.album_name}')
        print(f'Apple Music ID: {weed_demon.apple_music_id}')
        print(f'Genre column: {weed_demon.genre}')
        
        print('Genres relationship:')
        if weed_demon.genres:
            print('  ' + '\n  '.join([f'{g.id}: {g.name}' for g in weed_demon.genres]))
        else:
            print('  None')
    else:
        print('Weed Demon album not found')

if __name__ == "__main__":
    main() 
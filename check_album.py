#!/usr/bin/env python
from src.db.database import db, Album, Review

# Get the album by ID
album_id = 580  # Whitechapel - Hymns In Dissonance
album = db.session.query(Album).filter(Album.id == album_id).first()

if album:
    print(f'Album: {album.band_name} - {album.album_name} (ID: {album.id})')
    print(f'Reviews count: {len(album.reviews)}')
    
    for i, review in enumerate(album.reviews, 1):
        print(f'  {i}. {review.source}: {review.rating} (ID: {review.id})')
        print(f'     URL: {review.review_url}')
        print(f'     Date: {review.review_date}')
else:
    print(f'No album found with ID {album_id}') 
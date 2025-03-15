#!/usr/bin/env python
from src.db.database import db, Album, Review

# Get all albums by Whitechapel
band_name = "Whitechapel"
albums = db.session.query(Album).filter(Album.band_name == band_name).all()

print(f"Found {len(albums)} albums by {band_name}:")
for album in albums:
    print(f"Album ID: {album.id} - {album.album_name}")
    print(f"  Reviews: {len(album.reviews)}")
    for i, review in enumerate(album.reviews, 1):
        print(f"    {i}. {review.source}: {review.rating} (ID: {review.id})")

# Also check for any albums named Hymns In Dissonance
album_name = "Hymns In Dissonance"
albums = db.session.query(Album).filter(Album.album_name == album_name).all()

print(f"\nFound {len(albums)} albums named '{album_name}':")
for album in albums:
    print(f"Album ID: {album.id} - {album.band_name} - {album.album_name}")
    print(f"  Reviews: {len(album.reviews)}")
    for i, review in enumerate(album.reviews, 1):
        print(f"    {i}. {review.source}: {review.rating} (ID: {review.id})") 
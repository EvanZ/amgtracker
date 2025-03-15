#!/usr/bin/env python
from src.db.database import db, Album

# Check for any remaining duplicate albums
all_albums = db.session.query(Album).all()
print(f"Total albums in database: {len(all_albums)}")

# Group albums by band name and album name to find duplicates
album_groups = {}
for album in all_albums:
    key = (album.band_name.lower(), album.album_name.lower())
    if key not in album_groups:
        album_groups[key] = []
    album_groups[key].append(album)

# Find groups with more than one album (duplicates)
duplicate_groups = {k: v for k, v in album_groups.items() if len(v) > 1}
print(f"Found {len(duplicate_groups)} groups of duplicate albums")

if duplicate_groups:
    print("\nRemaining duplicates:")
    for (band_name, album_name), albums in duplicate_groups.items():
        print(f"  {band_name} - {album_name}:")
        for album in albums:
            print(f"    ID {album.id}, Reviews: {len(album.reviews)}")
else:
    print("\nNo duplicate albums found!")

# Check specifically for Whitechapel albums
whitechapel_albums = db.session.query(Album).filter(Album.band_name == 'Whitechapel').all()
print(f"\nWhitechapel albums: {len(whitechapel_albums)}")
for album in whitechapel_albums:
    print(f"  - ID {album.id}: {album.album_name}")
    for i, review in enumerate(album.reviews, 1):
        print(f"      Review {i}: {review.source} (ID: {review.id})") 
#!/usr/bin/env python
from src.db.database import db, Album, Review
from sqlalchemy import func

print("Starting album deduplication process...")

# Get all albums from the database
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

# Process each group of duplicates
for (band_name, album_name), albums in duplicate_groups.items():
    print(f"\nDuplicates found for {band_name} - {album_name}:")
    
    # Sort by ID (assuming lower ID means it was added first)
    albums.sort(key=lambda a: a.id)
    
    # Keep the first album and merge reviews from others
    keep_album = albums[0]
    remove_albums = albums[1:]
    
    print(f"  Keeping album ID: {keep_album.id}")
    print(f"  Removing album IDs: {[a.id for a in remove_albums]}")
    
    # Move reviews from albums to be removed to the kept album
    for remove_album in remove_albums:
        for review in remove_album.reviews:
            # Check if this review already exists on the kept album
            existing_review = next(
                (r for r in keep_album.reviews 
                 if r.source == review.source and r.external_review_id == review.external_review_id),
                None
            )
            
            if existing_review:
                print(f"  Review from {review.source} already exists on kept album")
            else:
                # Associate review with kept album
                review.album_id = keep_album.id
                print(f"  Moved review ID {review.id} from album ID {remove_album.id} to {keep_album.id}")
        
        # Delete the duplicate album
        db.session.delete(remove_album)
        print(f"  Deleted duplicate album ID {remove_album.id}")

# Commit changes
db.session.commit()
print("\nDeduplication complete!") 
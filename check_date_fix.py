#!/usr/bin/env python

from src.db.database import db, Review, Album

print('Checking date for Defeated Sanity - Chronicles Of Lunacy:')

# Find the album by band name and album name
album = db.session.query(Album).filter(
    Album.band_name.ilike('%Defeated Sanity%'),
    Album.album_name.ilike('%Chronicles Of Lunacy%')
).first()

if album:
    print(f'Found album: {album.band_name} - {album.album_name}')
    
    # Get all reviews for this album
    reviews = db.session.query(Review).filter(Review.album_id == album.id).all()
    
    print(f'Found {len(reviews)} reviews for this album')
    
    # Display all reviews and their dates
    for i, review in enumerate(reviews, 1):
        print(f'{i}. Source: {review.source}')
        print(f'   Rating: {review.rating}')
        print(f'   Review Date: {review.review_date}')
        print(f'   Review URL: {review.review_url}')
        print(f'   External Review ID: {review.external_review_id}')
        print()
else:
    print('Album not found. The scraper may not have finished or the album was not scraped.')

# Also check for all Metal Injection reviews with November 2024 dates
print('\nChecking all Metal Injection reviews from November 2024:')
reviews = db.session.query(Review).filter(
    Review.source == 'Metal Injection',
    Review.review_date >= '2024-11-01',
    Review.review_date <= '2024-11-30'
).all()

if reviews:
    print(f'Found {len(reviews)} Metal Injection reviews from November 2024')
    
    # Sort reviews by date
    reviews.sort(key=lambda x: x.review_date)
    
    for i, review in enumerate(reviews, 1):
        album = db.session.query(Album).filter(Album.id == review.album_id).first()
        print(f'{i}. {album.band_name} - {album.album_name}')
        print(f'   Rating: {review.rating}')
        print(f'   Review Date: {review.review_date}')
        print(f'   External Review ID: {review.external_review_id}')
        print()
else:
    print('No Metal Injection reviews found from November 2024.') 
#!/usr/bin/env python

from src.db.database import db, Review, Album

print('Recent Metal Injection reviews:')
reviews = db.session.query(Review).filter(Review.source == 'Metal Injection').all()
print(f'Found {len(reviews)} Metal Injection reviews')

for i, review in enumerate(reviews[:10], 1):
    album = db.session.query(Album).filter(Album.id == review.album_id).first()
    print(f'{i}. {album.band_name} - {album.album_name}')
    print(f'   Rating: {review.rating}, Date: {review.review_date}')
    print(f'   Review URL: {review.review_url}')
    print()

print('Reviews with ratings:')
rated_reviews = [r for r in reviews if r.rating is not None]
print(f'Found {len(rated_reviews)} reviews with ratings')

for i, review in enumerate(rated_reviews[:5], 1):
    album = db.session.query(Album).filter(Album.id == review.album_id).first()
    print(f'{i}. {album.band_name} - {album.album_name}: {review.rating}/10')
    print(f'   Published: {review.review_date}')
    print(f'   Review URL: {review.review_url}')
    print()

print('Reviews with dates:')
dated_reviews = [r for r in reviews if r.review_date is not None]
print(f'Found {len(dated_reviews)} reviews with dates')

for i, review in enumerate(dated_reviews[:5], 1):
    album = db.session.query(Album).filter(Album.id == review.album_id).first()
    print(f'{i}. {album.band_name} - {album.album_name}')
    print(f'   Published: {review.review_date}')
    print() 
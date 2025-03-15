#!/usr/bin/env python

from src.db.database import db, Review, Album

print('Checking for EP reviews from Metal Injection:')
reviews = db.session.query(Review).filter(Review.source == 'Metal Injection').all()
print(f'Found {len(reviews)} Metal Injection reviews total')

# We'll identify EP reviews by looking at their external_review_id 
# which typically contains the original URL slug with "ep-review" in it
ep_reviews = [r for r in reviews if r.external_review_id and 'ep-review' in r.external_review_id]
print(f'Found {len(ep_reviews)} EP reviews')

# Display the EP reviews
for i, review in enumerate(ep_reviews, 1):
    album = db.session.query(Album).filter(Album.id == review.album_id).first()
    print(f'{i}. {album.band_name} - {album.album_name}')
    print(f'   Rating: {review.rating}, Date: {review.review_date}')
    print(f'   Review URL: {review.review_url}')
    print(f'   External Review ID: {review.external_review_id}')
    print()

print('Regular Metal Injection album reviews:')
album_reviews = [r for r in reviews if r.external_review_id 
                and 'album-review' in r.external_review_id]
print(f'Found {len(album_reviews)} album reviews')

# Display a few album reviews for comparison
for i, review in enumerate(album_reviews[:5], 1):
    album = db.session.query(Album).filter(Album.id == review.album_id).first()
    print(f'{i}. {album.band_name} - {album.album_name}')
    print(f'   Rating: {review.rating}, Date: {review.review_date}')
    print(f'   Review URL: {review.review_url}')
    print(f'   External Review ID: {review.external_review_id}')
    print() 
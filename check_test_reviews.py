#!/usr/bin/env python
from src.db.database import db, Album, Review

# Find test reviews
test_reviews = db.session.query(Review).filter(Review.source.like('%Test Review%')).all()
print(f'Found {len(test_reviews)} test reviews:')
for review in test_reviews:
    print(f'  ID: {review.id}, Album: {review.album_id}, Source: {review.source}')
    print(f'  Rating: {review.rating}, Date: {review.review_date}')
    print(f'  Text: {review.review_text}')
    print(f'  URL: {review.review_url}')
    print()

# Get sample reviews from other sources (Metal Storm, Metal Injection)
other_reviews = db.session.query(Review).filter(
    Review.source.in_(['Metal Storm', 'Metal Injection'])
).limit(3).all()

print(f'Found {len(other_reviews)} other reviews:')
for review in other_reviews:
    print(f'  ID: {review.id}, Album: {review.album_id}, Source: {review.source}')
    print(f'  Rating: {review.rating}, Date: {review.review_date}')
    print(f'  Text: {review.review_text}')
    print(f'  URL: {review.review_url}')
    print() 
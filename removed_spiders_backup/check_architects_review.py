#!/usr/bin/env python
from src.db.database import db, Album, Review

# Get the Architects album
album_id = 579  # "Architects - The Sky, The Earth & All Between"
album = db.session.query(Album).filter(Album.id == album_id).first()

if album:
    print(f"Album: {album.band_name} - {album.album_name} (ID: {album.id})")
    print(f"Reviews count: {len(album.reviews)}")
    
    for i, review in enumerate(album.reviews, 1):
        print(f"  {i}. {review.source}: {review.rating} (ID: {review.id})")
        print(f"     Date: {review.review_date}")
        print(f"     URL: {review.review_url}")
        print(f"     External Review ID: {review.external_review_id}")
        print(f"     Text: {review.review_text}")
        print()
else:
    print(f"No album found with ID {album_id}")

# Now let's look at the Metal Storm spider to see how it scrapes reviews
import os
metal_storm_spider_path = os.path.join(os.path.dirname(__file__), 
                                      "backend/scrapers/metalstorm_spider.py")

if os.path.exists(metal_storm_spider_path):
    print("\nMetal Storm Spider Code Excerpts:")
    print("=================================")
    with open(metal_storm_spider_path, 'r') as f:
        lines = f.readlines()
        # Look for parse_review method or similar
        in_parse_method = False
        parse_method_lines = []
        
        for i, line in enumerate(lines):
            if "def parse_review" in line:
                in_parse_method = True
            
            if in_parse_method:
                parse_method_lines.append(f"{i+1}: {line.rstrip()}")
                
            if in_parse_method and line.strip() == "":
                if len(parse_method_lines) > 2:  # Not just the method signature and a blank line
                    break
                    
        print("\n".join(parse_method_lines[:50]))  # Print first 50 lines of parse method
else:
    print(f"Metal Storm spider not found at {metal_storm_spider_path}") 
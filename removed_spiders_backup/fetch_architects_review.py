#!/usr/bin/env python
import requests
from bs4 import BeautifulSoup
import re
from src.db.database import db, Album, Review

# Review URL for the Architects album
review_url = "https://metalstorm.net/pub/review.php?review_id=20410"

print(f"Fetching review content from {review_url}")
try:
    # Fetch the review page
    response = requests.get(review_url)
    response.raise_for_status()
    
    # Parse the HTML
    soup = BeautifulSoup(response.content, 'html.parser')
    
    # Print page title to verify we're on the right page
    print(f"Page title: {soup.title.string}")
    
    # Analyze the HTML structure
    print("\nAnalyzing HTML structure...")
    
    # Method 1: Find all div elements and analyze them
    divs = soup.find_all('div')
    print(f"Found {len(divs)} div elements")
    
    # Look for potential content containers
    content_divs = []
    for i, div in enumerate(divs):
        class_attr = div.get('class')
        if class_attr:
            classes = ' '.join(class_attr)
            if 'review' in classes.lower() or 'content' in classes.lower():
                content_divs.append((i, div))
                print(f"Potential content div #{i}: class='{classes}', length={len(div.get_text().strip())}")
    
    if content_divs:
        # Take the div with the most text content
        best_div = max(content_divs, key=lambda x: len(x[1].get_text().strip()))
        print(f"\nSelected div #{best_div[0]} as likely content container")
        
        review_div = best_div[1]
        review_content = review_div.get_text(strip=True)
        
        # Clean up the review content
        review_content = re.sub(r'\s+', ' ', review_content).strip()
        print(f"Found review text ({len(review_content)} characters)")
        print("\nExcerpt:")
        print(review_content[:500] + "...")
        
        # Now update the review in the database
        album_id = 579  # Architects - The Sky, The Earth & All Between
        review = db.session.query(Review).filter(
            Review.album_id == album_id,
            Review.source == "Metal Storm"
        ).first()
        
        if review:
            print(f"\nUpdating review ID {review.id} for album ID {album_id}")
            review.review_text = review_content
            db.session.commit()
            print("Review text updated successfully!")
        else:
            print(f"No review found for album ID {album_id} from Metal Storm")
    else:
        print("No suitable content divs found")
        
        # If all else fails, save the whole HTML for manual inspection
        with open('architects_review.html', 'w') as f:
            f.write(str(soup))
        print("Saved HTML to architects_review.html for manual inspection")
        
except Exception as e:
    print(f"Error: {e}") 
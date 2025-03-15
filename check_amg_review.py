#!/usr/bin/env python3
"""
Script to check the HTML structure of an AngryMetalGuy review page.
This helps us debug the spider's selectors.
"""

import requests
from bs4 import BeautifulSoup
import re

# URL of a recent AngryMetalGuy review
URL = "https://www.angrymetalguy.com/sadist-something-to-pierce-review/"

def main():
    # Fetch the page
    print(f"Fetching {URL}...")
    response = requests.get(URL)
    if response.status_code != 200:
        print(f"Error: {response.status_code}")
        return
    
    # Parse HTML
    soup = BeautifulSoup(response.text, 'html.parser')
    
    # Check for title
    title = soup.select_one('h1.entry-title')
    print(f"\n=== Title ===")
    print(f"Text: {title.text if title else 'Not found'}")
    
    # Check for author
    print(f"\n=== Author ===")
    
    # First, look at header elements that might contain author info
    print("Looking in header elements...")
    header = soup.select_one('header.entry-header')
    if header:
        links = header.select('a')
        for link in links:
            print(f"Link text: {link.text.strip()}, href: {link.get('href', 'None')}")
            if 'author' in link.get('href', ''):
                print(f"Potential author link: {link.text.strip()}")
    
    # Next, check specific author-related elements
    print("\nChecking specific author selectors...")
    author_selectors = [
        'a.author',
        'span.author a',
        'span.byline a',
        'a.url.fn.n',
        '.author-name a',
        '.meta-author a',
        '.posted-by a',
        '.author-link',
        '.entry-meta .author'
    ]
    
    for selector in author_selectors:
        author = soup.select_one(selector)
        print(f"{selector}: {author.text.strip() if author else 'Not found'}")
    
    # Check for publication date
    print(f"\n=== Publication Date ===")
    
    # Try to find any time elements
    print("All time elements:")
    time_elements = soup.select('time')
    for i, time_elem in enumerate(time_elements):
        print(f"Time element {i}: {time_elem.text}")
        print(f"  datetime: {time_elem.get('datetime', 'None')}")
        print(f"  class: {time_elem.get('class', 'None')}")
    
    # Check meta elements that might have date info
    print("\nMeta elements with date info:")
    meta_elements = soup.select('meta')
    for meta in meta_elements:
        if 'time' in meta.get('content', '').lower() or 'date' in meta.get('property', '').lower():
            print(f"Meta: {meta}")
    
    # Examine entry-meta elements which often contain date
    print("\nEntry meta elements:")
    entry_meta = soup.select('.entry-meta')
    for i, meta in enumerate(entry_meta):
        print(f"Entry meta {i}: {meta.text.strip()}")
    
    # Check for rating
    print(f"\n=== Rating ===")
    
    # Look for specific rating text patterns in paragraphs
    print("Examining paragraphs for rating patterns:")
    paragraphs = soup.select('p')
    for i, p in enumerate(paragraphs):
        text = p.text.strip()
        if 'rating:' in text.lower() or 'score:' in text.lower() or '/5' in text:
            print(f"Paragraph {i}: {text}")
            # Extract the numeric rating using regex
            rating_match = re.search(r'Rating:\s*(\d+\.\d+)\/5\.0', text)
            if rating_match:
                rating = float(rating_match.group(1))
                print(f"  Extracted rating: {rating}")
    
    print("\n=== HTML Structure ===")
    # Print the first 2000 characters of the HTML to see structure
    html_snippet = soup.prettify()[:2000]
    print(html_snippet)

if __name__ == "__main__":
    main() 
#!/usr/bin/env python3

import scrapy
import re
import logging
from scrapy.crawler import CrawlerProcess
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger('genre_debug')

class GenreDebugSpider(AngryMetalGuySpider):
    name = "genre_debug"
    start_urls = ["https://www.angrymetalguy.com/sadist-something-to-pierce-review/"]
    
    def parse(self, response):
        # We'll override the normal parse to go straight to parse_review
        yield scrapy.Request(
            url=response.url,
            callback=self.parse_review,
            meta={'review_url': response.url}
        )
        
    def parse_review(self, response):
        """Override to focus on genre extraction debugging"""
        logger.debug(f"Processing review: {response.url}")
        
        # Extract title
        title = response.css('h1.entry-title::text').get() or response.css('title::text').get()
        if title:
            title = title.strip()
            title = re.sub(r'\s*\|\s*Angry Metal Guy$', '', title)
            logger.debug(f"Title: {title}")
        
        # Extract band name and album name from title
        band_name = album_name = None
        if title:
            # Match pattern like "Band Name - Album Name Review"
            match = re.match(r"(.+?)\s*[–-]\s*(.+?)\s*(?:Review)?$", title)
            if match:
                band_name = match.group(1).strip()
                album_name = match.group(2).strip()
                logger.debug(f"Band: {band_name}, Album: {album_name}")
                
        logger.debug("=== CHECKING GENRE EXTRACTION ===")
        
        # Get all article tags
        article_tags = response.css('footer.entry-meta .tags a')
        logger.debug(f"Found {len(article_tags)} article tags")
        
        for tag in article_tags:
            tag_text = tag.xpath('string()').get() or ""
            tag_text = tag_text.strip()
            logger.debug(f"Raw tag: '{tag_text}'")
            
        # Patterns to exclude as they're not genres
        exclude_patterns = [
            r'^(\d{1,4})$',            # years like 2023
            r'^(\d\.\d)$',             # ratings like 3.5
            r'^(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)',  # months
            r'^(january|february|march|april|may|june|july|august|september|october|november|december)',
            r'^[0-9].[0-9]',           # ratings like 4.0
            r'^(vol|ep|lp|album|compilation|demo)',  # release types
            r'^(the |a )',             # common article prefixes
            r'\brecords\b',            # label suffixes
            r'^(self release|self released)',  # publishing info
        ]
        
        # Country metal tags to exclude
        country_metal_tags = ['american metal', 'swedish metal', 'norwegian metal', 'finnish metal', 
                             'german metal', 'british metal', 'canadian metal', 'italian metal', 
                             'brazilian metal', 'french metal', 'dutch metal', 'japanese metal',
                             'greek metal', 'russian metal', 'spanish metal', 'australian metal',
                             'swiss metal', 'polish metal', 'danish metal', 'ukrainian metal']
        
        # Common band names that might be in tags but aren't genres
        band_name_tags = ['black sabbath', 'iron maiden', 'metallica', 'megadeth', 'slayer', 
                         'death angel', 'judas priest', 'opeth', 'mastodon', 'tool', 'ghost',
                         'meshuggah', 'behemoth', 'emperor', 'cradle of filth', 'mayhem', 
                         'darkthrone', 'burzum', 'cannibal corpse', 'death', 'kreator']
        
        # Try to extract genre from specific metadata in the review text
        logger.debug("Looking for genre in review text...")
        genre_from_text = None
        genre_patterns = [
            r'genre:?\s*([^\.;]+)',  # "Genre: Thrash Metal"
            r'style:?\s*([^\.;]+)',   # "Style: Death Metal"
            r'filed\s+under:?\s*([^\.;]+)'  # "Filed under: Black Metal"
        ]
        
        for pattern in genre_patterns:
            for paragraph in response.css('div.entry-content p'):
                text = paragraph.xpath('string()').get() or ""
                logger.debug(f"Checking paragraph: {text[:100]}...")
                match = re.search(pattern, text, re.IGNORECASE)
                if match:
                    genre_from_text = match.group(1).strip()
                    logger.debug(f"Genre from text content: {genre_from_text}")
                    break
            if genre_from_text:
                break
                
        # Look for genre tags in the article's metadata section ONLY
        logger.debug("Looking for genre in article metadata tags...")
        primary_genre_tags = []
        
        for tag in article_tags:
            tag_text = tag.xpath('string()').get() or ""
            tag_text = tag_text.strip()
            logger.debug(f"Processing tag: '{tag_text}'")
            
            # Skip non-genre tags
            if tag_text.lower() in ['review', 'reviews', 'angry metal guy', 'comments', 'of the month']:
                logger.debug(f"  Skipping common non-genre tag: '{tag_text}'")
                continue
                
            # Skip if it matches exclude patterns
            if any(re.match(pattern, tag_text.lower()) for pattern in exclude_patterns):
                logger.debug(f"  Skipping excluded pattern tag: '{tag_text}'")
                continue
            
            # Skip country metal tags
            if tag_text.lower() in country_metal_tags:
                logger.debug(f"  Skipping country metal tag: '{tag_text}'")
                continue
                
            # Skip common band name tags
            if tag_text.lower() in band_name_tags:
                logger.debug(f"  Skipping band name tag: '{tag_text}'")
                continue
            
            # Skip if it's a band name or an album name
            if (band_name and tag_text.lower() == band_name.lower()) or \
                (album_name and tag_text.lower() == album_name.lower()):
                logger.debug(f"  Skipping band/album name tag: '{tag_text}'")
                continue
            
            # MUCH MORE STRICT GENRE FILTERING
            valid_genre_terms = ['metal', 'rock', 'core', 'punk', 'doom', 'death', 'black', 'thrash', 'prog', 'progressive', 'symphonic', 'folk']
            if any(term in tag_text.lower() for term in valid_genre_terms):
                # Only include reasonable length tags that look like genres
                if len(tag_text) <= 40:
                    primary_genre_tags.append(tag_text)
                    logger.debug(f"  Added valid genre tag: '{tag_text}'")
                else:
                    logger.debug(f"  Tag too long: '{tag_text}'")
            else:
                logger.debug(f"  Tag does not contain valid genre terms: '{tag_text}'")
        
        # If we found genre in text, use that as the primary source
        if genre_from_text:
            genre = genre_from_text
            logger.debug(f"Using genre from text: {genre}")
        # If we found specific tags in the article metadata, use those
        elif primary_genre_tags:
            genre = ", ".join(primary_genre_tags)
            logger.debug(f"Using genre from metadata tags: {genre}")
        else:
            # We'll leave genre as None, which is better than including all site tags
            logger.debug("No valid genre tags found for this album")
            genre = None
            
        # Also search for genre in the review text more broadly
        logger.debug("Additional attempt - searching entire review text for genre mentions:")
        all_paragraphs_text = " ".join([p.xpath('string()').get() or "" for p in response.css('div.entry-content p')])
        logger.debug(f"Full review text length: {len(all_paragraphs_text)} characters")
        
        # Look for sentences containing genre-related terms
        genre_keywords = ['genre', 'style', 'technical', 'progressive', 'death metal', 'black metal', 'thrash', 'doom', 'heavy metal']
        for keyword in genre_keywords:
            if keyword in all_paragraphs_text.lower():
                # Find the sentence containing this keyword
                sentences = re.split(r'(?<=[.!?])\s+', all_paragraphs_text)
                for sentence in sentences:
                    if keyword in sentence.lower():
                        logger.debug(f"Found potential genre sentence: {sentence}")
            
        logger.debug("=== GENRE EXTRACTION DEBUGGING COMPLETE ===")
        
        # Return a dummy result
        result = {'band_name': band_name, 'album_name': album_name, 'genre': genre}
        logger.debug(f"Final result: {result}")
        yield result

def main():
    process = CrawlerProcess({
        'USER_AGENT': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'LOG_LEVEL': 'DEBUG'
    })
    
    process.crawl(GenreDebugSpider)
    process.start()

if __name__ == "__main__":
    main() 
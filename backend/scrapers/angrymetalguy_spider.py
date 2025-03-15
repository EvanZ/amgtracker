import scrapy
import re
import datetime
import logging
import os
from urllib.parse import urljoin, urlparse
import sys
import json
from bs4 import BeautifulSoup
from datetime import datetime

# Add the src directory to the path so we can import our modules
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))

from src.db.database import db, Album, Review, Song, Genre
from backend.api.apple_music import AppleMusicClient

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AngryMetalGuySpider(scrapy.Spider):
    name = "angrymetalguy"
    allowed_domains = ["angrymetalguy.com"]
    start_urls = ["https://www.angrymetalguy.com/category/reviews/"]
    
    # Limit how many pages to crawl
    MAX_PAGES = 3
    current_page = 0
    
    # Flag to track if we should stop due to reaching cutoff date
    stop_scraping = False
    
    # Define metal genres for better extraction
    METAL_GENRES = [
        'heavy metal', 'power metal', 'thrash metal', 'death metal', 'black metal',
        'doom metal', 'gothic metal', 'folk metal', 'viking metal', 'progressive metal',
        'symphonic metal', 'industrial metal', 'nu metal', 'metalcore', 'deathcore',
        'djent', 'sludge metal', 'stoner metal', 'post-metal', 'avant-garde metal',
        'alternative metal', 'groove metal', 'grindcore', 'mathcore', 'hardcore',
        'technical death metal', 'melodic death metal', 'brutal death metal',
        'atmospheric black metal', 'depressive black metal', 'blackened death metal',
        'funeral doom', 'drone metal', "black'n'roll", 'crossover thrash'
    ]
    
    def __init__(self, start_url=None, enable_apple_music=True, *args, **kwargs):
        """
        Initialize the spider.
        
        Args:
            start_url (str, optional): Specific URL to start scraping.
            enable_apple_music (bool, optional): Whether to use Apple Music API. Defaults to True.
        """
        super(AngryMetalGuySpider, self).__init__(*args, **kwargs)
        
        self.start_url = start_url
        self.enable_apple_music = enable_apple_music
        
        # Initialize counters and flags
        self.current_page = 0
        self.stop_scraping = False
        
        # Initialize Apple Music client if enabled
        self.apple_music_client = None
        if self.enable_apple_music:
            try:
                self.apple_music_client = AppleMusicClient()
                test_result = self.apple_music_client.test_connection()
                
                # Unpack the result correctly - test_connection returns a tuple of (success, message)
                success, message = test_result
                if success:
                    logger.info("Apple Music API connection successful")
                else:
                    logger.warning(f"Apple Music API connection test failed: {message}, continuing without Apple Music integration")
                    self.enable_apple_music = False
            except Exception as e:
                logger.error(f"Error initializing Apple Music client: {e}")
                self.enable_apple_music = False
        
        # Override MAX_PAGES from environment variable if available
        if os.environ.get('SCRAPY_LIMIT_PAGES'):
            self.MAX_PAGES = int(os.environ.get('SCRAPY_LIMIT_PAGES'))
            logger.info(f"Setting MAX_PAGES to {self.MAX_PAGES} from environment variable")
            
        # Get cutoff date from environment variable if available
        self.cutoff_date = None
        if os.environ.get('SCRAPY_CUTOFF_DATE'):
            try:
                cutoff_date_str = os.environ.get('SCRAPY_CUTOFF_DATE')
                self.cutoff_date = datetime.strptime(cutoff_date_str, "%Y-%m-%d").date()
                logger.info(f"Using cutoff date: {self.cutoff_date.isoformat()}")
            except ValueError as e:
                logger.error(f"Invalid cutoff date format: {e}")
    
    def start_requests(self):
        """Start the scraping process."""
        # If a specific URL is provided, start with that
        if self.start_url:
            logger.info(f"Starting with specific URL: {self.start_url}")
            yield scrapy.Request(
                url=self.start_url,
                callback=self.parse_review
            )
        else:
            # Otherwise, start with the reviews list
            for url in self.start_urls:
                logger.info(f"Starting with URL: {url}")
                yield scrapy.Request(
                    url=url,
                    callback=self.parse
                )
    
    def parse(self, response):
        """Parse the list of reviews."""
        logger.info(f"Parsing page {self.current_page + 1} of review list")
        
        # Find all review links on the page
        review_links = response.css('article h2.entry-title a::attr(href)').getall()
        logger.info(f"Found {len(review_links)} review links on page")
        
        # Process each review link
        for link in review_links:
            logger.info(f"Found review link: {link}")
            yield scrapy.Request(
                url=link,
                callback=self.parse_review,
                errback=self.handle_error
            )
        
        # Follow pagination if we haven't reached the page limit and 
        # haven't encountered a review older than the cutoff date
        next_page = response.css('a.next.page-numbers::attr(href)').get()
        self.current_page += 1
        
        if next_page and self.current_page < self.MAX_PAGES and not self.stop_scraping:
            logger.info(f"Moving to next page: {next_page}")
            yield scrapy.Request(
                url=next_page,
                callback=self.parse,
                errback=self.handle_error
            )
        else:
            if self.stop_scraping:
                logger.info("Stopping scraping as we've reached the cutoff date")
            elif self.current_page >= self.MAX_PAGES:
                logger.info(f"Stopping scraping as we've reached the maximum number of pages ({self.MAX_PAGES})")
            else:
                logger.info("No more pages to scrape")
    
    def handle_error(self, failure):
        """Handle request errors."""
        logger.error(f"Request failed: {failure}")
    
    def parse_review(self, response):
        """Parse a single review page."""
        # Get the review URL for reference
        review_url = response.url
        logger.info(f"Parsing review at {review_url}")
        
        # Extract review data
        try:
            # The review title often contains the band and album name
            title = response.css('h1.entry-title::text').get()
            title = title.strip() if title else ""
            
            # Extract band name and album name from the title
            # Format is typically "Band Name – Album Name Review"
            title_parts = re.split(r'[-–—]', title)
            band_name = title_parts[0].strip() if len(title_parts) > 0 else ""
            
            # Remove "Review" from the album name if it exists
            album_name = title_parts[1].strip() if len(title_parts) > 1 else ""
            album_name = re.sub(r'Review\s*$', '', album_name).strip()
            
            # New approach for extracting the review date from the entry-meta
            meta_text = response.css('.entry-meta').get()
            date_str = None
            if meta_text:
                # Look for the pattern "<i>on</i> March 12, 2025 <i>in</i>"
                date_match = re.search(r'<i>on</i>\s+([\w\s,]+)\s+<i>in</i>', meta_text)
                if date_match:
                    date_str = date_match.group(1).strip()
                    logger.debug(f"Extracted date string: {date_str}")
            
            review_date = None
            if date_str:
                try:
                    # Parse date string to datetime object
                    review_date = datetime.strptime(date_str, '%B %d, %Y').date()
                    logger.debug(f"Parsed review date: {review_date}")
                except ValueError as e:
                    logger.warning(f"Could not parse date: {date_str}, error: {e}")
            
            # Check if this review is older than our cutoff date
            # If so, mark that we should stop scraping after this page
            if self.cutoff_date and review_date and review_date < self.cutoff_date:
                logger.info(f"Review date {review_date} is older than cutoff date {self.cutoff_date}")
                self.stop_scraping = True
                logger.info("Will stop scraping after processing current page")
                # Skip this review since it's older than our cutoff date
                return
            
            # Generate a unique external review ID from the URL
            path = urlparse(review_url).path
            external_review_id = path.strip('/').split('/')[-1]
            
            # Check if we already have this review in the database
            existing_review = db.get_review_by_external_id('AngryMetalGuy', external_review_id)
            if existing_review:
                logger.info(f"Review already exists in database (ID: {existing_review.id})")
                # No need to update existing reviews, skip this one
                return
            
            # Extract the author from the entry-meta
            author = response.css('.entry-meta .authorname a::text').get()
            author = author.strip() if author else "Unknown"
            logger.debug(f"Extracted author: {author}")
            
            # Look for rating in the tags
            rating_tags = response.css('.post-tags a::text').getall()
            rating = None
            for tag in rating_tags:
                # Look for numeric tags that might be ratings (e.g., "3.5")
                tag = tag.strip()
                if re.match(r'^\d+(\.\d+)?$', tag) and float(tag) <= 5.0:
                    rating = float(tag)
                    logger.debug(f"Found rating in tags: {rating}")
                    break
            
            # If rating not found in tags, try the old method with strong tags
            if rating is None:
                rating_text = response.css('strong:contains("Rating:") + strong::text').get()
                if not rating_text:
                    rating_text = response.xpath('//strong[contains(text(), "Rating")]/following-sibling::strong[1]/text()').get()
                    
                if rating_text:
                    rating_match = re.search(r'(\d+\.\d+)(?:/5\.0)?', rating_text)
                    if rating_match:
                        rating = float(rating_match.group(1))
                        logger.debug(f"Found rating with old method: {rating}")
            
            # Extract the review text
            review_text = ''
            content_elements = response.css('div.entry-content > p')
            
            # Skip promotional elements and process actual review text
            for p in content_elements:
                text = p.css('::text').getall()
                text = ' '.join(text).strip()
                if text and not text.startswith('['):  # Skip promotional tags like [Visit website]
                    review_text += text + '\n\n'
            
            review_text = review_text.strip()
            
            logger.info(f"Extracted review data: {band_name} - {album_name}, Rating: {rating}, Date: {review_date}, Author: {author}")
            
            # Look for an existing album by band_name and album_name
            existing_album = db.session.query(Album).filter(
                Album.band_name == band_name,
                Album.album_name == album_name
            ).first()
            
            # If album exists, add this review to it
            if existing_album:
                logger.info(f"Album already exists in database: {band_name} - {album_name}")
                
                # Add the new review for this existing album
                review_data = {
                    'album_id': existing_album.id,
                    'source': 'AngryMetalGuy',
                    'author': author,
                    'rating': rating,
                    'review_text': review_text,
                    'review_url': review_url,
                    'review_date': review_date,
                    'external_review_id': external_review_id
                }
                db.add_review(review_data)
                logger.info(f"Added new review for existing album: {band_name} - {album_name}")
                
                # If Apple Music is enabled, update the album data if needed
                if self.enable_apple_music and not existing_album.apple_music_id:
                    self.update_album_with_apple_music(existing_album.id, band_name, album_name)
                
                return
            
            # If album doesn't exist, create it
            album_data = {
                'band_name': band_name,
                'album_name': album_name,
                'genre': None,  # Will be populated from Apple Music
                'release_date': None,  # Will be populated from Apple Music
            }
            
            # Try to get album data from Apple Music first
            if self.enable_apple_music:
                apple_music_album = self.search_apple_music(band_name, album_name)
                if apple_music_album:
                    # If we found the album on Apple Music, use that data
                    album_data.update({
                        'apple_music_id': apple_music_album.get('id'),
                        'apple_music_artist_id': apple_music_album.get('artistId'),
                        'apple_music_url': apple_music_album.get('url'),
                        'album_art_url': apple_music_album.get('artwork_url'),
                        'release_date': datetime.strptime(apple_music_album.get('release_date'), '%Y-%m-%d').date() if apple_music_album.get('release_date') else None,
                        'genre': ', '.join(apple_music_album.get('genres', [])),
                        'copyright': apple_music_album.get('copyright'),
                        'record_label': apple_music_album.get('recordLabel'),
                        'track_count': apple_music_album.get('trackCount'),
                        'total_runtime': apple_music_album.get('total_runtime'),
                        'embed_code': apple_music_album.get('embed_code')
                    })
                    
                    # Add genres as a list for the new relationship
                    if 'genres' in apple_music_album and apple_music_album['genres']:
                        album_data['genres'] = apple_music_album.get('genres')
            
            # Create the album
            album_result = db.add_album(album_data)
            album_id = album_result['id']
            
            # If we have Apple Music data with tracks, add them
            if self.enable_apple_music and apple_music_album and 'tracks' in apple_music_album:
                for track in apple_music_album['tracks']:
                    track_data = {
                        'album_id': album_id,
                        'track_number': track.get('track_number'),
                        'disc_number': track.get('disc_number', 1),
                        'title': track.get('name'),
                        'duration': track.get('duration'),
                        'apple_music_id': track.get('id'),
                        'preview_url': track.get('preview_url')
                    }
                    db.add_song(track_data)
            
            # Save artwork locally if available
            if 'album_art_url' in album_data and album_data['album_art_url']:
                db.save_album_artwork(album_id, album_data['album_art_url'])
            
            # Add the review
            review_data = {
                'album_id': album_id,
                'source': 'AngryMetalGuy',
                'author': author,
                'rating': rating,
                'review_text': review_text,
                'review_url': review_url,
                'review_date': review_date,
                'external_review_id': external_review_id
            }
            
            db.add_review(review_data)
            logger.info(f"Added review for {band_name} - {album_name}")
            
        except Exception as e:
            logger.error(f"Error parsing review at {response.url}: {e}")
    
    def search_apple_music(self, band_name, album_name):
        """
        Search for an album on Apple Music.
        
        Args:
            band_name (str): The name of the band
            album_name (str): The name of the album
            
        Returns:
            dict: Formatted album data from Apple Music, or None if not found
        """
        if not self.enable_apple_music or not self.apple_music_client:
            return None
        
        try:
            search_query = f"{band_name} {album_name}"
            logger.info(f"Searching Apple Music for: {search_query}")
            
            # Search for the album on Apple Music
            search_results = self.apple_music_client.search_album(band_name, album_name)
            
            if not search_results:
                logger.warning(f"No results found for {search_query}")
                return None
            
            # Get detailed album info if available
            if 'id' in search_results:
                detailed_album = self.apple_music_client.get_album_details(search_results['id'])
                if detailed_album:
                    search_results = detailed_album
            
            # Format data for our database
            # Calculate total runtime from tracks if available
            total_runtime = 0
            if 'tracks' in search_results:
                for track in search_results['tracks']:
                    if 'duration' in track and track['duration']:
                        total_runtime += track['duration']
            
            # Generate embed code
            embed_code = None
            if 'id' in search_results:
                embed_code = f'<iframe allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write" frameborder="0" height="450" style="width:100%;max-width:660px;overflow:hidden;background:transparent;" sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation" src="https://embed.music.apple.com/us/album/{search_results["id"]}?app=music&amp;showPlaylistButton=true"></iframe>'
            
            # Extract artist ID if available
            artist_id = None
            if 'relationships' in search_results and 'artists' in search_results['relationships']:
                artists_data = search_results['relationships']['artists']['data']
                if artists_data and len(artists_data) > 0:
                    artist_id = artists_data[0]['id']
            
            formatted_data = {
                'id': search_results.get('id'),
                'name': search_results.get('name'),
                'artist': search_results.get('artist'),
                'artistId': artist_id,
                'url': search_results.get('url'),
                'artwork_url': search_results.get('artwork_url'),
                'release_date': search_results.get('release_date'),
                'genres': search_results.get('genreNames', []),
                'copyright': search_results.get('copyright'),
                'recordLabel': search_results.get('recordLabel'),
                'trackCount': search_results.get('trackCount'),
                'total_runtime': total_runtime,
                'embed_code': embed_code,
                'tracks': search_results.get('tracks', [])
            }
            
            logger.info(f"Found Apple Music match: {formatted_data.get('artist', 'Unknown')} - {formatted_data.get('name', 'Unknown')} "
                       f"({formatted_data.get('release_date', 'Unknown')})")
            
            # Log more details for debugging
            logger.info(f"Album ID: {formatted_data.get('id')}")
            logger.info(f"Artist ID: {formatted_data.get('artistId')}")
            logger.info(f"Genres: {', '.join(formatted_data.get('genres', []))}")
            logger.info(f"Total runtime: {formatted_data.get('total_runtime')} ms")
            logger.info(f"Record label: {formatted_data.get('recordLabel')}")
            
            if 'tracks' in formatted_data:
                logger.info(f"Tracks: {len(formatted_data['tracks'])}")
            
            return formatted_data
            
        except Exception as e:
            logger.error(f"Error searching Apple Music: {e}")
            return None
    
    def update_album_with_apple_music(self, album_id, band_name, album_name):
        """
        Update an existing album with data from Apple Music.
        
        Args:
            album_id (int): The ID of the album in our database
            band_name (str): The name of the band
            album_name (str): The name of the album
            
        Returns:
            bool: True if updated successfully, False otherwise
        """
        if not self.enable_apple_music or not self.apple_music_client:
            return False
        
        try:
            # Get album data from Apple Music
            apple_music_album = self.search_apple_music(band_name, album_name)
            if not apple_music_album:
                return False
                
            # Update the album in the database with all available fields
            updated_album = db.update_album_from_apple_music(album_id, apple_music_album)
            if updated_album:
                logger.info(f"Updated album ID {album_id} with Apple Music data")
                # Log all updated fields for debugging
                logger.debug(f"Updated fields: apple_music_id={updated_album.get('apple_music_id')}, " +
                            f"apple_music_artist_id={updated_album.get('apple_music_artist_id')}, " +
                            f"total_runtime={updated_album.get('total_runtime')}, " +
                            f"embed_code={updated_album.get('embed_code') is not None}")
                return True
            return False
            
        except Exception as e:
            logger.error(f"Error updating album with Apple Music data: {e}")
            return False

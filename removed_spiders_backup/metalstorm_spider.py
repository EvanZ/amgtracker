import scrapy
import re
import datetime
import logging
import os
import json
from urllib.parse import urljoin, urlparse, parse_qs
from backend.api.apple_music import apple_music
import traceback

class MetalStormSpider(scrapy.Spider):
    name = "metalstorm"
    allowed_domains = ["metalstorm.net"]
    start_urls = ["https://metalstorm.net/home/index2.php?u_type=reviews"]
    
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
    
    def __init__(self, *args, **kwargs):
        super(MetalStormSpider, self).__init__(*args, **kwargs)
        # Override MAX_PAGES from environment variable if available
        if os.environ.get('SCRAPY_LIMIT_PAGES'):
            self.MAX_PAGES = int(os.environ.get('SCRAPY_LIMIT_PAGES'))
            
        # Get cutoff date from environment variable if available
        self.cutoff_date = None
        if os.environ.get('SCRAPY_CUTOFF_DATE'):
            try:
                cutoff_date_str = os.environ.get('SCRAPY_CUTOFF_DATE')
                self.cutoff_date = datetime.datetime.strptime(cutoff_date_str, "%Y-%m-%d").date()
                self.logger.info(f"Using cutoff date: {self.cutoff_date.isoformat()}")
            except ValueError as e:
                self.logger.error(f"Invalid cutoff date format: {e}")
    
    def parse(self, response):
        # If we already determined we should stop, don't process more pages
        if self.stop_scraping:
            self.logger.info("Stopping scraper as we've reached the cutoff date")
            return
            
        # Increment page counter
        self.current_page += 1
        
        # Find all review links on the page
        review_links = response.css('td a[href*="review.php"]::attr(href)').getall()
        logging.debug(f"Found {len(review_links)} review links")
        
        for link in review_links:
            if link:
                review_url = urljoin(response.url, link)
                logging.debug(f"Found review link: {review_url}")
                yield scrapy.Request(
                    url=review_url,
                    callback=self.parse_review
                )
        
        # If we've reached the cutoff date or MAX_PAGES, don't follow pagination
        if self.stop_scraping or self.current_page >= self.MAX_PAGES:
            return
            
        # Check for "Show more" link to get more reviews
        more_link = response.css('a:contains("Show more")::attr(href)').get()
        if more_link:
            more_url = urljoin(response.url, more_link)
            logging.debug(f"Following more link: {more_url}")
            yield scrapy.Request(url=more_url, callback=self.parse)
    
    def parse_review(self, response):
        """Parse a review page to extract album data."""
        try:
            # Log the review URL for debugging
            self.logger.info(f"Parsing review: {response.url}")
            
            # Extract publication date
            publication_date = self.extract_publication_date(response)
            
            # Check if this review is older than our cutoff date
            if self.cutoff_date and publication_date:
                pub_date_obj = datetime.datetime.fromisoformat(publication_date).date()
                if pub_date_obj < self.cutoff_date:
                    self.logger.info(f"Skipping review dated {publication_date} as it's before cutoff date {self.cutoff_date.isoformat()}")
                    self.stop_scraping = True
                    return
            
            # Get band and album names using multiple extraction methods for robustness
            band_name = self.extract_band_name(response)
            album_name = self.extract_album_name(response)
            
            # Extract genre
            genre = self.extract_genre(response)
            
            # If no genre found, default to "metal"
            if not genre:
                genre = "metal"
            
            # Extract album art URL
            album_art_url = self.extract_album_art_url(response)
            
            # Extract rating if available
            rating = self.extract_rating(response)
            
            # Extract author
            author = self.extract_author(response)
            
            # Extract review text
            review_text = self.extract_review_text(response)
            
            # Get the review ID from the URL
            review_id = response.url.split('review_id=')[-1] if 'review_id=' in response.url else None
            
            # Search for the album on Apple Music if the API is configured
            apple_music_url = None
            apple_music_id = None
            if apple_music.is_configured() and band_name and album_name:
                try:
                    self.logger.info(f"Searching Apple Music for: {band_name} - {album_name}")
                    apple_music_data = apple_music.search_album(band_name, album_name)
                    if apple_music_data:
                        apple_music_url = apple_music_data.get('url')
                        apple_music_id = apple_music_data.get('id')
                        self.logger.info(f"Found on Apple Music: {apple_music_url}")
                except Exception as e:
                    self.logger.error(f"Error searching Apple Music: {e}")
            
            # Create the item dictionary
            item = {
                'band_name': band_name,
                'album_name': album_name,
                'genre': genre,
                'album_art_url': album_art_url,
                'source': 'Metal Storm',
                'author': author,
                'rating': rating,
                'review_text': review_text,
                'url': response.url,
                'publication_date': publication_date,
                'external_review_id': review_id,
                'apple_music_url': apple_music_url,
                'apple_music_id': apple_music_id
            }
            
            self.logger.info(f"Yielding item: {band_name} - {album_name}")
            yield item
            
        except Exception as e:
            self.logger.error(f"Error parsing review: {e}")
            self.logger.error(traceback.format_exc())
    
    def extract_band_name(self, response):
        """Extract the band name from the review page."""
        # Try to extract from the title which often has format "Band - Album"
        title = response.css('title::text').get()
        if title:
            # Try to match "Band - Album" pattern
            match = re.match(r'(.+?)\s+-\s+(.+?)(?:\s+review|\s+at)', title)
            if match:
                return match.group(1).strip()
        
        # Try alternative selectors for band name
        band_name = response.css('h3.dark a::text').get()
        if not band_name:
            band_name = response.css('.reviewBandLink::text').get()
        if not band_name:
            band_name = response.css('.reviewTitle .reviewBandLink::text').get()
        
        # If still not found, try to extract from breadcrumbs
        if not band_name:
            breadcrumbs = response.css('.breadcrumbs a::text').getall()
            if len(breadcrumbs) > 2:  # Assuming breadcrumbs follow a pattern like Home > Bands > Band Name
                band_name = breadcrumbs[2]
        
        return band_name.strip() if band_name else None
    
    def extract_album_name(self, response):
        """Extract the album name from the review page."""
        # Try to extract from the title which often has format "Band - Album"
        title = response.css('title::text').get()
        if title:
            match = re.match(r'(.+?)\s+-\s+(.+?)(?:\s+review|\s+at)', title)
            if match:
                return match.group(2).strip()
        
        # Try alternative selectors for album name
        album_name = response.css('h1.reviewTitle::text').get()
        if album_name:
            # Sometimes the album is in the h1 but with the band name, so we need to extract it
            album_match = re.search(r'-\s+(.+?)$', album_name)
            if album_match:
                return album_match.group(1).strip()
            return album_name.strip()
            
        # Try another commonly used selector
        album_name = response.css('.reviewAlbumTitle::text').get()
        
        return album_name.strip() if album_name else None
    
    def extract_genre(self, response):
        """Extract the genre from the review page."""
        # Try to extract genre from a dedicated section
        genre_text = response.css('.reviewData *:contains("Genre")::text').get()
        if genre_text and "Genre" in genre_text:
            genre_match = re.search(r'Genre:\s*(.+?)(?:$|\n)', genre_text)
            if genre_match:
                return genre_match.group(1).strip()
        
        # Try to extract genre from specific HTML elements
        genre = response.css('.reviewGenre::text').get()
        if genre:
            return genre.strip()
            
        # Try to extract from review text using predefined metal genres
        review_text = self.extract_review_text(response)
        if review_text:
            found_genres = []
            for genre in self.METAL_GENRES:
                if re.search(r'\b' + re.escape(genre) + r'\b', review_text.lower()):
                    found_genres.append(genre)
            
            if found_genres:
                return ', '.join(found_genres)
        
        return None
    
    def extract_album_art_url(self, response):
        """Extract the album art URL from the review page."""
        # Look for the album cover image
        img_url = response.css('.reviewImg img::attr(src)').get()
        if not img_url:
            img_url = response.css('.reviewCover img::attr(src)').get()
        if not img_url:
            img_url = response.css('img[alt*="cover"]::attr(src)').get()
        if not img_url:
            img_url = response.css('img.reviewImg::attr(src)').get()
            
        # If found, make sure it's an absolute URL
        if img_url:
            return urljoin(response.url, img_url)
            
        return None
    
    def extract_rating(self, response):
        """Extract the rating from the review page."""
        # First check for the data-subheading-2 attribute which contains "Rating: X.X"
        rating_text = response.xpath('//a[contains(@data-subheading-2, "Rating:")]/@data-subheading-2').get()
        if rating_text and "Rating: " in rating_text:
            try:
                if "No rating" in rating_text:
                    return None
                    
                rating_value = float(rating_text.split("Rating: ")[1].strip())
                # MetalStorm uses a scale of 0-10, normalize to 0-5
                if rating_value > 5:
                    rating_value = rating_value / 2
                return rating_value
            except (ValueError, IndexError):
                self.logger.warning(f"Failed to parse rating from: {rating_text}")
                
        # Try alternative methods for extracting rating
        rating_elem = response.css('.reviewScore::text').get()
        if rating_elem:
            try:
                rating_match = re.search(r'(\d+(?:\.\d+)?)', rating_elem)
                if rating_match:
                    rating_value = float(rating_match.group(1))
                    # Normalize to 0-5 scale if needed
                    if rating_value > 5:
                        rating_value = rating_value / 2
                    return rating_value
            except ValueError:
                pass
                
        return None
    
    def extract_author(self, response):
        """Extract the author of the review."""
        # First look for the author in the title attribute which contains "by [Author]"
        title_attr = response.xpath('//a[contains(@data-subheading-1, "Review by")]/@title').get()
        if title_attr and "by " in title_attr:
            return title_attr.split("by ")[1].strip()
            
        # Also try to extract from the data-subheading-1 attribute which contains "Review by [Author]"
        subheading = response.xpath('//a[contains(@data-subheading-1, "Review by")]/@data-subheading-1').get()
        if subheading and "Review by " in subheading:
            return subheading.split("Review by ")[1].strip()
        
        # Try alternative selectors for different page structures
        author = response.css('.reviewAuthor::text').get()
        if not author:
            author = response.css('.reviewAuthor a::text').get()
        if not author:
            author = response.css('.reviewMetaDet a[href*="option=user"]::text').get()
            
        return author.strip() if author else None
    
    def extract_publication_date(self, response):
        """Extract the publication date from the review page."""
        # First check for the data-subheading-2 attribute which might contain "Published: [date]"
        pub_date_text = response.xpath('//a[contains(@data-subheading-2, "Published:")]/@data-subheading-2').get()
        if pub_date_text and "Published: " in pub_date_text:
            date_str = pub_date_text.split("Published: ")[1].strip()
            try:
                # Common format: "March 14, 2025"
                parsed_date = datetime.datetime.strptime(date_str, '%B %d, %Y')
                return parsed_date.date().isoformat()
            except ValueError:
                # Try alternative date formats
                try:
                    # Format: "Mar 14, 2025"
                    parsed_date = datetime.datetime.strptime(date_str, '%b %d, %Y')
                    return parsed_date.date().isoformat()
                except ValueError:
                    self.logger.warning(f"Failed to parse date from: {date_str}")
                
        # Try meta tags for published time
        pub_time_meta = response.css('meta[property="article:published_time"]::attr(content)').get()
        if pub_time_meta:
            try:
                return datetime.datetime.fromisoformat(pub_time_meta.replace('Z', '+00:00')).date().isoformat()
            except ValueError:
                pass
                
        # Try the ".reviewDate" class
        date_str = response.css('.reviewDate::text').get()
        if date_str:
            # Extract date portion and parse it
            date_match = re.search(r'(\d{1,2}[thsrd]+\s+\w+\s+\d{4})', date_str)
            if date_match:
                date_text = date_match.group(1)
                # Replace ordinal indicators with empty string
                date_text = re.sub(r'(\d+)(st|nd|rd|th)', r'\1', date_text)
                
                # Parse the date
                try:
                    parsed_date = datetime.datetime.strptime(date_text, '%d %B %Y')
                    return parsed_date.date().isoformat()
                except ValueError:
                    try:
                        parsed_date = datetime.datetime.strptime(date_text, '%d %b %Y')
                        return parsed_date.date().isoformat()
                    except ValueError:
                        pass
        
        return None
    
    def extract_review_text(self, response):
        """Extract the review text from the review page."""
        # First try to get the review text from data-content-2 attribute
        review_text = response.xpath('//a[contains(@data-subheading-1, "Review by")]/@data-content-2').get()
        if review_text:
            return review_text
            
        # Check for full review text in the main content area
        review_div = response.css('div.article-text').get() or response.css('div.reviewContent').get()
        if review_div:
            # Remove HTML tags but keep paragraphs with newlines
            text = re.sub(r'<p.*?>', '\n\n', review_div)
            text = re.sub(r'<br.*?>', '\n', text)
            text = re.sub(r'<.*?>', '', text)
            text = re.sub(r'\n{3,}', '\n\n', text)
            return text.strip()
            
        # Try an alternative approach by getting all text within the review content
        review_texts = response.css('div.article-text ::text').getall() or response.css('div.reviewContent ::text').getall()
        if review_texts:
            return '\n'.join([t.strip() for t in review_texts if t.strip()])
            
        return None
    
    def extract_tracklist(self, response):
        """Extract the tracklist from the album page."""
        songs = []
        
        # Look specifically for the formatted tracklist that appears at the beginning of reviews
        # This approach targets the specific formatting used by Metal Storm for tracklists
        tracklist_entries = response.xpath('//span[@class="dark" and contains(text(), ".")]/following-sibling::text()[1]').getall()
        track_numbers = response.xpath('//span[@class="dark" and contains(text(), ".")]/text()').getall()
        
        if tracklist_entries and track_numbers and len(tracklist_entries) == len(track_numbers):
            logging.debug(f"Found {len(tracklist_entries)} tracks with span.dark formatting")
            
            for i, (number_text, title_text) in enumerate(zip(track_numbers, tracklist_entries)):
                try:
                    # Extract the track number from format like "01." or "1."
                    track_match = re.search(r'(\d+)', number_text)
                    if track_match:
                        track_number = int(track_match.group(1))
                        title = title_text.strip()
                        if title:
                            logging.debug(f"Found track: {track_number} - {title}")
                            songs.append({
                                'track_number': track_number,
                                'title': title,
                                'duration': None
                            })
                except (ValueError, IndexError) as e:
                    logging.debug(f"Error parsing track: {e}")
                    continue
        
        # If we didn't find tracks with the span.dark approach, try an alternative
        if not songs:
            # Look for a tracklist formatted with <br> tags at the start of the review
            review_html = response.xpath('//div[contains(@class, "reviewContent")]').get()
            if review_html:
                # Try to locate a tracklist pattern at the beginning of the review
                tracklist_pattern = r'<br>(?:<span\s+class="dark">)?(\d+)\.(?:</span>)\s*([^<>]+?)<br>'
                track_matches = re.findall(tracklist_pattern, review_html)
                
                if track_matches:
                    logging.debug(f"Found {len(track_matches)} tracks in review HTML")
                    
                    for track_num, track_title in track_matches:
                        try:
                            track_number = int(track_num)
                            title = track_title.strip()
                            if title:
                                logging.debug(f"Found track: {track_number} - {title}")
                                songs.append({
                                    'track_number': track_number,
                                    'title': title,
                                    'duration': None
                                })
                        except (ValueError, IndexError):
                            continue
        
        # If we still don't have songs, try a text-based approach
        if not songs:
            # Check the beginning of the review content for a tracklist
            review_text = ' '.join(response.xpath('//div[contains(@class, "reviewContent")]//text()').getall())
            if review_text:
                # Look for sequential numbered items at the start of the text with a specific pattern
                # This matches patterns like "01. Track Title" followed by other tracks
                first_paragraph = review_text.split('\n\n')[0] if '\n\n' in review_text else review_text[:500]
                track_pattern = r'(?:^|\s+)(?:0?1\.|1\.)\s+([A-Za-z0-9][\w\s\-\'\(\)&,]+)(?=\s+(?:0?2\.|2\.))'
                
                if re.search(track_pattern, first_paragraph):
                    # If we found a track 1 followed by track 2, let's extract all sequential tracks
                    track_matches = []
                    for i in range(1, 30):  # Search for up to 30 tracks
                        pattern = r'(?:^|\s+)(?:0?' + str(i) + r'\.|' + str(i) + r'\.)\s+([A-Za-z0-9][\w\s\-\'\(\)&,]+)'
                        match = re.search(pattern, review_text)
                        if match:
                            track_matches.append((i, match.group(1).strip()))
                        else:
                            break
                    
                    if track_matches:
                        logging.debug(f"Found {len(track_matches)} tracks using sequential pattern")
                        
                        for track_num, track_title in track_matches:
                            logging.debug(f"Found track: {track_num} - {track_title}")
                            songs.append({
                                'track_number': track_num,
                                'title': track_title,
                                'duration': None
                            })
        
        # Sort songs by track number to ensure proper order
        if songs:
            songs.sort(key=lambda x: x['track_number'])
        
        return songs 
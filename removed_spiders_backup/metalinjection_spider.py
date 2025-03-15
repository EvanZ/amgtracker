import scrapy
import re
import datetime
import logging
import os
from urllib.parse import urljoin, urlparse
from ..api.apple_music import apple_music

class MetalInjectionSpider(scrapy.Spider):
    name = "metalinjection"
    allowed_domains = ["metalinjection.net"]
    start_urls = ["https://metalinjection.net/category/reviews"]
    
    # Limit how many pages to crawl
    MAX_PAGES = 3
    current_page = 0
    
    # Flag to track if we should stop due to reaching cutoff date
    stop_scraping = False
    
    def __init__(self, *args, **kwargs):
        super(MetalInjectionSpider, self).__init__(*args, **kwargs)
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
        
        # Find all review articles
        review_articles = response.css('article.zox-art-wrap')
        logging.debug(f"Found {len(review_articles)} review articles")
        
        for article in review_articles:
            # Extract review URL
            review_url = article.css('div.zox-art-grid a::attr(href)').get()
            logging.debug(f"Found review URL: {review_url}")
            
            if review_url:
                # Extract publication date from article list if available
                pub_date = None
                pub_date_elem = article.css('time.zox-post-date::attr(datetime)').get()
                if pub_date_elem:
                    try:
                        pub_date = datetime.datetime.fromisoformat(pub_date_elem.replace('Z', '+00:00')).date()
                        
                        # Check if this review is older than our cutoff date
                        if self.cutoff_date and pub_date < self.cutoff_date:
                            self.logger.info(f"Found review dated {pub_date.isoformat()} which is before cutoff date {self.cutoff_date.isoformat()}")
                            self.logger.info("Setting stop flag for future pages")
                            self.stop_scraping = True
                            continue
                    except ValueError:
                        pass
                
                yield scrapy.Request(
                    url=review_url,
                    callback=self.parse_review,
                    meta={'review_url': review_url, 'pub_date': pub_date}
                )
        
        # If we've reached the cutoff date or MAX_PAGES, don't follow pagination
        if self.stop_scraping or self.current_page >= self.MAX_PAGES:
            return
            
        # Follow pagination
        next_page = response.css('div.zox-inf-more a::attr(href)').get()
        if next_page:
            logging.debug(f"Following next page: {next_page}")
            yield scrapy.Request(url=next_page, callback=self.parse)
    
    def parse_review(self, response):
        # Extract publication date
        pub_date = None
        if 'pub_date' in response.meta and response.meta['pub_date']:
            pub_date = response.meta['pub_date']
        else:
            # Try to extract from the page
            pub_date_elem = response.css('time.zox-post-date::attr(datetime)').get()
            if pub_date_elem:
                try:
                    pub_date = datetime.datetime.fromisoformat(pub_date_elem.replace('Z', '+00:00')).date()
                except ValueError:
                    pass
        
        # Check if this review is older than our cutoff date
        if self.cutoff_date and pub_date and pub_date < self.cutoff_date:
            self.logger.info(f"Skipping review dated {pub_date.isoformat()} as it's before cutoff date {self.cutoff_date.isoformat()}")
            self.stop_scraping = True
            return
            
        # Extract review title
        title = response.css('h1.zox-post-title::text').get()
        logging.debug(f"Found title: {title}")
        if not title:
            return
        
        # Try to directly parse titles in various formats including "EP Review:"
        if "Review:" in title:
            # Extract the part after "Review:"
            after_review = title.split("Review:", 1)[1].strip()
            
            # Try to extract an all-caps band name
            band_album_match = re.match(r'\s*([A-Z][A-Z\s\']+)(?:\s+)(.+?)(?:\s*$|\|)', after_review)
            
            if band_album_match:
                # We found what appears to be an all-caps band name followed by the album title
                band_name = band_album_match.group(1).strip()
                album_name = band_album_match.group(2).strip()
                
                # Handle special cases for multi-word band names that might be parsed incorrectly
                if band_name == "THE HALO EFFECT":
                    album_name = album_name
                elif band_name == "HARAKIRI FOR THE SKY":
                    album_name = album_name
                elif band_name == "STICK TO YOUR GUNS":
                    album_name = album_name
                # Handle the ENFORCED A case specifically - "A" is part of the album title
                elif band_name == "ENFORCED A":
                    band_name = "ENFORCED"
                    album_name = "A " + album_name
                
                logging.debug(f"Parsed from title - band: {band_name}, album: {album_name}")
            else:
                # If we can't match the pattern, return
                logging.debug(f"Could not parse title: {title}")
                return
        else:
            # If there's no "Review:" in the title, just return
            logging.debug(f"No 'Review:' found in title: {title}")
            return
        
        # Extract review date - first try schema.org metadata
        review_date = None
        review_date_meta = response.css('div.rwp-review meta[property="datePublished"]::attr(content)').get()
        if review_date_meta:
            try:
                review_date = datetime.datetime.strptime(review_date_meta, "%Y-%m-%d").date()
                logging.debug(f"Found review date from schema.org: {review_date}")
            except ValueError:
                logging.debug(f"Could not parse schema.org review date: {review_date_meta}")
        
        # If no date found, try the regular post date
        if not review_date:
            # Update CSS selector to match the actual HTML structure on the Metal Injection website
            review_date_str = response.css('time.post-date.updated::attr(datetime)').get() or response.meta.get('pub_date')
            if review_date_str:
                try:
                    review_date = datetime.datetime.fromisoformat(review_date_str.replace('Z', '+00:00')).date()
                    logging.debug(f"Found review date from post: {review_date}")
                except ValueError:
                    logging.debug(f"Could not parse review date: {review_date_str}")
        
        # Extract review content
        review_content = ' '.join(response.css('div.zox-post-body p::text').getall())
        logging.debug(f"Found review content length: {len(review_content)}")
        
        # Extract rating - first try the red box rating
        rating = None
        # Look for the rating in the rwp-review-wrap box
        rating_value = response.css('div.rwp-review-wrap span.rwp-overlall-score-value::text').get()
        if rating_value:
            try:
                rating = float(rating_value)
                logging.debug(f"Found rating from review box: {rating}")
            except ValueError:
                pass
        
        # If no rating found in box, try to find it in the text
        if not rating:
            rating_pattern = r'(\d+(\.\d+)?)\s*/\s*10'
            rating_match = re.search(rating_pattern, review_content)
            if rating_match:
                try:
                    rating = float(rating_match.group(1))
                    logging.debug(f"Found rating from text: {rating}")
                except ValueError:
                    pass
        
        # Extract album cover
        album_art_url = None
        # Try multiple selectors to find the album art
        album_art_selectors = [
            'meta[property="og:image"]::attr(content)',  # Open Graph image
            'meta[name="twitter:image"]::attr(content)',  # Twitter card image
            'div.zox-post-main-img img::attr(src)',  # Main post image
            'div.zox-post-body img::attr(src)',  # First image in the post body
            'div.zox-art-img img::attr(src)',  # Article image
            'div.zox-img-wrap img::attr(src)'  # Generic image wrapper
        ]
        
        for selector in album_art_selectors:
            potential_url = response.css(selector).get()
            if potential_url:
                album_art_url = potential_url
                break
                
        logging.debug(f"Found album art URL: {album_art_url}")
        
        # Extract genre
        genre = None
        genre_patterns = [
            r'genre: ([^\.]+)',
            r'style: ([^\.]+)',
            r'(\w+\s+metal)',
            r'(black metal|death metal|doom metal|thrash metal|heavy metal|progressive metal|folk metal|power metal|speed metal)',
        ]
        
        for pattern in genre_patterns:
            genre_match = re.search(pattern, review_content, re.IGNORECASE)
            if genre_match:
                genre = genre_match.group(1).strip()
                logging.debug(f"Found genre: {genre}")
                break
        
        # Extract external review ID from URL
        external_review_id = None
        review_url = response.meta.get('review_url')
        if review_url:
            # Parse the URL path
            parsed_url = urlparse(review_url)
            path = parsed_url.path
            
            # Extract the last part of the path as the external review ID
            # This will be the unique slug for this review
            path_parts = path.strip('/').split('/')
            if path_parts:
                external_review_id = path_parts[-1]
                logging.debug(f"Extracted external_review_id: {external_review_id}")
        
        # Search for the album on Apple Music
        apple_music_data = None
        if apple_music.is_configured():
            apple_music_data = apple_music.search_album(band_name, album_name)
            if apple_music_data:
                logging.debug("Found album on Apple Music")
        
        # Create album data
        album_data = {
            'band_name': band_name,
            'album_name': album_name,
            'release_date': review_date,  # Using review date as an estimate
            'genre': genre,
            'album_art_url': album_art_url,
            'apple_music_url': apple_music_data.get('url') if apple_music_data else None,
            'apple_music_id': apple_music_data.get('id') if apple_music_data else None,
            'reviews': [{
                'source': 'Metal Injection',
                'author': self.extract_author(response),
                'rating': rating,
                'review_text': review_content[:1000] if review_content else None,  # Truncate for storage
                'review_url': review_url,
                'review_date': review_date,
                'external_review_id': external_review_id  # Add the external review ID
            }]
        }
        
        logging.debug(f"Successfully processed: {band_name} - {album_name}")
        
        # Look for tracklist
        yield scrapy.Request(
            url=response.url,
            callback=self.parse_tracklist,
            meta={'album_data': album_data},
            dont_filter=True
        )
    
    def parse_tracklist(self, response):
        album_data = response.meta.get('album_data')
        
        # Try to find the tracklist in the review
        tracklist_section = None
        potential_tracklist_sections = [
            response.xpath('//ol/li'),  # Ordered lists are often used for tracklists
            response.xpath('//ul/li'),  # Unordered lists might be used too
            response.css('div.tracklist'),  # Some sites have specific tracklist divs
            response.css('div.tracklist-section li'),  # Another common tracklist format
            response.css('div.track-listing li'),  # Another common format
            response.xpath('//h3[contains(text(), "Tracklist") or contains(text(), "Track List") or contains(text(), "Track Listing")]/following-sibling::ol/li'),  # Lists after tracklist heading
            response.xpath('//h3[contains(text(), "Tracklist") or contains(text(), "Track List") or contains(text(), "Track Listing")]/following-sibling::ul/li'),  # Unordered lists after tracklist heading
            response.xpath('//strong[contains(text(), "Tracklist") or contains(text(), "Track List")]/following::ol/li'),  # Lists after strong tracklist text
            response.xpath('//strong[contains(text(), "Tracklist") or contains(text(), "Track List")]/following::ul/li'),  # Unordered lists after strong tracklist text
            response.xpath('//p[contains(text(), "Tracklist") or contains(text(), "Track List")]/following-sibling::ol/li'),  # Lists after paragraph with tracklist
            response.xpath('//p[contains(text(), "Tracklist") or contains(text(), "Track List")]/following-sibling::ul/li'),  # Unordered lists after paragraph with tracklist
            response.xpath('//div[contains(@class, "zox-post-body")]//ol/li'),  # Any ordered list in the post body
            response.xpath('//div[contains(@class, "zox-post-body")]//ul/li'),  # Any unordered list in the post body
        ]
        
        for section in potential_tracklist_sections:
            if section and len(section) > 2 and len(section) < 30:  # Most albums have between 3 and 30 tracks
                tracklist_section = section
                logging.debug(f"Found potential tracklist with {len(section)} items")
                break
        
        songs = []
        if tracklist_section:
            for i, track_element in enumerate(tracklist_section, 1):
                track_text = track_element.css('::text').get()
                if track_text:
                    track_text = track_text.strip()
                    # Try to separate track number from title if present
                    track_match = re.match(r'(?:^|\s)(\d+)[\.)\s-]+\s*(.+)', track_text)
                    if track_match:
                        track_number = int(track_match.group(1))
                        title = track_match.group(2).strip()
                    else:
                        track_number = i
                        title = track_text
                    
                    # Also look for track time in parentheses or brackets
                    duration = None
                    duration_match = re.search(r'[\(\[]([\d:]+)[\)\]]', title)
                    if duration_match:
                        time_str = duration_match.group(1)
                        # Remove the duration from the title
                        title = re.sub(r'[\(\[]([\d:]+)[\)\]]', '', title).strip()
                        # Convert MM:SS to seconds
                        try:
                            time_parts = time_str.split(':')
                            if len(time_parts) == 2:
                                minutes, seconds = map(int, time_parts)
                                duration = minutes * 60 + seconds
                        except ValueError:
                            pass
                    
                    songs.append({
                        'track_number': track_number,
                        'title': title,
                        'duration': duration
                    })
                    logging.debug(f"Added track: {track_number}. {title} ({duration} seconds)")
        
        # If no tracklist was found in lists, try to extract it from paragraphs or text
        if not songs:
            # Look for text that might contain track information
            review_paragraphs = response.css('div.zox-post-body p::text').getall()
            review_text = ' '.join(review_paragraphs)
            
            # Try to find a tracklist section
            tracklist_section_match = re.search(r'track\s*list(?:ing)?:?\s*((?:[^\.]+\.){3,})', review_text, re.IGNORECASE)
            if tracklist_section_match:
                tracklist_text = tracklist_section_match.group(1)
                # Split by lines or periods
                track_lines = re.split(r'[\.\n]+', tracklist_text)
                for i, line in enumerate(track_lines, 1):
                    line = line.strip()
                    if line:
                        # Try to find a track number
                        track_match = re.match(r'(\d+)[\.)\s-]+\s*(.+)', line)
                        if track_match:
                            track_number = int(track_match.group(1))
                            title = track_match.group(2).strip()
                        else:
                            track_number = i
                            title = line
                        
                        songs.append({
                            'track_number': track_number,
                            'title': title,
                            'duration': None
                        })
                        logging.debug(f"Added track from text: {track_number}. {title}")
            
            # If still no songs, look for paragraphs that might be individual tracks
            if not songs:
                # Look for paragraphs that might be tracks (numbered paragraphs)
                track_paragraphs = []
                for p in review_paragraphs:
                    p = p.strip()
                    # Check if paragraph starts with a number followed by a period or dash
                    if re.match(r'^\d+[\.\)-]', p):
                        track_paragraphs.append(p)
                
                # If we found at least 3 paragraphs that look like tracks, process them
                if len(track_paragraphs) >= 3:
                    for i, p in enumerate(track_paragraphs, 1):
                        # Try to extract track number and title
                        track_match = re.match(r'(\d+)[\.)\s-]+\s*(.+)', p)
                        if track_match:
                            track_number = int(track_match.group(1))
                            title = track_match.group(2).strip()
                            
                            # Look for duration
                            duration = None
                            duration_match = re.search(r'[\(\[]([\d:]+)[\)\]]', title)
                            if duration_match:
                                time_str = duration_match.group(1)
                                # Remove the duration from the title
                                title = re.sub(r'[\(\[]([\d:]+)[\)\]]', '', title).strip()
                                # Convert MM:SS to seconds
                                try:
                                    time_parts = time_str.split(':')
                                    if len(time_parts) == 2:
                                        minutes, seconds = map(int, time_parts)
                                        duration = minutes * 60 + seconds
                                except ValueError:
                                    pass
                            
                            songs.append({
                                'track_number': track_number,
                                'title': title,
                                'duration': duration
                            })
                            logging.debug(f"Added track from paragraph: {track_number}. {title} ({duration} seconds)")
                
                # If still no songs, try to find song titles in quotes
                if not songs:
                    # Try to extract song titles from quoted text in the review text
                    quoted_text = re.findall(r'"([^"]+)"', review_text)
                    if len(quoted_text) >= 3:  # If we have at least 3 potential song titles
                        self.logger.debug(f"Found {len(quoted_text)} potential song titles from quotes")
                        
                        # Clean up the titles and add them to the songs list
                        track_number = 1
                        for title in quoted_text:
                            # Clean up the title
                            cleaned_title = title.strip()
                            
                            # Skip titles that are too long (likely not song titles but quotes)
                            if len(cleaned_title) > 50:
                                continue
                            
                            # Remove trailing punctuation and unwanted characters
                            cleaned_title = re.sub(r'[,.;:!?"\'\]\)]+$', '', cleaned_title)
                            
                            # Skip titles that are likely not song titles
                            skip_phrases = ['and', 'sounds like', 'is', 'was', 'were', 'has', 'have', 'had', 'will', 'would']
                            if any(cleaned_title.lower().endswith(f" {phrase}") for phrase in skip_phrases):
                                continue
                            
                            # Skip titles that are too short after cleaning
                            if len(cleaned_title) < 3:
                                continue
                            
                            # Skip titles that are likely not song titles based on common words
                            if cleaned_title.lower() in ['the', 'and', 'but', 'or', 'nor', 'for', 'yet', 'so']:
                                continue
                            
                            # Skip titles that contain specific patterns that indicate they're not song titles
                            if any(pattern in cleaned_title.lower() for pattern in [
                                "i felt", "i think", "i was", "i'm", "i am", "i have", 
                                "we felt", "we think", "we were", "we're", "we are", "we have",
                                "it's more", "it is more", "it was more", "it has more",
                                "than anything", "sounds like", "is kind of like", "is mostly"
                            ]):
                                continue
                            
                            # Add the cleaned title to the songs list
                            songs.append({
                                'track_number': track_number,
                                'title': cleaned_title,
                                'duration': None
                            })
                            self.logger.debug(f"Added track from quotes: {track_number}. {cleaned_title}")
                            track_number += 1
        
        album_data['songs'] = songs
        yield album_data
    
    def extract_author(self, response):
        """Extract the author of the review."""
        # First try to get author from schema.org metadata
        author = response.css('div.rwp-review meta[property="author"] meta[property="name"]::attr(content)').get()
        
        # If not found, try regular article author patterns
        if not author:
            author = response.css('span.zox-author-name a::text').get()
        if not author:
            author = response.css('span.zox-author-name::text').get()
        if not author:
            author = response.css('a.zox-author-name::text').get()
        if not author:
            author = response.css('p.zox-author-name::text').get()
            
        return author.strip() if author else None 
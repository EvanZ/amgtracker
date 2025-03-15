#!/usr/bin/env python3

import logging
import psycopg2
import datetime
from psycopg2 import sql

class MetalAlbumsPipeline:
    """
    Pipeline to save metal albums to the database.
    """
    
    def __init__(self, db_url=None):
        self.db_url = db_url or "postgresql://localhost/metal_albums_db"
        self.conn = None
        self.cur = None
        self.logger = logging.getLogger(__name__)
    
    @classmethod
    def from_crawler(cls, crawler):
        # Get DATABASE_URL from settings or use default
        db_url = crawler.settings.get('DATABASE_URL')
        return cls(db_url=db_url)
    
    def open_spider(self, spider):
        """
        Open a connection to the database when the spider starts.
        """
        try:
            self.logger.info(f"Opening connection to database: {self.db_url}")
            self.conn = psycopg2.connect(self.db_url)
            self.cur = self.conn.cursor()
            self.logger.info("Database connection opened successfully")
        except Exception as e:
            self.logger.error(f"Error opening database connection: {e}")
            raise
    
    def close_spider(self, spider):
        """
        Close the database connection when the spider finishes.
        """
        if self.cur:
            self.cur.close()
        if self.conn:
            self.conn.close()
        self.logger.info("Database connection closed")
    
    def process_item(self, item, spider):
        """
        Process each scraped item by saving it to the database.
        """
        try:
            # Extract item data
            band_name = item.get('band_name')
            album_name = item.get('album_name')
            genre = item.get('genre')
            album_art_url = item.get('album_art_url')
            rating = item.get('rating')
            author = item.get('author')
            publication_date = item.get('publication_date')
            review_text = item.get('review_text')
            source = item.get('source', 'Angry Metal Guy')
            url = item.get('url')
            
            self.logger.info(f"Processing item: {band_name} - {album_name}")
            
            # First, check if the album already exists
            self.cur.execute(
                "SELECT id FROM albums WHERE band_name = %s AND album_name = %s",
                (band_name, album_name)
            )
            album_result = self.cur.fetchone()
            
            album_id = None
            if album_result:
                album_id = album_result[0]
                self.logger.info(f"Album already exists with ID: {album_id}")
                
                # Update the album with our improved data
                self.cur.execute(
                    """
                    UPDATE albums 
                    SET genre = %s, album_art_url = %s, updated_at = %s
                    WHERE id = %s
                    """,
                    (genre, album_art_url, datetime.datetime.now(), album_id)
                )
            else:
                # Add the album
                self.cur.execute(
                    """
                    INSERT INTO albums 
                    (band_name, album_name, genre, album_art_url, created_at, updated_at) 
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (band_name, album_name, genre, album_art_url, datetime.datetime.now(), datetime.datetime.now())
                )
                album_id = self.cur.fetchone()[0]
                self.logger.info(f"Created new album with ID: {album_id}")
            
            # Next, check if the review already exists
            self.cur.execute(
                "SELECT id FROM reviews WHERE album_id = %s AND source = %s",
                (album_id, source)
            )
            review_result = self.cur.fetchone()
            
            if review_result:
                review_id = review_result[0]
                self.logger.info(f"Review already exists with ID: {review_id}")
                
                # Update the review with our improved data
                self.cur.execute(
                    """
                    UPDATE reviews 
                    SET rating = %s, author = %s, review_text = %s, review_date = %s, updated_at = %s
                    WHERE id = %s
                    """,
                    (rating, author, review_text, publication_date, datetime.datetime.now(), review_id)
                )
            else:
                # Add the review
                self.cur.execute(
                    """
                    INSERT INTO reviews 
                    (album_id, source, author, rating, review_text, review_url, review_date, created_at, updated_at) 
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    RETURNING id
                    """,
                    (album_id, source, author, rating, review_text, url, publication_date, 
                     datetime.datetime.now(), datetime.datetime.now())
                )
                review_id = self.cur.fetchone()[0]
                self.logger.info(f"Created new review with ID: {review_id}")
            
            self.conn.commit()
            self.logger.info(f"Successfully saved: {band_name} - {album_name}")
            
            return item
            
        except Exception as e:
            self.logger.error(f"Error processing item: {e}")
            self.conn.rollback()
            raise 
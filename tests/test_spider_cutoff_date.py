#!/usr/bin/env python3

import os
import sys
import unittest
import datetime
from unittest.mock import patch, MagicMock

# Add the parent directory to the path to be able to import modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
from backend.scrapers.metalinjection_spider import MetalInjectionSpider
from backend.scrapers.metalstorm_spider import MetalStormSpider

class TestSpiderCutoffDate(unittest.TestCase):
    
    def setUp(self):
        # Set up environment variable for cutoff date
        os.environ['SCRAPY_CUTOFF_DATE'] = '2025-01-01'
        self.cutoff_date = datetime.datetime(2025, 1, 1).date()
        
    def tearDown(self):
        # Clean up environment variables
        if 'SCRAPY_CUTOFF_DATE' in os.environ:
            del os.environ['SCRAPY_CUTOFF_DATE']
    
    def test_angrymetalguy_spider_initialization(self):
        """Test if the AngryMetalGuySpider initializes with the cutoff date."""
        spider = AngryMetalGuySpider()
        self.assertEqual(spider.cutoff_date, self.cutoff_date)
        
    def test_metalinjection_spider_initialization(self):
        """Test if the MetalInjectionSpider initializes with the cutoff date."""
        spider = MetalInjectionSpider()
        self.assertEqual(spider.cutoff_date, self.cutoff_date)
        
    def test_metalstorm_spider_initialization(self):
        """Test if the MetalStormSpider initializes with the cutoff date."""
        spider = MetalStormSpider()
        self.assertEqual(spider.cutoff_date, self.cutoff_date)
    
    @patch('scrapy.Request')
    def test_angrymetalguy_date_filtering(self, mock_request):
        """Test if AngryMetalGuySpider filters reviews by date."""
        spider = AngryMetalGuySpider()
        
        # Create a mock response
        response = MagicMock()
        
        # Mock article with date before cutoff
        old_article = MagicMock()
        old_article.css().get.return_value = 'https://www.angrymetalguy.com/old-review/'
        old_date_elem = '2024-12-31T12:00:00Z'
        old_article.css('time.entry-date::attr(datetime)').get.return_value = old_date_elem
        
        # Mock article with date after cutoff
        new_article = MagicMock()
        new_article.css().get.return_value = 'https://www.angrymetalguy.com/new-review/'
        new_date_elem = '2025-01-02T12:00:00Z'
        new_article.css('time.entry-date::attr(datetime)').get.return_value = new_date_elem
        
        # Set up response with the mock articles
        response.css.return_value = [old_article, new_article]
        
        # Call the parse method
        list(spider.parse(response))
        
        # Verify that only one request was made (for the new article)
        # The old article should be filtered out
        self.assertEqual(mock_request.call_count, 1)
        
        # Verify that stop_scraping was set to True
        self.assertTrue(spider.stop_scraping)
    
    @patch('scrapy.Request')
    def test_metalinjection_date_filtering(self, mock_request):
        """Test if MetalInjectionSpider filters reviews by date."""
        spider = MetalInjectionSpider()
        
        # Create a mock response
        response = MagicMock()
        
        # Mock article with date before cutoff
        old_article = MagicMock()
        old_article.css().get.return_value = 'https://metalinjection.net/old-review/'
        old_date_elem = '2024-12-31T12:00:00Z'
        old_article.css('time.zox-post-date::attr(datetime)').get.return_value = old_date_elem
        
        # Mock article with date after cutoff
        new_article = MagicMock()
        new_article.css().get.return_value = 'https://metalinjection.net/new-review/'
        new_date_elem = '2025-01-02T12:00:00Z'
        new_article.css('time.zox-post-date::attr(datetime)').get.return_value = new_date_elem
        
        # Set up response with the mock articles
        response.css.return_value = [old_article, new_article]
        
        # Call the parse method
        list(spider.parse(response))
        
        # Verify that only one request was made (for the new article)
        # The old article should be filtered out
        self.assertEqual(mock_request.call_count, 1)
        
        # Verify that stop_scraping was set to True
        self.assertTrue(spider.stop_scraping)
    
    def test_angrymetalguy_review_page_date_filtering(self):
        """Test if AngryMetalGuySpider filters individual review pages by date."""
        spider = AngryMetalGuySpider()
        
        # Create a mock response for a review page
        response = MagicMock()
        response.url = 'https://www.angrymetalguy.com/old-review/'
        
        # Mock the publication date extraction to return a date before the cutoff
        with patch.object(spider, '_extract_publication_date', return_value=datetime.date(2024, 12, 31)):
            # Call the parse_review method
            result = list(spider.parse_review(response))
            
            # Verify that no items were yielded (since the review should be filtered out)
            self.assertEqual(len(result), 0)
            
            # Verify that stop_scraping was set to True
            self.assertTrue(spider.stop_scraping)
    
    def test_metalinjection_review_page_date_filtering(self):
        """Test if MetalInjectionSpider filters individual review pages by date."""
        spider = MetalInjectionSpider()
        
        # Create a mock response for a review page
        response = MagicMock()
        response.url = 'https://metalinjection.net/old-review/'
        response.meta = {}
        
        # Mock the CSS selector to return a date before the cutoff
        response.css().get.return_value = '2024-12-31T12:00:00Z'
        
        # Call the parse_review method
        result = list(spider.parse_review(response))
        
        # Verify that no items were yielded (since the review should be filtered out)
        self.assertEqual(len(result), 0)
        
        # Verify that stop_scraping was set to True
        self.assertTrue(spider.stop_scraping)

if __name__ == '__main__':
    unittest.main() 
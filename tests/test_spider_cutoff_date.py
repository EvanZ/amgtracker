"""Regression tests for the one supported review source."""
import os
import unittest
from unittest.mock import patch
from scrapy.http import HtmlResponse
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider

class SpiderTests(unittest.TestCase):
    def parse(self,day):
        html=f'<h1 class="entry-title">Some-Band – An Album Review</h1><div class="entry-meta"><i>on</i> December {day}, 2026 <i>in</i></div><div class="post-tags"><a>4.0</a></div><div class="entry-content"><p>Sample test text.</p></div>'
        with patch.dict(os.environ,{'SCRAPY_CUTOFF_DATE':'2026-12-15'}):
            spider=AngryMetalGuySpider()
        return list(spider.parse_review(HtmlResponse(url='https://www.angrymetalguy.com/test/',body=html.encode(),encoding='utf-8')))
    def test_old_review_skipped(self):self.assertEqual(self.parse('01'),[])
    def test_recent_review_and_hyphenated_band(self):
        items=self.parse('20');self.assertEqual(len(items),1)
        self.assertEqual(items[0]['album']['band_name'],'Some-Band')
        self.assertEqual(items[0]['review']['rating'],4)

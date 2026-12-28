"""Scrape to a temporary JSON feed; never import or open the catalog database."""
import json
import os
import sys
from scrapy.crawler import CrawlerProcess
from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider

if __name__ == '__main__':
    target=sys.argv[1]
    process=CrawlerProcess(settings={
        'ROBOTSTXT_OBEY':True,'TELNETCONSOLE_ENABLED':False,'REMOTE_CONTROL_ENABLED':False,'USER_AGENT':'AMGTracker/2.0 (+https://amgtracker.toplines.app)',
        'CONCURRENT_REQUESTS':2,'CONCURRENT_REQUESTS_PER_DOMAIN':1,'DOWNLOAD_DELAY':2,
        'AUTOTHROTTLE_ENABLED':True,'AUTOTHROTTLE_START_DELAY':2,'AUTOTHROTTLE_MAX_DELAY':30,
        'DOWNLOAD_TIMEOUT':30,'RETRY_TIMES':2,'RETRY_HTTP_CODES':[429,500,502,503,504],
        'COOKIES_ENABLED':False,'ITEM_PIPELINES':{},'LOG_LEVEL':'INFO',
        'CLOSESPIDER_TIMEOUT':1200,'FEEDS':{target:{'format':'json','encoding':'utf-8','overwrite':True}},
    })
    crawler=process.create_crawler(AngryMetalGuySpider)
    process.crawl(crawler)
    process.start()
    stats=crawler.stats.get_stats()
    if crawler.spider.page_limit_reached and not crawler.spider.stop_scraping:
        raise SystemExit('The page limit was reached before the newest stored review date; no catalog changes were submitted')
    if stats.get('finish_reason') != 'finished' or stats.get('log_count/ERROR',0) or stats.get('downloader/exception_count',0) or stats.get('httperror/response_ignored_count',0) or stats.get('robotstxt/forbidden',0):
        raise SystemExit('Scrape was incomplete; no catalog changes were submitted')
    # Zero recent reviews is valid only if we successfully inspected review pages.
    if not stats.get('response_received_count') or stats.get('response_received_count',0)<2:
        raise SystemExit('No review pages were inspected')
    print(json.dumps({'items':stats.get('item_scraped_count',0),'responses':stats.get('response_received_count',0)}))

#!/usr/bin/env python3

import os
import sys
import importlib
import inspect
import logging
from pprint import pprint

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
)
logger = logging.getLogger(__name__)

def check_scrapy_setup():
    """Check the Scrapy setup and configuration."""
    logger.info("Checking Scrapy setup...")
    
    # Check if we can import scrapy
    try:
        import scrapy
        logger.info(f"Scrapy version: {scrapy.__version__}")
    except ImportError:
        logger.error("Scrapy is not installed! Please install it with: pip install scrapy")
        return
    
    # Check if the spider exists
    try:
        from backend.scrapers.angrymetalguy_spider import AngryMetalGuySpider
        logger.info(f"AngryMetalGuySpider found: {AngryMetalGuySpider.name}")
    except ImportError:
        logger.error("Could not import AngryMetalGuySpider")
        return
    
    # Check for settings.py
    try:
        from scrapy.utils.project import get_project_settings
        settings = get_project_settings()
        logger.info("Scrapy settings found:")
        
        # Check critical settings
        important_settings = [
            'ITEM_PIPELINES',
            'DATABASE_URL',
            'BOT_NAME',
            'SPIDER_MODULES',
            'NEWSPIDER_MODULE',
            'ROBOTSTXT_OBEY'
        ]
        
        for setting in important_settings:
            value = settings.get(setting)
            logger.info(f"  {setting}: {value}")
        
        # Check if there's a pipeline for saving to the database
        item_pipelines = settings.get('ITEM_PIPELINES', {})
        has_db_pipeline = False
        for pipeline, priority in item_pipelines.items():
            logger.info(f"  Pipeline: {pipeline} (priority: {priority})")
            if 'db' in pipeline.lower() or 'database' in pipeline.lower() or 'sql' in pipeline.lower():
                has_db_pipeline = True
        
        if not has_db_pipeline:
            logger.warning("No database pipeline found in ITEM_PIPELINES! Items may not be saved to the database.")
    
    except ImportError:
        logger.error("Could not import Scrapy settings")
    
    # Check the project structure
    project_dirs = [
        'backend',
        'backend/scrapers',
        'backend/api',
        'backend/pipelines'
    ]
    
    logger.info("Checking project structure:")
    for directory in project_dirs:
        exists = os.path.isdir(directory)
        logger.info(f"  {directory}: {'exists' if exists else 'not found'}")
    
    # Check for the refresh script
    refresh_script = 'refresh_angrymetalguy_2025.py'
    if os.path.isfile(refresh_script):
        logger.info(f"Found refresh script: {refresh_script}")
        with open(refresh_script, 'r') as f:
            content = f.read()
            logger.info(f"Script size: {len(content)} bytes")
            
            # Check for key components in the script
            checks = {
                'Database cleanup': 'cleanup' in content.lower(),
                'Spider execution': 'crawl' in content.lower() or 'process.start' in content.lower(),
                'Error handling': 'except' in content.lower(),
            }
            
            for check, result in checks.items():
                logger.info(f"  {check}: {'found' if result else 'not found'}")
    else:
        logger.error(f"Refresh script not found: {refresh_script}")
    
    logger.info("Setup check completed.")

if __name__ == "__main__":
    check_scrapy_setup() 
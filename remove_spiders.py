#!/usr/bin/env python
import os
import sys
import logging
import shutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

def main():
    try:
        # Define the spiders to remove
        spiders_to_remove = [
            'backend/scrapers/metalinjection_spider.py',
            'backend/scrapers/metalstorm_spider.py'
        ]
        
        # Backup directory
        backup_dir = 'removed_spiders_backup'
        os.makedirs(backup_dir, exist_ok=True)
        
        # Check if the files exist
        existing_spiders = []
        for spider_file in spiders_to_remove:
            if os.path.exists(spider_file):
                existing_spiders.append(spider_file)
                
        if not existing_spiders:
            logger.info("No spider files found to remove. They may have been already removed.")
            return 0
            
        # Confirm with user
        logger.info(f"Found {len(existing_spiders)} spider files to remove:")
        for file in existing_spiders:
            logger.info(f"  - {file}")
            
        confirm = input(f"Are you sure you want to remove these {len(existing_spiders)} spider files? They will be backed up to '{backup_dir}/'. (y/n): ")
        
        if confirm.lower() != 'y':
            logger.info("Operation cancelled.")
            return 0
            
        # Copy and remove the files
        for spider_file in existing_spiders:
            # Create backup
            backup_file = os.path.join(backup_dir, os.path.basename(spider_file))
            shutil.copy2(spider_file, backup_file)
            logger.info(f"Backed up {spider_file} to {backup_file}")
            
            # Remove the original file
            os.remove(spider_file)
            logger.info(f"Removed {spider_file}")
            
        logger.info(f"Successfully removed {len(existing_spiders)} spider files. They have been backed up to '{backup_dir}/'")
        
        # Also remove other script files related to these spiders
        related_files = [
            'run_metalstorm.py',
            'fetch_architects_review.py',
            'check_architects_review.py'
        ]
        
        existing_related = []
        for file in related_files:
            if os.path.exists(file):
                existing_related.append(file)
                
        if existing_related:
            logger.info(f"Found {len(existing_related)} related files:")
            for file in existing_related:
                logger.info(f"  - {file}")
                
            confirm = input(f"Do you also want to remove these {len(existing_related)} related files? They will be backed up to '{backup_dir}/'. (y/n): ")
            
            if confirm.lower() == 'y':
                for file in existing_related:
                    # Create backup
                    backup_file = os.path.join(backup_dir, os.path.basename(file))
                    shutil.copy2(file, backup_file)
                    logger.info(f"Backed up {file} to {backup_file}")
                    
                    # Remove the original file
                    os.remove(file)
                    logger.info(f"Removed {file}")
                    
                logger.info(f"Successfully removed {len(existing_related)} related files.")
        
        logger.info("All unwanted spider files have been removed. Only AngryMetalGuy spider remains.")
        
    except Exception as e:
        logger.error(f"Error: {e}")
        return 1
        
    return 0

if __name__ == "__main__":
    sys.exit(main()) 
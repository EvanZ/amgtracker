import os
from src.db.database import engine
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def check_database_config():
    # Check environment variables
    logger.info("Checking database configuration...")
    
    # Check if database URL is set
    db_url = os.getenv('DATABASE_URL')
    if db_url:
        logger.info(f"Database URL is set: {db_url}")
    else:
        logger.error("DATABASE_URL environment variable is not set!")
    
    # Check if database exists
    try:
        connection = engine.connect()
        logger.info("Successfully connected to the database!")
        
        # Try to create tables if they don't exist
        from src.db.database import Base
        Base.metadata.create_all(engine)
        logger.info("Database tables are ready!")
        
        connection.close()
        return True
    except Exception as e:
        logger.error(f"Failed to connect to the database: {str(e)}")
        return False

if __name__ == "__main__":
    check_database_config() 
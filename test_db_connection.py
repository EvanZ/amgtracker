from src.db.database import db, engine
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def test_connection():
    try:
        # Try to connect to the database
        connection = engine.connect()
        logger.info("Successfully connected to the database!")
        
        # Try to execute a simple query
        result = connection.execute("SELECT 1")
        logger.info("Successfully executed a test query!")
        
        connection.close()
        return True
    except Exception as e:
        logger.error(f"Failed to connect to the database: {str(e)}")
        return False

if __name__ == "__main__":
    test_connection() 
#!/usr/bin/env python3
import os
import sys
import logging
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError, ProgrammingError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_database():
    """Create the database if it doesn't exist."""
    # Get database settings from environment
    db_name = os.environ.get('DB_NAME', 'metal_albums_db')
    db_user = os.environ.get('DB_USER', 'postgres')
    db_password = os.environ.get('DB_PASSWORD', 'postgres')
    db_host = os.environ.get('DB_HOST', 'localhost')
    db_port = os.environ.get('DB_PORT', '5432')
    
    # Connect to the postgres database to create our database
    postgres_url = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/postgres"
    logger.info(f"Connecting to PostgreSQL at {db_host}:{db_port}")
    
    try:
        engine = create_engine(postgres_url)
        conn = engine.connect()
        
        # Check if database exists
        check_query = text(f"SELECT 1 FROM pg_database WHERE datname='{db_name}'")
        result = conn.execute(check_query)
        exists = result.scalar() is not None
        
        if exists:
            logger.info(f"Database '{db_name}' already exists.")
        else:
            logger.info(f"Database '{db_name}' does not exist. Creating it...")
            
            # Create database - autocommit needed for CREATE DATABASE
            conn.execute(text("COMMIT"))  # Close any open transaction
            conn.execute(text(f"CREATE DATABASE {db_name}"))
            logger.info(f"Database '{db_name}' created successfully.")
        
        conn.close()
        
        # Now connect to the new database and create tables
        db_url = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        logger.info(f"Connecting to the new database at {db_host}:{db_port}/{db_name}")
        
        try:
            engine = create_engine(db_url)
            conn = engine.connect()
            
            # Import models and create tables
            from src.db.database import Base
            Base.metadata.create_all(engine)
            
            logger.info("Database tables created successfully.")
            conn.close()
            
            return True
        except Exception as e:
            logger.error(f"Error creating tables: {e}")
            return False
        
    except Exception as e:
        logger.error(f"Error creating database: {e}")
        logger.error("Make sure PostgreSQL is running and your credentials are correct.")
        logger.error(f"Connection URL: postgresql://{db_user}:***@{db_host}:{db_port}/postgres")
        return False

if __name__ == "__main__":
    logger.info("PostgreSQL Database Creation Tool")
    logger.info("================================")
    
    if create_database():
        logger.info("Database setup completed successfully!")
        sys.exit(0)
    else:
        logger.error("Database setup failed.")
        sys.exit(1) 
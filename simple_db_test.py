#!/usr/bin/env python3
"""
Simple script to test PostgreSQL connection.
This script doesn't rely on any project code, just bare SQLAlchemy.
"""
import os
import sys
from sqlalchemy import create_engine, text
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_postgres_connection():
    """Test connection to PostgreSQL."""
    # Get connection parameters from environment or use defaults
    db_user = os.environ.get('DB_USER', 'postgres')
    db_password = os.environ.get('DB_PASSWORD', 'postgres')
    db_host = os.environ.get('DB_HOST', 'localhost')
    db_port = os.environ.get('DB_PORT', '5432')
    
    # Try connecting to the PostgreSQL server first (postgres database)
    postgres_url = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/postgres"
    
    try:
        logger.info(f"Attempting to connect to PostgreSQL at {db_host}:{db_port}")
        engine = create_engine(postgres_url)
        
        with engine.connect() as connection:
            logger.info("Successfully connected to PostgreSQL!")
            
            # Execute a simple query
            result = connection.execute(text("SELECT version()"))
            version = result.scalar()
            logger.info(f"PostgreSQL version: {version}")
            
            # List all databases
            result = connection.execute(text("SELECT datname FROM pg_database"))
            databases = [row[0] for row in result]
            logger.info(f"Available databases: {', '.join(databases)}")
            
        return True
    except Exception as e:
        logger.error(f"Failed to connect to PostgreSQL: {e}")
        
        # Show connection parameters for debugging
        logger.info(f"Connection parameters:")
        logger.info(f"  DB_USER: {db_user}")
        logger.info(f"  DB_PASSWORD: {'*' * len(db_password)}")  # Hide actual password
        logger.info(f"  DB_HOST: {db_host}")
        logger.info(f"  DB_PORT: {db_port}")
        
        logger.info("Please check if PostgreSQL is running and your connection details are correct.")
        return False

if __name__ == "__main__":
    if test_postgres_connection():
        logger.info("Database connection test successful!")
    else:
        logger.error("Database connection test failed.")
        sys.exit(1) 
#!/usr/bin/env python3
import os
import sys
import logging
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import OperationalError, ProgrammingError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def create_database():
    """Create the database if it doesn't exist using SQLAlchemy."""
    try:
        # Get database settings from environment
        db_name = os.environ.get('DB_NAME', 'metal_albums_db')
        db_user = os.environ.get('DB_USER', 'postgres')
        db_password = os.environ.get('DB_PASSWORD', 'postgres')
        db_host = os.environ.get('DB_HOST', 'localhost')
        db_port = os.environ.get('DB_PORT', '5432')
        
        # Connect to the postgres database to create our database
        postgres_url = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/postgres"
        logger.info(f"Connecting to PostgreSQL at {db_host}:{db_port}")
        
        engine = create_engine(postgres_url)
        conn = engine.connect()
        
        # Don't use parameters here to avoid SQL injection - db_name is from env vars
        # Check if database exists
        check_query = text(f"SELECT 1 FROM pg_database WHERE datname='{db_name}'")
        result = conn.execute(check_query)
        exists = result.scalar() is not None
        
        if exists:
            logger.info(f"Database '{db_name}' already exists.")
        else:
            # Create database - autocommit needed for CREATE DATABASE
            conn.execute(text("COMMIT"))  # Close any open transaction
            conn.execute(text(f"CREATE DATABASE {db_name}"))
            logger.info(f"Database '{db_name}' created successfully.")
        
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error creating database: {e}")
        return False

def check_connection():
    """Check if we can connect to the database."""
    try:
        # Get database settings from environment
        db_name = os.environ.get('DB_NAME', 'metal_albums_db')
        db_user = os.environ.get('DB_USER', 'postgres')
        db_password = os.environ.get('DB_PASSWORD', 'postgres')
        db_host = os.environ.get('DB_HOST', 'localhost')
        db_port = os.environ.get('DB_PORT', '5432')
        
        # Create the SQLAlchemy connection URL
        db_url = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        logger.info(f"Testing connection to {db_host}:{db_port}/{db_name}")
        
        # Try to connect to the database
        engine = create_engine(db_url)
        conn = engine.connect()
        conn.close()
        
        logger.info("Successfully connected to the database!")
        return True
    except Exception as e:
        logger.error(f"Failed to connect to the database: {e}")
        return False

def run_migrations():
    """Run database migrations using SQLAlchemy models."""
    try:
        logger.info("Running database migrations...")
        
        # Import after database is created
        from src.db.database import Base, engine
        
        # Create all tables defined in models
        Base.metadata.create_all(engine)
        
        logger.info("Database tables created successfully.")
        return True
    except Exception as e:
        logger.error(f"Error running migrations: {e}")
        return False

if __name__ == "__main__":
    logger.info("Initializing PostgreSQL database...")
    
    if not check_connection():
        # Try to create the database first
        if not create_database():
            logger.error("Failed to create database. Please check your PostgreSQL configuration.")
            logger.error("Make sure PostgreSQL is running and your connection details are correct.")
            logger.error("Check the following environment variables: DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME")
            sys.exit(1)
        
        # Try connecting again after creating the database
        if not check_connection():
            logger.error("Still unable to connect after creating the database.")
            sys.exit(1)
    
    if not run_migrations():
        logger.error("Failed to run database migrations.")
        sys.exit(1)
    
    logger.info("Database initialization completed successfully!") 
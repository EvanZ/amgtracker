#!/usr/bin/env python3
import subprocess
import os
import sys
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_postgres_installed():
    """Check if PostgreSQL is installed."""
    try:
        result = subprocess.run(['which', 'psql'], capture_output=True, text=True)
        if result.returncode == 0:
            logger.info("PostgreSQL client found at: " + result.stdout.strip())
            return True
        else:
            logger.error("PostgreSQL client (psql) not found. Please install PostgreSQL first.")
            return False
    except Exception as e:
        logger.error(f"Error checking PostgreSQL installation: {e}")
        return False

def create_database():
    """Create the database if it doesn't exist."""
    try:
        # Get database settings from environment
        db_name = os.environ.get('DB_NAME', 'metal_albums_db')
        db_user = os.environ.get('DB_USER', 'postgres')
        db_password = os.environ.get('DB_PASSWORD', 'postgres')
        db_host = os.environ.get('DB_HOST', 'localhost')
        db_port = os.environ.get('DB_PORT', '5432')
        
        # Create database if it doesn't exist
        logger.info(f"Creating database '{db_name}' if it doesn't exist...")
        
        # Check if database exists
        check_cmd = f'psql -U {db_user} -h {db_host} -p {db_port} -t -c "SELECT 1 FROM pg_database WHERE datname=\'{db_name}\'"'
        if db_password:
            os.environ['PGPASSWORD'] = db_password
            
        result = subprocess.run(check_cmd, shell=True, capture_output=True, text=True)
        
        if result.stdout.strip():
            logger.info(f"Database '{db_name}' already exists.")
        else:
            # Create the database
            create_cmd = f'createdb -U {db_user} -h {db_host} -p {db_port} {db_name}'
            result = subprocess.run(create_cmd, shell=True, capture_output=True, text=True)
            
            if result.returncode == 0:
                logger.info(f"Database '{db_name}' created successfully.")
            else:
                logger.error(f"Error creating database: {result.stderr}")
                return False
                
        return True
    except Exception as e:
        logger.error(f"Error creating database: {e}")
        return False

def run_migrations():
    """Run database migrations."""
    try:
        logger.info("Running database migrations...")
        from src.db.database import Base, engine
        
        # Create tables
        Base.metadata.create_all(engine)
        logger.info("Database tables created successfully.")
        return True
    except Exception as e:
        logger.error(f"Error running migrations: {e}")
        return False

if __name__ == "__main__":
    logger.info("Initializing PostgreSQL database...")
    
    if not check_postgres_installed():
        logger.info("Please install PostgreSQL and try again.")
        logger.info("On macOS, you can use: brew install postgresql")
        logger.info("On Ubuntu, you can use: sudo apt-get install postgresql postgresql-contrib")
        sys.exit(1)
    
    if not create_database():
        logger.error("Failed to create database. Please check PostgreSQL configuration.")
        sys.exit(1)
    
    if not run_migrations():
        logger.error("Failed to run database migrations.")
        sys.exit(1)
    
    logger.info("Database initialization completed successfully!") 
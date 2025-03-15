#!/usr/bin/env python3
"""
PostgreSQL Diagnostic Tool

This script performs a series of tests to diagnose PostgreSQL connection issues.
It checks network connectivity, authentication, database existence, and more.
"""
import os
import sys
import socket
import logging
import subprocess
import platform
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError, ProgrammingError

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Get database configuration from environment variables
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'metal_albums_db')

def check_system_info():
    """Check system information."""
    logger.info("System Information:")
    logger.info(f"  OS: {platform.system()} {platform.release()}")
    logger.info(f"  Python: {platform.python_version()}")
    
    # Check if we're in a virtual environment
    in_venv = sys.prefix != sys.base_prefix
    logger.info(f"  Virtual Environment: {'Yes' if in_venv else 'No'}")
    
    # Check installed packages
    try:
        import psycopg2
        logger.info(f"  psycopg2 version: {psycopg2.__version__}")
    except ImportError:
        logger.warning("  psycopg2 is not installed. This is required for PostgreSQL connections.")
        logger.info("  Try installing it with: pip install psycopg2-binary")
    
    try:
        import sqlalchemy
        logger.info(f"  SQLAlchemy version: {sqlalchemy.__version__}")
    except ImportError:
        logger.warning("  SQLAlchemy is not installed.")

def check_network_connectivity():
    """Check if we can reach the PostgreSQL server."""
    logger.info(f"Checking network connectivity to {DB_HOST}:{DB_PORT}...")
    
    try:
        # Try to create a socket connection to the server
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)  # 5 second timeout
        result = sock.connect_ex((DB_HOST, int(DB_PORT)))
        sock.close()
        
        if result == 0:
            logger.info(f"  Connection to {DB_HOST}:{DB_PORT} successful!")
            return True
        else:
            logger.error(f"  Cannot connect to {DB_HOST}:{DB_PORT}. Port is closed or unreachable.")
            return False
    except Exception as e:
        logger.error(f"  Network connectivity check failed: {e}")
        return False

def check_postgres_server():
    """Check if PostgreSQL server is running."""
    logger.info("Checking if PostgreSQL server is running...")
    
    system = platform.system()
    if system == 'Darwin':  # macOS
        try:
            # Check if PostgreSQL is running on macOS
            result = subprocess.run(['ps', 'aux'], capture_output=True, text=True)
            if 'postgres' in result.stdout:
                logger.info("  PostgreSQL server appears to be running on macOS.")
                return True
            else:
                logger.warning("  PostgreSQL server process not found on macOS.")
                logger.info("  Try starting it with: brew services start postgresql")
                return False
        except Exception as e:
            logger.error(f"  Error checking PostgreSQL server status: {e}")
            return False
    elif system == 'Linux':
        try:
            # Check if PostgreSQL is running on Linux
            result = subprocess.run(['systemctl', 'status', 'postgresql'], capture_output=True, text=True)
            if 'active (running)' in result.stdout:
                logger.info("  PostgreSQL server is running on Linux.")
                return True
            else:
                logger.warning("  PostgreSQL server is not running on Linux.")
                logger.info("  Try starting it with: sudo systemctl start postgresql")
                return False
        except Exception as e:
            logger.error(f"  Error checking PostgreSQL server status: {e}")
            return False
    else:
        logger.info(f"  Cannot automatically check PostgreSQL server status on {system}.")
        logger.info("  Please verify manually that PostgreSQL server is running.")
        return True  # Assume it's running

def check_postgres_connection():
    """Try to connect to PostgreSQL server."""
    logger.info("Attempting to connect to PostgreSQL server...")
    
    # First try to connect to the postgres database (should always exist)
    postgres_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/postgres"
    
    try:
        engine = create_engine(postgres_url)
        with engine.connect() as conn:
            # Try a simple query
            result = conn.execute(text("SELECT version()"))
            version = result.scalar()
            logger.info(f"  Successfully connected to PostgreSQL server!")
            logger.info(f"  PostgreSQL version: {version}")
            return True
    except OperationalError as e:
        if "authentication failed" in str(e).lower():
            logger.error(f"  Authentication failed. Check your username and password.")
            logger.info(f"  Current settings: User={DB_USER}, Password={'*' * len(DB_PASSWORD)}")
        elif "could not connect to server" in str(e).lower():
            logger.error(f"  Could not connect to PostgreSQL server. Is it running?")
        else:
            logger.error(f"  Operational error: {e}")
        return False
    except Exception as e:
        logger.error(f"  Connection error: {e}")
        return False

def check_database_exists():
    """Check if our specific database exists."""
    logger.info(f"Checking if database '{DB_NAME}' exists...")
    
    # Connect to the postgres database to check if our database exists
    postgres_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/postgres"
    
    try:
        engine = create_engine(postgres_url)
        with engine.connect() as conn:
            # Check if database exists
            result = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname='{DB_NAME}'"))
            exists = result.scalar() is not None
            
            if exists:
                logger.info(f"  Database '{DB_NAME}' exists!")
                return True
            else:
                logger.warning(f"  Database '{DB_NAME}' does not exist.")
                logger.info(f"  You need to create it with: CREATE DATABASE {DB_NAME};")
                
                # Try to create the database
                logger.info(f"  Attempting to create database '{DB_NAME}'...")
                try:
                    conn.execute(text("COMMIT"))  # Close any open transaction
                    conn.execute(text(f"CREATE DATABASE {DB_NAME}"))
                    logger.info(f"  Successfully created database '{DB_NAME}'!")
                    return True
                except Exception as e:
                    logger.error(f"  Failed to create database: {e}")
                    return False
    except Exception as e:
        logger.error(f"  Error checking database existence: {e}")
        return False

def check_specific_database_connection():
    """Try to connect to our specific database."""
    logger.info(f"Attempting to connect to database '{DB_NAME}'...")
    
    # Connect to our specific database
    db_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    
    try:
        engine = create_engine(db_url)
        with engine.connect() as conn:
            # Try a simple query
            result = conn.execute(text("SELECT 1"))
            logger.info(f"  Successfully connected to database '{DB_NAME}'!")
            return True
    except OperationalError as e:
        if "does not exist" in str(e).lower():
            logger.error(f"  Database '{DB_NAME}' does not exist.")
            return False
        else:
            logger.error(f"  Operational error: {e}")
            return False
    except Exception as e:
        logger.error(f"  Connection error: {e}")
        return False

def check_user_permissions():
    """Check if the user has the necessary permissions."""
    logger.info(f"Checking permissions for user '{DB_USER}'...")
    
    # Connect to our specific database
    db_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    
    try:
        engine = create_engine(db_url)
        with engine.connect() as conn:
            # Try to create a test table
            conn.execute(text("CREATE TABLE IF NOT EXISTS pg_diagnostic_test (id SERIAL PRIMARY KEY, test_col VARCHAR(50))"))
            logger.info(f"  User '{DB_USER}' has CREATE TABLE permission.")
            
            # Try to insert data
            conn.execute(text("INSERT INTO pg_diagnostic_test (test_col) VALUES ('test')"))
            logger.info(f"  User '{DB_USER}' has INSERT permission.")
            
            # Try to query data
            conn.execute(text("SELECT * FROM pg_diagnostic_test"))
            logger.info(f"  User '{DB_USER}' has SELECT permission.")
            
            # Clean up
            conn.execute(text("DROP TABLE pg_diagnostic_test"))
            logger.info(f"  User '{DB_USER}' has DROP TABLE permission.")
            
            logger.info(f"  User '{DB_USER}' has all necessary permissions.")
            return True
    except Exception as e:
        logger.error(f"  Permission check failed: {e}")
        return False

def suggest_fixes(issues):
    """Suggest fixes based on identified issues."""
    logger.info("\nSuggested fixes:")
    
    if "network" in issues:
        logger.info("  - Check if PostgreSQL is running on the specified host and port")
        logger.info(f"  - Verify that {DB_HOST}:{DB_PORT} is correct")
        logger.info("  - Check firewall settings that might block the connection")
    
    if "server" in issues:
        if platform.system() == 'Darwin':  # macOS
            logger.info("  - Start PostgreSQL server with: brew services start postgresql")
        elif platform.system() == 'Linux':
            logger.info("  - Start PostgreSQL server with: sudo systemctl start postgresql")
        else:
            logger.info("  - Start PostgreSQL server using your system's method")
    
    if "authentication" in issues:
        logger.info("  - Verify your username and password")
        logger.info("  - Check pg_hba.conf for authentication settings")
        logger.info(f"  - Current settings: User={DB_USER}, Password={'*' * len(DB_PASSWORD)}")
    
    if "database" in issues:
        logger.info(f"  - Create the database with: CREATE DATABASE {DB_NAME};")
        logger.info("  - Make sure the user has permission to create databases")
    
    if "permissions" in issues:
        logger.info(f"  - Grant necessary permissions to user '{DB_USER}':")
        logger.info(f"    GRANT ALL PRIVILEGES ON DATABASE {DB_NAME} TO {DB_USER};")
        logger.info(f"    GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO {DB_USER};")
    
    if not issues:
        logger.info("  No issues detected! If you're still having problems, check your application code.")

if __name__ == "__main__":
    logger.info("PostgreSQL Diagnostic Tool")
    logger.info("=========================")
    
    # Store identified issues
    issues = []
    
    # Run diagnostic checks
    check_system_info()
    
    if not check_network_connectivity():
        issues.append("network")
    
    if not check_postgres_server():
        issues.append("server")
    
    if not check_postgres_connection():
        issues.append("authentication")
    else:
        if not check_database_exists():
            issues.append("database")
        else:
            if not check_specific_database_connection():
                issues.append("database")
            else:
                if not check_user_permissions():
                    issues.append("permissions")
    
    # Suggest fixes
    suggest_fixes(issues)
    
    if issues:
        logger.info("\nDiagnostic completed with issues. Please fix the identified problems.")
        sys.exit(1)
    else:
        logger.info("\nAll PostgreSQL checks passed! Your database connection should be working.")
        logger.info(f"Connection string: postgresql://{DB_USER}:***@{DB_HOST}:{DB_PORT}/{DB_NAME}")
        sys.exit(0) 
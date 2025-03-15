#!/usr/bin/env python3
"""
Lightweight database interface that tries PostgreSQL and falls back to SQLite.
This module won't exit if the connection fails, but instead returns None.
"""
import os
import logging
import sqlite3
from datetime import datetime
from sqlalchemy import create_engine, inspect, text, Table, Column, Integer, String, Float, Date, DateTime, ForeignKey, MetaData
from sqlalchemy.orm import sessionmaker

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Database configuration
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'metal_albums_db')
SQLITE_PATH = os.getenv('SQLITE_PATH', 'metal_albums.sqlite')

# Initialize variables
engine = None
meta = MetaData()
db_type = None
albums_table = None
songs_table = None
reviews_table = None
Session = None

def init_db():
    """Initialize the database connection, trying PostgreSQL first, then SQLite."""
    global engine, db_type, meta, albums_table, songs_table, reviews_table, Session
    
    # Try PostgreSQL first
    try:
        pg_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        logger.info(f"Trying PostgreSQL at {DB_HOST}:{DB_PORT}/{DB_NAME}")
        
        engine = create_engine(pg_url)
        with engine.connect() as conn:
            result = conn.execute(text("SELECT version()"))
            version = result.scalar()
            logger.info(f"Connected to PostgreSQL: {version}")
        
        db_type = "postgresql"
    except Exception as e:
        logger.warning(f"PostgreSQL connection failed: {e}")
        
        # Try SQLite
        try:
            sqlite_url = f"sqlite:///{SQLITE_PATH}"
            logger.info(f"Trying SQLite at {SQLITE_PATH}")
            
            engine = create_engine(sqlite_url)
            with engine.connect() as conn:
                result = conn.execute(text("SELECT sqlite_version()"))
                version = result.scalar()
                logger.info(f"Connected to SQLite: {version}")
            
            db_type = "sqlite"
        except Exception as e:
            logger.error(f"SQLite connection also failed: {e}")
            engine = None
            db_type = None
            return False
    
    # Define tables
    albums_table = Table(
        'albums', meta,
        Column('id', Integer, primary_key=True),
        Column('band_name', String(255), nullable=False),
        Column('album_name', String(255), nullable=False),
        Column('release_date', Date),
        Column('genre', String(255)),
        Column('album_art_url', String(255)),
        Column('apple_music_url', String(255)),
        Column('created_at', DateTime, default=datetime.utcnow),
        Column('updated_at', DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    )
    
    songs_table = Table(
        'songs', meta,
        Column('id', Integer, primary_key=True),
        Column('album_id', Integer, ForeignKey('albums.id')),
        Column('track_number', Integer),
        Column('title', String(255), nullable=False),
        Column('duration', Integer),
        Column('created_at', DateTime, default=datetime.utcnow),
        Column('updated_at', DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    )
    
    reviews_table = Table(
        'reviews', meta,
        Column('id', Integer, primary_key=True),
        Column('album_id', Integer, ForeignKey('albums.id')),
        Column('source', String(255), nullable=False),
        Column('author', String(255)),
        Column('rating', Float),
        Column('review_text', String),
        Column('review_url', String(255)),
        Column('review_date', Date),
        Column('created_at', DateTime, default=datetime.utcnow),
        Column('updated_at', DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    )
    
    # Create session factory
    Session = sessionmaker(bind=engine)
    
    # Try to create tables if they don't exist
    try:
        meta.create_all(engine)
        logger.info("Database tables created successfully")
        return True
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        return False

def get_tables():
    """Get a list of all tables in the database."""
    if engine is None:
        logger.error("Database not initialized")
        return []
    
    inspector = inspect(engine)
    return inspector.get_table_names()

def check_connection():
    """Check if the database connection is working."""
    if engine is None:
        return False
    
    try:
        with engine.connect() as conn:
            if db_type == "postgresql":
                conn.execute(text("SELECT 1"))
            else:  # sqlite
                conn.execute(text("SELECT 1"))
        return True
    except Exception as e:
        logger.error(f"Database connection check failed: {e}")
        return False

def get_all_albums():
    """Get a list of all albums."""
    if engine is None:
        logger.error("Database not initialized")
        return []
    
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT id, band_name, album_name FROM albums"))
            return [dict(row) for row in result]
    except Exception as e:
        logger.error(f"Error fetching albums: {e}")
        return []

def get_connection_info():
    """Get information about the database connection."""
    return {
        "type": db_type,
        "host": DB_HOST if db_type == "postgresql" else SQLITE_PATH,
        "connected": check_connection(),
        "tables": get_tables()
    }

# Initialize the database when the module is imported
init_db()

if __name__ == "__main__":
    # If run directly, print database info
    print("\nDatabase Connection Info:")
    print("-" * 50)
    
    info = get_connection_info()
    print(f"Database Type: {info['type'] or 'Not connected'}")
    print(f"Host: {info['host']}")
    print(f"Connected: {'Yes' if info['connected'] else 'No'}")
    
    if info['connected']:
        print(f"\nTables: {', '.join(info['tables']) or 'No tables found'}")
        
        # Print album count
        albums = get_all_albums()
        print(f"\nFound {len(albums)} albums")
        
        # Print first few albums
        if albums:
            print("\nSample Albums:")
            for album in albums[:5]:
                print(f"  {album['band_name']} - {album['album_name']}")
    else:
        print("\nNot connected to any database. Please check your configuration.") 
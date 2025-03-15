import logging
from sqlalchemy import create_engine, text, inspect
from sqlalchemy.exc import SQLAlchemyError
import os
import sys

# Add the parent directory to the path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Database connection string - match what's used in database.py
DATABASE_URL = "postgresql://localhost/metal_albums_db"
engine = create_engine(DATABASE_URL)

def migrate():
    """Run all database migrations."""
    logger.info("Starting database migrations...")
    
    # List of migration functions to run in order
    migrations = [
        add_apple_music_id_column,
        add_apple_music_fields_to_album,
        add_apple_music_fields_to_song,
        add_local_album_art_path,
        add_apple_music_embed_code,
        add_apple_music_genres
    ]
    
    # Run each migration
    for migration in migrations:
        try:
            migration()
        except Exception as e:
            logger.error(f"Migration failed: {migration.__name__} - {e}")
            raise
    
    logger.info("All migrations completed successfully!")

def check_column_exists(table_name, column_name):
    """Check if a column exists in a table."""
    inspector = inspect(engine)
    columns = [c['name'] for c in inspector.get_columns(table_name)]
    return column_name in columns

def add_apple_music_id_column():
    """Add apple_music_id column to albums table."""
    if check_column_exists('albums', 'apple_music_id'):
        logger.info("Column 'apple_music_id' already exists in 'albums' table.")
        return
    
    logger.info("Adding 'apple_music_id' column to 'albums' table...")
    
    # PostgreSQL specific query to check if column exists
    with engine.connect() as conn:
        conn.execute(text(
            """
            ALTER TABLE albums 
            ADD COLUMN apple_music_id VARCHAR(100);
            """
        ))
        conn.commit()
        
    logger.info("Added 'apple_music_id' column to 'albums' table")

def add_apple_music_fields_to_album():
    """Add additional Apple Music fields to albums table."""
    fields_to_add = {
        'apple_music_artist_id': 'VARCHAR(100)',
        'total_runtime': 'INTEGER',  # Total album runtime in seconds
        'copyright': 'TEXT',
        'record_label': 'VARCHAR(255)',
        'track_count': 'INTEGER'
    }
    
    with engine.connect() as conn:
        for field, field_type in fields_to_add.items():
            if not check_column_exists('albums', field):
                logger.info(f"Adding '{field}' column to 'albums' table...")
                conn.execute(text(
                    f"""
                    ALTER TABLE albums 
                    ADD COLUMN {field} {field_type};
                    """
                ))
                conn.commit()
                logger.info(f"Added '{field}' column to 'albums' table")
            else:
                logger.info(f"Column '{field}' already exists in 'albums' table.")

def add_apple_music_fields_to_song():
    """Add additional Apple Music fields to songs table."""
    fields_to_add = {
        'apple_music_id': 'VARCHAR(100)',
        'disc_number': 'INTEGER',
        'preview_url': 'TEXT'
    }
    
    with engine.connect() as conn:
        for field, field_type in fields_to_add.items():
            if not check_column_exists('songs', field):
                logger.info(f"Adding '{field}' column to 'songs' table...")
                conn.execute(text(
                    f"""
                    ALTER TABLE songs 
                    ADD COLUMN {field} {field_type};
                    """
                ))
                conn.commit()
                logger.info(f"Added '{field}' column to 'songs' table")
            else:
                logger.info(f"Column '{field}' already exists in 'songs' table.")

def add_local_album_art_path():
    """Add local_art_path column to albums table."""
    if check_column_exists('albums', 'local_art_path'):
        logger.info("Column 'local_art_path' already exists in 'albums' table.")
        return
    
    logger.info("Adding 'local_art_path' column to 'albums' table...")
    
    with engine.connect() as conn:
        conn.execute(text(
            """
            ALTER TABLE albums 
            ADD COLUMN local_art_path VARCHAR(255);
            """
        ))
        conn.commit()
        
    logger.info("Added 'local_art_path' column to 'albums' table")

def add_apple_music_embed_code():
    """Add embed_code column to albums table."""
    if check_column_exists('albums', 'embed_code'):
        logger.info("Column 'embed_code' already exists in 'albums' table.")
        return
    
    logger.info("Adding 'embed_code' column to 'albums' table...")
    
    with engine.connect() as conn:
        conn.execute(text(
            """
            ALTER TABLE albums 
            ADD COLUMN embed_code TEXT;
            """
        ))
        conn.commit()
        
    logger.info("Added 'embed_code' column to 'albums' table")

def add_apple_music_genres():
    """Create a genres table and a many-to-many relationship with albums."""
    with engine.connect() as conn:
        # Check if genres table exists
        inspector = inspect(engine)
        if 'genres' not in inspector.get_table_names():
            logger.info("Creating 'genres' table...")
            conn.execute(text(
                """
                CREATE TABLE genres (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(100) NOT NULL UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            ))
            conn.commit()
            logger.info("Created 'genres' table")
        else:
            logger.info("Table 'genres' already exists.")
        
        # Check if album_genres table exists
        if 'album_genres' not in inspector.get_table_names():
            logger.info("Creating 'album_genres' table for many-to-many relationship...")
            conn.execute(text(
                """
                CREATE TABLE album_genres (
                    album_id INTEGER REFERENCES albums(id) ON DELETE CASCADE,
                    genre_id INTEGER REFERENCES genres(id) ON DELETE CASCADE,
                    PRIMARY KEY (album_id, genre_id)
                );
                """
            ))
            conn.commit()
            logger.info("Created 'album_genres' table")
        else:
            logger.info("Table 'album_genres' already exists.")

if __name__ == "__main__":
    try:
        migrate()
        sys.exit(0)
    except Exception as e:
        logger.error(f"Migration failed: {e}")
        sys.exit(1) 
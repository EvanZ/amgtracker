#!/usr/bin/env python3
from flask import Flask, jsonify
import os
import logging
from sqlalchemy import create_engine, inspect, text
import traceback

app = Flask(__name__)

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

# Try PostgreSQL first, then fallback to SQLite
def get_db_engine():
    # Try PostgreSQL
    try:
        pg_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
        logger.info(f"Trying PostgreSQL connection at {DB_HOST}:{DB_PORT}/{DB_NAME}")
        engine = create_engine(pg_url)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("Successfully connected to PostgreSQL")
        return engine, "postgresql"
    except Exception as e:
        logger.warning(f"PostgreSQL connection failed: {e}")
        
        # Fallback to SQLite
        try:
            sqlite_path = "metal_albums.sqlite"
            sqlite_url = f"sqlite:///{sqlite_path}"
            logger.info(f"Trying SQLite connection at {sqlite_path}")
            engine = create_engine(sqlite_url)
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            logger.info("Successfully connected to SQLite")
            return engine, "sqlite"
        except Exception as e:
            logger.error(f"SQLite connection also failed: {e}")
            logger.error(traceback.format_exc())
            return None, None

@app.route('/')
def index():
    return """
    <h1>Metal Albums Database Checker</h1>
    <p>Available endpoints:</p>
    <ul>
        <li><a href="/check">/check</a> - Check database connection</li>
        <li><a href="/tables">/tables</a> - List database tables</li>
    </ul>
    """

@app.route('/check')
def check_db():
    engine, db_type = get_db_engine()
    if engine is None:
        return jsonify({"status": "error", "message": "Failed to connect to any database"}), 500
    
    return jsonify({
        "status": "success", 
        "database_type": db_type,
        "connection": "ok"
    })

@app.route('/tables')
def list_tables():
    engine, db_type = get_db_engine()
    if engine is None:
        return jsonify({"status": "error", "message": "Failed to connect to any database"}), 500
    
    inspector = inspect(engine)
    tables = inspector.get_table_names()
    
    return jsonify({
        "status": "success", 
        "database_type": db_type,
        "tables": tables
    })

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 
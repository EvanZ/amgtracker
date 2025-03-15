import logging
from database import Database, engine, Base

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def refresh_schema():
    """Refresh the database schema in SQLAlchemy"""
    try:
        # Reflect all tables from the database into the metadata
        logger.info("Refreshing database schema...")
        Base.metadata.reflect(engine, extend_existing=True)
        
        # Create a database instance and call refresh_metadata
        db = Database()
        db.refresh_metadata()
        
        # Log success
        logger.info("Database schema refreshed successfully!")
        
        # List tables to verify
        tables = db.list_tables()
        logger.info(f"Tables in database: {', '.join(tables)}")
        
        # Inspect reviews table to verify it has external_review_id column
        from sqlalchemy import inspect
        inspector = inspect(engine)
        columns = inspector.get_columns('reviews')
        column_names = [col['name'] for col in columns]
        logger.info(f"Columns in reviews table: {', '.join(column_names)}")
        
        if 'external_review_id' in column_names:
            logger.info("✅ external_review_id column exists in reviews table")
        else:
            logger.warning("❌ external_review_id column NOT FOUND in reviews table")
            
    except Exception as e:
        logger.error(f"Error refreshing schema: {str(e)}")

if __name__ == "__main__":
    refresh_schema() 
#!/usr/bin/env python
from src.db.database import Base, engine
from sqlalchemy import Table, Column, MetaData, UniqueConstraint, text

print("Applying unique constraint to albums table...")

# Create a metadata instance
metadata = MetaData()

# Get the albums table
albums = Table('albums', metadata, autoload_with=engine)

# Check if the constraint already exists
existing_constraints = [c.name for c in albums.constraints]
if 'uq_band_album' in existing_constraints:
    print("Unique constraint already exists.")
else:
    # Create SQL to add the constraint
    sql = text("""
    ALTER TABLE albums 
    ADD CONSTRAINT uq_band_album UNIQUE (band_name, album_name);
    """)
    
    # Execute the SQL
    with engine.connect() as conn:
        conn.execute(sql)
        conn.commit()
    print("Unique constraint added successfully!")

print("Done.") 
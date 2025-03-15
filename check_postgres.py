import os
import sys
from sqlalchemy import create_engine, text
import traceback
import getpass

# Get the system username directly
SYSTEM_USERNAME = getpass.getuser()

# Database configuration - hardcoding username instead of reading from .env
DB_USER = SYSTEM_USERNAME
DB_PASSWORD = ""
DB_HOST = "localhost"
DB_PORT = "5432"
DB_NAME = "postgres"  # First connect to the default postgres database

print("\nDatabase Connection Test")
print("-" * 30)

print(f"Using system username: {SYSTEM_USERNAME}")
print(f"Connecting to: postgresql://{DB_USER}:***@{DB_HOST}:{DB_PORT}/{DB_NAME}")

try:
    # Try connecting to the postgres system database
    postgres_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    
    print("\nStep 1: Connecting to PostgreSQL server...")
    engine = create_engine(postgres_url)
    
    with engine.connect() as conn:
        result = conn.execute(text("SELECT version()"))
        version = result.scalar()
        print(f"Success! PostgreSQL version: {version}")
        
        # Check if our database exists
        metal_db_name = "metal_albums_db"
        print(f"\nStep 2: Checking if database '{metal_db_name}' exists...")
        result = conn.execute(text(f"SELECT 1 FROM pg_database WHERE datname='{metal_db_name}'"))
        exists = result.scalar() is not None
        
        if exists:
            print(f"Database '{metal_db_name}' exists.")
        else:
            print(f"Database '{metal_db_name}' does not exist.")
            choice = input(f"Would you like to create database '{metal_db_name}'? (y/n): ")
            
            if choice.lower() == 'y':
                print(f"Creating database '{metal_db_name}'...")
                conn.execute(text(f"CREATE DATABASE {metal_db_name}"))
                print(f"Database '{metal_db_name}' created successfully!")
            else:
                print("Database creation skipped.")
                
    # Now try connecting to our specific database
    if exists or choice.lower() == 'y':
        print(f"\nStep 3: Connecting to database '{metal_db_name}'...")
        db_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{metal_db_name}"
        db_engine = create_engine(db_url)
        
        with db_engine.connect() as conn:
            # Check if the connection works
            conn.execute(text("SELECT 1"))
            print(f"Successfully connected to database '{metal_db_name}'!")
            
            # List all tables
            print("\nDatabase tables:")
            result = conn.execute(text(
                "SELECT table_name FROM information_schema.tables WHERE table_schema='public'"
            ))
            tables = [row[0] for row in result]
            
            if tables:
                for table in tables:
                    print(f"  - {table}")
            else:
                print("  No tables found.")
                
            # Check if albums table exists and get count
            if 'albums' in tables:
                result = conn.execute(text("SELECT COUNT(*) FROM albums"))
                count = result.scalar()
                print(f"\nTotal albums in database: {count}")
                
                if count > 0:
                    # Show a sample album
                    result = conn.execute(text("SELECT band_name, album_name FROM albums LIMIT 1"))
                    sample = result.fetchone()
                    print(f"Sample album: {sample[0]} - {sample[1]}")
                
except Exception as e:
    print("\nERROR: Database connection failed")
    print(f"Error details: {str(e)}")
    print("\nStacktrace:")
    traceback.print_exc()
    print("\nPlease check your PostgreSQL configuration and ensure the server is running.") 
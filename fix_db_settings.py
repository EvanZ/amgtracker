#!/usr/bin/env python3
"""
Script to directly update the database settings in database.py
"""
import os
import re
import getpass
import shutil
import sys

# Get the system username
SYSTEM_USERNAME = getpass.getuser()

def backup_file(file_path):
    """Create a backup of the file."""
    backup_path = file_path + '.bak'
    try:
        shutil.copy2(file_path, backup_path)
        print(f"Backup created: {backup_path}")
        return True
    except Exception as e:
        print(f"Error creating backup: {e}")
        return False

def update_database_file(file_path):
    """Update the database settings in the file."""
    try:
        # Read the file
        with open(file_path, 'r') as f:
            content = f.read()
        
        # Create patterns to find and replace
        user_pattern = r"DB_USER\s*=\s*os\.getenv\('DB_USER',\s*['\"](.*)['\"]"
        password_pattern = r"DB_PASSWORD\s*=\s*os\.getenv\('DB_PASSWORD',\s*['\"](.*)['\"]"
        
        # Replace with new values
        new_content = re.sub(user_pattern, f"DB_USER = os.getenv('DB_USER', '{SYSTEM_USERNAME}')", content)
        new_content = re.sub(password_pattern, "DB_PASSWORD = os.getenv('DB_PASSWORD', '')", new_content)
        
        # Write the updated file
        with open(file_path, 'w') as f:
            f.write(new_content)
        
        print(f"Updated database settings in: {file_path}")
        print(f"  - DB_USER: {SYSTEM_USERNAME}")
        print(f"  - DB_PASSWORD: <empty>")
        return True
    except Exception as e:
        print(f"Error updating file: {e}")
        return False

if __name__ == "__main__":
    db_file_path = 'src/db/database.py'
    
    print(f"Updating database settings in {db_file_path}...")
    
    # First, create a backup
    if not backup_file(db_file_path):
        print("Failed to create backup. Aborting.")
        sys.exit(1)
    
    # Update the file
    if update_database_file(db_file_path):
        print("Database settings updated successfully!")
        print("\nNow you can run your scripts with the correct database settings.")
    else:
        print("Failed to update database settings.")
        sys.exit(1) 
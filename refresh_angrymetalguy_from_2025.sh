#!/bin/bash

# Script to delete all Angry Metal Guy reviews and re-scrape them from January 1, 2025

echo "=== Angry Metal Guy Refresh Process ==="
echo "This script will:"
echo "1. Delete all existing Angry Metal Guy reviews"
echo "2. Re-scrape Angry Metal Guy reviews from January 1, 2025"
echo ""

# Make sure we're in the project root directory
cd "$(dirname "$0")"

# Step 1: Delete all Angry Metal Guy reviews
echo "Step 1: Deleting existing Angry Metal Guy reviews..."
python3 cleanup_angrymetalguy.py

# Check if the cleanup was successful
if [ $? -ne 0 ]; then
    echo "Error: Failed to clean up Angry Metal Guy reviews."
    exit 1
fi

echo ""
echo "Cleanup completed successfully."
echo ""

# Step 2: Re-scrape Angry Metal Guy reviews from January 1, 2025
echo "Step 2: Starting to scrape Angry Metal Guy reviews from January 1, 2025..."
python3 scrape_angrymetalguy_from_2025.py

# Check if the scraping was successful
if [ $? -ne 0 ]; then
    echo "Error: Failed to scrape Angry Metal Guy reviews."
    exit 1
fi

echo ""
echo "=== Refresh process completed successfully! ==="
echo "All Angry Metal Guy reviews have been refreshed with data from January 1, 2025 onwards." 
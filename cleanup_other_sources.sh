#!/bin/bash

# Exit on error
set -e

echo "=== Focusing Monthly Best Metal Albums app on AngryMetalGuy only ==="
echo ""

# Step 1: Activate the Python virtual environment if it exists
if [ -d "venv" ]; then
    echo "Activating virtual environment..."
    source venv/bin/activate
fi

# Step 2: Remove reviews from other sources
echo ""
echo "=== Step 1: Removing reviews from MetalInjection and MetalStorm ==="
python remove_other_sources.py

# Step 3: Remove spider files
echo ""
echo "=== Step 2: Removing MetalInjection and MetalStorm spider files ==="
python remove_spiders.py

# Final message
echo ""
echo "=== App Cleanup Complete! ==="
echo "The app is now focused solely on AngryMetalGuy reviews."
echo ""
echo "You can run the scraper with:"
echo "  python backend/run_scrapers.py --debug"
echo ""
echo "To scrape a specific review, use:"
echo "  python backend/run_scrapers.py --debug --start-url URL"
echo "" 
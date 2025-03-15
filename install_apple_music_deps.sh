#!/bin/bash
set -e

# Output coloring
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if a command exists
command_exists() {
  command -v "$1" >/dev/null 2>&1
}

echo -e "${YELLOW}Installing dependencies for Apple Music integration...${NC}"

# Check if pip is installed
if ! command_exists pip; then
  echo -e "${RED}Error: pip is not installed. Please install pip first.${NC}"
  exit 1
fi

# Check if virtual environment exists
VENV_DIR="venv"
if [ -d "$VENV_DIR" ]; then
  echo -e "${GREEN}Found virtual environment at ${VENV_DIR}, activating...${NC}"
  source "$VENV_DIR/bin/activate"
else
  echo -e "${YELLOW}Creating a new virtual environment...${NC}"
  python -m venv "$VENV_DIR"
  source "$VENV_DIR/bin/activate"
fi

echo -e "${GREEN}Installing required packages...${NC}"
pip install --upgrade pip
pip install requests
pip install progressbar2
pip install authlib
pip install python-dotenv
pip install pyJWT
pip install cryptography

echo -e "${YELLOW}Creating directory for Apple Music private key...${NC}"
mkdir -p keys

echo -e "${GREEN}Dependencies installed successfully!${NC}"
echo ""
echo -e "${YELLOW}IMPORTANT: You need to set up your Apple Music API credentials:${NC}"
echo "1. Create a .env file in the project root with the following variables:"
echo "   APPLE_MUSIC_TEAM_ID=your_team_id"
echo "   APPLE_MUSIC_KEY_ID=your_key_id"
echo "   APPLE_MUSIC_PRIVATE_KEY_PATH=keys/apple_music_private_key.p8"
echo ""
echo "2. Download your private key from Apple Developer Portal"
echo "   and save it to keys/apple_music_private_key.p8"
echo ""
echo "3. You can test your Apple Music API connection by running:"
echo "   python backend/run_scrapers.py --test-apple-music"
echo ""
echo "4. After setting up the credentials, you can update existing albums with:"
echo "   python backend/update_existing_albums.py --missing-only"
echo ""

# Deactivate the virtual environment if it was activated by this script
deactivate 
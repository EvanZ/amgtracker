# Monthly Best Metal Albums

A web application that tracks the best new metal releases across various genres (death metal, doom metal, black metal, etc.). This app scrapes album information from the web, stores it in a DuckDB database, and displays it in a clean, visually appealing Vue.js frontend.

## Features

- Web scraping of metal album releases using Scrapy
- Album details including band name, album name, songs, album art, reviews, and ratings
- Integration with Apple Music to add albums to yearly playlists
- Local DuckDB database for data storage
- Python FastAPI backend
- Vue.js frontend

## Setup

### Backend

1. Create a virtual environment:
```
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```
pip install -r requirements.txt
```

3. Set up environment variables:
```
cp .env.example .env
```
Then edit the `.env` file with your Apple Music API credentials.

4. Run the backend:
```
cd backend
uvicorn api.main:app --reload
```

### Frontend

1. Install dependencies:
```
cd frontend
npm install
```

2. Run the development server:
```
npm run dev
```

3. Access the application at `http://localhost:5173`

## Project Structure

- `backend/` - Python backend code
  - `scrapers/` - Scrapy spiders for web scraping
  - `api/` - FastAPI backend server
- `frontend/` - Vue.js frontend application
- `src/db/` - Database models and connection utilities

## Usage

1. Run the scraper to collect new metal releases
2. View and interact with albums through the web interface
3. Add favorite albums to your Apple Music yearly playlist

# Monthly Best Metal Albums App - Startup Guide

This document provides instructions for starting both the backend and frontend of the Monthly Best Metal Albums application.

## Prerequisites

- Python 3.12 or higher
- Node.js and npm
- PostgreSQL database
- Apple Music Developer Account (for API access)
- `.env` file with proper configuration

## Environment Setup

Ensure your `.env` file is properly configured with the following variables:

```
DB_USER=your_db_username
DB_PASSWORD=your_db_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=metal_albums_db
APPLE_MUSIC_KEY_ID=your_key_id
APPLE_MUSIC_TEAM_ID=your_team_id
APPLE_MUSIC_KEY_FILE=path_to_your_key_file
```

## Starting the Backend

1. Make sure PostgreSQL is running:
   ```bash
   # Check if PostgreSQL is running
   pg_isready -h localhost -p 5432
   ```

2. Navigate to the project directory:
   ```bash
   cd /path/to/monthly-best-metal-albums
   ```

3. Activate the Python virtual environment:
   ```bash
   # If using venv (recommended)
   source venv/bin/activate
   
   # Alternatively, if using pipenv
   pipenv shell
   ```

4. Start the Flask API server:
   ```bash
   python -m uvicorn backend.api.main:app --reload --port 8000
   ```

5. The backend API should now be running at `http://localhost:8000`

## Starting the Frontend

1. Open a new terminal window/tab (while keeping the backend running)

2. Navigate to the frontend directory:
   ```bash
   cd /path/to/monthly-best-metal-albums/frontend
   ```

3. Install dependencies if needed:
   ```bash
   npm install
   ```

4. Start the development server:
   ```bash
   npm run serve
   ```

5. The frontend should now be running, typically at `http://localhost:8080`

## Verifying the Setup

1. Verify the backend by visiting `http://localhost:8000` in your browser
   - You should see a JSON response with `{"status": "online", "message": "Metal Albums Tracker API is running"}`

2. Verify the frontend by visiting `http://localhost:8080`
   - You should see the Metal Albums application interface

3. Verify database connectivity by checking the Albums page in the UI
   - If albums are loading, the database connection is working

## Running Apple Music Update Scripts

To update album information with Apple Music data:

```bash
# Run the update script with limits for testing
python backend/update_with_apple_music.py --limit 5

# Run the update script for all albums
python backend/update_with_apple_music.py

# Run the update script for albums missing Apple Music data
python backend/update_with_apple_music.py --missing-only
```

## Troubleshooting

- **Database Connection Issues**: Ensure PostgreSQL is running and the credentials in `.env` are correct
- **Apple Music API Issues**: Verify your Apple Music Developer account is active and the private key is correctly set up
- **Frontend Not Loading**: Check the browser console for errors and verify the backend API URL is correctly configured

## Additional Commands

- Test Apple Music API connection:
  ```bash
  python backend/run_scrapers.py --test-apple-music
  ```

- Run scrapers to get new album data:
  ```bash
  python backend/run_scrapers.py
  ```

- Check database genre information:
  ```bash
  python check_genres.py
  ``` 
import os
import sys
import datetime
import math
import traceback
from typing import List, Optional
from fastapi import FastAPI, Query, Path, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
import subprocess
import logging
from pydantic import BaseModel

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Import modules from our project
from src.db.database import db, Album as DBAlbum, Review as DBReview, Song as DBSong
from src.db.models import Album, AlbumDetails, PaginatedAlbums, ReviewCreate, SongCreate

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Metal Albums Tracker API",
    description="API for tracking the best new metal releases",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development; restrict this in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add the Scrape request model
class ScrapeRequest(BaseModel):
    cutoff_date: str = None

# Background task to run scrapers
def run_scrapers(cutoff_date=None):
    """Run the scrapers in a background task."""
    try:
        logger.info(f"Starting scrapers as background task with cutoff date: {cutoff_date}")
        
        # Build the command with proper Python module path
        cmd = [
            sys.executable,  # Use the current Python interpreter
            "-m",
            "backend.run_scrapers",  # Run as a module to ensure imports work
            "--scrape"
        ]
        
        # Add cutoff date parameter if provided
        if cutoff_date:
            cmd.extend(["--cutoff-date", cutoff_date])
            
        logger.info(f"Executing command: {' '.join(cmd)}")
        
        # Use environment with proper PATH and PYTHONPATH
        env = os.environ.copy()
        
        # Ensure the project root is in the Python path
        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
        if 'PYTHONPATH' in env:
            env['PYTHONPATH'] = f"{project_root}:{env['PYTHONPATH']}"
        else:
            env['PYTHONPATH'] = project_root
            
        logger.info(f"Running with PYTHONPATH: {env.get('PYTHONPATH')}")
        
        # Run the command with the enhanced environment
        subprocess.run(cmd, check=True, env=env)
        logger.info("Scrapers completed successfully")
    except subprocess.CalledProcessError as e:
        logger.error(f"Scrapers failed with exit code {e.returncode}")
    except Exception as e:
        logger.error(f"Error running scrapers: {e}")
        logger.error(f"Error details: {traceback.format_exc()}")

@app.get("/", tags=["Status"])
async def root():
    """Root endpoint to check if API is running."""
    return {"status": "online", "message": "Metal Albums Tracker API is running"}

@app.get("/albums", response_model=PaginatedAlbums, tags=["Albums"])
async def get_albums(
    page: int = Query(1, ge=1, description="Page number"),
    size: int = Query(20, ge=1, le=100, description="Items per page"),
    genre: Optional[str] = Query(None, description="Filter by genre"),
    year: Optional[int] = Query(None, description="Filter by release year"),
    review_source: Optional[str] = Query(None, description="Filter by review source"),
    hasAppleMusic: Optional[str] = Query(None, description="Filter albums with Apple Music entries")
):
    """Get paginated list of albums with optional filtering."""
    try:
        # Convert hasAppleMusic from string to boolean if needed
        has_apple_music = None
        if hasAppleMusic is not None:
            has_apple_music = hasAppleMusic.lower() == 'true'
            logger.info(f"Filtering for albums with Apple Music: {has_apple_music}")
        
        offset = (page - 1) * size
        
        # Get total count for pagination
        try:
            total = db.count_albums(genre=genre, year=year, review_source=review_source, has_apple_music=has_apple_music)
            logger.info(f"Count successful: {total} albums found")
        except Exception as count_error:
            logger.error(f"Error counting albums: {str(count_error)}")
            raise
        
        # Get albums for current page
        try:
            albums = db.get_albums(limit=size, offset=offset, genre=genre, year=year, review_source=review_source, has_apple_music=has_apple_music)
            logger.info(f"Retrieved {len(albums)} albums")
        except Exception as get_error:
            logger.error(f"Error getting albums: {str(get_error)}")
            raise
        
        # Calculate total pages
        total_pages = math.ceil(total / size) if total > 0 else 0
        
        return {
            "items": albums,
            "total": total,
            "page": page,
            "size": size,
            "pages": total_pages
        }
    except Exception as e:
        logger.error(f"Error fetching albums: {str(e)}")
        logger.error(f"Error details: {e.__class__.__name__}")
        logger.error(f"Stack trace: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/albums/{album_id}", response_model=AlbumDetails, tags=["Albums"])
async def get_album_details(album_id: int = Path(..., description="Album ID")):
    """Get detailed information about a specific album."""
    try:
        album = db.get_album_details(album_id)
        if not album:
            raise HTTPException(status_code=404, detail="Album not found")
        return album
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching album {album_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/albums", response_model=Album, tags=["Albums"])
async def create_album(album: Album):
    """Create a new album."""
    try:
        return db.add_album(album.dict())
    except Exception as e:
        logger.error(f"Error creating album: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/albums/{album_id}/reviews", response_model=ReviewCreate, tags=["Reviews"])
async def add_review(album_id: int, review: ReviewCreate):
    """Add a review to an album."""
    try:
        review_data = review.dict()
        review_data["album_id"] = album_id
        return db.add_review(review_data)
    except Exception as e:
        logger.error(f"Error adding review: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/albums/{album_id}/songs", response_model=SongCreate, tags=["Songs"])
async def add_song(album_id: int, song: SongCreate):
    """Add a song to an album."""
    try:
        song_data = song.dict()
        song_data["album_id"] = album_id
        return db.add_song(song_data)
    except Exception as e:
        logger.error(f"Error adding song: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/albums/{album_id}", tags=["Albums"])
async def delete_album(album_id: int = Path(..., description="Album ID")):
    """Delete an album by ID."""
    try:
        # Check if album exists
        album = db.session.query(DBAlbum).filter(DBAlbum.id == album_id).first()
        if not album:
            raise HTTPException(status_code=404, detail="Album not found")
            
        # Delete the album
        success = db.delete_album(album_id)
        if success:
            return {"status": "success", "message": f"Album with ID {album_id} has been deleted"}
        else:
            raise HTTPException(status_code=500, detail="Failed to delete album")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting album {album_id}: {str(e)}")
        logger.error(f"Error details: {traceback.format_exc()}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/genres", tags=["Filters"])
async def get_genres():
    """Get a list of all genres in the database."""
    try:
        genres = db.get_genres()
        return {"genres": genres}
    except Exception as e:
        logger.error(f"Error fetching genres: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/scrape", tags=["Scraper"])
async def start_scraping(background_tasks: BackgroundTasks, request: ScrapeRequest = None):
    """Start scraping metal album data in the background."""
    cutoff_date = None
    if request and request.cutoff_date:
        cutoff_date = request.cutoff_date
        
    background_tasks.add_task(run_scrapers, cutoff_date)
    return {"status": "Scraping started in the background", "cutoff_date": cutoff_date}

@app.get("/review-sources", tags=["Filters"])
async def get_review_sources():
    """Get a list of all unique review sources in the database."""
    try:
        sources = db.get_review_sources()
        return {"sources": sources}
    except Exception as e:
        logger.error(f"Error fetching review sources: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("API_HOST", "localhost")
    port = int(os.getenv("API_PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=True) 
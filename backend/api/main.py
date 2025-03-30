import os
import sys
import datetime
import math
import traceback
from typing import List, Optional, Dict, Any
from fastapi import FastAPI, Query, Path, HTTPException, BackgroundTasks, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
import subprocess
import logging
from pydantic import BaseModel
import requests
import time
import json
import asyncio
from fastapi.staticfiles import StaticFiles

# Add parent directory to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

# Import modules from our project
from src.db.database import db, Album as DBAlbum, Review as DBReview, Song as DBSong
from src.db.models import Album, AlbumDetails, PaginatedAlbums, ReviewCreate, SongCreate
from .apple_music import AppleMusicClient, router as apple_music_router
from .youtube import router as youtube_router

# Create the Apple Music client
apple_music_client = AppleMusicClient()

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

# Include the YouTube router
app.include_router(youtube_router, prefix="/api/youtube", tags=["YouTube"])

# Include the Apple Music router
app.include_router(apple_music_router, prefix="/api/apple-music", tags=["Apple Music"])

# Import and configure static files serving
covers_path = os.path.join(os.path.dirname(__file__), "../../covers")
os.makedirs(covers_path, exist_ok=True)

# Mount the covers directory for static file serving
app.mount("/covers", StaticFiles(directory=covers_path), name="covers")

# Add the Scrape request model
class ScrapeRequest(BaseModel):
    cutoff_date: str = None
    apple_music: bool = True

# Background task to run scrapers
def run_scrapers(cutoff_date=None, apple_music=True):
    """Run the scrapers in a background task."""
    try:
        logger.info(f"Starting scrapers as background task with cutoff date: {cutoff_date}, Apple Music: {apple_music}")
        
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
            
        # Add apple music parameter
        if apple_music:
            cmd.append("--apple-music")
            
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

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket client connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        logger.info(f"WebSocket client disconnected. Remaining connections: {len(self.active_connections)}")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        logger.info(f"Broadcasting message to {len(self.active_connections)} clients: {message}")
        for connection in self.active_connections:
            try:
                await connection.send_text(message)
            except Exception as e:
                logger.error(f"Error sending message to client: {e}")

# Create connection manager instance
manager = ConnectionManager()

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
        logger.error(f"Error deleting album: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/score-safety", tags=["Stats"])
async def get_score_safety():
    """Get days since the last review with a rating of 4.0 or higher."""
    try:
        # Get the most recent review with rating >= 4.0
        query = db.session.query(
            DBReview, 
            DBAlbum.band_name, 
            DBAlbum.album_name
        ).join(
            DBAlbum, 
            DBReview.album_id == DBAlbum.id
        ).filter(
            DBReview.rating >= 4.0,
            DBReview.review_date.isnot(None)
        ).order_by(
            DBReview.review_date.desc()
        ).first()
        
        if not query:
            return {
                "days": None,
                "last_high_rating": None
            }
            
        review, band_name, album_name = query
        
        # Calculate days since this review
        today = datetime.datetime.now().date()
        review_date = review.review_date
        days_since = (today - review_date).days
        
        return {
            "days": days_since,
            "last_high_rating": {
                "review_id": review.id,
                "album_id": review.album_id,
                "band_name": band_name,
                "album_name": album_name,
                "rating": review.rating,
                "source": review.source,
                "date": review_date.isoformat() if review_date else None
            }
        }
    except Exception as e:
        logger.error(f"Error getting score safety: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/genres", tags=["Filters"])
async def get_genres():
    """Get a list of all genres."""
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
        
    background_tasks.add_task(run_scrapers, cutoff_date, request.apple_music)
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

@app.get("/apple-music/test", tags=["Apple Music"])
async def test_apple_music_api():
    """Test the Apple Music API connection and get user information."""
    try:
        if not apple_music_client.is_configured():
            return {
                "status": "error",
                "message": "Apple Music API is not properly configured. Check your credentials in .env file."
            }
        
        # Get user information
        user_info = {"storefronts": None, "playlists": []}
        detailed_error = None
        
        if apple_music_client.user_token:
            try:
                # First try to get user's storefront info (this is a simpler request)
                headers = {
                    'Authorization': f'Bearer {apple_music_client.developer_token}',
                    'Music-User-Token': apple_music_client.user_token
                }
                
                # Get user's storefront
                storefront_response = requests.get(
                    'https://api.music.apple.com/v1/me/storefront',
                    headers=headers
                )
                
                if storefront_response.status_code == 200:
                    user_info["storefronts"] = storefront_response.json()
                else:
                    detailed_error = f"Storefront request failed: {storefront_response.status_code} - {storefront_response.text}"
                    logger.error(detailed_error)
                    
                    # Add more specific guidance for 401 errors with storefront
                    if storefront_response.status_code == 401:
                        detailed_error += "\n\nThis indicates an authentication issue with your Apple Music token. This could be because:\n" + \
                            "1. Your Music-User-Token has expired\n" + \
                            "2. The developer token needs to be refreshed\n" + \
                            "3. The user hasn't authorized the app with correct permissions\n\n" + \
                            "Try regenerating your tokens in the Apple Developer console and updating your .env file."
                
                # Try to get user's playlists
                playlist_response = requests.get(
                    'https://api.music.apple.com/v1/me/library/playlists',
                    headers=headers
                )
                
                if playlist_response.status_code == 200:
                    playlist_data = playlist_response.json()
                    if 'data' in playlist_data:
                        for playlist in playlist_data['data']:
                            user_info["playlists"].append({
                                'id': playlist['id'],
                                'name': playlist['attributes'].get('name', 'Unnamed Playlist'),
                                'tracks': playlist['attributes'].get('trackCount', 0),
                                'last_modified': playlist['attributes'].get('lastModifiedDate'),
                                'raw_data': playlist  # Include the raw data for inspection
                            })
                else:
                    playlist_error = f"Playlist request failed: {playlist_response.status_code} - {playlist_response.text}"
                    logger.error(playlist_error)
                    if not detailed_error:
                        detailed_error = playlist_error
                    else:
                        detailed_error += f"\n\nPlaylist request also failed: {playlist_response.status_code}"
                    
                    # Add more specific guidance for 401 errors with playlists
                    if playlist_response.status_code == 401:
                        detailed_error += "\n\nThis indicates an authentication issue with your Apple Music token. This could be because:\n" + \
                            "1. Your Music-User-Token has expired\n" + \
                            "2. The developer token needs to be refreshed\n" + \
                            "3. The user hasn't authorized the app with sufficient permissions to access their library\n\n" + \
                            "Try regenerating your tokens in the Apple Developer console and updating your .env file."
                
            except Exception as e:
                detailed_error = f"Error fetching user data: {str(e)}"
                logger.error(detailed_error)
        
        # Check if both requests failed and provide a status accordingly
        status = "success"
        message = "Apple Music API is properly configured and working."
        
        if detailed_error and not user_info["storefronts"] and len(user_info["playlists"]) == 0:
            status = "warning"
            message = "Apple Music API connection works but user data couldn't be accessed. Check error details."
        
        return {
            "status": status,
            "connection": "ok",
            "message": message,
            "dev_token_valid": apple_music_client.developer_token is not None,
            "user_token_valid": apple_music_client.user_token is not None,
            "playlists": user_info["playlists"],
            "user_info": user_info,
            "detailed_error": detailed_error
        }
    except Exception as e:
        logger.error(f"Error testing Apple Music API: {e}")
        return {"status": "error", "message": str(e)}

@app.get("/apple-music/status", tags=["Apple Music"])
async def apple_music_status():
    """Get Apple Music integration status."""
    try:
        configured = apple_music_client.is_configured()
        message = "Apple Music API is properly configured." if configured else "Apple Music API is not properly configured. Check your credentials in .env file."
        
        return {
            "configured": configured,
            "message": message,
            "dev_token_valid": apple_music_client.developer_token is not None,
            "user_token_valid": apple_music_client.user_token is not None
        }
    except Exception as e:
        logger.error(f"Error checking Apple Music status: {e}")
        return {
            "configured": False,
            "message": f"Error checking Apple Music status: {str(e)}"
        }

@app.get("/apple-music/playlists", tags=["Apple Music"])
async def apple_music_playlists():
    """Get Apple Music playlists."""
    try:
        if not apple_music_client.is_configured():
            return []
        
        # Return existing playlists from the database
        # This is a placeholder - ideally you'd query your database for playlists
        # For now, we'll return an empty list since it's not fully implemented
        return []
        
    except Exception as e:
        logger.error(f"Error fetching Apple Music playlists: {e}")
        return []

# WebSocket endpoints
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            # Keep the connection alive and wait for client messages
            data = await websocket.receive_text()
            # Echo back the received message (optional)
            await manager.send_personal_message(f"You sent: {data}", websocket)
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

# Async background task for delayed notification
async def send_delayed_notification(delay: int, message: str, level: str = "info"):
    logger.info(f"Starting delayed notification task. Waiting for {delay} seconds...")
    
    # Validate inputs to prevent empty notifications
    if not message or not message.strip():
        logger.warning("Attempted to send empty notification - cancelling task")
        return
        
    await asyncio.sleep(delay)
    
    # Create properly formatted notification payload
    payload = json.dumps({
        "type": "notification",
        "message": message.strip(),
        "level": level,
        "timestamp": time.time(),
        "title": f"Test Notification ({level.capitalize()})"
    })
    
    await manager.broadcast(payload)
    logger.info(f"Notification sent after {delay} seconds delay: {message[:30]}...")

# Test endpoint to trigger delayed notification
@app.post("/notifications/test", tags=["WebSocket"])
async def test_notification(
    background_tasks: BackgroundTasks, 
    delay: int = 5, 
    message: str = "Test notification", 
    level: str = "info"
):
    """Test the WebSocket notification system with a delayed message."""
    try:
        background_tasks.add_task(send_delayed_notification, delay, message, level)
        return {
            "status": "success", 
            "message": f"Notification scheduled with {delay}s delay",
            "notification": {"message": message, "level": level}
        }
    except Exception as e:
        logger.error(f"Error scheduling notification: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/notifications/send", tags=["WebSocket"])
async def send_notification(data: Dict[str, Any]):
    """Send a notification immediately to all connected WebSocket clients."""
    try:
        # Convert the data to a JSON string
        json_data = json.dumps(data)
        
        # Broadcast the message to all clients
        await manager.broadcast(json_data)
        
        return {
            "status": "success",
            "message": "Notification sent successfully",
            "notification": data
        }
    except Exception as e:
        logger.error(f"Error sending notification: {e}")
        logger.error(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("API_HOST", "localhost")
    port = int(os.getenv("API_PORT", "8000"))
    uvicorn.run("main:app", host=host, port=port, reload=True) 
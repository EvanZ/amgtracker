from pydantic import BaseModel, Field, HttpUrl
from typing import Optional, List, Dict, Any
from datetime import date, datetime

class Song(BaseModel):
    track_number: Optional[int] = None
    title: str
    duration: Optional[int] = None  # Duration in seconds

class Review(BaseModel):
    source: str
    author: Optional[str] = None
    rating: Optional[float] = None
    review_text: Optional[str] = None
    review_url: Optional[str] = None
    review_date: Optional[date] = None
    external_review_id: Optional[str] = None  # Field to store external review IDs like Metal Storm review_id

class Album(BaseModel):
    band_name: str
    album_name: str
    release_date: Optional[date] = None
    genre: Optional[str] = None
    album_art_url: Optional[str] = None
    apple_music_url: Optional[str] = None
    apple_music_id: Optional[str] = None
    embed_code: Optional[str] = None
    songs: List[Song] = []
    reviews: List[Review] = []

class AlbumInDB(Album):
    id: int
    created_at: datetime
    updated_at: datetime
    
class AlbumDetails(AlbumInDB):
    song_count: int
    avg_rating: Optional[float] = None
    review_sources: Optional[List[str]] = None
    total_runtime_formatted: Optional[str] = None
    total_runtime: Optional[int] = None
    copyright: Optional[str] = None
    record_label: Optional[str] = None
    local_art_path: Optional[str] = None

class Playlist(BaseModel):
    year: int
    playlist_id: str
    playlist_name: str

class PlaylistInDB(Playlist):
    id: int
    created_at: datetime

class AlbumCreate(Album):
    pass

class ReviewCreate(Review):
    album_id: int

class SongCreate(Song):
    album_id: int

class PaginatedAlbums(BaseModel):
    items: List[AlbumDetails]
    total: int
    page: int
    size: int
    pages: int 
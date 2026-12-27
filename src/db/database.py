from sqlalchemy import create_engine, Column, Integer, String, Float, Date, DateTime, ForeignKey, inspect, extract, UniqueConstraint, distinct, func, Table, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os
import requests
import logging
import shutil
import sys
import traceback
import getpass

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Get the system username only as a fallback
SYSTEM_USERNAME = getpass.getuser()

# Try to load environment variables from .env file, explicitly overriding any existing variables
try:
    from dotenv import load_dotenv
    # Use override=True to ensure .env values take precedence over existing environment variables
    load_dotenv(override=True)
    logger.info("Loaded environment variables from .env file with override=True")
except ImportError:
    logger.info("python-dotenv not installed, using environment variables directly")
    
# Use environment variables with appropriate defaults
DB_USER = os.getenv('DB_USER', SYSTEM_USERNAME)  # Default to system username as fallback
DB_PASSWORD = os.getenv('DB_PASSWORD', '')  # Default to empty password
DB_HOST = os.getenv('DB_HOST', 'localhost')
DB_PORT = os.getenv('DB_PORT', '5432')
DB_NAME = os.getenv('DB_NAME', 'metal_albums_db')  # Default database name

# Log connection details
logger.info(f"Database connection settings from environment:")
logger.info(f"  DB_USER: {DB_USER}" + (" (from .env)" if DB_USER == 'evanzamir' else " (from environment or default)"))
logger.info(f"  DB_HOST: {DB_HOST}")
logger.info(f"  DB_PORT: {DB_PORT}")
logger.info(f"  DB_NAME: {DB_NAME}")

# Create the SQLAlchemy engine with proper credentials
DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
logger.info(f"Connecting to PostgreSQL database at {DB_HOST}:{DB_PORT}/{DB_NAME}")

try:
    engine = create_engine(DATABASE_URL)
    # Test the connection
    with engine.connect() as conn:
        conn.execute(text("SELECT 1"))
    logger.info("Successfully connected to PostgreSQL database")
except Exception as e:
    logger.error(f"Failed to connect to PostgreSQL database: {e}")
    logger.error("Connection details:")
    logger.error(f"  DB_USER: {DB_USER}")
    logger.error(f"  DB_PASSWORD: {'*' * 8}")
    logger.error(f"  DB_HOST: {DB_HOST}")
    logger.error(f"  DB_PORT: {DB_PORT}")
    logger.error(f"  DB_NAME: {DB_NAME}")
    logger.error(f"  DATABASE_URL: {'*' * 8}ql://{'*' * 8}:{'*' * 8}@{DB_HOST}:{DB_PORT}/{DB_NAME}")
    logger.error("Stack trace:")
    logger.error(traceback.format_exc())
    logger.error("Please check your PostgreSQL configuration and ensure the server is running.")
    sys.exit(1)

# Create a base class for declarative models
Base = declarative_base()

# Define the many-to-many relationship table between albums and genres
album_genres = Table(
    'album_genres',
    Base.metadata,
    Column('album_id', Integer, ForeignKey('albums.id'), primary_key=True),
    Column('genre_id', Integer, ForeignKey('genres.id'), primary_key=True)
)

class Genre(Base):
    __tablename__ = 'genres'
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name
        }

class Song(Base):
    __tablename__ = 'songs'

    id = Column(Integer, primary_key=True)
    album_id = Column(Integer, ForeignKey('albums.id'))
    track_number = Column(Integer)
    disc_number = Column(Integer, default=1)  # New field for multi-disc albums
    title = Column(String, nullable=False)
    duration = Column(Integer)  # Duration in milliseconds
    apple_music_id = Column(String(100))  # New field for Apple Music track ID
    preview_url = Column(String)  # New field for track preview URL
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'track_number': self.track_number,
            'disc_number': self.disc_number,
            'title': self.title,
            'duration': self.duration,
            'duration_formatted': self.format_duration(),
            'preview_url': self.preview_url,
            'apple_music_id': self.apple_music_id
        }
        
    def format_duration(self):
        """Format duration in milliseconds to MM:SS format."""
        if not self.duration:
            return None
            
        # Convert milliseconds to seconds
        total_seconds = self.duration // 1000
        minutes = total_seconds // 60
        seconds = total_seconds % 60
        
        return f"{minutes}:{seconds:02d}"

class Review(Base):
    __tablename__ = 'reviews'

    id = Column(Integer, primary_key=True)
    album_id = Column(Integer, ForeignKey('albums.id'))
    source = Column(String, nullable=False)
    author = Column(String)
    rating = Column(Float)
    review_text = Column(String)
    review_url = Column(String)
    review_date = Column(Date)
    external_review_id = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'source': self.source,
            'author': self.author,
            'rating': self.rating,
            'review_text': self.review_text,
            'review_url': self.review_url,
            'review_date': self.review_date.isoformat() if self.review_date else None,
            'external_review_id': self.external_review_id
        }

class Album(Base):
    __tablename__ = 'albums'
    
    # Add unique constraint to band_name + album_name combination
    __table_args__ = (
        UniqueConstraint('band_name', 'album_name', name='uq_band_album'),
    )

    id = Column(Integer, primary_key=True)
    band_name = Column(String, nullable=False)
    album_name = Column(String, nullable=False)
    release_date = Column(Date)
    genre = Column(String)  # Single genre string (legacy)
    album_art_url = Column(String)  # URL to album art from Apple Music
    local_art_path = Column(String)  # Path to locally saved album art
    apple_music_url = Column(String)  # URL to album on Apple Music
    apple_music_id = Column(String(100))  # Apple Music album ID
    apple_music_artist_id = Column(String(100))  # Apple Music artist ID
    total_runtime = Column(Integer)  # Total album runtime in milliseconds
    track_count = Column(Integer)  # Number of tracks
    copyright = Column(String)  # Copyright information
    record_label = Column(String)  # Record label
    embed_code = Column(String)  # Apple Music embed code
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    songs = relationship("Song", backref="album", cascade="all, delete-orphan", order_by="Song.track_number")
    reviews = relationship("Review", backref="album", cascade="all, delete-orphan")
    genres = relationship("Genre", secondary=album_genres, backref="albums")

    def to_dict(self):
        return {
            'id': self.id,
            'band_name': self.band_name,
            'album_name': self.album_name,
            'release_date': self.release_date.isoformat() if self.release_date else None,
            'genre': self.genre,
            'genres': [genre.to_dict() for genre in self.genres],
            'album_art_url': self.album_art_url,
            'local_art_path': self.local_art_path,
            'apple_music_url': self.apple_music_url,
            'apple_music_id': self.apple_music_id,
            'total_runtime': self.total_runtime,
            'total_runtime_formatted': self.format_total_runtime(),
            'track_count': self.track_count,
            'copyright': self.copyright,
            'record_label': self.record_label,
            'embed_code': self.embed_code,
            'songs': [song.to_dict() for song in self.songs],
            'reviews': [review.to_dict() for review in self.reviews],
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

    def to_details_dict(self):
        details = self.to_dict()
        details['song_count'] = len(self.songs)
        if self.reviews:
            ratings = [r.rating for r in self.reviews if r.rating is not None]
            details['avg_rating'] = sum(ratings) / len(ratings) if ratings else None
            
            # Add review sources to the dictionary
            review_sources = [r.source for r in self.reviews]
            details['review_sources'] = review_sources
        else:
            details['avg_rating'] = None
            details['review_sources'] = []
        return details
        
    def format_total_runtime(self):
        """Format total runtime in milliseconds to HH:MM:SS format."""
        if not self.total_runtime:
            return None
            
        # Convert milliseconds to seconds
        total_seconds = self.total_runtime // 1000
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        seconds = total_seconds % 60
        
        if hours > 0:
            return f"{hours}:{minutes:02d}:{seconds:02d}"
        else:
            return f"{minutes}:{seconds:02d}"

# Create all tables
Base.metadata.create_all(engine)

# Create a session factory
Session = sessionmaker(bind=engine)

class Database:
    def __init__(self):
        self.session = Session()

    def __del__(self):
        self.session.close()

    def refresh_metadata(self):
        """Refresh SQLAlchemy's cached metadata to reflect any schema changes."""
        Base.metadata.reflect(engine, extend_existing=True)
        return True

    def list_tables(self):
        """Return a list of table names in the database."""
        inspector = inspect(engine)
        return inspector.get_table_names()

    def get_album_by_band_and_name(self, band_name, album_name):
        """Get an album by band name and album name."""
        try:
            album = self.session.query(Album).filter(
                Album.band_name == band_name,
                Album.album_name == album_name
            ).first()
            return album.to_dict() if album else None
        except Exception as e:
            logger.error(f"Error getting album by band and name: {e}")
            return None
    
    def get_song_by_album_and_track(self, album_id, track_number):
        """Get a song by album ID and track number."""
        try:
            song = self.session.query(Song).filter(
                Song.album_id == album_id,
                Song.track_number == track_number
            ).first()
            return song.to_dict() if song else None
        except Exception as e:
            logger.error(f"Error getting song by album and track: {e}")
            return None

    @staticmethod
    def _filter_search(query, search):
        """Match a literal, case-insensitive substring in either album field."""
        term = (search or '').strip()
        if term:
            pattern = '%' + term.replace('/', '//').replace('%', '/%').replace('_', '/_') + '%'
            query = query.filter(
                Album.band_name.ilike(pattern, escape='/') |
                Album.album_name.ilike(pattern, escape='/')
            )
        return query

    def get_albums(self, limit=20, offset=0, genre=None, year=None, review_source=None, has_apple_music=None, min_rating=None, search=None):
        """Get a list of albums with optional filtering."""
        try:
            # Base query for albums
            query = self.session.query(Album)
            query = self._filter_search(query, search)
            
            if genre:
                # Check both legacy genre field and new genres relationship
                genre_albums = self.session.query(Album.id).join(
                    Album.genres).filter(Genre.name.ilike(f'%{genre}%')
                ).subquery()
                
                query = query.filter(
                    (Album.genre.ilike(f'%{genre}%')) | 
                    (Album.id.in_(genre_albums))
                )
            
            if year:
                query = query.filter(extract('year', Album.release_date) == year)
            
            if review_source:
                # First get the IDs of albums with the specified review source
                album_ids_subquery = self.session.query(Review.album_id)\
                    .filter(Review.source == review_source)\
                    .distinct()\
                    .subquery()
                
                # Then filter albums by these IDs
                query = query.filter(Album.id.in_(album_ids_subquery))
            
            # Filter for albums with Apple Music ID if requested
            if has_apple_music is True:
                query = query.filter(Album.apple_music_id.isnot(None))
                logger.info("Filtering albums to include only those with Apple Music ID")
            
            # Filter for albums with minimum rating if requested
            if min_rating is not None:
                # Create a subquery that calculates average ratings
                avg_ratings = self.session.query(
                    Review.album_id,
                    func.avg(Review.rating).label('avg_rating')
                ).filter(Review.rating.isnot(None))\
                .group_by(Review.album_id)\
                .having(func.avg(Review.rating) >= min_rating)\
                .subquery()
                
                # Join with our album query
                query = query.join(
                    avg_ratings,
                    Album.id == avg_ratings.c.album_id
                )
                
                logger.info(f"Filtering albums to include only those with average rating >= {min_rating}")
            
            # Create a subquery to get the most recent review date for each album
            latest_review_dates = self.session.query(
                Review.album_id,
                func.max(Review.review_date).label('latest_review_date')
            ).group_by(Review.album_id).subquery()
            
            # Join with our album query
            query = query.outerjoin(
                latest_review_dates,
                Album.id == latest_review_dates.c.album_id
            )
            
            # Order by latest review date first (nulls last), then by release date
            query = query.order_by(
                latest_review_dates.c.latest_review_date.desc().nullsfirst(),
                Album.release_date.desc()
            )
            
            logger.info(f"Final SQL query: {str(query)}")
            albums = query.offset(offset).limit(limit).all()
            return [album.to_details_dict() for album in albums]
        except Exception as e:
            logger.error(f"Error in get_albums: {str(e)}")
            logger.error(f"Error details: {e.__class__.__name__}")
            logger.error(f"Stack trace: {traceback.format_exc()}")
            raise

    def get_album_details(self, album_id):
        """Get detailed information about a specific album."""
        album = self.session.query(Album).filter(Album.id == album_id).first()
        return album.to_details_dict() if album else None
        
    def get_album_by_apple_music_id(self, apple_music_id):
        """Get album by Apple Music ID."""
        album = self.session.query(Album).filter(Album.apple_music_id == apple_music_id).first()
        return album

    def count_albums(self, genre=None, year=None, review_source=None, has_apple_music=None, min_rating=None, search=None):
        """Count total number of albums with optional filtering."""
        try:
            # Base query for counting albums
            query = self.session.query(func.count(Album.id))
            query = self._filter_search(query, search)
            
            if genre:
                # Check both legacy genre field and new genres relationship
                genre_albums = self.session.query(Album.id).join(
                    Album.genres).filter(Genre.name.ilike(f'%{genre}%')
                ).subquery()
                
                query = query.filter(
                    (Album.genre.ilike(f'%{genre}%')) | 
                    (Album.id.in_(genre_albums))
                )
            
            if year:
                query = query.filter(extract('year', Album.release_date) == year)
            
            if review_source:
                # First get the IDs of albums with the specified review source
                album_ids_subquery = self.session.query(Review.album_id)\
                    .filter(Review.source == review_source)\
                    .distinct()\
                    .subquery()
                
                # Then filter albums by these IDs
                query = query.filter(Album.id.in_(album_ids_subquery))
            
            # Filter for albums with Apple Music ID if requested
            if has_apple_music is True:
                query = query.filter(Album.apple_music_id.isnot(None))
                logger.info("Counting albums with Apple Music ID only")
            
            # Filter for albums with minimum rating if requested
            if min_rating is not None:
                # Create a subquery that calculates average ratings
                avg_ratings = self.session.query(
                    Review.album_id,
                    func.avg(Review.rating).label('avg_rating')
                ).filter(Review.rating.isnot(None))\
                .group_by(Review.album_id)\
                .having(func.avg(Review.rating) >= min_rating)\
                .subquery()
                
                # Join with our album query
                query = query.join(
                    avg_ratings,
                    Album.id == avg_ratings.c.album_id
                )
                
                logger.info(f"Counting albums with average rating >= {min_rating}")
            
            logger.info(f"Final count SQL query: {str(query)}")
            result = query.scalar()
            return result
        except Exception as e:
            logger.error(f"Error in count_albums: {str(e)}")
            logger.error(f"Error details: {e.__class__.__name__}")
            logger.error(f"Stack trace: {traceback.format_exc()}")
            raise

    def add_album(self, album_data):
        """Add a new album and return its data."""
        try:
            # Check if we're adding genres
            genres_data = album_data.pop('genres', None)
            
            album = Album(**album_data)
            self.session.add(album)
            
            # Add genres if provided
            if genres_data:
                for genre_data in genres_data:
                    # Get or create genre
                    genre_name = genre_data if isinstance(genre_data, str) else genre_data['name']
                    genre = self.get_or_create_genre(genre_name)
                    album.genres.append(genre)
            
            self.session.commit()
            return album.to_dict()
        except Exception as e:
            self.session.rollback()
            raise e

    def update_album(self, album_id, album_data):
        """Update an existing album."""
        album = self.session.query(Album).filter(Album.id == album_id).first()
        if album:
            # Handle genres separately if provided
            genres_data = album_data.pop('genres', None)
            
            # Update album fields
            for key, value in album_data.items():
                setattr(album, key, value)
            
            # Update genres if provided
            if genres_data is not None:
                # Clear existing genres
                album.genres = []
                
                # Add new genres
                for genre_data in genres_data:
                    # Get or create genre
                    genre_name = genre_data if isinstance(genre_data, str) else genre_data['name']
                    genre = self.get_or_create_genre(genre_name)
                    album.genres.append(genre)
            
            self.session.commit()
            return album.to_dict()
        return None

    def delete_album(self, album_id):
        """Delete an album."""
        album = self.session.query(Album).filter(Album.id == album_id).first()
        if album:
            self.session.delete(album)
            self.session.commit()
            return True
        return False

    def add_review(self, review_data):
        """Add a new review."""
        try:
            review = Review(**review_data)
            self.session.add(review)
            self.session.commit()
            return review.to_dict()
        except Exception as e:
            self.session.rollback()
            raise e
            
    def get_review_by_external_id(self, source, external_review_id):
        """Get a review by its external ID from a specific source."""
        review = self.session.query(Review).filter(
            Review.source == source,
            Review.external_review_id == external_review_id
        ).first()
        return review

    def add_song(self, song_data):
        """Add a new song."""
        try:
            song = Song(**song_data)
            self.session.add(song)
            self.session.commit()
            return song.to_dict()
        except Exception as e:
            self.session.rollback()
            raise e
            
    def get_or_create_genre(self, genre_name):
        """Get an existing genre or create a new one if it doesn't exist."""
        genre = self.session.query(Genre).filter(Genre.name == genre_name).first()
        if not genre:
            genre = Genre(name=genre_name)
            self.session.add(genre)
            self.session.flush()  # Flush to get the ID without committing
        return genre
        
    def get_all_genres(self):
        """Get a list of all genres in the database."""
        genres = self.session.query(Genre).order_by(Genre.name).all()
        return [genre.to_dict() for genre in genres]
        
    def save_album_artwork(self, album_id, artwork_url):
        """Download and save album artwork locally."""
        if not artwork_url:
            logger.warning(f"No artwork URL provided for album ID {album_id}")
            return None
            
        album = self.session.query(Album).filter(Album.id == album_id).first()
        if not album:
            logger.warning(f"No album found with ID {album_id}")
            return None
            
        # Create covers directory if it doesn't exist
        covers_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../covers'))
        os.makedirs(covers_dir, exist_ok=True)
        
        # Generate filename based on artist, album name, and Apple Music ID
        safe_artist = "".join(c for c in album.band_name if c.isalnum() or c == ' ').strip().replace(' ', '_')
        safe_album = "".join(c for c in album.album_name if c.isalnum() or c == ' ').strip().replace(' ', '_')
        am_id = album.apple_music_id or str(album.id)
        
        filename = f"{safe_artist}_{safe_album}_{am_id}.jpg"
        filepath = os.path.join(covers_dir, filename)
        
        try:
            # Download the image
            response = requests.get(artwork_url, stream=True)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                response.raw.decode_content = True
                shutil.copyfileobj(response.raw, f)
                
            # Update the album record with the local path
            relative_path = os.path.join('covers', filename)
            album.local_art_path = relative_path
            self.session.commit()
            
            logger.info(f"Saved artwork for album '{album.band_name} - {album.album_name}' to {filepath}")
            return relative_path
        except Exception as e:
            logger.error(f"Error saving artwork for album ID {album_id}: {e}")
            return None
            
    def update_album_from_apple_music(self, album_id, apple_music_data):
        """Update album information from Apple Music data."""
        album = self.session.query(Album).filter(Album.id == album_id).first()
        if not album:
            logger.warning(f"No album found with ID {album_id}")
            return None
            
        try:
            # Update basic album info
            album.apple_music_id = apple_music_data.get('id')
            album.album_name = apple_music_data.get('name', album.album_name)
            album.band_name = apple_music_data.get('artist', album.band_name)
            album.apple_music_artist_id = apple_music_data.get('artistId')
            album.album_art_url = apple_music_data.get('artwork_url')
            album.apple_music_url = apple_music_data.get('url')
            album.release_date = datetime.strptime(apple_music_data.get('release_date'), '%Y-%m-%d').date() if apple_music_data.get('release_date') else album.release_date
            album.copyright = apple_music_data.get('copyright')
            album.record_label = apple_music_data.get('recordLabel')
            album.track_count = apple_music_data.get('trackCount')
            
            # Update embed code
            if album.apple_music_id:
                album.embed_code = f'<iframe allow="autoplay *; encrypted-media *; fullscreen *; clipboard-write" frameborder="0" height="450" style="width:100%;max-width:660px;overflow:hidden;background:transparent;" sandbox="allow-forms allow-popups allow-same-origin allow-scripts allow-storage-access-by-user-activation allow-top-navigation-by-user-activation" src="https://embed.music.apple.com/us/album/{album.apple_music_id}"></iframe>'
            
            # Save artwork locally
            if album.album_art_url and not album.local_art_path:
                self.save_album_artwork(album_id, album.album_art_url)
            
            # Update or create songs
            if 'tracks' in apple_music_data:
                # Calculate total runtime
                total_runtime = 0
                
                # Store existing songs by track number for efficient lookup
                existing_songs = {song.track_number: song for song in album.songs}
                
                # Keep track of new/updated songs
                processed_songs = set()
                
                for track_data in apple_music_data['tracks']:
                    track_num = track_data.get('track_number')
                    if not track_num:
                        continue
                        
                    # Add to total runtime
                    total_runtime += track_data.get('duration', 0) or 0
                    
                    # Check if song exists
                    if track_num in existing_songs:
                        # Update existing song
                        song = existing_songs[track_num]
                        song.title = track_data.get('name', song.title)
                        song.duration = track_data.get('duration', song.duration)
                        song.apple_music_id = track_data.get('id')
                        song.preview_url = track_data.get('preview_url')
                        song.disc_number = track_data.get('disc_number', 1)
                    else:
                        # Create new song
                        song = Song(
                            album_id=album.id,
                            track_number=track_num,
                            title=track_data.get('name'),
                            duration=track_data.get('duration'),
                            apple_music_id=track_data.get('id'),
                            preview_url=track_data.get('preview_url'),
                            disc_number=track_data.get('disc_number', 1)
                        )
                        self.session.add(song)
                    
                    processed_songs.add(track_num)
                
                # Update album total runtime
                album.total_runtime = total_runtime
                
                # Remove songs that weren't in the Apple Music data
                for track_num, song in existing_songs.items():
                    if track_num not in processed_songs:
                        self.session.delete(song)
            
            # Update genres
            if 'genres' in apple_music_data and apple_music_data['genres']:
                # Clear existing genres
                album.genres = []
                
                # Add new genres from Apple Music
                for genre_name in apple_music_data['genres']:
                    genre = self.get_or_create_genre(genre_name)
                    album.genres.append(genre)
                
                # Also update the legacy genre field
                album.genre = ', '.join(apple_music_data['genres'])
            
            self.session.commit()
            logger.info(f"Updated album '{album.band_name} - {album.album_name}' with Apple Music data")
            return album.to_dict()
        except Exception as e:
            self.session.rollback()
            logger.error(f"Error updating album from Apple Music data: {e}")
            raise e

    def get_review_sources(self):
        """Get a list of all unique review sources in the database."""
        try:
            sources = self.session.query(Review.source).distinct().all()
            return [source[0] for source in sources]
        except Exception as e:
            self.session.rollback()
            raise e

# Create a global database instance
db = Database()

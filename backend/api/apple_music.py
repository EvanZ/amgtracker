import os
import json
import logging
import jwt
import requests
from dotenv import load_dotenv
import applemusicpy
import datetime
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional, Dict, Any

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

class AppleMusicClient:
    def __init__(self):
        # Get credentials from environment variables
        self.team_id = os.getenv('APPLE_MUSIC_TEAM_ID')
        self.key_id = os.getenv('APPLE_MUSIC_KEY_ID')
        self.private_key_path = os.getenv('APPLE_MUSIC_PRIVATE_KEY')
        self.user_token = os.getenv('APPLE_MUSIC_USER_TOKEN')
        
        # Clean up user token (remove any whitespace or line breaks)
        if self.user_token:
            self.user_token = self.user_token.strip().replace('\n', '').replace('\r', '')
            logger.debug(f"User token length: {len(self.user_token)} characters")
        
        # Store the generated developer token
        self.developer_token = None
        
        # Initialize client
        self.client = None
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Apple Music client."""
        if all([self.team_id, self.key_id, self.private_key_path]):
            try:
                # Check if private key file exists
                if not os.path.exists(self.private_key_path):
                    logger.error(f"Private key file not found at {self.private_key_path}")
                    return
                
                # Read the private key
                with open(self.private_key_path, 'r') as keyfile:
                    private_key = keyfile.read()
                
                # Generate and store the developer token
                self.developer_token = self._generate_developer_token(private_key)
                
                # Create the client
                try:
                    self.client = applemusicpy.AppleMusic(
                        secret_key=private_key,
                        key_id=self.key_id,
                        team_id=self.team_id
                    )
                    logger.info("Apple Music client initialized successfully")
                except Exception as e:
                    logger.error(f"Failed to initialize AppleMusic client: {e}")
                    self.client = None
                
            except Exception as e:
                logger.error(f"Failed to initialize Apple Music client: {e}")
                self.client = None
        else:
            logger.warning("Missing Apple Music API credentials in .env file")
    
    def _generate_developer_token(self, private_key):
        """Generate an Apple Music developer token."""
        try:
            # Prepare the token payload
            time_now = datetime.datetime.now()
            expiration_time = time_now + datetime.timedelta(hours=4)  # Reduced from 12 to 4 hours
            
            token_payload = {
                'iss': self.team_id,  # Team ID
                'iat': int(time_now.timestamp()),  # Issued at time
                'exp': int(expiration_time.timestamp()),  # Expiration time (4 hours)
                'sub': 'metal_albums_app',  # Your app bundle ID or any identifier
            }
            
            # Generate the token
            headers = {
                'kid': self.key_id,  # Key ID
                'alg': 'ES256'  # Algorithm
            }
            
            token = jwt.encode(
                payload=token_payload,
                key=private_key,
                algorithm='ES256',
                headers=headers
            )
            
            logger.debug("Developer token generated successfully")
            logger.info(f"Token will expire in 4 hours at {expiration_time}")
            return token
            
        except Exception as e:
            logger.error(f"Error generating developer token: {e}")
            return None
    
    def is_configured(self):
        """Check if the Apple Music client is properly configured."""
        is_ready = self.developer_token is not None
        
        if not is_ready:
            logger.warning("Apple Music client is not properly configured")
            
        if not self.user_token:
            logger.warning("No user token found. Some functionality will be limited")
            
        return is_ready
    
    def search_album(self, artist, album_name):
        """Search for an album on Apple Music."""
        if not self.is_configured():
            logger.warning("Cannot search for album: Apple Music client not configured")
            return None
            
        # Try direct API first (more reliable)
        direct_result = self.search_album_direct_api(artist, album_name)
        if direct_result:
            return direct_result
            
        # Fall back to library search if direct API fails
        if self.client:
            try:
                logger.info(f"Falling back to library search for '{artist} - {album_name}'")
                query = f"{artist} {album_name}"
                results = self.client.search(query, types=['albums'], limit=5)
                
                if 'albums' in results and 'data' in results['albums']:
                    for album in results['albums']['data']:
                        # Check if artist name is similar
                        if artist.lower() in album['attributes']['artistName'].lower():
                            album_data = {
                                'id': album['id'],
                                'name': album['attributes']['name'],
                                'artist': album['attributes']['artistName'],
                                'url': album['attributes'].get('url'),
                                'artwork_url': self._get_artwork_url(album['attributes'].get('artwork')),
                                'track_count': album['attributes'].get('trackCount'),
                                'release_date': album['attributes'].get('releaseDate')
                            }
                            logger.info(f"Found matching album: {album_data['artist']} - {album_data['name']}")
                            return album_data
                    
                    logger.info(f"No exact match found for '{artist} - {album_name}'")
                else:
                    logger.info(f"No albums found for query '{query}'")
                
                return None
            except Exception as e:
                logger.error(f"Error searching Apple Music with library: {e}")
                return None
        else:
            logger.warning("Apple Music client library not initialized, using only direct API")
            return None
    
    def search_album_direct_api(self, artist, album_name):
        """
        Search for an album using the direct Apple Music API.
        This is an alternative to using the applemusicpy library.
        """
        if not self.developer_token:
            logger.warning("Cannot search for album: No developer token")
            return None
            
        try:
            logger.info(f"Searching Apple Music API directly for '{artist} - {album_name}'")
            query = f"{artist} {album_name}".replace(' ', '+')
            
            headers = {
                'Authorization': f'Bearer {self.developer_token}'
            }
            
            response = requests.get(
                f'https://api.music.apple.com/v1/catalog/us/search?term={query}&types=albums&limit=5',
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"API search failed: {response.status_code} - {response.text}")
                return None
                
            data = response.json()
            
            if 'results' in data and 'albums' in data['results'] and 'data' in data['results']['albums']:
                albums = data['results']['albums']['data']
                
                for album in albums:
                    attrs = album['attributes']
                    # Check if artist name is similar
                    if artist.lower() in attrs['artistName'].lower():
                        album_data = {
                            'id': album['id'],
                            'name': attrs['name'],
                            'artist': attrs['artistName'],
                            'url': attrs.get('url'),
                            'artwork_url': self._get_artwork_url(attrs.get('artwork')),
                            'track_count': attrs.get('trackCount'),
                            'release_date': attrs.get('releaseDate')
                        }
                        logger.info(f"Found matching album: {album_data['artist']} - {album_data['name']}")
                        return album_data
                
                logger.info(f"No exact match found for '{artist} - {album_name}'")
                return None
            else:
                logger.info(f"No albums found for query '{query}'")
                return None
                
        except Exception as e:
            logger.error(f"Error in direct API search: {e}")
            return None
    
    def get_album_details(self, album_id):
        """Get detailed information about an album."""
        if not self.is_configured():
            logger.warning("Cannot get album details: client not configured")
            return None
        
        # Try direct API first
        try:
            logger.info(f"Getting details for album {album_id}")
            
            headers = {
                'Authorization': f'Bearer {self.developer_token}'
            }
            
            response = requests.get(
                f'https://api.music.apple.com/v1/catalog/us/albums/{album_id}',
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"API get album details failed: {response.status_code} - {response.text}")
                return None
                
            data = response.json()
            
            if 'data' in data and len(data['data']) > 0:
                album_data = data['data'][0]
                attrs = album_data['attributes']
                
                # Extract artist ID from relationships if available
                artist_id = None
                if 'relationships' in album_data and 'artists' in album_data['relationships']:
                    artists_data = album_data['relationships']['artists']['data']
                    if artists_data and len(artists_data) > 0:
                        artist_id = artists_data[0]['id']
                
                tracks = []
                if 'relationships' in album_data and 'tracks' in album_data['relationships'] and 'data' in album_data['relationships']['tracks']:
                    for track in album_data['relationships']['tracks']['data']:
                        track_attrs = track['attributes']
                        tracks.append({
                            'id': track['id'],
                            'name': track_attrs.get('name'),
                            'track_number': track_attrs.get('trackNumber'),
                            'disc_number': track_attrs.get('discNumber', 1),
                            'duration': track_attrs.get('durationInMillis'),
                            'preview_url': track_attrs.get('previews', [{}])[0].get('url') if track_attrs.get('previews') else None
                        })
                
                # Calculate total runtime
                total_runtime = sum(track.get('duration', 0) or 0 for track in tracks)
                
                # Extract additional metadata
                copyright = attrs.get('copyright')
                record_label = attrs.get('recordLabel')
                track_count = attrs.get('trackCount')
                
                return {
                    'id': album_data['id'],
                    'name': attrs.get('name'),
                    'artist': attrs.get('artistName'),
                    'artistId': artist_id,
                    'genre': attrs.get('genreNames', [])[0] if attrs.get('genreNames') else None,
                    'genreNames': attrs.get('genreNames', []),  # Return all genres
                    'release_date': attrs.get('releaseDate'),
                    'tracks': tracks,
                    'url': attrs.get('url'),
                    'artwork_url': self._get_artwork_url(attrs.get('artwork')),
                    'copyright': copyright,
                    'recordLabel': record_label,
                    'trackCount': track_count,
                    'total_runtime': total_runtime
                }
            else:
                logger.warning(f"No album found with ID {album_id}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting album details via API: {e}")
            
            # Fall back to client library if available
            if self.client:
                try:
                    album = self.client.get_album(album_id)
                    
                    if 'data' in album and len(album['data']) > 0:
                        album_data = album['data'][0]
                        attrs = album_data['attributes']
                        
                        # Extract artist ID from relationships if available
                        artist_id = None
                        if 'relationships' in album_data and 'artists' in album_data['relationships']:
                            artists_data = album_data['relationships']['artists']['data']
                            if artists_data and len(artists_data) > 0:
                                artist_id = artists_data[0]['id']
                        
                        tracks = []
                        if 'relationships' in album_data and 'tracks' in album_data['relationships']:
                            for track in album_data['relationships']['tracks']['data']:
                                track_attrs = track['attributes']
                                tracks.append({
                                    'id': track['id'],
                                    'name': track_attrs.get('name'),
                                    'track_number': track_attrs.get('trackNumber'),
                                    'disc_number': track_attrs.get('discNumber', 1),
                                    'duration': track_attrs.get('durationInMillis'),
                                    'preview_url': track_attrs.get('previews', [{}])[0].get('url') if 'previews' in track_attrs else None
                                })
                        
                        # Calculate total runtime
                        total_runtime = sum(track.get('duration', 0) or 0 for track in tracks)
                        
                        # Extract additional metadata
                        copyright = attrs.get('copyright')
                        record_label = attrs.get('recordLabel')
                        track_count = attrs.get('trackCount')
                        
                        return {
                            'id': album_data['id'],
                            'name': attrs.get('name'),
                            'artist': attrs.get('artistName'),
                            'artistId': artist_id,
                            'genre': attrs.get('genreNames', [])[0] if attrs.get('genreNames') else None,
                            'genreNames': attrs.get('genreNames', []),  # Return all genres
                            'release_date': attrs.get('releaseDate'),
                            'tracks': tracks,
                            'url': attrs.get('url'),
                            'artwork_url': self._get_artwork_url(attrs.get('artwork')),
                            'copyright': copyright,
                            'recordLabel': record_label,
                            'trackCount': track_count,
                            'total_runtime': total_runtime
                        }
                    else:
                        logger.warning(f"No album found with ID {album_id} using client library")
                        return None
                except Exception as e:
                    logger.error(f"Error getting album details with client library: {e}")
                    return None
            else:
                return None
    
    def test_connection(self):
        """Test the connection to Apple Music API."""
        if not self.developer_token:
            logger.error("Cannot test connection: No developer token")
            return False, "No developer token"
        
        try:
            # Test basic API access
            headers = {
                'Authorization': f'Bearer {self.developer_token}'
            }
            
            # Use the retry mechanism for the genres request
            response, was_refreshed = self._make_request_with_retry(
                'https://api.music.apple.com/v1/catalog/us/genres',
                headers
            )
            
            if response.status_code != 200:
                logger.error(f"API test failed: {response.status_code} - {response.text}")
                return False, f"API error: {response.status_code}"
            
            refresh_message = " (token was refreshed)" if was_refreshed else ""
            
            # Test user-specific functionality if user token is available
            if self.user_token:
                logger.info("Testing user token...")
                headers['Music-User-Token'] = self.user_token
                
                # First try the library endpoint (more likely to work with less permissions)
                response, user_token_refreshed = self._make_request_with_retry(
                    'https://api.music.apple.com/v1/me/library/recently-added',
                    headers
                )
                
                if response.status_code == 200:
                    logger.info("User token test successful with library endpoint")
                    if user_token_refreshed:
                        refresh_message = " (tokens were refreshed)"
                    return True, f"Connection successful{refresh_message}"
                else:
                    # If that fails, try recommendations as a fallback
                    logger.warning(f"User token test with library endpoint failed: {response.status_code}")
                    logger.info("Trying recommendations endpoint...")
                    
                    response, rec_token_refreshed = self._make_request_with_retry(
                        'https://api.music.apple.com/v1/me/recommendations',
                        headers
                    )
                    
                    if response.status_code != 200:
                        logger.warning(f"User token test failed: {response.status_code} - {response.text}")
                        return True, f"API connection OK{refresh_message}, but user token is invalid"
            
            logger.info("Apple Music API connection successful")
            return True, f"Connection successful{refresh_message}"
            
        except Exception as e:
            logger.error(f"Connection test error: {e}")
            return False, f"Error: {str(e)}"
    
    def get_or_create_yearly_playlist(self, year):
        """Get or create a playlist for the specified year."""
        if not self.is_configured() or not self.user_token:
            logger.warning("Cannot access playlists: missing user token or not configured")
            return None
        
        playlist_name = f"Best Metal Albums {year}"
        
        try:
            logger.info(f"Looking for playlist: {playlist_name}")
            
            # Use direct API
            headers = {
                'Authorization': f'Bearer {self.developer_token}',
                'Music-User-Token': self.user_token
            }
            
            # Get user playlists
            response = requests.get(
                'https://api.music.apple.com/v1/me/library/playlists',
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"Error getting playlists: {response.status_code} - {response.text}")
                return None
            
            data = response.json()
            
            # Look for existing playlist
            existing_playlist = None
            if 'data' in data:
                for playlist in data['data']:
                    if playlist['attributes']['name'] == playlist_name:
                        logger.info(f"Found existing playlist: {playlist_name}")
                        return {
                            'id': playlist['id'],
                            'name': playlist_name,
                            'exists': True
                        }
            
            # Create new playlist if not found
            logger.info(f"Creating new playlist: {playlist_name}")
            
            # Prepare the request
            description = f"The best metal album releases of {year}. Automatically curated by Monthly Best Metal Albums."
            
            payload = {
                'attributes': {
                    'name': playlist_name,
                    'description': description
                }
            }
            
            # Create playlist
            response = requests.post(
                'https://api.music.apple.com/v1/me/library/playlists',
                headers=headers,
                json=payload
            )
            
            if response.status_code != 201:
                logger.error(f"Error creating playlist: {response.status_code} - {response.text}")
                return None
            
            data = response.json()
            
            if 'data' in data and len(data['data']) > 0:
                playlist_id = data['data'][0]['id']
                return {
                    'id': playlist_id,
                    'name': playlist_name,
                    'exists': False
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error creating/finding playlist: {e}")
            return None

    def get_playlists(self):
        """Get all playlists for the authenticated user."""
        if not self.is_configured():
            logger.warning("Cannot get playlists: Apple Music client not configured")
            return []
        
        try:
            headers = {
                'Authorization': f'Bearer {self.developer_token}',
                'Music-User-Token': self.user_token
            }
            
            response = requests.get(
                'https://api.music.apple.com/v1/me/library/playlists',
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"Error getting playlists: {response.status_code} - {response.text}")
                return []
            
            data = response.json()
            logger.info(f"Raw API response: {json.dumps(data)}")
            
            playlists = []
            
            if 'data' in data:
                for playlist in data['data']:
                    attributes = playlist.get('attributes', {})
                    artwork = attributes.get('artwork', {})
                    
                    # Debug log each playlist structure
                    logger.info(f"Processing playlist: {json.dumps(playlist)}")
                    
                    playlist_data = {
                        'id': playlist.get('id'),
                        'name': attributes.get('name', 'Unnamed Playlist'),
                        'description': attributes.get('description', ''),
                        'artwork_url': artwork.get('url') if artwork else None,
                        'track_count': attributes.get('trackCount', 0)
                    }
                    playlists.append(playlist_data)
            
            # Debug the final playlist list
            logger.info(f"Final playlists structure: {json.dumps(playlists)}")
            
            logger.info(f"Found {len(playlists)} playlists")
            return playlists
            
        except Exception as e:
            logger.error(f"Error getting playlists: {e}")
            return []
    
    def add_album_to_playlist(self, playlist_id, album_id):
        """Add an album to a playlist."""
        if not self.is_configured():
            logger.warning("Cannot add to playlist: Apple Music client not configured")
            return False, "Client not configured"
        
        if not playlist_id or not album_id:
            logger.warning("Missing playlist ID or album ID")
            return False, "Missing playlist ID or album ID"
        
        try:
            logger.info(f"Adding album {album_id} to playlist {playlist_id}")
            
            # First, get album tracks
            headers = {
                'Authorization': f'Bearer {self.developer_token}',
                'Music-User-Token': self.user_token
            }
            
            # Get album details to find tracks
            response = requests.get(
                f'https://api.music.apple.com/v1/catalog/us/albums/{album_id}/tracks',
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"Error getting album tracks: {response.status_code} - {response.text}")
                return False, f"Failed to get album tracks: {response.status_code}"
            
            data = response.json()
            track_ids = []
            
            # Extract track IDs
            if 'data' in data:
                for track in data['data']:
                    track_ids.append({
                        'id': track['id'],
                        'type': 'songs'
                    })
            
            if not track_ids:
                logger.warning(f"No tracks found for album {album_id}")
                return False, "No tracks found for this album"
            
            # Add tracks to playlist
            logger.info(f"Adding {len(track_ids)} tracks to playlist {playlist_id}")
            
            # Prepare the request
            payload = {
                'data': track_ids
            }
            
            # Add tracks to playlist
            response = requests.post(
                f'https://api.music.apple.com/v1/me/library/playlists/{playlist_id}/tracks',
                headers=headers,
                json=payload
            )
            
            if response.status_code in [200, 201, 204]:
                logger.info(f"Successfully added album {album_id} to playlist {playlist_id}")
                return True, "Successfully added to playlist"
            else:
                logger.error(f"Error adding tracks to playlist: {response.status_code} - {response.text}")
                return False, f"Failed with status code: {response.status_code}"
            
        except Exception as e:
            logger.error(f"Error adding album to playlist: {e}")
            return False, str(e)
    
    def _get_artwork_url(self, artwork):
        """Get a properly formatted artwork URL."""
        if not artwork:
            return None
        
        width = artwork.get('width', 600)
        height = artwork.get('height', 600)
        url = artwork.get('url', '')
        
        if url:
            return url.replace('{w}', str(width)).replace('{h}', str(height))
        return None

    def refresh_tokens(self):
        """
        Refresh the developer token and reinitialize the client.
        This can be called when 401 errors are encountered.
        """
        logger.info("Refreshing Apple Music tokens and reinitializing client")
        try:
            # Check if private key file exists
            if not os.path.exists(self.private_key_path):
                logger.error(f"Private key file not found at {self.private_key_path}")
                return False
            
            # Read the private key
            with open(self.private_key_path, 'r') as keyfile:
                private_key = keyfile.read()
            
            # Generate fresh developer token
            self.developer_token = self._generate_developer_token(private_key)
            
            # Reinitialize the client with new token
            try:
                self.client = applemusicpy.AppleMusic(
                    secret_key=private_key,
                    key_id=self.key_id,
                    team_id=self.team_id
                )
                logger.info("Apple Music client reinitialized successfully with fresh token")
                return True
            except Exception as e:
                logger.error(f"Failed to reinitialize AppleMusic client: {e}")
                self.client = None
                return False
                
        except Exception as e:
            logger.error(f"Failed to refresh tokens: {e}")
            return False
    
    def _make_request_with_retry(self, url, headers, max_retries=1):
        """
        Make a request to the Apple Music API with token refresh retry on 401.
        
        Returns:
            tuple: (response object, was_refreshed boolean)
        """
        response = requests.get(url, headers=headers)
        
        # If we got a 401 and haven't exceeded retries, refresh token and try again
        if response.status_code == 401 and max_retries > 0:
            logger.warning(f"Received 401 response from Apple Music API, attempting token refresh")
            
            # Try to refresh tokens
            if self.refresh_tokens():
                # Update the Authorization header with new token
                headers['Authorization'] = f'Bearer {self.developer_token}'
                
                # If we have a user token, update that too
                if self.user_token and 'Music-User-Token' in headers:
                    headers['Music-User-Token'] = self.user_token
                
                # Retry the request
                logger.info("Retrying request with refreshed token")
                response = requests.get(url, headers=headers)
                return response, True
        
        return response, False

# Create a client instance
apple_music = AppleMusicClient()

router = APIRouter()

# Pydantic models
class Playlist(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    artwork_url: Optional[str] = None
    track_count: Optional[int] = 0

class AddToPlaylistRequest(BaseModel):
    playlist_id: str
    album_id: str

class AddToPlaylistResponse(BaseModel):
    success: bool
    message: str

@router.get("/playlists", response_model=List[Dict])
async def get_user_playlists():
    """Get all playlists for the authenticated user."""
    try:
        playlists = apple_music.get_playlists()
        if not playlists:
            return []
        return playlists
    except Exception as e:
        logger.error(f"Error in get_user_playlists endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/playlists/add", response_model=AddToPlaylistResponse)
async def add_album_to_playlist(request: AddToPlaylistRequest):
    """Add an album to a specified playlist."""
    try:
        success, message = apple_music.add_album_to_playlist(request.playlist_id, request.album_id)
        
        if success:
            return AddToPlaylistResponse(success=True, message="Album added to playlist successfully")
        else:
            return AddToPlaylistResponse(success=False, message=message)
    except Exception as e:
        logger.error(f"Error in add_album_to_playlist endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e)) 
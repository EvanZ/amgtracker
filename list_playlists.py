#!/usr/bin/env python3
"""
Test script to list Apple Music playlists.

This script verifies that your Apple Music user token is working by retrieving
and displaying a list of your playlists.
"""

import os
import sys
import json
import logging
import base64
from dotenv import load_dotenv
import requests
from datetime import datetime

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add the project root to the path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

# Import the Apple Music client
try:
    from backend.api.apple_music import apple_music
except ImportError:
    logger.error("Could not import Apple Music client. Make sure you're in the project root directory.")
    sys.exit(1)

def inspect_token(token, token_type="User"):
    """Inspect a token's format and structure."""
    print(f"\n=== {token_type} Token Inspection ===")
    
    if not token:
        print(f"❌ No {token_type.lower()} token found.")
        return
    
    print(f"Token length: {len(token)} characters")
    print(f"First 20 chars: {token[:20]}...")
    print(f"Last 20 chars: ...{token[-20:]}")
    
    # Check if it's base64-encoded
    try:
        parts = token.split('.')
        if len(parts) == 3:  # Looks like a JWT
            print("Token appears to be in JWT format (has 3 parts separated by periods)")
            
            # Try to decode the header
            header_bytes = base64.b64decode(parts[0] + '=' * ((4 - len(parts[0]) % 4) % 4))
            header = json.loads(header_bytes)
            print(f"JWT Header: {json.dumps(header, indent=2)}")
            
            # Check for common JWT fields
            if 'kid' in header:
                print(f"✅ Header contains 'kid' field: {header['kid']}")
            if 'alg' in header:
                print(f"✅ Header contains 'alg' field: {header['alg']}")
        else:
            print("Token does not appear to be in standard JWT format")
    except Exception as e:
        print(f"Could not decode token as JWT: {e}")
    
    # Check for common issues
    if '\n' in token or '\r' in token:
        print("❌ Warning: Token contains newline characters")
    if ' ' in token:
        print("❌ Warning: Token contains spaces")
    if '\t' in token:
        print("❌ Warning: Token contains tab characters")
    
    print("Token format appears valid" if len(token) > 20 and '.' in token else "Token format may not be valid")

def test_token(manual_token=None):
    """Test if the token is valid by making a simple API request."""
    print("\n=== Testing Apple Music Token ===")
    
    # Check if the client is initialized
    if not apple_music.is_configured():
        logger.error("Apple Music client is not configured.")
        return False
    
    # Use provided token or the one from the client
    user_token = manual_token or apple_music.user_token
    
    # Check if we have a user token
    if not user_token:
        logger.error("No Apple Music user token found.")
        return False
    
    # Inspect the tokens
    inspect_token(apple_music.developer_token, "Developer")
    inspect_token(user_token, "User")
    
    try:
        # Set up headers with both tokens
        headers = {
            'Authorization': f'Bearer {apple_music.developer_token}',
            'Music-User-Token': user_token
        }
        
        print("\nSending test request with headers:")
        print(f"Authorization: Bearer {apple_music.developer_token[:10]}...{apple_music.developer_token[-10:]}")
        print(f"Music-User-Token: {user_token[:10]}...{user_token[-10:]}")
        
        # Try to get user's recently added items (simple token validation)
        print("\nTesting endpoint: https://api.music.apple.com/v1/me/library/recently-added")
        response = requests.get(
            'https://api.music.apple.com/v1/me/library/recently-added',
            headers=headers
        )
        
        print(f"Response status code: {response.status_code}")
        
        if response.status_code == 200:
            print("✅ Token test successful! Your Apple Music token is valid.")
            return True
        else:
            print(f"❌ Error testing token. Status code: {response.status_code}")
            print(f"Response: {response.text}")
            
            # Provide suggestions based on error
            if response.status_code == 401:
                print("\nSuggestions:")
                print("- Your developer token may be invalid")
                print("- Check that your Apple Developer account has MusicKit enabled")
            elif response.status_code == 403:
                print("\nSuggestions:")
                print("- Your user token may be invalid")
                print("- Make sure you have an active Apple Music subscription")
                print("- The Apple ID used for the token must have access to Apple Music")
                
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def get_playlists(manual_token=None):
    """Get and display user's Apple Music playlists."""
    print("\n=== Your Apple Music Playlists ===")
    
    # Use provided token or the one from the client
    user_token = manual_token or apple_music.user_token
    
    try:
        # Set up headers with both tokens
        headers = {
            'Authorization': f'Bearer {apple_music.developer_token}',
            'Music-User-Token': user_token
        }
        
        # Get user's playlists
        response = requests.get(
            'https://api.music.apple.com/v1/me/library/playlists',
            headers=headers
        )
        
        if response.status_code != 200:
            print(f"❌ Error getting playlists. Status code: {response.status_code}")
            print(f"Response: {response.text}")
            return
        
        data = response.json()
        
        if 'data' not in data or not data['data']:
            print("No playlists found in your Apple Music library.")
            return
        
        playlists = data['data']
        print(f"Found {len(playlists)} playlists in your library:")
        print("-" * 50)
        
        for i, playlist in enumerate(playlists, 1):
            attrs = playlist['attributes']
            name = attrs.get('name', 'Unnamed Playlist')
            description = attrs.get('description', {}).get('standard', 'No description')
            track_count = attrs.get('trackCount', 0)
            date_added = datetime.fromisoformat(attrs.get('dateAdded', '').replace('Z', '+00:00')).strftime('%Y-%m-%d') if attrs.get('dateAdded') else 'Unknown'
            
            print(f"{i}. {name}")
            print(f"   Tracks: {track_count}")
            print(f"   Added: {date_added}")
            if description and description != 'No description':
                print(f"   Description: {description}")
            print("-" * 50)
            
        return playlists
    except Exception as e:
        print(f"❌ Error retrieving playlists: {e}")
        return None

def get_playlist_tracks(playlist_id, limit=10, manual_token=None):
    """Get and display tracks for a specific playlist."""
    print(f"\n=== Tracks for Playlist ID: {playlist_id} ===")
    
    # Use provided token or the one from the client
    user_token = manual_token or apple_music.user_token
    
    try:
        # Set up headers with both tokens
        headers = {
            'Authorization': f'Bearer {apple_music.developer_token}',
            'Music-User-Token': user_token
        }
        
        # Get playlist tracks
        response = requests.get(
            f'https://api.music.apple.com/v1/me/library/playlists/{playlist_id}/tracks',
            headers=headers
        )
        
        if response.status_code != 200:
            print(f"❌ Error getting playlist tracks. Status code: {response.status_code}")
            print(f"Response: {response.text}")
            return
        
        data = response.json()
        
        if 'data' not in data or not data['data']:
            print("No tracks found in this playlist.")
            return
        
        tracks = data['data']
        display_limit = min(limit, len(tracks))
        
        print(f"Found {len(tracks)} tracks in total. Showing first {display_limit}:")
        print("-" * 50)
        
        for i, track in enumerate(tracks[:display_limit], 1):
            attrs = track['attributes']
            name = attrs.get('name', 'Unknown Track')
            artist = attrs.get('artistName', 'Unknown Artist')
            album = attrs.get('albumName', 'Unknown Album')
            duration = attrs.get('durationInMillis', 0) / 1000  # Convert to seconds
            
            print(f"{i}. {name}")
            print(f"   Artist: {artist}")
            print(f"   Album: {album}")
            print(f"   Duration: {int(duration // 60)}:{int(duration % 60):02d}")
            print("-" * 50)
            
    except Exception as e:
        print(f"❌ Error retrieving playlist tracks: {e}")

def main():
    """Main function to test Apple Music token and list playlists."""
    print("====================================")
    print("Apple Music Playlist Test")
    print("====================================")
    
    # Check if we should use a manual token from command line
    manual_token = None
    if len(sys.argv) > 1 and sys.argv[1].startswith('--token='):
        manual_token = sys.argv[1].split('=', 1)[1]
        print(f"Using token provided via command line: {manual_token[:10]}...{manual_token[-10:]}")
    
    # Check if token should be read from a file
    elif len(sys.argv) > 1 and sys.argv[1].startswith('--token-file='):
        token_file = sys.argv[1].split('=', 1)[1]
        try:
            with open(token_file, 'r') as f:
                manual_token = f.read().strip()
                print(f"Using token from file {token_file}: {manual_token[:10]}...{manual_token[-10:]}")
        except Exception as e:
            print(f"Error reading token file: {e}")
    
    # Allow manual token entry
    if len(sys.argv) > 1 and sys.argv[1] == '--manual':
        print("\nPlease enter your Apple Music user token:")
        manual_token = input("> ").strip()
        print(f"Using manually entered token: {manual_token[:10]}...{manual_token[-10:]}")
    
    # Test the token
    if not test_token(manual_token):
        print("\n❌ Token test failed. Please check your Apple Music configuration.")
        return
    
    # Get playlists
    playlists = get_playlists(manual_token)
    
    if playlists and len(playlists) > 0:
        # Ask if the user wants to see tracks for a specific playlist
        print("\nWould you like to see tracks from a specific playlist? (y/n)")
        choice = input("> ").strip().lower()
        
        if choice == 'y':
            print("\nEnter the number of the playlist you want to see tracks for:")
            try:
                playlist_num = int(input("> ").strip())
                if 1 <= playlist_num <= len(playlists):
                    playlist_id = playlists[playlist_num-1]['id']
                    get_playlist_tracks(playlist_id, 10, manual_token)
                else:
                    print("Invalid playlist number.")
            except ValueError:
                print("Please enter a valid number.")
    
    print("\n====================================")
    print("Test Complete!")
    print("====================================")

if __name__ == "__main__":
    main() 
#!/usr/bin/env python3
"""
Simple HTTP server to serve the MusicKit token generator page.
This helps avoid any cross-origin or file:// protocol issues.
"""

import http.server
import socketserver
import os
import webbrowser
import sys
import subprocess
import time
from datetime import datetime

# Configuration
PORT = 8888
FILENAME = "musickit_token.html"
DEVELOPER_TOKEN = None

# Check if the file exists
if not os.path.exists(FILENAME):
    print(f"Error: {FILENAME} not found. Run setup_apple_music.py first.")
    sys.exit(1)

# Try to get the developer token
try:
    from backend.api.apple_music import apple_music
    if apple_music.developer_token:
        DEVELOPER_TOKEN = apple_music.developer_token
        print("✅ Got developer token from apple_music module")
except Exception as e:
    print(f"Warning: Couldn't import apple_music module: {e}")
    # Try to get it directly
    try:
        import jwt
        import datetime
        
        print("Trying to generate a developer token directly...")
        
        # Get credentials from environment variables
        team_id = os.getenv('APPLE_MUSIC_TEAM_ID')
        key_id = os.getenv('APPLE_MUSIC_KEY_ID')
        private_key_path = os.getenv('APPLE_MUSIC_PRIVATE_KEY')
        
        if all([team_id, key_id, private_key_path]) and os.path.exists(private_key_path):
            # Read the private key
            with open(private_key_path, 'r') as keyfile:
                private_key = keyfile.read()
            
            # Generate token
            time_now = datetime.datetime.now()
            expiration_time = time_now + datetime.timedelta(hours=12)
            
            payload = {
                'iss': team_id,
                'iat': int(time_now.timestamp()),
                'exp': int(expiration_time.timestamp()),
                'sub': 'metal_albums_app',
            }
            
            headers = {
                'kid': key_id,
                'alg': 'ES256'
            }
            
            token = jwt.encode(
                payload=payload,
                key=private_key,
                algorithm='ES256',
                headers=headers
            )
            
            DEVELOPER_TOKEN = token
            print("✅ Generated a fresh developer token")
        else:
            print("❌ Missing credentials for developer token generation")
    except Exception as e:
        print(f"Warning: Failed to generate developer token: {e}")

# If we have a developer token, update the HTML file
if DEVELOPER_TOKEN:
    print(f"Updating {FILENAME} with current developer token...")
    
    try:
        with open(FILENAME, 'r') as file:
            html_content = file.read()
        
        # Replace the existing token in the meta tag
        import re
        updated_content = re.sub(
            r'<meta name="apple-music-developer-token" content="[^"]*">',
            f'<meta name="apple-music-developer-token" content="{DEVELOPER_TOKEN}">',
            html_content
        )
        
        with open(FILENAME, 'w') as file:
            file.write(updated_content)
        
        print(f"✅ Updated {FILENAME} with current developer token")
    except Exception as e:
        print(f"Warning: Couldn't update HTML file with token: {e}")

class MyHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        print(f"[{timestamp}] {self.address_string()} - {format % args}")

# Create and start the HTTP server
handler = MyHTTPRequestHandler
httpd = socketserver.TCPServer(("", PORT), handler)

print(f"Starting HTTP server on port {PORT}...")
print(f"✅ Serving {FILENAME} at http://localhost:{PORT}/{FILENAME}")

# Open the browser
url = f"http://localhost:{PORT}/{FILENAME}"
print(f"Opening {url} in the default browser...")
webbrowser.open(url)

print("\n🔥 HTTP server running.")
print("Press Ctrl+C to stop the server when you're done.")

try:
    httpd.serve_forever()
except KeyboardInterrupt:
    print("\nShutting down server...")
    httpd.shutdown()
    print("Server stopped. Goodbye!") 
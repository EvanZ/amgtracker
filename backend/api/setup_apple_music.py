#!/usr/bin/env python3
"""
Apple Music API Setup Script

This script helps you set up the Apple Music API integration by:
1. Testing your existing credentials
2. Generating a developer token
3. Providing detailed instructions on getting a user token
4. Testing the integration

Prerequisites:
- Apple Developer account with Apple Music API access
- Apple Music subscription
- Private key file from Apple Developer account
"""

import os
import sys
import json
import base64
import time
import datetime
import webbrowser
import requests
import jwt
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def check_credentials():
    """Check if all required credentials are available."""
    print("Checking Apple Music API credentials...")
    
    missing_credentials = []
    
    team_id = os.getenv('APPLE_MUSIC_TEAM_ID')
    if not team_id:
        missing_credentials.append('APPLE_MUSIC_TEAM_ID')
    else:
        print(f"✓ APPLE_MUSIC_TEAM_ID: {team_id}")
    
    key_id = os.getenv('APPLE_MUSIC_KEY_ID')
    if not key_id:
        missing_credentials.append('APPLE_MUSIC_KEY_ID')
    else:
        print(f"✓ APPLE_MUSIC_KEY_ID: {key_id}")
    
    private_key_path = os.getenv('APPLE_MUSIC_PRIVATE_KEY')
    if not private_key_path:
        missing_credentials.append('APPLE_MUSIC_PRIVATE_KEY')
    else:
        if os.path.exists(private_key_path):
            print(f"✓ APPLE_MUSIC_PRIVATE_KEY: {private_key_path} (file exists)")
        else:
            print(f"✗ APPLE_MUSIC_PRIVATE_KEY: {private_key_path} (file not found)")
            missing_credentials.append('APPLE_MUSIC_PRIVATE_KEY')
    
    user_token = os.getenv('APPLE_MUSIC_USER_TOKEN')
    if not user_token:
        missing_credentials.append('APPLE_MUSIC_USER_TOKEN')
    else:
        print(f"✓ APPLE_MUSIC_USER_TOKEN: {user_token[:30]}... (token exists)")
    
    return missing_credentials

def generate_developer_token():
    """Generate an Apple Music developer token."""
    print("\n=== Generating Apple Music Developer Token ===")
    
    # Get credentials from environment variables
    team_id = os.getenv('APPLE_MUSIC_TEAM_ID')
    key_id = os.getenv('APPLE_MUSIC_KEY_ID')
    private_key_path = os.getenv('APPLE_MUSIC_PRIVATE_KEY')
    
    # Check if all required credentials are available
    if not all([team_id, key_id, private_key_path]):
        print("Error: Missing required credentials. Please check your .env file.")
        missing = []
        if not team_id:
            missing.append("APPLE_MUSIC_TEAM_ID")
        if not key_id:
            missing.append("APPLE_MUSIC_KEY_ID")
        if not private_key_path:
            missing.append("APPLE_MUSIC_PRIVATE_KEY")
        print(f"Missing: {', '.join(missing)}")
        return None
    
    # Check if private key file exists
    if not os.path.exists(private_key_path):
        print(f"Error: Private key file not found at {private_key_path}")
        print(f"Make sure you've downloaded your private key from the Apple Developer portal")
        print(f"and saved it to the correct location.")
        return None
    
    try:
        # Read the private key
        with open(private_key_path, 'r') as keyfile:
            private_key = keyfile.read()
        
        # Check if the private key content looks valid
        if not private_key.startswith('-----BEGIN PRIVATE KEY-----'):
            print("Warning: The private key file doesn't start with the expected header.")
            print("Make sure you're using the correct .p8 file from Apple.")
        
        # Prepare the token payload
        time_now = datetime.datetime.now()
        expiration_time = time_now + datetime.timedelta(hours=12)
        
        token_payload = {
            'iss': team_id,  # Team ID
            'iat': int(time_now.timestamp()),  # Issued at time
            'exp': int(expiration_time.timestamp()),  # Expiration time (12 hours)
            'sub': 'metal_albums_app',  # Your app bundle ID or any identifier
        }
        
        # Generate the token
        headers = {
            'kid': key_id,  # Key ID
            'alg': 'ES256'  # Algorithm
        }
        
        try:
            token = jwt.encode(
                payload=token_payload,
                key=private_key,
                algorithm='ES256',
                headers=headers
            )
            
            # Test the token by making a simple API request
            print("Testing the developer token with a simple API request...")
            
            headers = {
                'Authorization': f'Bearer {token}'
            }
            
            try:
                response = requests.get(
                    'https://api.music.apple.com/v1/catalog/us/genres',
                    headers=headers
                )
                
                if response.status_code == 200:
                    print("✅ Developer token is valid and working!")
                else:
                    print(f"⚠️ Developer token was generated but API test failed with status code: {response.status_code}")
                    print(f"Response: {response.text}")
                    
            except Exception as e:
                print(f"⚠️ Developer token was generated but API test failed: {e}")
            
            print(f"\nDeveloper token successfully generated!")
            print(f"Token expires: {expiration_time.strftime('%Y-%m-%d %H:%M:%S')}")
            return token
            
        except Exception as e:
            print(f"Error encoding JWT token: {e}")
            print("This might be due to an issue with the private key format or the JWT library.")
            return None
        
    except Exception as e:
        print(f"Error generating developer token: {e}")
        return None

def test_developer_token(developer_token):
    """Test if the developer token works by making a simple API request."""
    print("\nTesting developer token...")
    
    try:
        headers = {
            'Authorization': f'Bearer {developer_token}'
        }
        
        # Try to get catalog information
        response = requests.get(
            'https://api.music.apple.com/v1/catalog/us/genres',
            headers=headers
        )
        
        if response.status_code == 200:
            print("✓ Developer token is valid!")
            return True
        else:
            print(f"✗ Error testing developer token. Status code: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Error testing developer token: {e}")
        return False

def get_user_token_instructions():
    """
    Provide detailed instructions for getting a user token.
    
    In a production app, you would implement proper OAuth flow.
    For development purposes, we'll use a manual approach.
    """
    print("\n=== Getting Apple Music User Token ===")
    print("The user token is needed to access personalized Apple Music content.")
    print("It requires an Apple ID with an Apple Music subscription.")
    
    print("\nYour current user token appears to be invalid. Let's get a new one.")
    print("\nOption 1: Get a token from the Apple Music web player (easiest)")
    print("1. Open Safari and go to https://music.apple.com")
    print("2. Make sure you're logged in with your Apple ID that has an Apple Music subscription")
    print("3. Open Safari's developer tools:")
    print("   - Click Safari in the menu bar")
    print("   - Select Preferences/Settings")
    print("   - Go to the Advanced tab")
    print("   - Check 'Show Develop menu in menu bar'")
    print("   - Close the preferences window")
    print("   - Now click Develop in the menu bar")
    print("   - Select 'Show Web Inspector'")
    print("4. In the Web Inspector, go to the 'Network' tab")
    print("5. In the filter box at the top, type 'api' to filter for API requests")
    print("6. In the Apple Music web player, play a song or interact with a playlist")
    print("7. Look for requests to api.music.apple.com in the Network tab")
    print("8. Click on one of these requests (preferably a POST or GET to a playlist endpoint)")
    print("9. In the Headers tab on the right, scroll down to the 'Request Headers' section")
    print("10. Look for a header called 'Music-User-Token'")
    print("11. Copy the entire value of this header")
    print("\nNote: The Music-User-Token is different from the authorization Bearer token!")
    print("Make sure you're copying the Music-User-Token header value, not the Authorization header.")
    
    print("\nOption 2: Use Apple's MusicKit JS for web (more technical)")
    print("This requires setting up a simple web page and using Apple's MusicKit JS library.")
    print("Would you like me to create a simple HTML page that uses MusicKit JS? (y/n)")
    
    create_html = input("> ")
    
    if create_html.lower() == 'y':
        create_musickit_html_page()
    
    print("\nEnter your Music-User-Token (NOT the Bearer token):")
    user_token = input("> ").strip()
    
    if user_token:
        # Check if the token looks valid (basic check)
        if len(user_token) < 20:
            print("Warning: This token seems too short to be valid.")
            print("Are you sure you want to use this token? (y/n)")
            confirm = input("> ")
            if confirm.lower() != 'y':
                return None
            
        return user_token
    else:
        print("No user token provided.")
        return None

def create_musickit_html_page():
    """Create a simple HTML page to help get a MusicKit user token."""
    developer_token = os.getenv('DEVELOPER_TOKEN')
    if not developer_token:
        # Generate one
        developer_token = generate_developer_token()
    
    html_content = f"""<!DOCTYPE html>
<html>
<head>
    <title>Apple Music Token Generator</title>
    <meta name="apple-music-developer-token" content="{developer_token}">
    <script src="https://js-cdn.music.apple.com/musickit/v1/musickit.js"></script>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Open Sans', 'Helvetica Neue', sans-serif; margin: 20px; line-height: 1.6; }}
        h1 {{ color: #333; }}
        button {{ background-color: #fa2d48; color: white; border: none; padding: 10px 20px; border-radius: 5px; cursor: pointer; font-size: 16px; }}
        button:hover {{ background-color: #e51e3c; }}
        .container {{ max-width: 800px; margin: 0 auto; }}
        .result {{ margin-top: 20px; }}
        .token-display {{ background-color: #f4f4f4; padding: 10px; border-radius: 5px; overflow-wrap: break-word; }}
        .instructions {{ background-color: #f9f9f9; padding: 15px; border-left: 4px solid #fa2d48; margin: 20px 0; }}
        textarea {{ width: 100%; height: 80px; }}
    </style>
    <script>
        document.addEventListener('musickitloaded', function() {{
            // Configure MusicKit
            MusicKit.configure({{
                developerToken: document.querySelector('meta[name="apple-music-developer-token"]').content,
                app: {{
                    name: 'Metal Albums App',
                    build: '1.0.0'
                }}
            }});
            
            // Get the instance
            const music = MusicKit.getInstance();
            
            // Function to get user token
            window.getUserToken = function() {{
                document.getElementById('status').textContent = 'Authorizing...';
                
                music.authorize().then(function() {{
                    const token = music.musicUserToken;
                    document.getElementById('token').value = token;
                    document.getElementById('status').textContent = 'Authorization successful!';
                    document.getElementById('token-display').textContent = token;
                }}).catch(function(error) {{
                    document.getElementById('status').textContent = 'Authorization failed: ' + error;
                }});
            }}
        }});
    </script>
</head>
<body>
    <div class="container">
        <h1>Apple Music Token Generator</h1>
        
        <div class="instructions">
            <h3>Instructions:</h3>
            <p>1. Click the "Authorize Apple Music" button below.</p>
            <p>2. Sign in with your Apple ID when prompted.</p>
            <p>3. Allow access to your Apple Music account.</p>
            <p>4. Your Music User Token will appear below.</p>
            <p>5. Copy this token and paste it back into the terminal.</p>
        </div>
        
        <button onclick="getUserToken()">Authorize Apple Music</button>
        <p id="status">Not authorized yet</p>
        
        <div class="result">
            <h3>Your Music User Token:</h3>
            <div class="token-display" id="token-display">Token will appear here after authorization</div>
            <textarea id="token" placeholder="Token will appear here" readonly></textarea>
        </div>
    </div>
</body>
</html>
"""
    
    with open('musickit_token.html', 'w') as f:
        f.write(html_content)
    
    print(f"Created musickit_token.html in {os.getcwd()}")
    print("Open this file in your browser to authorize Apple Music and get your token.")
    
    # Try to open the file in the default browser
    try:
        webbrowser.open('file://' + os.path.abspath('musickit_token.html'))
    except:
        print("Please open the file manually in your browser.")

def save_user_token(user_token):
    """Save the user token to the .env file."""
    try:
        # Read the current .env file
        with open('.env', 'r') as f:
            env_contents = f.readlines()
        
        # Check if APPLE_MUSIC_USER_TOKEN already exists
        user_token_exists = False
        for i, line in enumerate(env_contents):
            if line.startswith('APPLE_MUSIC_USER_TOKEN='):
                # Replace the line
                env_contents[i] = f'APPLE_MUSIC_USER_TOKEN={user_token}\n'
                user_token_exists = True
                break
        
        # If not found, add it
        if not user_token_exists:
            env_contents.append(f'\nAPPLE_MUSIC_USER_TOKEN={user_token}\n')
        
        # Write back to the .env file
        with open('.env', 'w') as f:
            f.writelines(env_contents)
            
        print("✓ User token successfully saved to .env file!")
        return True
    
    except Exception as e:
        print(f"✗ Error saving user token to .env file: {e}")
        return False

def test_user_token(developer_token, user_token):
    """Test if the user token works by making a simple API request."""
    print("\nTesting user token with developer token...")
    
    try:
        headers = {
            'Authorization': f'Bearer {developer_token}',
            'Music-User-Token': user_token
        }
        
        # Try to get user's recommendations
        response = requests.get(
            'https://api.music.apple.com/v1/me/recommendations',
            headers=headers
        )
        
        if response.status_code == 200:
            print("✓ Success! User token is valid.")
            return True
        elif response.status_code == 401 or response.status_code == 403:
            print(f"✗ Authentication error. Status code: {response.status_code}")
            print(f"Response: {response.text}")
            print("\nThis could be due to:")
            print("1. The user token is invalid or expired")
            print("2. The user doesn't have an Apple Music subscription")
            print("3. The developer token and user token are not compatible")
            return False
        else:
            print(f"✗ Error testing user token. Status code: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Error testing user token: {e}")
        return False

def verify_setup_with_album_search():
    """Test the full setup by searching for an album."""
    print("\n=== Testing Full Setup with Album Search ===")
    
    developer_token = generate_developer_token()
    if not developer_token:
        return False
    
    user_token = os.getenv('APPLE_MUSIC_USER_TOKEN')
    if not user_token:
        print("No user token found in .env file.")
        return False
    
    try:
        headers = {
            'Authorization': f'Bearer {developer_token}',
            'Music-User-Token': user_token
        }
        
        # Try to search for a metal album
        search_term = "Metallica Master of Puppets"
        response = requests.get(
            f'https://api.music.apple.com/v1/catalog/us/search?term={search_term.replace(" ", "+")}&types=albums&limit=5',
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            if 'results' in data and 'albums' in data['results'] and 'data' in data['results']['albums']:
                albums = data['results']['albums']['data']
                print(f"✓ Successfully found {len(albums)} albums matching '{search_term}':")
                for album in albums:
                    attrs = album['attributes']
                    print(f"  - {attrs['artistName']} - {attrs['name']} ({attrs['genreNames'][0]})")
                return True
            else:
                print(f"✓ Search returned no results for '{search_term}'")
                return True
        else:
            print(f"✗ Error searching for albums. Status code: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Error searching for albums: {e}")
        return False

def main():
    """Main function to set up Apple Music API integration."""
    print("====================================")
    print("Apple Music API Setup")
    print("====================================")
    
    # Check existing credentials
    missing_credentials = check_credentials()
    
    # Generate developer token if needed
    developer_token = None
    if 'APPLE_MUSIC_TEAM_ID' not in missing_credentials and \
       'APPLE_MUSIC_KEY_ID' not in missing_credentials and \
       'APPLE_MUSIC_PRIVATE_KEY' not in missing_credentials:
        developer_token = generate_developer_token()
    else:
        print("\nMissing required credentials for developer token.")
        print("Please add the following to your .env file:")
        print("APPLE_MUSIC_TEAM_ID = Your Apple Developer Team ID")
        print("APPLE_MUSIC_KEY_ID = Your MusicKit Key ID")
        print("APPLE_MUSIC_PRIVATE_KEY = Path to your private key file (.p8)")
        print("\nYou can find these in the Apple Developer portal:")
        print("1. Go to https://developer.apple.com/account/")
        print("2. For Team ID: Go to Membership > Team ID")
        print("3. For Key ID and Private Key: Go to Certificates, IDs & Profiles > Keys")
        print("   Create a new key with MusicKit enabled if you don't have one.")
        print("   Download the key and save it to a secure location.")
        print("\nAfter adding these to your .env file, run this script again.")
        return
    
    # Get user token if needed
    need_user_token = False
    if 'APPLE_MUSIC_USER_TOKEN' in missing_credentials:
        need_user_token = True
    else:
        # Even if we have a token, let's check if it's valid
        print("\nChecking if existing user token is valid...")
        headers = {
            'Authorization': f'Bearer {developer_token}',
            'Music-User-Token': os.getenv('APPLE_MUSIC_USER_TOKEN')
        }
        
        try:
            response = requests.get(
                'https://api.music.apple.com/v1/me/library/recently-added',
                headers=headers
            )
            
            if response.status_code == 200:
                print("✅ Existing user token is valid!")
                need_user_token = False
            else:
                print("❌ Existing user token is invalid. Let's get a new one.")
                need_user_token = True
                
        except Exception as e:
            print(f"Error testing user token: {e}")
            need_user_token = True
    
    if need_user_token and developer_token:
        user_token = get_user_token_instructions()
        if user_token:
            save_user_token(user_token)
            os.environ['APPLE_MUSIC_USER_TOKEN'] = user_token  # Update env var in current process
            
            # Test the new user token
            print("\nTesting the new user token...")
            headers = {
                'Authorization': f'Bearer {developer_token}',
                'Music-User-Token': user_token
            }
            
            try:
                response = requests.get(
                    'https://api.music.apple.com/v1/me/library/recently-added',
                    headers=headers
                )
                
                if response.status_code == 200:
                    print("✅ New user token is valid!")
                else:
                    print(f"❌ New user token test failed with status code: {response.status_code}")
                    print(f"Response: {response.text}")
                    print("\nPlease make sure:")
                    print("1. You have an active Apple Music subscription")
                    print("2. You're using the correct token (Music-User-Token, not Authorization)")
                    print("3. The Apple ID used for the token has access to Apple Music")
            except Exception as e:
                print(f"Error testing new user token: {e}")
    
    # Test full setup with album search
    if developer_token and os.getenv('APPLE_MUSIC_USER_TOKEN'):
        verify_setup_with_album_search()
    
    print("\n====================================")
    print("Setup Complete!")
    print("====================================")
    if developer_token and (not need_user_token or (need_user_token and os.getenv('APPLE_MUSIC_USER_TOKEN'))):
        print("✅ Apple Music API is now set up and ready to use!")
        print("You can now use the update_albums_with_apple_music.py script to")
        print("add Apple Music links to your albums in the database.")
    else:
        print("⚠️ Apple Music API setup is incomplete.")
        print("Please run this script again to complete the setup.")
    
    print("\nYou may need to restart your application for the changes to take effect.")

if __name__ == "__main__":
    main() 
#!/usr/bin/env python3
"""
Script to generate an Apple Music user token.

This script will:
1. Create a developer token using your Apple Music credentials
2. Provide instructions on how to get a user token
3. Save the user token to your .env file

Documentation: https://developer.apple.com/documentation/applemusicapi/getting_keys_and_creating_tokens
"""

import os
import sys
import json
import base64
import time
import datetime
import requests
import jwt
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def generate_developer_token():
    """Generate an Apple Music developer token."""
    print("Generating Apple Music developer token...")
    
    # Get credentials from environment variables
    team_id = os.getenv('APPLE_MUSIC_TEAM_ID')
    key_id = os.getenv('APPLE_MUSIC_KEY_ID')
    private_key_path = os.getenv('APPLE_MUSIC_PRIVATE_KEY')
    
    # Check if all required credentials are available
    if not team_id:
        print("Error: APPLE_MUSIC_TEAM_ID not found in .env file")
        return None
        
    if not key_id:
        print("Error: APPLE_MUSIC_KEY_ID not found in .env file")
        return None
        
    if not private_key_path:
        print("Error: APPLE_MUSIC_PRIVATE_KEY not found in .env file")
        return None
    
    # Check if private key file exists
    if not os.path.exists(private_key_path):
        print(f"Error: Private key file not found at {private_key_path}")
        return None
    
    try:
        # Read the private key
        with open(private_key_path, 'r') as keyfile:
            private_key = keyfile.read()
        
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
        
        token = jwt.encode(
            payload=token_payload,
            key=private_key,
            algorithm='ES256',
            headers=headers
        )
        
        print("Developer token successfully generated!")
        return token
        
    except Exception as e:
        print(f"Error generating developer token: {e}")
        return None

def get_user_token_instructions(developer_token):
    """
    Provide instructions for getting a user token.
    
    In a production app, you would implement proper OAuth flow.
    For development purposes, we'll use a simpler approach.
    """
    print("\n===== Apple Music User Token Instructions =====")
    print("To get a user token, you need to:")
    print("1. Go to the Apple Music API website: https://developer.apple.com/documentation/applemusicapi")
    print("2. Follow these steps to simulate the authorization flow:")
    
    # Create an authorization URL (this is simplified)
    auth_endpoint = "https://authorize.apple.com/music"
    redirect_uri = "https://example.com/callback"
    
    print("\nIn a real app, you would direct users to an authorization URL.")
    print("For development, you can use the Apple Music web player to get a user token.")
    
    print("\nOpen Safari and go to https://music.apple.com")
    print("Log in with your Apple ID that has an Apple Music subscription")
    print("Open the browser's developer tools (Command+Option+I)")
    print("Go to the 'Network' tab")
    print("Filter for 'api'")
    print("Refresh the page")
    print("Look for requests to api.music.apple.com")
    print("Find the 'Authorization' header in one of these requests")
    print("It should start with 'Bearer eyJhb...'")
    print("Copy the entire token (without 'Bearer ')")
    
    print("\nThis token is your user token. It's valid for several months typically.")
    
    user_token = input("\nPaste your user token here: ").strip()
    
    if user_token:
        if user_token.startswith("Bearer "):
            user_token = user_token[7:]  # Remove "Bearer " prefix
            
        return user_token
    else:
        print("No user token provided.")
        return None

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
            
        print("User token successfully saved to .env file!")
        return True
    
    except Exception as e:
        print(f"Error saving user token to .env file: {e}")
        return False

def test_user_token(developer_token, user_token):
    """Test if the user token works by making a simple API request."""
    print("\nTesting user token...")
    
    try:
        headers = {
            'Authorization': f'Bearer {developer_token}',
            'Music-User-Token': user_token
        }
        
        # Try to get the user's storefront
        response = requests.get(
            'https://api.music.apple.com/v1/me/storefront',
            headers=headers
        )
        
        if response.status_code == 200:
            data = response.json()
            storefront = data['data'][0]['id']
            print(f"Success! User token is valid. Your storefront is: {storefront}")
            return True
        else:
            print(f"Error testing user token. Status code: {response.status_code}")
            print(f"Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"Error testing user token: {e}")
        return False

def main():
    """Main function to get and save Apple Music user token."""
    print("Apple Music Token Generator")
    print("==========================")
    
    # Generate developer token
    developer_token = generate_developer_token()
    if not developer_token:
        print("Failed to generate developer token. Please check your credentials.")
        return
    
    # Get user token
    user_token = get_user_token_instructions(developer_token)
    if not user_token:
        return
    
    # Save user token
    if save_user_token(user_token):
        # Test user token
        test_user_token(developer_token, user_token)
    
    print("\nDone! You can now use the Apple Music API in your app.")
    print("You may need to restart your application for the changes to take effect.")

if __name__ == "__main__":
    main() 
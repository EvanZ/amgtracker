import os
import sys
import json
import logging
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.DEBUG,  # Use DEBUG level to see token snippets and headers
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("test_script")

# Ensure the backend directory is in the path
# Assumes the script is run from the workspace root
project_root = os.path.dirname(os.path.abspath(__file__))
backend_path = os.path.join(project_root, 'backend', 'api')
if backend_path not in sys.path:
    sys.path.insert(0, backend_path)
    logger.info(f"Added {backend_path} to sys.path")

# Load environment variables from .env file
dotenv_path = os.path.join(project_root, '.env')
if os.path.exists(dotenv_path):
    load_dotenv(dotenv_path=dotenv_path)
    logger.info("Loaded environment variables from .env")
else:
    logger.warning(".env file not found, script may fail if tokens aren't set environment")

try:
    # Import the client *after* modifying sys.path and loading .env
    from apple_music import AppleMusicClient
except ImportError as e:
    logger.error(f"Failed to import AppleMusicClient: {e}")
    logger.error("Ensure backend/api is in the Python path and apple_music.py exists.")
    sys.exit(1)
except Exception as e:
    logger.error(f"An unexpected error occurred during import: {e}")
    sys.exit(1)

def main():
    logger.info("Initializing AppleMusicClient...")
    
    # Log environment variables first (just snippets to avoid exposing full values)
    team_id = os.getenv('APPLE_MUSIC_TEAM_ID')
    key_id = os.getenv('APPLE_MUSIC_KEY_ID')  
    private_key_path = os.getenv('APPLE_MUSIC_PRIVATE_KEY')
    user_token = os.getenv('APPLE_MUSIC_USER_TOKEN')
    
    logger.info("Environment variables:")
    logger.info(f"- TEAM_ID: {team_id[:5]}..." if team_id else "- TEAM_ID: Not found")
    logger.info(f"- KEY_ID: {key_id[:5]}..." if key_id else "- KEY_ID: Not found")
    logger.info(f"- PRIVATE_KEY_PATH: {private_key_path}")
    logger.info(f"- PRIVATE_KEY_EXISTS: {os.path.exists(private_key_path) if private_key_path else False}")
    logger.info(f"- USER_TOKEN_LENGTH: {len(user_token) if user_token else 0}")
    
    try:
        client = AppleMusicClient()
    except Exception as e:
        logger.error(f"Failed to initialize AppleMusicClient: {e}")
        print(json.dumps({"error": "Initialization failed", "detail": str(e)}, indent=2))
        sys.exit(1)

    # Check if the client thinks it's configured
    if not client.is_configured():
        logger.error("AppleMusicClient is not configured. Check .env variables and logs.")
        print(json.dumps({"error": "Client not configured"}, indent=2))
        # Don't exit immediately, still try the test connection
        # sys.exit(1)

    # Optional: Run test_connection for more detailed initial check
    logger.info("Testing connection...")
    try:
        success, message = client.test_connection()
        logger.info(f"Connection Test Result: Success={success}, Message='{message}'")
        if not success:
             logger.warning("Connection test reported failure.")
             # Continue to attempt playlist fetch anyway for specific error
    except Exception as e:
        logger.error(f"Error during test_connection: {e}")


    logger.info("Attempting to fetch user playlists...")
    try:
        playlists = client.get_user_playlists()
        logger.info("Successfully fetched playlists.")
        # Print playlists as JSON to stdout
        print(json.dumps(playlists, indent=2))
    except Exception as e:
        # Catch potential HTTPException from get_user_playlists or other errors
        error_detail = str(e)
        status_code = 500 # Default
        if hasattr(e, 'status_code'):
            status_code = e.status_code
        if hasattr(e, 'detail'): # Handle HTTPException detail
             error_detail = e.detail

        logger.error(f"Failed to fetch playlists: {error_detail} (Status: {status_code})")
        # Print error as JSON to stdout
        print(json.dumps({"error": "Failed to fetch playlists", "status_code": status_code, "detail": error_detail}, indent=2))
        sys.exit(1)

if __name__ == "__main__":
    main() 
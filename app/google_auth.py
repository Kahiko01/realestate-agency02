from authlib.integrations.starlette_client import OAuth
from starlette.config import Config
from starlette.requests import Request
from fastapi import HTTPException
import os
from dotenv import load_dotenv

load_dotenv()

# OAuth configuration
config = Config(environ=os.environ)
oauth = OAuth(config)

# Configure Google OAuth
oauth.register(
    name='google',
    client_id=os.getenv('GOOGLE_CLIENT_ID'),
    client_secret=os.getenv('GOOGLE_CLIENT_SECRET'),
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={
        'scope': 'openid email profile',
        'redirect_uri': os.getenv('SITE_URL', 'http://localhost:8000') + '/auth/google/callback'
    }
)

async def get_google_user_info(request: Request) -> dict:
    """Get user info from Google after successful authentication"""
    try:
        token = await oauth.google.authorize_access_token(request)
        user_info = await oauth.google.parse_id_token(request, token)
        return {
            'email': user_info.get('email'),
            'name': user_info.get('name'),
            'picture': user_info.get('picture'),
            'google_id': user_info.get('sub'),
            'verified': user_info.get('email_verified', False)
        }
    except Exception as e:
        print(f"Google auth error: {e}")
        raise HTTPException(status_code=400, detail="Google authentication failed")

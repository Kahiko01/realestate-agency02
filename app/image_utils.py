import os
import shutil
from pathlib import Path
from PIL import Image
import uuid
import re
from fastapi import UploadFile
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define upload directories
BASE_DIR = Path(__file__).parent.parent  # Go up to app directory
UPLOAD_DIR = BASE_DIR / "static" / "uploads"
PROPERTY_IMAGES_DIR = UPLOAD_DIR / "properties"
THUMBNAIL_DIR = UPLOAD_DIR / "thumbnails"

# Create directories if they don't exist
UPLOAD_DIR.mkdir(exist_ok=True, parents=True)
PROPERTY_IMAGES_DIR.mkdir(exist_ok=True, parents=True)
THUMBNAIL_DIR.mkdir(exist_ok=True, parents=True)

ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
THUMBNAIL_SIZE = (300, 200)

def sanitize_filename(filename: str) -> str:
    """Remove special characters and spaces from filename"""
    # Split name and extension
    name, ext = os.path.splitext(filename)
    # Remove special characters and replace spaces with underscores
    name = re.sub(r'[^\w\s-]', '', name)
    name = re.sub(r'[-\s]+', '_', name)
    return f"{name}{ext}"

async def save_upload_image(file: UploadFile) -> dict:
    """
    Save uploaded image and create thumbnail
    Returns: dict with original_url and thumbnail_url
    """
    try:
        # Validate file extension
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            return {
                'success': False,
                'error': f'File type not allowed. Allowed: {", ".join(ALLOWED_EXTENSIONS)}'
            }
        
        # Sanitize filename
        safe_filename = sanitize_filename(file.filename)
        
        # Generate unique ID to prevent overwrites
        unique_id = str(uuid.uuid4())[:8]
        safe_filename = f"{unique_id}_{safe_filename}"
        
        # Save original image
        original_path = PROPERTY_IMAGES_DIR / safe_filename
        content = await file.read()
        
        # Check file size
        if len(content) > MAX_FILE_SIZE:
            return {
                'success': False,
                'error': f'File too large. Max size: {MAX_FILE_SIZE//1024//1024}MB'
            }
        
        # Save original
        with open(original_path, 'wb') as f:
            f.write(content)
        
        # Create thumbnail
        thumbnail_filename = f"thumb_{safe_filename}"
        thumbnail_path = THUMBNAIL_DIR / thumbnail_filename
        
        try:
            img = Image.open(original_path)
            img.thumbnail(THUMBNAIL_SIZE, Image.Resampling.LANCZOS)
            
            # Convert RGBA to RGB if necessary
            if img.mode in ('RGBA', 'LA'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                background.paste(img, mask=img.split()[-1])
                img = background
            
            img.save(thumbnail_path, optimize=True, quality=85)
        except Exception as e:
            logger.error(f"Thumbnail creation failed: {e}")
            # Copy original as thumbnail if creation fails
            shutil.copy2(original_path, thumbnail_path)
        
        # Return URLs (URL-encode the filename)
        from urllib.parse import quote
        encoded_filename = quote(safe_filename)
        
        return {
            'success': True,
            'original_url': f'/static/uploads/properties/{encoded_filename}',
            'thumbnail_url': f'/static/uploads/thumbnails/thumb_{encoded_filename}',
            'filename': safe_filename
        }
        
    except Exception as e:
        logger.error(f"Image upload failed: {e}")
        return {'success': False, 'error': str(e)}

def delete_property_image(filename: str):
    """Delete property image and thumbnail"""
    try:
        # Delete original
        original_path = PROPERTY_IMAGES_DIR / filename
        if original_path.exists():
            original_path.unlink()
        
        # Delete thumbnail
        thumbnail_path = THUMBNAIL_DIR / f"thumb_{filename}"
        if thumbnail_path.exists():
            thumbnail_path.unlink()
        
        return True
    except Exception as e:
        logger.error(f"Failed to delete image: {e}")
        return False

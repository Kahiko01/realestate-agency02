import hashlib
import os
import base64
from passlib.context import CryptContext
from passlib.hash import bcrypt

# Option 1: Using passlib (recommended)
pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
    bcrypt__rounds=12  # Cost factor
)

def hash_password(password: str) -> str:
    """Hash a password using bcrypt"""
    try:
        return pwd_context.hash(password)
    except Exception as e:
        print(f"Error hashing password with passlib: {e}")
        # Fallback to manual bcrypt
        return hash_password_fallback(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash"""
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        print(f"Error verifying password with passlib: {e}")
        return False

# Option 2: Manual bcrypt (fallback)
def hash_password_fallback(password: str) -> str:
    """Fallback manual bcrypt hashing"""
    import bcrypt as bcrypt_lib
    salt = bcrypt_lib.gensalt(rounds=12)
    hashed = bcrypt_lib.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password_fallback(plain_password: str, hashed_password: str) -> bool:
    """Fallback manual bcrypt verification"""
    import bcrypt as bcrypt_lib
    try:
        return bcrypt_lib.checkpw(
            plain_password.encode('utf-8'), 
            hashed_password.encode('utf-8')
        )
    except Exception as e:
        print(f"Fallback verification error: {e}")
        return False

# Option 3: Simple SHA256 (for development only - NOT for production)
def hash_password_simple(password: str) -> str:
    """Simple SHA256 hashing - ONLY FOR DEVELOPMENT"""
    salt = os.urandom(32)
    key = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt,
        100000
    )
    return base64.b64encode(salt + key).decode('utf-8')

def verify_password_simple(plain_password: str, hashed: str) -> bool:
    """Simple SHA256 verification - ONLY FOR DEVELOPMENT"""
    try:
        data = base64.b64decode(hashed.encode('utf-8'))
        salt = data[:32]
        key = data[32:]
        new_key = hashlib.pbkdf2_hmac(
            'sha256',
            plain_password.encode('utf-8'),
            salt,
            100000
        )
        return key == new_key
    except:
        return False

# Test function
def test_password_hashing():
    """Test all hashing methods"""
    test_password = "Test@123"
    
    print("Testing password hashing methods:")
    print("-" * 40)
    
    # Test passlib
    try:
        hashed = hash_password(test_password)
        verified = verify_password(test_password, hashed)
        print(f"✅ passlib: {verified}")
    except Exception as e:
        print(f"❌ passlib: {e}")
    
    # Test fallback
    try:
        hashed = hash_password_fallback(test_password)
        verified = verify_password_fallback(test_password, hashed)
        print(f"✅ fallback bcrypt: {verified}")
    except Exception as e:
        print(f"❌ fallback: {e}")
    
    # Test simple (development only)
    hashed = hash_password_simple(test_password)
    verified = verify_password_simple(test_password, hashed)
    print(f"✅ simple SHA256: {verified}")

if __name__ == "__main__":
    test_password_hashing()

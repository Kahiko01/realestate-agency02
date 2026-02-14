import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, User
from app.password_utils import hash_password, verify_password
import getpass

def migrate_passwords():
    """Migrate existing users to new password hashing"""
    db = SessionLocal()
    
    print("🔐 Password Migration Tool")
    print("=" * 50)
    
    # Get all users
    users = db.query(User).all()
    
    if not users:
        print("No users found in database")
        return
    
    print(f"Found {len(users)} users")
    
    for user in users:
        print(f"\nUser: {user.username}")
        print(f"Current hash: {user.hashed_password[:50]}...")
        
        # Test if current hash works with bcrypt
        try:
            import bcrypt
            is_bcrypt = user.hashed_password.startswith('$') or user.hashed_password.startswith('$')
            print(f"Is bcrypt hash: {is_bcrypt}")
            
            if not is_bcrypt:
                print("⚠️  User has old hash format - needs migration")
                
                # Ask for password
                print("You'll need to reset this user's password")
                new_password = getpass.getpass(f"New password for {user.username}: ")
                
                if new_password:
                    user.hashed_password = hash_password(new_password)
                    print(f"✅ Password updated for {user.username}")
            else:
                print("✅ User already has bcrypt hash")
                
        except Exception as e:
            print(f"Error checking user {user.username}: {e}")
    
    # Commit changes
    db.commit()
    print("\n✅ Migration complete!")
    
    # Create test admin if none exists
    admin = db.query(User).filter(User.is_admin == True).first()
    if not admin:
        print("\nNo admin user found. Creating admin...")
        admin_user = User(
            username="admin",
            email="admin@dreamhomes.co.ke",
            full_name="Administrator",
            hashed_password=hash_password("Admin123!"),
            is_active=True,
            is_admin=True
        )
        db.add(admin_user)
        db.commit()
        print("✅ Admin user created: username='admin', password='Admin123!'")
    
    db.close()

def create_test_user():
    """Create a test user with proper hashing"""
    db = SessionLocal()
    
    # Check if test user exists
    test_user = db.query(User).filter(User.username == "testuser").first()
    
    if test_user:
        print("Test user already exists")
        # Update password
        test_user.hashed_password = hash_password("password123")
        print("✅ Test user password updated")
    else:
        # Create new test user
        test_user = User(
            username="testuser",
            email="test@example.com",
            full_name="Test User",
            hashed_password=hash_password("password123"),
            is_active=True,
            is_admin=False
        )
        db.add(test_user)
        print("✅ Test user created")
    
    db.commit()
    db.close()
    
    print("\nTest credentials:")
    print("  Username: testuser")
    print("  Password: password123")

if __name__ == "__main__":
    print("1. Migrate all users")
    print("2. Create test user only")
    
    choice = input("Choose option (1 or 2): ")
    
    if choice == "1":
        migrate_passwords()
    elif choice == "2":
        create_test_user()
    else:
        print("Invalid choice")

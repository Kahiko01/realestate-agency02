import sqlite3
from app.password_utils import hash_password, verify_password

def fix_admin():
    conn = sqlite3.connect('dreamhomes.db')
    cursor = conn.cursor()
    
    # Check all users
    cursor.execute('SELECT id, username, is_admin, hashed_password FROM users')
    users = cursor.fetchall()
    
    print("Current users in database:")
    for user in users:
        print(f"ID: {user[0]}, Username: {user[1]}, Admin: {user[2]}")
        print(f"Hash: {user[3][:50]}...")
        print("-" * 50)
    
    # Check if admin exists
    cursor.execute("SELECT id FROM users WHERE username = 'admin'")
    admin = cursor.fetchone()
    
    if admin:
        print("\n✅ Admin user exists")
        # Update admin password
        new_hash = hash_password('Admin123!')
        cursor.execute("UPDATE users SET hashed_password = ?, is_admin = 1 WHERE username = 'admin'", 
                      (new_hash,))
        print("✅ Updated admin password")
    else:
        print("\n❌ Admin user not found, creating...")
        # Create admin
        new_hash = hash_password('Admin123!')
        cursor.execute("""
            INSERT INTO users 
            (username, email, full_name, hashed_password, is_active, is_admin) 
            VALUES (?, ?, ?, ?, ?, ?)
        """, ('admin', 'admin@dreamhomes.co.ke', 'Administrator', new_hash, 1, 1))
        print("✅ Admin user created")
    
    # Verify the password works
    cursor.execute("SELECT hashed_password FROM users WHERE username = 'admin'")
    stored_hash = cursor.fetchone()[0]
    
    if verify_password('Admin123!', stored_hash):
        print("\n✅ Password verification successful!")
        print("   You can login with:")
        print("   Username: admin")
        print("   Password: Admin123!")
    else:
        print("\n❌ Password verification failed!")
        print("   Please check the hashing function")
    
    conn.commit()
    conn.close()

if __name__ == "__main__":
    fix_admin()

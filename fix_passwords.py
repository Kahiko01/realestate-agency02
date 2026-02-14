import sqlite3
from app.password_utils import hash_password

def fix_passwords():
    # Connect to database
    conn = sqlite3.connect('dreamhomes.db')
    cursor = conn.cursor()
    
    # Check users
    cursor.execute('SELECT id, username, hashed_password FROM users')
    users = cursor.fetchall()
    
    print('Current users in database:')
    for user in users:
        print(f'ID: {user[0]}, Username: {user[1]}, Hash: {user[2][:30]}...')
    
    # Update testuser password to 'pass123'
    cursor.execute("UPDATE users SET hashed_password = ? WHERE username = 'testuser'", 
                  (hash_password('pass123'),))
    print('\n✅ Updated testuser password to: pass123')
    
    # Check if admin exists
    cursor.execute("SELECT id FROM users WHERE username = 'admin'")
    admin = cursor.fetchone()
    
    if admin:
        # Update existing admin
        cursor.execute("UPDATE users SET hashed_password = ?, is_admin = 1 WHERE username = 'admin'", 
                      (hash_password('Admin123!'),))
        print('✅ Updated admin password to: Admin123!')
    else:
        # Create new admin
        cursor.execute("""
            INSERT INTO users 
            (username, email, full_name, hashed_password, is_active, is_admin) 
            VALUES (?, ?, ?, ?, ?, ?)
        """, ('admin', 'admin@dreamhomes.co.ke', 'Administrator', 
              hash_password('Admin123!'), 1, 1))
        print('✅ Created admin user with password: Admin123!')
    
    # Commit changes
    conn.commit()
    
    # Verify the updates
    cursor.execute('SELECT username, is_admin FROM users')
    all_users = cursor.fetchall()
    print('\n📋 Updated users:')
    for user in all_users:
        admin_status = "👑 Admin" if user[1] else "👤 User"
        print(f'  {admin_status}: {user[0]}')
    
    conn.close()
    
    print('\n' + '='*50)
    print('✅ Passwords fixed! You can now login with:')
    print('='*50)
    print('  Test User: username="testuser", password="pass123"')
    print('  Admin: username="admin", password="Admin123!"')
    print('='*50)

if __name__ == "__main__":
    fix_passwords()

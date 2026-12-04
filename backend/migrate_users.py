import uuid
import sqlite3
from app.core import security

def migrate():
    # connect to db
    conn = sqlite3.connect("test.db")
    cursor = conn.cursor()

    # Create users table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id VARCHAR(32) NOT NULL, 
        username VARCHAR(255) NOT NULL, 
        hashed_password VARCHAR(255) NOT NULL, 
        created_at DATETIME NOT NULL, 
        PRIMARY KEY (id), 
        UNIQUE (username)
    )
    """)

    # Create dummy user if not exists
    user_id = str(uuid.uuid4()).replace("-", "")
    cursor.execute("SELECT id FROM users WHERE username = 'admin'")
    row = cursor.fetchone()
    if row:
        user_id = row[0]
    else:
        hashed = security.get_password_hash("admin")
        cursor.execute(
            "INSERT INTO users (id, username, hashed_password, created_at) VALUES (?, ?, ?, datetime('now'))",
            (user_id, "admin", hashed)
        )

    # Check if projects table has user_id
    cursor.execute("PRAGMA table_info(projects)")
    columns = [info[1] for info in cursor.fetchall()]
    if "user_id" not in columns:
        print("Adding user_id to projects")
        cursor.execute("ALTER TABLE projects ADD COLUMN user_id VARCHAR(32)")
        cursor.execute("UPDATE projects SET user_id = ?", (user_id,))
    
    conn.commit()
    conn.close()
    print("Migration successful")

if __name__ == "__main__":
    migrate()

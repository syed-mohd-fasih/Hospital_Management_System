# db_init.py
import sqlite3
import hashlib
from datetime import datetime

DB_FILE = "is_project.db"

def hash_password(plain):
    return hashlib.sha256(plain.encode()).hexdigest()

def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

# -------------------------
# User's Table
# -------------------------
    c.execute('''
    CREATE TABLE IF NOT EXISTS users (
        user_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL
    )
    ''')

# -------------------------
# PATIENT's Table
# -------------------------
    c.execute('''
    CREATE TABLE IF NOT EXISTS patients (
        patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,               -- will store Fernet ciphertext
        contact TEXT,            -- will store Fernet ciphertext
        diagnosis TEXT,          -- will store Fernet ciphertext (doctors may be allowed to see this)
        anonymized_name TEXT,    -- masked/pseudonym (ANON_####)
        anonymized_contact TEXT, -- masked contact (XXX-XXX-####)
        date_added TEXT
    )
    ''')

# -------------------------
# Log's Table
# -------------------------
    c.execute('''
    CREATE TABLE IF NOT EXISTS logs (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        role TEXT,
        action TEXT,
        timestamp TEXT,
        details TEXT,
        FOREIGN KEY(user_id) REFERENCES users(user_id)
    )
    ''')

    # Insert sample users if not exist
    users = [
        ("admin", "admin123", "admin"),
        ("Dr.Bob", "doc123", "doctor"),
        ("Alice_recep", "rec123", "receptionist"),
    ]

    for username, pwd, role in users:
        pwd_hash = hash_password(pwd)
        try:
            c.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)", (username, pwd_hash, role))
        except sqlite3.IntegrityError:
            
            pass

    conn.commit()
    conn.close()
    print(f"Database initialized and saved to {DB_FILE}")

if __name__ == "__main__":
    init_db()

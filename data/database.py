import sqlite3
import hashlib

def init_db(db_path):
    """SQLite database aur table create karta hai."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_name TEXT,
            file_hash TEXT UNIQUE,
            cnic TEXT,
            bike_no TEXT,
            amount TEXT,
            token TEXT,
            status TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

def get_file_hash(file_path):
    """MD5 hash check for duplicate images."""
    hasher = hashlib.md5()
    with open(file_path, 'rb') as f:
        hasher.update(f.read())
    return hasher.hexdigest()

def is_duplicate(db_path, file_hash):
    """Checks if image was already processed."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM records WHERE file_hash = ?", (file_hash,))
    exists = cursor.fetchone() is not None
    conn.close()
    return exists

def save_record(db_path, file_name, file_hash, data):
    """Saves extracted record to SQLite database."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO records (file_name, file_hash, cnic, bike_no, amount, token, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (file_name, file_hash, data['cnic'], data['bike_no'], data['amount'], data['token'], data['status']))
    conn.commit()
    conn.close()

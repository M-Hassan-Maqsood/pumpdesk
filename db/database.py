# db/database.py
import sqlite3
import re
from config import DB_PATH

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS subsidy_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_name TEXT,
            cnic TEXT,
            bike_no TEXT,
            amount TEXT,
            token TEXT,
            status TEXT,
            processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # Fast Indexing for instant file lookup across thousands of records
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_file_name ON subsidy_records(file_name)')
    conn.commit()
    conn.close()

def get_processed_filenames():
    """Data base se pehle se processed tamam filenames ki list (Set) laata hai"""
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT file_name FROM subsidy_records')
    rows = cursor.fetchall()
    conn.close()
    return {row[0] for row in rows}

def save_record(file_name, data):
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO subsidy_records (file_name, cnic, bike_no, amount, token, status)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (file_name, data['cnic'], data['bike_no'], data['amount'], data['token'], data['status']))
    conn.commit()
    conn.close()

def save_records_batch(records):
    """Saves records along with extracted/file timestamps into SQLite Database"""
    if not records:
        return
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.executemany('''
        INSERT INTO subsidy_records (file_name, cnic, bike_no, amount, token, status, processed_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', records)
    conn.commit()
    conn.close()

def normalize_date_input(date_str):
    """Converts un-hyphenated 8-digit date string (e.g., '20261015') to '2026-10-15'"""
    cleaned = date_str.strip()
    if re.match(r'^\d{8}$', cleaned):
        return f"{cleaned[:4]}-{cleaned[4:6]}-{cleaned[6:]}"
    return cleaned

def fetch_all_records(search_query="", start_date="", end_date=""):
    """
    Fetch records with hyphen/space invariant search query and date range filtering.
    """
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    conditions = []
    params = []

    # Search Query Condition
    raw_q = search_query.strip()
    if raw_q:
        clean_q = re.sub(r'[\s-]', '', raw_q)
        raw_pattern = f"%{raw_q}%"
        clean_pattern = f"%{clean_q}%"
        
        search_sql = '''(
            REPLACE(REPLACE(cnic, '-', ''), ' ', '') LIKE ? 
            OR REPLACE(REPLACE(bike_no, '-', ''), ' ', '') LIKE ? 
            OR REPLACE(REPLACE(token, '-', ''), ' ', '') LIKE ? 
            OR REPLACE(REPLACE(processed_at, '-', ''), ' ', '') LIKE ?
            OR file_name LIKE ?
            OR cnic LIKE ?
            OR bike_no LIKE ?
            OR token LIKE ?
            OR processed_at LIKE ?
        )'''
        conditions.append(search_sql)
        params.extend([clean_pattern, clean_pattern, clean_pattern, clean_pattern, 
                       raw_pattern, raw_pattern, raw_pattern, raw_pattern, raw_pattern])

    # Date Range Conditions
    s_date = normalize_date_input(start_date)
    e_date = normalize_date_input(end_date)

    if s_date:
        conditions.append("DATE(processed_at) >= DATE(?)")
        params.append(s_date)

    if e_date:
        conditions.append("DATE(processed_at) <= DATE(?)")
        params.append(e_date)

    where_clause = " WHERE " + " AND ".join(conditions) if conditions else ""
    query_sql = f'''
        SELECT id, file_name, cnic, bike_no, amount, token, status, processed_at 
        FROM subsidy_records 
        {where_clause}
        ORDER BY id DESC
    '''
    
    cursor.execute(query_sql, params)
    rows = cursor.fetchall()
    conn.close()
    return rows

def update_record(record_id, cnic, bike_no, amount, token):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        UPDATE subsidy_records
        SET cnic = ?, bike_no = ?, amount = ?, token = ?
        WHERE id = ?
    ''', (cnic, bike_no, amount, token, record_id))
    conn.commit()
    conn.close()

def delete_records(record_ids):
    """Batch Delete multiple records at once"""
    if not record_ids:
        return
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    placeholders = ','.join('?' for _ in record_ids)
    cursor.execute(f'DELETE FROM subsidy_records WHERE id IN ({placeholders})', record_ids)
    conn.commit()
    conn.close()
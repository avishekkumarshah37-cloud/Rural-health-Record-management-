import sqlite3
import os

# Points to your specific folder structure
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'patients,inventory', 'rural_health.db')
SCHEMA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Admin setup', 'schema.sql')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    # Ensure the directory exists
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db_connection()
    with open(SCHEMA_PATH, 'r') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
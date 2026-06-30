import os
import sqlite3
import json

def get_db_path():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, 'data', 'leadthread.db')

def execute_query(query, params=(), is_write=False):
    db_path = get_db_path()
    conn = sqlite3.connect(db_path)
    conn.execute("PRAGMA foreign_keys = ON;")
    cursor = conn.cursor()
    cursor.execute(query, params)
    
    if is_write:
        conn.commit()
        result = cursor.lastrowid
    else:
        columns = [col[0] for col in cursor.description] if cursor.description else []
        result = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
    conn.close()
    return result

def apply_staged_update(table_name, record_id, payload_dict):
    valid_tables = {'accounts', 'contacts', 'opportunities', 'interactions', 'action_items'}
    if table_name not in valid_tables:
        raise ValueError(f"Invalid target table: {table_name}")
        
    if record_id:
        existing = execute_query(f"SELECT 1 FROM {table_name} WHERE id = ?", (record_id,))
    else:
        existing = []
        
    if existing:
        set_clause = ", ".join([f"{col} = ?" for col in payload_dict.keys()])
        values = list(payload_dict.values()) + [record_id]
        query = f"UPDATE {table_name} SET {set_clause} WHERE id = ?"
        execute_query(query, tuple(values), is_write=True)
    else:
        if record_id and 'id' not in payload_dict:
            payload_dict['id'] = record_id
        cols = ", ".join(payload_dict.keys())
        placeholders = ", ".join(["?"] * len(payload_dict))
        query = f"INSERT INTO {table_name} ({cols}) VALUES ({placeholders})"
        execute_query(query, tuple(payload_dict.values()), is_write=True)

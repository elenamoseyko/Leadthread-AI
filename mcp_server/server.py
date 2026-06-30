import os
import json
import uuid
from datetime import datetime
from . import database

def get_data_dir():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, 'data')

def get_output_dir():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_dir = os.path.join(base_dir, 'output')
    if not os.path.exists(out_dir):
        os.makedirs(out_dir)
    return out_dir

def read_emails():
    """Reads synthetic inbox emails from the JSON file."""
    path = os.path.join(get_data_dir(), 'emails_inbox.json')
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def read_zoom_meetings():
    """Reads synthetic Zoom transcripts/notes from the JSON file."""
    path = os.path.join(get_data_dir(), 'zoom_meetings.json')
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def read_professional_profiles():
    """Reads synthetic professional profile records from the JSON file."""
    path = os.path.join(get_data_dir(), 'professional_profiles.json')
    if not os.path.exists(path):
        return []
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_crm_records(table_name, filters=None):
    """
    Read-only query of SQLite CRM database.
    filters can be a dictionary of key-value exact matches, e.g. {"id": "con_001"}.
    """
    valid_tables = {'accounts', 'contacts', 'opportunities', 'interactions', 'action_items', 'staged_updates'}
    if table_name not in valid_tables:
        raise ValueError(f"Invalid or unauthorized table name: {table_name}")
        
    query = f"SELECT * FROM {table_name}"
    params = []
    if filters:
        filter_clauses = []
        for col, val in filters.items():
            if not col.replace('_', '').isalnum():
                raise ValueError(f"Invalid column name filter: {col}")
            filter_clauses.append(f"{col} = ?")
            params.append(val)
        query += " WHERE " + " AND ".join(filter_clauses)
        
    return database.execute_query(query, tuple(params))

def stage_crm_updates(updates):
    """
    Writes updates to the staged_updates table.
    updates is a list of dicts. Each dict must have:
      - table_name
      - record_id
      - update_payload (dict)
    """
    valid_tables = {'accounts', 'contacts', 'opportunities', 'interactions', 'action_items'}
    created_ids = []
    
    for item in updates:
        table_name = item.get('table_name')
        if table_name not in valid_tables:
            raise ValueError(f"Invalid target table: {table_name}")
            
        record_id = item.get('record_id')
        payload = item.get('update_payload')
        
        if isinstance(payload, dict):
            payload_str = json.dumps(payload)
        else:
            payload_str = str(payload)
            
        staged_id = f"stg_{uuid.uuid4().hex[:8]}"
        created_at = datetime.utcnow().isoformat() + "Z"
        
        query = """
        INSERT INTO staged_updates (id, table_name, record_id, update_payload, approval_status, created_at)
        VALUES (?, ?, ?, ?, 'PENDING', ?)
        """
        database.execute_query(query, (staged_id, table_name, record_id, payload_str, created_at), is_write=True)
        created_ids.append(staged_id)
        
    return created_ids

def commit_crm_updates(staged_update_ids, approved=False):
    """
    Commits staged CRM updates if approved is True.
    """
    if not approved:
        raise PermissionError("Write operation refused: Approval required.")
        
    for staged_id in staged_update_ids:
        records = get_crm_records('staged_updates', {'id': staged_id})
        if not records:
            raise ValueError(f"Staged update with ID {staged_id} not found.")
            
        record = records[0]
        if record['approval_status'] != 'PENDING':
            continue
            
        table_name = record['table_name']
        record_id = record['record_id']
        payload_dict = json.loads(record['update_payload'])
        
        database.apply_staged_update(table_name, record_id, payload_dict)
        
        approved_at = datetime.utcnow().isoformat() + "Z"
        update_query = """
        UPDATE staged_updates 
        SET approval_status = 'APPROVED', approved_at = ? 
        WHERE id = ?
        """
        database.execute_query(update_query, (approved_at, staged_id), is_write=True)
        
    return True

def save_email_draft(email_payload):
    """
    Saves the generated email draft to the output folder.
    email_payload: {"recipient": str, "subject": str, "body": str}
    """
    out_dir = get_output_dir()
    filename = "email_draft_human.txt"
    filepath = os.path.join(out_dir, filename)
    
    recipient = email_payload.get('recipient', '')
    subject = email_payload.get('subject', '')
    body = email_payload.get('body', '')
    
    content = f"To: {recipient}\nSubject: {subject}\n\n{body}\n"
    
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)
        
    return filepath

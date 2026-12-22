import json
import os

from . import database


def get_data_dir():
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_dir, "data")


def get_output_dir():
    out_dir = os.path.dirname(database.get_db_path())
    os.makedirs(out_dir, exist_ok=True)
    return out_dir


def read_emails():
    """Reads synthetic inbox emails from the JSON file."""
    path = os.path.join(get_data_dir(), "emails_inbox.json")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def read_zoom_meetings():
    """Reads synthetic Zoom transcripts/notes from the JSON file."""
    path = os.path.join(get_data_dir(), "zoom_meetings.json")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def read_professional_profiles():
    """Reads synthetic professional profile records from the JSON file."""
    path = os.path.join(get_data_dir(), "professional_profiles.json")
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_crm_records(table_name, filters=None):
    """
    Read-only query of SQLite CRM database.
    filters can be a dictionary of key-value exact matches, e.g. {"id": "con_001"}.
    """
    valid_tables = {
        "accounts",
        "contacts",
        "opportunities",
        "interactions",
        "action_items",
        "staged_updates",
    }
    if table_name not in valid_tables:
        raise ValueError(f"Invalid or unauthorized table name: {table_name}")

    query = f"SELECT * FROM {table_name}"
    params = []
    if filters:
        filter_clauses = []
        for col, val in filters.items():
            if not col.replace("_", "").isalnum():
                raise ValueError(f"Invalid column name filter: {col}")
            filter_clauses.append(f"{col} = ?")
            params.append(val)
        query += " WHERE " + " AND ".join(filter_clauses)

    return database.execute_query(query, tuple(params))


def stage_crm_updates(updates):
    return database.stage(updates)


def commit_crm_updates(staged_update_ids, approved=False, *, expected=None):
    if approved is not True:
        raise PermissionError("Write operation refused. Explicit approval required.")
    return database.decide(staged_update_ids, True, expected=expected)


def reject_crm_updates(staged_update_ids, *, expected=None):
    return database.decide(staged_update_ids, False, expected=expected)


def save_email_draft(email_payload):
    """
    Saves the generated email draft to the output folder.
    email_payload: {"recipient": str, "subject": str, "body": str}
    """
    out_dir = get_output_dir()
    filename = "email_draft_human.txt"
    filepath = os.path.join(out_dir, filename)

    recipient = email_payload.get("recipient", "")
    subject = email_payload.get("subject", "")
    body = email_payload.get("body", "")

    content = f"To: {recipient}\nSubject: {subject}\n\n{body}\n"

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)

    return filepath

"""Local-only SQLite change buffer with atomic review decisions."""

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone

TABLES = {
    "opportunities": {"account_id", "name", "stage", "amount", "last_activity_date"},
    "action_items": {
        "description",
        "assigned_to",
        "due_date",
        "source",
        "evidence",
        "status",
        "contact_id",
    },
    "accounts": {"name", "domain"},
    "contacts": {"account_id", "name", "email", "professional_profile_id", "zoom_alias"},
    "interactions": {"contact_id", "type", "timestamp", "raw_data_ref", "content_summary"},
}


def get_db_path():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(
        os.environ.get("LEADTHREAD_HOME", os.path.join(root, "output")), "leadthread.db"
    )


def connect():
    conn = sqlite3.connect(get_db_path())
    conn.execute("PRAGMA foreign_keys = ON")
    conn.row_factory = sqlite3.Row
    return conn


def execute_query(query, params=()):
    conn = connect()
    try:
        conn.execute("PRAGMA query_only = ON")
        return [dict(row) for row in conn.execute(query, params)]
    finally:
        conn.close()


def _check(table, key, payload):
    if (
        not key
        or not isinstance(payload, dict)
        or not payload
        or table not in TABLES
        or not set(payload) <= TABLES[table]
    ):
        raise ValueError("Invalid staged update")


def stage(updates):
    ids = []
    conn = connect()
    try:
        with conn:
            for change in updates:
                table, key, payload = (
                    change["table_name"],
                    change["record_id"],
                    change["update_payload"],
                )
                _check(table, key, payload)
                uid = "stg_" + uuid.uuid4().hex
                conn.execute(
                    "INSERT INTO staged_updates VALUES (?, ?, ?, ?, 'PENDING', ?, NULL)",
                    (uid, table, key, json.dumps(payload), datetime.now(timezone.utc).isoformat()),
                )
                ids.append(uid)
        return ids
    finally:
        conn.close()


def decide(ids, approved, *, expected=None):
    """All changes in a batch succeed together or roll back together."""
    if type(approved) is not bool or not ids or len(set(ids)) != len(ids):
        raise ValueError("Expected distinct pending changes and a review decision")
    conn = connect()
    try:
        with conn:
            conn.execute("BEGIN IMMEDIATE")
            if expected is not None and len(expected) != len(ids):
                raise ValueError("Review batch changed")
            for index, uid in enumerate(ids):
                row = conn.execute("SELECT * FROM staged_updates WHERE id=?", (uid,)).fetchone()
                if not row or row["approval_status"] != "PENDING":
                    raise ValueError("Unknown or previously reviewed change")
                table, key = row["table_name"], row["record_id"]
                payload = json.loads(row["update_payload"])
                _check(table, key, payload)
                if expected is not None and expected[index] != {
                    "table_name": table,
                    "record_id": key,
                    "update_payload": payload,
                }:
                    raise ValueError("The pending change differs from the reviewed proposal")
                if approved:
                    values = list(payload.values())
                    if conn.execute(f"SELECT 1 FROM {table} WHERE id=?", (key,)).fetchone():
                        columns = ", ".join(f"{col}=?" for col in payload)
                        conn.execute(f"UPDATE {table} SET {columns} WHERE id=?", values + [key])
                    else:
                        columns = ", ".join(payload)
                        marks = ", ".join("?" for _ in values)
                        conn.execute(
                            f"INSERT INTO {table}(id,{columns}) VALUES(?,{marks})", [key] + values
                        )
                conn.execute(
                    "UPDATE staged_updates SET approval_status=?, approved_at=? WHERE id=?",
                    (
                        "APPROVED" if approved else "REJECTED",
                        datetime.now(timezone.utc).isoformat() if approved else None,
                        uid,
                    ),
                )
        return True
    finally:
        conn.close()

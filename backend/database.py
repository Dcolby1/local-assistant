"""
database.py - Local SQLite storage for the assistant.
All data lives on-device in a single .db file the user controls.
"""

import os
import sqlite3
from datetime import datetime
from pathlib import Path


DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "assistant.db")


def get_connection() -> sqlite3.Connection:
    """Get a connection to the local database, creating it if needed."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")  # Better concurrent read performance
    return conn


def init_db():
    """Initialize all tables. Safe to call multiple times."""
    conn = get_connection()
    cursor = conn.cursor()

    # Chat history
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT DEFAULT 'New Chat',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (conversation_id) REFERENCES conversations(id)
        )
    """)

    # Reminders & calendar events
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            due_at TIMESTAMP NOT NULL,
            is_recurring INTEGER DEFAULT 0,
            recurrence_rule TEXT DEFAULT NULL,
            is_completed INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            completed_at TIMESTAMP DEFAULT NULL
        )
    """)

    # File index (metadata only - we never store file contents)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS file_index (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT NOT NULL UNIQUE,
            file_name TEXT NOT NULL,
            file_type TEXT,
            file_size INTEGER,
            directory TEXT NOT NULL,
            last_modified TIMESTAMP,
            indexed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Transparency / audit log
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_type TEXT NOT NULL,
            description TEXT NOT NULL,
            details TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()


# ── Conversation helpers ──────────────────────────────────────────

def create_conversation(title: str = "New Chat") -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO conversations (title) VALUES (?)", (title,))
    conn.commit()
    cid = cursor.lastrowid
    conn.close()
    return cid


def add_message(conversation_id: int, role: str, content: str):
    conn = get_connection()
    conn.execute(
        "INSERT INTO messages (conversation_id, role, content) VALUES (?, ?, ?)",
        (conversation_id, role, content),
    )
    conn.execute(
        "UPDATE conversations SET updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (conversation_id,),
    )
    conn.commit()
    conn.close()


def get_messages(conversation_id: int) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT role, content, created_at FROM messages WHERE conversation_id = ? ORDER BY created_at",
        (conversation_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_conversations() -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Reminder helpers ──────────────────────────────────────────────

def add_reminder(title: str, description: str, due_at: str) -> int:
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO reminders (title, description, due_at) VALUES (?, ?, ?)",
        (title, description, due_at),
    )
    conn.commit()
    rid = cursor.lastrowid
    conn.close()
    return rid


def get_reminders(include_completed: bool = False) -> list[dict]:
    conn = get_connection()
    query = "SELECT * FROM reminders"
    if not include_completed:
        query += " WHERE is_completed = 0"
    query += " ORDER BY due_at ASC"
    rows = conn.execute(query).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def complete_reminder(reminder_id: int):
    conn = get_connection()
    conn.execute(
        "UPDATE reminders SET is_completed = 1, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
        (reminder_id,),
    )
    conn.commit()
    conn.close()


def delete_reminder(reminder_id: int):
    conn = get_connection()
    conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
    conn.commit()
    conn.close()


# ── Audit log helpers ─────────────────────────────────────────────

def log_action(action_type: str, description: str, details: str = ""):
    conn = get_connection()
    conn.execute(
        "INSERT INTO audit_log (action_type, description, details) VALUES (?, ?, ?)",
        (action_type, description, details),
    )
    conn.commit()
    conn.close()


def get_audit_log(limit: int = 100) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM audit_log ORDER BY created_at DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def clear_audit_log():
    conn = get_connection()
    conn.execute("DELETE FROM audit_log")
    conn.commit()
    conn.close()


# ── File index helpers ────────────────────────────────────────────

def upsert_file(file_path: str, file_name: str, file_type: str,
                file_size: int, directory: str, last_modified: str):
    conn = get_connection()
    conn.execute("""
        INSERT INTO file_index (file_path, file_name, file_type, file_size, directory, last_modified)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(file_path) DO UPDATE SET
            file_name=excluded.file_name,
            file_type=excluded.file_type,
            file_size=excluded.file_size,
            last_modified=excluded.last_modified,
            indexed_at=CURRENT_TIMESTAMP
    """, (file_path, file_name, file_type, file_size, directory, last_modified))
    conn.commit()
    conn.close()


def search_files(query: str) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM file_index WHERE file_name LIKE ? ORDER BY last_modified DESC",
        (f"%{query}%",),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_files_by_type(file_type: str) -> list[dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM file_index WHERE file_type = ? ORDER BY last_modified DESC",
        (file_type,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DB_PATH}")

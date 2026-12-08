import sqlite3
import os
from datetime import datetime
from typing import List, Dict, Optional

DB_PATH = "database/solutech_enterprise.db"

def get_connection():
    os.makedirs("database", exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        filename TEXT NOT NULL,
        department TEXT NOT NULL,
        chunks_count INTEGER NOT NULL,
        uploaded_by TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        title TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id INTEGER NOT NULL,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        sources_json TEXT,
        created_at TEXT NOT NULL,
        FOREIGN KEY (conversation_id) REFERENCES conversations (id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        action TEXT NOT NULL,
        details TEXT,
        created_at TEXT NOT NULL
    )
    """)

    conn.commit()
    conn.close()

def log_audit(username: str, action: str, details: str = ""):
    conn = get_connection()
    conn.execute(
        "INSERT INTO audit_logs (username, action, details, created_at) VALUES (?, ?, ?, ?)",
        (username, action, details, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()

def enregistrer_document(filename: str, department: str, chunks_count: int, uploaded_by: str):
    conn = get_connection()
    conn.execute(
        "INSERT INTO documents (filename, department, chunks_count, uploaded_by, created_at) VALUES (?, ?, ?, ?, ?)",
        (filename, department, chunks_count, uploaded_by, datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conn.commit()
    conn.close()

def lister_documents(allowed_departments: List[str]) -> List[Dict]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM documents ORDER BY id DESC").fetchall()
    conn.close()
    res = []
    for r in rows:
        if "all" in allowed_departments or r["department"] in allowed_departments:
            res.append(dict(r))
    return res

def creer_conversation(username: str, title: str) -> int:
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO conversations (username, title, created_at) VALUES (?, ?, ?)",
        (username, title[:50], datetime.now().strftime("%Y-%m-%d %H:%M"))
    )
    conv_id = cur.lastrowid
    conn.commit()
    conn.close()
    return conv_id

def lister_conversations(username: str) -> List[Dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM conversations WHERE username = ? ORDER BY id DESC LIMIT 20",
        (username,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def ajouter_message(conversation_id: int, role: str, content: str, sources_json: str = "[]"):
    conn = get_connection()
    conn.execute(
        "INSERT INTO messages (conversation_id, role, content, sources_json, created_at) VALUES (?, ?, ?, ?, ?)",
        (conversation_id, role, content, sources_json, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )
    conn.commit()
    conn.close()

def obtenir_messages(conversation_id: int) -> List[Dict]:
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC",
        (conversation_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def obtenir_audit_logs(limit: int = 30) -> List[Dict]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def supprimer_document_db(doc_id: int) -> Optional[Dict]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    if not row:
        conn.close()
        return None
    doc_info = dict(row)
    conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.commit()
    conn.close()
    return doc_info

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "app.db")


def get_connection():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_connection()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT DEFAULT 'user',
            email TEXT,
            created_at TEXT NOT NULL,
            last_login TEXT
        );

        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            upload_time TEXT NOT NULL,
            doc_type TEXT,
            page_count INTEGER,
            file_size INTEGER,
            extracted_text TEXT,
            metadata TEXT,
            status TEXT DEFAULT 'uploaded',
            FOREIGN KEY (user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            action TEXT NOT NULL,
            details TEXT,
            timestamp TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS processing_stats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            doc_id INTEGER,
            user_id INTEGER,
            action TEXT NOT NULL,
            status TEXT DEFAULT 'success',
            duration_ms INTEGER,
            created_at TEXT NOT NULL,
            FOREIGN KEY (doc_id) REFERENCES documents(id)
        );
    """)

    cur.execute("SELECT COUNT(*) FROM users WHERE role='admin'")
    if cur.fetchone()[0] == 0:
        import hashlib
        pw = hashlib.sha256("admin123".encode()).hexdigest()
        cur.execute(
            "INSERT INTO users (username, password_hash, role, email, created_at) VALUES (?,?,?,?,?)",
            ("admin", pw, "admin", "admin@pdfanalyzer.ai", datetime.now().isoformat())
        )

    conn.commit()
    conn.close()


def log_activity(user_id, username, action, details=""):
    conn = get_connection()
    conn.execute(
        "INSERT INTO activity_logs (user_id, username, action, details, timestamp) VALUES (?,?,?,?,?)",
        (user_id, username, action, details, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def get_all_users():
    conn = get_connection()
    rows = conn.execute("SELECT id, username, role, email, created_at, last_login FROM users ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_documents():
    conn = get_connection()
    rows = conn.execute("""
        SELECT d.id, d.filename, d.upload_time, d.doc_type, d.page_count, d.file_size, d.status,
               u.username
        FROM documents d LEFT JOIN users u ON d.user_id = u.id
        ORDER BY d.upload_time DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_activity_logs(limit=200):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM activity_logs ORDER BY timestamp DESC LIMIT ?", (limit,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_processing_stats():
    conn = get_connection()
    stats = {}
    stats["total_docs"] = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    stats["total_users"] = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    stats["total_actions"] = conn.execute("SELECT COUNT(*) FROM processing_stats").fetchone()[0]
    stats["total_logs"] = conn.execute("SELECT COUNT(*) FROM activity_logs").fetchone()[0]
    action_rows = conn.execute(
        "SELECT action, COUNT(*) as cnt FROM processing_stats GROUP BY action ORDER BY cnt DESC"
    ).fetchall()
    stats["by_action"] = [dict(r) for r in action_rows]
    type_rows = conn.execute(
        "SELECT doc_type, COUNT(*) as cnt FROM documents WHERE doc_type IS NOT NULL GROUP BY doc_type ORDER BY cnt DESC"
    ).fetchall()
    stats["by_type"] = [dict(r) for r in type_rows]
    conn.close()
    return stats


def save_document(user_id, filename, filepath, page_count, file_size, extracted_text="", metadata=""):
    conn = get_connection()
    cur = conn.execute(
        """INSERT INTO documents (user_id, filename, filepath, upload_time, page_count, file_size, extracted_text, metadata, status)
           VALUES (?,?,?,?,?,?,?,?,'uploaded')""",
        (user_id, filename, filepath, datetime.now().isoformat(), page_count, file_size, extracted_text, metadata)
    )
    doc_id = cur.lastrowid
    conn.commit()
    conn.close()
    return doc_id


def update_document(doc_id, doc_type=None, extracted_text=None, status=None, metadata=None):
    conn = get_connection()
    updates, vals = [], []
    if doc_type is not None:
        updates.append("doc_type=?"); vals.append(doc_type)
    if extracted_text is not None:
        updates.append("extracted_text=?"); vals.append(extracted_text)
    if status is not None:
        updates.append("status=?"); vals.append(status)
    if metadata is not None:
        updates.append("metadata=?"); vals.append(metadata)
    if updates:
        vals.append(doc_id)
        conn.execute(f"UPDATE documents SET {', '.join(updates)} WHERE id=?", vals)
        conn.commit()
    conn.close()


def log_processing(doc_id, user_id, action, status="success", duration_ms=0):
    conn = get_connection()
    conn.execute(
        "INSERT INTO processing_stats (doc_id, user_id, action, status, duration_ms, created_at) VALUES (?,?,?,?,?,?)",
        (doc_id, user_id, action, status, duration_ms, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def delete_user(user_id):
    conn = get_connection()
    conn.execute("DELETE FROM users WHERE id=?", (user_id,))
    conn.commit()
    conn.close()


def update_user_role(user_id, role):
    conn = get_connection()
    conn.execute("UPDATE users SET role=? WHERE id=?", (role, user_id))
    conn.commit()
    conn.close()

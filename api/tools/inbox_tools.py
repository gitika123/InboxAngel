import os
from typing import List, Optional
import psycopg2
import psycopg2.extras as extras
from pydantic import BaseModel

# Same DSN your API uses
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://inbox:inbox@postgres:5432/inbox")

def _get_conn():
    conn = psycopg2.connect(DATABASE_URL)
    # Optional: ensure UTF-8 client encoding for Windows consoles / smart quotes
    conn.set_client_encoding("UTF8")
    return conn

# ---- (keep your arg schemas here, unchanged) ----
class SearchEmailsArgs(BaseModel):
    user_email: str
    q: str
    limit: int = 20

class GetThreadMessagesArgs(BaseModel):
    thread_id: str
    limit: int = 100

class GetRecentUnreadArgs(BaseModel):
    user_email: str
    since_minutes: int = 10080
    limit: int = 50

# If you decided to keep mark-as-read, include its schema & tool; otherwise omit.

# ---- Tools ----
def search_emails(user_email: str, q: str, limit: int = 20) -> list[dict]:
    with _get_conn() as conn, conn.cursor(cursor_factory=extras.DictCursor) as cur:
        cur.execute("SELECT id FROM users WHERE email=%s", (user_email,))
        row = cur.fetchone()
        if not row:
            return []
        user_id = row["id"]

        cur.execute("""
            SELECT m.id, m.thread_id, m.subject, m.sender_email, m.sender_name,
                   m.sent_at, m.is_read,
                   CASE
                     WHEN length(m.plain_text) > 160 THEN substr(m.plain_text, 1, 160) || '…'
                     ELSE m.plain_text
                   END AS preview
            FROM messages m
            JOIN threads t ON t.id = m.thread_id
            WHERE t.user_id=%s
              AND (
                    t.normalized_subject % lower(%s)
                 OR m.plain_text ILIKE '%%' || %s || '%%'
              )
            ORDER BY m.sent_at DESC NULLS LAST
            LIMIT %s
        """, (user_id, q, q, limit))
        return [dict(r) for r in cur.fetchall()]

def get_thread_messages(thread_id: str, limit: int = 100) -> list[dict]:
    with _get_conn() as conn, conn.cursor(cursor_factory=extras.DictCursor) as cur:
        cur.execute("""
            SELECT id, subject, sender_email, sender_name, sent_at, is_read, plain_text AS body
            FROM messages
            WHERE thread_id=%s
            ORDER BY sent_at ASC NULLS LAST, created_at ASC
            LIMIT %s
        """, (thread_id, limit))
        return [dict(r) for r in cur.fetchall()]

def get_recent_unread(user_email: str, since_minutes: int = 10080, limit: int = 50) -> list[dict]:
    with _get_conn() as conn, conn.cursor(cursor_factory=extras.DictCursor) as cur:
        cur.execute("SELECT id FROM users WHERE email=%s", (user_email,))
        row = cur.fetchone()
        if not row:
            return []
        user_id = row["id"]

        cur.execute(f"""
            SELECT m.id, m.thread_id, m.subject, m.sender_email, m.sender_name,
                   m.sent_at, m.is_read,
                   CASE
                     WHEN length(m.plain_text) > 160 THEN substr(m.plain_text, 1, 160) || '…'
                     ELSE m.plain_text
                   END AS preview
            FROM messages m
            JOIN threads t ON t.id = m.thread_id
            WHERE t.user_id=%s
              AND m.is_read = false
              AND coalesce(m.sent_at, m.created_at) >= now() - interval '{int(since_minutes)} minutes'
            ORDER BY m.sent_at DESC NULLS LAST
            LIMIT %s
        """, (user_id, limit))
        return [dict(r) for r in cur.fetchall()]

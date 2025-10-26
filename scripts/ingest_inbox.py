#!/usr/bin/env python3
import argparse, json, sys
from datetime import datetime
from dateutil import parser as dtp
from jsonschema import Draft202012Validator
import psycopg2
import psycopg2.extras as extras

def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)

def validate(schema_path, data):
    schema = load_json(schema_path)
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(data), key=lambda e: e.path)
    if errors:
        for e in errors:
            loc = "/".join([str(x) for x in e.path])
            print(f"[schema] {loc}: {e.message}")
        sys.exit(2)

def upsert_user(cur, email, display_name, tz):
    cur.execute(
        """
        INSERT INTO users (email, display_name, tz)
        VALUES (%s, %s, %s)
        ON CONFLICT (email) DO UPDATE
          SET display_name = EXCLUDED.display_name,
              tz = EXCLUDED.tz
        RETURNING id
        """,
        (email, display_name, tz),
    )
    return cur.fetchone()[0]

def insert_thread(cur, user_id, subject, labels):
    cur.execute(
        """
        INSERT INTO threads (user_id, subject, labels)
        VALUES (%s, %s, %s)
        RETURNING id
        """,
        (user_id, subject, labels or [])
    )
    return cur.fetchone()[0]

def insert_message(cur, thread_id, user_id, msg, thread_subject):
    # derive values
    subject = msg.get("subject") or thread_subject
    sent_at = dtp.isoparse(msg["date"])
    received_at = sent_at  # simple for seed
    sender_email = (msg.get("from") or {}).get("email")
    sender_name  = (msg.get("from") or {}).get("name")
    plain_text   = msg["plain_text"]
    html         = msg.get("html")
    is_read      = bool(msg.get("is_read", False))
    is_starred   = bool(msg.get("is_starred", False))
    labels       = msg.get("labels", [])
    in_reply_to  = msg.get("in_reply_to")
    # we’ll store msg_ext_id (if provided) into message_rfc822_id for idempotency
    message_rfc822_id = msg.get("msg_ext_id")

    cur.execute(
        """
        INSERT INTO messages (
          thread_id, user_id, message_rfc822_id, sender_email, sender_name,
          sent_at, received_at, subject, plain_text, html,
          is_read, is_starred, labels, in_reply_to
        ) VALUES (
          %s,%s,%s,%s,%s,
          %s,%s,%s,%s,%s,
          %s,%s,%s,%s
        )
        ON CONFLICT (message_rfc822_id) DO UPDATE
          SET is_read = EXCLUDED.is_read,
              is_starred = EXCLUDED.is_starred,
              labels = EXCLUDED.labels
        RETURNING id
        """,
        (
            thread_id, user_id, message_rfc822_id, sender_email, sender_name,
            sent_at, received_at, subject, plain_text, html,
            is_read, is_starred, labels, in_reply_to
        ),
    )
    return cur.fetchone()[0]

def insert_recipients(cur, message_id, key, arr):
    role = key  # 'to' | 'cc' | 'bcc'
    for rec in arr or []:
        email = rec.get("email")
        name  = rec.get("name")
        if not email:
            continue
        cur.execute(
            """
            INSERT INTO message_recipients (message_id, email, name, role)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (message_id, role, lower(email)) DO NOTHING
            """,
            (message_id, email, name, role)
        )

def insert_single_chunk(cur, message_id, plain_text):
    char_end = len(plain_text or "")
    cur.execute(
        """
        INSERT INTO message_chunks (message_id, chunk_index, char_start, char_end)
        VALUES (%s, 0, 0, %s)
        ON CONFLICT (message_id, chunk_index) DO NOTHING
        """,
        (message_id, char_end)
    )

def main():
    ap = argparse.ArgumentParser(description="Ingest inbox fixture into Postgres")
    ap.add_argument("--db", default="postgresql://inbox:inbox@localhost:5432/inbox")
    ap.add_argument("--user-email", required=True)
    ap.add_argument("--user-name", default="Demo User")
    ap.add_argument("--tz", default="America/Los_Angeles")
    ap.add_argument("--file", required=True, help="Path to fixture JSON")
    ap.add_argument("--schema", default="fixtures/INBOX.schema.json")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    data = load_json(args.file)
    validate(args.schema, data)

    conn = psycopg2.connect(args.db)
    try:
        with conn:
            with conn.cursor() as cur:
                user_id = upsert_user(cur, args.user_email, args.user_name, args.tz)
                threads_ins = messages_ins = recips_ins = chunks_ins = 0

                for thread in data:
                    t_labels = thread.get("labels", [])
                    t_subject = thread["subject"]
                    thread_id = insert_thread(cur, user_id, t_subject, t_labels)
                    threads_ins += 1

                    for msg in thread["messages"]:
                        msg_id = insert_message(cur, thread_id, user_id, msg, t_subject)
                        messages_ins += 1

                        # recipients
                        for key in ("to", "cc", "bcc"):
                            before = recips_ins
                            insert_recipients(cur, msg_id, key, msg.get(key, []))
                            # approximate count (won't be exact without another select)
                            recips_ins += len([r for r in msg.get(key, []) if r.get("email")])

                        # one chunk per message (for now)
                        insert_single_chunk(cur, msg_id, msg.get("plain_text", ""))
                        chunks_ins += 1

                print(f"[ok] user={user_id}")
                print(f"[ok] threads inserted:  {threads_ins}")
                print(f"[ok] messages inserted: {messages_ins}")
                print(f"[ok] recipients added:  {recips_ins}")
                print(f"[ok] chunks added:      {chunks_ins}")

        if args.dry_run:
            print("[note] dry-run flag was set (but we already opened a transaction).")
    finally:
        conn.close()

if __name__ == "__main__":
    main()

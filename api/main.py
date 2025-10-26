import os
import logging
import uuid
from typing import Optional, List
from datetime import datetime
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import psycopg2
import psycopg2.extras as extras

# Configure logging at import time
from api.logging_setup import configure_logging
configure_logging()

from api.letta.agent import ensure_agent
from api.groq_planner import run_groq_planner
from api.letta.agent import ask_letta_with_context

api_log = logging.getLogger("api")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://inbox:inbox@postgres:5432/inbox")
app = FastAPI(title="Email Voice Assistant API", version="0.1")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify your UI domain
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_conn():
    conn = psycopg2.connect(DATABASE_URL)
    conn.set_client_encoding('UTF8')  # <- add this (belt & suspenders)
    return conn

class ThreadOut(BaseModel):
    id: str
    subject: str
    unread_count: int
    last_message_at: Optional[datetime] = None

class MessageOut(BaseModel):
    id: str
    thread_id: str
    subject: Optional[str]
    sender_email: Optional[str]
    sender_name: Optional[str]
    sent_at: Optional[datetime] = None
    is_read: bool
    plain_text: Optional[str] = None

class PatchMsgIn(BaseModel):
    is_read: Optional[bool] = None
    is_starred: Optional[bool] = None

class AskIn(BaseModel):
    user_email: str
    query: str

class AskOut(BaseModel):
    answer_text: str
    speak_text: str | None = None
    citations: list[dict] = []
    status_line: str | None = None





import re

_SPEAK_RE_BLOCK = re.compile(r"```(?:tts|speak)\s+(.+?)```", re.S | re.I)
_SPEAK_RE_LINE  = re.compile(r"^SPEAK:\s*(.+)$", re.M)

def _extract_speak_text(s: str | None) -> str | None:
    if not s:
        return None
    m = _SPEAK_RE_BLOCK.search(s)
    if m:
        return " ".join(m.group(1).split())
    m = _SPEAK_RE_LINE.search(s)
    if m:
        return m.group(1).strip()
    # fallback: first sentence-ish
    return (s.split("\n", 1)[0].strip() or None)


import uuid


import uuid

@app.post("/ask", response_model=AskOut)
def ask(in_: AskIn):
    trace_id = uuid.uuid4().hex[:8]
    api_log.info(f"[ask:{trace_id}] user={in_.user_email} q={in_.query!r}")

    planner_json, _debug = run_groq_planner(
        user_email=in_.user_email,
        query=in_.query,
        trace_id=trace_id
    )

    # (Optional) flatten tool outputs for easy inspection
    flat_rows = []
    for step in planner_json.get("tool_outputs", []):
        out = step.get("output")
        if isinstance(out, list):
            flat_rows.extend(out)
        elif isinstance(out, dict):
            flat_rows.append(out)
    planner_json["context_rows"] = flat_rows
    api_log.info(f"[ask:{trace_id}] tool_outputs collected={len(flat_rows)}")

    # Letta final answer (structured)
    data = ask_letta_with_context(in_.user_email, in_.query, planner_json)

    answer_text = data.get("answer_text") or data.get("answer") or "I couldn't find anything relevant."
    speak_text  = data.get("speak_text")
    citations   = data.get("citations") or []
    status_line = planner_json.get("status_line")

    api_log.info(f"[ask:{trace_id}] status_line: {status_line!r}")
    api_log.info(f"[ask:{trace_id}] speak_text: {str(speak_text)[:160]!r}")
    api_log.info(f"[ask:{trace_id}] answer preview: {answer_text[:200]}")

    return AskOut(
        answer_text=answer_text,
        speak_text=speak_text,
        citations=citations,
        status_line=status_line
    )












# @app.post("/ask", response_model=AskOut)
# def ask(in_: AskIn):
#     trace_id = uuid.uuid4().hex[:8]
#     api_log.info(f"[ask:{trace_id}] user={in_.user_email} q={in_.query!r}")

#     planner_json, debug = run_groq_planner(
#         user_email=in_.user_email,
#         query=in_.query,
#         trace_id=trace_id,
#     )

#     # Flatten tool outputs for Letta
#     context_chunks: list[dict] = []
#     for step in planner_json.get("tool_outputs", []):
#         out = step.get("output")
#         if isinstance(out, list):
#             context_chunks.extend(out)
#         elif isinstance(out, dict) and out:
#             context_chunks.append(out)
#     planner_json["context_rows"] = context_chunks  # optional but helpful

#     api_log.info(f"[ask:{trace_id}] tool_outputs collected={len(context_chunks)}")

#     # Send to Letta for final write-up
#     data = ask_letta_with_context(in_.user_email, in_.query, planner_json)

#     ans = data.get("answer") or "I couldn't find anything relevant."
#     status_line = planner_json.get("status_line")  # <- from Groq planner
#     speak_text = _extract_speak_text(ans)          # <- quick parse from Letta

#     api_log.info(f"[ask:{trace_id}] status_line: {status_line!r}")
#     api_log.info(f"[ask:{trace_id}] speak_text: {speak_text!r}")
#     api_log.info(f"[ask:{trace_id}] answer preview: {ans[:200]}")

#     return AskOut(answer=ans, status_line=status_line, speak_text=speak_text)




# @app.post("/ask", response_model=AskOut)
# def ask(in_: AskIn):
#     trace_id = uuid.uuid4().hex[:8]
#     api_log.info(f"[ask:{trace_id}] user={in_.user_email} q={in_.query!r}")

#     # 1) run planner (Groq)
#     planner_json, debug = run_groq_planner(
#         user_email=in_.user_email,
#         query=in_.query,
#         trace_id=trace_id
#     )

#     # 2) flatten tool outputs (handy for debugging / future context)
#     context_chunks: list[dict] = []
#     for step in planner_json.get("tool_outputs", []):
#         out = step.get("output")
#         if isinstance(out, list):
#             context_chunks.extend(out)
#         elif isinstance(out, dict) and out:
#             context_chunks.append(out)

#     api_log.info(f"[ask:{trace_id}] tool_outputs collected={len(context_chunks)}")

#     # (Optional) attach compact rows to the object we send to Letta
#     planner_json["context_rows"] = context_chunks

#     # 3) hand off to Letta (NO trace_id kwarg)
#     data = ask_letta_with_context(in_.user_email, in_.query, planner_json)

#     # 4) build response
#     ans = data.get("answer") or "I couldn't find anything relevant."
#     api_log.info(f"[ask:{trace_id}] answer preview: {ans[:200]}")

#     # If your AskOut has only `answer`:
#     # return AskOut(answer=ans)

#     # If you extended AskOut to include speak_text / status_line, use this instead:
#     status_line = planner_json.get("status_line")
#     return AskOut(answer=ans, speak_text=data.get("speak_text"), status_line=status_line)




# # @app.post("/ask", response_model=AskOut)
# # def ask(in_: AskIn):
#     trace_id = uuid.uuid4().hex[:8]
#     api_log.info(f"[ask:{trace_id}] user={in_.user_email} q={in_.query!r}")

#     planner_json, debug = run_groq_planner(user_email=in_.user_email, query=in_.query, trace_id=trace_id)

#     # Build compact context for Letta from tool outputs (flatten lists of dicts)
#     context_chunks: list[dict] = []
#     for step in planner_json.get("tool_outputs", []):
#         out = step.get("output")
#         if isinstance(out, list):
#             context_chunks.extend(out)
#         elif isinstance(out, dict) and out:
#             context_chunks.append(out)

#     api_log.info(f"[ask:{trace_id}] tool_outputs collected={len(context_chunks)}")

#     # If planner returned nothing, do a last-resort search heuristic
#     if not context_chunks and any(k in in_.query.lower() for k in ["hackathon","venue","where","today"]):
#         api_log.info(f"[ask:{trace_id}] fallback search (skipped - tool not imported)")

#     # Hand off to Letta to compose the final answer using the context
#     data = ask_letta_with_context(in_.user_email, in_.query, planner_json, trace_id=trace_id)
#     ans = data.get("answer") or "I couldn't find anything relevant."
#     api_log.info(f"[ask:{trace_id}] answer preview: {ans[:200]}")
#     return AskOut(answer=ans)




@app.get("/health")
def health():
    return {"ok": True}

@app.get("/threads", response_model=List[ThreadOut])
def list_threads(user_email: str = Query(...), unread_only: bool = False, limit: int = 50):
    with get_conn() as conn, conn.cursor(cursor_factory=extras.DictCursor) as cur:
        cur.execute("SELECT id FROM users WHERE email=%s", (user_email,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="user not found")
        user_id = row["id"]
        base = """
            SELECT id, subject, unread_count, last_message_at
            FROM threads
            WHERE user_id=%s
        """
        if unread_only:
            base += " AND unread_count > 0"
        base += " ORDER BY last_message_at DESC NULLS LAST, created_at DESC LIMIT %s"
        cur.execute(base, (user_id, limit))
        return [ThreadOut(**dict(r)) for r in cur.fetchall()]

@app.get("/threads/{thread_id}/messages", response_model=List[MessageOut])
def list_messages(thread_id: str, limit: int = 100):
    with get_conn() as conn, conn.cursor(cursor_factory=extras.DictCursor) as cur:
        cur.execute("""
            SELECT id, thread_id, subject, sender_email, sender_name, sent_at, is_read, plain_text
            FROM messages
            WHERE thread_id=%s
            ORDER BY sent_at ASC NULLS LAST, created_at ASC
            LIMIT %s
        """, (thread_id, limit))
        return [MessageOut(**dict(r)) for r in cur.fetchall()]

@app.patch("/messages/{message_id}", response_model=MessageOut)
def patch_message(message_id: str, patch: PatchMsgIn):
    if patch.is_read is None and patch.is_starred is None:
        raise HTTPException(status_code=400, detail="nothing to update")
    with get_conn() as conn, conn.cursor(cursor_factory=extras.DictCursor) as cur:
        sets, vals = [], []
        if patch.is_read is not None:
            sets.append("is_read=%s")
            vals.append(patch.is_read)
        if patch.is_starred is not None:
            sets.append("is_starred=%s")
            vals.append(patch.is_starred)
        vals.append(message_id)
        cur.execute(f"UPDATE messages SET {', '.join(sets)} WHERE id=%s RETURNING id, thread_id, subject, sender_email, sender_name, sent_at, is_read, plain_text", vals)
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="message not found")
        return MessageOut(**dict(row))

@app.get("/search", response_model=List[MessageOut])
def search_messages(user_email: str = Query(...), q: str = Query(...), limit: int = 20):
    """
    Simple hybrid search:
    - subject fuzzy via pg_trgm similarity()
    - body/subject substring via ILIKE
    """
    with get_conn() as conn, conn.cursor(cursor_factory=extras.DictCursor) as cur:
        # resolve user id
        cur.execute("SELECT id FROM users WHERE email=%s", (user_email,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="user not found")
        user_id = row["id"]

        # primary query (uses pg_trgm similarity on normalized_subject)
        sql = """
            SELECT m.id, m.thread_id, m.subject, m.sender_email, m.sender_name,
                   m.sent_at, m.is_read, m.plain_text
            FROM messages m
            JOIN threads t ON t.id = m.thread_id
            WHERE t.user_id = %s
              AND (
                    similarity(t.normalized_subject, lower(%s)) >= 0.25
                 OR m.plain_text ILIKE '%%' || %s || '%%'
                 OR m.subject     ILIKE '%%' || %s || '%%'
              )
            ORDER BY m.sent_at DESC NULLS LAST
            LIMIT %s
        """
        params = (user_id, q, q, q, limit)

        try:
            # set a predictable threshold (safe even if pg_trgm doesn't exist — we'll catch it)
            cur.execute("SET pg_trgm.similarity_threshold = 0.25")
            # log exact SQL for debugging
            print(cur.mogrify(sql, params).decode("utf-8"), flush=True)
            cur.execute(sql, params)
        except Exception as e:
            # Fallback: no pg_trgm → pure substring search
            print(f"[search fallback] {e}", flush=True)
            sql2 = """
                SELECT m.id, m.thread_id, m.subject, m.sender_email, m.sender_name,
                       m.sent_at, m.is_read, m.plain_text
                FROM messages m
                JOIN threads t ON t.id = m.thread_id
                WHERE t.user_id = %s
                  AND (
                        m.plain_text ILIKE '%%' || %s || '%%'
                     OR m.subject     ILIKE '%%' || %s || '%%'
                  )
                ORDER BY m.sent_at DESC NULLS LAST
                LIMIT %s
            """
            params2 = (user_id, q, q, limit)
            print(cur.mogrify(sql2, params2).decode("utf-8"), flush=True)
            cur.execute(sql2, params2)

        rows = cur.fetchall()
        return [MessageOut(**dict(r)) for r in rows]

    """
    Simple hybrid search:
    - subject fuzzy via pg_trgm on threads.normalized_subject
    - body substring via ILIKE
    """
    with get_conn() as conn, conn.cursor(cursor_factory=extras.DictCursor) as cur:
        cur.execute("SELECT id FROM users WHERE email=%s", (user_email,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="user not found")
        user_id = row["id"]
        
        
        sql = """
        SELECT m.id, m.thread_id, m.subject, m.sender_email, m.sender_name,
            m.sent_at, m.is_read, m.plain_text
        FROM messages m
        JOIN threads t ON t.id = m.thread_id
        WHERE t.user_id = %s
        AND (
                -- use similarity() to dodge the '%' operator parsing issues
                similarity(t.normalized_subject, lower(%s)) >= 0.25
            OR m.plain_text ILIKE '%%' || %s || '%%'
            OR m.subject     ILIKE '%%' || %s || '%%'
        )
        ORDER BY m.sent_at DESC NULLS LAST
        LIMIT %s
    """
    params = (user_id, q, q, q, limit)

    try:
        # make similarity() threshold predictable
        cur.execute("SET pg_trgm.similarity_threshold = 0.25")
        # DEBUG: show the exact SQL being run (check docker logs)
        print(cur.mogrify(sql, params).decode("utf-8"), flush=True)
        cur.execute(sql, params)
    except Exception as e:
        # Fallback: no pg_trgm, do pure substring search
        print(f"[search fallback] {e}", flush=True)
        sql2 = """
            SELECT m.id, m.thread_id, m.subject, m.sender_email, m.sender_name,
                m.sent_at, m.is_read, m.plain_text
            FROM messages m
            JOIN threads t ON t.id = m.thread_id
            WHERE t.user_id = %s
            AND (
                    m.plain_text ILIKE '%%' || %s || '%%'
                OR m.subject     ILIKE '%%' || %s || '%%'
            )
            ORDER BY m.sent_at DESC NULLS LAST
            LIMIT %s
        """
        params2 = (user_id, q, q, limit)
        print(cur.mogrify(sql2, params2).decode("utf-8"), flush=True)
        cur.execute(sql2, params2)

        return [MessageOut(**dict(r)) for r in cur.fetchall()]

@app.on_event("startup")
def _boot_letta():
    try:
        ensure_agent()
    except Exception as e:
        # Don’t crash startup if Letta is temporarily unavailable
        print(f"[letta] startup skip: {e}")

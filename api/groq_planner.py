# api/groq_planner.py
import os, json, uuid, logging
from datetime import datetime
import psycopg2
import psycopg2.extras as extras

def _is_uuid(v: str) -> bool:
    try:
        uuid.UUID(str(v))
        return True
    except Exception:
        return False
try:
    from groq import Groq
except Exception:
    Groq = None  # safe import so the api can still boot

log = logging.getLogger("planner")

# Environment variables for logging control
TRACE_SQL = os.getenv("TRACE_SQL", "false").lower() in ("true", "1", "yes")
LOG_MAX_BODY = int(os.getenv("LOG_MAX_BODY", "120"))

def _iso(v):
    if isinstance(v, datetime):
        # normalize to Z ISO for LLMs
        return v.replace(tzinfo=None).isoformat() + "Z"
    if isinstance(v, uuid.UUID):
        return str(v)
    return v

def _rows_to_dicts(rows):
    out = []
    for r in rows:
        d = dict(r)
        for k, v in d.items():
            d[k] = _iso(v)
        out.append(d)
    return out

def _qlog(cur, sql: str, params: tuple, trace_id: str | None, tag: str):
    """Log SQL query using mogrify when TRACE_SQL is enabled."""
    if not TRACE_SQL:
        return
    try:
        query_str = cur.mogrify(sql, params).decode("utf-8")
        # Truncate to 1000 chars
        if len(query_str) > 1000:
            query_str = query_str[:1000] + "..."
        log.info(f"[ask:{trace_id}] SQL [{tag}]: {query_str}")
    except Exception as e:
        log.warning(f"[ask:{trace_id}] SQL log failed [{tag}]: {e}")

# ---------- Tool implementations (DB) ----------

def _get_user_id(cur, user_email: str, trace_id: str | None = None):
    sql = "SELECT id FROM users WHERE email=%s"
    params = (user_email,)
    _qlog(cur, sql, params, trace_id, "get_user_id")
    cur.execute(sql, params)
    row = cur.fetchone()
    return row["id"] if row else None

def tool_search_messages(conn, *, user_email: str, q: str, limit: int = 10, trace_id: str | None = None):
    log.info(f"[ask:{trace_id}] tool: search_messages q={q!r} limit={limit}")
    with conn.cursor(cursor_factory=extras.DictCursor) as cur:
        uid = _get_user_id(cur, user_email, trace_id)
        if not uid: 
            log.warning(f"[ask:{trace_id}] user not found: {user_email}")
            return []
        try:
            cur.execute("SET pg_trgm.similarity_threshold = 0.25")
            sql = """
                SELECT m.id, m.thread_id, m.subject, m.sender_email, m.sender_name,
                       m.sent_at, m.is_read,
                       CASE WHEN length(m.plain_text)>160 THEN substr(m.plain_text,1,160)||'…'
                            ELSE m.plain_text END AS preview
                FROM messages m
                JOIN threads t ON t.id = m.thread_id
                WHERE t.user_id=%s
                  AND (
                        similarity(t.normalized_subject, lower(%s)) >= 0.25
                     OR m.plain_text ILIKE '%%'||%s||'%%'
                     OR m.subject     ILIKE '%%'||%s||'%%'
                  )
                ORDER BY m.sent_at DESC NULLS LAST
                LIMIT %s
            """
            params = (uid, q, q, q, limit)
            _qlog(cur, sql, params, trace_id, "search_messages")
            cur.execute(sql, params)
        except Exception as e:
            # fallback (no pg_trgm)
            log.info(f"[ask:{trace_id}] search_messages fallback (no pg_trgm): {e}")
            sql = """
                SELECT m.id, m.thread_id, m.subject, m.sender_email, m.sender_name,
                       m.sent_at, m.is_read,
                       CASE WHEN length(m.plain_text)>160 THEN substr(m.plain_text,1,160)||'…'
                            ELSE m.plain_text END AS preview
                FROM messages m
                JOIN threads t ON t.id = m.thread_id
                WHERE t.user_id=%s
                  AND (
                        m.plain_text ILIKE '%%'||%s||'%%'
                     OR m.subject     ILIKE '%%'||%s||'%%'
                  )
                ORDER BY m.sent_at DESC NULLS LAST
                LIMIT %s
            """
            params = (uid, q, q, limit)
            _qlog(cur, sql, params, trace_id, "search_messages_fallback")
            cur.execute(sql, params)
        return _rows_to_dicts(cur.fetchall())

def tool_list_thread_messages(conn, *, thread_id: str, limit: int = 50, trace_id: str | None = None):
    log.info(f"[ask:{trace_id}] tool: list_thread_messages thread_id={thread_id} limit={limit}")
    import uuid
    # Validate the thread_id before hitting SQL
    try:
        uuid.UUID(str(thread_id))
    except Exception:
        raise ValueError(f"Invalid thread_id (not a UUID): {thread_id!r}")

    with conn.cursor(cursor_factory=extras.DictCursor) as cur:
        sql = """
            SELECT id, thread_id, subject, sender_email, sender_name,
                   sent_at, is_read, plain_text AS body
            FROM messages
            WHERE thread_id=%s
            ORDER BY sent_at ASC NULLS LAST, created_at ASC
            LIMIT %s
        """
        params = (thread_id, limit)
        _qlog(cur, sql, params, trace_id, "list_thread_messages")
        cur.execute(sql, params)
        return _rows_to_dicts(cur.fetchall())


def tool_list_threads(conn, *, user_email: str, unread_only: bool = False, limit: int = 50, trace_id: str | None = None):
    log.info(f"[ask:{trace_id}] tool: list_threads user={user_email} unread_only={unread_only} limit={limit}")
    with conn.cursor(cursor_factory=extras.DictCursor) as cur:
        uid = _get_user_id(cur, user_email, trace_id)
        if not uid: 
            log.warning(f"[ask:{trace_id}] user not found: {user_email}")
            return []
        sql = """
            SELECT id, subject, unread_count, last_message_at
            FROM threads
            WHERE user_id=%s
        """
        params = [uid]
        if unread_only:
            sql += " AND unread_count > 0"
        sql += " ORDER BY last_message_at DESC NULLS LAST, created_at DESC LIMIT %s"
        params.append(limit)
        _qlog(cur, sql, tuple(params), trace_id, "list_threads")
        cur.execute(sql, params)
        return _rows_to_dicts(cur.fetchall())

def tool_get_message(conn, *, message_id: str, trace_id: str | None = None):
    log.info(f"[ask:{trace_id}] tool: get_message message_id={message_id}")
    with conn.cursor(cursor_factory=extras.DictCursor) as cur:
        sql = """
            SELECT id, thread_id, subject, sender_email, sender_name,
                   sent_at, is_read, plain_text AS body
            FROM messages
            WHERE id=%s
        """
        params = (message_id,)
        _qlog(cur, sql, params, trace_id, "get_message")
        cur.execute(sql, params)
        row = cur.fetchone()
        return dict(row) if row else None

def tool_patch_message(conn, *, message_id: str, is_read=None, is_starred=None, trace_id: str | None = None):
    log.info(f"[ask:{trace_id}] tool: patch_message message_id={message_id} is_read={is_read} is_starred={is_starred}")
    if is_read is None and is_starred is None:
        return {"error":"nothing to update"}
    sets, vals = [], []
    if is_read is not None:
        sets.append("is_read=%s"); vals.append(is_read)
    if is_starred is not None:
        sets.append("is_starred=%s"); vals.append(is_starred)
    vals.append(message_id)
    with conn.cursor(cursor_factory=extras.DictCursor) as cur:
        sql = f"""
            UPDATE messages SET {', '.join(sets)}
            WHERE id=%s
            RETURNING id, thread_id, subject, sender_email, sender_name, sent_at, is_read, plain_text AS body
        """
        _qlog(cur, sql, tuple(vals), trace_id, "patch_message")
        cur.execute(sql, vals)
        row = cur.fetchone()
        return dict(row) if row else {"error":"message not found"}

# ---------- Planner (Groq) ----------

_PLANNER_MODEL = os.getenv("GROQ_PLANNER_MODEL", "llama-3.1-8b-instant")

# _SYSTEM = """You are a deterministic planner for an email assistant.
# You **do not** answer the user directly. You produce a JSON plan of tool calls.
# Rules:
# - Never invent UUIDs. If a thread_id or message_id is needed, call search_messages or list_threads first to discover real IDs.
# - Prefer: search_messages(user_email,q,limit) -> pick a relevant result -> list_thread_messages(thread_id,limit).
# - For questions like “Where is my hackathon today?”, search with q containing keywords (e.g., "hackathon", "venue", "check-in") and then read the latest message for details.
# - Keep plans short (<=2-3 steps) and use limit <= 10 unless user requests more.
# - Output JSON ONLY with fields: steps (array of {tool, args}), and optional notes (string).
# """
_SYSTEM = r"""
You are a deterministic JSON-only planner for an email assistant. You NEVER answer the user directly.
You produce a plan of tool calls and a short status line.

Hard rules:
- Output STRICT JSON. No prose outside JSON. No code fences.
- Never invent UUIDs. Discover real IDs first (search_messages or list_threads).
- Prefer the path:
  1) search_messages(user_email, q, limit<=10)
  2) list_thread_messages(thread_id, limit 1–3) to read the latest
- Keep limits small (≤10). Use the user’s keywords in q.
- If the user asks “unread” things, include list_threads(..., unread_only=true) first.
- Only include tools you genuinely need.

JSON schema (exact keys):
{
  "status_line": "≤80 chars present-tense update (e.g., 'Checking recent emails for venue details…')",
  "steps": [
    {"tool": "search_messages", "args": {"user_email":"...", "q":"...", "limit":10}},
    {"tool": "list_thread_messages", "args": {"thread_id":"<from previous result>", "limit":1}}
  ],
  "notes": "optional short rationale"
}

Allowed tools:
- search_messages(user_email, q, limit=10)
- list_thread_messages(thread_id, limit=50)
- list_threads(user_email, unread_only=false, limit=50)
- get_message(message_id)
- patch_message(message_id, is_read?, is_starred?)

Examples:

Input: {"user_email":"you@example.com","query":"Where is my hackathon today?"}
Output:
{
  "status_line": "Checking recent emails for venue and check-in details…",
  "steps": [
    {"tool":"search_messages","args":{"user_email":"you@example.com","q":"hackathon venue check-in","limit":10}},
    {"tool":"list_thread_messages","args":{"thread_id":"{from search_messages[0].thread_id}","limit":1}}
  ],
  "notes":"Read the latest organizer message for location/time."
}

Input: {"user_email":"you@example.com","query":"What unread emails do I have?"}
Output:
{
  "status_line":"Gathering your latest unread threads…",
  "steps":[
    {"tool":"list_threads","args":{"user_email":"you@example.com","unread_only":true,"limit":10}}
  ]
}
"""


# Allowed tools and arg schemas (for the LLM to see)
_TOOL_DOC = {
    "search_messages": {
        "args": {"user_email":"str", "q":"str", "limit":"int(optional, default 10)"},
        "returns": "[{id, thread_id, subject, sender_email, sender_name, sent_at, is_read, preview}]"
    },
    "list_thread_messages": {
        "args": {"thread_id":"str(uuid)", "limit":"int(optional, default 50)"},
        "returns": "[{id, subject, sender_email, sender_name, sent_at, is_read, body}] (ascending by time)"
    },
    "list_threads": {
        "args": {"user_email":"str","unread_only":"bool(optional)","limit":"int(optional, default 50)"},
        "returns": "[{id, subject, unread_count, last_message_at}]"
    },
    "get_message": {
        "args": {"message_id":"str(uuid)"},
        "returns": "{id, thread_id, subject, sender_email, sender_name, sent_at, is_read, body}"
    },
    "patch_message": {
        "args": {"message_id":"str(uuid)","is_read":"bool(optional)","is_starred":"bool(optional)"},
        "returns": "updated message or {error}"
    }
}

def _planner_prompt(user_email, query):
    return (
        _SYSTEM
        + "\n\n# Tools\n"
        + json.dumps(_TOOL_DOC, ensure_ascii=False)
        + "\n\n# User Query\n"
        + json.dumps({"user_email": user_email, "query": query}, ensure_ascii=False)
        + "\n\n# Respond with JSON only:\n"
        + '{"steps":[{"tool":"...","args":{...}}], "notes":"optional"}'
    )

# --- replace run_groq_planner completely with this version ---
def run_groq_planner(*, user_email: str, query: str, trace_id: str | None = None):
    if Groq is None:
        raise RuntimeError("groq not installed in this image")

    client = Groq(api_key=os.getenv("GROQ_API_KEY"))
    system_and_user = _planner_prompt(user_email, query)

    log.info(f"[ask:{trace_id}] planner model={_PLANNER_MODEL} prompt_len={len(system_and_user)}")
    resp = client.chat.completions.create(
        model=_PLANNER_MODEL,
        temperature=0,
        response_format={"type": "json_object"},
        messages=[{"role": "user", "content": system_and_user}],
    )

    content = resp.choices[0].message.content if resp.choices else "{}"
    # Truncate to 1000 chars for logging
    content_preview = content[:1000] + ("..." if len(content) > 1000 else "")
    log.info(f"[ask:{trace_id}] planner raw JSON: {content_preview}")
    
    # ALWAYS define plan before we use it
    plan = {"steps": []}
    try:
        parsed = json.loads(content) if content else {}
        status = plan.get("status_line") or "Checking your inbox…"
        log.info(f"[planner] [ask:{trace_id}] status_line={status}")
        if isinstance(parsed, dict):
            plan = parsed
        else:
            plan = {"steps": [], "notes": "planner returned non-dict"}
    except Exception as e:
        log.warning(f"[ask:{trace_id}] bad JSON from planner: {e}")
        plan = {"steps": [], "notes": "planner returned non-JSON"}

    # -------- Execute steps and trace --------
    results = []
    conn = psycopg2.connect(os.getenv("DATABASE_URL"))
    conn.set_client_encoding("UTF8")

    try:
        for i, step in enumerate(plan.get("steps", []), start=1):
            name = (step or {}).get("tool")
            args = (step or {}).get("args", {}) or {}
            log.info(f"[ask:{trace_id}] tool {i}: {name} args={args}")

            if name == "list_thread_messages":
                tid = args.get("thread_id", "")
                if not _is_uuid(tid):
                    log.warning(f"[ask:{trace_id}] invalid thread_id from planner: {tid!r}. Auto-repair…")

                    # Try to pull a real thread_id from earlier search results
                    fixed_tid = None
                    for prev in reversed(results):
                        if prev.get("tool") == "search_messages":
                            out = prev.get("output") or []
                            if out:
                                cand = out[0].get("thread_id")
                                if _is_uuid(cand):
                                    fixed_tid = cand
                                    break

                    # If still missing, do a quick search with the same query
                    if not fixed_tid:
                        fallback = tool_search_messages(conn, user_email=user_email, q=query, limit=5, trace_id=trace_id)
                        if fallback:
                            cand = fallback[0].get("thread_id")
                            if _is_uuid(cand):
                                fixed_tid = cand

                    if not fixed_tid:
                        log.error(f"[ask:{trace_id}] could not repair thread_id; skipping step.")
                        results.append({"tool": name, "args": args, "output": {"error": "no valid thread_id"}})
                        continue

                    args["thread_id"] = fixed_tid
                    log.info(f"[ask:{trace_id}] repaired thread_id => {fixed_tid}")

                out = tool_list_thread_messages(conn, **args, trace_id=trace_id)

            elif name == "search_messages":
                out = tool_search_messages(conn, **args, trace_id=trace_id)

            elif name == "list_threads":
                out = tool_list_threads(conn, **args, trace_id=trace_id)

            elif name == "get_message":
                out = tool_get_message(conn, **args, trace_id=trace_id)

            elif name == "patch_message":
                out = tool_patch_message(conn, **args, trace_id=trace_id)

            else:
                out = {"error": f"unknown tool {name}"}

            # Log preview: first 5 rows with truncated body fields
            preview_out = out
            if isinstance(out, list):
                preview_out = [
                    {k: (v[:LOG_MAX_BODY] + "…") if (k in ("preview", "body", "plain_text")
                        and isinstance(v, str) and len(v) > LOG_MAX_BODY) else v
                     for k, v in row.items()}
                    for row in out[:5]
                ]
            
            row_count = len(out) if isinstance(out, list) else (1 if out else 0)
            preview_str = json.dumps(preview_out, ensure_ascii=False)[:600]
            log.info(f"[ask:{trace_id}] -> {name} returned {row_count} row(s), preview: {preview_str}")
            
            results.append({"tool": name, "args": args, "output": out})

        plan["tool_outputs"] = results
        return plan, {"raw_completion": content}

    finally:
        conn.close()

# api/letta/agent.py
import os
import json
import threading
import logging
from typing import Dict, Any, Optional
import re
try:
    from letta_client import Letta
except Exception:
    Letta = None  # allow the API to boot; we'll error lazily in _client()



LETTA_OUTPUT_SYSTEM = r"""
You are the final answer composer for an email assistant.
You ONLY use the tool context provided by the system. Do not guess beyond it.

Return STRICT JSON (no markdown fences) with the following keys:
{
  "answer_text": "Well-formatted Markdown for the UI (concise but polished). Include headings/bullets if helpful. Keep it factual and cite sources inline by message sender + time (not links).",
  "speak_text": "A longer, natural, impressive read-aloud version (2 to 5 sentences). Confident, helpful, judge-pleasing. Include the essential facts first, then one relevant helpful tip or next step.",
  "citations": [
    {"message_id":"...", "thread_id":"...", "snippet":"short quoted text from the email that supports the answer"}
  ]
}

Style:
- Lead with the answer (location/time/names), then 1 to 2 crisp supporting points.
- If the tool context shows multiple candidates, choose the most recent/relevant and say so.
- If nothing relevant was found, set:
  - "answer_text": "Sorry, I couldnt find that in your emails."
  - "speak_text": "I couldnt find anything about that in your inbox. Try different keywords or specify a sender?"
  - "citations": []
- Never include private reasoning or the entire raw context. Keep citations minimal (1 to 2).
"""










log = logging.getLogger("letta")

# ------------ Config (env) ------------
_HANDLE = os.getenv("LETTA_AGENT_HANDLE", "inbox-assistant")
_BASE_URL = os.getenv("LETTA_BASE_URL", "https://api.letta.com")
_API_KEY = os.getenv("LETTA_API_KEY", "")
_PERSIST_FILE = os.getenv("LETTA_AGENT_ID_FILE", "/app/data/letta_agent_id.txt")
_HUMAN_CORE = os.getenv(
    "LETTA_HUMAN_CONTEXT",
    "User is demoing an email assistant. Keep answers concise, factual, and cite the found messages."
)

# ------------ Globals ------------
_CLIENT: Optional[Letta] = None
_AGENT_ID: Optional[str] = None
_LOCK = threading.Lock()


# ------------ Client bootstrap (tolerant to SDK drift) ------------
def _client() -> Letta:
    """
    Create a Letta client that works with newer and older SDKs.
    Tries (token=), then (api_key=), then no key (SDK reads env).
    """
    global _CLIENT
    if _CLIENT:
        return _CLIENT

    if Letta is None:
        raise RuntimeError("letta_client is not installed in this image")

    key = _API_KEY or os.getenv("LETTA_API_KEY", "")
    base = _BASE_URL or os.getenv("LETTA_BASE_URL", "https://api.letta.com")

    for kwargs in (
        dict(token=key, base_url=base),    # newer SDKs
        dict(api_key=key, base_url=base),  # older SDKs
        dict(base_url=base),               # SDK pulls key from env
    ):
        try:
            _CLIENT = Letta(**kwargs)
            return _CLIENT
        except TypeError:
            continue

    raise RuntimeError("Could not initialize Letta client (signature changed?). "
                       "Check letta-client version and LETTA_API_KEY/LETTA_BASE_URL.")


# ------------ Agent ID persistence ------------
def _load_agent_id() -> Optional[str]:
    try:
        with open(_PERSIST_FILE, "r") as f:
            return (f.read() or "").strip() or None
    except Exception:
        return None


def _save_agent_id(agent_id: str) -> None:
    os.makedirs(os.path.dirname(_PERSIST_FILE), exist_ok=True)
    with open(_PERSIST_FILE, "w") as f:
        f.write(agent_id)


# ------------ Agent lifecycle ------------
def ensure_agent() -> str:
    """
    Ensure a single reusable agent exists.
    Order:
      1) reuse cached id from disk (if valid)
      2) lookup by name/handle
      3) create a new agent once and set human core-memory
    """
    global _AGENT_ID
    with _LOCK:
        if _AGENT_ID:
            return _AGENT_ID

        c = _client()

        # 1) cached id
        cached = _load_agent_id()
        if cached:
            try:
                c.agents.get(cached)
                _AGENT_ID = cached
                log.info(f"[letta] reuse cached agent: {_AGENT_ID}")
                return _AGENT_ID
            except Exception:
                log.info("[letta] cached agent id invalid; will search by name")

        # 2) lookup by name
        try:
            found = c.agents.list(name=_HANDLE)
            data = getattr(found, "data", None)
            if data:
                _AGENT_ID = data[0].id
                _save_agent_id(_AGENT_ID)
                log.info(f"[letta] reuse agent by handle '{_HANDLE}': {_AGENT_ID}")
                return _AGENT_ID
        except Exception as e:
            log.warning(f"[letta] agents.list(name={_HANDLE!r}) failed: {e}")

        # 3) create once
        created = c.agents.create(name=_HANDLE, description="Inbox assistant for emails")
        _AGENT_ID = created.id
        _save_agent_id(_AGENT_ID)
        log.info(f"[letta] created agent '{_HANDLE}': {_AGENT_ID}")

        # Set human core memory once so you can see it in the Letta console
        try:
            c.agents.core_memory.blocks.human.update(_AGENT_ID, content=_HUMAN_CORE)
            log.info("[letta] core memory (human) set")
        except Exception as e:
            log.warning(f"[letta] setting core memory failed: {e}")

        return _AGENT_ID


# ------------ Helpers ------------
def _extract_answer(resp: Any) -> str:
    """
    Try multiple response shapes to pull out the assistant's text.
    """
    # Newer SDKs often return a collection in resp.data (messages in order)
    try:
        data = getattr(resp, "data", None)
        if data:
            last = data[-1]
            content = getattr(last, "content", None) or getattr(last, "text", None)
            if isinstance(content, str):
                return content
            # sometimes content is a list of blocks
            if isinstance(content, list) and content and isinstance(content[0], dict):
                text_parts = [b.get("text") or b.get("content") for b in content if isinstance(b, dict)]
                text = " ".join([t for t in text_parts if isinstance(t, str)])
                if text:
                    return text
    except Exception:
        pass

    # Older SDKs occasionally expose a single message string
    msg = getattr(resp, "message", None)
    if isinstance(msg, str) and msg.strip():
        return msg

    # Fallback: dump JSON for debugging
    try:
        return json.dumps(resp, default=str)[:1000]
    except Exception:
        return "(no content)"




def _letta_last_text(resp) -> str:
    """
    Robustly extract the final assistant text from the letta_client response,
    across several SDK versions/shapes.
    """
    # object-style
    for attr in ("messages", "data"):
        msgs = getattr(resp, attr, None)
        if msgs:
            last = msgs[-1]
            # common string fields
            for k in ("content", "message", "text", "body"):
                val = getattr(last, k, None)
                if isinstance(val, str) and val.strip():
                    return val
            # dict-style inside objects
            if hasattr(last, "__dict__"):
                d = last.__dict__
                for k in ("content", "message", "text", "body"):
                    if isinstance(d.get(k), str) and d[k].strip():
                        return d[k]
            # list-of-segments style
            val = getattr(last, "content", None)
            if isinstance(val, list) and val:
                seg = val[0]
                if isinstance(seg, dict):
                    if isinstance(seg.get("text"), str):
                        return seg["text"]

    # dict-style response
    if isinstance(resp, dict):
        if isinstance(resp.get("message"), str):
            return resp["message"]
        data = resp.get("data")
        if isinstance(data, list) and data:
            last = data[-1]
            if isinstance(last, dict):
                for k in ("content", "message", "text"):
                    if isinstance(last.get(k), str):
                        return last[k]

    # fallback
    return str(resp)






_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.S)

def _extract_text_from_response_obj(resp) -> str:
    """
    Be liberal in what we accept: letta_client can expose .messages, .data,
    or a single .message/.content depending on version.
    """
    # Try .messages (list of message objects)
    msgs = getattr(resp, "messages", None) or getattr(resp, "data", None)
    if isinstance(msgs, list) and msgs:
        # take last assistant message-like thing
        for m in reversed(msgs):
            for attr in ("content", "message", "text"):
                v = getattr(m, attr, None)
                if isinstance(v, str) and v.strip():
                    return v
            # dict-like?
            if isinstance(m, dict):
                for k in ("content", "message", "text"):
                    if isinstance(m.get(k), str) and m[k].strip():
                        return m[k]
    # Try single fields
    for attr in ("content", "message", "text"):
        v = getattr(resp, attr, None)
        if isinstance(v, str) and v.strip():
            return v
    # Fallback to str()
    return str(resp)

def _coerce_json(s: str) -> dict | None:
    if not s:
        return None
    # direct parse
    try:
        return json.loads(s)
    except Exception:
        pass
    # fenced block
    m = _JSON_BLOCK_RE.search(s)
    if m:
        try:
            return json.loads(m.group(1))
        except Exception:
            pass
    # find first {...} with a crude heuristic
    start = s.find("{")
    end   = s.rfind("}")
    if start >= 0 and end > start:
        try:
            return json.loads(s[start:end+1])
        except Exception:
            return None
    return None

def ask_letta_with_context(user_email: str, user_query: str, planner_json: dict) -> dict:
    """
    Send two system msgs:
      1) Formatting spec (LETTA_OUTPUT_SYSTEM)
      2) Tool context (planner plan + tool outputs)
    Then the user message.
    Parse strict JSON if possible; else fallback to plain answer.
    """
    agent_id = ensure_agent()
    c = _client()

    msgs = [
        { "role": "system", "type": "message", "content": LETTA_OUTPUT_SYSTEM.strip() },
        { "role": "system", "type": "message",
          "content": "Tool context (plan + tool_outputs):\n" + json.dumps(planner_json, ensure_ascii=False) },
        { "role": "user", "type": "message",
          "content": f"{user_query}\n\n(user: {user_email})" }
    ]

    log.info(f"[letta] sending -> agent_id={agent_id} msgs={len(msgs)}")
    resp = c.agents.messages.create(agent_id=agent_id, messages=msgs)
    text = _extract_text_from_response_obj(resp)
    log.info(f"[letta] received <- preview={text[:160]!r}")

    parsed = _coerce_json(text)

    if isinstance(parsed, dict) and {"answer_text","speak_text","citations"} <= set(parsed.keys()):
        return parsed

    # --- Fallbacks: make it work even when JSON isn’t perfect ---
    # If the model returned nice markdown, treat it as answer_text.
    fallback = {
        "answer_text": text.strip() if text else "I couldn’t find anything relevant.",
        "speak_text":  None,
        "citations":   []
    }
    return fallback































# def ask_letta_with_context(user_email: str, user_query: str, planner_json: Dict[str, Any]) -> Dict[str, Any]:
#     """
#     Send a message to the *same* agent every time.
#     Adds (1) schema/system instructions and (2) tool context, then the user message.
#     Tries to parse JSON with {answer_text, speak_text, citations}; falls back gracefully.
#     """
#     agent_id = ensure_agent()
#     c = _client()

#     # 1) schema/instructions system message (the constant you added)
#     system_schema = {
#         "role": "system",
#         "type": "message",
#         "content": LETTA_OUTPUT_SYSTEM
#     }

#     # 2) tool/planner context system message
#     system_blob = {
#         "role": "system",
#         "type": "message",
#         "content": "TOOL_CONTEXT:\n" + json.dumps(planner_json, ensure_ascii=False)
#     }

#     # 3) user message
#     user_blob = {
#         "role": "user",
#         "type": "message",
#         "content": f"{user_query}\n\n(user: {user_email})"
#     }

#     resp = c.agents.messages.create(
#         agent_id=agent_id,
#         messages=[system_schema, system_blob, user_blob]
#     )

#     raw = _letta_last_text(resp)

#     # Try to parse the JSON per LETTA_OUTPUT_SYSTEM contract
#     answer_text = raw
#     speak_text = None
#     citations = []
#     try:
#         payload = json.loads(raw)
#         if isinstance(payload, dict):
#             answer_text = payload.get("answer_text") or payload.get("answer") or raw
#             speak_text = payload.get("speak_text")
#             citations = payload.get("citations") or []
#     except Exception:
#         # fine—Letta replied with plain text
#         pass

#     return {
#         "answer": answer_text,
#         "speak_text": speak_text,
#         "citations": citations,
#         "raw": raw,  # handy for debugging in logs if you want
#     }












# ------------ Public send ------------
# def ask_letta_with_context(
#     user_email: str,
#     user_query: str,
#     planner_json: Dict[str, Any],
#     trace_id: Optional[str] = None,       # accepted for logging parity (ignored here)
#     extra_context: Optional[str] = None,  # accepted to keep callers flexible (ignored here)
# ) -> Dict[str, str]:
#     """
#     Send a message to the same agent every time so conversation memory persists.
#     We prepend the planner/tool outputs as a system message, then send the user's query.
#     """
#     agent_id = ensure_agent()
#     c = _client()

#     system_blob = {
#         "role": "system",
#         "type": "message",
#         "content": "Tool context (planner & tool_outputs):\n" + json.dumps(planner_json, ensure_ascii=False)
#     }
#     user_blob = {
#         "role": "user",
#         "type": "message",
#         "content": f"{user_query}\n\n(user: {user_email})"
#     }

#     log.info(f"[letta] sending -> agent_id={agent_id} msgs=2")
#     resp = c.agents.messages.create(agent_id=agent_id, messages=[system_blob, user_blob])

#     answer = _extract_answer(resp)
#     log.info(f"[letta] received <- preview={answer[:180]!r}")
#     return {"answer": answer}

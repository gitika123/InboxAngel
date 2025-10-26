-- Minimal Postgres schema for Email Voice Assistant (base)
-- One file, no views, no fancy grouping. Safe to run as init.

-- Extensions
CREATE EXTENSION IF NOT EXISTS pgcrypto;   -- gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS pg_trgm;    -- trigram index for fuzzy subject

-- USERS
CREATE TABLE IF NOT EXISTS users (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  email TEXT UNIQUE NOT NULL,
  display_name TEXT,
  tz TEXT DEFAULT 'America/Los_Angeles',
  created_at TIMESTAMPTZ DEFAULT now()
);

-- THREADS (gmail-style conversation buckets)
CREATE TABLE IF NOT EXISTS threads (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  subject TEXT NOT NULL,
  -- strip Re:/Fwd:/Fw:/Aw: etc. and lowercase for easier grouping/search
  normalized_subject TEXT GENERATED ALWAYS AS (
    regexp_replace(lower(subject), '^\s*((re|fwd?|aw)\s*:\s*)+', '', 'gi')
  ) STORED,
  last_message_at TIMESTAMPTZ,
  unread_count INT DEFAULT 0,
  labels TEXT[] DEFAULT '{}',
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_threads_user_time
  ON threads(user_id, last_message_at DESC);

CREATE INDEX IF NOT EXISTS idx_threads_subject_trgm
  ON threads USING GIN (normalized_subject gin_trgm_ops);

-- MESSAGES (one per email)
-- MESSAGES (one per email)
CREATE TABLE IF NOT EXISTS messages (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  thread_id UUID NOT NULL REFERENCES threads(id) ON DELETE CASCADE,
  user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,

  message_rfc822_id TEXT,                  -- optional native Message-ID
  sender_email TEXT,
  sender_name TEXT,

  sent_at TIMESTAMPTZ,
  received_at TIMESTAMPTZ,

  subject TEXT,                            -- may mirror thread subject
  plain_text TEXT NOT NULL,                -- normalized body text (used for chunks)
  html TEXT,                               -- optional raw HTML

  is_read BOOLEAN DEFAULT FALSE,
  is_starred BOOLEAN DEFAULT FALSE,
  labels TEXT[] DEFAULT '{}',

  in_reply_to TEXT,
  ref_ids TEXT[],                          -- from the RFC "References:" header (optional)

  created_at TIMESTAMPTZ DEFAULT now(),

  -- prevent dupes if Message-ID is present (nulls allowed multiple times)
  UNIQUE (message_rfc822_id)
);

CREATE INDEX IF NOT EXISTS idx_messages_thread_time
  ON messages(thread_id, sent_at DESC);

CREATE INDEX IF NOT EXISTS idx_messages_sender_time
  ON messages(sender_email, sent_at DESC);


-- MESSAGE_RECIPIENTS (normalized To/Cc/Bcc). Optional to populate.
CREATE TABLE IF NOT EXISTS message_recipients (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  message_id UUID NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
  email TEXT NOT NULL,
  name  TEXT,
  role  TEXT NOT NULL CHECK (role IN ('to','cc','bcc')),
  created_at TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_msgrec_msg   ON message_recipients(message_id);
CREATE INDEX IF NOT EXISTS idx_msgrec_email ON message_recipients(lower(email));
CREATE INDEX IF NOT EXISTS idx_msgrec_role  ON message_recipients(role);

-- avoid exact duplicates per message/role/email (case-insensitive)
CREATE UNIQUE INDEX IF NOT EXISTS uq_msgrec_msg_role_email
  ON message_recipients(message_id, role, lower(email));

-- MESSAGE_CHUNKS (anchors for embeddings + exact citation spans)
CREATE TABLE IF NOT EXISTS message_chunks (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  message_id UUID NOT NULL REFERENCES messages(id) ON DELETE CASCADE,
  chunk_index INT NOT NULL,                -- 0,1,2...
  char_start INT NOT NULL,                 -- offsets within messages.plain_text
  char_end   INT NOT NULL,
  sha256 TEXT,                             -- optional content hash for idempotency
  created_at TIMESTAMPTZ DEFAULT now(),
  CONSTRAINT ck_chunk_bounds CHECK (char_end >= char_start)
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_chunks_msg_idx
  ON message_chunks(message_id, chunk_index);

-- ---------- Maintenance: keep thread metadata synced ----------

CREATE OR REPLACE FUNCTION recompute_thread_metadata() RETURNS TRIGGER AS $$
DECLARE
  v_thread UUID := COALESCE(NEW.thread_id, OLD.thread_id);
BEGIN
  UPDATE threads t
  SET
    last_message_at = sub.max_sent,
    unread_count    = sub.unread
  FROM (
    SELECT
      thread_id,
      MAX(sent_at) AS max_sent,
      COUNT(*) FILTER (WHERE is_read = FALSE) AS unread
    FROM messages
    WHERE thread_id = v_thread
    GROUP BY thread_id
  ) AS sub
  WHERE t.id = sub.thread_id;

  RETURN NULL;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_messages_recompute_insert ON messages;
CREATE TRIGGER trg_messages_recompute_insert
AFTER INSERT ON messages
FOR EACH ROW EXECUTE FUNCTION recompute_thread_metadata();

DROP TRIGGER IF EXISTS trg_messages_recompute_update ON messages;
CREATE TRIGGER trg_messages_recompute_update
AFTER UPDATE OF is_read, sent_at, thread_id ON messages
FOR EACH ROW EXECUTE FUNCTION recompute_thread_metadata();

DROP TRIGGER IF EXISTS trg_messages_recompute_delete ON messages;
CREATE TRIGGER trg_messages_recompute_delete
AFTER DELETE ON messages
FOR EACH ROW EXECUTE FUNCTION recompute_thread_metadata();

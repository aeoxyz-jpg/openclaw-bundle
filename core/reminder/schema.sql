-- reminder skill storage. One sqlite db file, two tables.
--
-- Reuses expense-tracker's pattern: deterministic scripts do ALL writes; the model
-- only extracts intent. Soft delete via deleted_at. ack is the core legal write (§4).
--
-- DB path MUST be a local, non-iCloud path (iCloud corrupts sqlite — hard constraint).

PRAGMA journal_mode = WAL;

-- A reminder definition: recurring (daily) or one-off (due on a date).
CREATE TABLE IF NOT EXISTS reminders (
  id          INTEGER PRIMARY KEY,
  text        TEXT NOT NULL,
  kind        TEXT NOT NULL CHECK(kind IN ('recurring', 'oneoff')),
  schedule    TEXT,                    -- recurring: 'daily' (extensible); oneoff: NULL
  due_at      TEXT,                    -- oneoff: ISO date; recurring: NULL
  created_at  TEXT NOT NULL,
  deleted_at  TEXT                     -- ISO8601; NULL = active (soft delete)
);

-- Acks: one row per (reminder, day) marking it done. The core legal write.
CREATE TABLE IF NOT EXISTS acks (
  id           INTEGER PRIMARY KEY,
  reminder_id  INTEGER NOT NULL,
  ack_date     TEXT NOT NULL,          -- YYYY-MM-DD
  created_at   TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_reminders_active ON reminders(kind) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_acks_lookup ON acks(reminder_id, ack_date);

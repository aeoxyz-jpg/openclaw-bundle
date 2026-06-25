-- kanban skill storage. Single sqlite db file (kanban.db), one table.
--
-- Reuses expense-tracker's pattern: deterministic scripts do ALL writes; the
-- model only extracts intent, never builds SQL. Soft delete via deleted_at.
--
-- DB path MUST be a local, non-iCloud path (iCloud corrupts sqlite — hard constraint).
-- Apply with: sqlite3 <db_path> < schema.sql   (idempotent; safe to re-run)

PRAGMA journal_mode = WAL;

-- col avoids the SQL keyword "column". Fixed 4 lanes; cards sort by created_at/id.
CREATE TABLE IF NOT EXISTS cards (
  id          INTEGER PRIMARY KEY,
  title       TEXT NOT NULL,
  col         TEXT NOT NULL CHECK(col IN ('backlog','todo','doing','done')),
  note        TEXT,
  created_at  TEXT NOT NULL,            -- ISO8601 insert timestamp
  moved_at    TEXT,                     -- ISO8601 last move between cols
  deleted_at  TEXT                      -- ISO8601; NULL = active (soft delete)
);

CREATE INDEX IF NOT EXISTS idx_cards_active ON cards(col) WHERE deleted_at IS NULL;

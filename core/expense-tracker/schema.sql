-- expense-tracker storage schema.
-- One sqlite db file, two tables (expenses, mileage), USD hardcoded.
--
-- Load-bearing wall: deterministic scripts do ALL arithmetic/validation/writes.
-- The model never writes here and never computes stored values.
--
-- Integer-only storage: money in cents, distance in tenths of a mile. No floats stored.
-- Soft delete via deleted_at (NULL = active). Type integrity enforced by CHECK constraints.
--
-- Apply with: sqlite3 <db_path> < schema.sql   (idempotent; safe to re-run)
-- DB path MUST be a local, non-iCloud path (iCloud sync corrupts sqlite — hard constraint).

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- Expenses: pure ledger of money spent. No tax, no reimbursement math.
CREATE TABLE IF NOT EXISTS expenses (
  id            INTEGER PRIMARY KEY,
  amount_cents  INTEGER NOT NULL CHECK(amount_cents > 0),    -- USD cents; script-computed only
  category      TEXT,                                        -- free text, no controlled vocabulary
  note          TEXT,                                        -- merchant / description
  occurred_at   TEXT,                                        -- ISO8601 date the expense happened
  created_at    TEXT NOT NULL,                               -- ISO8601 insert timestamp
  deleted_at    TEXT,                                        -- ISO8601; NULL = active (soft delete)
  source        TEXT NOT NULL CHECK(source IN ('text','voice','receipt')),
  confidence    REAL CHECK(confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
  needs_review  INTEGER NOT NULL DEFAULT 0 CHECK(needs_review IN (0,1)),
  receipt_path  TEXT                                         -- relative path to receipt image (Phase 2)
);

-- Mileage: manually reported trips. Distance in tenths of a mile (23.4 mi -> 234).
-- No receipt source: mileage is never auto-captured (OpenClaw is not a telematics source).
CREATE TABLE IF NOT EXISTS mileage (
  id              INTEGER PRIMARY KEY,
  distance_tenths INTEGER NOT NULL CHECK(distance_tenths > 0),  -- tenths of a mile; script-computed
  category        TEXT,                                         -- purpose tag, e.g. business / personal
  note            TEXT,
  occurred_at     TEXT,
  created_at      TEXT NOT NULL,
  deleted_at      TEXT,
  source          TEXT NOT NULL CHECK(source IN ('text','voice')),
  confidence      REAL CHECK(confidence IS NULL OR (confidence >= 0 AND confidence <= 1)),
  needs_review    INTEGER NOT NULL DEFAULT 0 CHECK(needs_review IN (0,1))
);

-- Query path filters active rows by date window; partial indexes keep aggregates cheap.
CREATE INDEX IF NOT EXISTS idx_expenses_active ON expenses(occurred_at) WHERE deleted_at IS NULL;
CREATE INDEX IF NOT EXISTS idx_mileage_active  ON mileage(occurred_at)  WHERE deleted_at IS NULL;

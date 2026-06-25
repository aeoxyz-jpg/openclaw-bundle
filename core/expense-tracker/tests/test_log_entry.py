import os
import sys
import sqlite3
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import initdb
import log_entry


def row(**kw):
    base = dict(amount_cents=2340, category="food", note="lunch",
                occurred_at="2026-06-22", source="text", confidence=0.9, needs_review=0)
    base.update(kw)
    return base


class TestLogEntry(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.db = os.path.join(self._d.name, "ledger.db")
        initdb.init_db(self.db)
        self.con = sqlite3.connect(self.db)

    def tearDown(self):
        self.con.close()
        self._d.cleanup()

    def test_writes_expense_and_returns_id(self):
        res = log_entry.log_entry(self.con, "expense", row())
        self.assertIsInstance(res["id"], int)
        got = self.con.execute(
            "SELECT amount_cents, source FROM expenses WHERE id=?", (res["id"],)).fetchone()
        self.assertEqual(got[0], 2340)
        self.assertEqual(got[1], "text")

    def test_created_at_backfilled(self):
        res = log_entry.log_entry(self.con, "expense", row())
        ca = self.con.execute(
            "SELECT created_at FROM expenses WHERE id=?", (res["id"],)).fetchone()[0]
        self.assertTrue(ca)

    def test_receipt_mentions_amount(self):
        res = log_entry.log_entry(self.con, "expense", row(amount_cents=2340))
        self.assertIn("23.40", res["receipt"])

    def test_needs_review_persisted(self):
        res = log_entry.log_entry(self.con, "expense", row(needs_review=1))
        nr = self.con.execute(
            "SELECT needs_review FROM expenses WHERE id=?", (res["id"],)).fetchone()[0]
        self.assertEqual(nr, 1)


if __name__ == "__main__":
    unittest.main()

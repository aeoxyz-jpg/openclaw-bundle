import os
import sys
import sqlite3
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import initdb
import edit


class TestEdit(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.db = os.path.join(self._d.name, "ledger.db")
        initdb.init_db(self.db)
        self.con = sqlite3.connect(self.db)

    def tearDown(self):
        self.con.close()
        self._d.cleanup()

    def ins_expense(self, amount_cents, needs_review=0, deleted_at=None):
        cur = self.con.execute(
            "INSERT INTO expenses(amount_cents,category,note,occurred_at,created_at,source,confidence,needs_review,deleted_at) "
            "VALUES (?,?,?,?,?,?,?,?,?)",
            (amount_cents, "food", "x", "2026-06-23", "2026-06-23T00:00:00", "text", 0.5, needs_review, deleted_at))
        self.con.commit()
        return cur.lastrowid

    def ins_mileage(self, distance_tenths, needs_review=0):
        cur = self.con.execute(
            "INSERT INTO mileage(distance_tenths,category,note,occurred_at,created_at,source,confidence,needs_review) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (distance_tenths, "business", "y", "2026-06-23", "2026-06-23T00:00:00", "text", 0.5, needs_review))
        self.con.commit()
        return cur.lastrowid

    # --- list_review ---
    def test_list_returns_only_flagged(self):
        self.ins_expense(1000, needs_review=1)
        self.ins_expense(2000, needs_review=0)
        rows = edit.list_review(self.con)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["kind"], "expense")

    def test_list_includes_both_kinds(self):
        self.ins_expense(1000, needs_review=1)
        self.ins_mileage(234, needs_review=1)
        kinds = {r["kind"] for r in edit.list_review(self.con)}
        self.assertEqual(kinds, {"expense", "mileage"})

    def test_list_excludes_soft_deleted(self):
        self.ins_expense(1000, needs_review=1, deleted_at="2026-06-23T10:00:00")
        self.assertEqual(edit.list_review(self.con), [])

    # --- edit_entry ---
    def test_edit_updates_amount_and_clears_review(self):
        eid = self.ins_expense(1000, needs_review=1)
        edit.edit_entry(self.con, "expense", eid, {"amount_cents": 3500, "category": "food",
                                                   "note": "fixed", "occurred_at": "2026-06-23"})
        amt, nr = self.con.execute(
            "SELECT amount_cents, needs_review FROM expenses WHERE id=?", (eid,)).fetchone()
        self.assertEqual(amt, 3500)
        self.assertEqual(nr, 0)

    def test_edit_does_not_touch_other_rows(self):
        keep = self.ins_expense(1000, needs_review=1)
        target = self.ins_expense(2000, needs_review=1)
        edit.edit_entry(self.con, "expense", target, {"amount_cents": 9999, "category": None,
                                                      "note": None, "occurred_at": "2026-06-23"})
        amt = self.con.execute("SELECT amount_cents FROM expenses WHERE id=?", (keep,)).fetchone()[0]
        self.assertEqual(amt, 1000)

    def test_edit_mileage(self):
        mid = self.ins_mileage(234, needs_review=1)
        edit.edit_entry(self.con, "mileage", mid, {"distance_tenths": 500, "category": "business",
                                                   "note": None, "occurred_at": "2026-06-23"})
        dist = self.con.execute("SELECT distance_tenths FROM mileage WHERE id=?", (mid,)).fetchone()[0]
        self.assertEqual(dist, 500)

    def test_edit_nonexistent_raises(self):
        with self.assertRaises(ValueError):
            edit.edit_entry(self.con, "expense", 999, {"amount_cents": 100, "category": None,
                                                       "note": None, "occurred_at": "2026-06-23"})


if __name__ == "__main__":
    unittest.main()

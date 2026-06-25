import os
import sys
import sqlite3
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import initdb
import prepare
import log_entry

NOW = "2026-06-23T10:00:00"


def mnorm(**kw):
    base = dict(kind="mileage", value=23.4, category="business", note="客户",
                occurred_at="2026-06-22", confidence=0.9, needs_clarification=False)
    base.update(kw)
    return base


class TestPrepareMileage(unittest.TestCase):
    def test_distance_converted_to_tenths(self):
        r = prepare.prepare(mnorm(value=23.4), NOW)
        self.assertEqual(r["row"]["distance_tenths"], 234)

    def test_rounding_half_up(self):
        # 23.45 * 10 = 234.5 -> 235
        r = prepare.prepare(mnorm(value=23.45), NOW)
        self.assertEqual(r["row"]["distance_tenths"], 235)

    def test_always_needs_readback(self):
        r = prepare.prepare(mnorm(value=1.0), NOW)
        self.assertEqual(r["status"], "needs_readback")
        self.assertTrue(r["readback"])

    def test_row_has_no_amount_or_receipt_path(self):
        r = prepare.prepare(mnorm(value=5.0), NOW)
        self.assertNotIn("amount_cents", r["row"])
        self.assertNotIn("receipt_path", r["row"])

    def test_negative_distance_invalid(self):
        r = prepare.prepare(mnorm(value=-5.0), NOW)
        self.assertEqual(r["status"], "invalid")

    def test_readback_omits_none_category(self):
        r = prepare.prepare(mnorm(value=5.0, category=None), NOW)
        self.assertNotIn("None", r["readback"])


class TestLogEntryMileage(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.db = os.path.join(self._d.name, "ledger.db")
        initdb.init_db(self.db)
        self.con = sqlite3.connect(self.db)

    def tearDown(self):
        self.con.close()
        self._d.cleanup()

    def _row(self, **kw):
        base = dict(distance_tenths=234, category="business", note="客户",
                    occurred_at="2026-06-22", source="text", confidence=0.9, needs_review=0)
        base.update(kw)
        return base

    def test_writes_mileage(self):
        res = log_entry.log_entry(self.con, "mileage", self._row())
        got = self.con.execute(
            "SELECT distance_tenths, source FROM mileage WHERE id=?", (res["id"],)).fetchone()
        self.assertEqual(got[0], 234)
        self.assertEqual(got[1], "text")

    def test_receipt_mentions_miles(self):
        res = log_entry.log_entry(self.con, "mileage", self._row(distance_tenths=234))
        self.assertIn("23.4", res["receipt"])


if __name__ == "__main__":
    unittest.main()

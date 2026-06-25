import os
import sys
import sqlite3
import tempfile
import unittest
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import initdb
import query

NOW = "2026-06-23T10:00:00"
TODAY = date(2026, 6, 23)
WEEK_START = TODAY - timedelta(days=TODAY.weekday())
MONTH_START = TODAY.replace(day=1)


class TestQuery(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.db = os.path.join(self._d.name, "ledger.db")
        initdb.init_db(self.db)
        self.con = sqlite3.connect(self.db)

    def tearDown(self):
        self.con.close()
        self._d.cleanup()

    def ins(self, occurred_at, amount_cents, category=None, deleted_at=None):
        self.con.execute(
            "INSERT INTO expenses(amount_cents,category,occurred_at,created_at,source,deleted_at) "
            "VALUES (?,?,?,?,?,?)",
            (amount_cents, category, occurred_at, "2026-06-23T00:00:00", "text", deleted_at))
        self.con.commit()

    def test_today_sums_and_excludes_other_days(self):
        self.ins("2026-06-23", 1000)
        self.ins("2026-06-23", 500)
        self.ins("2026-01-15", 9999)
        r = query.query(self.con, "today", NOW)
        self.assertEqual(r["total_cents"], 1500)
        self.assertEqual(r["count"], 2)

    def test_week_boundary(self):
        self.ins(WEEK_START.isoformat(), 2000)
        self.ins((WEEK_START - timedelta(days=1)).isoformat(), 3000)
        r = query.query(self.con, "week", NOW)
        self.assertEqual(r["total_cents"], 2000)
        self.assertEqual(r["count"], 1)

    def test_month_boundary(self):
        self.ins(MONTH_START.isoformat(), 4000)
        self.ins((MONTH_START - timedelta(days=1)).isoformat(), 5000)
        r = query.query(self.con, "month", NOW)
        self.assertEqual(r["total_cents"], 4000)
        self.assertEqual(r["count"], 1)

    def test_category_filter(self):
        self.ins("2026-06-23", 1000, "food")
        self.ins("2026-06-23", 2000, "gas")
        r = query.query(self.con, "today", NOW, category="food")
        self.assertEqual(r["total_cents"], 1000)
        self.assertEqual(r["count"], 1)

    def test_excludes_soft_deleted(self):
        self.ins("2026-06-23", 1000)
        self.ins("2026-06-23", 7777, deleted_at="2026-06-23T11:00:00")
        r = query.query(self.con, "today", NOW)
        self.assertEqual(r["total_cents"], 1000)
        self.assertEqual(r["count"], 1)

    def test_recent_ordered_and_limited(self):
        for i in range(6):
            self.ins((TODAY - timedelta(days=i)).isoformat(), 100 + i)
        r = query.query(self.con, "month", NOW)
        self.assertEqual(len(r["recent"]), 5)
        self.assertEqual(r["recent"][0]["occurred_at"], TODAY.isoformat())


if __name__ == "__main__":
    unittest.main()

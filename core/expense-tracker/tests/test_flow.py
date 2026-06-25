import os
import sys
import sqlite3
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import normalize
import log_entry
import initdb
import flow

NOW = "2026-06-23T10:00:00"


def fake_resp(**fields):
    base = dict(kind="expense", value=12.5, category="food", note="lunch",
                occurred_at="2026-06-22", confidence=0.9, needs_clarification=False)
    base.update(fields)
    import json
    return {"response": json.dumps(base)}


class TestExtract(unittest.TestCase):
    def test_chains_normalize_and_prepare(self):
        with mock.patch.object(normalize, "_http_post", return_value=fake_resp(value=12.5)):
            r = flow.extract("lunch 12.5", NOW)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["row"]["amount_cents"], 1250)
        self.assertEqual(r["row"]["source"], "text")  # injected by prepare, not the model

    def test_large_expense_needs_readback(self):
        with mock.patch.object(normalize, "_http_post", return_value=fake_resp(value=80.0)):
            r = flow.extract("dinner 80", NOW)
        self.assertEqual(r["status"], "needs_readback")
        self.assertTrue(r["readback"])

    def test_clarification_yields_no_row(self):
        with mock.patch.object(normalize, "_http_post", return_value={"response": "huh?"}):
            r = flow.extract("???", NOW)
        self.assertEqual(r["status"], "needs_clarification")
        self.assertIsNone(r["row"])


class TestEndToEnd(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.db = os.path.join(self._d.name, "ledger.db")
        initdb.init_db(self.db)
        self.con = sqlite3.connect(self.db)

    def tearDown(self):
        self.con.close()
        self._d.cleanup()

    def _count(self):
        return self.con.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]

    def test_confirmed_large_expense_writes_same_row(self):
        with mock.patch.object(normalize, "_http_post", return_value=fake_resp(value=80.0)):
            r = flow.extract("dinner 80", NOW)
        # agent reads back, user confirms -> commit the SAME prepared row
        res = log_entry.log_entry(self.con, r["kind"], r["row"])
        got = self.con.execute(
            "SELECT amount_cents FROM expenses WHERE id=?", (res["id"],)).fetchone()
        self.assertEqual(got[0], 8000)

    def test_clarification_writes_nothing(self):
        with mock.patch.object(normalize, "_http_post", return_value={"response": "huh?"}):
            r = flow.extract("???", NOW)
        self.assertEqual(r["status"], "needs_clarification")
        self.assertEqual(self._count(), 0)


if __name__ == "__main__":
    unittest.main()

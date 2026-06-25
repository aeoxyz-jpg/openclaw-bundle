import os
import sys
import sqlite3
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import initdb


class TestInitDb(unittest.TestCase):
    def test_creates_both_tables(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "ledger.db")
            initdb.init_db(db)
            con = sqlite3.connect(db)
            tables = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            con.close()
            self.assertIn("expenses", tables)
            self.assertIn("mileage", tables)

    def test_rejects_icloud_path(self):
        bad = os.path.expanduser("~/Library/Mobile Documents/ledger.db")
        with self.assertRaises(ValueError):
            initdb.init_db(bad)
        self.assertFalse(os.path.exists(bad))


if __name__ == "__main__":
    unittest.main()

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
            db = os.path.join(d, "reminder.db")
            initdb.init_db(db)
            con = sqlite3.connect(db)
            tables = {r[0] for r in con.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            con.close()
            self.assertIn("reminders", tables)
            self.assertIn("acks", tables)

    def test_rejects_icloud_path(self):
        with self.assertRaises(ValueError):
            initdb.init_db(os.path.expanduser("~/Library/Mobile Documents/r.db"))


if __name__ == "__main__":
    unittest.main()

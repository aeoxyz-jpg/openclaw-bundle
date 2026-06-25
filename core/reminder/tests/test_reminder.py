import os
import sys
import sqlite3
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import initdb
import store
import query

NOW = "2026-06-24T10:00:00"
TODAY = "2026-06-24"
TOMORROW = "2026-06-25"


class TestReminder(unittest.TestCase):
    def setUp(self):
        self._d = tempfile.TemporaryDirectory()
        self.db = os.path.join(self._d.name, "reminder.db")
        initdb.init_db(self.db)
        self.con = sqlite3.connect(self.db)

    def tearDown(self):
        self.con.close()
        self._d.cleanup()

    def add(self, text, kind, schedule=None, due_at=None):
        return store.add_reminder(
            self.con, {"text": text, "kind": kind, "schedule": schedule, "due_at": due_at}, NOW)["id"]

    # --- store (writes) ---
    def test_add_persists(self):
        rid = self.add("浇花", "recurring", "daily")
        text = self.con.execute("SELECT text FROM reminders WHERE id=?", (rid,)).fetchone()[0]
        self.assertEqual(text, "浇花")

    def test_ack_records(self):
        rid = self.add("吃药", "recurring", "daily")
        store.ack(self.con, rid, TODAY, NOW)
        n = self.con.execute(
            "SELECT COUNT(*) FROM acks WHERE reminder_id=? AND ack_date=?", (rid, TODAY)).fetchone()[0]
        self.assertEqual(n, 1)

    def test_ack_nonexistent_raises(self):
        with self.assertRaises(ValueError):
            store.ack(self.con, 999, TODAY, NOW)

    def test_delete_soft(self):
        rid = self.add("遛狗", "recurring", "daily")
        store.delete_reminder(self.con, rid, NOW)
        deleted = self.con.execute("SELECT deleted_at FROM reminders WHERE id=?", (rid,)).fetchone()[0]
        self.assertTrue(deleted)

    def test_delete_nonexistent_raises(self):
        with self.assertRaises(ValueError):
            store.delete_reminder(self.con, 999, NOW)

    # --- query (reminders_due / list) ---
    def test_recurring_due_when_not_acked(self):
        self.add("浇花", "recurring", "daily")
        texts = [r["text"] for r in query.reminders_due(self.con, TODAY)]
        self.assertIn("浇花", texts)

    def test_recurring_not_due_after_ack(self):
        rid = self.add("吃药", "recurring", "daily")
        store.ack(self.con, rid, TODAY, NOW)
        texts = [r["text"] for r in query.reminders_due(self.con, TODAY)]
        self.assertNotIn("吃药", texts)

    def test_oneoff_due_on_its_date_only(self):
        self.add("开会", "oneoff", due_at=TOMORROW)
        self.assertIn("开会", [r["text"] for r in query.reminders_due(self.con, TOMORROW)])
        self.assertNotIn("开会", [r["text"] for r in query.reminders_due(self.con, TODAY)])

    def test_oneoff_not_due_after_ack(self):
        rid = self.add("交房租", "oneoff", due_at=TODAY)
        store.ack(self.con, rid, TODAY, NOW)
        self.assertNotIn("交房租", [r["text"] for r in query.reminders_due(self.con, TODAY)])

    def test_due_excludes_soft_deleted(self):
        rid = self.add("浇花", "recurring", "daily")
        store.delete_reminder(self.con, rid, NOW)
        self.assertEqual(query.reminders_due(self.con, TODAY), [])

    def test_list_reminders_active(self):
        self.add("浇花", "recurring", "daily")
        gone = self.add("遛狗", "recurring", "daily")
        store.delete_reminder(self.con, gone, NOW)
        texts = [r["text"] for r in query.list_reminders(self.con)]
        self.assertEqual(texts, ["浇花"])


if __name__ == "__main__":
    unittest.main()

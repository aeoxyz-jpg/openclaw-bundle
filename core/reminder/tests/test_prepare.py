import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import prepare

NOW = "2026-06-24T10:00:00"


def norm(**kw):
    base = dict(text="浇花", kind="recurring", schedule="daily", due_at=None,
                confidence=0.9, needs_clarification=False)
    base.update(kw)
    return base


class TestPrepareReminder(unittest.TestCase):
    def test_recurring_ok(self):
        r = prepare.prepare(norm(), NOW)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["row"]["kind"], "recurring")
        self.assertEqual(r["row"]["schedule"], "daily")

    def test_recurring_defaults_schedule_daily(self):
        r = prepare.prepare(norm(schedule=None), NOW)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["row"]["schedule"], "daily")

    def test_recurring_non_daily_invalid(self):
        r = prepare.prepare(norm(schedule="weekly"), NOW)
        self.assertEqual(r["status"], "invalid")

    def test_oneoff_ok(self):
        r = prepare.prepare(norm(kind="oneoff", schedule=None, due_at="2026-06-25"), NOW)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["row"]["due_at"], "2026-06-25")

    def test_oneoff_due_with_time_is_truncated(self):
        # model may return a datetime when user says a time ("明天3点") — keep date only
        r = prepare.prepare(norm(kind="oneoff", schedule=None, due_at="2026-06-25T15:00:00"), NOW)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["row"]["due_at"], "2026-06-25")

    def test_oneoff_missing_due_clarifies(self):
        r = prepare.prepare(norm(kind="oneoff", schedule=None, due_at=None), NOW)
        self.assertEqual(r["status"], "needs_clarification")
        self.assertIn("due_at", r["missing"])

    def test_oneoff_past_invalid(self):
        r = prepare.prepare(norm(kind="oneoff", schedule=None, due_at="2026-06-01"), NOW)
        self.assertEqual(r["status"], "invalid")

    def test_missing_text_clarifies(self):
        r = prepare.prepare(norm(text=""), NOW)
        self.assertEqual(r["status"], "needs_clarification")
        self.assertIn("text", r["missing"])

    def test_model_clarification(self):
        r = prepare.prepare(norm(kind=None, needs_clarification=True), NOW)
        self.assertEqual(r["status"], "needs_clarification")


if __name__ == "__main__":
    unittest.main()

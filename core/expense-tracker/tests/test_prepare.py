import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import prepare

NOW = "2026-06-23T10:00:00"


def norm(**kw):
    base = dict(kind="expense", value=10.0, category="food", note="lunch",
                occurred_at="2026-06-22", confidence=0.9, needs_clarification=False)
    base.update(kw)
    return base


class TestPrepareExpense(unittest.TestCase):
    def test_amount_converted_to_cents(self):
        r = prepare.prepare(norm(value=23.4), NOW)
        self.assertEqual(r["row"]["amount_cents"], 2340)

    def test_rounding_half_up(self):
        # 23.455 * 100 = 2345.5 -> ROUND_HALF_UP -> 2346
        r = prepare.prepare(norm(value=23.455), NOW)
        self.assertEqual(r["row"]["amount_cents"], 2346)

    def test_small_expense_is_ok(self):
        r = prepare.prepare(norm(value=5.0, confidence=0.9), NOW)
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["row"]["needs_review"], 0)

    def test_large_expense_needs_readback(self):
        r = prepare.prepare(norm(value=60.0), NOW)
        self.assertEqual(r["status"], "needs_readback")
        self.assertTrue(r["readback"])

    def test_exactly_fifty_needs_readback(self):
        r = prepare.prepare(norm(value=50.0), NOW)
        self.assertEqual(r["status"], "needs_readback")

    def test_low_confidence_flags_review_but_still_writes(self):
        r = prepare.prepare(norm(value=5.0, confidence=0.5), NOW)
        self.assertEqual(r["row"]["needs_review"], 1)
        self.assertEqual(r["status"], "ok")

    def test_model_needs_clarification(self):
        r = prepare.prepare(norm(value=None, needs_clarification=True), NOW)
        self.assertEqual(r["status"], "needs_clarification")
        self.assertIn("value", r["missing"])

    def test_missing_value(self):
        r = prepare.prepare(norm(value=None), NOW)
        self.assertEqual(r["status"], "needs_clarification")
        self.assertIn("value", r["missing"])

    def test_zero_value_invalid(self):
        r = prepare.prepare(norm(value=0), NOW)
        self.assertEqual(r["status"], "invalid")
        self.assertIsNone(r["row"])

    def test_negative_value_invalid_refund(self):
        r = prepare.prepare(norm(value=-20.0), NOW)
        self.assertEqual(r["status"], "invalid")
        self.assertTrue(r["error"])

    def test_source_injected_not_from_model(self):
        r = prepare.prepare(norm(value=5.0), NOW, source="text")
        self.assertEqual(r["row"]["source"], "text")

    def test_null_occurred_at_defaults_today(self):
        r = prepare.prepare(norm(value=5.0, occurred_at=None), NOW)
        self.assertEqual(r["row"]["occurred_at"], "2026-06-23")

    def test_future_date_invalid(self):
        r = prepare.prepare(norm(value=5.0, occurred_at="2026-12-01"), NOW)
        self.assertEqual(r["status"], "invalid")

    def test_readback_omits_none_fields(self):
        r = prepare.prepare(norm(value=80.0, category=None, note="steak"), NOW)
        self.assertNotIn("None", r["readback"])


if __name__ == "__main__":
    unittest.main()

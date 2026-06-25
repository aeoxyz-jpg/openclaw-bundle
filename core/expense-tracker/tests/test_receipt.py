import os
import sys
import json
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import prepare
import vision
import flow

NOW = "2026-06-24T10:00:00"


def rnorm(**kw):
    base = dict(kind="expense", value=8.32, category=None, note="BLUE BOTTLE",
                occurred_at="2026-06-20", confidence=None, needs_clarification=False,
                line_items=[4.50, 3.20, 0.62])
    base.update(kw)
    return base


class TestPrepareReceipt(unittest.TestCase):
    def test_source_is_receipt_and_path_stored(self):
        r = prepare.prepare(rnorm(), NOW, source="receipt", receipt_path="receipts/a.png")
        self.assertEqual(r["row"]["source"], "receipt")
        self.assertEqual(r["row"]["receipt_path"], "receipts/a.png")

    def test_within_tolerance_not_flagged(self):
        # 4.50+3.20+0.62 = 8.32 == total -> no review flag from tolerance
        r = prepare.prepare(rnorm(), NOW, source="receipt", receipt_path="r.png")
        self.assertEqual(r["row"]["needs_review"], 0)

    def test_over_tolerance_flags_review(self):
        # items sum 7.70 vs total 8.32 -> diff 62c > 2c -> needs_review
        r = prepare.prepare(rnorm(line_items=[4.50, 3.20]), NOW, source="receipt", receipt_path="r.png")
        self.assertEqual(r["row"]["needs_review"], 1)

    def test_amount_converted(self):
        r = prepare.prepare(rnorm(), NOW, source="receipt", receipt_path="r.png")
        self.assertEqual(r["row"]["amount_cents"], 832)


class TestReadReceipt(unittest.TestCase):
    def test_parses_vision_response(self):
        fake = {"response": json.dumps(
            {"merchant": "BLUE BOTTLE", "date": "2026-06-20",
             "total": 8.32, "line_items": [4.5, 3.2, 0.62]})}
        with tempfile.NamedTemporaryFile(suffix=".png") as f:
            f.write(b"fakebytes")
            f.flush()
            with mock.patch.object(vision, "_http_post", return_value=fake):
                n = vision.read_receipt(f.name, NOW)
        self.assertEqual(n["kind"], "expense")
        self.assertEqual(n["value"], 8.32)
        self.assertEqual(n["note"], "BLUE BOTTLE")
        self.assertEqual(n["occurred_at"], "2026-06-20")
        self.assertEqual(n["line_items"], [4.5, 3.2, 0.62])

    def test_unreadable_total_sets_clarification(self):
        fake = {"response": "not json at all"}
        with tempfile.NamedTemporaryFile(suffix=".png") as f:
            f.write(b"x")
            f.flush()
            with mock.patch.object(vision, "_http_post", return_value=fake):
                n = vision.read_receipt(f.name, NOW)
        self.assertTrue(n["needs_clarification"])


class TestExtractReceiptFlow(unittest.TestCase):
    def test_end_to_end_extract(self):
        fake = {"response": json.dumps(
            {"merchant": "CAFE", "date": "2026-06-20",
             "total": 8.32, "line_items": [4.5, 3.2, 0.62]})}
        with tempfile.NamedTemporaryFile(suffix=".png") as f:
            f.write(b"img")
            f.flush()
            with mock.patch.object(vision, "_http_post", return_value=fake):
                r = flow.extract_receipt(f.name, NOW, receipt_path="receipts/x.png")
        self.assertEqual(r["status"], "ok")
        self.assertEqual(r["row"]["source"], "receipt")
        self.assertEqual(r["row"]["receipt_path"], "receipts/x.png")


if __name__ == "__main__":
    unittest.main()

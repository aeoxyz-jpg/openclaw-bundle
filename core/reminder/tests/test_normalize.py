import os
import sys
import json
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import normalize

NOW = "2026-06-24T10:00:00"


class TestBuildPrompt(unittest.TestCase):
    def test_includes_text_and_now(self):
        p = normalize._build_prompt("提醒我每天浇花", NOW)
        self.assertIn("提醒我每天浇花", p)
        self.assertIn("2026-06-24", p)


class TestParse(unittest.TestCase):
    def test_recurring(self):
        r = normalize._parse_reminder('{"text":"浇花","kind":"recurring","schedule":"daily","due_at":null}')
        self.assertEqual(r["kind"], "recurring")
        self.assertEqual(r["schedule"], "daily")

    def test_oneoff(self):
        r = normalize._parse_reminder('{"text":"开会","kind":"oneoff","schedule":null,"due_at":"2026-06-25"}')
        self.assertEqual(r["kind"], "oneoff")
        self.assertEqual(r["due_at"], "2026-06-25")

    def test_garbage_clarifies(self):
        r = normalize._parse_reminder("no idea")
        self.assertTrue(r["needs_clarification"])
        self.assertIsNone(r["kind"])


class TestAssembly(unittest.TestCase):
    def test_calls_model_and_parses(self):
        fake = {"response": json.dumps(
            {"text": "吃药", "kind": "recurring", "schedule": "daily",
             "due_at": None, "confidence": 0.9, "needs_clarification": False})}
        with mock.patch.object(normalize, "_http_post", return_value=fake):
            r = normalize.normalize("每天提醒我吃药", NOW)
        self.assertEqual(r["text"], "吃药")
        self.assertEqual(r["kind"], "recurring")


if __name__ == "__main__":
    unittest.main()

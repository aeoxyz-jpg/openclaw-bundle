import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import normalize

NOW = "2026-06-23T10:00:00"


class TestBuildPrompt(unittest.TestCase):
    def test_includes_raw_text_and_now(self):
        p = normalize._build_prompt("午饭 23 块", NOW)
        self.assertIn("午饭 23 块", p)
        self.assertIn("2026-06-23", p)


class TestParseResponse(unittest.TestCase):
    def test_valid_json(self):
        r = normalize._parse_response(
            '{"kind":"expense","value":23.4,"category":"food","note":"x",'
            '"occurred_at":"2026-06-22","confidence":0.9,"needs_clarification":false}')
        self.assertEqual(r["kind"], "expense")
        self.assertEqual(r["value"], 23.4)
        self.assertFalse(r["needs_clarification"])

    def test_json_wrapped_in_fence(self):
        r = normalize._parse_response('```json\n{"kind":"expense","value":5}\n```')
        self.assertEqual(r["kind"], "expense")
        self.assertEqual(r["value"], 5)

    def test_garbage_sets_clarification(self):
        r = normalize._parse_response("sorry I can't help")
        self.assertTrue(r["needs_clarification"])
        self.assertIsNone(r["kind"])

    def test_missing_value_kept_none(self):
        r = normalize._parse_response('{"kind":"expense"}')
        self.assertEqual(r["kind"], "expense")
        self.assertIsNone(r["value"])


class TestNormalizeAssembly(unittest.TestCase):
    def test_calls_ollama_and_parses(self):
        fake = {"response": '{"kind":"expense","value":12.5,"category":"food",'
                            '"note":"lunch","occurred_at":"2026-06-22",'
                            '"confidence":0.8,"needs_clarification":false}'}
        with mock.patch.object(normalize, "_http_post", return_value=fake):
            r = normalize.normalize("lunch 12.5", NOW)
        self.assertEqual(r["kind"], "expense")
        self.assertEqual(r["value"], 12.5)


if __name__ == "__main__":
    unittest.main()

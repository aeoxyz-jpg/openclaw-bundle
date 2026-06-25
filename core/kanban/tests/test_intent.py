import os
import sys
import json
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import intent


class TestBuildPrompt(unittest.TestCase):
    def test_includes_raw_text(self):
        p = intent._build_prompt("把买牛奶移到完成")
        self.assertIn("把买牛奶移到完成", p)


class TestParse(unittest.TestCase):
    def test_add(self):
        r = intent._parse_intent('{"action":"add","title":"买牛奶","col":"todo","note":null}')
        self.assertEqual(r["action"], "add")
        self.assertEqual(r["title"], "买牛奶")
        self.assertFalse(r["needs_clarification"])

    def test_move_with_col(self):
        r = intent._parse_intent('{"action":"move","title":"买牛奶","col":"done"}')
        self.assertEqual(r["action"], "move")
        self.assertEqual(r["col"], "done")

    def test_garbage_sets_clarification(self):
        r = intent._parse_intent("no idea")
        self.assertTrue(r["needs_clarification"])
        self.assertIsNone(r["action"])

    def test_fence_wrapped(self):
        r = intent._parse_intent('```json\n{"action":"show"}\n```')
        self.assertEqual(r["action"], "show")


class TestAssembly(unittest.TestCase):
    def test_calls_model_and_parses(self):
        fake = {"response": json.dumps(
            {"action": "move", "title": "买牛奶", "col": "done",
             "note": None, "needs_clarification": False})}
        with mock.patch.object(intent, "_http_post", return_value=fake):
            r = intent.normalize_intent("把买牛奶弄完了")
        self.assertEqual(r["action"], "move")
        self.assertEqual(r["col"], "done")


if __name__ == "__main__":
    unittest.main()

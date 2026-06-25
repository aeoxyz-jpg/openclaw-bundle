import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import generate


class TestBuildPrompt(unittest.TestCase):
    def test_includes_description(self):
        p = generate._build_prompt("毒舌但靠谱的技术助理")
        self.assertIn("毒舌但靠谱的技术助理", p)


class TestNormalizeCard(unittest.TestCase):
    def test_strips_code_fence(self):
        raw = "```markdown\n---\nname: X\n---\n正文\n```"
        out = generate._normalize_card(raw)
        self.assertTrue(out.startswith("---"))
        self.assertNotIn("```", out)

    def test_plain_passthrough(self):
        raw = "---\nname: Y\n---\n正文"
        self.assertEqual(generate._normalize_card(raw), raw)


class TestGenerate(unittest.TestCase):
    def test_returns_card_with_frontmatter(self):
        fake = {"response": "---\nname: 诤友\nstyle: 直言\n---\n你是一个诤友。"}
        with mock.patch.object(generate, "_http_post", return_value=fake):
            card = generate.generate("毒舌但靠谱")
        self.assertIn("name: 诤友", card)
        self.assertTrue(card.startswith("---"))


if __name__ == "__main__":
    unittest.main()

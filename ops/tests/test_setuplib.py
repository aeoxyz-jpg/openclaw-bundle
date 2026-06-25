import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import setuplib


class TestRenderTemplate(unittest.TestCase):
    def test_substitutes_all_placeholders(self):
        out = setuplib.render_template("a {{X}} b {{Y}}", {"X": "1", "Y": "2"})
        self.assertEqual(out, "a 1 b 2")

    def test_no_placeholders_passthrough(self):
        out = setuplib.render_template("plain text", {})
        self.assertEqual(out, "plain text")

    def test_missing_key_raises(self):
        with self.assertRaises(KeyError):
            setuplib.render_template("need {{X}}", {})

    def test_non_string_value_coerced(self):
        out = setuplib.render_template("n={{N}}", {"N": 5})
        self.assertEqual(out, "n=5")


class TestAssembleSoul(unittest.TestCase):
    def test_joins_persona_and_guidance_with_separator(self):
        out = setuplib.assemble_soul("PERSONA\n", "\nGUIDANCE")
        self.assertEqual(out, "PERSONA\n\n---\n\nGUIDANCE")

    def test_strips_surrounding_whitespace_at_seam(self):
        out = setuplib.assemble_soul("P   \n\n", "\n\n   G")
        self.assertTrue(out.startswith("P"))
        self.assertTrue(out.endswith("G"))
        self.assertIn("\n\n---\n\n", out)


from unittest import mock


class TestVoiceChecks(unittest.TestCase):
    def test_say_ok_when_present(self):
        with mock.patch("shutil.which", return_value="/usr/bin/say"):
            status, detail = setuplib.check_say()
        self.assertEqual(status, "OK")
        self.assertEqual(detail, "/usr/bin/say")

    def test_say_fail_when_absent(self):
        with mock.patch("shutil.which", return_value=None):
            status, _ = setuplib.check_say()
        self.assertEqual(status, "FAIL")

    def test_whisper_warn_when_binary_absent(self):
        with mock.patch("shutil.which", return_value=None):
            status, _ = setuplib.check_whisper("/nonexistent/model.bin")
        self.assertEqual(status, "WARN")

    def test_whisper_warn_when_model_missing(self):
        with mock.patch("shutil.which", side_effect=lambda b: "/opt/bin/whisper-cli" if b == "whisper-cli" else None), \
             mock.patch("os.path.exists", return_value=False):
            status, detail = setuplib.check_whisper("~/.whisper/ggml-base.bin")
        self.assertEqual(status, "WARN")
        self.assertIn("model", detail)

    def test_whisper_ok_when_binary_and_model_present(self):
        with mock.patch("shutil.which", side_effect=lambda b: "/opt/bin/whisper-cli" if b == "whisper-cli" else None), \
             mock.patch("os.path.exists", return_value=True):
            status, detail = setuplib.check_whisper("~/.whisper/ggml-base.bin")
        self.assertEqual(status, "OK")
        self.assertIn("whisper-cli", detail)

    def test_piper_warn_when_absent(self):
        with mock.patch("shutil.which", return_value=None):
            status, _ = setuplib.check_piper("/x/voice.onnx")
        self.assertEqual(status, "WARN")


if __name__ == "__main__":
    unittest.main()

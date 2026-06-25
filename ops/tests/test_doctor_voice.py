import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import doctor


class TestDoctorVoice(unittest.TestCase):
    def test_voice_fail_when_say_missing(self):
        with mock.patch("setuplib.check_say", return_value=("FAIL", "no say")), \
             mock.patch("setuplib.check_whisper", return_value=("OK", "ok")):
            status, _ = doctor._voice()
        self.assertEqual(status, "FAIL")

    def test_voice_ok_when_say_ok_and_whisper_ok(self):
        with mock.patch("setuplib.check_say", return_value=("OK", "/usr/bin/say")), \
             mock.patch("setuplib.check_whisper", return_value=("OK", "whisper-cli + model")):
            status, detail = doctor._voice()
        self.assertEqual(status, "OK")
        self.assertIn("say", detail)

    def test_voice_warn_when_whisper_warn(self):
        with mock.patch("setuplib.check_say", return_value=("OK", "/usr/bin/say")), \
             mock.patch("setuplib.check_whisper", return_value=("WARN", "whisper not on PATH")):
            status, _ = doctor._voice()
        self.assertEqual(status, "WARN")


if __name__ == "__main__":
    unittest.main()

import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SETUP = os.path.join(REPO, "ops", "setup.py")


def run_setup(args):
    return subprocess.run([sys.executable, SETUP] + args,
                          capture_output=True, text=True, cwd=REPO)


class TestSetupCli(unittest.TestCase):
    def test_creates_dbs_in_db_dir(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_setup(["--db-dir", d, "--persona", "default", "--skip-preflight"])
            self.assertEqual(r.returncode, 0, r.stderr)
            for name in ("ledger.db", "kanban.db", "reminder.db"):
                self.assertTrue(os.path.exists(os.path.join(d, name)), f"{name} missing")

    def test_prints_three_sections(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_setup(["--db-dir", d, "--persona", "default", "--skip-preflight"])
            self.assertIn("✅", r.stdout)
            self.assertIn("📋", r.stdout)
            self.assertIn("⏭️", r.stdout)

    def test_prints_accounting_config_block(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_setup(["--db-dir", d, "--persona", "default", "--skip-preflight"])
            self.assertIn("execApprovals", r.stdout)  # rendered accounting template printed

    def test_writes_soul_draft(self):
        with tempfile.TemporaryDirectory() as d:
            r = run_setup(["--db-dir", d, "--persona", "default", "--skip-preflight",
                           "--out-dir", d])
            drafts = [f for f in os.listdir(d) if f.endswith("soul.draft.md")]
            self.assertTrue(drafts, "no soul draft written")

    def test_refuses_icloud_db_dir(self):
        r = run_setup(["--db-dir", "~/Library/Mobile Documents/com~apple~CloudDocs",
                       "--persona", "default", "--skip-preflight"])
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("iCloud", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()

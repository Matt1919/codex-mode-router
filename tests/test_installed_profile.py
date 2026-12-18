"""Exercise a disposable installation from two unrelated working directories."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

ROOT = Path(__file__).resolve().parents[1]


class InstalledProfileTests(unittest.TestCase):
    def test_cross_process_scope_correction_and_forgetting(self):
        with TemporaryDirectory() as tmp:
            home, first, other = (Path(tmp) / name for name in ("h", "a", "b"))
            first.mkdir()
            other.mkdir()
            py = [sys.executable, "-B", "-X", "utf8"]
            subprocess.run(py + [str(ROOT / "install.py"), "--home", str(home), "--apply"],
                           cwd=first, check=True, capture_output=True)
            script = home / "skills/wzy-mode/scripts/preferences.py"

            def call(folder, *args):
                return json.loads(subprocess.check_output(py + [str(script), *args], cwd=folder))

            self.assertEqual(call(first, "scopes"), {"scopes": []})
            self.assertFalse((home / "mode-router-data").exists())
            args = ("remember", "sample", "k")
            self.assertEqual(call(first, *args, "v1", "--explicit")["status"], "remembered")
            self.assertEqual(call(other, "recall", "sample")["confirmed"][0]["value"], "v1")
            self.assertFalse(call(other, "recall", "unrelated")["confirmed"])
            call(other, *args, "v2", "--explicit")
            self.assertEqual(call(first, "recall", "sample")["confirmed"][0]["value"], "v2")
            call(first, "forget", "sample", "k", "--explicit")
            self.assertEqual(call(other, "show"), {"confirmed": [], "candidates": []})
            self.assertTrue((home / "mode-router-data/preferences.sqlite3").exists())
            self.assertEqual(list(first.iterdir()) + list(other.iterdir()), [])

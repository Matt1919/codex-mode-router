"""Exercise the exact end-user zip and installer in disposable Codex homes."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import zipfile

import build_default as release
import install


class DefaultTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.asset = release.build(self.root)
        with zipfile.ZipFile(self.asset) as z:
            z.extractall(self.root)
        self.pkg = self.root / release.FOLDER
        self.home = self.root / "test home"

    def cli(self, *args, code=0):
        p = subprocess.run([sys.executable, "-B", "-X", "utf8", "install.py", *args],
                           cwd=self.pkg, env=dict(os.environ, CODEX_HOME=str(self.home)),
                           capture_output=True, text=True, encoding="utf8")
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p.stdout + p.stderr

    def test_reproducible_artifact(self):
        second = release.build(self.root / "second")
        self.assertEqual(second.read_bytes(), self.asset.read_bytes())
        expected = hashlib.sha256(self.asset.read_bytes()).hexdigest() + "  " + self.asset.name + "\n"
        self.assertEqual((self.root / release.SUMS).read_bytes(), expected.encode("ascii"))
        with self.assertRaises(FileExistsError):
            release.build(self.root)

    def test_clean_contents_and_links(self):
        files = [f for f in self.pkg.rglob("*") if f.is_file()]
        expected = {"README.md", "CHANGELOG.md", "docs/zh.md", "docs/default.md",
                    "install.py", "routing.md", *install.FILES[1:]}
        self.assertEqual({p.relative_to(self.pkg).as_posix() for p in files}, expected)
        with zipfile.ZipFile(self.asset) as z:
            self.assertEqual(sorted(z.namelist()), sorted(release.FOLDER + "/" + n for n in expected))
        for f in files:
            text = f.read_text(encoding="utf8")
            self.assertNotRegex(text, r"(?i)(?:[A-Z]:[/\\]Users[/\\]|/(?:Users|home)/|[.]chatgpt-projects)")
            if f.suffix == ".md":
                for link in re.findall(r"\]\(([^)]+)\)", text):
                    if not link.startswith(("https://", "#")):
                        dest = (f.parent / link.split("#")[0]).resolve()
                        self.assertTrue(dest.is_relative_to(self.pkg) and dest.is_file(), link)

    def test_preview_check_restore_and_no_profile(self):
        self.assertIn(install.VERSION, self.cli("--version"))
        self.assertIn("Preview only", self.cli())
        self.cli("--check", code=1)
        self.cli("--check", "--apply", code=2)
        self.assertFalse(self.home.exists())
        self.cli("--apply")
        self.assertIn("OK:", self.cli("--check"))
        self.assertIn("Already current", self.cli("--apply"))
        self.assertFalse((self.home / "mode-router-data").exists())
        backup, = (self.home / "mode-router-backups").iterdir()
        self.cli("--restore", str(backup))
        self.cli("--check")
        self.cli("--restore", str(backup), "--apply")
        self.assertFalse(any((self.home / f).exists() for f in install.FILES))

    def test_detect_drift_upgrade_and_preserve_existing_data(self):
        self.home.mkdir()
        original = b"# Keep this\r\n"
        guide = self.home / "AGENTS.md"
        guide.write_bytes(original)
        other = self.home / "mode-router-data/preferences.sqlite3"
        other.parent.mkdir()
        other.write_bytes(b"fixture")
        self.cli("--apply")
        self.assertTrue(guide.read_bytes().startswith(original))
        skill = self.home / install.FILES[1]
        skill.write_bytes(b"local adjustment")
        self.assertIn(install.FILES[1], self.cli("--check", code=1))
        self.cli("--apply", code=1)
        self.cli("--upgrade")
        self.assertEqual(skill.read_bytes(), b"local adjustment")
        self.cli("--upgrade", "--apply")
        self.cli("--check")
        self.assertEqual(other.read_bytes(), b"fixture")

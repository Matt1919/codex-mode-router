from pathlib import Path
import json
import unittest
import tempfile
import install


class InstallTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.g = self.home / "AGENTS.md"

    def test_add_idempotent_restore(self):
        initial = b"# Original\r\n\r\nKeep me.\r\n"
        self.g.write_bytes(initial)
        other = self.home / "skills" / "unrelated" / "SKILL.md"
        other.parent.mkdir(parents=True)
        other.write_bytes(b"untouched")
        old, new = install.plan(self.home)
        self.assertEqual(self.g.read_bytes(), initial)
        self.assertTrue(new["AGENTS.md"].startswith(initial))
        self.assertIn((self.home / "skills").as_posix().encode(), new["AGENTS.md"])
        b = install.apply(self.home, old, new)
        self.assertIsNone(install.apply(self.home, *install.plan(self.home)))
        install.apply(self.home, *install.restore_plan(self.home, b))
        self.assertEqual(self.g.read_bytes(), initial)
        self.assertEqual(other.read_bytes(), b"untouched")
        self.assertEqual(old, install.plan(self.home)[0])

    def test_replaced_block_only(self):
        old = b"A\r\n<!-- wzy-routing:begin v1 -->\r\nold\r\n<!-- wzy-routing:end -->\r\nB"
        self.g.write_bytes(old)
        with self.assertRaises(ValueError):
            install.plan(self.home)
        backup = install.apply(self.home, *install.plan(self.home, True))
        self.assertEqual(self.g.read_bytes(), b"A\r\n"+install.block_for(self.home)+b"\r\nB")
        install.apply(self.home, *install.restore_plan(self.home, backup))
        self.assertEqual(self.g.read_bytes(), old)

    def test_concurrent_change(self):
        old, new = install.plan(self.home)
        self.g.write_bytes(b"New content")
        with self.assertRaises(ValueError):
            install.apply(self.home, old, new)
        self.assertEqual(self.g.read_bytes(), b"New content")
        self.assertFalse((self.home / install.FILES[1]).exists())

    def test_restore_guards_later_edit(self):
        b = install.apply(self.home,*install.plan(self.home))
        self.g.write_bytes(b"new content")
        with self.assertRaises(ValueError):
            install.restore_plan(self.home, b)

    def test_unmanaged_origin(self):
        f = self.home / "skills" / "wzy-mode" / "notes"
        f.parent.mkdir(parents=True)
        f.write_text("do not replace")
        with self.assertRaises(ValueError):
            install.plan(self.home, True)

    def test_broken_markers(self):
        for source in (b"<!-- wzy-routing:begin v1 -->",install.block_for(self.home)+b"\n"+install.block_for(self.home)):
            self.g.write_bytes(source)
            with self.assertRaises(ValueError):
                install.plan(self.home, True)

    def test_global_override(self):
        (self.home/"AGENTS.override.md").touch()
        with self.assertRaises(ValueError):
            install.plan(self.home,True)

    def test_reject_unknown_backup_paths(self):
        b = install.apply(self.home,*install.plan(self.home))
        (b/"manifest.json").write_text(json.dumps({"../other":{}}))
        with self.assertRaises(ValueError):
            install.restore_plan(self.home,b)

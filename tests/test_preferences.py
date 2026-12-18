from contextlib import redirect_stderr
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
from io import StringIO
import sqlite3
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/wzy-mode/scripts/preferences.py"
spec = spec_from_file_location("prefs",SCRIPT)
prefs = module_from_spec(spec)
spec.loader.exec_module(prefs)


class PreferenceTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db=Path(tmp.name)/"isolated"/"private.sqlite3"
        self.now=10000000

    def call(self,*parts):
        return prefs.run(parts,db=self.db,now=self.now)

    def put(self,scope,key,value,*opts):
        return self.call("remember",scope,key,value,"--explicit",*opts)

    def get(self,scope):
        return {r["key"]:r["value"] for r in self.call("recall",scope)["confirmed"]}

    def observe(self,event,value="v"):
        return self.call("observe","alpha","k",value,"--event",event)

    def test_empty_reads_leave_no_files(self):
        self.assertEqual(self.get("alpha"),{})
        self.assertEqual(self.call("show"),{"confirmed":[],"candidates":[]})
        self.assertEqual(self.call("scopes"),{"scopes":[]})
        self.assertEqual(self.call("forget","a","k","--explicit")["status"],"absent")
        self.assertFalse(self.db.parent.exists())

    def test_mutations_require_confirmation(self):
        with redirect_stderr(StringIO()):
            for argv in [("remember","a","k","v"),("forget","a","k"),("observe","a","k","v")]:
                with self.assertRaises(SystemExit):
                    self.call(*argv)
        self.assertFalse(self.db.exists())

    def test_specific_scope_and_global(self):
        self.put("global","k","base")
        self.put("global","k2","base2")
        self.put("Alpha","K","override")
        self.assertEqual(self.get("  ALPHA "),{"k":"override","k2":"base2"})
        self.assertEqual(self.get("beta"),{"k":"base","k2":"base2"})

    def test_correction_replaces_only_one_dimension(self):
        for scope in ("a","b"):
            self.put(scope,"k","x")
        self.put("a","k","new")
        self.assertEqual(self.get("b"),{"k":"x"})
        self.assertEqual(self.get("a"),{"k":"new"})
        self.assertEqual(len(self.call("show")["confirmed"]),2)

    def test_weak_signals_never_auto_promote(self):
        self.assertFalse(self.observe("opaque-event-1")["can_ask"])
        self.assertEqual(self.observe("opaque-event-1")["observations"],1)
        self.assertTrue(self.observe("opaque-event-2")["can_ask"])
        self.assertEqual(self.call("scopes")["scopes"],[])
        self.assertEqual(self.get("alpha"),{})
        self.assertNotIn(b"opaque-event",self.db.read_bytes())
        self.put("alpha","k","v")
        self.assertFalse(self.call("show")["candidates"])

    def test_observations_cannot_overwrite_confirmed(self):
        self.put("alpha","k","original")
        self.observe("one")
        self.observe("two")
        self.assertEqual(self.get("alpha"),{"k":"original"})

    def test_scope_and_key_normalization(self):
        self.put("类别 Ａ","Ｋ","简短")
        self.assertEqual(self.get("类别 a"),{"k":"简短"})
        self.assertEqual(self.call("scopes")["scopes"],["类别 a"])

    def test_forget_removes_value_and_pending_observations(self):
        self.put("alpha","k","original")
        self.put("alpha","another","kept")
        self.observe("one")
        self.assertEqual(self.call("forget","alpha","k","--explicit")["status"],"forgotten")
        self.assertEqual(self.get("alpha"),{"another":"kept"})
        self.assertEqual(self.call("show")["candidates"],[])

    def test_expiry_fallback_and_read_only(self):
        self.put("global","k","base")
        self.put("alpha","k","short","--days","1")
        self.assertEqual(self.get("alpha")["k"],"short")
        self.now+=prefs.DAY
        old=self.db.read_bytes()
        self.assertEqual(self.get("alpha")["k"],"base")
        self.assertEqual(self.call("scopes")["scopes"],["global"])
        self.assertEqual(old,self.db.read_bytes())

    def test_invalid_input_not_persisted(self):
        for fields in [("a","key","x\ny"),("a","k","x"*181),("a","k","v","--days","0"),
                       ("a","a/../b","v"),("a"," ","v")]:
            with self.assertRaises(ValueError):
                self.put(*fields)
        self.assertFalse(self.db.exists())

    def test_expired_candidates_removed_on_write(self):
        self.observe("e")
        self.now+=30*prefs.DAY
        self.assertFalse(self.call("show")["candidates"])
        self.put("b","k","ok")
        with sqlite3.connect(self.db) as c:
            self.assertEqual(c.execute("SELECT count(*) FROM signals").fetchone()[0],0)
        c.close()

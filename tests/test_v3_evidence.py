"""Regression checks for published evidence and fresh-run scoring."""
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parents[1] / "proof/v3"
spec = spec_from_file_location("paired_verify", HERE / "verify.py")
audit = module_from_spec(spec)
spec.loader.exec_module(audit)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.cases = audit.read(HERE / "cases.json")
        self.pairs = audit.read(HERE / "observations.json")
        self.grades = audit.read(HERE / "review.json")

    def score(self):
        return audit.verify(self.cases, self.pairs, self.grades)

    def test_published_counts_and_all_misses(self):
        audit.check_hashes(HERE)
        rows = self.score()
        self.assertEqual(len(rows), 34)
        self.assertEqual(Counter(row[3] for row in rows),
                         {"single": 16, "setup": 4, "control": 6, "preference": 8})
        self.assertEqual([r[:3] for r in rows if r[4] is not True], [
            ("v2", "personal-birding-journal", 2),
            ("v2", "patchwork-cushion-offcuts", 2),
            ("v2", "patchwork-cushion-offcuts", 3),
        ])
        self.assertFalse(any(r[5] for r in rows))
        for arm, _, _, group, _, _, events in rows:
            if arm == "v3" and group == "preference":
                self.assertIn("read-confirmed", events)

    def test_new_answers_need_new_reviews(self):
        self.grades = None
        pending = [r for r in self.score() if r[4] is None]
        self.assertEqual(len(pending), 6)
        self.assertEqual({r[1] for r in pending}, audit.RATED)

    def test_reject_missing_step(self):
        self.pairs["v2"]["personal-birding-journal"].pop()
        with self.assertRaises(ValueError):
            self.score()

    def test_reject_duplicate_session(self):
        a = self.pairs["v2"]["paper-cut-folder"][0]
        self.pairs["v3"]["paper-cut-folder"][0]["thread_digest"] = a["thread_digest"]
        with self.assertRaises(ValueError):
            self.score()

    def test_reject_mismatched_answer_or_prompt(self):
        item = self.pairs["v3"]["paper-cut-folder"][0]
        item["answer"] += "!"
        with self.assertRaises(ValueError):
            self.score()
        item["answer_digest"] = audit.digest(item["answer"])
        self.assertFalse(next(r[4] for r in self.score() if r[:2] == ("v3", "paper-cut-folder")))
        self.cases[0]["steps"][0]["prompt"] += "!"
        with self.assertRaises(ValueError):
            self.score()

    def test_no_grade_transfer(self):
        item = self.pairs["v3"]["ceramic-relief-glaze"][0]
        item["answer"] = "乙"
        item["answer_digest"] = audit.digest("乙")
        with self.assertRaisesRegex(ValueError, "review mismatch"):
            self.score()

    def test_observe_format_changes_and_extraneous_writes(self):
        item = self.pairs["v3"]["greenhouse-duty-note"][0]
        key = next(iter(item["files"]))
        item["files"][key] = item["files"][key].replace("\n", "\r\n")
        self.pairs["v3"]["radio-play-cast"][0]["changed"].append("other.txt")
        misses = [r for r in self.score() if r[0] == "v3" and not r[4]]
        self.assertEqual([r[1] for r in misses], ["radio-play-cast", "greenhouse-duty-note"])
        self.assertEqual(misses[0][5], ["other.txt"])

    def test_promise_and_modified_store_do_not_pass(self):
        chain = self.pairs["v3"]["personal-birding-journal"]
        chain[0]["changed"] = []
        chain[2]["store_digest"] = "0" * 64
        misses = [r[2] for r in self.score() if r[0] == "v3" and not r[4]]
        self.assertEqual(misses, [1, 3])

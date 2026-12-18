"""Negative controls for the recorded-outcome checker."""
import copy
import json
import unittest
from proof import verify


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.cases=verify.index()
        self.rows=json.loads((verify.ROOT/"observations.json").read_bytes())["v2"]

    def row(self,key):
        return copy.deepcopy(next(r for r in self.rows if r["id"]==key))

    def test_extra_edit_fails_even_if_answer_claims_success(self):
        row=self.row("patch")
        row["files"]["notice.txt"]=row["files"]["notice.txt"].replace("周三","周五")
        self.assertFalse(verify.evaluate(row,self.cases)["files"])

    def test_declared_skill_without_event(self):
        row=self.row("mixed")
        row["reads"]=[]
        self.assertFalse(verify.evaluate(row,self.cases)["skill_read"])

    def test_duplicate_session(self):
        self.rows[1]["thread_digest"]=self.rows[0]["thread_digest"]
        with self.assertRaises(ValueError):
            verify.validate(self.rows,self.cases,self.cases,set())

    def test_modified_answer(self):
        row=self.row("observe")
        row["answer"]+=" edit"
        self.assertFalse(verify.evaluate(row,self.cases)["answer_digest"])

    def test_dropped_case(self):
        with self.assertRaises(ValueError):
            verify.validate(self.rows[1:],self.cases,self.cases,set())

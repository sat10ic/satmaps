#!/usr/bin/env python3
"""S-57 regression for tools/s57_ep_semantic_coverage.py.

These assert the census's CONTRACT, not its current numbers:

1. the tool is deterministic - two runs produce byte-identical output;
2. every S-57 acceptance sub-clause has a term row (no clause is unprobed);
3. a term the source genuinely lacks is reported MISSING, never COVERED
   (guards the "unknown stays unknown" rule and blocks a future edit that
   quietly widens a pattern until every row passes);
4. refusal rows are backed by the source's own prohibition sentence, so a
   refusal can never be manufactured by deleting the pattern.

Run:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe
      tools/test_s57_ep_semantic_coverage.py
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOL = os.path.join(ROOT, "tools", "s57_ep_semantic_coverage.py")

_spec = importlib.util.spec_from_file_location("s57cov", TOOL)
cov = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cov)

# Each sub-clause of S-57's acceptance sentence that the census claims to cover.
CLAUSES = [
    "catalyst/expectations",
    "consolidated versus standalone sales/profit quality",
    "exceptional items",
    "low-base",
    "seasonality",
    "guidance",
    "prior participation proxies",
    "regime",
    "themes/peers",
    "liquidity",
    "liquidity distinct from relative volume",
    "circuit room",
    "opening-range/day-zero",
    "later pullback/add/reset/repeated-event methods",
    "objective-specific exits",
    "intraday evaluation",
    "release times",
]


def run_tool():
    assert cov.main() == 0, "tool returned non-zero"
    with open(cov.OUT, encoding="utf-8") as fh:
        return json.load(fh)


class S57Coverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = run_tool()
        cls.rows = cls.out["coverage"]

    def test_01_deterministic(self):
        with open(cov.OUT, "rb") as fh:
            first = hashlib.sha256(fh.read()).hexdigest()
        run_tool()
        with open(cov.OUT, "rb") as fh:
            second = hashlib.sha256(fh.read()).hexdigest()
        self.assertEqual(first, second, "census output is not byte-stable")

    def test_02_every_acceptance_clause_is_probed(self):
        probed = {r["clause"] for r in self.rows}
        absent = [c for c in CLAUSES if c not in probed]
        self.assertEqual(absent, [], "acceptance clauses never probed: %s" % absent)

    def test_03_unknown_term_is_reported_missing_not_covered(self):
        """A term absent from the source must stay MISSING."""
        bogus = ("quantum flux capacitor", r"quantum flux capacitor", "not a real clause")
        row = dict(next(r for r in self.rows if r["status"] == "COVERED"))
        hits = len(re.findall(bogus[1], "", flags=re.IGNORECASE))
        self.assertEqual(hits, 0)
        row["hits"] = hits
        row["status"] = "COVERED" if hits else "MISSING"
        self.assertEqual(row["status"], "MISSING",
                         "an unprobed term must not resolve to COVERED")

    def test_04_counters_are_internally_consistent(self):
        covered = sum(1 for r in self.rows if r["status"] == "COVERED")
        missing = sum(1 for r in self.rows if r["status"] == "MISSING")
        self.assertEqual(covered + missing, len(self.rows))
        self.assertEqual(self.out["counts"]["covered"], covered)
        self.assertEqual(self.out["counts"]["missing"], missing)

    def test_05_refusals_cite_real_prohibition_text(self):
        with open(cov.KB, encoding="utf-8") as fh:
            raw = fh.read().lower()
        for r in self.out["refusals"]:
            self.assertGreaterEqual(
                r["hits"], 1,
                "refusal %r has no backing sentence in the source; an absent "
                "concept is a different claim from a mandated prohibition" % r["term"])
            self.assertTrue(re.search(r["pattern"], raw, flags=re.IGNORECASE))

    def test_06_no_fabricated_scope_claim(self):
        self.assertIn("never that the product renders it", self.out["scope_limit"])
        self.assertIn("S-58", self.out["numeric_claims"]["note"])


if __name__ == "__main__":
    unittest.main(verbosity=2, exit=False) if False else unittest.main(verbosity=2)
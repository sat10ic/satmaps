from __future__ import annotations

import copy
import unittest

from tools.theme_window_ranks import assign_window_ranks, finite_member_count


class ThemeWindowRanksTests(unittest.TestCase):
    def test_member_coverage_counts_only_finite_numeric_values(self):
        self.assertEqual(finite_member_count([1.0, 0.0, None, "", True, False, float("nan"), float("inf")]), 2)

    def rows(self):
        return [
            {"name": "A", "grain": "sub_industry", "medianRel1d": 2.0, "rankCoverage1d": 2,
             "medianRel5d": 1.0, "rankCoverage5d": 2, "medianRel20d": 0.0, "rankCoverage20d": 1,
             "medianRel63d": 4.0, "rankCoverage63d": 2, "rankRs20": 8, "rankRs63": 9,
             "rankDelta5d": -3, "stateToken": "FADE"},
            {"name": "B", "grain": "sub_industry", "medianRel1d": 2.0, "rankCoverage1d": 1,
             "medianRel5d": 3.0, "rankCoverage5d": 2, "medianRel20d": None, "rankCoverage20d": 0,
             "medianRel63d": 1.0, "rankCoverage63d": 2, "rankRs20": 2, "rankRs63": 4,
             "rankDelta5d": 7, "stateToken": "ACCEL"},
            {"name": "C", "grain": "industry", "medianRel1d": 90.0, "rankCoverage1d": 1,
             "medianRel5d": 2.0, "rankCoverage5d": 1, "medianRel20d": 100.0, "rankCoverage20d": 1,
             "medianRel63d": 99.0, "rankCoverage63d": 1},
            {"name": "D", "grain": "sub_industry", "medianRel1d": 0.0, "rankCoverage1d": 0,
             "medianRel5d": True, "rankCoverage5d": 4, "medianRel20d": float("nan"), "rankCoverage20d": 4,
             "medianRel63d": "", "rankCoverage63d": 4},
            {"name": "E", "grain": "sub_industry", "medianRel1d": 0.0, "rankCoverage1d": 1,
             "medianRel5d": 0.0, "rankCoverage5d": 1, "medianRel20d": -1.0, "rankCoverage20d": 1,
             "medianRel63d": 0.0, "rankCoverage63d": 1},
        ]

    def test_competition_ties_coverage_and_grain_are_separate(self):
        rows = self.rows()
        assign_window_ranks(rows)
        a, b, c, d, e = rows
        self.assertEqual([x["rank"] for x in a["windowRanks"]], [1, 2, 1, 1])
        self.assertEqual([x["rank"] for x in b["windowRanks"]], [1, 1, None, 2])
        self.assertEqual([x["rank"] for x in e["windowRanks"]], [3, 3, 2, 3])
        self.assertEqual(c["windowRanks"][0]["rank"], 1)
        self.assertEqual(c["windowRanks"][0]["eligibleThemeCount"], 1)
        self.assertEqual(a["windowRanks"][0]["eligibleThemeCount"], 3)

    def test_zero_or_invalid_coverage_values_stay_unknown(self):
        rows = self.rows()
        assign_window_ranks(rows)
        d = next(row for row in rows if row["name"] == "D")
        for entry in d["windowRanks"]:
            self.assertIsNone(entry["rank"])
            self.assertIsNone(entry["value"])
            self.assertEqual(entry["status"], "no-valid-members")

    def test_legacy_rank_inputs_and_order_are_unchanged(self):
        rows = self.rows()
        before = copy.deepcopy(rows)
        assign_window_ranks(rows)
        for current, prior in zip(rows, before):
            for key in ("rankRs20", "rankRs63", "rankDelta5d", "stateToken"):
                self.assertEqual(current.get(key), prior.get(key))
            self.assertEqual(current["name"], prior["name"])

    def test_repeat_assignment_does_not_duplicate_window_entries(self):
        rows = self.rows()
        assign_window_ranks(rows)
        once = copy.deepcopy(rows)
        assign_window_ranks(rows)
        self.assertEqual(rows, once)


if __name__ == "__main__":
    unittest.main()

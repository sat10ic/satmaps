"""tools/test_positions.py — Fixtures for the 7 nightly position engine rules.

Asserts the 7 rules defined in SATMAPS_MASTER_SPEC_2026-09-26.md §5.3:
Rule 1: today's low <= stop -> Stop hit
Rule 2: policy time stop & daysHeld >= 3 & max close < entry + 0.5R -> Time stop
Rule 3: policy partial & high >= partial level & not logged -> Sell 1/3 at +2.0R
Rule 4: close >= entry + 1.0R & stop < entry -> Move stop to breakeven
Rule 5: trail rule met (10-EMA close < ema10 or swing higher low) -> Trail
Rule 6: add-on allowed (aggressive profile & close >= entry + 1.0R) -> Add-on
Rule 7: otherwise -> Hold (openR, day)
"""
from __future__ import annotations

import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
try:
    from tools.positions import evaluate_position
except ImportError:
    from positions import evaluate_position


class TestPositionRules(unittest.TestCase):
    def test_rule_1_stop_hit(self):
        """Rule 1: today's low <= stop -> 'Stop hit at ₹X — exit if not already done'."""
        pos = {
            "sym": "TEST1",
            "entry": 100.0,
            "initialStop": 95.0,
            "stop": 95.0,
            "qty": 50,
            "daysHeld": 2,
            "policy": "P1",
        }
        bar = {"o": 98.0, "h": 101.0, "l": 94.5, "c": 96.0}
        res = evaluate_position(pos, bar)
        self.assertEqual(res["ruleNum"], 1)
        self.assertIn("Stop hit at ₹95.00", res["nextAction"])
        self.assertEqual(res["urgency"], "exit")

    def test_rule_2_time_stop(self):
        """Rule 2: policy time stop & daysHeld >= 3 & max close < entry + 0.5R -> Time stop."""
        pos = {
            "sym": "TEST2",
            "entry": 100.0,
            "initialStop": 90.0,  # R = 10, 0.5R = 5, entry+0.5R = 105.0
            "stop": 90.0,
            "qty": 20,
            "daysHeld": 3,
            "policy": "P4",
            "maxClose": 103.0,
        }
        bar = {"o": 102.0, "h": 104.0, "l": 101.0, "c": 102.5}
        res = evaluate_position(pos, bar)
        self.assertEqual(res["ruleNum"], 2)
        self.assertEqual(res["nextAction"], "Time stop — exit (not +0.5R by day 3)")
        self.assertEqual(res["urgency"], "exit")

    def test_rule_3_partial_target(self):
        """Rule 3: policy partial & high >= partial level & not logged -> Sell ⅓ at ₹X (+2.0R)."""
        pos = {
            "sym": "TEST3",
            "entry": 100.0,
            "initialStop": 90.0,  # R = 10, +2R = 120.0
            "stop": 90.0,
            "qty": 30,
            "daysHeld": 2,
            "policy": "P3",
            "partialLogged": False,
        }
        bar = {"o": 115.0, "h": 121.5, "l": 114.0, "c": 119.0}
        res = evaluate_position(pos, bar)
        self.assertEqual(res["ruleNum"], 3)
        self.assertIn("Sell ⅓ at ₹120.00 (+2.0R)", res["nextAction"])
        self.assertEqual(res["urgency"], "partial")

    def test_rule_4_move_to_breakeven(self):
        """Rule 4: close >= entry + 1R & stop < entry -> Move stop to breakeven ₹entry."""
        pos = {
            "sym": "TEST4",
            "entry": 100.0,
            "initialStop": 90.0,  # R = 10, entry + 1R = 110.0
            "stop": 90.0,
            "qty": 25,
            "daysHeld": 2,
            "policy": "P1",
        }
        bar = {"o": 108.0, "h": 112.0, "l": 107.0, "c": 111.0}
        res = evaluate_position(pos, bar)
        self.assertEqual(res["ruleNum"], 4)
        self.assertEqual(res["nextAction"], "Move stop to breakeven ₹100.00")
        self.assertEqual(res["urgency"], "adjust")

    def test_rule_5_trail_ema(self):
        """Rule 5a: 10-EMA trail violated -> Trail: exit next open."""
        pos = {
            "sym": "TEST5A",
            "entry": 100.0,
            "initialStop": 90.0,
            "stop": 100.0,  # stop already at breakeven
            "qty": 40,
            "daysHeld": 5,
            "policy": "P2",
        }
        bar = {"o": 108.0, "h": 109.0, "l": 103.0, "c": 104.0, "ema10": 106.0}
        res = evaluate_position(pos, bar)
        self.assertEqual(res["ruleNum"], 5)
        self.assertEqual(res["nextAction"], "Trail: exit next open")
        self.assertEqual(res["urgency"], "trail")

    def test_rule_5_trail_higher_low(self):
        """Rule 5b: P6 swing higher low formed above stop -> Raise stop to ₹X."""
        pos = {
            "sym": "TEST5B",
            "entry": 100.0,
            "initialStop": 90.0,
            "stop": 92.0,
            "qty": 30,
            "daysHeld": 6,
            "policy": "P6",
            "higherLow": 97.5,
        }
        bar = {"o": 103.0, "h": 107.0, "l": 102.0, "c": 106.0}
        res = evaluate_position(pos, bar)
        self.assertEqual(res["ruleNum"], 5)
        self.assertEqual(res["nextAction"], "Raise stop to ₹97.50")
        self.assertEqual(res["urgency"], "trail")

    def test_rule_6_add_on_aggressive(self):
        """Rule 6: aggressive profile & close >= entry + 1R & no add yet -> Add-on allowed."""
        pos = {
            "sym": "TEST6",
            "entry": 100.0,
            "initialStop": 90.0,
            "stop": 100.0,  # stop already moved to BE
            "qty": 50,
            "daysHeld": 4,
            "policy": "P1",
            "addLogged": False,
        }
        bar = {"o": 110.0, "h": 114.0, "l": 109.0, "c": 112.0}
        res = evaluate_position(pos, bar, profile="aggressive")
        self.assertEqual(res["ruleNum"], 6)
        self.assertEqual(res["nextAction"], "Add-on allowed: +25 sh at ₹112.00, stop ₹100.00")
        self.assertEqual(res["urgency"], "add")

    def test_rule_7_hold_otherwise(self):
        """Rule 7: normal progressing position -> Hold — nothing to do (openR +nR, day N)."""
        pos = {
            "sym": "TEST7",
            "entry": 100.0,
            "initialStop": 90.0,  # R = 10
            "stop": 90.0,
            "qty": 30,
            "daysHeld": 2,
            "policy": "P1",
        }
        bar = {"o": 103.0, "h": 107.0, "l": 102.0, "c": 106.0}  # openR = +0.6R
        res = evaluate_position(pos, bar)
        self.assertEqual(res["ruleNum"], 7)
        self.assertEqual(res["nextAction"], "Hold — nothing to do (openR +0.6R, day 2)")
        self.assertEqual(res["urgency"], "hold")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python
"""Regression tests for the Pillar-E portfolio book.

These are deliberately pure fixtures: no 22M-row parquet read is needed to prove that
selection uses information available at entry, one effective policy is traded per signal,
and the risk cap is enforced chronologically rather than by future exit order.
"""
from __future__ import annotations

import math
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from portfolio_study import (  # noqa: E402
    collapse_signal_variants,
    max_drawdown,
    p90_drawdown,
    policy_cells_from_gates,
    simulate_book,
    metrics,
)


class PolicySelectionTests(unittest.TestCase):
    def test_policy_matrix_is_the_effective_book_not_every_admitted_cell(self):
        gates = {
            "policy_matrix": {
                "EP|BULL": {"style": "E2", "policy": "P6", "ciLo_val": 0.21},
                "BASE|CHOP": {"style": "E1", "policy": "P4", "ciLo_val": 0.08},
            },
            "admitted_cells": [
                {"family": "EP", "regime": "BULL", "style": "E1", "policy": "P1"},
                {"family": "EP", "regime": "BULL", "style": "E2", "policy": "P6"},
                {"family": "EP", "regime": "BULL", "style": "E3", "policy": "P7"},
            ],
        }
        cells = policy_cells_from_gates(gates)
        self.assertEqual(set(cells), {
            ("EP", "BULL", "E2", "P6"),
            ("BASE", "CHOP", "E1", "P4"),
        })
        self.assertEqual(cells[("EP", "BULL", "E2", "P6")]["ciLo_val"], 0.21)

    def test_same_symbol_session_keeps_one_family_by_gate_strength_not_realised_r(self):
        rows = [
            {"id": "weak-cell-big-winner", "si": 4, "sym": "ABC", "family": "EP",
             "rs63": 95.0, "ci_lo": 0.10, "r": 20.0},
            {"id": "strong-cell-loser", "si": 4, "sym": "ABC", "family": "BASE",
             "rs63": 95.0, "ci_lo": 0.30, "r": -1.0},
            {"id": "other-symbol", "si": 4, "sym": "XYZ", "family": "EP",
             "rs63": 80.0, "ci_lo": 0.10, "r": 0.2},
        ]
        picked, dropped = collapse_signal_variants(rows)
        self.assertEqual([r["id"] for r in picked], ["strong-cell-loser", "other-symbol"])
        self.assertEqual(dropped, 1)


class ChronologicalBookTests(unittest.TestCase):
    @staticmethod
    def _cands(r_a=-1.0, r_b=3.0, r_c=100.0):
        return [
            {"id": "A", "si": 0, "ei": 1, "sym": "A", "family": "BASE",
             "regime": "BULL", "rs63": 100.0, "ci_lo": 0.1, "r": r_a},
            {"id": "B", "si": 0, "ei": 1, "sym": "B", "family": "EP",
             "regime": "BULL", "rs63": 90.0, "ci_lo": 0.5, "r": r_b},
            {"id": "C", "si": 0, "ei": 1, "sym": "C", "family": "EP",
             "regime": "BULL", "rs63": 80.0, "ci_lo": 0.9, "r": r_c},
        ]

    def test_selection_is_ex_ante_and_does_not_change_when_future_outcomes_change(self):
        a = simulate_book(self._cands(), n_days=3, start_capital=100_000,
                          max_open_risk_frac=0.04, risk_per_trade=2_000)
        b = simulate_book(self._cands(r_a=50.0, r_b=-1.0, r_c=-1.0), n_days=3,
                          start_capital=100_000, max_open_risk_frac=0.04,
                          risk_per_trade=2_000)
        self.assertEqual(a["selected_ids"], ["A", "B"])
        self.assertEqual(b["selected_ids"], ["A", "B"])
        self.assertEqual(a["dropped_no_headroom"], 1)
        self.assertEqual(b["dropped_no_headroom"], 1)

    def test_open_risk_never_exceeds_day_start_equity_cap(self):
        cands = self._cands() + [
            {"id": "D", "si": 1, "ei": 2, "sym": "D", "family": "BASE",
             "regime": "BULL", "rs63": 99.0, "ci_lo": 0.2, "r": 0.5},
        ]
        got = simulate_book(cands, n_days=3, start_capital=100_000,
                            max_open_risk_frac=0.04, risk_per_trade=2_000)
        for exposure, equity_start in zip(got["exposure_by_day"], got["equity_start_by_day"]):
            self.assertLessEqual(exposure, max(0.0, equity_start * 0.04) + 1e-9)
        # Day-1 entrants cannot recycle the P&L of positions that also exit on day 1.
        self.assertNotIn("D", got["selected_ids"])

    def test_sortino_uses_annualisation_as_a_multiplier(self):
        equity = [100.0, 101.0, 100.0, 102.0, 101.0, 104.0] * 10
        import numpy as np
        eq = np.asarray(equity, dtype=float)
        rets = np.diff(eq) / np.abs(eq[:-1])
        down = rets[rets < 0]
        expected = rets.mean() / down.std(ddof=1) * math.sqrt(252)
        got = metrics(eq, np.zeros(len(eq)), np.zeros(len(eq)))["sortino"]
        self.assertAlmostEqual(got, expected, places=12)

    def test_p90_drawdown_resamples_return_blocks_not_existing_equity_windows(self):
        import numpy as np
        rets = np.zeros(120, dtype=float)
        rets[[10, 40, 70, 100]] = -0.10
        eq = 100.0 * np.cumprod(np.r_[1.0, 1.0 + rets])
        observed, _ = max_drawdown(eq)
        boot = p90_drawdown(eq, w=600, seed=7)
        # Repeating sampled loss blocks creates a fatter 90th-percentile path than the
        # one observed sequence. Merely slicing the existing curve returns `observed`.
        self.assertGreater(boot, observed + 0.01)


if __name__ == "__main__":
    unittest.main(verbosity=2)

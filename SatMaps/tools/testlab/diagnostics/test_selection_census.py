# -*- coding: utf-8 -*-
"""Tests for the selection census: control matching, the as-of guard and one hand-computed cell."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "testlab" / "diagnostics"))
sys.path.insert(0, str(ROOT / "web" / "tools"))
sys.path.insert(0, str(ROOT))

import call_autopsy as CA  # noqa: E402
import selection_census as SC  # noqa: E402


class FakeBars:
    """Minimal Bars surface for control matching."""

    def __init__(self, adrs, tier_members=None):
        self.dates = ["2026-01-05"]
        self.symbols = [f"S{i}" for i in range(len(adrs))]
        self.sidx = {s: i for i, s in enumerate(self.symbols)}
        self.m = len(adrs)
        self.n = 1
        self._adrs = list(adrs)
        self._members = list(range(len(adrs))) if tier_members is None else list(tier_members)
        self.C = np.zeros((1, self.m), dtype=float)

    def adr20(self, i, j):
        v = self._adrs[j]
        return None if v is None else float(v)

    def pool(self, i, tier_ix):
        return np.array(self._members, dtype=int)


def test_control_matching_same_date_tier_band_and_seed():
    bars = FakeBars([2.0, 2.1, 4.0, 1.0, 10.0])
    a = SC.control_indices(bars, 0, 0, 0, 2.0, {}, k=3)
    b = SC.control_indices(bars, 0, 0, 0, 2.0, {}, k=3)
    assert a == b, "control draw must be deterministic"
    assert 0 not in a, "the call symbol must never be its own control"
    assert set(a) == {1, 2, 3}, "ADR band 0.5-2.0x must be respected"
    assert len(a) == 3


def test_control_matching_falls_back_to_nearest_adr():
    bars = FakeBars([2.0, 10.0, 12.0, 14.0])
    a = SC.control_indices(bars, 0, 0, 0, 2.0, {}, k=2)
    assert 0 not in a and len(a) == 2
    assert set(a) == {1, 2}, "nearest |log ADR ratio| names fill the shortfall"


def _frames(mutate=False):
    dates = pd.bdate_range("2026-01-05", periods=30).strftime("%Y-%m-%d").tolist()
    syms = ["CALL", "C1", "C2", "C3"]
    n, m = len(dates), len(syms)
    close = np.full((n, m), 100.0)
    high = close + 2.0
    low = close - 2.0
    open_ = close.copy()
    if mutate:
        close[21:, 0] = close[21:, 0] * 2.0
        high[21:, 0] = high[21:, 0] * 2.0
        low[21:, 0] = low[21:, 0] * 0.95
    data = {}
    for key, arr in (("open", open_), ("high", high), ("low", low),
                     ("close", close), ("volume", np.full((n, m), 1000.0)),
                     ("turnover_lacs", np.full((n, m), 100000.0))):
        data[key] = pd.DataFrame(arr, index=dates, columns=syms)
    return data


def test_asof_guard_future_bars_do_not_change_past_fields():
    bars1 = CA.Bars(_frames(mutate=False))
    bars2 = CA.Bars(_frames(mutate=True))
    i = 20
    assert bars1.adr20(i, 0) == bars2.adr20(i, 0)
    assert bars1.tier_at(i, 0) == bars2.tier_at(i, 0)
    assert list(bars1.pool(i, bars1.tier_ix(i, 0))) == list(bars2.pool(i, bars2.tier_ix(i, 0)))
    assert SC.fwd_adr_guarded(bars1, i, 0, 1) is not None
    assert SC.fwd_adr_guarded(bars2, i, 0, 1) is None, "a 2x close inside the window is a scale break"


def test_hand_computed_selection_cell():
    """Call 100 -> 104 (ADR 2%), ten controls 100 -> 102 (ADR 2%): lift = 2.0 - 1.0 = 1.0 ADR."""
    n_sym = 11
    call = np.array([[100.0], [104.0]])
    ctrl = np.array([[100.0], [102.0]])
    C = np.hstack([call, np.repeat(ctrl, n_sym - 1, axis=1)])

    class B:
        n = 2
        m = n_sym

        def __init__(self):
            self.C = C

        def adr20(self, i, j):
            return 2.0

        def fwd_adr(self, i, j, h):
            return None

    ev = {"i": 0, "j": 0, "adr": 2.0, "controls": list(range(1, n_sym)), "tier_ix": 0}
    out = SC.selection_metrics(B(), ev, {})
    d1 = out["horizons"][1]
    assert d1["call"] == pytest.approx(2.0, abs=1e-12)
    assert d1["control"] == pytest.approx(1.0, abs=1e-12)
    assert d1["lift"] == pytest.approx(1.0, abs=1e-12)
    assert d1["n_controls"] == 10

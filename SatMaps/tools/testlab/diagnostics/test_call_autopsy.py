# -*- coding: utf-8 -*-
"""Synthetic-only tests for tools/testlab/diagnostics/call_autopsy.py.

The testlab conftest forbids real bhav/regime loaders; every test here passes a
synthetic Bars object directly. No production file is read or written.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # tools/testlab/diagnostics
import call_autopsy as CA  # noqa: E402


DATES = ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08", "2026-01-09", "2026-01-12"]
LONG_DATES = DATES + [f"2026-01-{d:02d}" for d in range(13, 19)]


def make_bars(rows_by_symbol, dates=DATES):
    """rows_by_symbol: {sym: [(o,h,l,c), ...]} with one row per date."""
    syms = list(rows_by_symbol)
    frames = {}
    for k, ix in (("open", 0), ("high", 1), ("low", 2), ("close", 3)):
        frames[k] = pd.DataFrame(
            [[rows_by_symbol[s][i][ix] for s in syms] for i in range(len(dates))],
            index=dates, columns=syms, dtype=float)
    frames["volume"] = pd.DataFrame(1.0, index=dates, columns=syms)
    frames["turnover_lacs"] = pd.DataFrame(100000.0, index=dates, columns=syms)   # Rs 1000 Cr -> ge50cr
    return CA.Bars(frames)


def flat(c, n=6):
    return [(c, c, c, c)] * n


# --------------------------------------------------------------------------- stage arithmetic
def test_hand_fixture_stop_before_time3():
    sym = "AAA"
    bars = make_bars({sym: [
        (100, 101, 99, 100),      # signal day
        (100, 101, 94.9, 96),     # day 1: stop 95 hit
        (96, 97, 95, 96),
        (96, 97, 95, 96),
        (96, 97, 95, 96),
        (97, 98, 96, 97),         # day 5 close for the counterfactual
    ]})
    out = CA.fill_and_rule(bars, 0, 0, 100.0, 95.0, "ge50cr")
    assert out["filled"] is True
    assert out["exit_kind"] == "stop" and out["exit_day"] == 1
    assert out["exit_price"] == 95.0
    assert out["grossR"] == pytest.approx(-1.0)
    cost = (0.0010 * 100.0 + 0.0015 * 95.0) / 5.0
    assert out["costR"] == pytest.approx(round(cost, 4))
    assert out["netR"] == pytest.approx(round(-1.0 - cost, 4))
    w = out["waterfall"]
    assert w["selection_R"] == pytest.approx((97.0 - 100.0) / 5.0)
    assert w["entry_delta_R"] == pytest.approx(0.0)
    assert w["stop_delta_R"] == pytest.approx(-1.0 - (97.0 - 100.0) / 5.0)
    assert w["exit_delta_R"] == pytest.approx(0.0)
    assert w["cost_delta_R"] == pytest.approx(-cost)
    assert sum(w[k] for k in ("selection_R", "entry_delta_R", "stop_delta_R", "exit_delta_R", "cost_delta_R")) == pytest.approx(w["netR"], abs=1e-3)


def test_hand_fixture_time3_exit():
    sym = "BBB"
    bars = make_bars({sym: [
        (100, 101, 99, 100),      # signal
        (100, 104, 99, 103),      # day 1
        (103, 105, 100, 104),     # day 2
        (104, 103, 99, 101),      # day 3 close 101 < 102.5 -> time3
        (101, 104, 100, 105),
        (105, 109, 104, 108),     # day 5 close
    ]})
    out = CA.fill_and_rule(bars, 0, 0, 100.0, 95.0, "ge50cr")
    assert out["exit_kind"] == "time3" and out["exit_day"] == 3
    assert out["exit_price"] == 101.0
    assert out["grossR"] == pytest.approx(0.2)
    w = out["waterfall"]
    assert w["selection_R"] == pytest.approx((108.0 - 100.0) / 5.0)
    assert w["entry_delta_R"] == pytest.approx(0.0)
    assert w["stop_delta_R"] == pytest.approx(0.0)
    assert w["exit_delta_R"] == pytest.approx(0.2 - (108.0 - 100.0) / 5.0)
    assert sum(w[k] for k in ("selection_R", "entry_delta_R", "stop_delta_R", "exit_delta_R", "cost_delta_R")) == pytest.approx(w["netR"], abs=1e-3)


def test_hand_fixture_gap_fill_and_gap_through_stop():
    sym = "CCC"
    bars = make_bars({sym: [
        (100, 101, 99, 100),      # signal
        (103, 104, 96, 100),      # day 1: fill max(100,103)=103
        (90, 92, 89, 91),         # day 2: gap through stop 95 -> fill 90
        (91, 92, 90, 91),
        (91, 92, 90, 91),
        (91, 92, 90, 91),
    ]})
    out = CA.fill_and_rule(bars, 0, 0, 100.0, 95.0, "ge50cr")
    assert out["fill"] == 103.0 and out["risk"] == 8.0
    assert out["slippage_pct"] == pytest.approx(3.0)
    assert out["gap_through"] is True
    assert out["stop_gap"] is True and out["exit_day"] == 2
    assert out["exit_price"] == 90.0
    assert out["grossR"] == pytest.approx((90.0 - 103.0) / 8.0)
    w = out["waterfall"]
    assert w["entry_delta_R"] == pytest.approx((100.0 - 103.0) / 8.0)
    assert sum(w[k] for k in ("selection_R", "entry_delta_R", "stop_delta_R", "exit_delta_R", "cost_delta_R")) == pytest.approx(w["netR"], abs=1e-3)


# --------------------------------------------------------------------------- no look-ahead
def _control_bars(future_high=200.0):
    rows = {}
    for sym in ("AAA", "BBB", "CCC", "DDD", "EEE"):
        rows[sym] = [(100, 101, 99, 100)] * 11 + [(100, future_high, 99, future_high)] * (len(LONG_DATES) - 11)
    return make_bars(rows, LONG_DATES)


def test_control_selection_ignores_future_prices():
    a = _control_bars(200.0)
    b = _control_bars(120.0)
    # index 10 is the signal (10 prior ADR observations); index 11 is future
    ia, _ = CA.control_sample(a, 10, 0, CA.TIER_IX["ge50cr"], 1, k=4, seed=0)
    ib, _ = CA.control_sample(b, 10, 0, CA.TIER_IX["ge50cr"], 1, k=4, seed=0)
    assert ia and ia == ib
    # the measured control return legitimately uses the future bar, so it may differ
    assert a.fwd_adr(10, ia[0], 1) != b.fwd_adr(10, ib[0], 1)


def test_context_window_uses_only_sessions_at_or_before_signal(tmp_path, monkeypatch):
    p = tmp_path / "ep.jsonl"
    p.write_text("\n".join([
        json.dumps({"symbol": "AAA", "filing_day": "2026-01-06"}),   # signal day: counts
        json.dumps({"symbol": "BBB", "filing_day": "2026-01-07"}),   # after signal: must not count
    ]) + "\n", encoding="utf-8")
    monkeypatch.setattr(CA, "EP_EARNINGS", p)
    calls = [
        {"session": "2026-01-06", "symbol": "AAA"},
        {"session": "2026-01-06", "symbol": "BBB"},
        {"session": "2026-01-06", "symbol": "CCC"},
    ]
    bars = make_bars({s: flat(100.0) for s in ("AAA", "BBB", "CCC")})
    CA._attach_ep_context(calls, bars)
    assert calls[0]["results_recent_5s"] is True
    assert calls[1]["results_recent_5s"] is False
    assert calls[2]["results_recent_5s"] is False

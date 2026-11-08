# -*- coding: utf-8 -*-
"""Synthetic hand fixtures for tools/testlab/diagnostics/mechanics_test.py.

The testlab conftest forbids real bhav/regime loaders; every fixture passes a
synthetic Bars object and an explicit ADR20 value.
"""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # tools/testlab/diagnostics
import call_autopsy as CA  # noqa: E402
import mechanics_test as MT  # noqa: E402


DATES = ["2026-01-05", "2026-01-06", "2026-01-07", "2026-01-08", "2026-01-09", "2026-01-12"]


def make_bars(rows_by_symbol, dates=DATES):
    syms = list(rows_by_symbol)
    frames = {}
    for k, ix in (("open", 0), ("high", 1), ("low", 2), ("close", 3)):
        frames[k] = pd.DataFrame(
            [[rows_by_symbol[s][i][ix] for s in syms] for i in range(len(dates))],
            index=dates, columns=syms, dtype=float)
    frames["volume"] = pd.DataFrame(1.0, index=dates, columns=syms)
    frames["turnover_lacs"] = pd.DataFrame(100000.0, index=dates, columns=syms)   # ge50cr
    return CA.Bars(frames)


BASE = {"id": "baseline", "stop_k": None, "entry": "buy_stop", "gap_g": None}
V1_1 = {"id": "v1_1.0", "stop_k": 1.0, "entry": "buy_stop", "gap_g": None}
V2_025 = {"id": "v2_0.25", "stop_k": None, "entry": "gap", "gap_g": 0.25}
V2_05 = {"id": "v2_0.5", "stop_k": None, "entry": "gap", "gap_g": 0.5}
V3 = {"id": "v3_limit", "stop_k": None, "entry": "limit", "gap_g": None}


def test_stop_floor_resize_keeps_rupee_risk_constant():
    bars = make_bars({"AAA": [
        (100, 101, 99, 100),      # signal
        (100, 102, 94, 96),       # baseline stop 95 hit; V1 stop 90 survives
        (96, 97, 93, 94),
        (94, 95, 91, 92),         # day-3 close 92 < 100 + 0.5*10 -> time3
        (92, 93, 91, 92),
        (92, 93, 91, 92),
    ]})
    rupee_risk = 1000.0
    old = MT.simulate(bars, 0, 0, 100.0, 95.0, 10.0, "ge50cr", BASE)
    new = MT.simulate(bars, 0, 0, 100.0, 95.0, 10.0, "ge50cr", V1_1)

    assert old["filled"] and new["filled"]
    assert old["stop"] == 95.0 and old["risk"] == 5.0
    assert new["stop"] == 90.0 and new["risk"] == 10.0
    assert old["exit_kind"] == "stop" and old["exit_price"] == 95.0
    assert new["exit_kind"] == "time3" and new["exit_price"] == 92.0

    old_qty = rupee_risk / old["risk"]
    new_qty = rupee_risk / new["risk"]
    assert old_qty * old["risk"] == pytest.approx(rupee_risk)
    assert new_qty * new["risk"] == pytest.approx(rupee_risk)
    assert new_qty == pytest.approx(old_qty / 2.0)

    assert old["grossR"] == pytest.approx(-1.0)
    assert new["grossR"] == pytest.approx((92.0 - 100.0) / 10.0)
    loss_old = old_qty * (95.0 - 100.0)
    loss_new = new_qty * (92.0 - 100.0)
    assert loss_old == pytest.approx(-rupee_risk)
    assert abs(loss_new) < rupee_risk


def test_gap_skip_only_when_open_gap_exceeds_threshold():
    bars = make_bars({"BBB": [
        (100, 101, 99, 100),      # signal
        (101, 102, 100.5, 101),   # open gap = 1.0 / 100 / 2% = 0.5 ADR
        (101, 102, 100, 101),
        (101, 102, 100, 101),
        (101, 102, 100, 101),
        (101, 102, 100, 101),
    ]})
    skipped = MT.simulate(bars, 0, 0, 100.0, 95.0, 2.0, "ge50cr", V2_025)
    filled = MT.simulate(bars, 0, 0, 100.0, 95.0, 2.0, "ge50cr", V2_05)
    base = MT.simulate(bars, 0, 0, 100.0, 95.0, 2.0, "ge50cr", BASE)

    assert skipped["filled"] is False and skipped["reason"] == "gap skip"
    assert filled["filled"] is True and filled["fill"] == 101.0
    assert base["filled"] is True and base["fill"] == 101.0


def test_limit_at_trigger_fills_only_on_trade_back():
    filled_bars = make_bars({"CCC": [
        (100, 101, 99, 100),      # signal
        (102, 103, 99.5, 102),    # gaps up, trades back through 100
        (102, 103, 101, 102),
        (102, 103, 101, 102),
        (102, 103, 101, 102),
        (102, 103, 101, 102),
    ]})
    missed_bars = make_bars({"CCC": [
        (100, 101, 99, 100),
        (102, 103, 100.5, 102),   # gaps up, low never reaches 100
        (102, 103, 101, 102),
        (102, 103, 101, 102),
        (102, 103, 101, 102),
        (102, 103, 101, 102),
    ]})
    below_bars = make_bars({"CCC": [
        (100, 101, 99, 100),
        (99, 99.5, 98, 99),       # never trades up to the trigger
        (99, 100, 98, 99),
        (99, 100, 98, 99),
        (99, 100, 98, 99),
        (99, 100, 98, 99),
    ]})
    base = MT.simulate(filled_bars, 0, 0, 100.0, 95.0, 2.0, "ge50cr", BASE)
    limit = MT.simulate(filled_bars, 0, 0, 100.0, 95.0, 2.0, "ge50cr", V3)
    missed = MT.simulate(missed_bars, 0, 0, 100.0, 95.0, 2.0, "ge50cr", V3)
    below = MT.simulate(below_bars, 0, 0, 100.0, 95.0, 2.0, "ge50cr", V3)

    assert base["fill"] == 102.0
    assert limit["filled"] is True and limit["fill"] == 100.0
    assert missed["filled"] is False and missed["reason"] == "limit not touched"
    assert below["filled"] is False and below["reason"] == "next high below trigger"


def test_baseline_reproduces_call_autopsy_rule():
    bars = make_bars({"DDD": [
        (100, 101, 99, 100),
        (100, 102, 94, 96),
        (96, 97, 93, 94),
        (94, 95, 91, 92),
        (92, 93, 91, 92),
        (92, 93, 91, 92),
    ]})
    ours = MT.simulate(bars, 0, 0, 100.0, 95.0, 10.0, "ge50cr", BASE)
    autopsy = CA.fill_and_rule(bars, 0, 0, 100.0, 95.0, "ge50cr")
    for key in ("filled", "fill", "risk", "exit_kind", "exit_day", "exit_price", "grossR", "costR", "netR"):
        assert ours[key] == pytest.approx(autopsy[key]) if key != "exit_kind" else ours[key] == autopsy[key]

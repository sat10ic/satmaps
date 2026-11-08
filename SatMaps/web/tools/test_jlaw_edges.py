"""Synthetic tests for the J Law edge helpers and the study's pre-registration gate.

All prices and dates are invented; no market-data loader is called. The study module is imported for its axes,
cell declarations and the grid registration path only - never for outcomes.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[2]
for p in (str(ROOT), str(ROOT / "web" / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

import jlaw_edges as J


# ---------------------------------------------------------------- synthetic panel helpers
def business_days(n, start="2024-01-01"):
    out, d = [], dt.date.fromisoformat(start)
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def panel(closes, highs=None, lows=None, turns=None, syms=("AAA",), start="2024-01-01"):
    closes = np.asarray(closes, dtype="float64")
    if closes.ndim == 1:
        closes = closes[:, None]
    n, m = closes.shape
    highs = np.asarray(highs, dtype="float64") if highs is not None else closes * 1.005
    lows = np.asarray(lows, dtype="float64") if lows is not None else closes * 0.995
    highs = highs[:, None] if highs.ndim == 1 else highs
    lows = lows[:, None] if lows.ndim == 1 else lows
    turns = np.ones_like(closes) * 1000.0 if turns is None else np.asarray(turns, dtype="float64")
    turns = turns[:, None] if turns.ndim == 1 else turns
    return J.Market(business_days(n, start), list(syms), closes, highs, lows, turns)


def series(n=200, step=0.002, base=100.0):
    return base * np.power(1.0 + step, np.arange(n))


# ---------------------------------------------------------------- market view
def test_market_rejects_bad_shapes_and_unsorted_dates():
    with pytest.raises(ValueError):
        J.Market(["2024-01-02", "2024-01-01"], ["A"], [[1.0], [1.0]], [[1.0], [1.0]], [[1.0], [1.0]])
    with pytest.raises(ValueError):
        J.Market(["2024-01-01"], ["A", "B"], [[1.0]], [[1.0]], [[1.0]])


def test_index_lookup_is_exact_then_upper():
    m = panel([100, 101], syms=("abc",))
    assert m.index("abc") == 0
    assert m.index("ABC") == 0
    assert m.index("ZZZ") is None


# ---------------------------------------------------------------- one: confluence
def test_confluence_finds_the_ma_zone_on_a_pullback_to_the_20_day_average():
    closes = series(200, step=0.001)
    ema20 = J._ema(closes, 20)[-1]
    lows = closes * 0.999
    lows[-5:] = ema20 * 0.999            # the last five sessions sit on the 20-day average
    m = panel(closes, closes * 1.001, lows)
    out = J.confluence(m, "AAA", 199)
    assert out["available"] is True
    assert "ma_zone" in out["present"]
    assert out["count"] >= 1
    assert "floor" in out["text"]


def test_confluence_absent_when_every_average_is_far_below_the_pullback_low():
    # a long, steep trend: the pullback low sits many ADRs above the 20/50-day averages
    closes = 100.0 * np.power(1.02, np.arange(120))
    m = panel(closes, highs=closes * 1.002, lows=closes * 0.998)
    out = J.confluence(m, "AAA", 119, low=float(closes[-1]) * 0.999)
    assert out["available"] is True
    assert out["count"] == 0
    assert out["present"] == []
    assert "no floor" in out["text"]


def test_confluence_old_ceiling_now_floor():
    n = 200
    closes = np.full(n, 100.0)
    highs = np.full(n, 100.5)
    lows = np.full(n, 99.5)
    highs[100] = 101.0                    # a confirmed pivot high (5 bars either side are lower)
    closes[120:140] = 101.6               # price breaks above the old ceiling
    highs[120:140] = 102.0
    lows[120:140] = 101.2
    lows[180:] = 100.8                    # ... and comes back to sit on it
    closes[180:] = 101.0
    highs[180:] = 101.2
    m = panel(closes, highs=highs, lows=lows)
    out = J.confluence(m, "AAA", n - 1)
    assert "old_ceiling" in out["present"]
    assert out["levels"]["oldCeiling"] == pytest.approx(101.0, abs=0.01)


def test_confluence_band_cut_is_three_two_one():
    assert J.confluence_band(4) == "ge3"
    assert J.confluence_band(3) == "ge3"
    assert J.confluence_band(2) == "mid"
    assert J.confluence_band(1) == "le1"
    assert J.confluence_band(0) == "le1"
    assert J.confluence_band(None) == "na"      # not computable is not evidence of two floors


def test_confluence_counts_the_weekly_pivot_as_a_floor(monkeypatch):
    # LEMONTREE 2026-10-26: weekly pivotHit true, stack count stuck at 1 because the pivot was never counted
    m = panel(series(200, step=0.001))
    monkeypatch.setattr(J, "weekly_support", lambda *a, **k: dict(
        available=True, present=True, maHit=False, pivotHit=True, weeklyMa20=None, pivotLevel=98.0))
    out = J.confluence(m, "AAA", 199, low=98.2)
    assert "weekly_pivot" in out["present"]
    assert out["levels"]["weeklyPivot"] == 98.0
    assert "prior weekly low" in out["text"]


def test_confluence_missing_symbol_is_not_an_exception():
    m = panel(series(80))
    out = J.confluence(m, "NOPE", 79)
    assert out["available"] is False
    assert out["count"] is None


# ---------------------------------------------------------------- two: weekly
def test_weekly_resampling_has_no_lookahead():
    closes = series(180)
    m1 = panel(closes)
    t = 150
    a = J.weekly_support(m1, "AAA", t)
    # a longer panel whose rows after t are wildly different must not change the reading at t
    longer = np.concatenate([closes[:t + 1], closes[t + 1:] * 5.0])
    m2 = panel(longer)
    b = J.weekly_support(m2, "AAA", t)
    assert a["weeklyMa20"] == b["weeklyMa20"]
    assert a["present"] == b["present"]
    assert a["weeks"] == b["weeks"]


def test_weekly_partial_week_flag():
    dates = business_days(60)
    closes = np.linspace(100, 110, 60)
    m = J.Market(dates, ["AAA"], closes.reshape(-1, 1), (closes * 1.01).reshape(-1, 1),
                 (closes * 0.99).reshape(-1, 1), None)
    last = dt.date.fromisoformat(dates[-1])
    out = J.weekly_support(m, "AAA", len(dates) - 1)
    assert out["partialWeek"] is (last.weekday() != 4)


def test_weekly_bars_are_fridays_in_ascending_order():
    m = panel(series(30))
    bars, _partial = J.weekly_bars(m, 0, 29)
    assert len(bars) >= 5
    for b in bars:
        assert dt.date.fromisoformat(b["friday"]).weekday() == 4
    assert [b["friday"] for b in bars] == sorted({b["friday"] for b in bars})
    assert all(b["low"] <= b["close"] <= b["high"] for b in bars)


def test_weekly_bar_close_is_the_last_daily_close_of_its_week():
    m = panel(series(30))
    bars, _ = J.weekly_bars(m, 0, 29)
    last_week_end = max(m.dates)
    assert bars[-1]["close"] == pytest.approx(float(m.close[-1, 0]))
    assert bars[-1]["friday"] >= last_week_end


# ---------------------------------------------------------------- three: momentum first
def _burst_panel(rvol_mult=3.0, n=120, burst_at=100):
    # a clean +3% burst day on 3x volume, then a drift back, then the pullback low near the end
    closes = np.full(n, 100.0)
    closes[burst_at] = 103.0
    closes[burst_at + 1:] = 103.0 - 0.01 * np.arange(1, n - burst_at)
    highs, lows = closes * 1.005, closes * 0.995
    turns = np.ones(n) * 1000.0
    turns[burst_at] = 1000.0 * rvol_mult
    return panel(closes, highs, lows, turns)


def test_momentum_first_single_day_burst_and_catalyst():
    m = _burst_panel()
    burst = m.dates[100]
    out = J.momentum_first(m, "AAA", len(m.dates) - 1, results={burst: {"AAA"}}, coverage=(m.dates[0], m.dates[-1]))
    assert out["present"] is True
    assert out["kind"] == "single_day"
    assert out["catalyst"] is True
    assert out["catalystDate"] == burst


def test_momentum_first_catalyst_is_unknown_outside_feed_coverage():
    m = _burst_panel()
    last = m.dates[-1]
    out = J.momentum_first(m, "AAA", len(m.dates) - 1, results={}, coverage=(last, last))
    assert out["present"] is True
    assert out["catalyst"] is None            # not False: the feed simply does not reach this date


def test_momentum_first_absent_without_a_burst():
    closes = np.full(120, 100.0)
    m = panel(closes)
    out = J.momentum_first(m, "AAA", 119, results={}, coverage=(m.dates[0], m.dates[-1]))
    assert out["present"] is False
    assert out["kind"] is None


def test_momentum_first_needs_volume():
    m = _burst_panel(rvol_mult=1.0)
    out = J.momentum_first(m, "AAA", len(m.dates) - 1)
    assert out["present"] is False


# ---------------------------------------------------------------- four: sympathy
def _sympathy_panel():
    n = 120
    lagger = np.full(n, 100.0)
    leader = np.full(n, 100.0)
    lagger[118] = 103.0          # +3% on a ~1% range = 3 ADR, inside the 5-session look-back
    leader[117] = 104.0          # the leader reported the session before
    return panel(np.vstack([lagger, leader]).T, syms=("LAG", "LEAD"),
                 highs=np.vstack([lagger, leader]).T * 1.005,
                 lows=np.vstack([lagger, leader]).T * 0.995)


def test_sympathy_matches_the_leader_and_its_catalyst_date():
    m = _sympathy_panel()
    cat = m.dates[117]
    out = J.sympathy(m, "LAG", len(m.dates) - 1, peers=("LEAD",), leaders=("LEAD",), catalysts={cat: {"LEAD"}})
    assert out["present"] is True
    assert out["peer"] == "LEAD"
    assert out["catalystDate"] == cat
    assert out["day"] == m.dates[118]


def test_sympathy_absent_without_a_catalyst_day():
    m = _sympathy_panel()
    out = J.sympathy(m, "LAG", len(m.dates) - 1, peers=("LEAD",), leaders=("LEAD",), catalysts={})
    assert out["present"] is False


def test_sympathy_absent_without_peers():
    m = _sympathy_panel()
    out = J.sympathy(m, "LAG", len(m.dates) - 1, peers=(), catalysts={})
    assert out["available"] is False


# ---------------------------------------------------------------- five: zero-cost point
def test_zero_cost_point_at_seventy_percent():
    out = J.zero_cost_point(100, 170)
    assert out["fraction"] == pytest.approx(1 / 1.7, abs=1e-4)
    assert out["fraction"] == pytest.approx(0.5882, abs=1e-4)
    assert out["sharesPer100"] == pytest.approx(58.82, abs=0.01)
    assert "Sell 59 of 100 shares" in out["text"]


def test_zero_cost_point_boundaries():
    assert J.zero_cost_point(100, 200)["fraction"] == pytest.approx(0.5)
    assert J.zero_cost_point(100, 100)["fraction"] == pytest.approx(1.0)
    assert J.zero_cost_point(100, 100)["gainPct"] == 0.0
    assert J.zero_cost_point(100, 50)["fraction"] == pytest.approx(2.0)      # > 1: no free shares yet
    assert J.zero_cost_point(0, 100)["valid"] is False
    assert J.zero_cost_point(100, -1)["valid"] is False
    assert J.zero_cost_point("x", 100)["valid"] is False


# ---------------------------------------------------------------- definitions
def test_every_layman_label_is_one_line():
    assert J.DEFS
    for key, text in J.DEFS.items():
        assert isinstance(text, str) and text and "\n" not in text


# ---------------------------------------------------------------- the study: cells and study set
def test_study_cells_put_the_edge_axis_last_and_gate_three_way():
    from tools.testlab import study_jlaw as S
    two = {}
    for level in ("FLUSH", "STRIKE"):
        two[("confluence", "regime", level)] = {"present": 40, "absent": 40}
    two[("confluence", "archetype", "LP")] = {"present": 40, "absent": 0}   # one-sided: not declared
    two[("confluence", "archetype", "UR")] = {"present": 20, "absent": 40}  # thin side: not declared
    three = {("confluence", "LP", "STRIKE"): {"present": 40, "absent": 40},
             ("confluence", "LP", "FLUSH"): {"present": 2, "absent": 40}}
    cells = S.declared_cells(two, three)
    assert all(cell[-1][0] == "e_confluence" for cell in cells)
    assert (("regime", "STRIKE"), ("e_confluence", "ge3")) in cells
    assert (("regime", "STRIKE"), ("e_confluence", "le1")) in cells
    assert not any(cell[0] == ("archetype", "LP") and len(cell) == 2 for cell in cells)   # N < MIN_N
    assert (("archetype", "LP"), ("regime", "STRIKE"), ("e_confluence", "ge3")) in cells
    assert not any(len(cell) == 3 and cell[1] == ("regime", "FLUSH") for cell in cells)  # 3 < THREE_WAY_N


def test_study_set_keeps_only_fresh_classified_events():
    from tools.testlab import study_jlaw as S
    events = [dict(fresh=True), dict(fresh=False), dict(fresh=True, _drop="regime unknown")]
    assert S._study_set(events) == [dict(fresh=True)]


# ---------------------------------------------------------------- the study: pre-registration refuses changes
def test_prereg_refuses_changed_cells(tmp_path):
    from tools.testlab import grid as GRID
    from tools.testlab import prereg as PREREG
    from tools.testlab import study_jlaw as S
    base = [(("regime", "STRIKE"), ("e_confluence", "ge3")),
            (("regime", "STRIKE"), ("e_confluence", "le1"))]
    changed = [(("regime", "STRIKE"), ("e_confluence", "ge3")),
               (("regime", "STRIKE"), ("e_confluence", "mid"))]
    cfg = GRID.GridConfig(window_start="2021-06-01", window_end="2022-12-30", cells=tuple(base),
                          bars=GRID.PassBars(min_n=100, thin_n=30, fdr=.10), boots=200)
    rec = GRID.registration_record(S.AXES, cfg)
    path = PREREG.write_registration(rec, "jlaw_study_test", directory=tmp_path)
    assert GRID.require_registration(path, rec)["hash"] == rec["hash"]
    cfg2 = GRID.GridConfig(window_start="2021-06-01", window_end="2022-12-30", cells=tuple(changed),
                           bars=GRID.PassBars(min_n=100, thin_n=30, fdr=.10), boots=200)
    with pytest.raises(ValueError):
        GRID.require_registration(path, GRID.registration_record(S.AXES, cfg2))


def test_registration_is_immutable(tmp_path):
    from tools.testlab import grid as GRID
    from tools.testlab import prereg as PREREG
    from tools.testlab import study_jlaw as S
    cells = [(("regime", "STRIKE"), ("e_weekly", "present")),
             (("regime", "STRIKE"), ("e_weekly", "absent"))]
    cfg = GRID.GridConfig(window_start="2021-06-01", window_end="2022-12-30", cells=tuple(cells),
                          bars=GRID.PassBars(min_n=100, thin_n=30, fdr=.10), boots=200)
    rec = GRID.registration_record(S.AXES, cfg)
    PREREG.write_registration(rec, "jlaw_dup", directory=tmp_path)
    with pytest.raises(FileExistsError):
        PREREG.write_registration(rec, "jlaw_dup", directory=tmp_path)


# ---------------------------------------------------------------- the study: statistics helpers
def test_delta_bootstrap_detects_a_positive_separation():
    from tools.testlab import study_jlaw as S
    rng = np.random.default_rng(7)
    dates = [f"2024-{m:02d}-{d:02d}" for m in range(1, 7) for d in (1, 8, 15, 22)]
    present = [dict(date=dates[i % len(dates)], net_r=0.6 + float(rng.normal(0, .1))) for i in range(200)]
    absent = [dict(date=dates[i % len(dates)], net_r=-0.1 + float(rng.normal(0, .1))) for i in range(200)]
    out = S._delta_bootstrap(present, absent, boots=400, seed=1)
    assert out["delta"] == pytest.approx(0.7, abs=0.05)
    assert out["ci"][0] > 0
    assert out["p_value"] < 0.01


def test_delta_bootstrap_needs_both_sides():
    from tools.testlab import study_jlaw as S
    assert S._delta_bootstrap([dict(date="2024-01-01", net_r=1.0)], [], boots=200) is None


def test_round_trip_flags_reach_then_stop():
    from tools.testlab import study_jlaw as S
    entry, stop = 100.0, 90.0
    hi = np.array([101.0, 108.0, 102.0, 89.0, 95.0])      # +0.8R reached on day 2, stopped on day 4
    lo = np.array([99.0, 100.0, 95.0, 88.0, 90.0])
    assert S._round_trip(hi, lo, entry, stop) is True
    hi2 = np.array([101.0, 89.0, 96.0, 97.0, 98.0])       # stopped first
    lo2 = np.array([99.0, 88.0, 95.0, 96.0, 97.0])
    assert S._round_trip(hi2, lo2, entry, stop) is False


def test_scale_breaks_read_the_real_open_as_well_as_the_close():
    from tools.testlab import study_jlaw as S
    c = np.array([100.0, 100.0, 200.0, 200.0])                      # bar 2 closes +100% (beyond SPLIT_HI 1.8)
    o_flat = np.array([100.0, 100.0, 200.0, 200.0])
    o_break = np.array([100.0, 200.0, 200.0, 200.0])                # bar 1 opens +100%: a break the close alone misses
    assert list(S._scale_breaks(c, None)) == [0, 1, 0]              # close-only: bar 2 only
    assert list(S._scale_breaks(c, o_break)) == [1, 1, 0]           # the open at bar 1 is the split
    assert list(S._scale_breaks(c, o_flat)) == [0, 1, 0]
    ok = np.array([100.0, 100.5, 200.0, 200.0])
    assert list(S._scale_breaks(c, ok)) == [0, 1, 0]                # a normal open must not invent a break


def test_liquidity_tiers():
    from tools.testlab import study_jlaw as S
    assert S.liquidity_tier(5000) == "ge50cr"
    assert S.liquidity_tier(4999) == "10to50cr"
    assert S.liquidity_tier(1000) == "10to50cr"
    assert S.liquidity_tier(999) == "lt10cr"
    assert S.liquidity_tier(None) == "unknown"


def _fake_resolved():
    """Invented events: weekly-present trades do better on both sides of the middle date."""
    rows = []
    for i in range(60):
        day = f"2024-0{1 + i % 5}-{1 + i % 27:02d}"
        rows.append(dict(date=day, archetype="LP", regime="STRIKE", liquidity="ge50cr", fno="fno",
                         e_weekly="present", net_r=0.5 if i % 2 else 0.1, round_trip=bool(i % 3 == 0)))
        rows.append(dict(date=day, archetype="LP", regime="STRIKE", liquidity="ge50cr", fno="fno",
                         e_weekly="absent", net_r=-0.2 if i % 2 else 0.4, round_trip=bool(i % 4 == 0)))
    return rows


def test_report_and_proposal_paths_on_an_invented_edge_map():
    from tools.testlab import study_jlaw as S
    edge_map = dict(final=True, tests_by_phase={"development": 2}, rows=[
        dict(cell=[["regime", "STRIKE"], ["e_weekly", "present"]], N=120, raw_mean_r=0.3,
             shrunk_mean_r=0.25, ci=[0.1, 0.5], q_value=0.02, status="PROVEN",
             oos=dict(mean=0.2), holdout=dict(mean=0.15)),
        dict(cell=[["regime", "STRIKE"], ["e_weekly", "absent"]], N=300, raw_mean_r=0.05,
             shrunk_mean_r=0.06, ci=[-0.05, 0.2], q_value=0.2, status="UNPROVEN",
             oos=dict(mean=0.02), holdout=dict(mean=0.01)),
    ])
    block = S._report(edge_map, _fake_resolved(), "2024-07-01", "time3", True)
    assert block["table"], "the report must emit a row per edge x cell"
    row = block["table"][0]
    assert row["N_present"] == 60 and row["N_absent"] == 60
    assert row["delta"] is not None and row["delta"] > 0
    assert row["status"] in ("PROVEN", "PROMISING", "UNPROVEN", "HARMFUL")
    md = S._markdown(dict(window=dict(start="2021-06-01", end="2026-10-30", holdoutStart="2024-07-01"),
                          resolved=120, rules={"time3": block}))
    assert "In plain English" in md and "| edge |" in md and "Weekly support" in md
    proposal = S._proposal(edge_map, block["table"])
    assert proposal["final"] is True and proposal["requires_review"] is True


def test_status_rules():
    from tools.testlab import study_jlaw as S
    view = dict(delta=0.2, ci=[0.05, 0.35], shrunk=0.15)
    assert S._status(view, .05, (0.1, 0.1), 0.2, 0.1, 200, 200, True) == "PROVEN"
    assert S._status(view, .05, (0.1, 0.1), 0.2, 0.1, 200, 200, False) == "PROMISING"
    assert S._status(view, .05, (0.1, 0.1), 0.2, -0.1, 200, 200, True) == "PROMISING"   # holdout disagrees
    assert S._status(dict(delta=-0.2, ci=[-0.4, -0.05], shrunk=-0.2), .05, (0.1, 0.1), 0.0, -0.1,
                     200, 200, True) == "HARMFUL"
    assert S._status(None, .05, (0, 0), None, None, 0, 0, True) == "UNPROVEN"


def test_results_index_counts_results_filings_and_meeting_days_not_every_announcement(tmp_path):
    rows = [
        {"symbol": "AAA", "filing_day": "2022-08-30", "source": "nse_announcements"},                              # merged-file row: as is
        {"kind": "ANNOUNCEMENT", "symbol": "BBB", "date": "2026-10-01", "subject": "BBB informs about a new order", "is_results": None},
        {"kind": "ANNOUNCEMENT", "symbol": "CCC", "date": "2026-10-02", "subject": "CCC submitted the financial results for the period ended September 30, 2026", "is_results": None},
        {"kind": "BOARD_MEETING", "symbol": "DDD", "date": "2026-09-01", "meeting_date": "2026-10-05", "is_results": True},     # intimated 09-01, held 10-05
        {"kind": "BOARD_MEETING", "symbol": "EEE", "date": "2026-09-01", "meeting_date": "2026-10-06", "is_results": False},
        {"kind": "BOARD_MEETING", "symbol": "FFF", "date": "2026-09-01", "meeting_date": "2026-12-01", "is_results": True},     # after asof
    ]
    p = tmp_path / "feed.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    out, cov = J._results_index([str(p)], asof="2026-10-26")
    assert out == {"2022-08-30": {"AAA"}, "2026-10-02": {"CCC"}, "2026-10-05": {"DDD"}}
    assert cov == ("2022-08-30", "2026-10-05")


def test_load_opens_aligns_the_bhav_open_store_to_the_panel_and_never_guesses(tmp_path, monkeypatch):
    import bhav_store as BS
    from types import SimpleNamespace
    from tools.testlab import study_jlaw as S
    store = np.array([[10.0, 20.0, 30.0], [11.0, 21.0, 31.0], [12.0, 22.0, 32.0]])      # store: 3 sessions x (AAA, BBB, CCC)
    mm = np.memmap(str(tmp_path / "open.dat"), dtype="float64", mode="w+", shape=store.shape)
    mm[:] = store
    mm.flush(); del mm
    meta = {"dates": ["2026-01-01", "2026-01-02", "2026-01-05"], "symbols": ["AAA", "BBB", "CCC"]}
    monkeypatch.setattr(BS, "WIDE_DIR", str(tmp_path))
    monkeypatch.setattr(BS, "_read_meta", lambda: meta)
    p = SimpleNamespace(dates=["2026-01-02", "2026-01-03", "2026-01-05"], syms=["CCC", "ZZZ", "AAA"])   # 01-03 not a session, ZZZ not in the store
    out = S.load_opens(p)
    assert out.shape == (3, 3)
    assert out[0, 0] == 31.0 and out[2, 2] == 12.0 and out[2, 0] == 32.0 and out[0, 2] == 11.0
    assert np.isnan(out[1]).all() and np.isnan(out[:, 1]).all()                      # unknown date / symbol: NaN, never the close
    monkeypatch.setattr(BS, "_read_meta", lambda: None)
    assert S.load_opens(p) is None and S._opens_source() == "close_fallback"

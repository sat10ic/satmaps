"""Round-4 synthetic tests: SELECT fixture, supply, Kalman causality with re-init, stage no-look-ahead, matched-control rules.
No market data is read; the autouse guard in tools/testlab/conftest.py forbids the loaders."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

from tools.testlab.polykit import asof_teachers, exits, stageview

WEB = Path(__file__).resolve().parents[3] / "web" / "tools"


def _archetypes():
    if str(WEB) not in sys.path:
        sys.path.insert(0, str(WEB))
    import archetypes
    return archetypes


def test_select_picks_the_average_the_stock_respected():
    A = _archetypes()
    n = 120
    dates = [f"d{i:03d}" for i in range(n)]
    c = np.full(n, 101.0)
    o = c.copy()
    h = c + 0.5
    l = c - 0.5
    b = A.Bars("TST", dates, o, h, l, c, np.full(n, 1e5), avg={})
    # curves as fixtures: EMA21 flat 100, EMA10 and SMA50 flat 99 (never touched by a low).
    b.ema21 = np.full(n, 100.0)
    b.ema10 = np.full(n, 99.0)
    b.sma50 = np.full(n, 99.0)
    for j in range(40, n, 3):                     # pullbacks: prior close 101 > 100, low 99.5 touches EMA21, close holds at 100.5
        l[j] = 99.5
        c[j] = 100.5
    b.c, b.l = c, l
    res = A.ma_respect_selector(b, n - 1)
    assert res["choice"] == "EMA21" and res["fallback"] is False
    assert res["rates"]["EMA21"] == pytest.approx(1.0)


def test_select_fallback_when_too_few_tests():
    A = _archetypes()
    n = 60
    dates = [f"d{i}" for i in range(n)]
    b = A.Bars("TST", dates, np.ones(n) * 10, np.ones(n) * 10.1, np.ones(n) * 9.9, np.ones(n) * 10, np.ones(n) * 1e5, avg={})
    res = A.ma_respect_selector(b, n - 1)
    assert res["choice"] == "EMA21" and res["fallback"] is True


def test_supply_is_the_nearest_prior_pivot_above_entry_and_caps_the_partial():
    A = _archetypes()
    h = np.full(20, 10.0)
    h[5] = 10.6                                   # a 5-bar swing high: lower on both sides within the window
    h[6:11] = 10.2
    sup = A.first_supply(h, 12, 10.0)
    assert sup == pytest.approx(10.6)
    leg = dict(partial="R1_OR_SUPPLY", frac=1 / 3, be=None, trail="EMA21", trims=(), close_rule="ONE")
    # entry 10, risk 1: partial at min(11, 10.6) = 10.6 on high 10.8; hard close 10.0 for the rest -> gross (1/3) x 0.6
    r = exits.simulate_leg(leg, np.array([10.0]), np.array([10.0]), np.array([9.0]), np.array([1.0]), np.array([0.001]), np.array([0.0015]),
                           np.array([[10.0]]), np.array([[10.8]]), np.array([[9.9]]), np.array([[10.0]]),
                           {"EMA21": np.full((1, 1), 10.5), "EMA10": np.full((1, 1), 10.5), "SMA50": np.full((1, 1), 10.5),
                            "EMA5": np.full((1, 1), 10.5), "KALMAN": np.full((1, 1), 10.5)}, 1,
                           supply=np.array([sup]))
    assert r["partial_taken"][0]
    assert r["grossR"][0] == pytest.approx((1 / 3) * 0.6 + (2 / 3) * 0.0)


def test_select_leg_uses_the_choice_made_at_entry():
    leg = dict(partial=None, frac=0.0, be=None, trail="SELECT", trims=(), close_rule="ONE")
    # EMA21 flat 10.0 (closes 10.2 stay above it: no exit); EMA10 flat 11.0 (closes 10.2 are below it: exit on day 3 open)
    trails = {"EMA10": np.full((2, 3), 11.0), "EMA21": np.full((2, 3), 10.0), "SMA50": np.full((2, 3), 10.0),
              "KALMAN": np.full((2, 3), 10.0), "EMA5": np.full((2, 3), 10.0)}
    choice = np.array(["EMA21", "EMA10"], dtype=object)
    O = np.full((2, 3), 10.0)
    C = np.full((2, 3), 10.2)
    r = exits.simulate_leg(leg, np.full(2, 10.0), np.full(2, 10.0), np.full(2, 9.0), np.ones(2), np.full(2, 0.001), np.full(2, 0.0015),
                           O, O + 0.1, O - 0.1, C, trails, 3, choice=choice)
    assert r["exit_kind"][0] == 6                 # row 0 trails EMA21: never below, hard close
    assert r["exit_kind"][1] == 4 and r["exit_day"][1] == 3   # row 1 trails EMA10: two closes below, exit at day 3 open


def test_kalman_trail_at_t_is_unchanged_when_later_bars_are_appended():
    if str(WEB) not in sys.path:
        sys.path.insert(0, str(WEB))
    import kalman
    rng = np.random.default_rng(4)
    T, N = 220, 3
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, size=(T, N)), axis=0))
    o = c * (1 + rng.normal(0, 0.002, size=(T, N)))
    prev = np.vstack([np.full((1, N), np.nan), c[:-1]])
    reinit = np.zeros((T, N), dtype=bool)
    reinit[120, 0] = True                          # a results re-init on stock 0
    full = kalman.kalman_series({"close": c, "open": o, "prev": prev, "reinit": reinit})
    t0 = 150
    c2, o2 = c.copy(), o.copy()
    c2[t0 + 1:] = c2[t0 + 1:] * 3.0               # future bars change completely
    o2[t0 + 1:] = o2[t0 + 1:] * 0.2
    prev2 = np.vstack([np.full((1, N), np.nan), c2[:-1]])
    alt = kalman.kalman_series({"close": c2, "open": o2, "prev": prev2, "reinit": reinit})
    assert np.allclose(full["trail"][:t0 + 1], alt["trail"][:t0 + 1], equal_nan=True)
    no_reinit = kalman.kalman_series({"close": c, "open": o, "prev": prev, "reinit": np.zeros((T, N), bool)})
    assert not np.allclose(full["trail"][125:135, 0], no_reinit["trail"][125:135, 0], equal_nan=True)   # re-init is honoured


def test_stage_detector_on_bars_is_no_look_ahead():
    rng = np.random.default_rng(9)
    T = 420
    c = 100 * np.exp(np.cumsum(rng.normal(0.0015, 0.012, size=T)))
    P = dict(dates=[f"2023-{(i // 28) % 12 + 1:02d}-{i % 28 + 1:02d}" for i in range(T)], o=c[:, None].copy(), h=(c * 1.01)[:, None],
             l=(c * 0.99)[:, None], c=c[:, None].copy())
    # keep every date unique and ISO-parseable for stage._weeks
    import datetime as dt
    base = dt.date(2023, 1, 2)
    P["dates"] = [(base + dt.timedelta(days=i)).isoformat() for i in range(T)]
    t = 300
    before = stageview.stage2_fired(P, 0, t)
    P2 = {k: (v.copy() if isinstance(v, np.ndarray) else list(v)) for k, v in P.items()}
    P2["c"][t + 1:, 0] = P2["c"][t + 1:, 0] * 0.3
    P2["h"][t + 1:, 0] = P2["h"][t + 1:, 0] * 0.3
    P2["l"][t + 1:, 0] = P2["l"][t + 1:, 0] * 0.3
    P2["o"][t + 1:, 0] = P2["o"][t + 1:, 0] * 0.3
    after = stageview.stage2_fired(P2, 0, t)
    assert before == after
    view = stageview.view_at(P, 0, t)
    assert view.n == t + 1


def test_matched_controls_same_date_tier_and_not_firing():
    T, N = 60, 6                                          # the control window needs 20 forward sessions after t
    rng = np.random.default_rng(2)
    P = dict(c=100 + rng.uniform(size=(T, N)))
    ctx = dict(P=P, liq=np.ones((T, N), bool), tier=np.zeros((T, N), np.int8), in_window=np.ones(T, bool))
    ctx["tier"][:, 3] = 1                                 # stock 3 is in a different tier
    fire = np.zeros((T, N), bool)
    fire[20, 0] = True                                    # stock 0 fires that day
    ev = dict(t=np.array([20]), j=np.array([1]), tier=np.array([0], np.int8), d_adr=np.array([1.0]))
    ctl = asof_teachers.matched_controls(ctx, fire, ev, np.ones((T, N)), np.random.default_rng(1), k=10)
    assert ctl["t"].size > 0
    assert np.all(ctl["t"] == 20)                         # same date
    assert np.all(ctl["tier"] == 0)                       # same liquidity tier
    assert 0 not in set(ctl["j"].tolist())                # a firing stock is never a control
    assert 3 not in set(ctl["j"].tolist())                # other tier excluded
    assert np.allclose(ctl["adr"], 1.0)

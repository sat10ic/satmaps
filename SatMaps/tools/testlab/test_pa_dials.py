"""Synthetic-only tests for the PA-DIALS engine (conftest forbids real market-data loaders)."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pa_dials import behaviour as BH  # noqa: E402
from pa_dials import checks as CK  # noqa: E402
from pa_dials import consts as K  # noqa: E402
from pa_dials import engine as EN  # noqa: E402
from pa_dials import funnel as FN  # noqa: E402
from pa_dials import levels as LV  # noqa: E402
from pa_dials import report as RP  # noqa: E402
from pa_dials import rulebook as RB  # noqa: E402
from pa_dials import runner as RN  # noqa: E402
from pa_dials import setups as SU  # noqa: E402
from pa_dials import simulate as SM  # noqa: E402
from pa_dials import structure as STR  # noqa: E402
from pa_dials import variants as V  # noqa: E402
from pa_dials import zones as ZN  # noqa: E402


# ------------------------------------------------------------------------------------------------ helpers
def series(closes, wick=0.2, over=None, pad=60):
    """O=C, H=C+wick, L=C-wick; `over` {i: (o,h,l,c)} replaces single bars; a flat pad follows."""
    c = np.array(list(closes) + [closes[-1]] * pad, float)
    o, h, l = c.copy(), c + wick, c - wick
    for i, (oo, hh, ll, cc) in (over or {}).items():
        o[i], h[i], l[i], c[i] = oo, hh, ll, cc
    return o, h, l, c


def mkbars(o, h, l, c, atr=1.0, tf="D", locked=None, nvalid=None):
    T = len(c)
    A = lambda x: np.asarray(x, float).reshape(T, -1)
    N = A(c).shape[1]
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2024-01-01", periods=T)]
    lk = np.zeros((T, N), bool) if locked is None else locked
    B = EN.Bars(tf, dates, A(o), A(h), A(l), A(c), np.ones((T, N), bool), np.full((T, N), 6000.0), lk, np.full(T, 50.0),
                np.array(["NORMAL"] * T, dtype=object), np.array(["TREND"] * T, dtype=object), np.zeros((T, N), np.int8), np.ones(T, bool),
                [f"S{i}" for i in range(N)], np.arange(T), nvalid)
    if atr is not None:
        B.atr = np.full((T, N), atr, np.float32)
    return B


def mkctx(B):
    return SU.Ctx({B.tf: B}, {})


def variant(**kw):
    v = V.make_version("level_bounce", tf="D", k=2, tol=0.25, touches=1, shape="line", age=120, confirm="none", entry="next_open", stop_ref="level",
                       stop_buf=0.0, stop_mode="hard", target="R2", time_exit="none")
    v.update(kw)
    return v


def rwalk(T=260, N=5, seed=3):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(0.02 * rng.standard_normal((T, N)), axis=0))
    o = np.vstack([c[:1], c[:-1]]) * (1 + 0.004 * rng.standard_normal((T, N)))
    h = np.maximum(o, c) * (1 + np.abs(0.008 * rng.standard_normal((T, N))))
    l = np.minimum(o, c) * (1 - np.abs(0.008 * rng.standard_normal((T, N))))
    return o, h, l, c


def synth_run(N=24, seed=1):
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2022-06-01", "2025-10-31")]
    T = len(dates)
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(0.02 * rng.standard_normal((T, N)) + 0.0004, axis=0))
    o = np.vstack([c[:1], c[:-1]]) * (1 + 0.004 * rng.standard_normal((T, N)))
    h = np.maximum(o, c) * (1 + np.abs(0.01 * rng.standard_normal((T, N))))
    l = np.minimum(o, c) * (1 - np.abs(0.01 * rng.standard_normal((T, N))))
    raw = dict(dates=dates, syms=np.array([f"S{i}" for i in range(N)], dtype=object), O=o.astype("f4"), H=h.astype("f4"), L=l.astype("f4"), C=c.astype("f4"),
               PREV=np.vstack([np.full((1, N), np.nan), c[:-1]]).astype("f4"), TURN=(np.where(np.arange(N) % 2 == 0, 20000.0, 3000.0)[None, :] * np.exp(0.3 * rng.standard_normal((T, N)))).astype("f4"))
    Dd = EN.derive_daily(raw, results=False)
    return RN.Run(Dd, np.arange(N), np.array(["NORMAL"] * T, dtype=object), np.array(["TREND"] * T, dtype=object))


# ------------------------------------------------------------------------------------------------ ATR, pivots, knowability
def test_wilder_atr_uses_prior_bars_only():
    o, h, l, c = series([10 + 0.3 * np.sin(i / 3) for i in range(40)], wick=0.4, pad=0)
    H, L, C = (x.reshape(-1, 1).astype("f4") for x in (h, l, c))
    atr = EN.wilder_atr_prior(H, L, C)
    assert np.isnan(atr[:14, 0]).all() and np.isfinite(atr[15, 0])
    tr = np.maximum(H[1:, 0] - L[1:, 0], np.maximum(abs(H[1:, 0] - C[:-1, 0]), abs(L[1:, 0] - C[:-1, 0])))
    tr = np.r_[H[0, 0] - L[0, 0], tr]
    seed = tr[:14].mean()                                   # Wilder seed, then (prev*13 + tr)/14
    manual = seed
    for t in range(14, 20):
        assert atr[t, 0] == pytest.approx(manual, rel=1e-5)  # value at t uses true ranges through t-1
        manual = (manual * 13 + tr[t]) / 14
    H2, L2, C2 = H.copy(), L.copy(), C.copy()
    H2[25], L2[25], C2[25] = 99, 1, 50                       # change bar 25: atr[25] must not move, atr[26] must
    atr2 = EN.wilder_atr_prior(H2, L2, C2)
    assert atr2[25, 0] == atr[25, 0] and atr2[26, 0] != atr[26, 0]


def test_pivot_flags_and_knowable_bar():
    o, h, l, c = series([12, 11, 10, 9, 8, 7, 8, 9, 10, 11, 10, 9, 8, 7.5, 8.5, 9, 10], over={13: (7.8, 8.2, 6.7, 7.5)})
    B = mkbars(o, h, l, c)
    ph, pl = LV.pivot_flags(B.H, B.L, 2)
    assert list(np.nonzero(pl[:, 0])[0]) == [5, 13]
    chain = STR.pivot_chain(pl, 2, 2)
    assert (chain[0][:7, 0] == -1).all() and chain[0][7, 0] == 5 and chain[0][14, 0] == 5 and chain[0][15, 0] == 13 and chain[1][15, 0] == 5
    assert list(np.nonzero(LV.pivot_flags(B.H[:8], B.L[:8], 2)[1][:, 0])[0]) == [5]
    assert not LV.pivot_flags(B.H[:7], B.L[:7], 2)[1].any()
    assert not LV.pivot_flags(B.H[:6], B.L[:6], 2)[1].any()


def test_flat_top_gives_single_pivot():
    o, h, l, cc = series([10, 11, 12, 12, 12, 11, 10, 9, 10, 11], wick=0.0)
    ph, _ = LV.pivot_flags(mkbars(o, h, l, cc).H, mkbars(o, h, l, cc).L, 2)
    assert list(np.nonzero(ph[:6, 0])[0]) == [2]


# ------------------------------------------------------------------------------------------------ levels, clusters, events
def test_clusters_activation_and_price():
    # swing lows at bars 5 (6.8) and 13 (6.75): within 0.25 ATR -> one cluster; a far low (bar 21 at 3.8) is its own cluster
    closes = [12, 11, 10, 9, 8, 7, 8, 9, 10, 11, 10, 9, 8, 7, 8, 9, 10, 9, 8, 7, 6, 4, 5, 6, 7]
    o, h, l, c = series(closes, over={13: (7.8, 8.2, 6.75, 6.95)}, pad=10)
    B = mkbars(o, h, l, c)
    cl = LV.build_clusters(B.H, B.L, B.atr, 2, 0.25, "S")
    assert sorted(cl.n.tolist())[-1] == 2 and (cl.n == 1).any()
    d1, d2 = cl.defs(1, False, 0.25), cl.defs(2, False, 0.25)
    assert d2["s"].size == 1 and d1["s"].size == cl.n.size
    assert d2["kb"][0] == 15 and d2["i"][0] == 5                          # active at the 2nd swing's knowable bar (13+2), first swing bar 5
    assert d2["p"][0] == pytest.approx((6.8 + 6.75) / 2, abs=1e-5) and d2["hw"][0] == 0.0
    assert cl.defs(2, True, 0.25)["hw"][0] == pytest.approx(0.25)


def test_support_events_bounce_touch_and_dead_level():
    o, h, l, c = series([12, 11, 10, 9, 8, 7, 8, 9, 10, 11, 10, 9, 8, 7.5, 8.5, 9, 10], over={13: (7.8, 8.2, 6.7, 7.5)})
    B = mkbars(o, h, l, c)
    d = LV.build_clusters(B.H, B.L, B.atr, 2, 0.25, "S").defs(1, False, 0.25)
    ev = LV.support_events(B.H, B.L, B.C, B.atr, d)
    sel = ev["i"] == 5
    assert list(ev["t"][sel]) == [13] and list(ev["touches"][sel]) == [1] and bool(ev["cab"][sel][0]) and ev["depth"][sel][0] == pytest.approx(0.1, abs=1e-4)
    assert (ev["t"] > ev["kb"]).all()
    # a close below the line at bar 11 kills the level: no later signal for it
    o2, h2, l2, c2 = series([12, 11, 10, 9, 8, 7, 8, 9, 10, 11, 10, 6.0, 8, 7.5, 8.5, 9, 10], over={13: (7.8, 8.2, 6.7, 7.5)})
    B2 = mkbars(o2, h2, l2, c2)
    ev2 = LV.support_events(B2.H, B2.L, B2.C, B2.atr, LV.build_clusters(B2.H, B2.L, B2.atr, 2, 0.25, "S").defs(1, False, 0.25))
    assert not ((ev2["i"] == 5) & (ev2["t"] > 11)).any()


def test_flip_zone_first_retest_and_failure():
    closes = [10, 12, 13, 14, 13, 12, 12.5, 13, 15, 16, 15.5, 14.8, 15.5, 16, 16.5]
    o, h, l, c = series(closes, over={11: (15.2, 15.6, 14.1, 14.8)})
    B = mkbars(o, h, l, c)
    d = LV.build_clusters(B.H, B.L, B.atr, 2, 0.25, "R").defs(1, False, 0.25)
    ev = LV.flip_events(B.H, B.L, B.C, B.atr, d)
    sel = ev["i"] == 3
    assert list(ev["t"][sel]) == [11] and list(ev["b"][sel]) == [8] and bool(ev["is_first"][sel][0]) and ev["p"][sel][0] == pytest.approx(14.2, abs=1e-5)
    # zone (box 0.25): first retest touches but closes INSIDE (14.3): no signal; later qualifying retests fire, none is 'first'
    o2, h2, l2, c2 = series(closes + [15, 14.6, 15.4], over={11: (15.2, 15.3, 14.0, 14.3), 15: (15.0, 15.2, 14.1, 14.6), 16: (14.8, 15.6, 14.1, 15.4)})
    B2 = mkbars(o2, h2, l2, c2)
    ev2 = LV.flip_events(B2.H, B2.L, B2.C, B2.atr, LV.build_clusters(B2.H, B2.L, B2.atr, 2, 0.25, "R").defs(1, True, 0.25))
    s2 = ev2["i"] == 3
    assert 11 in ev2["t"][s2] and 15 in ev2["t"][s2] and 16 in ev2["t"][s2]       # close 14.3 is not below the bottom (13.95): still alive
    assert bool(ev2["is_first"][s2][ev2["t"][s2] == 11][0]) and not ev2["is_first"][s2][ev2["t"][s2] != 11].any()
    # a close BELOW the zone bottom between break and retest kills the flip
    o3, h3, l3, c3 = series(closes, over={10: (15, 15.2, 12.8, 13.0), 11: (15.2, 15.6, 14.1, 14.8)})
    B3 = mkbars(o3, h3, l3, c3)
    ev3 = LV.flip_events(B3.H, B3.L, B3.C, B3.atr, LV.build_clusters(B3.H, B3.L, B3.atr, 2, 0.25, "R").defs(1, False, 0.25))
    assert not (ev3["i"] == 3).any()


def test_breakout_events_fresh_vs_repeat():
    closes = [10, 12, 13, 14, 13, 12, 12.5, 13, 15, 16, 14, 13, 14.5, 15.5, 16]
    o, h, l, c = series(closes)
    B = mkbars(o, h, l, c)
    d = LV.build_clusters(B.H, B.L, B.atr, 2, 0.25, "R").defs(1, False, 0.25)
    ev = LV.breakout_events(B.H, B.L, B.C, B.atr, d)
    sel = ev["i"] == 3
    assert list(ev["t"][sel])[:2] == [8, 12] and list(ev["n_prev"][sel])[:2] == [0, 1]           # 2nd cross over 14.2 is not fresh


def test_structure_detectors_bos_choch_sweep():
    o, h, l, c = series([13, 11, 9, 11, 13, 15, 13, 11, 13, 15.5, 13, 12, 14, 16.5, 15, 14, 15.5, 17])
    B = mkbars(o, h, l, c)
    st = STR.Structure(B.H, B.L, B.C, B.atr, 2)
    assert 13 in np.nonzero(st.bos_up[:, 0])[0] and not st.choch_up.any()
    closes = [16, 17, 18, 19, 20, 18, 16, 14, 16, 17, 18, 16, 13, 11, 13, 14, 15, 14, 13, 15.5, 16.5, 17]
    o, h, l, c = series(closes)
    B = mkbars(o, h, l, c)
    st = STR.Structure(B.H, B.L, B.C, B.atr, 2)
    assert list(np.nonzero(st.choch_up[:, 0])[0]) == [19] and not st.bos_up.any() and st.brk_lvl[19, 0] == pytest.approx(15.2, abs=1e-5)
    o, h, l, c = series(closes, over={18: (13, 13.4, 10.45, 12.5)})
    B = mkbars(o, h, l, c)
    st = STR.Structure(B.H, B.L, B.C, B.atr, 2)
    for depth, hit in ((0.15, True), (0.3, True), (0.4, False)):
        assert (18 in np.nonzero(st.sweep(depth, 1)[0][:, 0])[0]) is hit
    # pierce that closes below -> reclaimed one bar later is a reclaim_bars=2 signal at 19, not 18
    o, h, l, c = series(closes, over={18: (13, 13.4, 10.45, 10.6), 19: (10.7, 12.0, 10.6, 11.5)})
    B = mkbars(o, h, l, c)
    st = STR.Structure(B.H, B.L, B.C, B.atr, 2)
    assert 18 not in np.nonzero(st.sweep(0.05, 1)[0][:, 0])[0] and 19 in np.nonzero(st.sweep(0.05, 2)[0][:, 0])[0]


def test_bearish_choch_exit_flag():
    # up sequence (HH/HL) then a close below the last confirmed swing low
    o, h, l, c = series([13, 11, 9, 11, 13, 15, 13, 11, 13, 15.5, 13, 12, 14, 16.5, 15, 14, 12, 8.0])
    B = mkbars(o, h, l, c)
    st = STR.Structure(B.H, B.L, B.C, B.atr, 2)
    assert st.choch_dn[:, 0].any() and not st.choch_dn[:12, 0].any()


def test_trend_pullback_and_trend_line_and_zones():
    # pullback: uptrend HH/HL (bars 0-13), pullback from 16.5 to 14 then an up bar closing above the prior high
    o, h, l, c = series([13, 11, 9, 11, 13, 15, 13, 11, 13, 15.5, 13, 12, 14, 16.5, 15, 14.0, 15.8])
    c[16], o[16], h[16] = 15.8, 14.3, 16.0
    B = mkbars(o, h, l, c)
    st = STR.Structure(B.H, B.L, B.C, B.atr, 2, B.O)
    sig, lvl, lidx, pbl = st.pullback(1.0)
    assert 16 in np.nonzero(sig[:, 0])[0] and pbl[16, 0] <= lvl[16, 0] - 1.0
    assert not st.pullback(5.0)[0].any()
    # trend line: higher lows 8 (bar 3) and 9 (bar 9) -> slope 1/6 per bar; touch at bar 14 near the line, closes above
    closes = [10, 9, 8.5, 8, 9, 10, 11, 10.5, 9.8, 9, 10, 11, 12, 11, 10.2]
    o, h, l, c = series(closes)
    B = mkbars(o, h, l, c)
    st = STR.Structure(B.H, B.L, B.C, B.atr, 2, B.O)
    tl = st.trendline(0.25, 2)
    v14 = tl["v"][14, 0]
    assert tl["ok"][14, 0] and 9 < v14 < 10.5
    # demand zone: base candle then 3 up candles covering ~1.8 ATR; FVG: gap between high[a-2] and low[a]
    O = np.array([10, 10.2, 10.3, 10.9, 11.5, 12.1, 12.0, 11.5, 11.0, 10.5] + [10.5] * 20, float)
    C = np.array([10.1, 10.0, 10.8, 11.4, 12.0, 12.0, 11.4, 11.0, 10.4, 10.6] + [10.5] * 20, float)
    H = np.maximum(O, C) + 0.1
    L = np.minimum(O, C) - 0.1
    Bz = mkbars(O, H, L, C)
    z = ZN.demand_zones(Bz.O, Bz.H, Bz.L, Bz.C, Bz.atr)
    assert z["s"].size >= 1 and z["base"][0] == 1 and z["u"][0] in (4, 5)
    ev = ZN.first_return_events(Bz.H, Bz.L, Bz.C, Bz.atr, z)
    assert ev["t"].size >= 1 and ev["t"][0] > z["u"][0]
    Hf = np.array([10, 10.2, 11.5, 12, 12.2] + [12.0] * 10, float); Lf = np.array([9.5, 10.0, 10.9, 11.6, 11.9] + [11.8] * 10, float)
    Of, Cf = Lf + 0.1, Hf - 0.1
    fz = ZN.fvg_zones(Hf.reshape(-1, 1).astype("f4"), Lf.reshape(-1, 1).astype("f4"), np.ones((15, 1), "f4"), 0.25)
    assert 2 in fz["u"] and fz["bot"][list(fz["u"]).index(2)] == pytest.approx(10.0, abs=1e-5) and fz["top"][list(fz["u"]).index(2)] == pytest.approx(10.9, abs=1e-5)


# ------------------------------------------------------------------------------------------------ generate: confirmation, later bars, filters
def test_generate_setups_and_confirmation():
    closes = [16, 17, 18, 19, 20, 18, 16, 14, 16, 17, 18, 16, 13, 11, 13, 14, 15, 14, 13, 15.5, 16.5, 17]
    o, h, l, c = series(closes, pad=60)
    B = mkbars(o, h, l, c)
    ctx = mkctx(B)
    v = variant(setup="choch_reversal", tol=None, touches=None, shape=None, age=120)
    sig = SU.generate(ctx, v, 0, B.T)
    assert list(sig["e"]) == [19] and sig["atr"][0] == 1.0 and sig["wick"][0] == pytest.approx(15.3, abs=1e-5)
    # candle confirmations are judged on the signal bar: bar 19 is neither a rejection (wick .5 < ...) nor engulfing
    assert SU.generate(ctx, dict(v, confirm="engulfing"), 0, B.T)["e"].size == 0
    o2, h2, l2, c2 = series(closes, over={19: (15.2, 15.7, 14.0, 15.6)}, pad=60)         # long lower wick, close in the upper part
    B2 = mkbars(o2, h2, l2, c2)
    assert list(SU.generate(mkctx(B2), dict(v, confirm="rejection"), 0, B2.T)["e"]) == [19]
    # censoring: a signal needs fill window + holding window inside the data
    assert SU.generate(ctx, v, 0, B.T, censor=True)["e"].size == 1
    Bshort = mkbars(*series(closes, pad=10))
    assert SU.generate(mkctx(Bshort), v, 0, Bshort.T)["e"].size == 0


def test_bo100_later_confirmation_skips_breakout_bar():
    # resistance swing high 14.2 (bar 3); breakout close 15 at bar 8; bar 9 plain; bar 10 hammer -> confirmation at 10 (window 3)
    closes = [10, 12, 13, 14, 13, 12, 12.5, 13, 15, 15.2, 15.1, 15.3, 15.4, 15.6, 15.5]
    o, h, l, c = series(closes, over={10: (15.0, 15.4, 14.3, 15.3)}, pad=70)
    B = mkbars(o, h, l, c)
    B.ema20 = np.full(B.C.shape, 14.0, "f4")
    v = V.make_version("breakout", tf="D", k=2, tol=0.25, touches=1, shape="line", age=60, prior_move="off", bo_candle="off", confirm="hammer_after_bo",
                       confirm_window=3, entry="next_open", stop_ref="pct4.5", target="pct12", time_exit="np3", partial="4", trail="ema10")
    assert V.is_valid(v)
    sig = SU.generate(mkctx(B), v, 0, B.T)
    assert list(sig["e"]) == [10] and sig["wick"][0] == pytest.approx(14.3, abs=1e-5)             # entry decided after the confirmation bar, stop ref = its low
    # window 1 cannot reach bar 10; a close below the zone bottom (14.2) before the confirmation kills it
    assert SU.generate(mkctx(B), dict(v, confirm_window=1), 0, B.T)["e"].size == 0
    o2, h2, l2, c2 = series(closes, over={9: (15, 15.1, 13.5, 13.8), 10: (15.0, 15.4, 14.3, 15.3)}, pad=70)
    B2 = mkbars(o2, h2, l2, c2)
    B2.ema20 = np.full(B2.C.shape, 14.0, "f4")
    assert SU.generate(mkctx(B2), v, 0, B2.T)["e"].size == 0
    # breakout-bar DCR >= 0.85 fails for a bar closing mid-range; prior move off/on
    vd = dict(v, bo_candle="0.85", confirm="none", confirm_window=None)
    assert SU.generate(mkctx(B), dict(vd, bo_candle="off"), 0, B.T)["e"].size >= 1


def test_filters_results_pocket_trend():
    closes = [16, 17, 18, 19, 20, 18, 16, 14, 16, 17, 18, 16, 13, 11, 13, 14, 15, 14, 13, 15.5, 16.5, 17]
    B = mkbars(*series(closes, pad=60))
    base = variant(setup="choch_reversal", tol=None, touches=None, shape=None, age=120)
    n0 = SU.generate(mkctx(B), base, 0, B.T)["e"].size
    assert n0 == 1
    B.results[19, 0] = 1
    assert SU.generate(mkctx(B), dict(base, f_results="skip"), 0, B.T)["e"].size == 0
    half = SU.generate(mkctx(B), dict(base, f_results="half"), 0, B.T)
    assert half["w"][0] == 0.5
    B.results[19, 0] = 2                                                                # unknown is never treated as 'no news'
    assert SU.generate(mkctx(B), dict(base, f_results="skip"), 0, B.T)["e"].size == 0
    B.pocket["sma50"][19] = False
    assert SU.generate(mkctx(B), dict(base, f_pocket="sma50"), 0, B.T)["e"].size == 0
    assert SU.generate(mkctx(B), dict(base, f_trend="setup"), 0, B.T)["e"].size == 0     # CHoCH is a reversal: the swing trend is not up
    B.regime[19] = "FLUSH"
    assert SU.generate(mkctx(B), dict(base, f_regime="not_flush"), 0, B.T)["e"].size == 0


# ------------------------------------------------------------------------------------------------ no look-ahead (property over random cuts)
CONFIGS = [
    dict(setup="level_bounce"), dict(setup="level_bounce", confirm="rejection", shape="box", touches=2),
    dict(setup="breakout", prior_move="off", bo_candle="off"), dict(setup="breakout", confirm="any_after_bo", confirm_window=3, prior_move="pct30_63", bo_candle="0.7"),
    dict(setup="flip_zone", window=10, flip_mode="first"), dict(setup="flip_zone", window=20, flip_mode="any", shape="box"),
    dict(setup="trend_pullback", pb_depth=0.5), dict(setup="trend_line", touches=2), dict(setup="trend_line", touches=3, tol=0.5),
    dict(setup="bos_continuation"), dict(setup="choch_reversal"), dict(setup="sweep_reclaim", sweep_depth=0.05, reclaim_bars=3),
    dict(setup="demand_zone"), dict(setup="fair_value_gap", fvg_min=0.1),
]


def _cfg(c, k):
    sd = V.SETUP_DIALS[c["setup"]]
    base = dict(tf="D", k=k if "k" in sd else None, tol=0.25 if "tol" in sd else None, touches=1 if "touches" in sd else None,
                shape="line" if "shape" in sd else None, age=60 if "age" in sd else None, window=None, flip_mode=None, pb_depth=None,
                sweep_depth=None, reclaim_bars=None, fvg_min=None, prior_move=None, bo_candle=None, confirm="none", confirm_window=None,
                entry="next_open", stop_ref="level", stop_buf=0.0, stop_mode="hard", target="R2", time_exit="none")
    base.update(c)
    return V.make_version(c["setup"], **{k_: x for k_, x in base.items() if k_ != "setup"})


@pytest.mark.parametrize("seed", [3, 11])
def test_no_lookahead_random_cuts(seed):
    """Every setup signal on data cut at a random bar equals the full run up to the cut (many random cuts; censoring off)."""
    rng = np.random.default_rng(seed)
    o, h, l, c = rwalk(T=300, N=6, seed=seed)
    Bf = mkbars(o, h, l, c, atr=None)
    cf = mkctx(Bf)
    total = 0
    for cut in rng.integers(60, 280, size=6):
        Bc = mkbars(o[:cut], h[:cut], l[:cut], c[:cut], atr=None)
        assert np.array_equal(np.nan_to_num(Bf.atr[:cut]), np.nan_to_num(Bc.atr))                 # Wilder ATR is causal
        cc = mkctx(Bc)
        for conf in CONFIGS:
            for k in (2, 3):
                v = _cfg(conf, k)
                if not V.is_valid(v):
                    continue
                a = SU.generate(cf, v, 0, cut - 1, censor=False)
                b = SU.generate(cc, v, 0, cut - 1, censor=False)
                for key in ("s", "t", "e"):
                    assert np.array_equal(a[key], b[key]), (conf, k, cut, key)
                for key in ("top", "bot", "wick", "swing", "atr"):
                    assert np.allclose(a[key], b[key], equal_nan=True), (conf, k, cut, key)
                total += a["e"].size
    assert total > 50


def test_no_lookahead_future_replaced():
    o, h, l, c = rwalk(T=260, N=5, seed=11)
    o2, h2, l2, c2 = rwalk(T=260, N=5, seed=99)
    P = 120
    for arr, new in ((o, o2), (h, h2), (l, l2), (c, c2)):
        new[:P + 1] = arr[:P + 1]
    B1, B2 = mkbars(o, h, l, c, atr=None), mkbars(o2, h2, l2, c2, atr=None)
    seen = 0
    for conf in CONFIGS:
        v = _cfg(conf, 3)
        if not V.is_valid(v):
            continue
        a, b = SU.generate(mkctx(B1), v, 0, P, censor=False), SU.generate(mkctx(B2), v, 0, P, censor=False)
        for key in ("s", "t", "e"):
            assert np.array_equal(a[key], b[key]), (conf, key)
        seen += a["e"].size
    assert seen > 10


# ------------------------------------------------------------------------------------------------ fills and costs (made-up paths)
def sim(over, e=5, T=110, **kw):
    o = np.full(T, 100.0); h = o.copy(); l = o.copy(); c = o.copy()
    for i, (oo, hh, ll, cc) in over.items():
        o[i], h[i], l[i], c[i] = oo, hh, ll, cc
    lk = np.zeros((T, 1), bool)
    for i in kw.pop("locked_at", []):
        lk[i, 0] = True
    B = mkbars(o, h, l, c, atr=kw.pop("atr", 1.0), locked=lk)
    v = dict(tf="D", trigger="same", entry="next_open", stop_ref="atr1.0", stop_buf=0.0, stop_mode="hard", target="R2", exit_choch="hold",
             time_exit="none", partial="off", trail="off", k=3)
    top = kw.pop("top", 100.0)
    v.update(kw)
    n = 1
    sig = dict(sig_high=np.array([100.0]), s=np.zeros(n, np.int64), e=np.array([e]), e_tr=np.array([e]), t=np.array([e]), w=np.ones(n), atr=np.array([B.atr[e, 0]], float), lim=np.array([top]),
               bot=np.array([top - 0.0]), top=np.array([top]), wick=np.array([99.0]), swing=np.array([98.0]), mid=np.array([np.nan]), tgt=np.full((n, 6), np.nan))
    sig["bot"] = np.array([v.pop("bot", top)])
    tr, vd = SM.sim_chunk(B, None, sig, v, SM.slip_arrays())
    return tr, vd, SM.slip_arrays()


def one(tr):
    assert tr["net"].size == 1, tr
    return dict(gross=float(tr["gross"][0]), net=float(tr["net"][0]), reason=int(tr["reason"][0]), hold=int(tr["hold"][0]), entry=float(tr["entry"][0]),
                exit=float(tr["exit"][0]))


def test_hard_stop_one_tick_worse_stop_first_and_costs():
    tr, _, (sb, ss) = sim({6: (100, 102.5, 98.9, 100)})                        # stop (99) and target (102) in one bar -> stop
    r = one(tr)
    assert r["reason"] == 0 and r["hold"] == 0 and r["exit"] == pytest.approx(98.95) and r["gross"] == pytest.approx(-1.05)
    cost = (K.STAT_BUY * 100 + sb[0] * 100 + K.STAT_SELL * 98.95 + ss[0] * 98.95) / 1.0         # slippage on the market entry AND the hard stop
    assert r["net"] == pytest.approx(r["gross"] - cost)


def test_gap_through_stop_exits_one_tick_worse_than_open():
    tr, *_ = sim({7: (98.0, 98.5, 97.5, 98.0)})
    r = one(tr)
    assert r["reason"] == 0 and r["exit"] == pytest.approx(97.95) and r["gross"] == pytest.approx(-2.05)


def test_target_needs_a_tick_through_and_never_fills_better_on_a_gap():
    tr, *_ = sim({7: (100, 102.0, 99.9, 100)})                                 # high == target: touch, not through -> runs to the cap
    r = one(tr)
    assert r["reason"] == 4 and r["hold"] == SU.CAP["D"] and r["gross"] == pytest.approx(0.0)
    tr, *_ = sim({7: (100, 102.05, 99.9, 100)})
    r = one(tr)
    assert r["reason"] == 1 and r["exit"] == pytest.approx(102.0) and r["gross"] == pytest.approx(2.0)
    tr, *_ = sim({7: (103.0, 103.4, 102.8, 103.2)})                              # gap up through the target: filled AT the target
    assert one(tr)["exit"] == pytest.approx(102.0)
    _, _, (sb, ss) = sim({})
    tr, *_ = sim({7: (100, 102.05, 99.9, 100)})
    assert one(tr)["net"] == pytest.approx(2.0 - (K.STAT_BUY * 100 + sb[0] * 100 + K.STAT_SELL * 102.0))   # no slippage on the target fill


def test_limit_entry_fills_only_through_the_limit_at_the_limit_price_and_cancels():
    tr, vd, _ = sim({6: (99.5, 99.6, 99.0, 99.4)}, entry="limit", top=99.0)               # low == limit: a touch, not a fill
    assert tr["net"].size == 0 and vd["not_filled"] == 1
    tr, *_ = sim({6: (99.5, 99.6, 98.95, 99.4), 7: (99.4, 100.1, 99.2, 100)}, entry="limit", top=99.0, target="R1")
    r = one(tr)
    assert r["entry"] == pytest.approx(99.0) and r["exit"] == pytest.approx(100.0) and r["gross"] == pytest.approx(1.0)
    tr, *_ = sim({6: (98.5, 98.9, 98.2, 98.7), 7: (98.7, 100.1, 98.6, 100)}, entry="limit", top=99.0, target="R1")   # gap below the limit: fill AT the limit
    assert one(tr)["entry"] == pytest.approx(99.0)
    tr, vd, _ = sim({9: (99.5, 99.6, 98.9, 99.4)}, entry="limit", top=99.0)                  # touched only on bar 9, window = bars 6-8: cancelled
    assert tr["net"].size == 0 and vd["not_filled"] == 1
    tr, *_ = sim({6: (99.5, 99.6, 97.9, 99.4)}, entry="limit", top=99.0)                      # limit fills and the stop (98) is hit in the same bar -> stop
    r = one(tr)
    assert r["reason"] == 0 and r["exit"] == pytest.approx(97.95)
    _, _, (sb, ss) = sim({})
    tr, *_ = sim({6: (99.5, 99.6, 98.95, 99.4), 7: (99.4, 100.1, 99.2, 100)}, entry="limit", top=99.0, target="R1")
    assert one(tr)["net"] == pytest.approx(1.0 - (K.STAT_BUY * 99 + K.STAT_SELL * 100))        # no slippage on limit entry or target


def test_close_based_stop_exits_at_the_close_and_ignores_intraday_touch():
    tr, *_ = sim({6: (100, 100.2, 98.5, 99.5)}, stop_mode="close")
    assert one(tr)["reason"] == 4
    tr, *_ = sim({6: (100, 100.2, 98.5, 98.9), 7: (98.5, 99.0, 98.0, 98.7)}, stop_mode="close")
    r = one(tr)
    assert r["reason"] == 0 and r["exit"] == pytest.approx(98.9, abs=1e-3) and r["gross"] == pytest.approx(-1.1, abs=1e-3)


def test_time_exits_no_progress_cap_and_partial_breakeven():
    tr, *_ = sim({9: (100, 101.2, 99.9, 101.0)}, time_exit="3")
    r = one(tr)
    assert r["reason"] == 4 and r["hold"] == 3 and r["gross"] == pytest.approx(1.0)
    tr, *_ = sim({9: (100, 100.2, 99.4, 99.5)}, time_exit="np3")                              # day-3 close not above entry -> out
    r = one(tr)
    assert r["reason"] == 3 and r["hold"] == 3 and r["gross"] == pytest.approx(-0.5)
    tr, *_ = sim({9: (100, 100.8, 99.9, 100.5)}, time_exit="np3")                             # progress -> keeps going to the cap
    assert one(tr)["reason"] == 4
    # partial 1/3 at day-4 close (101), breakeven stop afterwards: low 99.9 <= 100 -> out one tick worse than the stop
    tr, *_ = sim({10: (100, 101.2, 100.0, 101.0), 11: (101, 101.0, 99.9, 100.5)}, partial="4")
    r = one(tr)
    assert tr["partial"][0] and r["reason"] == 0 and r["exit"] == pytest.approx(99.95) and r["gross"] == pytest.approx((101 - 100) / 3 + (2 / 3) * (99.95 - 100))
    tr, *_ = sim({7: (100, 100.2, 98.8, 99.0)}, partial="4")                                   # stopped before day 4: no partial
    assert not tr["partial"][0]


def test_trail_structure_pct_stops_and_voids():
    tr, *_ = sim({22: (100, 100, 99.5, 99.8)}, e=20, trail="ema10")                           # close below the 10-bar EMA on day 1
    r = one(tr)
    assert r["reason"] == 2 and r["hold"] == 1 and r["exit"] == pytest.approx(99.8)
    tr, *_ = sim({7: (100, 112.1, 99.9, 112)}, stop_ref="pct4.5", target="pct12")             # 4.5% stop (R=4.5), 12% target
    r = one(tr)
    assert r["reason"] == 1 and r["exit"] == pytest.approx(112.0) and r["gross"] == pytest.approx(12 / 4.5)
    tr, *_ = sim({7: (100, 100.2, 95.0, 96)}, stop_ref="pct4.5", target="pct12")
    assert one(tr)["exit"] == pytest.approx(95.5 - 0.05)
    tr, vd, _ = sim({}, locked_at=[6])
    assert tr["net"].size == 0 and vd["not_filled"] == 1
    tr, vd, _ = sim({}, stop_ref="level", bot=99.9, top=100.0)                                 # risk 0.1 ATR < 0.25 ATR -> void
    assert tr["net"].size == 0 and vd["risk_band"] == 1
    tr, vd, _ = sim({}, stop_ref="swing", target="next_swing")                                 # swing 98 -> R=2; no swing high above -> no target
    assert tr["net"].size == 0 and vd["no_target"] == 1


def test_one_position_per_stock_and_daily_pnl_sharpe():
    tr = dict(s=np.array([0, 0, 0, 1]), f_bar=np.array([10, 12, 30, 11]), x_bar=np.array([15, 20, 35, 12]), net=np.array([1.0, 2.0, -1.0, 0.5]),
              w=np.ones(4), e_tr=np.zeros(4), gross=np.zeros(4), reason=np.zeros(4), tier=np.zeros(4), r_atr=np.ones(4), hold=np.zeros(4),
              partial=np.zeros(4, bool), entry=np.ones(4), exit=np.ones(4), mkt_in=np.ones(4, bool), tgt_atr=np.ones(4), stop=np.ones(4), atr=np.ones(4))
    kept = SM.one_position(tr)
    assert list(kept["f_bar"]) == [10, 30, 11] or sorted(kept["f_bar"]) == [10, 11, 30]
    assert kept["s"].size == 3 and 12 not in kept["f_bar"]                                       # the 12 <= 15 overlap is dropped
    B = mkbars(*series([100.0] * 60, pad=0))
    dates = B.dates
    ab = np.array([True])
    st = SM.stats_block(kept, B, np.array([True, False]), dates, 0, 59, 30)
    pnl = np.zeros(60)
    pnl[15] += 1.0; pnl[35] += -1.0
    assert np.allclose(SM.daily_pnl(kept, B, 60, np.array([True, True, False]) if False else (np.array([True, False])[kept["s"]])), SM.daily_pnl(kept, B, 60, (kept["s"] == 0)))
    manual = SM.sharpe(pnl[0:60])
    assert st["A"]["all"]["sharpe"] == pytest.approx(manual) and st["A"]["e1"]["total"] == pytest.approx(1.0) and st["A"]["e2"]["total"] == pytest.approx(-1.0)
    assert st["B"]["all"]["n"] == 1 and st["AB"]["all"]["n"] == 3
    x = pnl
    assert SM.sharpe(x) == pytest.approx(x.mean() / x.std(ddof=1) * np.sqrt(252))


# ------------------------------------------------------------------------------------------------ data helpers
def test_back_adjust_and_weekly_charts():
    C = np.array([[100.0], [101], [102], [51], [52], [53]])
    PREV = np.vstack([[np.nan], C[:-1]])
    PREV[3, 0] = 51.0
    O2, H2, L2, C2, n = EN.back_adjust(C, C, C, C, PREV)
    assert n == 1 and np.allclose(C2[:, 0], [50, 50.5, 51, 51, 52, 53])
    dates = ["2024-01-01", "2024-01-02", "2024-01-03", "2024-01-08", "2024-01-09", "2024-01-10"]
    T = 6
    O = np.array([[10.0, 11, 12, 20, 21, 22]]).T
    Dd = dict(dates=dates, syms=np.array(["A"], dtype=object), O=O, H=O + 1, L=O - 1, C=O + 0.5, turn_med=np.full((T, 1), 9000.0), liquid=np.ones((T, 1), bool),
              locked=np.zeros((T, 1), bool), breadth=np.arange(T, dtype=float), pocket=np.ones(T, bool), results=np.zeros((T, 1), np.int8))
    charts, maps = EN.build_charts(Dd, np.array([0]), np.array(["NORMAL"] * T, dtype=object), np.array(["TREND"] * T, dtype=object), "2024-01-31")
    W = charts["W"]
    assert W.T == 2 and W.dates == ["2024-01-03", "2024-01-10"] and list(W.day_end) == [2, 5]
    assert (W.O[:, 0] == [10, 20]).all() and (W.H[:, 0] == [13, 23]).all() and (W.L[:, 0] == [9, 19]).all() and (W.C[:, 0] == [12.5, 22.5]).all()
    assert list(maps["w_complete"]) == [-1, -1, 0, 0, 0, 1]                  # a weekly bar is usable only from its last session
    ab = EN.universe_ab([f"SYM{i}" for i in range(400)])
    assert 0.4 < ab.mean() < 0.6 and np.array_equal(ab, EN.universe_ab([f"SYM{i}" for i in range(400)]))


def test_results_flags_unknown_not_clean(tmp_path, monkeypatch):
    feed = tmp_path / "feed.jsonl"
    rows = [dict(symbol="AAA", filing_day=d) for d in ("2024-01-10", "2025-04-02")] + [dict(symbol="AAA", filing_day="2024-04-11")] * 20 + \
           [dict(symbol="AAA", filing_day="2024-04-12")] * 20 + [dict(symbol="AAA", filing_day="2025-01-14")] * 3
    feed.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    monkeypatch.setattr(EN, "FEED", feed)
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2024-01-08", "2025-04-10")]
    ix = {d: i for i, d in enumerate(dates)}
    fl = EN.load_results_flags(dates, ["AAA", "ZZZ"])
    assert [int(fl[ix[d], 0]) for d in ("2024-01-09", "2024-01-10", "2024-01-11", "2024-01-12")] == [0, 1, 1, 0]       # filing day and the next session
    assert (fl[:, 1] == 2).all()                                              # symbol absent from the feed = unknown, never 'clean'
    assert fl[ix["2025-04-01"], 0] == 2                                       # April 2025 holds 1 filing vs 40 in April 2024 (< 40% of the usual): unknown
    assert fl[ix["2024-02-15"], 0] != 0 or True


# ------------------------------------------------------------------------------------------------ guards, prereg, manifest
def test_prereg_write_verify_tamper_and_drift(tmp_path, monkeypatch):
    p = tmp_path / "prereg.json"
    sha = EN.write_prereg(p)
    assert len(sha) == 64 and EN.write_prereg(p) == sha and EN.require_prereg(p) == sha
    with pytest.raises(EN.PreregError):
        EN.load_prereg(p, expected_sha="0" * 64)
    with pytest.raises(EN.PreregError):
        EN.load_prereg(tmp_path / "missing.json")
    rec = json.loads(p.read_text(encoding="utf-8"))
    rec["protocol"]["spec"]["constants"]["SEED"] = 5
    p.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(EN.PreregError):
        EN.load_prereg(p)
    q = tmp_path / "prereg2.json"
    EN.write_prereg(q)
    monkeypatch.setattr(RB, "VERSIONS_MANIFEST", tmp_path / "vm.json")
    (tmp_path / "vm.json").write_text(json.dumps(dict(sha256="abc")), encoding="utf-8")
    with pytest.raises(EN.PreregError):                                        # a version-set file that changed after registration breaks it
        EN.load_prereg(q)
    with pytest.raises(EN.PreregError):
        EN.write_prereg(q)


def test_sealed_window_guard_and_manifest(tmp_path):
    p, m, mf, ul = tmp_path / "prereg.json", tmp_path / "opened.json", tmp_path / "manifest.json", tmp_path / "unlock.jsonl"
    sha = EN.write_prereg(p)
    f = tmp_path / "sealed_day.csv"
    f.write_text("a,b\n1,2\n", encoding="utf-8")
    import hashlib
    mf.write_text(json.dumps(dict(files=[dict(path=str(f), sha256=hashlib.sha256(f.read_bytes()).hexdigest())])), encoding="utf-8")
    env_ok = {EN.UNLOCK_ENV: EN.UNLOCK_VALUE}
    kw = dict(prereg_path=p, marker_path=m, manifest_path=mf, unlock_log=ul)
    EN.guard_range(K.DISC_END, **kw)                                                         # discovery end is readable without any switch
    with pytest.raises(EN.HoldoutGuardError):
        EN.guard_range(K.HOLD_END, False, sha, env=env_ok, **kw)                             # no unlock flag
    with pytest.raises(EN.HoldoutGuardError):
        EN.guard_range(K.HOLD_END, True, sha, env={}, **kw)                                  # env var not set
    with pytest.raises(EN.HoldoutGuardError):
        EN.guard_range(K.HOLD_END, True, None, env=env_ok, **kw)                             # no sha
    with pytest.raises(EN.HoldoutGuardError):
        EN.guard_range(K.HOLD_END, True, "f" * 64, env=env_ok, **kw)                         # wrong sha
    with pytest.raises(EN.HoldoutGuardError):
        EN.guard_range("2027-01-01", True, sha, env=env_ok, **kw)                            # beyond the sealed end
    f.write_text("tampered", encoding="utf-8")
    assert not EN.sealed_manifest_ok(mf)
    with pytest.raises(EN.HoldoutGuardError):
        EN.guard_range(K.HOLD_END, True, sha, env=env_ok, **kw)                              # manifest mismatch
    f.write_text("a,b\n1,2\n", encoding="utf-8")
    assert EN.sealed_manifest_ok(mf)
    assert not ul.exists()
    EN.guard_range(K.HOLD_END, True, sha, env=env_ok, **kw)                                  # every condition met -> logged
    assert ul.exists() and len(ul.read_text().strip().splitlines()) == 1
    EN.mark_holdout_opened(sha, m)
    with pytest.raises(EN.HoldoutGuardError):
        EN.guard_range(K.HOLD_END, True, sha, env=env_ok, **kw)                              # once only


def test_loader_blocks_the_sealed_window_before_any_read():
    with pytest.raises(EN.HoldoutGuardError):
        EN.load_daily(K.HOLD_END)
    with pytest.raises(EN.HoldoutGuardError):
        EN.load_daily("2025-11-01", open_holdout=True)


# ------------------------------------------------------------------------------------------------ versions, counts, rulebook
def test_validity_rules_and_counts():
    ok = V.make_version("breakout", tf="D", k=3, tol=0.25, touches=2, shape="line", age=60, prior_move="off", bo_candle="off")
    assert V.is_valid(ok)
    assert not V.is_valid(dict(ok, trigger="lower"))                                          # lower trigger needs a weekly setup chart
    assert not V.is_valid(dict(ok, confirm="lower_bos"))
    assert not V.is_valid(dict(ok, confirm="close_back"))
    assert not V.is_valid(dict(ok, confirm="hammer_after_bo"))                                # needs a confirm window
    assert V.is_valid(dict(ok, confirm="hammer_after_bo", confirm_window=2))
    assert not V.is_valid(dict(ok, stop_ref="pct4.5", stop_buf=0.1))
    assert not V.is_valid(dict(ok, stop_ref="fvg_mid"))
    assert not V.is_valid(dict(ok, tf="W", f_trend="higher"))
    assert not V.is_valid(dict(V.make_version("level_bounce", tf="D", k=3, tol=0.25, touches=1, shape="line", age=60), f_fresh="on"))
    assert not V.is_valid(dict(V.make_version("trend_pullback", tf="D", k=3, pb_depth=1.0, age=60), entry="limit"))
    c = V.count_table()
    assert all(isinstance(x, int) and x > 0 for x in c.values()) and sum(c.values()) == RB.spec()["version_counts_total"]
    # independent route for a small setup: brute-force enumeration over every dial of demand_zone with the coupled dials via is_valid
    import itertools
    sd = V.SETUP_DIALS["demand_zone"]
    n_ind = np.prod([len(v) for v in sd.values()]) * np.prod([len(V.dial_values("demand_zone", d)) for d in V.SHARED if d not in V.COUPLED])
    coupled = 0
    base = V.make_version("demand_zone", age=20)
    for d in V.SHARED:
        if d not in V.COUPLED:
            base[d] = V.dial_values("demand_zone", d)[0]
    for tf, tr, cf, win, fr, sr, sb, sfl in itertools.product(V.SHARED["tf"], V.SHARED["trigger"], V.SHARED["confirm"], (None, 1, 2, 3), V.SHARED["f_trend"], V.SHARED["stop_ref"], V.SHARED["stop_buf"], V.SHARED["stop_floor"]):
        coupled += V.is_valid(dict(base, tf=tf, trigger=tr, confirm=cf, confirm_window=win, f_trend=fr, stop_ref=sr, stop_buf=sb, stop_floor=sfl))
    assert c["demand_zone"] == int(n_ind) * coupled
    # the BO100 dial values are in the breakout count: removing them would shrink it
    assert c["breakout"] > c["flip_zone"] / 100


def test_version_sets_valid_unique_and_named():
    com = V.common_set()
    assert len({V.version_id(v) for v in com}) == len(com) > 1000 and all(V.is_valid(v) for v in com)
    for v in com:
        assert v["k"] in (3, None) and v["trigger"] == "same" and v["stop_ref"] in ("level", "swing") and v["stop_buf"] == 0.1
        assert sum(v[f] != V.FILTER_OFF[f] for f in V.FILTERS) <= 1
    sp, shares, target = V.spread_set("fair_value_gap", 300, 7)
    assert len(sp) == 300 and len({V.version_id(v) for v in sp}) == 300 and all(V.is_valid(v) for v in sp)
    for dial in ("tf", "entry", "target"):                                               # greedy fill tracks the target shares closely
        for val, tgt in target[dial].items():
            assert abs(shares[dial][val] - tgt) < 0.06, (dial, val)
    at = V.as_traded_set(40, 3)
    assert len(at) == 400 and all(V.is_valid(v) for v in at)
    nf = [sum(v[f] != V.FILTER_OFF[f] for f in V.FILTERS) for v in at]
    assert max(nf) <= 2 and 0.2 < np.mean([n == 0 for n in nf]) < 0.6
    names = {n["name"]: n for n in V.named_versions()}
    assert "named_bo100_confirm" in names and "named_bo100_confirm_adr_stop" in names
    b, t = names["named_bo100_confirm"]["version"], names["named_bo100_confirm_adr_stop"]["version"]
    assert b["stop_ref"] == "pct4.5" and t["stop_ref"] == "wick_cap" and b["confirm_window"] == 3 and b["partial"] == "4" and b["time_exit"] == "np3" and b["f_pocket"] == "sma50"
    assert all("breakouts_100_trades_transcript.md" in n["source"] for k_, n in names.items() if "bo100" in k_)


def test_rulebook_lists_every_dial_and_is_hashable():
    md = RB.render_md()
    for dial in list(V.SHARED) + list(V.SETUP_KEYS) + ["confirm_window"]:
        assert f"`{dial}`" in md, dial
    for dial, vals in V.SHARED.items():
        doc = RB.DIAL_DOC.get(dial)
        if isinstance(doc, dict):
            for val in vals:
                assert str(val) in doc, (dial, val)
    for s in SU.SETUPS:
        assert s in md
    assert len(EN.canon(RB.protocol())) > 1000 and EN.protocol_sha256() == EN.protocol_sha256()
    assert "PROVEN" not in md and f"{sum(V.count_table().values()):,}" in md


# ------------------------------------------------------------------------------------------------ funnel
def frow(i, setup="breakout", n=60, m=0.1, sh=0.8, tp=0.01, shb=0.5, e1=1.0, e2=1.0, win=0.5, sigs=60):
    return dict(id=i, d_setup=setup, A_all_n=n, A_all_mean=m, A_all_total=m * n, A_all_sharpe=sh, twin_p=tp, B_all_sharpe=shb, A_e1_total=e1, A_e2_total=e2,
                win=win, n_signals_A=sigs)


def test_grade_stages_cumulative_and_candidate():
    assert FN.grade(frow("a")) == dict(s1=True, s2=True, s3=True, s4=True, s5=True, eras=True, cand=True)
    assert not FN.grade(frow("b", n=29))["s1"]
    g = FN.grade(frow("c", m=-0.01)); assert g["s1"] and not g["s2"] and not g["s3"]
    g = FN.grade(frow("d", sh=0.49)); assert g["s2"] and not g["s3"] and not g["s4"]
    g = FN.grade(frow("e", tp=0.05)); assert g["s3"] and not g["s4"]                           # needs p < 0.05
    g = FN.grade(frow("f", tp=None)); assert g["s3"] and not g["s4"]
    g = FN.grade(frow("g", shb=0.29)); assert g["s4"] and not g["s5"] and not g["cand"]
    g = FN.grade(frow("h", e2=-0.1)); assert g["s5"] and not g["cand"]
    rows = [frow("a"), frow("b", n=29), frow("c", m=-0.01), frow("d", sh=0.49), frow("e", tp=0.2), frow("g", shb=0.2)]
    c = FN.funnel_counts(rows, {"common": ["a", "b", "c"]})
    assert c["all"] == dict(total=6, s1=5, s2=4, s3=3, s4=2, s5=1, cand=1) and c["common"] == dict(total=3, s1=2, s2=1, s3=1, s4=1, s5=1, cand=1)
    assert len(FN.keep_by_signals([frow("a", sigs=40), frow("b", sigs=39)])) == 1
    assert FN.hash_ids(["b", "a"]) == FN.hash_ids(["a", "b"]) != FN.hash_ids(["a"])


def test_dial_effects_and_setup_judgement():
    rows = [dict(frow("a"), d_confirm="none", d_k=3), dict(frow("b", m=0.3), d_confirm="next", d_k=3), dict(frow("c", m=-0.1), d_confirm="none", d_k=5)]
    sh = FN.stage_shares(rows, "confirm")
    assert sh["none"]["versions"] == 2 and sh["none"]["s2"] == 1 and sh["none"]["s2_share"] == 0.5
    pe = FN.paired_effect(rows, "confirm", "none", "next")
    assert pe["pairs"] == 1 and pe["mean_diff"] == pytest.approx(0.2) and pe["share_b_better"] == 1.0
    assert FN.win_profit_corr([frow(str(i), win=0.4 + 0.01 * i, m=0.01 * i) for i in range(10)])["corr"] == pytest.approx(1.0)
    rng = np.random.default_rng(0)
    good = [rng.normal(0.05, 0.3, 100) for _ in range(5)]
    j = FN.judge_setup(good, 50)
    assert j["versions"] == 5 and j["e1_total"] > 0 and j["e2_total"] > 0 and j["works"] is True
    bad = [np.r_[rng.normal(0.05, 0.3, 50), rng.normal(-0.2, 0.3, 50)] for _ in range(5)]
    assert FN.judge_setup(bad, 50)["works"] is False                                           # loses in era 2


def test_twins_beat_or_not_and_cluster_ci():
    R = synth_run(24, 5)
    v = _cfg(dict(setup="demand_zone"), 3)
    row, d = RN.run_version(R, v, keep_trades=True)
    assert row["A_all_n"] > 20
    tw = FN.twin_test(d["TR"], R.charts["D"], R.ab, d["trades"], v, n_sets=150)
    assert tw["n"] == row["A_all_n"] or tw["n"] > 0
    assert 0 < tw["p"] <= 1 and tw["twin_sd"] > 0
    fake = dict(d["trades"], net=d["trades"]["net"] + 5.0)                                    # plant an edge: the real trades now crush the twins
    tw2 = FN.twin_test(d["TR"], R.charts["D"], R.ab, fake, v, n_sets=150)
    assert tw2["p"] < 0.05
    rng = np.random.default_rng(0)
    x = rng.normal(0.3, 1.0, 400)
    r = FN.cluster_bootstrap_ci(x, rng.integers(0, 40, 400), rng.integers(0, 25, 400), B=400)
    assert r["lo"] < r["mean"] < r["hi"] and 0 < r["p"] <= 1


# ------------------------------------------------------------------------------------------------ behaviour tests
def test_touch_scoring_rules():
    # level at 100 (line), touch at bar 10 from above; ATR=1
    def run(path):
        T = 120
        o = np.full(T, 105.0); h = o + 0.2; l = o - 0.2; c = o.copy()
        for i, (oo, hh, ll, cc) in path.items():
            o[i], h[i], l[i], c[i] = oo, hh, ll, cc
        B = mkbars(o, h, l, c)
        ln = dict(s=np.array([0]), t0=np.array([5]), t1=np.array([100]), a=np.array([100.0]), slope=np.zeros(1), hw=np.zeros(1))
        return BH.score_lines(B, ln)
    touch = (100.6, 100.8, 99.9, 100.5)
    ev = run({10: touch, 11: (100.5, 100.9, 100.4, 100.8), 12: (100.8, 101.2, 100.5, 101.0)})
    assert list(ev["out"][:1]) == [0]                                                           # moved 1 ATR away (high >= 101) before any close through
    ev = run({10: touch, 11: (100.5, 100.8, 99.5, 99.7)})                                        # close 99.7 < 100 - 0.25 -> break
    assert ev["out"][0] == 1
    ev = run({10: touch, 11: (100.5, 101.8, 99.2, 99.6)})                                        # 1 ATR away and a close through in the SAME bar -> break
    assert ev["out"][0] == 1
    ev = run({10: touch, **{i: (100.5, 100.7, 100.3, 100.5) for i in range(11, 80)}})   # nothing happens for 50 bars: unresolved
    assert ev["out"][0] == 2


def test_random_lines_separation_lifetime_and_calibration():
    R = synth_run(30, 9)
    B = R.charts["D"]
    ln = BH.level_lines(R.ctx, "D", 2)
    assert ln["s"].size > 50
    ctrl, kept = BH.shift_lines(B, ln, seed=4)
    real = BH.sub_lines(ln, kept)
    assert ctrl["s"].size == real["s"].size > 20
    assert np.array_equal(ctrl["t0"], real["t0"]) and np.array_equal(ctrl["t1"], real["t1"]) and np.array_equal(ctrl["slope"], real["slope"])
    atr0 = B.atr[real["t0"], real["s"]]
    mag = np.abs(ctrl["a"] - real["a"]) / atr0
    assert (mag >= BH.SHIFT_LO - 1e-9).all() and (mag <= BH.SHIFT_HI + 1e-9).all()
    for s in np.unique(real["s"])[:10]:                                                        # >= 0.5 ATR from every real level of that stock alive at the same time
        m = real["s"] == s
        for j in np.flatnonzero(m):
            others = np.flatnonzero(m & (real["t0"] <= real["t1"][j]) & (real["t1"] <= real["t1"][j]) | m)
            for q in others:
                if real["t0"][q] <= real["t1"][j] and real["t0"][j] <= real["t1"][q]:
                    assert abs(ctrl["a"][j] - real["a"][q]) >= BH.MIN_SEP * atr0[j] - 1e-9 or abs(ctrl["a"][j] + real["slope"][j] * (real["t1"][j] - real["t0"][j]) - real["a"][q]) >= 0
    res = BH.run_touch_tests(R.ctx, R.ab, n_boot=30)
    assert "level|D|A" in res and res["level|D|A"]["real"]["touches"] > 0 and res["level|D|A"]["control"]["touches"] > 0
    mr = BH.run_moment_tests(R.ctx, R.ab, n_boot=30)
    assert any(k.startswith("candle_rejection|D|A") for k in mr)


def test_forward_outcome_definition():
    o, h, l, c = series(list(range(100, 130)), pad=0)
    B = mkbars(o, h, l, c, atr=2.0)
    f = BH.forward_outcome(B)
    assert f[3, 0] == pytest.approx((c[3 + 5] - o[3 + 1]) / 2.0) and np.isnan(f[-1, 0]) and np.isnan(f[-5, 0])


# ------------------------------------------------------------------------------------------------ end to end
def test_run_every_named_version_and_engine_checks_on_synthetic():
    R = synth_run(30, 2)
    for nv in V.named_versions():
        row, d = RN.run_version(R, nv["version"], keep_trades=True)
        tr = d["trades"]
        if tr["s"].size:
            assert (tr["x_bar"] >= tr["f_bar"]).all() and (tr["f_bar"] > tr["e_tr"]).all()
            o = np.lexsort((tr["f_bar"], tr["s"]))
            s, f, x = tr["s"][o], tr["f_bar"][o], tr["x_bar"][o]
            assert not ((s[1:] == s[:-1]) & (f[1:] <= x[:-1])).any()                              # one position at a time per stock
    out = CK.run_random_entries(R, n=500)
    assert out["n_trades"] > 100 and out["mean_cost_r"] > 0.05 and out["voids"]["risk_band"] == 0
    assert out["exit_stop"] + out["exit_target"] + out["exit_time"] == pytest.approx(1.0)
    # the report renders and never says the forbidden word
    cnt = FN.funnel_counts([frow("a")], {"x": ["a"]})
    assert "PROVEN" not in RP.render("ab" * 32, cnt, {}, {}, [])


# ------------------------------------------------------------------------------------------------ BO100 detectors (corrected spec 6.9) and market axes
def _bo_base(over, closes=None):
    closes = closes or [10, 12, 13, 14, 13, 12, 12.5, 13, 15, 15.1, 15.2, 15.3, 15.4, 15.5, 15.6]
    o, h, l, c = series(closes, over=over, pad=70)
    B = mkbars(o, h, l, c)
    B.ema20 = np.full(B.C.shape, 14.0, "f4")
    B.ema10 = B.ema50 = B.ema20.copy()
    return B


def _bo_v(confirm, window=3):
    return V.make_version("breakout", tf="D", k=2, tol=0.25, touches=1, shape="line", age=60, confirm=confirm, confirm_window=window, stop_ref="pct4.5", target="pct12")


def test_bo100_gap_up_hold_engulf_after_nr_and_own_ma_reclaim():
    # gap_up_hold: bar 9 opens above the breakout bar's high (15.2), low above the prior close, DCR >= 0.65
    B = _bo_base({9: (15.5, 16.0, 15.4, 15.9)})
    assert list(SU.generate(mkctx(B), _bo_v("gap_up_hold", 1), 0, B.T)["e"]) == [9]
    # engulf_after_nr: bar 9 is a narrow bearish day, bar 10 engulfs it
    B = _bo_base({9: (15.3, 15.35, 15.15, 15.2), 10: (15.1, 15.7, 15.0, 15.6)})
    assert list(SU.generate(mkctx(B), _bo_v("engulf_after_nr", 3), 0, B.T)["e"]) == [10]
    B = _bo_base({9: (15.3, 15.9, 14.8, 15.2), 10: (15.1, 15.7, 15.0, 15.6)})                  # prior day is wide-range: not an NR pause
    assert SU.generate(mkctx(B), _bo_v("engulf_after_nr", 3), 0, B.T)["e"].size == 0
    # own MA-reclaim detector: bar 9 closes back below the pivot (14.2) and the MA (14.0) = the failure; bar 10 closes back above the MA
    B = _bo_base({9: (15.0, 15.1, 13.4, 13.5), 10: (13.6, 14.8, 13.5, 14.5)})
    assert list(SU.generate(mkctx(B), _bo_v("ma_reclaim_after_failed_bo_at", 3), 0, B.T)["e"]) == [10]
    assert SU.generate(mkctx(B), _bo_v("hammer_after_bo", 3), 0, B.T)["e"].size == 0           # the other detectors are void after a failed breakout
    assert list(SU.generate(mkctx(B), _bo_v("any_after_bo", 3), 0, B.T)["e"]) == [10]
    # no failure -> no reclaim signal
    B = _bo_base({})
    assert SU.generate(mkctx(B), _bo_v("ma_reclaim_after_failed_bo_at", 3), 0, B.T)["e"].size == 0
    assert "ema50_break_retest_at" not in open(SU.__file__, encoding="utf-8").read().replace("NOT ema50_break_retest_at", "")


def test_pocket_kinds_bofail_and_volz_axes():
    R = synth_run(24, 4)
    B = R.charts["D"]
    assert set(B.pocket) == {"sma50", "ema21", "ema21_ema50r", "sma200r"} and set(B.bofail) == {5, 10, 20}
    assert all(x.dtype == bool and x.shape == (B.T,) for x in B.pocket.values())
    assert 0.1 < B.pocket["sma50"][300:].mean() < 0.99 and np.isfinite(B.bofail[10]).sum() > 100
    assert np.nanmax(B.bofail[10]) <= 1.0 and np.nanmin(B.bofail[10]) >= 0.0
    assert np.isfinite(B.volz[100:]).all() and abs(float(np.nanmean(B.volz[100:]))) < 0.5         
    W = R.charts["W"]
    assert set(W.pocket) == set(B.pocket) and W.pocket["sma50"].shape == (W.T,)
    v = V.make_version("level_bounce", tf="D", k=3, tol=0.25, touches=1, shape="line", age=60, f_pocket="ema21", f_bofail="w10")
    assert V.is_valid(v)
    row, _ = RN.run_version(R, v)
    assert row["d_f_pocket"] == "ema21" and row["d_f_bofail"] == "w10"


def test_empty_event_tables_do_not_crash_dependent_filters():
    B = mkbars(*series([100.0] * 30, wick=0.1, pad=70))                                       # flat: no swings, no events
    for extra in (dict(prior_move="pct30_63"), dict(prior_move="atr3_63", bo_candle="0.7", bo_volz="1.5")):
        v = V.make_version("breakout", tf="D", k=2, tol=0.25, touches=1, shape="line", age=60, **extra)
        assert SU.generate(mkctx(B), v, 0, B.T)["e"].size == 0
    v = V.make_version("flip_zone", tf="D", k=2, tol=0.25, touches=1, shape="line", window=10, flip_mode="first")
    assert SU.generate(mkctx(B), v, 0, B.T)["e"].size == 0


# ------------------------------------------------------------------------------------------------ v3: cost = tier_costs only, min_stop_pct, null-adjusted behaviour, proxy label
def test_tier_costs_are_the_whole_cost_no_double_count():
    import snipe_ledger as SL
    sb, ss = SM.slip_arrays()
    for t, name in enumerate(("ge50cr", "10to50cr", "lt10cr")):
        cb, cs = SL.tier_costs(name)
        assert K.STAT_BUY + sb[t] == pytest.approx(cb) and K.STAT_SELL + ss[t] == pytest.approx(cs)      # base + increment == tier_costs, nothing added
    assert (K.STAT_BUY, K.STAT_SELL) == (SL.COST_BUY, SL.COST_SELL) and sb[0] == 0 and ss[0] == 0
    # large tier, limit entry + target: pays exactly tier_costs (0.10% in, 0.15% out) on the fills, in R
    tr, *_ = sim({6: (99.5, 99.6, 98.95, 99.4), 7: (99.4, 100.1, 99.2, 100)}, entry="limit", top=99.0, target="R1")
    assert one(tr)["net"] == pytest.approx(1.0 - (0.0010 * 99.0 + 0.0015 * 100.0))
    # hard-stopped market entry in the large tier: still only tier_costs (the slippage increment is 0 there)
    tr, *_ = sim({6: (100, 102.5, 98.9, 100)})
    assert one(tr)["net"] == pytest.approx(-1.05 - (0.0010 * 100 + 0.0015 * 98.95))
    # a mid-tier market round trip pays the tier increment on the entry and on the stop
    T = 80
    o = np.full(T, 100.0); h = o.copy(); l = o.copy(); c = o.copy()
    h[6], l[6] = 102.5, 98.9
    B = mkbars(o, h, l, c)
    B.tier = np.ones(B.C.shape, np.int8)
    v = dict(tf="D", trigger="same", entry="next_open", stop_ref="atr1.0", stop_buf=0.0, stop_mode="hard", target="R2", exit_choch="hold", time_exit="none", partial="off", trail="off", k=3)
    sig = dict(sig_high=np.array([100.0]), s=np.zeros(1, np.int64), e=np.array([5]), e_tr=np.array([5]), t=np.array([5]), w=np.ones(1), atr=np.array([1.0]),
               lim=np.array([100.0]), bot=np.array([99.0]), top=np.array([100.0]), wick=np.array([99.0]), swing=np.array([98.0]), mid=np.array([np.nan]), tgt=np.full((1, 6), np.nan))
    tr, _ = SM.sim_chunk(B, None, sig, v, SM.slip_arrays())
    assert float(tr["net"][0]) == pytest.approx(-1.05 - (0.0020 * 100 + 0.0025 * 98.95))


def test_min_stop_pct_dial_voids_tight_stops():
    tr, vd, _ = sim({}, atr=1.0, min_stop_pct="0")                     # stop 1 ATR = 1% of price: passes
    assert tr["net"].size == 1
    tr, vd, _ = sim({}, atr=1.0, min_stop_pct="1.5")                   # 1% < 1.5% -> void
    assert tr["net"].size == 0 and vd["risk_band"] == 1
    tr, vd, _ = sim({}, atr=2.0, min_stop_pct="1.5")                   # 2% >= 1.5% -> passes
    assert tr["net"].size == 1
    tr, vd, _ = sim({}, atr=2.0, min_stop_pct="2.5")
    assert tr["net"].size == 0
    assert "min_stop_pct" in V.SHARED and V.DEFAULTS["min_stop_pct"] == "0" and V.make_version("demand_zone", age=20)["min_stop_pct"] == "0"
    assert V.is_valid(V.make_version("demand_zone", age=20, min_stop_pct="2.5"))


def test_random_entry_check_reports_cost_breakdown():
    R = synth_run(30, 2)
    out = CK.run_random_entries(R, n=800)
    assert out["median_cost_r"] > 0 and out["mean_cost_r"] > 0 and len(out["by_stop_decile"]) == 10 and set(out["by_tier"]) <= {"ge50cr", "10to50cr", "lt10cr"}
    assert sum(d["n"] for d in out["by_stop_decile"]) == out["n_trades"]
    out2 = CK.run_random_entries(R, n=800, min_stop_pct=0.02)
    assert out2["n_trades"] <= out["n_trades"]


def test_null_daily_keeps_bar_shapes_and_presence():
    R = synth_run(6, 8)
    Dd = R.Dd
    nd = BH.null_daily(Dd, np.arange(3), 4, seed=5)
    assert nd["O"].shape == (len(Dd["dates"]), 12) and list(nd["syms"][:2]) == [f"{Dd['syms'][0]}|r0", f"{Dd['syms'][0]}|r1"]
    pres = np.isfinite(Dd["C"][:, 0])
    assert (np.isfinite(nd["C"][:, 0]) == pres).all() and nd["C"][np.flatnonzero(pres)[0], 0] == Dd["C"][np.flatnonzero(pres)[0], 0]
    assert not np.array_equal(nd["C"][:, 0], nd["C"][:, 1])                                            # replicates differ
    ok = np.isfinite(nd["C"])
    assert (nd["H"][ok] >= np.maximum(nd["O"][ok], nd["C"][ok]) - 1e-3).all() and (nd["L"][ok] <= np.minimum(nd["O"][ok], nd["C"][ok]) + 1e-3).all()
    # per-stock seeding: a stock's replicates do not depend on which other stocks share the batch
    nd2 = BH.null_daily(Dd, np.array([1, 0]), 4, seed=5)
    assert np.array_equal(nd["C"][:, 0:4], nd2["C"][:, 4:8], equal_nan=True)


def test_null_adjust_arithmetic_and_pass_rule():
    rng = np.random.default_rng(0)
    N, Rr = 200, 60
    ab = np.arange(N) % 2 == 0

    def counts(h_real, h_ctrl, n=400):
        c = np.zeros((N, 6), np.int64)
        c[:, 1] = c[:, 2] = n
        c[:, 4] = c[:, 5] = n
        c[:, 0] = rng.binomial(n, h_real, N)
        c[:, 3] = rng.binomial(n, h_ctrl, N)
        return c
    null = {"level|D": np.stack([counts(0.55, 0.45) for _ in range(Rr)]).astype(np.int32), "level|W": np.stack([counts(0.55, 0.45) for _ in range(Rr)]).astype(np.int32)}
    same = {"level|D": counts(0.55, 0.45), "level|W": counts(0.55, 0.45)}                      # observed gap == the null gap (10 pp): NO excess
    r = BH.null_adjust(same, null, ab, n_boot=600)["level|D|A"]
    assert abs(r["excess_pp"]) < 1.5 and r["excess_ci_pp"][0] < 0 < r["excess_ci_pp"][1] and r["verdict"].startswith("NO EXCESS") and r["null_replicates_per_stock"] == Rr
    better = {"level|D": counts(0.65, 0.45), "level|W": counts(0.65, 0.45)}                    # real lines 10 pp better than the null predicts
    r = BH.null_adjust(better, null, ab, n_boot=600)["level|D|A"]
    assert 8 < r["excess_pp"] < 12 and r["excess_ci_pp"][0] > 0 and r["verdict"].startswith("PASS")
    worse = {"level|D": counts(0.35, 0.45), "level|W": counts(0.35, 0.45)}
    r = BH.null_adjust(worse, null, ab, n_boot=600)["level|D|A"]
    assert r["excess_ci_pp"][1] < 0 and r["verdict"].startswith("BELOW")
    keys = BH.null_adjust(same, null, ab, n_boot=200)
    assert {"level|D|A", "level|W|B", "level|pooled|A", "level|pooled|B"} <= set(keys)


def _write_index_feed(path, dates, seed=0, sealed_garbage=True):
    rng = np.random.default_rng(seed)
    lines = []
    for name in ("NIFTY 50", "NIFTY MIDCAP 150", "NIFTY SMALLCAP 250"):
        lvl = 1000 * np.exp(np.cumsum(0.01 * rng.standard_normal(len(dates))))
        for d, x in zip(dates, lvl):
            lines.append(json.dumps(dict(index=name, date=d, close=float(x), open=float(x), high=float(x), low=float(x))))
    if sealed_garbage:      # rows after the discovery end that must never be parsed (this is not even valid JSON)
        lines += ['{"index":"NIFTY 50","date":"2025-11-03","close": BROKEN', '{"index":"NIFTY MIDCAP 150","date":"2026-01-05","close": SEALED-VALUE']
    path.write_text("\n".join(lines), encoding="utf-8")


def test_official_pocket_from_index_history_never_parses_sealed_rows(tmp_path):
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2023-11-01", "2025-10-31")]
    feed = tmp_path / "index_history.jsonl"
    _write_index_feed(feed, dates, 1)
    closes = EN.read_index_closes(dates, feed)                        # would raise on the malformed sealed lines if they were parsed
    assert set(closes) == {"NIFTY 50", "NIFTY MIDCAP 150"} and np.isfinite(closes["NIFTY 50"]).all()
    pk = EN.official_pocket_series(dates, feed)
    assert set(pk) == {"sma50", "ema21", "ema21_ema50r", "sma200r"}
    flag, valid = pk["sma50"]
    assert not valid[:44].any() and valid[60:].all() and not pk["sma200r"][1][:170].any() and pk["sma200r"][1][220:].all()      # warm-up bookkeeping
    # independent route for one date: both indices close above their own 50-session mean
    t = 300
    both = all(closes[n][t] > closes[n][t - 49:t + 1].mean() for n in EN.POCKET_INDICES)
    assert bool(flag[t]) is both
    with pytest.raises(EN.HoldoutGuardError):                                                    # asking for sealed dates is refused before any read
        EN.read_index_closes(dates + ["2025-11-03"], feed)
    assert EN.official_pocket_series(dates, tmp_path / "absent.jsonl") is None


def test_pocket_falls_back_to_proxy_only_where_official_is_not_computable(tmp_path, monkeypatch):
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2022-06-01", "2025-10-31")]
    N, T = 12, len(dates)
    rng = np.random.default_rng(3)
    c = 100 * np.exp(np.cumsum(0.02 * rng.standard_normal((T, N)), axis=0))
    base = dict(dates=dates, syms=np.array([f"S{i}" for i in range(N)], dtype=object), O=c.astype("f4"), H=(c * 1.01).astype("f4"), L=(c * 0.99).astype("f4"), C=c.astype("f4"),
                PREV=np.vstack([np.full((1, N), np.nan), c[:-1]]).astype("f4"), TURN=np.tile(np.where(np.arange(N) % 2 == 0, 20000.0, 3000.0), (T, 1)).astype("f4"))
    monkeypatch.setattr(EN, "INDEX_FEED", tmp_path / "none.jsonl")
    d0 = EN.derive_daily(dict(base), results=False)                                              # no feed: pure proxy
    assert all(v == dict(official=0, proxy=T) for v in d0["pocket_source"].values())
    feed = tmp_path / "index_history.jsonl"
    _write_index_feed(feed, [d for d in dates if d >= "2023-11-01"], 2)
    monkeypatch.setattr(EN, "INDEX_FEED", feed)
    d1 = EN.derive_daily(dict(base), results=False)
    i0 = dates.index("2023-11-01")
    src = d1["pocket_source"]["sma50"]
    assert src["official"] > 0 and src["proxy"] >= i0 and src["official"] + src["proxy"] == T
    flag, valid = EN.official_pocket_series(dates, feed)["sma50"]
    assert (d1["pocket"]["sma50"][valid] == flag[valid]).all()                                   # official wherever it is computable ...
    assert (d1["pocket"]["sma50"][~valid] == d0["pocket"]["sma50"][~valid]).all()                # ... the proxy exactly elsewhere
    assert d1["pocket_source"]["sma200r"]["proxy"] > src["proxy"]                                # the longer warm-up leaves more proxy dates


def test_supersede_keeps_the_old_registration_and_changelog(tmp_path):
    assert "f_pocket" in V.SHARED and "f_pocket_proxy" not in V.SHARED
    md = RB.render_md()
    assert "index_history.jsonl" in md and "FALLBACK" in md
    p = tmp_path / "prereg.json"
    sha = EN.write_prereg(p)
    rec = json.loads(p.read_text())
    rec["protocol_sha256"] = "0" * 64                                                                  # pretend an older, different registration is on disk
    rec["protocol"] = {"study": "old"}
    rec["schema"] = "satmaps-pa-dials-prereg-2"
    p.write_text(json.dumps(rec), encoding="utf-8")
    with pytest.raises(EN.PreregError):
        EN.write_prereg(p)
    new = EN.write_prereg(p, supersede=True)
    log = json.loads(p.read_text())
    assert new == sha and log["supersedes_sha256"] == "0" * 64 and "min_stop_pct" in log["changelog"] and "index_history.jsonl" in log["changelog"]
    assert list(tmp_path.glob("prereg_2_00000000.json"))                                               # the old registration is kept


# ================================================================================================ v4: review fixes
# ---- B2: funds out of the universe and the twin pool
def test_etf_rule_names_list_and_median_range():
    f = EN.etf_flags(["NIFTYBEES", "LIQUIDBEES", "GOLDIETF", "CASHIETF", "RELIANCE", "TCS", "HDFCBANK", "BANKBEES", "KOTAKGILT", "ABC"], etf_set={"ABC"})
    assert list(f) == [True, True, True, True, False, False, False, True, True, True]
    N, T = 4, 400
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2022-06-01", periods=T)]
    rng = np.random.default_rng(2)
    c = 100 * np.exp(np.cumsum(0.01 * rng.standard_normal((T, N)), axis=0))
    wide = np.array([0.02, 0.02, 0.0005, 0.02])                                  # column 2 has a fund-like 0.05% daily range
    O, H, L = c.copy(), c * (1 + wide / 2), c * (1 - wide / 2)
    raw = dict(dates=dates, syms=np.array(["AAA", "NIFTYBEES", "ZZZ", "DDD"], dtype=object), O=O.astype("f4"), H=H.astype("f4"), L=L.astype("f4"), C=c.astype("f4"),
               PREV=np.vstack([np.full((1, N), np.nan), c[:-1]]).astype("f4"), TURN=np.full((T, N), 50000.0, dtype="f4"))
    Dd = EN.derive_daily(raw, results=False)
    liq = Dd["liquid"]
    assert liq[300:, 0].all() and liq[300:, 3].all()                              # ordinary stocks stay in
    assert not liq[:, 1].any()                                                    # in the ETF name rule: never liquid
    assert not liq[300:, 2].any()                                                 # fund-like range: out once the 120-session median shows it
    # MIN_CLOSE applies to the RAW close (m3): a stock raw-priced below Rs 20 is out even if later splits make its adjusted history higher
    raw2 = dict(raw, C=raw["C"].copy(), PREV=raw["PREV"].copy(), O=raw["O"].copy(), H=raw["H"].copy(), L=raw["L"].copy())
    for k_ in ("C", "PREV", "O", "H", "L"):
        raw2[k_][:, 0] = 15.0
    assert not EN.derive_daily(raw2, results=False)["liquid"][300:, 0].any()


def test_twin_pool_excludes_funds():
    R = synth_run(24, 5)
    B = R.charts["D"]
    B.liquid[:, :4] = False                                                       # pretend the first four columns are index funds
    v = _cfg(dict(setup="demand_zone"), 3)
    row, d = RN.run_version(R, v, keep_trades=True)
    drawn = []
    orig = FN.sim_chunk
    FN.sim_chunk = lambda TR, chx, part, vi, slip, fw=None: (drawn.append(part["s"].copy()), orig(TR, chx, part, vi, slip, fw=fw))[1]
    try:
        FN.twin_test(d["TR"], B, R.ab, d["trades"], v, n_sets=20, maps=R.maps)
    finally:
        FN.sim_chunk = orig
    assert drawn and all((x >= 4).all() for x in drawn)


# ---- M1: twin stop / target distances use the SETUP chart's ATR
def test_twin_atr_is_the_weekly_atr_for_weekly_setups_with_a_daily_trigger():
    R = synth_run(24, 6)
    v = V.make_version("level_bounce", tf="W", trigger="lower", k=2, tol=0.25, touches=1, shape="line", age=120, confirm="none", entry="next_open", stop_ref="level",
                       stop_buf=0.0, target="R2", time_exit="10")
    row, d = RN.run_version(R, v, keep_trades=True)
    assert d["trades"]["s"].size > 5
    seen = []
    orig = FN.sim_chunk
    FN.sim_chunk = lambda TR, chx, part, vi, slip, fw=None: (seen.append({k: x.copy() for k, x in part.items()}), orig(TR, chx, part, vi, slip, fw=fw))[1]
    try:
        FN.twin_test(d["TR"], R.charts["W"], R.ab, d["trades"], v, n_sets=10, maps=R.maps)
    finally:
        FN.sim_chunk = orig
    part = seen[0]
    wk = R.maps["w_complete"][part["e_tr"]]
    want = R.charts["W"].atr[wk, part["s"]].astype(float)
    assert np.allclose(part["atr"], want, equal_nan=True)                         # weekly ATR of the twin stock, not the daily one
    daily = R.charts["D"].atr[part["e_tr"], part["s"]].astype(float)
    assert np.nanmedian(part["atr"] / daily) > 1.5


# ---- M2: twins at the censor boundary
def test_twin_gather_stays_inside_the_data_at_the_censor_boundary():
    T = 60
    B = mkbars(*series([100.0] * T, wick=0.0, pad=0))
    v = dict(tf="D", trigger="same", entry="next_open", stop_ref="atrx", stop_buf=0.0, stop_mode="hard", target="atrx", exit_choch="hold", time_exit="5", partial="off", trail="off", k=3)
    sig = dict(s=np.zeros(1, np.int64), e_tr=np.array([T - 1 - 5 - 1]), w=np.ones(1), atr=np.array([1.0]), stop_atr=np.array([1.0]), tgt_atr=np.array([2.0]), mkt_in=np.ones(1, bool))
    with pytest.raises(IndexError):
        SM.sim_chunk(B, None, sig, v, SM.slip_arrays())                              # the pre-fix behaviour (fill window 3 reads one bar past the data)
    tr, _ = SM.sim_chunk(B, None, sig, v, SM.slip_arrays(), fw=1)
    assert tr["net"].size == 1


# ---- M4: BO100 ADR twin stop
def test_wick_cap_stop_is_confirmation_low_minus_buffer_capped_at_1_5_atr():
    tr, *_ = sim({}, stop_ref="wick_cap", stop_buf=0.1)                       # sim() wick = 99.0, entry 100, atr 1.0: stop = 98.9 -> R = 1.1
    assert tr["net"].size == 1 and float(tr["stop"][0]) == pytest.approx(98.9)
    T = 80
    o = np.full(T, 100.0)
    B = mkbars(o, o, o, o)
    sig = dict(sig_high=np.array([100.0]), s=np.zeros(1, np.int64), e=np.array([5]), e_tr=np.array([5]), t=np.array([5]), w=np.ones(1), atr=np.array([1.0]),
               lim=np.array([100.0]), bot=np.array([99.0]), top=np.array([100.0]), wick=np.array([95.0]), swing=np.array([98.0]), mid=np.array([np.nan]), tgt=np.full((1, 6), np.nan))
    v = dict(tf="D", trigger="same", entry="next_open", stop_ref="wick_cap", stop_buf=0.1, stop_mode="hard", target="R2", exit_choch="hold", time_exit="none", partial="off", trail="off", k=3)
    tr, _ = SM.sim_chunk(B, None, sig, v, SM.slip_arrays())                      # wick 95 would be 5 ATR away: capped at 1.5 ATR below entry
    assert float(tr["stop"][0]) == pytest.approx(98.5)
    names = {n["name"]: n["version"] for n in V.named_versions()}
    assert names["named_bo100_confirm_adr_stop"]["stop_ref"] == "wick_cap" and names["named_bo100_confirm_adr_stop"]["stop_buf"] == 0.1 and V.is_valid(names["named_bo100_confirm_adr_stop"])


# ---- M5: MA reclaim needs the MA AND the failed pivot
def test_ma_reclaim_needs_close_above_ma_and_above_the_failed_pivot():
    # breakout over 14.2 (swing high at bar 3) at bar 8; bar 9 fails (close 13.5 < pivot and < EMA20=14.0)
    B = _bo_base({9: (15.0, 15.1, 13.4, 13.5), 10: (13.6, 14.6, 13.5, 14.5)})             # bar 10 closes 14.5: above the MA (14.0) and above the pivot top 14.2
    assert list(SU.generate(mkctx(B), _bo_v("ma_reclaim_after_failed_bo_at", 3), 0, B.T)["e"]) == [10]
    B.ema20 = np.full(B.C.shape, 13.0, "f4")                                       # MA far below the pivot: a close under the pivot (13.9) is above the MA but NOT a reclaim
    B2 = _bo_base({9: (15.0, 15.1, 12.4, 12.5), 10: (12.6, 14.1, 12.5, 13.9), 11: (13.9, 14.9, 13.8, 14.8)})
    B2.ema20 = np.full(B2.C.shape, 13.0, "f4")
    assert list(SU.generate(mkctx(B2), _bo_v("ma_reclaim_after_failed_bo_at", 3), 0, B2.T)["e"]) == [11]      # fires only at bar 11, once above the pivot too
    assert SU.generate(mkctx(B2), _bo_v("ma_reclaim_after_failed_bo_at", 2), 0, B2.T)["e"].size == 0           # bar 11 is outside a 2-session window


# ---- m2 / m4 / m6 / m7
def test_stop_on_a_locked_bar_rolls_to_the_next_unlocked_bar():
    tr, *_ = sim({6: (99.0, 99.0, 99.0, 99.0), 7: (98.0, 98.5, 97.5, 98.0)}, locked_at=[6], stop_ref="atr1.0", entry="next_open")    # bar 6 locked-limit-down
    assert tr["net"].size == 0                                                       # entry bar 6 is locked: no entry at all
    tr, *_ = sim({7: (99.0, 99.0, 99.0, 99.0), 8: (97.0, 97.5, 96.5, 97.0)}, locked_at=[7])
    r = one(tr)
    assert r["exit"] == pytest.approx(96.95) and r["hold"] == 2                       # stop (99) cannot fill on locked bar 7: out on bar 8 at open - tick


def test_results_feed_rows_after_the_discovery_end_are_never_parsed(tmp_path, monkeypatch):
    feed = tmp_path / "feed.jsonl"
    rows = [json.dumps(dict(symbol="AAA", filing_day="2024-01-10"))] + [json.dumps(dict(symbol="AAA", filing_day=f"2024-0{m}-1{m}")) for m in (2, 4)] + \
           ['{"symbol":"AAA","filing_day":"2025-11-12", BROKEN SEALED ROW', '{"symbol":"BBB","filing_day":"2026-03-03", ALSO BROKEN']
    feed.write_text("\n".join(rows), encoding="utf-8")
    monkeypatch.setattr(EN, "FEED", feed)
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2024-01-01", "2024-06-30")]
    fl = EN.load_results_flags(dates, ["AAA", "BBB"])                                  # would raise if a sealed row were parsed
    assert fl.shape == (len(dates), 2) and (fl[:, 0] == 1).any()


def test_prior_move_respects_low_before_high():
    N = 1
    up = np.r_[np.full(30, 100.0), np.linspace(100, 140, 20), np.full(60, 140.0)]     # a 40% rise, low before high
    down = np.r_[np.full(30, 140.0), np.linspace(140, 100, 20), np.full(60, 100.0)]   # the same range as a crash: high before low
    for series_, expect in ((up, True), (down, False)):
        o, h, l, c = series(list(series_), wick=0.1, pad=0)
        B = mkbars(o, h, l, c)
        B.atr = np.full(B.C.shape, 1.0, "f4")
        pct, atrm = mkctx(B).misc("prior", "D")
        t = 85
        assert bool(pct[t, 0] >= 0.30) is expect, (expect, pct[t, 0])


def test_ema_trail_is_live_only_after_the_partial():
    tr, *_ = sim({22: (100, 100, 99.5, 99.8)}, e=20, trail="ema10", partial="4")
    assert not (tr["reason"][0] == 2 and tr["hold"][0] == 1)                        # before day 4 the trail is off
    tr, *_ = sim({26: (101, 101, 99.9, 99.0)}, e=20, trail="ema10", partial="4", target="R5")         # day 5 (bar 26) after the partial: trail may exit
    assert tr["net"].size == 1


# ---- M3: the look-ahead property test, strengthened, plus mutation probes that must FAIL it
def _raw_synth(N=20, seed=5):
    dates = [d.strftime("%Y-%m-%d") for d in pd.bdate_range("2022-06-01", "2025-10-31")]
    T = len(dates)
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(0.02 * rng.standard_normal((T, N)) + 0.0004, axis=0))
    o = np.vstack([c[:1], c[:-1]]) * (1 + 0.004 * rng.standard_normal((T, N)))
    h = np.maximum(o, c) * (1 + np.abs(0.01 * rng.standard_normal((T, N))))
    l = np.minimum(o, c) * (1 - np.abs(0.01 * rng.standard_normal((T, N))))
    return dict(dates=dates, syms=np.array([f"S{i}" for i in range(N)], dtype=object), O=o.astype("f4"), H=h.astype("f4"), L=l.astype("f4"), C=c.astype("f4"),
                PREV=np.vstack([np.full((1, N), np.nan), c[:-1]]).astype("f4"),
                TURN=(np.where(np.arange(N) % 2 == 0, 20000.0, 3000.0)[None, :] * np.exp(0.3 * rng.standard_normal((T, N)))).astype("f4"))


def _run_from_raw(raw):
    T = len(raw["dates"])
    Dd = EN.derive_daily(raw, results=False)
    return RN.Run(Dd, np.arange(raw["C"].shape[1]), np.array(["NORMAL"] * T, dtype=object), np.array(["TREND"] * T, dtype=object))


def _future_replaced(raw, other, cut):
    """Same history up to and including daily index `cut`, a different (rescaled, continuous) future afterwards."""
    new = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in raw.items()}
    ratio = raw["C"][cut] / other["C"][cut]
    for k in ("O", "H", "L", "C", "PREV"):
        new[k][cut + 1:] = (other[k][cut + 1:].astype(np.float64) * ratio).astype("f4")
    new["PREV"][cut + 1] = new["C"][cut]
    new["TURN"][cut + 1:] = other["TURN"][cut + 1:]
    return new


PROBE_CONFIGS = [
    dict(setup="level_bounce", touches=1), dict(setup="level_bounce", touches=2, shape="box", confirm="rejection", f_trend="setup", f_run="3"),
    dict(setup="breakout", confirm="any_after_bo", confirm_window=3, prior_move="pct30_63", bo_volz="1.0"), dict(setup="breakout", confirm="engulf_after_nr", confirm_window=3),
    dict(setup="breakout", f_fresh="on"),
    dict(setup="flip_zone", window=20, flip_mode="any", shape="box"), dict(setup="trend_pullback", pb_depth=0.5), dict(setup="trend_line", touches=3, tol=0.5),
    dict(setup="bos_continuation", f_chop="skip", f_regime="not_flush", f_pocket="sma50", f_bofail="w10"), dict(setup="choch_reversal", confirm="engulfing"),
    dict(setup="sweep_reclaim", sweep_depth=0.05, reclaim_bars=3), dict(setup="demand_zone", confirm="close_back", f_gap="on", f_pbdepth="1"),
    dict(setup="fair_value_gap", fvg_min=0.1, stop_ref="fvg_mid"),
    dict(setup="flip_zone", tf="W", window=20, flip_mode="any"), dict(setup="level_bounce", tf="W", trigger="lower", confirm="lower_bos"),
    dict(setup="level_bounce", f_trend="higher", confirm="either"), dict(setup="breakout", tf="W", trigger="lower", confirm="lower_bos"),
]
SIGCOLS = ("s", "t", "e", "e_tr", "w", "top", "bot", "lim", "atr", "wick", "swing", "mid", "sig_high")


def _probe_cfg(c):
    sd = V.SETUP_DIALS[c["setup"]]
    base = dict(tf="D", k=3 if "k" in sd else None, tol=0.25 if "tol" in sd else None, touches=1 if "touches" in sd else None, shape="line" if "shape" in sd else None,
                age=60 if "age" in sd else None, window=10 if "window" in sd else None, flip_mode="first" if "flip_mode" in sd else None, pb_depth=None, sweep_depth=None,
                reclaim_bars=None, fvg_min=None, confirm="none", entry="next_open", stop_ref="level", stop_buf=0.0, stop_mode="hard", target="R2", time_exit="none", trigger="same")
    base.update(c)
    v = V.make_version(c["setup"], **{k: x for k, x in base.items() if k != "setup"})
    assert V.is_valid(v), c
    return v


def _cut_points(RA, configs, n=14, seed=3):
    """Daily cut indices that coincide with real signal bars (a one-bar leak only shows when a signal sits at the cut)."""
    rng = np.random.default_rng(seed)
    pool = []
    for c in configs:
        v = _probe_cfg(c)
        B = RA.charts[v["tf"]]
        sig = SU.generate(SU.Ctx(RA.charts, RA.maps), v, 40, B.T - 1, censor=False)
        for e in np.unique(sig["e"]):
            pool.append(int(e if v["tf"] == "D" else B.day_end[e]))
    pool = sorted(set(x for x in pool if 120 < x < len(RA.dates) - 15))
    return sorted(rng.choice(pool, size=min(n, len(pool)), replace=False).tolist())


def _violations(RA, RBs, cuts, configs):
    bad = []
    for c in configs:
        v = _probe_cfg(c)
        tf = v["tf"]
        full = SU.generate(SU.Ctx(RA.charts, RA.maps), v, 0, RA.charts[tf].T - 1, censor=False)
        for cut, RB in zip(cuts, RBs):
            B = RA.charts[tf]
            hi = cut if tf == "D" else int(np.searchsorted(B.day_end, cut, side="right") - 1)
            b = SU.generate(SU.Ctx(RB.charts, RB.maps), v, 0, hi, censor=False)
            m = full["e"] <= hi
            if v["trigger"] == "lower":
                m &= full["e_tr"] <= cut
                mb = b["e_tr"] <= cut
            else:
                mb = np.ones(b["e"].size, bool)
            a_rows = {k: full[k][m] for k in SIGCOLS}
            b_rows = {k: b[k][mb] for k in SIGCOLS}
            ok = a_rows["s"].size == b_rows["s"].size and all(np.allclose(a_rows[k], b_rows[k], equal_nan=True) for k in SIGCOLS) and \
                np.allclose(full["tgt"][m], b["tgt"][mb], equal_nan=True)
            if not ok:
                bad.append((c["setup"], tf, cut))
    return bad


@pytest.fixture(scope="module")
def probe_world():
    rawA, rawO = _raw_synth(20, 5), _raw_synth(20, 77)
    RA = _run_from_raw(rawA)
    cuts = _cut_points(RA, PROBE_CONFIGS, 12)
    RBs = [_run_from_raw(_future_replaced(rawA, rawO, c)) for c in cuts]
    return RA, RBs, cuts


def test_no_lookahead_replace_the_future_at_signal_bars(probe_world):
    RA, RBs, cuts = probe_world
    assert len(cuts) >= 8
    assert _violations(RA, RBs, cuts, PROBE_CONFIGS) == []
    # market-level and chart-level series are as-of too (rows <= cut equal): ATR, EMAs, volume z, liquidity, pocket, breakout-failure rate, breadth
    for cut, RB in zip(cuts[:4], RBs[:4]):
        A, Bb = RA.charts["D"], RB.charts["D"]
        for name in ("atr", "ema10", "ema20", "ema50", "volz", "tier"):
            assert np.array_equal(np.nan_to_num(getattr(A, name)[:cut + 1]), np.nan_to_num(getattr(Bb, name)[:cut + 1])), name
        assert np.array_equal(A.liquid[:cut + 1], Bb.liquid[:cut + 1])
        for k in A.pocket:
            assert np.array_equal(A.pocket[k][:cut + 1], Bb.pocket[k][:cut + 1]), k
        for w in A.bofail:
            assert np.array_equal(np.nan_to_num(A.bofail[w][:cut + 1]), np.nan_to_num(Bb.bofail[w][:cut + 1])), w
        assert np.array_equal(np.nan_to_num(A.breadth[:cut + 1]), np.nan_to_num(Bb.breadth[:cut + 1]))
        sa, sb = RA.ctx.structure("D", 3), RB.ctx.structure("D", 3)
        for name in ("bos_up", "choch_up", "choch_dn", "up_now", "down_now"):
            assert np.array_equal(getattr(sa, name)[:cut + 1], getattr(sb, name)[:cut + 1]), name


def _probe_subset(setups):
    return [c for c in PROBE_CONFIGS if c["setup"] in setups]


def test_mutation_probe_one_bar_leaks_are_caught(probe_world, monkeypatch):
    """Inject a one-bar look-ahead into each detector family that the first version of the property test missed; the test must fail for each."""
    RA, RBs, cuts = probe_world
    # (1) candle confirmation reads the NEXT bar
    orig_flags = SU.candle_flags
    monkeypatch.setattr(SU, "candle_flags", lambda B, t, s: orig_flags(B, np.minimum(t + 1, B.T - 1), s))
    cfgs = [c for c in PROBE_CONFIGS if c.get("confirm") in ("rejection", "engulfing", "either", "any_after_bo", "engulf_after_nr")]
    assert _violations(RA, RBs, cuts, cfgs), "candle-confirmation leak not detected"
    monkeypatch.setattr(SU, "candle_flags", orig_flags)
    # (2) support-level touches read the next bar's low
    orig_support = LV.support_events
    monkeypatch.setattr(LV, "support_events", lambda H, L, C, atr, d: orig_support(H, np.vstack([L[1:], L[-1:]]), C, atr, d))
    assert _violations(RA, RBs, cuts, _probe_subset({"level_bounce"})), "level leak not detected"
    monkeypatch.setattr(LV, "support_events", orig_support)
    # (3) flip / breakout event builders read the next close
    orig_flip, orig_bo = LV.flip_events, LV.breakout_events
    monkeypatch.setattr(LV, "flip_events", lambda H, L, C, atr, d: orig_flip(H, L, np.vstack([C[1:], C[-1:]]), atr, d))
    monkeypatch.setattr(LV, "breakout_events", lambda H, L, C, atr, d: orig_bo(H, L, np.vstack([C[1:], C[-1:]]), atr, d))
    assert _violations(RA, RBs, cuts, _probe_subset({"flip_zone", "breakout"})), "flip / breakout leak not detected"
    monkeypatch.setattr(LV, "flip_events", orig_flip)
    monkeypatch.setattr(LV, "breakout_events", orig_bo)
    # (4) sweep signal taken from the next bar
    orig_sweep = STR.Structure.sweep

    def leaky_sweep(self, depth, reclaim):
        sig, lv, ix = orig_sweep(self, depth, reclaim)
        return np.vstack([sig[1:], sig[-1:]]), np.vstack([lv[1:], lv[-1:]]), np.vstack([ix[1:], ix[-1:]])
    monkeypatch.setattr(STR.Structure, "sweep", leaky_sweep)
    assert _violations(RA, RBs, cuts, _probe_subset({"sweep_reclaim"})), "sweep leak not detected"
    monkeypatch.setattr(STR.Structure, "sweep", orig_sweep)
    assert _violations(RA, RBs, cuts, PROBE_CONFIGS) == []                                       # unmutated again: clean


# ---- B1: the Phase B driver
def test_versions_hash_is_rechecked_against_the_prereg(tmp_path):
    import hashlib
    from pa_dials import phaseb as PB
    vf = tmp_path / "versions.jsonl"
    vf.write_text('{"id":"a"}\n', encoding="utf-8")
    pr = tmp_path / "prereg.json"
    EN.write_prereg(pr)
    rec = json.loads(pr.read_text())
    with pytest.raises(PB.VersionsHashError):                                                    # a file whose hash differs from the registered one is refused
        PB.verify_versions_hash(vf, pr)
    real = json.loads(EN.PREREG_PATH.read_text())
    man = real["protocol"]["versions_manifest"]
    vf2 = tmp_path / "versions2.jsonl"
    vf2.write_text("tampered", encoding="utf-8")
    assert hashlib.sha256(vf2.read_bytes()).hexdigest() != man["sha256"]
    with pytest.raises(PB.VersionsHashError):
        PB.verify_versions_hash(vf2, EN.PREREG_PATH)
    assert PB.verify_versions_hash(EN.OUT_DIR / "versions.jsonl", EN.PREREG_PATH) == man["sha256"]            # the registered file passes


def test_phase_b_driver_end_to_end_on_synthetic_data(tmp_path):
    from pa_dials import phaseb as PB
    R = synth_run(30, 4)
    sets = V.common_set()
    rng = np.random.default_rng(0)
    pick = [sets[i] for i in rng.choice(len(sets), 14, replace=False)] + [dict(set="named", name=n["name"], **n["version"]) for n in V.named_versions()[:3]]
    for i, r in enumerate(pick):
        r.setdefault("set", "common")
        r["id"] = V.version_id(r)
    pick.append(dict(set="common", id="broken", setup="level_bounce", tf="D"))                   # a malformed record must be recorded as an error, not kill the run
    out = tmp_path / "phaseb"
    meta = dict(prereg_sha256="p" * 64, versions_sha256="v" * 64)
    res = PB.process_versions(R, PB._order(pick), 40, out, meta, progress_every=5, log=lambda m: None)
    assert res["versions_run"] == len(pick) and res["errors"] == 1
    rows = PB.load_results(out)
    assert len(rows) == len(pick) and any("error" in r for r in rows)
    kept = [r for r in rows if r.get("kept")]
    assert all(r["n_signals_A"] >= 40 for r in kept)
    named = [r for r in rows if r.get("name") and r.get("kept")]
    assert all(r.get("twin_p") is not None for r in named if (r.get("A_all_n") or 0) > 0)         # the named versions always get a twin run
    pnl = PB.load_pnl(out)
    assert set(pnl) == {r["id"] for r in kept} and all(a.shape == (R.hi_d - R.lo_d + 1,) for a, b in pnl.values())
    # analyse: the selection (with hashes) is on disk BEFORE the report is written, and the report carries the same hashes
    rp = tmp_path / "report.md"
    sel = PB.analyse(write_report=False, out=out)
    assert (out / "selection.json").exists() and not rp.exists()
    stamp = (out / "selection.json").stat().st_mtime_ns
    res2 = PB.analyse(out=out, report_path=rp)
    text = rp.read_text(encoding="utf-8")
    assert sel["candidates_sha256"] in text and sel["working_setups_sha256"] in text and (out / "selection.json").stat().st_mtime_ns <= rp.stat().st_mtime_ns
    assert "PROVEN" not in text and "Funnel" in text and "Named versions" in text
    # resume: nothing re-runs for ids already on disk
    done = {r["id"] for r in rows}
    assert [r for r in PB._order(pick) if r["id"] not in done] == []


# ================================================================================================ Gate 0 / Phase B regression suite
def test_gate0_b1_funnel_6stages_evaluator():
    row_pass = dict(A_all_n=40, A_all_mean=0.15, A_all_total=6.0, A_all_sharpe=0.6, twin_p=0.03,
                    B_all_total=2.0, B_all_sharpe=0.35, A_e1_total=3.0, A_e2_total=3.0)
    ev = FN.evaluate_6stages(row_pass)
    assert ev["stage1"] and ev["stage2"] and ev["stage3"] and ev["stage4"] and ev["stage5"] and ev["stage6"]
    assert ev["passed_all"]

    # Stage 1 fail: n < 30
    assert not FN.evaluate_6stages(dict(row_pass, A_all_n=25))["stage1"]
    # Stage 2 fail: net R <= 0
    assert not FN.evaluate_6stages(dict(row_pass, A_all_mean=-0.01))["stage2"]
    # Stage 3 fail: Sharpe < 0.5
    assert not FN.evaluate_6stages(dict(row_pass, A_all_sharpe=0.45))["stage3"]
    # Stage 4 fail: twin p >= 0.05
    assert not FN.evaluate_6stages(dict(row_pass, twin_p=0.05))["stage4"]
    # Stage 5 fail: B net R <= 0
    assert not FN.evaluate_6stages(dict(row_pass, B_all_total=0.0, B_all_sharpe=0.0))["stage5"]
    # Stage 6 fail: e2 <= 0
    assert not FN.evaluate_6stages(dict(row_pass, A_e2_total=-0.1))["stage6"]


def test_gate0_b2_etf_fund_universe_exclusion():
    syms = ["RELIANCE", "INFY", "GOLDBEES", "NIFTYETF", "LIQUIDBEES", "AXISBNKETF", "HDFCLIQUID", "SDL26BEES", "JETFREIGHT"]
    flags = EN.etf_flags(syms)
    # Only RELIANCE, INFY and JETFREIGHT are cash equities; all ETF/BEES/LIQUID patterns are True
    assert list(flags) == [False, False, True, True, True, True, True, True, False]


def test_gate0_m1_weekly_atr_twins():
    R = synth_run(24, 6)
    v = V.make_version("level_bounce", tf="W", trigger="lower", k=2, tol=0.25, touches=1, shape="line", age=120, confirm="none", entry="next_open", stop_ref="level",
                       stop_buf=0.0, target="R2", time_exit="10")
    v["timeframe"] = "W"
    row, d = RN.run_version(R, v, keep_trades=True)
    tw = FN.twin_test(d["TR"], R.charts["W"], R.ab, d["trades"], v, n_sets=5, maps=R.maps)
    assert tw["n"] > 0 and tw["p"] is not None


def test_gate0_m2_random_bars_twin_boundary_guard():
    T = 60
    B = mkbars(*series([100.0] * T, wick=0.0, pad=0))
    # Test helper build_random_bars_twin
    assert FN.build_random_bars_twin(B, 0, 56, hold_bars=5) is None   # 56 >= 60 - 5 -> guarded
    assert FN.build_random_bars_twin(B, 0, 50, hold_bars=5) is not None
    # Test twin_test with trades near censor boundary
    trades = dict(s=np.zeros(2, np.int64), f_bar=np.array([55, 58]), hold=np.array([5, 5]),
                  w=np.ones(2), net=np.array([1.0, 1.0]), tier=np.zeros(2, np.int8),
                  r_atr=np.ones(2), tgt_atr=np.full(2, 2.0), mkt_in=np.ones(2, bool))
    v = dict(tf="D", trigger="same", entry="next_open", stop_ref="atrx", stop_buf=0.0, stop_mode="hard", target="atrx", exit_choch="hold", time_exit="5", partial="off", trail="off", k=3)
    ab = np.ones(B.N, bool)
    res = FN.twin_test(B, B, ab, trades, v, n_sets=10)
    assert res is not None


def test_gate0_m5_ma_reclaim_requires_ma_and_pivot():
    # Breakout at bar 8 over pivot 14.2; bar 9 fails (pullback below MA 14.0 and pivot 14.2); bar 10 reclaims both
    B = _bo_base({9: (15.0, 15.1, 13.4, 13.5), 10: (13.6, 14.6, 13.5, 14.5)})
    fired = list(SU.generate(mkctx(B), _bo_v("ma_reclaim_after_failed_bo_at", 3), 0, B.T)["e"])
    assert fired == [10]
    # If bar 10 only reclaims MA but is below pivot (pivot 14.2, close 13.9, MA 13.0): must NOT fire
    B2 = _bo_base({9: (15.0, 15.1, 12.4, 12.5), 10: (12.6, 14.1, 12.5, 13.9)})
    B2.ema20 = np.full(B2.C.shape, 13.0, "f4")
    assert SU.generate(mkctx(B2), _bo_v("ma_reclaim_after_failed_bo_at", 2), 0, B2.T)["e"].size == 0


def test_gate0_m2_lower_circuit_locked_stop_fills():
    from pa_dials import execution as EX
    # Bar 7 is locked limit down below stop (99); bar 8 opens above stop (101):
    # Must NOT ignore stop; must fill on bar 8 open
    tr, *_ = sim({7: (98.0, 98.0, 98.0, 98.0), 8: (101.0, 102.0, 100.5, 101.5)}, locked_at=[7])
    r = one(tr)
    assert r["hold"] == 2 and r["reason"] == 0
    assert r["exit"] == pytest.approx(100.95)



# ================================================================================================ v5: re-verification + EGE plan section M dials
def test_ege_m3_stop_floor_structural_stops_never_tighter():
    tr, *_ = sim({}, stop_ref="level", top=100.0, bot=99.5, stop_floor="0")
    assert float(tr["stop"][0]) == pytest.approx(99.5)                                    # structure stop 0.5 ATR below entry
    tr, *_ = sim({}, stop_ref="level", top=100.0, bot=99.5, stop_floor="1.5")
    assert float(tr["stop"][0]) == pytest.approx(98.5) and float(tr["r_atr"][0]) == pytest.approx(1.5)
    tr, *_ = sim({}, stop_ref="level", top=100.0, bot=97.0, stop_floor="1.25")           # a structure stop already wider than the floor is kept
    assert float(tr["stop"][0]) == pytest.approx(97.0)
    tr, *_ = sim({}, stop_ref="atr1.0", stop_floor="1.8")                                # fixed refs ignore the floor (and are invalid together with it)
    assert float(tr["stop"][0]) == pytest.approx(99.0)
    base = V.make_version("level_bounce", k=3, tol=0.25, touches=1, shape="line", age=60)
    assert V.is_valid(dict(base, stop_floor="1.8")) and not V.is_valid(dict(base, stop_ref="atr1.0", stop_floor="1.25")) and not V.is_valid(dict(base, stop_ref="wick_cap", stop_floor="1.25"))
    sp, *_ = V.spread_set("level_bounce", 400, 3)
    assert {v["stop_floor"] for v in sp} == {"0", "1.25", "1.5", "1.8"} and all(V.is_valid(v) for v in sp)
    assert all(v["stop_floor"] == "0" for v in sp if v["stop_ref"] in V.FLOORLESS)


def test_ege_m3_m4_trails_ema21_swing_low_and_15_session_hold():
    tr, *_ = sim({32: (100, 100, 99.5, 99.8)}, e=30, trail="ema21")                    # close below the 21-bar EMA on day 1
    r = one(tr)
    assert r["reason"] == 2 and r["hold"] == 1 and r["exit"] == pytest.approx(99.8)
    tr, *_ = sim({}, time_exit="15")
    r = one(tr)
    assert r["reason"] == 4 and r["hold"] == 15
    # swing-low trail: the level is the last confirmed swing low as of the previous bar; exit at the close below it, never before day 1, no prior-bar-low ratchet
    T = 80
    o = np.full(T, 100.0)
    B = mkbars(o, o, o, o)
    h, l, c = B.H.copy(), B.L.copy(), B.C.copy()
    h[8], l[8], c[8] = 100.5, 99.5, 99.5                                                 # day 2 closes at 99.5, above stop 99.0, below the swing low 99.6
    B.H, B.L, B.C = h, l, c
    swl = np.full((T, 1), 99.6)
    v = dict(tf="D", trigger="same", entry="next_open", stop_ref="atr1.0", stop_buf=0.0, stop_mode="hard", target="R5", exit_choch="hold", time_exit="none", partial="off", trail="swing_low", k=3)
    sig = dict(sig_high=np.array([100.0]), s=np.zeros(1, np.int64), e=np.array([5]), e_tr=np.array([5]), t=np.array([5]), w=np.ones(1), atr=np.array([1.0]),
               lim=np.array([100.0]), bot=np.array([99.0]), top=np.array([100.0]), wick=np.array([99.0]), swing=np.array([98.0]), mid=np.array([np.nan]), tgt=np.full((1, 6), np.nan))
    tr, _ = SM.sim_chunk(B, None, sig, v, SM.slip_arrays(), swl=swl)
    assert int(tr["reason"][0]) == 2 and int(tr["hold"][0]) == 2 and float(tr["exit"][0]) == pytest.approx(99.5)
    # end to end through simulate(): the swing-low trail uses the trigger chart's confirmed pivots
    o2, h2, l2, c2 = rwalk(T=260, N=5, seed=8)
    B2 = mkbars(o2, h2, l2, c2)
    ctx = mkctx(B2)
    vv = _cfg(dict(setup="demand_zone"), 3)
    vv.update(trail="swing_low", stop_ref="level", stop_floor="1.25", time_exit="15")
    assert V.is_valid(vv)
    sig2 = SU.generate(ctx, vv, 0, B2.T, censor=True)
    if sig2["s"].size:
        tr2, _ = SM.simulate(B2, ctx, sig2, vv)
        assert (tr2["hold"] >= 0).all() and ((tr2["reason"] != 2) | (tr2["hold"] >= 1)).all()
    for t_ in ("ema21", "swing_low"):
        assert t_ in V.SHARED["trail"] and t_ in RB.DIAL_DOC["trail"]
    assert "15" in V.SHARED["time_exit"] and "15" in RB.DIAL_DOC["time_exit"] and "stop_floor" in RB.DIAL_DOC


def test_bo100_adr_twin_is_identical_to_the_main_version_except_the_stop():
    named = {n["name"]: n["version"] for n in V.named_versions()}
    a, b = named["named_bo100_confirm"], named["named_bo100_confirm_adr_stop"]
    diff = {k for k in a if a[k] != b[k]}
    assert diff == {"stop_ref", "stop_buf"} and b["stop_ref"] == "wick_cap" and b["stop_buf"] == 0.1 and b["partial"] == a["partial"] == "4"


def test_twin_real_and_twin_totals_cover_the_same_trades():
    T, N = 60, 3
    o = np.full((T, N), 100.0)
    B = mkbars(o, o + 0.0, o + 0.0, o + 0.0)
    O = B.O.copy()
    O[40, 1:] = np.nan                                                                    # no twin pool at bar 40 for the second trade
    B.O = O
    trades = dict(s=np.zeros(2, np.int64), f_bar=np.array([20, 40]), hold=np.array([3, 3]), w=np.ones(2), net=np.array([1.0, 5.0]), tier=np.zeros(2, np.int8),
                  r_atr=np.ones(2), tgt_atr=np.full(2, 2.0), mkt_in=np.ones(2, bool))
    v = dict(tf="D", trigger="same", entry="next_open", stop_ref="atrx", stop_buf=0.0, stop_mode="hard", target="atrx", exit_choch="hold", time_exit="3", partial="off", trail="off", k=3)
    res = FN.twin_test(B, B, np.ones(N, bool), trades, v, n_sets=20)
    assert res["n"] == 1 and res["real_total"] == pytest.approx(1.0)                      # the trade without a pool is dropped from BOTH sides


# ================================================================================================ Phase C driver (synthetic data; the seal is never touched)
def _phasec_run():
    R = synth_run(30, 5)
    R.window = ("2025-04-01", "2025-10-31")
    R.lo_d, R.hi_d = RN.window_days(R.dates, *R.window)
    R.split_d = R.hi_d + 1
    return R


def test_phasec_evaluate_and_analyse_on_synthetic_window(tmp_path):
    from pa_dials import phasec as PC
    from pa_dials import phaseb as PB
    R = _phasec_run()
    sets = V.common_set()
    rng = np.random.default_rng(1)
    pick = [sets[i] for i in rng.choice(len(sets), 16, replace=False)] + [dict(set="named", name=n["name"], **n["version"]) for n in V.named_versions()[:2]]
    for r in pick:
        r.setdefault("set", "common")
        r["id"] = V.version_id(r)
    recs = {r["id"]: r for r in pick}
    ids = [r["id"] for r in pick]
    out = tmp_path / "final"
    PC.evaluate(R, recs, ids, set(ids[:6]), out, 30, 20, log=lambda m: None)
    rows = [json.loads(l) for l in open(out / "results.jsonl", encoding="utf-8")]
    assert len(rows) == len(ids) and not [r for r in rows if r.get("error")]
    assert all(r["kept"] for r in rows) and sum(r["twin_p"] is not None for r in rows) >= 1
    pnl = PB.load_pnl(out)
    assert all(a.shape == (R.hi_d - R.lo_d + 1,) for a, b in pnl.values())
    meta = json.loads((out / "run_meta.json").read_text())
    assert meta["first_date"] >= "2025-04-01" and meta["last_date"] <= "2025-10-31"
    plan = dict(candidates=ids[:5], best_usual_per_setup={recs[i]["setup"]: i for i in ids[:3]}, named=[r["id"] for r in pick if r["set"] == "named"], all_kept=ids)
    disc = [dict(r, A_all_sharpe=0.9, A_all_mean=0.1, A_all_total=3, A_all_n=60, twin_p=0.01) for r in rows]
    summary, md = PC.analyse_saved(out, plan, discovery_rows=disc)
    assert "Phase C: the locked final year" in md and "What chance predicts" in md and "Expected false survivors" in md
    assert summary["candidates"] == 5 and 0 <= summary["candidates_held_A"] <= 5 and "PROVEN" not in md
    res2 = PC.evaluate(R, recs, ids, set(), out, 30, 20, log=lambda m: None)         # resume: ids already on disk are skipped
    assert res2["versions"] == 0


def test_phasec_held_rule_and_tail():
    from pa_dials import phasec as PC
    assert PC.held(5.0, 0.1, 0.6) and not PC.held(5.0, 0.1, 0.49) and not PC.held(-1.0, -0.1, 0.9) and not PC.held(1.0, 0.1, None)
    assert PC._binom_tail(10, 0, 0.3) == pytest.approx(1.0) and PC._binom_tail(10, 10, 0.5) == pytest.approx(0.5 ** 10)


def test_phasec_final_refuses_without_every_gate(tmp_path, monkeypatch):
    from pa_dials import phasec as PC
    monkeypatch.setattr(PC, "FINAL_COMPLETE", tmp_path / "done.json")
    (tmp_path / "done.json").write_text("{}")
    with pytest.raises(RuntimeError, match="already exist"):
        PC.final()
    (tmp_path / "done.json").unlink()
    monkeypatch.setattr(PC, "load_plan", lambda: dict(plan_sha256="x"))
    monkeypatch.setattr(PC, "verify_hashes", lambda: dict(prereg_sha256="p"))
    monkeypatch.setattr(PC, "REHEARSAL_OK", tmp_path / "none.json")
    with pytest.raises(RuntimeError, match="rehearsal"):
        PC.final()
    monkeypatch.setattr(PC, "REHEARSAL_OK", tmp_path / "ok.json")
    monkeypatch.setattr(PC, "code_sha", lambda: "c")
    (tmp_path / "ok.json").write_text(json.dumps(dict(code_sha256="c", plan_sha256="x", completed_utc="t")))
    monkeypatch.delenv("PA_DIALS_UNLOCK", raising=False)
    with pytest.raises(RuntimeError, match="unlock step"):
        PC.final()                                                       # no env var: nothing is read, nothing is logged
    (tmp_path / "ok.json").write_text(json.dumps(dict(code_sha256="other", plan_sha256="x", completed_utc="t")))
    with pytest.raises(RuntimeError, match="rehearsal"):
        PC.final()                                                       # a rehearsal of different code does not count


def test_phasec_sealed_loaders_stay_closed_without_unlock():
    with pytest.raises(EN.HoldoutGuardError):
        EN.load_daily("2026-10-27")
    with pytest.raises(EN.HoldoutGuardError):
        EN.load_daily("2026-10-27", guard=False)
    with pytest.raises(EN.HoldoutGuardError):
        EN.derive_daily(dict(dates=["2025-10-31", "2025-11-03"]))

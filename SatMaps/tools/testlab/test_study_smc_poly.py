"""Unit tests for tools/testlab/study_smc_poly.py (spec s8 + rulings). Synthetic panels only: conftest forbids real market-data loaders.

Spec s8.2 asks for the look-ahead check on 5 real events. That needs real bars, which this suite may not load, so the
check runs here on synthetic panels with the future overwritten, and the real-data run is left to the orchestrator."""
import datetime as dt
import json
from types import SimpleNamespace

import numpy as np
import pytest

from tools.testlab import study_smc_poly as S
from tools.testlab import grid as GRID
from tools.testlab import study_jlaw as JLAW  # noqa: F401  (import check: the reused loaders exist)
import regime as RGM
import snipe_ledger as LEDGER


# ================================================================ helpers
def _sym(n=30, base=100.0):
    """Flat bars: open=close=base, high=base+1, low=base-1, volume 1000. Flat bars carry no fractals and ATR 2."""
    o = np.full(n, base)
    return S.Sym(o, o + 1.0, o - 1.0, o.copy(), np.full(n, 1000.0), np.full(n, 40.0))


def _refresh(b):
    """Recompute fractal flags after a test edits highs/lows."""
    b.sh, b.sl = S.fractals(b.h, b.l)
    return b


def _flat_basket(n=30, lows=None, highs=None):
    idx = np.full(n, 100.0)
    for k, v in (lows or {}).items():
        idx[k] = v
    sl = S.fractals(idx, idx)[1]
    return SimpleNamespace(idx=idx, sl=sl, nat=np.full(n, 5))


def _synthetic_inputs(seed=3, N=40, T=200):
    rng = np.random.default_rng(seed)
    start = dt.date(2024, 10, 28)
    dates = [(start + dt.timedelta(days=i)).isoformat() for i in range(T)]
    syms = np.array([f"S{j:02d}" for j in range(N)], dtype=object)
    ret = rng.normal(0.0, 0.012, size=(T, N))
    close = 100.0 * np.exp(np.cumsum(ret, axis=0))
    spread = np.abs(rng.normal(0.0, 0.015, size=(T, N))) * close
    high = close + spread
    low = close - spread
    opens = close * np.exp(rng.normal(0.0, 0.004, size=(T, N)))
    turn = np.full((T, N), 3000.0)            # Rs 30 Cr median turnover: liquid, 10to50cr tier
    volume = rng.uniform(800, 1500, size=(T, N))
    dp = rng.uniform(20, 60, size=(T, N))
    p = RGM.Panel(dates, syms, close, high, np.minimum(low, close), turn, np.ones(N, dtype=bool))
    peers = {}
    for j in range(N):
        g = j // 5
        peers[f"S{j:02d}"] = [f"S{k:02d}" for k in range(g * 5, g * 5 + 5) if k != j]
    return p, opens, volume, dp, peers


def _garble_after(p, opens, volume, dp, t, rng):
    """Overwrite every bar after row t, for every symbol, with garbage."""
    def g(a):
        b = a.copy()
        b[t + 1:] = rng.uniform(0.5, 1500.0, size=b[t + 1:].shape)
        return b
    close, high, low, turn = g(p.close), g(p.high), g(p.low), g(p.turn)
    high = np.maximum(high, close)
    low = np.minimum(low, close)
    p2 = RGM.Panel(p.dates, p.syms, close, high, low, turn, p.notetf)
    return p2, g(opens), g(volume), g(dp)


def _bars(rows):
    """rows: list of (open, high, low, close) for days 1..k, padded to 10 days with a flat, inert day."""
    rows = list(rows) + [(100.5, 101.0, 100.5, 100.8)] * (10 - len(rows))
    a = np.array(rows, dtype="float64")
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3]


def _net(legs, entry, risk, liq=None):
    """Independent hand formula for the ledger's tranche accounting: entry cost once, sell cost per leg, gross in R."""
    cb, cs = LEDGER.tier_costs(liq)
    gross = sum(w * (p - entry) / risk for w, p in legs)
    cost = cb * entry / risk + sum(cs * p * w / risk for w, p in legs)
    return gross - cost


# ================================================================ group 1: detectors, positive and one negative per condition
def test_f1_fires_and_each_condition_is_needed():
    b = _sym()
    b.l[0:20] = 99.0
    b.l[5] = 94.0                 # ref = 94, held by bar 5 (age 15 >= 4)
    b.atr[:] = 6.0
    b.l[20], b.c[20], b.h[20] = 93.0, 95.0, 100.5
    ev = S.detect_f1(b, 20)
    assert ev is not None
    assert ev["entry"] == pytest.approx(100.55) and ev["stop"] == pytest.approx(92.95)
    assert ev["entry_mode"] == "buy_stop" and ev["valid_sessions"] == 1
    assert ev["tp1"] == pytest.approx(101.0) and ev["tp2"] is None

    neg = _sym(); neg.atr[:] = 6.0
    neg.l[0:20] = 99.0; neg.l[17] = 94.0; neg.l[20], neg.c[20], neg.h[20] = 93.0, 95.0, 100.5
    assert S.detect_f1(neg, 20) is None        # age: ref bar is 3 sessions old

    neg = _sym(); neg.atr[:] = 6.0
    neg.l[0:20] = 99.0; neg.l[5] = 94.0; neg.l[20], neg.c[20], neg.h[20] = 94.5, 95.0, 100.5
    assert S.detect_f1(neg, 20) is None        # no sweep

    neg = _sym(); neg.atr[:] = 6.0
    neg.l[0:20] = 99.0; neg.l[5] = 94.0; neg.l[20], neg.c[20], neg.h[20] = 93.0, 93.5, 100.5
    assert S.detect_f1(neg, 20) is None        # no reclaim

    neg = _sym(); neg.atr[:] = 3.0             # risk 7.6 > 1.5 * 3
    neg.l[0:20] = 99.0; neg.l[5] = 94.0; neg.l[20], neg.c[20], neg.h[20] = 93.0, 95.0, 100.5
    assert S.detect_f1(neg, 20) is None


def _f2_sym():
    b = _sym()
    b.atr[:] = 2.0                               # Wilder ATR is NaN before index 13: fix it for the signal bar
    return b


def test_f2_fires_and_each_condition_is_needed():
    b = _f2_sym()
    b.l[10] = 102.5                              # gap over high[8]=101 is 1.5 >= 0.5 ATR(2)
    b.o[9], b.c[9], b.h[9], b.l[9] = 100.0, 105.0, 106.0, 99.5   # bullish: body 5 >= 0.6*6.5, range 6.5 >= 1.2*2
    b.h[10] = 104.0
    ev = S.detect_f2(b, 10)
    assert ev is not None
    assert ev["entry"] == pytest.approx(101.75) and ev["stop"] == pytest.approx(100.95)
    assert ev["entry_mode"] == "zone_limit" and ev["valid_sessions"] == 10
    assert ev["tp1"] == pytest.approx(104.0)

    bear = _f2_sym()                              # Q-F2: a bearish displacement bar does not qualify
    bear.l[10] = 102.5
    bear.o[9], bear.c[9], bear.h[9], bear.l[9] = 105.0, 100.0, 106.0, 99.5
    bear.h[10] = 104.0
    assert S.detect_f2(bear, 10) is None

    neg = _f2_sym(); neg.l[10] = 101.5           # gap 0.5 < 1.0
    neg.o[9], neg.c[9], neg.h[9], neg.l[9] = 100.0, 105.0, 106.0, 99.5
    assert S.detect_f2(neg, 10) is None

    neg = _f2_sym(); neg.l[10] = 102.5           # body 1.5 of range 6.5 is below 60%
    neg.o[9], neg.c[9], neg.h[9], neg.l[9] = 100.0, 101.5, 106.0, 99.5
    assert S.detect_f2(neg, 10) is None

    neg = _f2_sym(); neg.l[10] = 102.5           # range 2.2 < 1.2 ATR (2.4)
    neg.o[9], neg.c[9], neg.h[9], neg.l[9] = 100.0, 101.5, 101.7, 99.5
    assert S.detect_f2(neg, 10) is None


def test_f5_fires_and_each_condition_is_needed():
    b = _sym()
    b.h[25], b.l[25], b.c[25], b.v[25] = 110.0, 100.0, 109.5, 1600.0
    ev = S.detect_f5(b, 25)
    assert ev is not None
    assert ev["entry"] == pytest.approx(110.05) and ev["stop"] == pytest.approx(99.95)
    assert ev["tp1"] == pytest.approx(120.15) and ev["tp2"] is None

    neg = _sym(); neg.h[25], neg.l[25], neg.c[25], neg.v[25] = 110.0, 100.0, 105.0, 1600.0   # DCR 0.5
    assert S.detect_f5(neg, 25) is None
    neg = _sym(); neg.h[25], neg.l[25], neg.c[25], neg.v[25] = 102.9, 100.0, 102.8, 1600.0  # range 2.9 < 1.5 ATR
    assert S.detect_f5(neg, 25) is None
    neg = _sym(); neg.h[25], neg.l[25], neg.c[25], neg.v[25] = 110.0, 100.0, 109.5, 1400.0  # volume 1.4x
    assert S.detect_f5(neg, 25) is None


# ---- F3 UNICORN: sweep ts=20 (ref 94 held by bar 5), swing high 103 at bar 10, up-close breaker at bar 8 (body 101.5-102.0),
#      bullish FVG with third candle 22 (zone 101.0-102.5), first MSS close above 103 at bar 24.
def _f3_sym(mss_close=104.0, mss_bar=24):
    b = _sym()
    b.h[8] = 102.5
    b.h[10] = 103.0                                   # swing high H (k=10 < ts)
    b.o[8], b.c[8] = 101.5, 102.0                     # breaker: last up-close at or before bar 10
    b.l[5] = 94.0
    b.l[20], b.c[20] = 93.0, 95.0                     # sweep at ts=20
    b.o[21], b.c[21], b.h[21], b.l[21] = 100.0, 102.8, 103.0, 99.5   # bullish displacement for the FVG at 22
    b.l[22] = 102.5                                   # gap over h[20]=101 is 1.5 >= 0.5 ATR(2)
    b.c[mss_bar] = mss_close
    b.atr[:] = 2.0
    return _refresh(b)


def test_f3_fires_at_first_mss_close_with_recent_sweep_and_overlapping_fvg():
    b = _f3_sym()
    ev = S.detect_f3(b, 24)
    assert ev is not None
    assert ev["ts"] == 20 and ev["fvg_u"] == 22 and ev["swing_high"] == pytest.approx(103.0)
    assert ev["entry"] == pytest.approx(102.0) and ev["stop"] == pytest.approx(92.95)
    assert ev["entry_mode"] == "zone_limit" and ev["valid_sessions"] == 10
    assert ev["tp1"] == pytest.approx(103.0) and ev["tp2"] is None


def test_f3_fires_only_at_the_first_mss_close():
    b = _f3_sym(mss_close=104.0, mss_bar=23)         # first close above H is bar 23
    assert S.detect_f3(b, 23) is not None
    assert S.detect_f3(b, 24) is None                # bar 24 is not the first MSS close


def test_f3_negatives_one_per_condition():
    b = _f3_sym(); b.l[20] = 99.0                    # no sweep
    assert S.detect_f3(b, 24) is None

    b = _f3_sym(); b.h[10] = 101.0; _refresh(b)      # no confirmed swing high before ts
    assert S.detect_f3(b, 24) is None

    b = _f3_sym(); b.o[8], b.c[8] = 101.5, 101.0     # no up-close candle at or before the swing bar
    assert S.detect_f3(b, 24) is None

    b = _f3_sym(); b.o[8], b.c[8] = 100.5, 100.8     # breaker body does not overlap the FVG zone 101.0-102.5
    assert S.detect_f3(b, 24) is None

    b = _f3_sym(); b.l[22] = 101.5                   # gap 0.5 < 1.0 ATR
    assert S.detect_f3(b, 24) is None

    b = _f3_sym(mss_close=102.5)                     # no close above H
    assert S.detect_f3(b, 24) is None


# ---- F4 ORDER_BLOCK_RETEST (Q-F4): down-close bar 19, impulse bar 20 closes 105 > 101.5 + 1.5*2 = 104.5 and > swing high 103.
def _f4_sym():
    b = _sym()
    b.h[10] = 103.0
    b.atr[:] = 2.0
    b.o[19], b.c[19], b.h[19], b.l[19] = 101.0, 100.0, 101.5, 99.5
    b.o[20], b.c[20], b.h[20], b.l[20] = 100.2, 105.0, 105.5, 100.0
    return _refresh(b)


def test_f4_fires_on_first_qualifying_impulse_bar():
    b = _f4_sym()
    ev = S.detect_f4(b, 20)
    assert ev is not None
    assert ev["k"] == 19
    assert ev["entry"] == pytest.approx(100.5) and ev["stop"] == pytest.approx(99.45)
    assert ev["entry_mode"] == "zone_limit" and ev["valid_sessions"] == 10
    assert ev["tp1"] == pytest.approx(105.5) and ev["tp2"] is None


def test_f4_one_event_per_k_at_the_first_qualifying_bar():
    b = _f4_sym()
    b.o[21], b.c[21], b.h[21], b.l[21] = 105.0, 106.0, 106.5, 104.9   # bar 21 would also qualify
    assert S.detect_f4(b, 20) is not None
    assert S.detect_f4(b, 21) is None                                   # bar 20 already fired for k=19


def test_f4_negatives_one_per_condition():
    b = _f4_sym(); b.o[20] = 105.5                    # impulse bar is not up-close
    assert S.detect_f4(b, 20) is None

    b = _f4_sym(); b.c[20] = 104.0; b.h[20] = 104.5   # close below high[k] + 1.5 ATR
    assert S.detect_f4(b, 20) is None

    b = _f4_sym(); b.h[10] = 110.0; _refresh(b)      # close below the last confirmed swing high
    assert S.detect_f4(b, 20) is None

    b = _f4_sym(); b.o[19], b.c[19] = 99.5, 100.5     # bar k is not a down-close
    assert S.detect_f4(b, 20) is None


# ---- F5 and F6 etc.
# F6 (Q-F6): stock swing lows 95 (bar 12) then 96 (bar 20) = higher low; basket index lows 90 (bar 12) then 85 (bar 20) = lower low.
def _f6_sym(l12=95.0, l20=96.0, c25=100.0):
    b = _sym()
    b.l[12], b.l[20] = l12, l20
    b.c[25] = c25
    b.atr[:] = 2.0
    return _refresh(b)


def test_f6_fires_on_higher_stock_low_against_lower_basket_low():
    b = _f6_sym()
    bask = _flat_basket(lows={12: 90.0, 20: 85.0})
    ev = S.detect_f6(b, 25, bask)
    assert ev is not None
    assert ev["entry"] == pytest.approx(101.05) and ev["stop"] == pytest.approx(95.95)
    assert ev["entry_mode"] == "buy_stop" and ev["valid_sessions"] == 1
    assert ev["tp1"] == pytest.approx(101.05 + 5.1) and ev["tp2"] is None


def test_f6_negatives_one_per_condition():
    ok_bask = _flat_basket(lows={12: 90.0, 20: 85.0})
    assert S.detect_f6(_f6_sym(l20=94.0), 25, ok_bask) is None                 # stock lower low, not higher
    assert S.detect_f6(_f6_sym(), 25, _flat_basket(lows={12: 90.0, 20: 95.0})) is None   # basket not a lower low
    assert S.detect_f6(_f6_sym(c25=95.5), 25, ok_bask) is None                  # close below stock's latest swing low
    b = _f6_sym(); b.l[12] = 99.0; b.l[8] = 95.0; _refresh(b)                 # earlier low at bar 8 is outside t-15..t
    assert S.detect_f6(b, 25, ok_bask) is None
    thin = _flat_basket(lows={12: 90.0, 20: 85.0}); thin.nat[25] = 3
    assert S.detect_f6(_f6_sym(), 25, thin) is None                             # fewer than 4 peers with data


def test_basket_index_is_chained_equal_weight_and_leaves_a_missing_peer_out():
    close = np.array([[100.0, 100.0], [110.0, np.nan], [121.0, 99.0]])
    idx = S.basket_index(close, np.array([0]))           # col 0 only: +10% then +10%
    assert idx == pytest.approx([100.0, 110.0, 121.0])
    close2 = np.array([[100.0, 100.0], [110.0, 100.0], [121.0, 99.0]])
    idx2 = S.basket_index(close2, np.array([0, 1]))       # day1 mean(+10%, 0%) = +5%; day2 mean(+10%, -1%) = +4.5%
    assert idx2 == pytest.approx([100.0, 105.0, 105.0 * 1.045])
    close3 = np.array([[100.0, 100.0], [110.0, np.nan], [121.0, 99.0]])
    assert S.basket_index(close3, np.array([0, 1]))[1:] == pytest.approx([110.0, 121.0])   # the missing peer is left out of day 1 and 2


def test_fractal_confirmation_uses_only_bars_up_to_k_plus_two():
    h = np.array([100, 101, 103, 101, 100, 99, 98], dtype="float64")
    sh, _ = S.fractals(h, h - 1)
    assert sh[2] and not sh[1]
    h2 = h.copy(); h2[5] = 200.0            # bar 5 is after k+2=4: cannot change the fractal at k=2
    sh2, _ = S.fractals(h2, h2 - 1)
    assert sh2[2] == sh[2] and sh2[2]
    h3 = h.copy(); h3[4] = 200.0            # bar 4 = k+2 is part of the fractal: it must break it
    assert not S.fractals(h3, h3 - 1)[0][2]


def test_blocked_dict_is_empty_after_rulings_and_all_six_are_implemented():
    assert S.BLOCKED == {}
    assert set(S.IMPLEMENTED) == {S.FAM_F1, S.FAM_F2, S.FAM_F3, S.FAM_F4, S.FAM_F5, S.FAM_F6}
    assert set(S.DETECTORS) == set(S.IMPLEMENTED)


# ================================================================ group 2: no look-ahead (synthetic, future overwritten)
def _garble_sym(b, t, rng):
    """Replace rows after t with garbage. OHLC consistency is enforced on the garbage rows only; rows <= t stay as built."""
    def g(a):
        out = a.copy()
        out[t + 1:] = rng.uniform(0.5, 1500.0, size=out[t + 1:].shape)
        return out
    o, h, l, c = g(b.o), g(b.h), g(b.l), g(b.c)
    h[t + 1:] = np.maximum(h[t + 1:], c[t + 1:])
    l[t + 1:] = np.minimum(l[t + 1:], c[t + 1:])
    gs = S.Sym(o, h, l, c, g(b.v), g(b.dp))
    gs.atr[:] = b.atr                           # ATR at indices <= t is what the detector reads; carried over unchanged
    _refresh(gs)
    return gs


def test_no_look_ahead_random_panel_all_families_and_axes_unchanged_when_future_is_garbage():
    p, opens, volume, dp, peers = _synthetic_inputs()
    ctx = S.build_context(p, {}, None, opens, volume, dp, None, peers)
    events, _ = S.extract_events(ctx, since=S.WINDOW_START)
    assert events, "synthetic panel must produce events for the look-ahead check"
    rng = np.random.default_rng(7)
    picks = []
    for fam in S.IMPLEMENTED:
        cands = [e for e in events if e["family"] == fam]
        if cands:
            picks += [cands[i] for i in rng.choice(len(cands), size=min(2, len(cands)), replace=False)]
    checked_keys = ("entry", "stop", "tp1", "tp2", "regime", "chop_er15", "fno", "liquidity", "footprint_cls",
                    "quant_trend", "ddr20", "rsi2_band", "sector_state", "rank_tier", "deliv_spike")
    for ev in picks:
        t, j = ev["row"], ev["col"]
        p2, o2, v2, d2 = _garble_after(p, opens, volume, dp, t, rng)
        ctx2 = S.build_context(p2, {}, None, o2, v2, d2, None, peers)
        det = S.DETECTORS[ev["family"]](ctx2.bars[j], t, ctx2.basks[j])
        assert det is not None, ev["family"]
        S.annotate(ctx2, j, t, det)
        for k in checked_keys:
            assert det[k] == ev[k], (ev["family"], ev["symbol"], t, k)


@pytest.mark.parametrize("fam", [S.FAM_F2, S.FAM_F3, S.FAM_F4, S.FAM_F5, S.FAM_F6])
def test_no_look_ahead_planted_detectors_with_garbage_after_t(fam):
    rng = np.random.default_rng(9)
    if fam == S.FAM_F2:
        b = _f2_sym(); b.l[10] = 102.5; b.o[9], b.c[9], b.h[9], b.l[9] = 100.0, 105.0, 106.0, 99.5; b.h[10] = 104.0
        t, bask = 10, None
    elif fam == S.FAM_F3:
        b = _f3_sym(); t, bask = 24, None
    elif fam == S.FAM_F4:
        b = _f4_sym(); t, bask = 20, None
    elif fam == S.FAM_F5:
        b = _sym(); b.h[25], b.l[25], b.c[25], b.v[25] = 110.0, 100.0, 109.5, 1600.0; t, bask = 25, None
    else:
        b = _f6_sym(); t = 25; bask = _flat_basket(lows={12: 90.0, 20: 85.0})
    base = S.DETECTORS[fam](b, t, bask)
    assert base is not None
    g = _garble_sym(b, t, rng)
    gbask = None
    if bask is not None:
        idx = bask.idx.copy()
        idx[t + 1:] = rng.uniform(0.5, 1500.0, size=idx[t + 1:].shape)
        gbask = SimpleNamespace(idx=idx, sl=S.fractals(idx, idx)[1], nat=bask.nat)
    out = S.DETECTORS[fam](g, t, gbask)
    assert out is not None
    for k in ("entry", "stop", "tp1", "tp2"):
        assert out[k] == base[k], (fam, k)


# ================================================================ group 3: zone_limit fill scan and void paths
def test_zone_limit_fills_on_first_trade_through_day_and_fills_at_min_entry_open():
    b = _sym(n=12)
    b.o[:] = 101.0; b.h[:] = 102.0; b.l[:] = 100.5; b.c[:] = 101.0
    b.l[2] = 99.9; b.h[2] = 100.5; b.o[2] = 100.2     # day 2: low 99.9 <= 100 - 0.05 -> trade through
    ev = dict(entry=100.0, stop=98.0, entry_mode="zone_limit", valid_sessions=3)
    st, k, px = S.fill_scan(ev, b, 0)                  # t=0: day 1 is index 1, day 2 is index 2
    assert (st, k) == ("filled", 2) and px == pytest.approx(100.0)
    b.o[2] = 99.5                                      # gap-open below entry fills at the open
    assert S.fill_scan(ev, b, 0)[2] == pytest.approx(99.5)


def test_zone_limit_voids_not_filled_after_valid_sessions_and_pending_when_bars_run_out():
    b = _sym(n=12)
    b.o[:] = 101.0; b.h[:] = 102.0; b.l[:] = 100.5; b.c[:] = 101.0
    ev = dict(entry=100.0, stop=98.0, entry_mode="zone_limit", valid_sessions=3)
    assert S.fill_scan(ev, b, 0) == ("not_filled", None, None)
    short = S.Sym(b.o[:3], b.h[:3], b.l[:3], b.c[:3], b.v[:3], b.dp[:3])
    assert S.fill_scan(ev, short, 0)[0] == "pending"


def test_zone_limit_invalidated_only_when_a_locked_day_closes_below_stop():
    b = _sym(n=8)
    b.o[:] = 97.0; b.h[:] = 97.0; b.l[:] = 97.0; b.c[:] = 97.0     # locked: high == low, no trade-through fill
    ev = dict(entry=100.0, stop=98.0, entry_mode="zone_limit", valid_sessions=3)
    assert S.fill_scan(ev, b, 0) == ("invalidated", 1, None)


def test_gap_through_stop_on_fill_day_is_booked_at_the_open():
    o, h, l, c = _bars([(97.0, 97.5, 96.5, 97.2)])
    res = S.tp1_be_exit(100.0, 2.0, 98.0, 102.0, None, o, h, l, c)
    assert res["tranches"][0]["exit"] == "stop" and res["tranches"][0]["price"] == pytest.approx(97.0)
    assert res["netR"] == pytest.approx(_net([(1.0, 97.0)], 100.0, 2.0), abs=1e-4)


# ================================================================ group 4: tp1_be hand-computed net R
def test_tp1_be_stop_before_tp1_exits_all_at_stop():
    o, h, l, c = _bars([(99.0, 99.5, 97.9, 98.5)])
    res = S.tp1_be_exit(100.0, 2.0, 98.0, 102.0, 104.0, o, h, l, c)
    assert res["netR"] == pytest.approx(-1.1235, abs=1e-4)      # gross -1.0, cost 0.05 + 0.0735
    assert res["netR"] == pytest.approx(_net([(1.0, 98.0)], 100.0, 2.0), abs=1e-4)


def test_tp1_then_breakeven_exit():
    o, h, l, c = _bars([(100.5, 102.5, 100.5, 102.0), (100.2, 100.8, 99.5, 100.1)])
    res = S.tp1_be_exit(100.0, 2.0, 98.0, 102.0, 104.0, o, h, l, c)
    assert [t["exit"] for t in res["tranches"]] == ["tp1", "be"]
    assert res["netR"] == pytest.approx(0.3742, abs=1e-3)
    assert res["netR"] == pytest.approx(_net([(0.5, 102.0), (0.5, 100.0)], 100.0, 2.0), abs=1e-4)


def test_tp1_then_tp2_exit():
    o, h, l, c = _bars([(100.5, 102.5, 100.5, 102.0), (101.0, 104.5, 100.8, 104.0)])
    res = S.tp1_be_exit(100.0, 2.0, 98.0, 102.0, 104.0, o, h, l, c)
    assert [t["exit"] for t in res["tranches"]] == ["tp1", "tp2"]
    assert res["netR"] == pytest.approx(1.3728, abs=1e-3)
    assert res["netR"] == pytest.approx(_net([(0.5, 102.0), (0.5, 104.0)], 100.0, 2.0), abs=1e-4)


def test_tp1_then_time_exit_at_day_ten_close():
    rows = [(100.5, 102.5, 100.5, 102.0)] + [(100.5, 101.0, 100.5, 100.8)] * 8 + [(102.5, 103.2, 102.4, 103.0)]
    o, h, l, c = _bars(rows)
    res = S.tp1_be_exit(100.0, 2.0, 98.0, 102.0, 104.0, o, h, l, c)
    assert [t["exit"] for t in res["tranches"]] == ["tp1", "day10"] and res["day"] == 10
    assert res["netR"] == pytest.approx(1.1231, abs=1e-3)
    assert res["netR"] == pytest.approx(_net([(0.5, 102.0), (0.5, 103.0)], 100.0, 2.0), abs=1e-4)


def test_tp1_gap_up_fills_at_open_and_fallback_when_tp1_not_above_entry():
    o, h, l, c = _bars([(103.0, 103.5, 102.8, 103.2)])
    res = S.tp1_be_exit(100.0, 2.0, 98.0, 102.0, None, o, h, l, c)
    assert res["tranches"][0]["price"] == pytest.approx(103.0)
    o, h, l, c = _bars([(100.5, 102.5, 100.5, 102.0)])
    res = S.tp1_be_exit(100.0, 2.0, 98.0, 99.0, None, o, h, l, c)   # tp1 <= entry -> entry + 1R = 102
    assert res["tranches"][0]["exit"] == "tp1" and res["tranches"][0]["price"] == pytest.approx(102.0)


# ================================================================ group 5: paired baseline twin
def test_twin_is_deterministic_same_tier_never_self_and_respects_exclusion():
    p, opens, volume, dp, peers = _synthetic_inputs(seed=11)
    ctx = S.build_context(p, {}, None, opens, volume, dp, None, peers)
    events, _ = S.extract_events(ctx, since=S.WINDOW_START)
    assert events
    ev = events[0]
    t = ev["row"]
    first = S._twin(ctx, ev, set(), "hold5", ev["entry_mode"], ev["valid_sessions"])
    again = S._twin(ctx, ev, set(), "hold5", ev["entry_mode"], ev["valid_sessions"])
    assert first == again
    base, tries, tsym = first
    assert tsym is not None
    assert tsym != ev["symbol"]
    k = ctx.syms.index(tsym)
    assert ctx.tier(t, k) == ev["liquidity"]
    assert S._twin(ctx, ev, {tsym}, "hold5", ev["entry_mode"], ev["valid_sessions"])[2] != tsym
    everyone_else = set(ctx.syms) - {ev["symbol"]}
    assert S._twin(ctx, ev, everyone_else, "hold5", ev["entry_mode"], ev["valid_sessions"])[2] is None


# ================================================================ group 6: sector_state on a toy universe
def test_sector_state_puts_rising_group_in_top_tercile_and_falling_in_bottom():
    T, N = 70, 10
    close = np.ones((T, N))
    for j in range(5):
        close[:, j] = 100.0 * (1.01 ** np.arange(T))        # group A: rising
    for j in range(5, 10):
        close[:, j] = 100.0 * (0.99 ** np.arange(T))        # group B: falling
    peers = {j: np.array([k for k in (range(0, 5) if j < 5 else range(5, 10)) if k != j], dtype=int) for j in range(N)}
    st = S.SectorState(close, np.ones(T), peers)            # flat market: market 20-session return 0
    out = st.at(60)
    assert all(out[j] == "leading" for j in range(5))
    assert all(out[j] == "lagging" for j in range(5, 10))


def test_sector_state_is_na_with_fewer_than_four_peers():
    T, N = 70, 3
    close = np.ones((T, N)) * 100.0
    peers = {0: np.array([1, 2]), 1: np.array([0, 2]), 2: np.array([0, 1])}
    assert all(v == "na" for v in S.SectorState(close, np.ones(T), peers).at(60))


# ================================================================ group 7: dry run never resolves trades
def test_dry_run_path_never_calls_resolve_trade(monkeypatch, tmp_path):
    p, opens, volume, dp, peers = _synthetic_inputs(seed=5)

    def boom(*a, **k):
        raise AssertionError("dry run must not call LEDGER.resolve_trade")

    monkeypatch.setattr(LEDGER, "resolve_trade", boom)
    monkeypatch.setattr(S, "_load_panel_inputs", lambda end: (p, {}, None, None, peers, opens, volume, dp))
    monkeypatch.setattr(S, "STUDY_DIR", tmp_path)
    monkeypatch.setattr(S, "DRYRUN_PATH", tmp_path / "dryrun.json")
    doc = S.dry_run(upto=p.dates[-1])
    assert doc["outcome_free"] is True
    assert doc["blocked"] == {}
    assert set(doc["implemented"]) == set(S.IMPLEMENTED)
    assert (tmp_path / "dryrun.json").exists()


# ================================================================ final run: unpaired rows never reach the grid; summary is plain JSON
def test_final_run_excludes_unpaired_rows_from_grid_and_writes_summary(monkeypatch, tmp_path):
    p, opens, volume, dp, peers = _synthetic_inputs(seed=5)
    end = p.dates[-1]
    cells = [[["family", S.FAM_F1], ["regime", "NORMAL"]]]
    dry = tmp_path / "dryrun.json"
    dry.write_text(json.dumps({"window": {"end": end}, "cells": cells}), encoding="utf-8")
    reg = tmp_path / "smc_poly_prereg.json"
    reg.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(S, "DRYRUN_PATH", dry)
    monkeypatch.setattr(S, "REGISTRATION_PATH", reg)
    monkeypatch.setattr(S, "STUDY_DIR", tmp_path)
    monkeypatch.setattr(S, "EDGE_MAP_PATH", tmp_path / "edge_map.json")
    monkeypatch.setattr(S, "REPORT_PATH", tmp_path / "REPORT.md")
    monkeypatch.setattr(S, "_load_panel_inputs", lambda e: (p, {}, None, None, peers, opens, volume, dp))

    orig_twin = S._twin
    calls = {"n": 0}

    def twin_first_unpaired(*a, **k):
        calls["n"] += 1
        if calls["n"] == 1:
            return None, 20, None                     # the first scored event loses its twin
        return orig_twin(*a, **k)

    monkeypatch.setattr(S, "_twin", twin_first_unpaired)
    captured = []

    def fake_run_grid(rows, axes, config, *, prereg_path, final):
        captured.append(list(rows))
        return dict(rows=[])

    monkeypatch.setattr(GRID, "run_grid", fake_run_grid)
    out = S.final_run()
    primary_input = captured[0]
    assert primary_input, "primary grid input must not be empty for this check"
    assert all(r["baseline_r"] is not None for rows in captured for r in rows)
    assert out["missing_twins"] >= 1
    scored_total = sum(f["scored_n"] for f in out["summary"]["families"].values())
    assert len(primary_input) == scored_total - out["missing_twins"]
    saved = json.loads((tmp_path / "edge_map.json").read_text(encoding="utf-8"))
    assert sum(saved["missing_twins_by_family"].values()) >= 1
    s = saved["summary"]
    for key in ("families", "heat", "monthly", "delivery_coverage", "missing_twins_by_family", "void_counts"):
        assert key in s
    fam = s["families"][S.FAM_F1]
    assert fam["scored_n"] - fam["missing_twins"] == fam["paired_n"]
    assert set(fam["fill_status"]) == {"filled", "not_filled", "invalidated", "pending"}
    assert set(s["heat"][S.FAM_F1]["sector_state_x_chop_er15"]) >= {"rows", "cols", "mean_net_r", "n"}
    assert "# SMC" in (tmp_path / "REPORT.md").read_text(encoding="utf-8")


# ================================================================ cells, registration plumbing
def test_declare_cells_gates_at_min_n_and_skips_untested_levels():
    base = dict(family=S.FAM_F1, regime="STRIKE", chop_er15="CHOP", sector_state="neutral", liquidity="ge50cr",
                footprint_cls="QUIET", confluence="ge3", quant_trend="other", ddr20="weak", rsi2_band="normal",
                rank_tier="clean_top_tier", fno="cash", deliv_spike="na", fresh=True)
    events = [dict(base) for _ in range(35)] + [dict(base, family=S.FAM_F2, regime="NORMAL") for _ in range(12)]
    cells, two, three = S.declare_cells(events)
    assert (("family", S.FAM_F1), ("regime", "STRIKE")) in cells
    assert (("family", S.FAM_F2), ("regime", "NORMAL")) not in cells      # N=12 < 30
    assert not any(("deliv_spike", "na") in c for c in cells)              # na is never a cell
    assert all(len(c) in (2, 3) for c in cells)


def test_axes_are_module_level_and_registration_builds():
    cfg = S.build_config("2026-10-30", [(("family", S.FAM_F1), ("regime", "STRIKE"))], boots=100)
    rec = GRID.registration_record(S.AXES, cfg)
    assert "hash" in rec and rec["pass_bars"]["min_n"] == 100 and rec["pass_bars"]["thin_n"] == S.MIN_N
    assert set(S.AXES) >= {"family", "sector_state", "deliv_spike"}

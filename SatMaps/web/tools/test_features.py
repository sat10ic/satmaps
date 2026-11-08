"""features.py tests: synthetic panels with hand-computed values for every feature, and a no-lookahead test.

Run: python -m pytest web/tools/test_features.py -q   (from SatMaps)"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import features as FT
from features import Hist
from adr import adr20_pct


def mk(rows, ret=None, adr=2.0):
    """rows: (o, h, l, c, v). ret defaults to the close-to-close percent (None for the first bar). adr: constant ADR% or a callable j -> ADR%."""
    o, h, l, c, v = ([r[k] for r in rows] for k in range(5))
    if ret is None:
        ret = [None] + [(c[j] / c[j - 1] - 1.0) * 100.0 for j in range(1, len(c))]
    ad = adr if callable(adr) else (lambda j: adr)
    return Hist(o, h, l, c, v, ret, adr=ad)


def bar(l, h, c, o=None, v=100.0):
    return (o if o is not None else c, h, l, c, v)


# ---------------------------------------------------------------- 1 DDR20
def test_ddr20_hand_values():
    mkt = [None, 0.1, -1.0, 0.2, -0.6, -0.7, 0.3, -2.0, -0.8, 0.5]
    ret = [None, 0.4, 0.5, 0.1, -0.1, 0.3, 0.0, -1.0, 0.2, 0.9]
    cl = {2: 16, 4: 12, 5: 18, 7: 14, 8: 20}          # range 10..20, so DCR = (c-10)/10
    rows = [bar(10, 20, cl.get(j, 15)) for j in range(10)]
    H = mk(rows, ret=ret)
    ex, dcr, n = FT.ddr20(H, 9, mkt)                  # down days 2,4,5,7,8: excess 1.5,0.5,1.0,1.0,1.0 ; DCR .6,.2,.8,.4,1.0
    assert n == 5 and math.isclose(ex, 1.0) and math.isclose(dcr, 0.6)
    ex3, dcr3, n3 = FT.ddr20(H, 9, mkt, n=3, min_days=3)   # the 3 most recent: days 8,7,5 -> excess 1,1,1 ; DCR 1.0,.4,.8
    assert n3 == 3 and math.isclose(ex3, 1.0) and math.isclose(dcr3, (1.0 + 0.4 + 0.8) / 3)
    assert FT.ddr20(H, 9, mkt, min_days=6) == (None, None, 5)       # too few down days -> None, never 0
    flat = [None] * 10
    assert FT.ddr20(H, 9, flat)[:2] == (None, None)                 # market return unknown -> None
    assert FT.ddr20(H, 9, [0.0] * 10)[2] == 0                       # no down market day -> None values, count 0


def test_ddr20_threshold_is_strict():
    H = mk([bar(10, 20, 15)] * 8, ret=[None] + [1.0] * 7)
    assert FT.ddr20(H, 7, [-0.5] * 8, min_days=1)[2] == 0           # exactly -0.5 is not "below -0.5"


# ---------------------------------------------------------------- 2 wick noise
def test_wick_noise_and_pullback_only():
    # range 10, body 3 -> (10-3)/10 = 0.7 on every bar: boundary, pullbackOnly True
    H = mk([(110, 110, 100, 107, 100)] * 21)                                   # o=10 c=7 body 3
    assert math.isclose(FT.wick_noise(H, 20), 0.7)
    f = FT.stock_features(H, 20)
    assert f['wickNoise'] == 0.7 and f['pullbackOnly'] is True
    # 10 bars of ratio 0.7 and 10 of 0.9 (body 1): median = (0.7 + 0.9) / 2 = 0.8
    rows = [(110, 110, 100, 107, 100)] * 10 + [(110, 110, 100, 109, 100)] * 10 + [(110, 110, 100, 109, 100)]
    assert math.isclose(FT.wick_noise(mk(rows), 20), 0.9)             # last 20 of 21 bars: 9 x 0.7 + 11 x 0.9 -> median 0.9
    rows = [(110, 110, 100, 107, 100)] * 10 + [(110, 110, 100, 109, 100)] * 10
    assert math.isclose(FT.wick_noise(mk(rows), 19), 0.8)
    # body 5 -> 0.5 -> not pullback only
    f = FT.stock_features(mk([(110, 110, 100, 105, 100)] * 21), 20)
    assert f['wickNoise'] == 0.5 and f['pullbackOnly'] is False
    # too few usable bars (zero-range bars skipped) -> None
    rows = [(110, 110, 110, 110, 100)] * 10 + [(110, 110, 100, 107, 100)] * 11
    f = FT.stock_features(mk(rows), 20)
    assert f['wickNoise'] is None and f['pullbackOnly'] is None


# ---------------------------------------------------------------- 3 IBOR
def test_ibor_hand_values():
    rows = [bar(100, 110, 105), bar(106, 112, 109), bar(115, 120, 118), bar(116, 120, 119)]
    # t1 vs t0: overlap min(12,10)-max(6,0)=4, union 12-0=12 -> 1/3 ; t2 vs t1: min(20,12)-max(15,6)<0 -> 0 ; t3 vs t2: 20-16=4, union 20-15=5 -> 0.8
    H = mk(rows)
    assert math.isclose(FT.ibor(H, 3, n=3, min_valid=3), (1 / 3 + 0 + 0.8) / 3)
    assert FT.ibor(H, 3, n=3, min_valid=4) is None


def test_ibor_skips_scale_break():
    rows = [bar(100, 110, 105), bar(106, 112, 109), bar(115, 120, 118), bar(116, 120, 119)]
    H = mk(rows, ret=[None, 20.0, None, 5.0])                          # t2 flagged as a scale break: its pair is skipped
    assert math.isclose(FT.ibor(H, 3, n=3, min_valid=2), (1 / 3 + 0.8) / 2)


# ---------------------------------------------------------------- 4 step asymmetry
def test_step_asymmetry_hand_values():
    rets = [None, 2.0, -1.0, 1.0, -0.5, 3.0]
    H = mk([bar(9, 11, 10)] * 6, ret=rets, adr=2.0)
    ratio, up, dn, nu, nd = FT.step_asymmetry(H, 5, n=5)
    assert (nu, nd) == (3, 2)
    assert math.isclose(up, 1.0) and math.isclose(dn, 0.375)           # up mean 2.0/2 ; down mean 0.75/2
    assert math.isclose(ratio, 2.0 / 0.75)
    assert FT.step_asymmetry(mk([bar(9, 11, 10)] * 4, ret=[None, 1.0, 2.0, 3.0]), 3, n=3)[0] is None      # no down day -> None
    assert FT.step_asymmetry(mk([bar(9, 11, 10)] * 4, ret=[None, 1.0, -2.0, 3.0], adr=lambda j: None), 3, n=3)[0] is None   # no ADR -> None


# ---------------------------------------------------------------- 5 compression
def test_compression_hand_values():
    rows = [bar(8, 10, 9)] * 4 + [bar(9.5, 10.5, 10), bar(9.0, 11.0, 10), bar(9.5, 10.5, 10)]
    # last 3 bars: highs 10.5,11.0,10.5 -> max 11.0 ; lows 9.5,9.0,9.5 -> min 9.0 ; span 2.0 ; close 10 -> 20% ; ADR 10% -> 2.0
    H = mk(rows, adr=10.0)
    coil, nr4, nr7, inside = FT.compression(H, 6)
    assert math.isclose(coil, 2.0)
    assert nr4 is False and nr7 is False                                # today's range 1.0 ties bar 3 (1.0): strict narrowest fails
    assert inside is True                                               # high 10.5 < 11.0 and low 9.5 > 9.0 vs yesterday
    rows = [bar(100, 103, 101)] * 3 + [bar(100, 102, 101), bar(100, 102, 101), bar(100, 102, 101), bar(100.5, 101.5, 101)]
    H = mk(rows, adr=10.0)
    coil, nr4, nr7, inside = FT.compression(H, 6)
    assert nr4 is True and nr7 is True                                  # ranges ... 2,2,2,1: today strictly narrowest of 4 and of 7
    assert inside is True                                               # high 101.5 < 102, low 100.5 > 100
    rows = [bar(100, 103, 101)] * 6 + [bar(100, 102, 101)]
    nr = FT.compression(mk(rows, adr=10.0), 6)
    assert nr[1] is True and nr[2] is True
    rows = [bar(100, 101, 100.5)] + [bar(100, 103, 101)] * 5 + [bar(100, 102, 101)]       # NR4 true but a 1.0-range bar 6 sessions ago -> NR7 false
    nr = FT.compression(mk(rows, adr=10.0), 6)
    assert nr[1] is True and nr[2] is False
    short = FT.compression(mk([bar(100, 102, 101)] * 3, adr=10.0), 2)
    assert short[1] is None and short[2] is None                        # not enough bars -> None


# ---------------------------------------------------------------- 6 pullback VDU
def _vdu_panel(red_vols, base=100.0, n=60, peak=54, rets=None):
    """60 sessions: highs rise to a 20-day high at `peak`, then fall. Closes after the peak are +/- per rets. Volume `base` except the listed red days."""
    rows, ret = [], [None]
    for t in range(n):
        h = 100.0 + t if t <= peak else 100.0 + peak - 1 - (t - peak)
        rows.append((h - 1, h, h - 2, h - 1, base))
    ret = [None] * n
    for t in range(1, n): ret[t] = 0.5
    return rows, ret


def test_pullback_vdu_hand_values():
    rows, ret = _vdu_panel(None)
    vol = [100.0] * 60
    # pullback = sessions 55..59 (peak 54 is the last 20-day high). red = ret < 0 on 55 (40), 57 (60), 58 (50); 56 and 59 are up days with 70 / 80
    for t, r, v in ((55, -1.0, 40.0), (56, 1.0, 70.0), (57, -1.0, 60.0), (58, -1.0, 50.0), (59, 1.0, 80.0)):
        ret[t] = r; vol[t] = v
    rows = [(a, b, c, d, vol[k]) for k, (a, b, c, d, _) in enumerate(rows)]
    H = mk(rows, ret=ret)
    ratio, ok, nred, days = FT.pullback_vdu(H, 59)
    assert (nred, days) == (3, 5)
    assert math.isclose(ratio, 0.5) and ok is True                       # median(40,60,50)=50 ; 50-session median volume 100
    # raise the red-day volumes above 0.65: 70, 80, 90 -> 80/100
    for t, v in ((55, 70.0), (57, 80.0), (58, 90.0)): vol[t] = v
    rows = [(a, b, c, d, vol[k]) for k, (a, b, c, d, _) in enumerate(rows)]
    ratio, ok, _, _ = FT.pullback_vdu(mk(rows, ret=ret), 59)
    assert math.isclose(ratio, 0.8) and ok is False
    ratio, ok, _, _ = FT.pullback_vdu(mk(rows, ret=ret), 59, ok=0.8)      # boundary: <= passes
    assert ok is True


def test_pullback_vdu_none_without_red_days_and_cap():
    rows, ret = _vdu_panel(None)
    H = mk(rows, ret=ret)                                                # all up days after the peak
    assert FT.pullback_vdu(H, 59)[:2] == (None, None)
    assert FT.pullback_vdu(H, 54)[:2] == (None, None)                    # today IS the 20-day high: empty pullback
    # last 20-day high 25 sessions ago -> window capped at the latest 10 sessions (50..59); a red day on 45 must not count
    rows, ret = _vdu_panel(None, peak=34)
    vol = [100.0] * 60
    ret[45] = -1.0; vol[45] = 10.0
    ret[52] = -1.0; vol[52] = 30.0
    rows = [(a, b, c, d, vol[k]) for k, (a, b, c, d, _) in enumerate(rows)]
    ratio, ok, nred, days = FT.pullback_vdu(mk(rows, ret=ret), 59)
    assert (nred, days) == (1, 10) and math.isclose(ratio, 0.3)


# ---------------------------------------------------------------- 7 pocket pivot
def test_pocket_pivot_at():
    # sessions 0..10: reds on 2 (vol 100) and 5 (vol 80); today = 11
    ret = [None] + [0.0] * 11
    ret[2] = -1.0; ret[5] = -1.0
    vols = [50.0] * 12; vols[2] = 100.0; vols[5] = 80.0

    def hist(c_today, v_today, r_today):
        rr = [(10, 20, 10, 12, vols[t]) for t in range(11)] + [(10, 20, 10, c_today, v_today)]
        rt = list(ret); rt[11] = r_today
        return mk(rr, ret=rt)
    assert FT.pocket_pivot_at(hist(18, 150.0, 1.0), 11) is True          # DCR .8, vol 150 > 100
    assert FT.pocket_pivot_at(hist(18, 100.0, 1.0), 11) is False         # not strictly greater
    assert FT.pocket_pivot_at(hist(16, 150.0, 1.0), 11) is False         # DCR .6 < .65
    assert FT.pocket_pivot_at(hist(16.5, 150.0, 1.0), 11) is True        # DCR .65 on the boundary passes
    assert FT.pocket_pivot_at(hist(18, 150.0, -1.0), 11) is False        # a down day is never a pocket pivot
    nodown = mk([(10, 20, 10, 12, 50.0)] * 11 + [(10, 20, 10, 18, 150.0)], ret=[None] + [0.0] * 10 + [1.0])
    assert FT.pocket_pivot_at(nodown, 11) is None                         # nothing to beat -> None
    # the prior 10 sessions are 1..10: a red day on session 0 is out of range
    vols2 = [50.0] * 12
    ret2 = [None] + [0.0] * 11; ret2[0] = -1.0; vols2[0] = 1e9
    h2 = mk([(10, 20, 10, 12, vols2[t]) for t in range(11)] + [(10, 20, 10, 18, 150.0)], ret=[-1.0] + [0.0] * 10 + [1.0])
    assert FT.pocket_pivot_at(h2, 11) is None


def test_pocket_pivot_count():
    # 40 sessions alternating red (even index, vol 100) / green (odd, vol 150, DCR .8): every green in the window is a pivot
    rows, ret = [], [None]
    for t in range(40):
        if t % 2 == 0: rows.append((10, 20, 10, 12, 100.0))
        else: rows.append((10, 20, 10, 18, 150.0))
        if t: ret.append(-1.0 if t % 2 == 0 else 1.0)
    H = mk(rows, ret=ret)
    assert FT.pocket_pivot_count(H, 39) == 10                              # greens 21..39 = 10 of the last 20 (t=20..39)
    assert FT.pocket_pivot_count(mk([(10, 20, 10, 18, 100.0)] * 5, ret=[None, 1.0, 1.0, 1.0, 1.0]), 4, n=4) is None     # up days, no down day to beat anywhere


# ---------------------------------------------------------------- 8 burst days
def _ramp(start, steps, per):
    return [start + per * (k + 1) for k in range(steps)]


def _burst_series():
    c = [100.0] * 40
    c += _ramp(100.0, 6, 2.0)            # idx 40-45  run 1: 102..112 (6 sessions), ends on a 20-session closing high
    c += [100.0] * 15                    # idx 46-60  crash to 100 and flat: the EMA decays back onto price
    c += _ramp(100.0, 3, 3.0)            # idx 61-63  run 2: 103, 106, 109 (3 sessions), ends BELOW the 112 still inside its 20-session window
    c += [90.0] * 40                     # idx 64-103 drop and a long flat
    c += _ramp(90.0, 4, 3.0)             # idx 104-107 run 3: 93..102 (4 sessions), ends on a 20-session closing high
    c += [80.0] * 3                      # drop
    return c


def test_burst_days_hand_values():
    c = _burst_series()
    rows = [(x, x + 0.5, x - 0.5, x, 100.0) for x in c]
    H = mk(rows)
    n = len(c) - 1
    # verify the intended structure with an independent brute-force EMA walk
    k = 2 / 11
    e, em = c[0], [c[0]]
    for x in c[1:]:
        e = e + k * (x - e); em.append(e)
    cond = [t >= 10 and c[t] > em[t] and em[t] > em[t - 1] for t in range(len(c))]
    runs, t = [], 0
    while t < len(c):
        if cond[t]:
            s = t
            while t < len(c) and cond[t]: t += 1
            runs.append((s, t - 1))
        else:
            t += 1
    assert [e_ - s + 1 for s, e_ in runs] == [6, 3, 4]                     # the hand-designed runs are the only runs
    med, nruns = FT.burst_days(H, n, min_runs=2)
    assert nruns == 2 and med == 5.0                                       # the 3-session run does not end on a 20-day high; median(6, 4) = 5
    assert FT.burst_days(H, n)[0] is None                                  # default needs 3 impulses -> None
    # a run still open at session i is excluded: cut the series inside the 4-session run (idx 104, 105 of 104..107)
    Ho = mk([(x, x + 0.5, x - 0.5, x, 100.0) for x in c[:106]])
    assert FT.burst_days(Ho, 105, min_runs=1) == (6.0, 1)


def test_burst_length_counts_to_the_peak_not_the_whole_run():
    def pat(b):
        return [b + 3, b + 6, b + 9, b + 8, b + 7]       # peak on the 3rd session; the 2 pullback closes stay above the still-rising EMA
    c = [100.0] * 40 + pat(100) + [90.0] * 40 + pat(90) + [80.0] * 40 + pat(80) + [70.0] * 3
    k, e, em = 2 / 11, c[0], [c[0]]
    for x in c[1:]:
        e = e + k * (x - e); em.append(e)
    cond = [t >= 10 and c[t] > em[t] and em[t] > em[t - 1] for t in range(len(c))]
    runs, t = [], 0
    while t < len(c):
        if cond[t]:
            s = t
            while t < len(c) and cond[t]: t += 1
            runs.append(t - s)
        else:
            t += 1
    assert runs == [5, 5, 5]                                              # whole runs are 5 sessions
    med, n = FT.burst_days(mk([(x, x + 0.5, x - 0.5, x, 100.0) for x in c]), len(c) - 1)
    assert (med, n) == (3.0, 3)                                           # but each impulse is measured start -> peak = 3


def test_burst_window_excludes_runs_starting_before_it():
    c = _burst_series()
    H = mk([(x, x + 0.5, x - 0.5, x, 100.0) for x in c])
    n = len(c) - 1
    # run 1 spans sessions 40..45. A window starting at 43 begins inside it -> run 1 skipped; the 3-session run is not a high; only the 4-session run is left
    lb = n - 43 + 1
    med, runs = FT.burst_days(H, n, lookback=lb, min_runs=1)
    assert runs == 1 and med == 4.0


# ---------------------------------------------------------------- 9 RS acceleration
def test_rs_flags():
    assert FT.rs_flags(90, 70, 50) == (True, False)
    assert FT.rs_flags(20, 40, 60) == (False, True)
    assert FT.rs_flags(70, 70, 50) == (False, False)                       # ties are neither
    assert FT.rs_flags(90, None, 50) == (None, None)
    assert FT.rs_flags(None, None, None) == (None, None)


# ---------------------------------------------------------------- 10 round-trip rate
def _rt_rows():
    rows = []
    for t in range(25): rows.append((100, 101, 99, 100, 100.0))            # 0..24 flat
    rows.append((100, 106, 100, 105, 100.0))                               # 25 breakout (close 105 > 101); target 105 x 1.014 = 106.47 ; low 100
    rows.append((105, 107, 104, 105.5, 100.0))                             # 26 reaches 107 >= 106.47, close 105.5 (< 106 so not itself a breakout)
    rows.append((105, 105, 98, 99, 100.0))                                 # 27 closes 99 < 100: round trip
    for t in range(28, 50): rows.append((100, 101, 99, 100, 100.0))        # 28..49 flat again (the 107 leaves the 20-session window)
    rows.append((100, 106, 100, 105, 100.0))                               # 50 breakout, target 106.47, low 100
    for t in range(51, 56): rows.append((104, 106, 103, 104, 100.0))       # 51..55 never reaches 106.47, never closes below 100
    return rows


def test_round_trip_hand_values():
    H = mk(_rt_rows(), adr=2.0)
    rate, nb, nr = FT.round_trip(H, 55, min_breakouts=1)
    assert (nb, nr) == (2, 1) and rate == 0.5
    assert FT.round_trip(H, 55)[0] is None and FT.round_trip(H, 55)[1] == 2     # < 3 breakouts -> rate None
    # a window that is not yet complete is not counted: at i=54 the breakout of session 50 has only 4 forward sessions
    assert FT.round_trip(H, 54, min_breakouts=1)[1:] == (1, 1)


def test_round_trip_same_session_does_not_count():
    rows = _rt_rows()
    rows[26] = (105, 107, 98, 99, 100.0)                                   # reaches the target AND closes below the low on the SAME bar
    for t in (27, 28, 29): rows[t] = (105, 106, 104, 105, 100.0)           # later closes stay above the low (100); session 30 closes at 100, not below
    H = mk(rows, adr=2.0)
    assert FT.round_trip(H, 55, min_breakouts=1)[1:] == (2, 0)


# ---------------------------------------------------------------- 11 effort vs result
def test_effort_result_absorption():
    v = [100.0, 120.0] * 30 + [1000.0]
    lnv = [math.log(x) for x in v]
    prior = lnv[-61:-1]
    m = sum(prior) / 60
    sd = math.sqrt(sum((x - m) ** 2 for x in prior) / 60)
    z_expected = (lnv[-1] - m) / sd
    rows = [(100, 101, 99, 100, x) for x in v]
    ret = [None] + [0.0] * 59 + [0.4]                                       # +0.4% with ADR 2% = 0.2 ADR
    H = mk(rows, ret=ret, adr=2.0)
    z, ra, flag = FT.effort_result(H, 60)
    assert math.isclose(z, z_expected) and math.isclose(ra, 0.2) and flag is True
    ret[60] = 0.8                                                           # 0.4 ADR > 0.3
    assert FT.effort_result(mk(rows, ret=ret, adr=2.0), 60)[2] is False
    low = [100.0, 120.0] * 30 + [110.0]
    assert FT.effort_result(mk([(100, 101, 99, 100, x) for x in low], ret=[None] + [0.0] * 59 + [0.0], adr=2.0), 60)[2] is False
    assert FT.effort_result(mk(rows[:10], ret=[None] * 10, adr=2.0), 9)[2] is None      # not enough history -> None


# ---------------------------------------------------------------- output shape
def test_defs_cover_every_field_and_say_untested():
    H = mk(_rt_rows(), adr=2.0)
    f = FT.stock_features(H, 55, mkt=[0.0] * 56, rs=(80, 60, 40))
    assert set(f) == set(FT.DEFS)
    assert all('UNTESTED' in FT.DEFS[k] for k in FT.VALUE_FIELDS)
    assert f['rsAccelerating'] is True and f['rsDecelerating'] is False
    assert f['ddr20Days'] == 0 and f['ddr20Excess'] is None                  # no down market day: None, not 0


def test_missing_values_are_none_not_zero():
    H = mk([(None, None, None, None, None)] * 80, ret=[None] * 80, adr=lambda j: None)
    f = FT.stock_features(H, 79)
    for k in FT.VALUE_FIELDS:
        assert f[k] is None, k


# ---------------------------------------------------------------- no look-ahead
def _random_hist(n, seed):
    rnd = random.Random(seed)
    o, h, l, c, v = [], [], [], [], []
    px = 100.0
    for _ in range(n):
        op = px * (1 + rnd.uniform(-0.01, 0.01))
        cl = op * (1 + rnd.uniform(-0.03, 0.035))
        hi = max(op, cl) * (1 + rnd.uniform(0, 0.02))
        lo = min(op, cl) * (1 - rnd.uniform(0, 0.02))
        o.append(op); h.append(hi); l.append(lo); c.append(cl); v.append(rnd.uniform(5e4, 5e5)); px = cl
    ret = [None] + [(c[j] / c[j - 1] - 1) * 100 for j in range(1, n)]
    adr = lambda j: adr20_pct(h[max(0, j - 45):j + 1], l[max(0, j - 45):j + 1], c[max(0, j - 45):j + 1], o[max(0, j - 45):j + 1])
    return Hist(o, h, l, c, v, ret, adr=adr)


def test_no_lookahead_appending_future_bars_changes_nothing():
    rnd = random.Random(7)
    full = _random_hist(420, seed=11)
    mkt_full = [None] + [rnd.uniform(-1.5, 1.2) for _ in range(419)]
    for i in (300, 340, 399):
        cut = Hist(full.o[:i + 1], full.h[:i + 1], full.l[:i + 1], full.c[:i + 1], full.v[:i + 1], full.ret[:i + 1], adr=full.adr)
        a = FT.stock_features(cut, i, mkt_full[:i + 1], (70, 50, 40))
        b = FT.stock_features(full, i, mkt_full, (70, 50, 40))
        assert a == b, {k: (a[k], b[k]) for k in a if a[k] != b[k]}
        assert any(v is not None for v in a.values())
    # and the values are actually exercised: most fields are computable on this noisy series
    a = FT.stock_features(full, 399, mkt_full, (70, 50, 40))
    for k in ('wickNoise', 'ibor', 'stepAsymmetry', 'coil3Adr', 'ddr20Excess', 'roundTripRate', 'volumeZ', 'clenowSlopeR2', 'fip63', 'max20Adr', 'ivol20', 'rsi2', 'consecDown', 'bandyLimitPrice', 'stockEr15'):
        assert a[k] is not None, k


def test_build_signature():
    import inspect
    p = inspect.signature(FT.build).parameters
    assert 'session' in p and 'out' in p and p['session'].default is None and p['out'].default is None


# ---------------------------------------------------------------- wave 2d: float velocity
def _turn_hist(turns, close=200.0):
    n = len(turns)
    rows = [bar(close * 0.99, close * 1.01, close) for _ in range(n)]
    H = mk(rows, adr=2.0)
    H.turn = list(turns)
    return H


def test_float_velocity_hand_values_proxy_and_holding_basis():
    # 10 sessions, Rs lakh traded each: last five = 100+200+300+400+500 = 1500 lakh = 15 crore
    H = _turn_hist([50, 50, 50, 50, 50, 100, 200, 300, 400, 500])
    cap, vel, basis = FT.float_velocity(H, 9, shares_cr=5.0)          # 5 crore shares x Rs 200 = Rs 1000 crore
    assert cap == 1000.0 and basis == 'PROXY_35PCT'
    assert vel == 15.0 / (0.35 * 1000.0)                               # float value 350 crore
    cap, vel, basis = FT.float_velocity(H, 9, shares_cr=5.0, float_frac=0.5)
    assert basis == 'HOLDING_DATA' and vel == 15.0 / 500.0
    f = FT.stock_features(H, 9, shares_cr=5.0)
    assert f['floatVelocity'] == round(15.0 / 350.0, 4) and f['marketCapCr'] == 1000.0 and f['floatBasis'] == 'PROXY_35PCT'


def test_float_velocity_is_unavailable_not_invented_without_shares_or_turnover():
    H = _turn_hist([100] * 10)
    assert FT.float_velocity(H, 9, shares_cr=None) == (None, None, 'UNAVAILABLE')
    assert FT.float_velocity(H, 9, shares_cr=0) == (None, None, 'UNAVAILABLE')
    f = FT.stock_features(H, 9)
    assert f['marketCapCr'] is None and f['floatVelocity'] is None and f['floatBasis'] == 'UNAVAILABLE'
    H.turn[7] = None                                                    # a missing session inside the window: cap known, velocity not
    cap, vel, basis = FT.float_velocity(H, 9, shares_cr=5.0)
    assert cap == 1000.0 and vel is None and basis == 'PROXY_35PCT'
    assert FT.float_velocity(_turn_hist([100] * 4), 3, shares_cr=5.0)[1] is None      # fewer than 5 sessions
    nt = _turn_hist([100] * 10); nt.turn = None
    assert FT.float_velocity(nt, 9, shares_cr=5.0)[1] is None


def test_float_velocity_defs_and_no_lookahead():
    assert FT.DEFS['floatVelocity'].startswith('How fast the tradable shares changed hands this week: high = a crowd is rotating through it')
    assert 'floatVelocity' in FT.VALUE_FIELDS and 'marketCapCr' in FT.VALUE_FIELDS and 'floatBasis' not in FT.VALUE_FIELDS
    assert 'UNTESTED' in FT.DEFS['floatVelocity']
    H = _turn_hist([100] * 10)
    a = FT.float_velocity(H, 7, shares_cr=5.0)
    H.turn[8] = 99999.0; H.turn[9] = 99999.0                           # later sessions must not change session 7
    assert FT.float_velocity(H, 7, shares_cr=5.0) == a


def test_float_inputs_use_real_shares_and_the_cohort_float(tmp_path, monkeypatch):
    import json
    import weights
    cohort = tmp_path / 'float_cohort.json'
    cohort.write_text(json.dumps({'symbols': {'AAA': {'float_pct': 40.0}, 'BBB': {'float_pct': None}}}), encoding='utf-8')
    monkeypatch.setattr(FT, 'FLOAT_COHORT', str(cohort))
    monkeypatch.setattr(weights, 'shares', lambda: {'AAA': 2.0, 'CCC': 3.0})
    shares, ffrac = FT.load_float_inputs()
    assert shares == {'AAA': 2.0, 'CCC': 3.0} and ffrac == {'AAA': 0.4}
    monkeypatch.setattr(weights, 'shares', lambda: (_ for _ in ()).throw(OSError('no snapshot')))
    assert FT.load_float_inputs()[0] == {}                              # unreadable shares: everything UNAVAILABLE, nothing invented


# ---------------------------------------------------------------- Wave 4 quant tests
def test_clenow_trend_hand_values():
    # 63 bars growing exponentially: A_k = 100 * exp(0.001 * k) -> ln(A_k) = ln(100) + 0.001 * k
    # slope = 0.001, R^2 = 1.0 -> score = 0.001 * 252 * 100 * 1.0 = 25.2
    c = [100.0 * math.exp(0.001 * k) for k in range(63)]
    rows = [bar(c[k] * 0.99, c[k] * 1.01, c[k]) for k in range(63)]
    H = mk(rows)
    score = FT.clenow_trend(H, 62)
    assert score is not None
    assert math.isclose(score, 25.2, rel_tol=1e-5)

    # Fewer than 50 bars -> None
    assert FT.clenow_trend(H, 48) is None

    # Flat line -> slope 0, R^2 0 -> score 0.0
    flat_rows = [bar(99.0, 101.0, 100.0) for _ in range(63)]
    assert FT.clenow_trend(mk(flat_rows), 62) == 0.0

    # Negative trend: A_k = 100 * exp(-0.001 * k) -> score = -25.2
    down_c = [100.0 * math.exp(-0.001 * k) for k in range(63)]
    assert math.isclose(FT.clenow_trend(mk([bar(down_c[k] * 0.99, down_c[k] * 1.01, down_c[k]) for k in range(63)]), 62), -25.2, rel_tol=1e-5)


def test_fip_hand_values():
    # 63 bars: 40 up (+1%), 20 down (-0.5%), 3 flat (0%)
    # ret63 = (1.01^40) * (0.995^20) - 1.0 > 0
    # sign(ret63) = +1
    # fip63 = +1 * (20 - 40) / 63 = -20/63
    # smoothUpShare = 40/63
    # top3Concentration = (1.0 + 1.0 + 1.0) / ret63
    rets = [None] + [1.0] * 40 + [-0.5] * 20 + [0.0] * 3
    rows = [bar(99, 101, 100)] * 64
    H = mk(rows, ret=rets)
    fip_val, smooth_up, top3 = FT.fip(H, 63)
    assert fip_val is not None
    assert math.isclose(fip_val, -20.0 / 63.0)
    assert math.isclose(smooth_up, 40.0 / 63.0)
    p = 1.0
    for r in rets[1:]:
        p *= (1.0 + r / 100.0)
    ret63 = (p - 1.0) * 100.0
    assert math.isclose(top3, 3.0 / ret63)

    # Negative 63-bar return -> top3Concentration is None
    down_rets = [None] + [-1.0] * 40 + [0.5] * 20 + [0.0] * 3
    fip_d, smooth_d, top3_d = FT.fip(mk(rows, ret=down_rets), 63)
    assert fip_d is not None
    # ret63 < 0 -> sign is -1 -> -1 * (40 - 20) / 63 = -20/63
    assert math.isclose(fip_d, -20.0 / 63.0)
    assert top3_d is None

    # Fewer than 50 bars -> (None, None, None)
    assert FT.fip(H, 45) == (None, None, None)


def test_max20_ivol_hand_values():
    # 20 bars: mkt is alternating 1.0 and -1.0
    # stock ret = 2.0 * mkt (beta = 2, alpha = 0, residuals all 0)
    mkt = [1.0, -1.0] * 10
    stock_ret = [2.0 * m for m in mkt]
    rows = [bar(99, 101, 100)] * 20
    H = mk(rows, ret=stock_ret, adr=2.0)
    max20_adr, ivol = FT.max20_ivol(H, 19, mkt, n=20)
    # max return is 2.0, adr is 2.0 -> max20Adr = 1.0
    assert max20_adr is not None and math.isclose(max20_adr, 1.0)
    # residuals all 0 -> ivol is 0.0
    assert ivol is not None and math.isclose(ivol, 0.0, abs_tol=1e-10)

    # Now with known residuals: add +0.5 to day 0 and -0.5 to day 1 (keeps mean 0)
    s_noisy = list(stock_ret)
    s_noisy[0] += 0.5
    s_noisy[1] -= 0.5
    H_noisy = mk(rows, ret=s_noisy, adr=2.0)
    _, ivol_noisy = FT.max20_ivol(H_noisy, 19, mkt, n=20)
    assert ivol_noisy is not None and ivol_noisy > 0.0

    # Fewer than 16 valid bars -> None
    assert FT.max20_ivol(H, 14, mkt, n=20) == (None, None)


def test_connors_rsi2_hand_values():
    # Synthetic prices: 100, 102, 104, 106 -> gains 2, 2, 2; losses 0 -> RSI = 100.0
    c_up = [100.0, 102.0, 104.0, 106.0]
    H_up = mk([bar(p * 0.99, p * 1.01, p) for p in c_up], adr=2.0)
    r2, consec, bandy = FT.connors_rsi2(H_up, 3)
    assert math.isclose(r2, 100.0)
    assert consec == 0
    # bandyLimitPrice = round(106.0 * (1 - 0.8 * 2.0 / 100.0), 2) = round(106 * 0.984, 2) = 104.30
    assert bandy == round(106.0 * (1.0 - 0.80 * 2.0 / 100.0), 2)

    # Drop on last day: 100, 102, 104, 101
    # u1=2, d1=0, u2=2, d2=0 -> avg_gain=2, avg_loss=0
    # day 3: u3=0, d3=3 -> avg_gain=(2+0)/2=1.0, avg_loss=(0+3)/2=1.5
    # RS = 1/1.5 = 2/3 -> RSI = 100 - 100/(1 + 2/3) = 40.0
    c_drop = [100.0, 102.0, 104.0, 101.0]
    H_drop = mk([bar(p * 0.99, p * 1.01, p) for p in c_drop], adr=2.0)
    r2_d, consec_d, bandy_d = FT.connors_rsi2(H_drop, 3)
    assert math.isclose(r2_d, 40.0)
    assert consec_d == 1  # 101 < 104

    # 4 consecutive down days: 105, 104, 103, 102, 101
    c_4down = [105.0, 104.0, 103.0, 102.0, 101.0]
    H_4down = mk([bar(p * 0.99, p * 1.01, p) for p in c_4down])
    _, consec_4, _ = FT.connors_rsi2(H_4down, 4)
    assert consec_4 == 4


def test_stock_er15_hand_values():
    # 16 bars moving steadily up by 1.0: 100..115
    c_trend = [100.0 + k for k in range(16)]
    H_trend = mk([bar(p * 0.99, p * 1.01, p) for p in c_trend])
    er = FT.stock_er15(H_trend, 15)
    # net move = 15, total move = 15 -> ER = 1.0
    assert er is not None and math.isclose(er, 1.0)

    # 16 bars zig-zagging: 100, 102, 100, 102...
    c_chop = [100.0 if k % 2 == 0 else 102.0 for k in range(16)]
    H_chop = mk([bar(p * 0.99, p * 1.01, p) for p in c_chop])
    er_chop = FT.stock_er15(H_chop, 15)
    # net move = |102 - 100| = 2.0; total move = 15 * 2.0 = 30.0 -> ER = 2/30 = 1/15
    assert er_chop is not None and math.isclose(er_chop, 2.0 / 30.0)

    # Fewer than 15 sessions -> None
    assert FT.stock_er15(H_trend, 14) is None


def test_sas10_metric_synthetic():
    import footprint as F
    # When prep is None -> (None, None)
    H = mk([bar(99, 101, 100)] * 20, adr=2.0)
    assert FT.sas10_metric(None, 19, H) == (None, None)

    # With synthetic quiet bars
    qty, dq, trades = 1000, 500, 1000
    bars = [F.Bar(o=100.0, h=101.0, l=99.0, c=100.0 + (k % 2) * 0.1, prev=100.0, avg=100.0,
                  qty=qty, turn=qty * 100.0 / 1e5, trades=trades, dq=dq) for k in range(80)]
    prep = F.Prep(bars)
    H80 = mk([bar(99, 101, 100)] * 80, adr=2.0)
    count, gates = FT.sas10_metric(prep, 79, H80)
    assert count is not None and 0 <= count <= 4
    assert isinstance(gates, dict)
    assert set(gates.keys()) == {'ticketBox', 'deliverySpread', 'closingLift', 'pocketVdu'}


def test_wave4_defs_and_untested_marker():
    for f in ('clenowSlopeR2', 'fip63', 'smoothUpShare', 'top3Concentration', 'max20Adr', 'ivol20',
              'rsi2', 'consecDown', 'bandyLimitPrice', 'stockEr15', 'sas10', 'sas10Gates'):
        assert f in FT.DEFS, f'missing definition for {f}'
        assert FT.DEFS[f].endswith('UNTESTED: not a validated edge.'), f'definition for {f} must end with UNTESTED marker'
        assert f in FT.VALUE_FIELDS, f'{f} should be in VALUE_FIELDS'

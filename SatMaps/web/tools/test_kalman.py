"""Tests for web/tools/kalman.py (PE_KALMAN). Synthetic series only; no bhavcopy or results file is read here.

Run: python -m pytest web/tools/test_kalman.py -p no:cacheprovider --basetemp design/agent_briefs/_pyt_pekal -q   (from SatMaps)
"""
import numpy as np

import kalman as K


def _prev(close):
    prev = np.empty_like(close)
    prev[0] = close[0]
    prev[1:] = close[:-1]
    return prev


def _bars(close, opn=None, avg=None, reinit=None):
    d = {'close': close, 'prev': _prev(close), 'open': close.copy() if opn is None else opn}
    if avg is not None:
        d['avg'] = avg
    if reinit is not None:
        d['reinit'] = reinit
    return d


def _same(a, b):
    a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    return np.array_equal(np.isnan(a), np.isnan(b)) and np.allclose(a[~np.isnan(a)], b[~np.isnan(b)], rtol=1e-12, atol=1e-12)


def test_trend_velocity_sign_follows_drift():
    rng = np.random.default_rng(1)
    n = 300
    up = np.exp(0.005 * np.arange(n) + rng.normal(0, 0.01, n))
    dn = np.exp(-0.005 * np.arange(n) + rng.normal(0, 0.01, n))
    ru = K.kalman_series({'close': up})
    rd = K.kalman_series({'close': dn})
    assert np.mean(ru['T'][30:] > 0) >= 0.95
    assert np.mean(rd['T'][30:] < 0) >= 0.95
    assert abs(np.mean(ru['T'][100:]) - 0.005) < 0.001
    assert abs(np.mean(rd['T'][100:]) + 0.005) < 0.001


def test_step_gap_reinit_removes_multi_day_lag():
    rng = np.random.default_rng(2)
    n, g = 120, 60
    lp = np.empty(n)
    lp[:g] = rng.normal(0, 0.005, g)
    lp[g:] = np.log(1.10) + 0.003 * np.arange(n - g) + rng.normal(0, 0.005, n - g)   # +10% gap, then a steady drift
    close = np.exp(lp)
    prev = _prev(close)
    opn = close.copy()
    opn[g] = prev[g] * 1.10                                 # the gap is at the open
    on = K.kalman_series({'close': close, 'prev': prev, 'open': opn, 'avg': close})
    off = K.kalman_series({'close': close, 'prev': prev, 'open': opn, 'avg': close}, K.Cfg(reinit=False))
    assert on['reinit'][g] and not on['reinit'][g - 1]
    assert not off['reinit'][g] and off['reinit'][1:].sum() == 0
    err_on = np.abs(np.log(on['L'][g + 1:g + 6]) - np.log(close[g + 1:g + 6]))
    err_off = np.abs(np.log(off['L'][g + 1:g + 6]) - np.log(close[g + 1:g + 6]))
    assert err_on.max() < 0.01, err_on
    assert err_off[1:].max() > 0.03, err_off


def test_results_reinit_mask_uses_avg_price():
    rng = np.random.default_rng(4)
    n, g = 100, 50
    close = np.exp(0.002 * np.arange(n) + rng.normal(0, 0.004, n))
    close[g:] *= 1.07                                       # a level shift with no open gap in the file
    prev = _prev(close)
    rext = np.zeros(n, dtype=bool)
    rext[g] = True
    res = K.kalman_series({'close': close, 'prev': prev, 'open': prev.copy(), 'avg': close, 'reinit': rext})
    assert res['reinit'][0] and res['reinit'][g] and res['reinit'][1:].sum() == 1   # index 0 is the cold start
    assert abs(np.log(res['L'][g]) - np.log(close[g])) < 0.01


def test_chop_velocity_flag_is_off_most_days():
    rng = np.random.default_rng(3)
    n = 500
    iid = np.exp(rng.normal(0, 0.02, n))                    # no trend, no memory
    walk = np.exp(np.cumsum(rng.normal(0, 0.02, n)))        # zero-drift random walk
    for close in (iid, walk):
        res = K.kalman_series({'close': close})
        off = np.mean(~res['sig'][50:])
        assert off >= 0.7, off


def test_no_lookahead_truncation_and_future_shock_leave_past_unchanged():
    rng = np.random.default_rng(5)
    n = 220
    close = np.exp(np.cumsum(rng.normal(0.001, 0.02, n)))
    close[80:] *= 1.12                                      # gap in the middle, with reinit on
    bars = _bars(close, avg=close * (1 + rng.normal(0, 0.002, n)))
    full = K.kalman_series(bars)
    assert full['R'][-1] != K.Cfg().R0                      # adaptation is live, so the test is not trivial
    keys = ('L', 'T', 'sd', 'z', 'trail', 'gate', 'sig', 'reinit', 'R', 'QL', 'QT', 'k_eff')
    for t in (5, 40, 81, 150, n - 1):
        cut = {k: v[:t + 1] for k, v in bars.items()}
        part = K.kalman_series(cut)
        shocked = {k: v.copy() for k, v in bars.items()}
        shocked['close'][t + 1:] = np.exp(rng.normal(0, 0.5, n - t - 1))
        shocked['open'][t + 1:] = shocked['close'][t + 1:] * 1.3
        shock = K.kalman_series(shocked)
        at = K.kalman_at(bars, t)
        for k in keys:
            assert _same(full[k][:t + 1], part[k]), (t, k)
            assert _same(full[k][:t + 1], shock[k][:t + 1]), (t, k, 'future bars changed the past')
            assert _same([at[k]], [full[k][t]]), (t, k)


def test_trail_tightens_as_velocity_flattens():
    rng = np.random.default_rng(6)
    trend = 0.006 * np.arange(90) + rng.normal(0, 0.004, 90)
    flat = trend[-1] + rng.normal(0, 0.004, 120)
    close = np.exp(np.concatenate([trend, flat]))
    res = K.kalman_series({'close': close})
    k_trend = res['k_eff'][89]
    k_flat = res['k_eff'][-1]
    assert res['T'][89] > 0.003 and res['T'][-1] < 0.001, (res['T'][89], res['T'][-1])
    assert k_flat < k_trend - 0.3, (k_flat, k_trend)
    # the trail sits below the level, by k_eff posterior sds, in log space
    dist_log = np.log(res['L'][-1]) - np.log(res['trail'][-1])
    assert abs(dist_log - k_flat * res['sd'][-1]) < 1e-9
    assert res['trail'][-1] < res['L'][-1]
    # bounds: k_eff stays between k_tight and k_trail
    cfg = K.Cfg()
    ok = res['k_eff'][np.isfinite(res['k_eff'])]
    assert ok.min() >= cfg.k_tight - 1e-12 and ok.max() <= cfg.k_trail + 1e-12


def test_batch_matches_single_series():
    rng = np.random.default_rng(7)
    n, m = 160, 3
    close = np.exp(np.cumsum(rng.normal(0.0, 0.015, (n, m)), axis=0))
    close[40, 1] = np.nan                                   # a missing bar
    close[90:, 2] *= 1.09                                    # a gap on one series
    prev = _prev(close)
    opn = close.copy()
    opn[90, 2] = prev[90, 2] * 1.09
    batch = K.kalman_series({'close': close, 'prev': prev, 'open': opn})
    for j in range(m):
        one = K.kalman_series({'close': close[:, j], 'prev': prev[:, j], 'open': opn[:, j]})
        for k in ('L', 'T', 'sd', 'z', 'trail', 'gate', 'sig', 'reinit', 'R', 'QL', 'QT'):
            assert _same(batch[k][:, j], one[k]), (j, k)
    assert batch['L'].shape == (n, m)
    assert np.isnan(batch['z'][40, 1]) and not batch['gate'][40, 1]


def test_gate_matches_its_definition():
    rng = np.random.default_rng(8)
    close = np.exp(np.cumsum(rng.normal(0.002, 0.012, 250)))
    res = K.kalman_series({'close': close})
    expect = (res['T'] > 0) & (res['z'] >= -0.5) & (res['z'] <= 0.5)
    assert np.array_equal(res['gate'], expect)
    assert np.all(res['sd'][np.isfinite(res['sd'])] > 0)


def test_adaptive_r_rises_when_innovations_are_larger_than_prior():
    rng = np.random.default_rng(9)
    close = np.exp(rng.normal(0.0, 0.03, 120))              # 3% bar noise, prior says 1%
    res = K.kalman_series({'close': close})
    assert res['R'][-1] > 2 * K.Cfg().R0, res['R'][-1]
    assert res['R'][-1] <= K.Cfg().R0 * K.Cfg().clamp_hi + 1e-12


def test_missing_bars_are_predict_only():
    rng = np.random.default_rng(10)
    close = np.exp(np.cumsum(rng.normal(0.001, 0.01, 80)))
    close[30:33] = np.nan
    res = K.kalman_series({'close': close})
    assert np.all(np.isnan(res['z'][30:33])) and not res['gate'][30:33].any()
    assert np.all(np.isfinite(res['L'][33:]))


def test_reaction_session_for_after_hours_filing_is_next_session():
    dates = ['2026-10-29', '2026-10-30', '2026-11-02']
    assert K.reaction_index('2026-10-30T14:00:00+05:30', dates) == 1       # before the 15:30 close: same session
    assert K.reaction_index('2026-10-30T16:00:00+05:30', dates) == 2       # after the close: next session
    assert K.reaction_index('2026-10-20T10:00:00+05:30', dates) is None    # before the window
    assert K.reaction_index('2026-11-05T10:00:00+05:30', dates) is None    # after the window
    assert K.reaction_index('not a time', dates) is None

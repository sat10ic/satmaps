"""W3 PHASE 1 unit tests: regime engine, LEADER_PULLBACK snipes, snipe ledger. Small synthetic fixtures only (no price history is loaded)."""
import json
import os
import py_compile

import numpy as np
import pandas as pd
import pytest

import adr
import focus_rank
import regime as RGM
import snipe_ledger as SL
import snipes as SN

H = os.path.dirname(os.path.abspath(__file__))
STRIKE = dict(state='STRIKE', daysSinceFlush=1, label='STRIKE · day 1 after flush')


# ------------------------------------------------------------------ fixtures
def _dates(n, end='2026-10-23'):
    return pd.bdate_range(end=end, periods=n).strftime('%Y-%m-%d').tolist()


def _frames(close, hl=0.012, turn=5000.0, cols=None, dates=None, high=None, low=None):
    n, m = close.shape
    ix = dates or _dates(n)
    cols = cols or [f'S{j:02d}' for j in range(m)]
    mk = lambda a: pd.DataFrame(a, index=ix, columns=cols)
    hl = np.broadcast_to(np.asarray(hl, dtype=float).reshape(-1, 1) if np.ndim(hl) == 1 else hl, close.shape)
    return dict(close=mk(close), high=mk(high if high is not None else close * (1 + hl)), low=mk(low if low is not None else close * (1 - hl)),
                turnover_lacs=mk(np.full(close.shape, turn) if np.ndim(turn) == 0 else turn))


def market(n=310, m=24, seed=1, crash_at=None, extra_crash=None):
    """Quiet random market. A -6% common shock at crash_at, then calm up days, so the flush days are exactly crash_at..crash_at+2."""
    rng = np.random.default_rng(seed)
    common = rng.normal(0, 0.004, n); common[0] = 0
    idio = rng.normal(0, 0.01, (n, m)); idio[0] = 0
    if crash_at is not None:
        common[crash_at] = -0.06
        common[crash_at + 1:crash_at + 16] = 0.003; idio[crash_at + 1:crash_at + 16] *= 0.3
    if extra_crash is not None: common[extra_crash] = -0.06
    return _frames(100.0 * np.cumprod(1 + common[:, None] + idio, axis=0))


def _cut(frames, k):
    return {a: v.iloc[:k] for a, v in frames.items()}


RANK5 = [0, 1, 3, 7, 8, 9, 10, 5, 6, 2, 4]          # RS5 rank of L00..L10 (RS63 rank of Lj is j)


def leader_frames(n=300, tweak=None):
    """11 liquid names. RS63 pct of Lj = 10*j, RS5 pct = 10*RANK5[j]. LP by the percentile rules: L07 (70/50 edge), L09, L10.
    L06 fails RS63 by one rank (60), L08 fails RS5 by one rank (60). `tweak(close, high, low, cols)` may edit arrays in place."""
    t = n - 1; cols = [f'L{j:02d}' for j in range(11)]
    close = np.empty((n, 11))
    for j in range(11):
        pt = 100.0 * (1 + 0.20 + 0.04 * j); p5 = pt / (1 + (-0.04 + 0.008 * RANK5[j]))
        close[:, j] = np.interp(np.arange(n), [0, t - 63, t - 5, t], [60.0, 100.0, p5, pt])
    hl = np.full(n, 0.015); hl[-5:] = 0.03
    high, low = close * (1 + hl[:, None]), close * (1 - hl[:, None])
    if tweak: tweak(close, high, low, cols)
    return _frames(close, high=high, low=low, cols=cols)


def leader_panel(n=300, tweak=None):
    fr = leader_frames(n, tweak)
    return RGM.panel(fr, etf=set(), max_rows=None), fr


def scan(p, regime=STRIKE, **kw):
    kw.setdefault('surveillance', dict(lists={'ASM': [], 'GSM': [], 'ESM': []}))
    kw.setdefault('fno', set())
    return SN.scan(p, len(p.dates) - 1, regime, **kw)


def syms(out, key='candidates'):
    return [c['s'] for c in out[key]]


# ------------------------------------------------------------------ regime
def test_state_mapping():
    for d, st in [(None, 'NORMAL'), (-1, 'NORMAL'), (0, 'FLUSH'), (1, 'STRIKE'), (2, 'STRIKE'), (3, 'RECOVERY'), (10, 'RECOVERY'), (11, 'NORMAL'), (80, 'NORMAL')]:
        assert RGM.state_from_days(d) == st, d


def test_regime_series_state_path_after_a_crash():
    fr = market(crash_at=285)
    rows = RGM.regime_series(fr, etf=set())
    assert [r['flush'] for r in rows[285:288]] == [True, True, True]          # idx3 includes the shock on k, k+1, k+2
    assert not any(r['flush'] for r in rows[288:305])
    assert rows[287]['state'] == 'FLUSH' and rows[287]['daysSinceFlush'] == 0
    assert [rows[i]['state'] for i in (288, 289)] == ['STRIKE', 'STRIKE']
    assert [rows[i]['daysSinceFlush'] for i in (288, 289)] == [1, 2]
    assert all(rows[i]['state'] == 'RECOVERY' for i in range(290, 298))        # days 3..10
    assert rows[297]['daysSinceFlush'] == 10 and rows[298]['state'] == 'NORMAL' and rows[298]['daysSinceFlush'] == 11
    assert rows[100]['state'] == 'UNKNOWN' and rows[RGM.FIRST_VALID_T - 1]['state'] == 'UNKNOWN' and rows[RGM.FIRST_VALID_T]['state'] != 'UNKNOWN'


def test_state_path_matches_an_independent_loop_for_every_row():
    rows = RGM.regime_series(market(seed=4), etf=set())
    last = None
    for t, r in enumerate(rows):
        if r['flush']: last = t
        if t >= RGM.FIRST_VALID_T:
            assert r['state'] == RGM.state_from_days(None if last is None else t - last), t


def test_compute_regime_on_the_strike_day():
    fr = market(crash_at=285); d = fr['close'].index
    r = RGM.compute_regime(fr, upto=d[288], etf=set())
    assert (r['state'], r['daysSinceFlush'], r['asof'], r['lastFlush']) == ('STRIKE', 1, d[288], d[287])
    assert r['label'] == 'STRIKE · day 1 after flush' and r['flushToday'] is False and r['reason'] is None
    assert r['flushDepthPct'] < -5.0 and r['flushCutPct'] < 0 and r['universe'] == 24
    ctx = r['context']
    assert set(ctx) == {'breadthAbove50Pct', 'breadthSlope10d', 'idxVs50dmaPct', 'idxVs50dma', 'marketEr15', 'chopState', 'breadthPct', 'breadthDef'} and 0 <= ctx['breadthAbove50Pct'] <= 100
    assert ctx['idxVs50dma'] in ('above', 'below')
    assert RGM.compute_regime(fr, upto=d[287], etf=set())['state'] == 'FLUSH'
    assert RGM.compute_regime(fr, etf=set())['asof'] == d[-1]
    json.dumps(r)        # plain python types only


def test_flush_uses_past_data_only():
    a = market(crash_at=285); b = market(crash_at=285, extra_crash=300)        # b differs from a only from row 300 on
    ra, rb = RGM.regime_series(a, etf=set()), RGM.regime_series(b, etf=set())
    assert any(x['flush'] for x in rb[300:303]) and not rb[299]['flush']
    for k in ('flush', 'state', 'daysSinceFlush', 'idx3Pct', 'flushCutPct'):
        assert [x[k] for x in ra[:300]] == [x[k] for x in rb[:300]], k
    short = RGM.regime_series(_cut(a, 296), etf=set())                         # truncating the future changes nothing in the past
    assert [x['flush'] for x in short] == [x['flush'] for x in ra[:296]] and [x['flushCutPct'] for x in short] == [x['flushCutPct'] for x in ra[:296]]


def test_threshold_is_the_10th_percentile_of_the_250_prior_sessions_only():
    p = RGM.panel(market(crash_at=285), etf=set(), max_rows=None); core = RGM._core(p)
    for t in (262, 280, 290, 305):
        w = core['idx3'][t - 250:t]; w = w[~np.isnan(w)]
        assert core['thr'][t] == pytest.approx(np.percentile(w, 10))
        assert core['flush'][t] == bool(core['idx3'][t] <= core['thr'][t])      # today is compared with, never part of, the threshold


def test_idx_is_the_clipped_median_of_the_liquid_universe():
    n = 30; close = np.full((n, 2), 100.0); close[25:, 0] = 150.0          # +50% day on symbol 0 -> clipped to +20%; symbol 1 +1%
    close[25:, 1] = 101.0
    p = RGM.panel(_frames(close), etf=set(), max_rows=None); core = RGM._core(p)
    assert core['idx'][25] == pytest.approx((0.20 + 0.01) / 2)
    assert core['idx'][26] == pytest.approx(0.0)
    assert np.isnan(core['idx'][5]) and core['idx'][25] != 0.255               # no liquid names before 20 sessions of turnover; no unclipped median


def test_universe_filters_liquidity_price_etf_and_fund_range():
    n = 60; base = np.full((n, 5), 100.0); base[:, 3] = 10.0               # col 3: close < Rs 20
    cols = ['GOOD', 'NIFTYBEES', 'FLATFUND', 'PENNY', 'THIN']
    hl = np.tile([0.012, 0.012, 0.0004, 0.012, 0.012], (n, 1)); turn = np.full((n, 5), 5000.0); turn[:, 4] = 900.0   # THIN: Rs 9 Cr
    p = RGM.panel(_frames(base, hl=hl, turn=turn, cols=cols), etf={'niftybees'}, max_rows=None)
    liq = RGM.liquid_row(p, n - 1)
    assert dict(zip(p.syms, liq)) == {'GOOD': True, 'NIFTYBEES': False, 'FLATFUND': False, 'PENNY': False, 'THIN': False}
    assert not RGM.liquid_row(p, 10).any()                                # fewer than 20 sessions of turnover
    turn[:, 4] = 1000.0                                                  # exactly Rs 10 Cr qualifies
    assert RGM.liquid_row(RGM.panel(_frames(base, hl=hl, turn=turn, cols=cols), etf={'NIFTYBEES'}, max_rows=None), n - 1)[4]


def test_regime_fails_closed_with_a_reason():
    fr = market(crash_at=285)
    short = RGM.compute_regime(_cut(fr, 200), etf=set())
    assert short['state'] == 'UNKNOWN' and '271' in short['reason'] and short['daysSinceFlush'] is None
    r = RGM.compute_regime(fr, upto='2030-01-01', etf=set())
    assert r['state'] == 'UNKNOWN' and 'no bars for 2030-01-01' in r['reason']
    assert RGM.compute_regime({k: v for k, v in fr.items() if k != 'high'}, etf=set())['reason'] == 'frames missing high'
    assert RGM.compute_regime({}, etf=set())['state'] == 'UNKNOWN'
    assert RGM.compute_regime(fr, upto='1999-01-01', etf=set())['state'] == 'UNKNOWN'


def test_missing_etf_list_fails_closed(monkeypatch, tmp_path):
    monkeypatch.setattr(RGM, 'ETF_CSV', str(tmp_path / 'absent.csv'))
    r = RGM.compute_regime(market(crash_at=285))
    assert r['state'] == 'UNKNOWN' and 'NSE_ETF_list.csv' in r['reason']
    (tmp_path / 'etf.csv').write_text('Symbol,Name\nNIFTYBEES,x\n goldbees ,y\n', encoding='utf-8')
    assert RGM.etf_symbols(str(tmp_path / 'etf.csv')) == {'NIFTYBEES', 'GOLDBEES'}
    assert RGM.etf_symbols(str(tmp_path / 'absent.csv')) is None
    real = RGM.etf_symbols()
    assert real is None or 'NIFTYBEES' in real


def test_tail_frames_reads_only_the_tail(tmp_path, monkeypatch):
    import bhav_store as BS
    n, m = 12, 3; dates = _dates(n)
    monkeypatch.setattr(BS, 'WIDE_DIR', str(tmp_path))
    data = {k: np.arange(n * m, dtype='float64').reshape(n, m) + i * 1000 for i, k in enumerate(('close', 'high', 'low', 'turnover_lacs'))}
    for k, a in data.items():
        mm = np.memmap(str(tmp_path / (k + '.dat')), dtype='float64', mode='w+', shape=(n, m)); mm[:] = a; mm.flush(); del mm
    meta = dict(dates=dates, symbols=['A', 'B', 'C'])
    fr = RGM.tail_frames(meta, upto=dates[9], sessions=4)
    assert list(fr['close'].index) == dates[6:10] and list(fr['close'].columns) == ['A', 'B', 'C']
    assert fr['low'].to_numpy()[0, 0] == data['low'][6, 0] and set(fr) == {'close', 'high', 'low', 'turnover_lacs'}
    assert len(RGM.tail_frames(meta, sessions=5)['close']) == 5


def _ref_flush(C, H, L, T, notetf):
    """The verified check script (flush_lp_check.py lines 9-25), unchanged except the arrays come from the fixture."""
    n, m = C.shape
    r1 = np.vstack([np.full(m, np.nan), C[1:] / C[:-1] - 1]); r1c = np.clip(r1, -.2, .2)
    liq = np.zeros_like(C, bool)
    for t in range(20, n): liq[t] = (np.nanmedian(T[t - 19:t + 1], axis=0) >= 1000) & (C[t] >= 20) & notetf
    idx = np.array([np.nanmedian(r1c[t][liq[t]]) if liq[t].any() else np.nan for t in range(n)])
    idx3 = np.array([np.nansum(idx[t - 2:t + 1]) if t >= 2 else np.nan for t in range(n)])
    flush = np.zeros(n, bool)
    for t in range(260, n): flush[t] = idx3[t] <= np.nanpercentile(idx3[t - 250:t], 10)
    return flush


def test_flush_matches_the_verified_reference_script():
    fr = market(n=330, m=30, seed=9, crash_at=290)
    p = RGM.panel(fr, etf=set(), max_rows=None)
    ref = _ref_flush(p.close, p.high, p.low, p.turn, p.notetf)
    mine = np.array([r['flush'] for r in RGM.regime_series(fr, etf=set())])
    assert ref[275:].sum() > 5 and np.array_equal(ref[275:], mine[275:])        # rows < 270 can differ (the script's zero-filled warm-up)


# ------------------------------------------------------------------ snipes: eligibility
def test_lp_percentile_edges():
    p, _ = leader_panel()
    out = scan(p)
    assert sorted(syms(out)) == ['L07', 'L09', 'L10']
    got = {c['s']: c for c in out['candidates']}
    assert got['L07']['rs63'] == 70.0 and got['L07']['rs5'] == 50.0          # both edges inclusive
    assert 'L08' not in got and 'L06' not in got                              # RS5 pct 60 / RS63 pct 60 fail by one rank
    assert out['universe']['liquid'] == 11 and out['universe']['lpQualified'] == 3 and out['blocked'] == []
    assert all(c['status'] == 'STALK' for c in out['candidates'])


def test_lp_trend_filters_need_close_above_a_rising_sma50():
    def spike(close, high, low, cols):            # L10: same RS63/RS5, but the 50-day mean sits above the close
        j = cols.index('L10'); t = close.shape[0] - 1
        pt, p5 = close[t, j], close[t - 5, j]
        close[:, j] = np.interp(np.arange(close.shape[0]), [0, t - 63, t - 62, t - 40, t - 5, t], [60.0, 100.0, 120.0, 260.0, p5, pt])
        high[:, j], low[:, j] = close[:, j] * 1.03, close[:, j] * 0.97
    p, _ = leader_panel(tweak=spike)
    c = p.close; t = len(p.dates) - 1; j = list(p.syms).index('L10')
    assert RGM.sma_at(c, t)[j] > c[t, j]
    assert 'L10' not in syms(scan(p)) and sorted(syms(scan(p))) == ['L07', 'L09']

    def falling_mean(close, high, low, cols):     # L10: close above the mean, but the mean is lower than ten sessions ago
        j = cols.index('L10'); n = close.shape[0]; t = n - 1
        pt, p5 = close[t, j], close[t - 5, j]
        close[:, j] = np.interp(np.arange(n), [0, t - 63, t - 59, t - 50, t - 48, t - 10, t - 5, t], [60.0, 100.0, 190.0, 190.0, 150.0, 150.0, p5, pt])
        high[:, j], low[:, j] = close[:, j] * 1.03, close[:, j] * 0.97
    p, _ = leader_panel(tweak=falling_mean)
    s50, s50p = RGM.sma_at(p.close, t)[j], RGM.sma_at(p.close, t - 10)[j]
    assert p.close[t, j] > s50 and s50 < s50p
    assert 'L10' not in syms(scan(p))


def test_history_and_corporate_action_breaks():
    p, _ = leader_panel(n=261)                      # exactly 261 rows: C[t-260] exists
    assert len(syms(scan(p))) == 3
    p, _ = leader_panel(n=260)
    out = scan(p)
    assert out['status'] == 'UNKNOWN' and out['candidates'] == [] and '261' in out['reason']

    def late_start(close, high, low, cols):          # L10 has no price 260 sessions back
        for a in (close, high, low): a[:45, cols.index('L10')] = np.nan
    p, _ = leader_panel(tweak=late_start)
    out = scan(p)
    assert 'L10' not in syms(out) and 'L10' not in syms(out, 'blocked')
    assert out['universe']['rankBase'] == 10        # no history -> not in the percentile base either

    def unexplained_jump(close, high, low, cols):    # +30% day 100 sessions ago in L10: not a split ratio adr.py knows
        j = cols.index('L10')
        for a in (close, high, low): a[:200, j] *= 0.7692
    p, _ = leader_panel(tweak=unexplained_jump)
    out = scan(p)
    assert 'L10' not in syms(out) and 'L10' not in syms(out, 'blocked') and out['universe']['rankBase'] == 10
    assert sorted(syms(out)) == ['L07', 'L09']       # dropped before ranking, like the reference; the other names re-rank
    j = list(p.syms).index('L10')
    assert SN._rescue_split(p.close[:, j], p.high[:, j], p.low[:, j]) is None

    base_entry = {c['s']: c['plan']['entry'] for c in scan(leader_panel()[0])['candidates']}

    def split(close, high, low, cols):               # 1:2 split 3 sessions ago in L10: raw closes halve at the break
        j = cols.index('L10')
        for a in (close, high, low): a[-3:, j] *= 0.5
    p, _ = leader_panel(tweak=split)
    j = list(p.syms).index('L10')
    assert p.close[-1, j] / p.close[-4, j] < 0.55    # raw data: a -50% break
    det = adr.adr20_detail(p.high[:, j], p.low[:, j], p.close[:, j])
    assert det.reason == adr.OK_RESCALED and det.snapped_ratio == 0.5       # adr.py recognises it ...
    out = scan(p)
    assert sorted(syms(out)) == ['L07', 'L09', 'L10']                        # ... so L10 is rescaled, not dropped
    c = {x['s']: x for x in out['candidates']}
    assert c['L10']['splitAdjusted'] is True and c['L07']['splitAdjusted'] is False
    assert c['L10']['plan']['entry'] == pytest.approx(base_entry['L10'] * 0.5, abs=0.006)   # on today's (post-split) price scale
    assert any('split-adjusted' in n and 'L10' in n for n in out['notes'])


# ------------------------------------------------------------------ snipes: hazards, circuits, stop floor
def test_surveillance_hazards_exclude_and_flag():
    p, _ = leader_panel()
    doc = dict(lists={'ASM': ['L07', 'L10'], 'GSM': ['L09'], 'ESM': []}, stages={'ASM': {'L07': 'IV', 'L10': 'I'}},
               stageNum={'ASM': {'L07': 2, 'L10': 1}, 'GSM': {'L09': 3}})
    out = scan(p, surveillance=doc)
    assert syms(out) == ['L10'] and out['candidates'][0]['hazardInfo'] == ['ASM stage 1 (flag only)']       # stage 1 is a flag, not a block
    why = {b['s']: b['reasons'] for b in out['blocked']}
    assert why == {'L07': ['ASM stage 2'], 'L09': ['on the GSM list']}
    out = scan(p, series_flags={'L10': ['T2T'], 'L07': ['BE']})
    assert syms(out) == ['L09'] and {b['s'] for b in out['blocked']} == {'L07', 'L10'}
    doc2 = dict(lists={'ASM': ['L10'], 'GSM': []})                           # on the ASM list, stage unknown -> cannot be cleared
    out = scan(p, surveillance=doc2)
    unk = [c for c in out['candidates'] if c['status'] == 'UNKNOWN']
    assert [c['s'] for c in unk] == ['L10'] and 'stage is not in the feed' in unk[0]['unknown'][0] and unk[0]['plan'] is None
    assert sorted(c['s'] for c in out['candidates'] if c['status'] == 'STALK') == ['L07', 'L09']


def test_circuit_lock_predicate():
    f = SN.circuit_lock
    assert f(100, 100, 100, 95) is not None                                   # high == low
    assert f(105, 99, 105, 100) is not None and f(104.8, 99, 104.8, 100) is not None     # close == high, +5% / +4.8%
    assert f(103, 99, 103, 100) is None                                       # +3%: not a band
    assert f(110.2, 100, 110.2, 100) is not None and f(120.0, 100, 120.0, 100) is not None
    assert f(105, 99, 104, 100) is None                                       # +4% close under the high
    assert f(float('nan'), 99, 100, 100) is None
    assert f(95.0, 94, 95.0, 100) is not None                                 # |move| 5% at the high: sign ignored, as specified


def test_circuit_locked_names_are_unbuyable_unless_fno():
    def lock(close, high, low, cols):
        j = cols.index('L09'); high[-1, j] = low[-1, j] = close[-1, j]
    p, _ = leader_panel(tweak=lock)
    out = scan(p)
    assert syms(out) == ['L07', 'L10'] and out['blocked'][0]['s'] == 'L09' and 'UNBUYABLE' in out['blocked'][0]['reasons'][0]
    assert 'L09' in syms(scan(p, fno={'L09'}))                                 # F&O stocks have no such band
    unk = scan(p, fno=None)
    assert [c['s'] for c in unk['candidates'] if c['status'] == 'UNKNOWN'] == ['L09']


def test_stop_is_the_5_session_low_with_a_half_adr_floor():
    p, fr = leader_panel()
    out = scan(p); t = len(p.dates) - 1
    for c in out['candidates']:
        j = list(p.syms).index(c['s']); pl = c['plan']
        h_val = float(p.high[t, j])
        expected_entry = round(max(h_val * 1.001, h_val + 0.05), 2)
        assert pl['stop'] == round(float(p.low[t - 4:t + 1, j].min()), 2) and pl['entry'] == expected_entry and pl['entryAlt'] == "today's close (not fillable after 18:00)"
        assert pl['risk'] == pytest.approx(pl['entry'] - pl['stop'], abs=0.011) and pl['riskAdr'] >= 0.5

    def tight(close, high, low, cols):            # L10's last five bars are tight: stop only ~0.1% away, far under 0.5 ADR
        j = cols.index('L10'); high[-5:, j] = close[-5:, j] * 1.001; low[-5:, j] = close[-5:, j] * 0.999
    p, _ = leader_panel(tweak=tight)
    out = scan(p)
    assert 'L10' not in syms(out) and syms(out, 'blocked') == ['L10'] and 'ADR floor' in out['blocked'][0]['reasons'][0]
    j = list(p.syms).index('L10'); a20 = adr.adr20_pct(p.high[-40:, j], p.low[-40:, j], p.close[-40:, j])
    risk = p.close[-1, j] - p.low[-5:, j].min()
    assert risk < 0.5 * a20 / 100 * p.close[-1, j]

    def at_low(close, high, low, cols):           # every low of the last five bars is at or above the close: no stop distance at all
        j = cols.index('L10'); low[-5:, j] = close[-1, j]
    p, _ = leader_panel(tweak=at_low)
    out = scan(p)
    assert 'L10' not in syms(out) and out['blocked'][0]['s'] == 'L10' and 'no stop distance' in out['blocked'][0]['reasons'][0]


# ------------------------------------------------------------------ snipes: status, sizing, ranking, fail-closed
def test_status_and_size_multiplier_per_regime():
    assert [SN.status_for(s) for s in ('STRIKE', 'RECOVERY', 'NORMAL', 'FLUSH', 'UNKNOWN')] == ['ACT', 'STALK', 'STALK', 'STALK', 'UNKNOWN']
    assert [SN.size_multiplier(s) for s in ('STRIKE', 'RECOVERY', 'NORMAL', 'FLUSH', 'UNKNOWN')] == [1.0, 0.5, 0.5, 0.0, 0.0]
    assert SN.size_multiplier('STRIKE', 0.5) == 0.5 and SN.size_multiplier('RECOVERY', 0.5) == 0.5 and SN.size_multiplier('FLUSH', 0.5) == 0.0
    assert SN.brake_from_summary(None) == (1.0, None) and SN.brake_from_summary({'brake': {'strikeMultiplier': 0.5}})[0] == 0.5
    p, _ = leader_panel()
    for st, status, mult in (('STRIKE', 'STALK', 1.0), ('RECOVERY', 'STALK', 0.5), ('NORMAL', 'STALK', 0.5), ('FLUSH', 'STALK', 0.0)):
        out = scan(p, dict(state=st, daysSinceFlush=1 if st == 'STRIKE' else 4))
        assert len(out['candidates']) == 3 and out['status'] == status and out['sizeMultiplier'] == mult
        assert {c['status'] for c in out['candidates']} == {status} and {c['sizeMultiplier'] for c in out['candidates']} == {mult}
    brk = dict(brake=dict(strikeMultiplier=0.5, active=True))
    assert scan(p, STRIKE, ledger_summary=brk)['sizeMultiplier'] == 0.5
    assert scan(p, dict(state='RECOVERY', daysSinceFlush=4), ledger_summary=brk)['sizeMultiplier'] == 0.5      # RECOVERY base 0.5, brake does not touch it
    assert scan(p, dict(state='NORMAL', daysSinceFlush=30), ledger_summary=brk)['sizeMultiplier'] == 0.5


def test_flush_still_lists_candidates_as_stalk_with_zero_size():
    p, _ = leader_panel()
    out = scan(p, dict(state='FLUSH', daysSinceFlush=0, label='FLUSH'))
    assert syms(out) and all(c['status'] == 'STALK' and c['plan']['size']['shares'] == 0 and c['plan']['size']['binding'] == 'regime' for c in out['candidates'])
    assert any('no entries' in r for r in out['candidates'][0]['reasons'])


def test_plan_sizing_and_exit_dates(monkeypatch):
    import snipes as SN
    monkeypatch.setattr(SN, 'SIZED_STATUSES', ('READY', 'ARMED', 'ACT', 'STALK'))   # M2 gate is tested in test_core_audit_fixes; this checks the arithmetic
    p, _ = leader_panel()
    out = scan(p, capital=150000, risk_pct=1.0)
    c = out['candidates'][0]; pl = c['plan']
    assert out['session'] == '2026-10-23' and pl['timeStop']['date'] == '2026-10-28' and pl['maxHold']['date'] == '2026-10-30'
    assert pl['timeStop']['level'] == pytest.approx(pl['entry'] + 0.5 * pl['risk'], abs=0.011) and pl['timeStop']['day'] == 3 and pl['maxHold']['day'] == 5
    sz = pl['size']
    assert sz['shares'] == int(1500 // pl['risk']) and sz['binding'] == 'risk' and sz['riskRupees'] <= 1500
    half = scan(p, dict(state='NORMAL', daysSinceFlush=30), capital=150000, risk_pct=1.0)['candidates'][0]['plan']['size']
    assert half['shares'] == int(750 // pl['risk'])
    assert pl['optionalExit']['tested'] is False and pl['entryBasis'] == "buy-stop above today's high, next session" and pl['entryAlt'] == "today's close (not fillable after 18:00)" and pl['entryNextOpen'].startswith('next open')


def test_ranking_impulse_then_er60_then_rs63_then_theme_then_symbol():
    p, _ = leader_panel()
    out = scan(p)
    assert syms(out) == ['L07', 'L10', 'L09'] and [c['rank'] for c in out['candidates']] == [1, 2, 3]       # ER60 beats RS63 (L10/L09 rank higher on RS63)
    assert out['candidates'][0]['er60'] > out['candidates'][1]['er60'] > out['candidates'][2]['er60']
    mk = lambda s, er, rs, th=None, imp=None: dict(s=s, er60=er, rs63=rs, themeBreadth=th, impulseEr=imp)
    rows = [mk('B', 0.496, 90), mk('A', 0.504, 80), mk('C', 0.60, 70), mk('D', 0.504, 80, 55.0), mk('E', 0.504, 80, 55.0, 0.9), mk('F', 0.504, 80, 55.0, 0.9),
            mk('G', None, 99), mk('H', 0.50, 90, 40.0)]
    assert [r['s'] for r in sorted(rows, key=SN.rank_key)] == ['E', 'F', 'C', 'H', 'B', 'D', 'A', 'G']
    # W3b: inside a tier the prior impulse ER leads (E, F); then ER60 bucket: 0.504 and 0.496 share the 0.50 bucket, so RS63 decides (B 90, H 90 -> theme 40 beats none),
    # then theme (D 55 before A), symbol; missing ER60 sorts last
    assert SN.efficiency([1, 2, 3, 4, 5], 4) == 1.0 and SN.efficiency([1, 2, 1, 2, 1], 4) == 0.0 and SN.efficiency([1, 2], 4) is None
    rng = np.random.default_rng(3); c = list(100 + np.cumsum(rng.normal(0, 1, 80)))
    assert SN.efficiency(c, 60) == pytest.approx(focus_rank.path_linearity(c[-61:])['ratio'])


def test_theme_breadth_uses_themes_with_ten_or_more_liquid_members():
    p, _ = leader_panel()
    names = [f'L{j:02d}' for j in range(11)]
    out = scan(p, themes={s: 'BIG' for s in names})
    above = (p.close[-1] > RGM.sma_at(p.close, len(p.dates) - 1)).mean() * 100
    assert all(c['themeN'] == 11 and c['themeBreadth'] == pytest.approx(round(above, 1)) for c in out['candidates'])
    out = scan(p, themes={s: ('BIG' if i < 9 else 'SMALL') for i, s in enumerate(names)})
    assert all(c['themeBreadth'] is None for c in out['candidates']) and out['candidates'][0]['theme'] in ('BIG', 'SMALL')
    out = scan(p)
    assert any('theme map unavailable' in n for n in out['notes'])


def test_fail_closed_unknowns():
    p, fr = leader_panel()
    out = scan(p, dict(state='UNKNOWN', reason='only 120 sessions'))
    assert out['status'] == 'UNKNOWN' and out['sizeMultiplier'] == 0.0 and len(out['candidates']) == 3
    assert all(c['status'] == 'UNKNOWN' and c['plan'] is None and 'regime unknown' in c['unknown'][0] for c in out['candidates'])
    out = scan(p, surveillance=None)
    assert all(c['status'] == 'UNKNOWN' and 'surveillance' in c['unknown'][0] for c in out['candidates']) and out['unknownReasons']
    out = scan(p, None)
    assert out['regime']['state'] == 'UNKNOWN' and all(c['status'] == 'UNKNOWN' for c in out['candidates'])

    def nan_high(close, high, low, cols):
        high[-1, cols.index('L09')] = np.nan
    p2, _ = leader_panel(tweak=nan_high)
    unk = [c for c in scan(p2)['candidates'] if c['status'] == 'UNKNOWN']
    assert [c['s'] for c in unk] == ['L09'] and 'ADR20' in unk[0]['unknown'][0]
    # compute_snipes never raises: bad input is an UNKNOWN with the reason
    bad = SN.compute_snipes({k: v for k, v in fr.items() if k != 'low'}, etf=set())
    assert bad['status'] == 'UNKNOWN' and bad['candidates'] == [] and 'frames missing low' in bad['reason']
    assert SN.compute_snipes(fr, upto='2031-01-01', etf=set())['status'] == 'UNKNOWN'
    short = leader_frames(n=265)                                                      # 265 rows: enough for the scan (261) but not for the regime (271)
    out = SN.compute_snipes(short, etf=set(), surveillance=dict(lists={'ASM': [], 'GSM': []}), fno=set())
    assert out['regime']['state'] == 'UNKNOWN' and '271' in out['regime']['reason'] and out['status'] == 'UNKNOWN'
    assert len(out['candidates']) == 3 and all(c['status'] == 'UNKNOWN' for c in out['candidates'])     # listed, never ACT/STALK


def test_no_regime_state_empties_the_list():
    p, _ = leader_panel()
    for st in ('STRIKE', 'RECOVERY', 'NORMAL', 'FLUSH', 'UNKNOWN'):
        assert len(scan(p, dict(state=st, daysSinceFlush=2, reason='x'))['candidates']) == 3, st


def test_footprint_hook_is_a_no_op_until_the_later_wave(monkeypatch):
    assert SN.footprint('X', {}) is None
    p, _ = leader_panel()
    assert all('footprint' not in c for c in scan(p)['candidates'])
    seen = []
    monkeypatch.setattr(SN, 'footprint', lambda s, b: seen.append((s, sorted(b), len(b['close']))) or {'deliveryPct': 61})
    out = scan(p)
    assert {c['footprint']['deliveryPct'] for c in out['candidates']} == {61} and len(seen) == 3 and seen[0][1] == ['close', 'dates', 'high', 'low', 'turn']


def test_room_warning_helper():
    h = np.full(60, 100.0); h[30] = 104.0; h[29] = h[31] = 101.0                  # a 5-bar swing high at 104
    assert SN.first_supply(h, 100.5) == 104.0 and SN.first_supply(h, 104.0) is None
    assert SN.first_supply(h, 103.7) == 104.0                                     # 103.7 x 1.0025 = 103.96 < 104
    assert SN.first_supply(h, 103.9) is None                                      # 103.9 x 1.0025 = 104.16: the 0.25% buffer excludes it
    assert SN.first_supply(np.linspace(1, 2, 60), 1.5) is None                    # a rising line has no swing high


def test_production_lp_matches_the_reference_script_on_a_random_market():
    rng = np.random.default_rng(5); n, m = 300, 60
    drift = rng.normal(0.0008, 0.0015, m)
    close = 100 * np.cumprod(1 + drift + rng.normal(0, 0.015, (n, m)), axis=0)
    high = close * (1 + rng.uniform(0.004, 0.03, (n, m))); low = close * (1 - rng.uniform(0.004, 0.03, (n, m)))
    fr = _frames(close, high=high, low=low)
    p = RGM.panel(fr, etf=set(), max_rows=None); t = n - 1
    C, Hh, L, T = p.close, p.high, p.low, p.turn
    liq = (np.nanmedian(T[t - 19:t + 1], axis=0) >= 1000) & (C[t] >= 20) & p.notetf       # --- reference lines 26-47 for one day
    r1 = np.vstack([np.full(m, np.nan), C[1:] / C[:-1] - 1])
    ok = liq & ~np.isnan(C[t - 260]); ok &= ~(np.nanmax(np.abs(r1[t - 250:t + 1]), axis=0) > 0.215)

    def pct(x, mask):
        out = np.full(m, np.nan); v = x[mask]; o = np.argsort(np.argsort(v)); out[mask] = o / (len(v) - 1) * 100; return out
    rs63, rs5 = pct(C[t] / C[t - 63] - 1, ok), pct(C[t] / C[t - 5] - 1, ok)
    s50, s50p = np.nanmean(C[t - 49:t + 1], axis=0), np.nanmean(C[t - 59:t - 9], axis=0)
    lp = ok & (rs63 >= 70) & (rs5 <= 50) & (C[t] > s50) & (s50 > s50p)
    adr_ref = np.nanmean(Hh[t - 20:t] - L[t - 20:t], axis=0)
    ref = {}
    for j in np.where(lp)[0]:
        e, s = C[t, j], np.nanmin(L[t - 4:t + 1, j])
        if e - s > 0 and e - s >= 0.5 * adr_ref[j]: ref[str(p.syms[j])] = (e, s)
    out = scan(p)
    lp_set = {str(p.syms[j]) for j in np.where(lp)[0]}
    assert len(ref) >= 2 and ref.keys() <= lp_set
    assert set(syms(out)) == set(ref)                                                     # same selection as the verified script
    assert {b['s'] for b in out['blocked']} == lp_set - set(ref)                          # the rest failed the stop floor, nothing else
    assert all('ADR floor' in b['reasons'][0] or 'no stop distance' in b['reasons'][0] for b in out['blocked'])
    for c in out['candidates']:
        e, s = ref[c['s']]
        j = list(p.syms).index(c['s'])
        h_val = float(Hh[t, j])
        expected_entry = round(max(h_val * 1.001, h_val + 0.05), 2)
        assert c['plan']['entry'] == pytest.approx(expected_entry, abs=0.006) and c['px'] == pytest.approx(e, abs=0.006) and c['plan']['stop'] == pytest.approx(s, abs=0.006)


# ------------------------------------------------------------------ ledger
ENTRY, STOP = 100.0, 96.0          # risk 4


def bars(hi, lo, cl):
    return np.array(hi, float), np.array(lo, float), np.array(cl, float)


def test_ledger_stop_first_when_the_same_bar_also_rallies():
    r = SL.resolve_trade(ENTRY, STOP, *bars([110, 112], [95.5, 99], [108, 111]))
    assert (r['exit'], r['day'], r['price']) == ('stop', 1, 96.0)
    assert r['grossR'] == -1.0 and r['costR'] == pytest.approx((0.001 * 100 + 0.0015 * 96) / 4, abs=1e-4) and r['netR'] == pytest.approx(-1.061, abs=1e-4)
    r = SL.resolve_trade(ENTRY, STOP, *bars([101, 102, 107], [99, 99, 95], [100.5, 101, 101.5]))     # day 3 touches the stop AND closes under +0.5R: stop wins
    assert r['exit'] == 'stop' and r['day'] == 3


def test_ledger_time_stop_at_day_3_close_below_half_r():
    r = SL.resolve_trade(ENTRY, STOP, *bars([102, 102, 103, 106, 108], [99, 98, 99, 100, 101], [101, 100.5, 101.9, 105, 107]))
    assert (r['exit'], r['day'], r['price']) == ('time3', 3, 101.9)
    assert r['grossR'] == pytest.approx(0.475, abs=1e-4) and r['netR'] == pytest.approx(0.475 - (0.1 + 0.0015 * 101.9) / 4, abs=1e-4)
    r = SL.resolve_trade(ENTRY, STOP, *bars([102, 102, 103, 106, 108], [99, 98, 99, 100, 101], [101, 100.5, 102.0, 105, 107]))        # exactly +0.5R is not "below"
    assert r['exit'] == 'day5'


def test_ledger_day5_close_and_costs():
    r = SL.resolve_trade(ENTRY, STOP, *bars([103, 104, 105, 107, 108], [99, 99, 100, 101, 103], [102, 103, 103, 106, 107]))
    assert (r['exit'], r['day'], r['price']) == ('day5', 5, 107.0)
    assert r['grossR'] == pytest.approx(1.75) and r['costR'] == pytest.approx((0.001 * 100 + 0.0015 * 107) / 4, abs=1e-4)
    assert r['netR'] == pytest.approx(1.75 - (0.1 + 0.1605) / 4, abs=1e-4)          # the reference formula: (x-e)/r - (0.001e + 0.0015x)/r


def test_ledger_pending_until_the_bars_exist_and_void_on_a_price_break():
    assert SL.resolve_trade(ENTRY, STOP, *bars([102, 103], [99, 99], [101, 102])) is None             # 2 bars, no stop: undecided
    assert SL.resolve_trade(ENTRY, STOP, *bars([102, 103, 104, 105], [99, 99, 100, 101], [101, 102, 103, 104])) is None
    assert SL.resolve_trade(ENTRY, STOP, *bars([102, 103], [99, 95], [101, 98]))['exit'] == 'stop'    # a stop is final as soon as it prints
    assert SL.resolve_trade(ENTRY, STOP, *bars([], [], [])) is None
    assert 'void' in SL.resolve_trade(ENTRY, STOP, *bars([101, 52], [99, 49], [100.5, 50]))          # 1:2 split on day 2
    assert 'void' in SL.resolve_trade(ENTRY, ENTRY, *bars([101], [99], [100]))
    nan = np.nan
    r = SL.resolve_trade(ENTRY, STOP, *bars([102, 103, 104, 106, 108], [99, 99, 99, 100, 101], [101, 102, nan, 105, 107]))   # missing day-3 close cannot bypass the time stop
    assert r['void'] == 'no day-3 close'
    assert 'void' in SL.resolve_trade(ENTRY, STOP, *bars([104] * 5, [99] * 5, [103, 103, 103, 103, nan]))     # day-3 close >= +0.5R, then no day-5 close


def test_score_record_carries_the_hold5_reference_outcome():
    rec = dict(entry=ENTRY, stop=STOP)
    o = SL.score_record(rec, ['d1', 'd2', 'd3', 'd4', 'd5'], *bars([102, 102, 103, 106, 108], [99, 98, 99, 100, 101], [101, 100.5, 101.0, 105, 108]))
    assert o['exit'] == 'time3' and o['date'] == 'd3' and o['hold5Exit'] == 'day5' and o['hold5NetR'] > o['netR']
    o = SL.score_record(rec, ['d1', 'd2', 'd3'], *bars([102, 102, 103], [99, 98, 99], [101, 100.5, 101.0]))
    assert o['exit'] == 'time3' and o['hold5NetR'] is None            # day 5 not printed yet: filled in by a later pass
    assert SL.score_record(rec, ['d1', 'd2'], *bars([102, 102], [99, 98], [101, 100.5])) is None


def _snipes(session, names, state='STRIKE', status='ACT'):
    cands = [dict(s=s, tag='LEADER_PULLBACK', status=status, rank=i, sizeMultiplier=1.0, adrPct=3.0, rs63=85.0, rs5=30.0, er60=0.5,
                  plan=dict(entry=ENTRY, stop=STOP, risk=4.0, timeStop=dict(date='x'), maxHold=dict(date='y'))) for i, s in enumerate(names, 1)]
    cands.append(dict(s='NOPLAN', status='UNKNOWN', rank=None, plan=None, unknown=['x']))
    return dict(session=session, regime=dict(state=state, daysSinceFlush=1), candidates=cands)


def test_ledger_append_is_idempotent_and_skips_unknown(tmp_path):
    path = str(tmp_path / 'l.jsonl')
    a = SL.append_session(_snipes('2026-10-20', ['AAA', 'BBB']), path)
    assert (a['added'], a['existing'], a['skippedNoPlan']) == (2, 0, 1)
    before = open(path, encoding='utf-8').read()
    b = SL.append_session(_snipes('2026-10-20', ['AAA', 'BBB']), path)
    assert (b['added'], b['existing']) == (0, 2) and open(path, encoding='utf-8').read() == before
    c = SL.append_session(_snipes('2026-10-20', ['AAA', 'CCC']), path)
    assert (c['added'], c['existing']) == (1, 1)
    d = SL.append_session(_snipes('2026-10-21', ['AAA']), path)
    recs = SL.read(path)
    assert d['added'] == 1 and len(recs) == 4 and len({(r['session'], r['symbol']) for r in recs}) == 4
    r0 = recs[0]
    assert (r0['state'], r0['status'], r0['rank'], r0['entry'], r0['stop'], r0['outcome'], r0['fresh'], r0['v']) == ('STRIKE', 'ACT', 1, 100.0, 96.0, None, True, 1)


def test_ledger_fresh_flag_needs_five_sessions_between_entries(tmp_path):
    path = str(tmp_path / 'l.jsonl'); cal = _dates(12)
    for i in (1, 2, 3, 5, 6, 8):
        SL.append_session(_snipes(cal[i], ['AAA']), path, cal)
    fresh = {r['session']: r['fresh'] for r in SL.read(path)}
    assert [fresh[cal[i]] for i in (1, 2, 3, 5, 6, 8)] == [True, False, False, False, True, False]      # 1 -> 6 is 5 sessions; 8 is 2 after 6


def test_ledger_resolve_pending_from_frames(tmp_path):
    path = str(tmp_path / 'l.jsonl'); dates = _dates(10)
    SL.append_session(_snipes(dates[2], ['AAA', 'BBB']), path, dates)
    cl = np.full((10, 2), 101.0); hi = cl + 2; lo = cl - 2
    lo[4, 1] = 90.0                                      # BBB trades through the stop on day 2 (row 4)
    fr = _frames(cl, high=hi, low=lo, cols=['AAA', 'BBB'], dates=dates)
    part = {k: v.iloc[:5] for k, v in fr.items()}        # bars through day 2 only
    r1 = SL.resolve_pending(part, path)
    recs = {r['symbol']: r for r in SL.read(path)}
    assert recs['AAA']['outcome'] is None and recs['BBB']['outcome']['exit'] == 'stop' and recs['BBB']['outcome']['date'] == dates[4]
    assert r1['resolved'] == 1 and r1['pending'] == 1
    r2 = SL.resolve_pending(fr, path)
    recs = {r['symbol']: r for r in SL.read(path)}
    assert recs['AAA']['outcome']['exit'] == 'time3' and recs['AAA']['outcome']['day'] == 3 and recs['AAA']['outcome']['hold5NetR'] is not None
    assert r2['resolved'] == 1 and r2['pending'] == 0
    assert SL.resolve_pending(fr, path)['resolved'] == 0         # nothing left to do, file unchanged
    # the ledger is the only thing that rewrote the file; no stray temp file is left behind
    assert not os.path.exists(path + '.tmp')


def _led(path, rows):
    SL._write(path, [dict(v=1, session=s, symbol=f'S{i}', tag='LEADER_PULLBACK', state=st, daysSinceFlush=1, status='ACT', rank=i, sizeMultiplier=1.0,
                          entry=100.0, stop=96.0, risk=4.0, fresh=fr, outcome=(None if r is None else dict(rule='time3_0.5R', exit='day5', day=5, date=s, price=1, grossR=r, costR=0.0, netR=r, hold5NetR=r, hold5Exit='day5')))
                     for i, (s, st, r, fr) in enumerate(rows)])


def test_summary_windows_ci_and_brake(tmp_path):
    path, out = str(tmp_path / 'l.jsonl'), str(tmp_path / 's.json')
    dates = _dates(30, '2026-10-02')
    rows = [(dates[i // 2], 'STRIKE', (0.6 if i % 3 else -1.0) - 0.05, True) for i in range(60)]        # 60 STRIKE trades on 30 sessions
    rows += [(dates[i], 'NORMAL', 0.1, True) for i in range(12)] + [(dates[5], 'STRIKE', 9.0, False), (dates[6], 'FLUSH', None, True)]
    _led(path, rows)
    s = SL.summarize(path, out, asof=dates[-1])
    st = s['byState']['STRIKE']
    assert st['all']['n'] == 60 and st['last40']['n'] == 40 and st['last20']['n'] == 20            # the fresh=False 9.0R record is not counted
    last20 = [r[2] for r in rows[:60]][-20:]
    assert st['last20']['meanR'] == pytest.approx(np.mean(last20), abs=1e-3) and st['all']['meanR'] < 0.6
    lo, hi = st['all']['ci95']
    assert lo < st['all']['meanR'] < hi and SL.summarize(path, out, asof=dates[-1])['byState']['STRIKE']['all']['ci95'] == [lo, hi]    # seeded: reproducible
    assert s['byState']['NORMAL']['all']['n'] == 12 and s['byState']['FLUSH']['all']['n'] == 0 and s['byState']['FLUSH']['pending'] == 1
    assert s['byState']['ALL']['all']['n'] == 72 and s['repeats'] == 1 and s['counted'] == 72
    assert s['brake']['active'] is False and s['brake']['strikeMultiplier'] == 1.0            # last 40 average positive
    assert json.load(open(out, encoding='utf-8'))['asof'] == dates[-1] and s['curve']['STRIKE'][-1][0] == dates[29]
    neg = [(dates[i // 2], 'STRIKE', -0.3, True) for i in range(30)]
    _led(path, neg)
    b = SL.summarize(path, out)['brake']
    assert b['active'] is True and b['strikeMultiplier'] == 0.5 and b['n'] == 30 and b['meanR'] == -0.3
    _led(path, neg[:19])
    b = SL.summarize(path, out)['brake']
    assert b['active'] is False and b['strikeMultiplier'] == 1.0 and 'need 20' in b['reason']
    _led(path, [])
    e = SL.summarize(path, out)
    assert e['byState']['STRIKE']['all']['n'] == 0 and e['asof'] is None and e['brake']['strikeMultiplier'] == 1.0


def test_summary_ci_is_a_date_bootstrap():
    rs = [1.0, 1.0, 1.0, -1.0, -1.0, -1.0]; dts = ['a', 'a', 'a', 'b', 'b', 'b']
    assert SL._boot_ci(rs, dts) is None                                  # two dates: not enough to bootstrap
    rs += [0.5, 0.5, 0.5]; dts += ['c'] * 3
    lo, hi = SL._boot_ci(rs, dts)
    assert lo <= 1 / 6 <= hi and lo < hi and -1.0 <= lo and hi <= 1.0
    assert SL._boot_ci(rs[:4], dts[:4]) is None


def test_backfill_replays_the_engine_and_is_idempotent(tmp_path):
    fr = leader_frames()
    d = list(fr['close'].index); path = str(tmp_path / 'l.jsonl')
    first = SL.backfill(d[-3], d[-1], frames=fr, path=path, etf=set())
    recs = SL.read(path)
    assert first['sessions'] == 3 and first['added'] == len(recs) > 0 and {r['session'] for r in recs} <= set(d[-3:])
    assert all(r['state'] in ('STRIKE', 'RECOVERY', 'NORMAL', 'FLUSH') for r in recs)
    assert all(r['outcome'] is None for r in recs if r['session'] == d[-1])                                     # no later bars: pending
    assert [r['fresh'] for r in recs if r['symbol'] == 'L07'] == [True, False, False]                           # the cooldown follows the replayed calendar
    again = SL.backfill(d[-3], d[-1], frames=fr, path=path, etf=set())
    assert again['added'] == 0 and len(SL.read(path)) == len(recs)


def test_cli_session_mismatch_and_missing_block_exit_nonzero(tmp_path):
    f = tmp_path / 'setups.json'; f.write_text(json.dumps(dict(session='2026-10-20')), encoding='utf-8')
    assert SL.main(['--session', '2026-10-21', '--setups', str(f), '--ledger', str(tmp_path / 'l.jsonl'), '--summary', str(tmp_path / 's.json')]) == 1
    assert SL.main(['--session', '2026-10-20', '--setups', str(f), '--ledger', str(tmp_path / 'l.jsonl'), '--summary', str(tmp_path / 's.json')]) == 1
    summ = dict(asof='2026-10-20', byState={})
    f.write_text(json.dumps(dict(session='2026-10-20', stocks={})), encoding='utf-8')
    assert SL._patch_setups(str(f), summ) is True and json.load(open(f, encoding='utf-8'))['ledgerSummary'] == summ
    assert SL._patch_setups(str(f), dict(asof='2026-10-21')) is False


# ------------------------------------------------------------------ wiring
@pytest.mark.parametrize('name', ['regime.py', 'snipes.py', 'snipe_ledger.py', 'build_setups.py', 'build_monitor.py', 'refresh_all.py'])
def test_touched_files_compile(name, tmp_path):
    py_compile.compile(os.path.join(H, name), cfile=str(tmp_path / 'x.pyc'), doraise=True)


def test_wiring_is_marked_and_non_fatal():
    read = lambda n: open(os.path.join(H, n), encoding='utf-8').read()
    bs, bm, ra = read('build_setups.py'), read('build_monitor.py'), read('refresh_all.py')
    assert '# W3' in bs and "out['snipes']" in bs and "out['regime']" in bs and "selectionV1" in bs and 'ledgerSummary' in bs
    assert '# W3' in bm and 'compute_regime' in bm and 'regimeLabel' in bm
    assert '# W3' in ra and 'snipe_ledger.py' in ra and 'snipe ledger not updated' in ra


def test_snipes_payload_is_plain_json_after_jsonable():
    p, _ = leader_panel()
    out = SN.jsonable(scan(p))
    assert json.loads(json.dumps(out))['candidates'][0]['s'] == out['candidates'][0]['s']


def test_exit_dates_use_the_session_calendar_then_holidays_then_weekdays():
    cal = ['2025-10-01', '2025-10-03', '2025-10-06', '2025-10-07', '2025-10-08', '2025-10-09', '2025-10-10']     # 10-02 closed: only the calendar knows
    assert SN.session_after('2025-10-01', 3, cal) == ('2025-10-07', None)
    assert SN.session_after('2025-10-01', 5, cal) == ('2025-10-09', None)
    d, note = SN.session_after('2025-10-08', 5, cal)                       # runs past the calendar into 2025: no holiday list for 2025 -> weekdays, flagged
    assert d == '2025-10-15' and '2025' in note
    assert SN.session_after('2026-10-23', 3) == ('2026-10-28', None) and SN.session_after('2026-10-23', 5) == ('2026-10-30', None)    # 2026 list exists
    assert SN.session_after('2026-10-16', 2) == ('2026-10-21', None)       # 2026-10-20 is a holiday in the file
    d, note = SN.session_after('2026-12-31', 3)
    assert d == '2027-01-05' and '2027' in note        # Thu 31 Dec +3 weekdays
    p, _ = leader_panel(n=300)
    out = SN.scan(p, 296, STRIKE, surveillance=dict(lists={'ASM': [], 'GSM': []}), fno=set())          # a replay row (complete artifact: lists={} fails closed to UNKNOWN, no plan): the next sessions are in the panel
    assert out['candidates'] and all(c['plan']['timeStop']['date'] == p.dates[299] and c['plan']['maxHold']['date'] is not None for c in out['candidates'])


def test_sizing_brake_and_ui_read_the_same_summary_file():
    """Round 3 brake truth: build_setups (SNP.load_ledger_summary -> brake_from_summary) and the UI read one file,
    web/public/data/snipe_ledger_summary.json. setups.json snipes.brake is the brake that sized the cards; the UI shows it."""
    import json, os
    ui = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(SN.__file__)), '..', 'public', 'data', 'snipe_ledger_summary.json'))
    assert os.path.normpath(SN.SUMMARY_PATH) == ui
    summary = json.load(open(ui, encoding='utf-8'))
    assert SN.load_ledger_summary() == summary
    assert SN.brake_from_summary(summary)[1] == summary.get('brake')

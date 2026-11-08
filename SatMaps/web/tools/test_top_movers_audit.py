"""Unit and integration tests for top_movers_audit.py (Job C, Spec Part 4).

Covers:
- Anti-operator gates (20d turnover, 20d trades, BE/BZ missing dq, 60d circuit lock, wick noise, ret/adr).
- Catalyst attribution (EARNINGS_SURPRISE, ORDER_OR_CAPEX, INSTITUTIONAL_DEAL, INSIDER_PROMOTER_BUY, FNO_LONG_SQUEEZE, THEME_WAVE, UNANNOUNCED_INST_ACCUMULATION).
- T-1 hindcast engine (all 6 buckets: CAUGHT_ON_T_MINUS_1, OVERNIGHT_NEWS_SHOCK, MISSED_SILENT_ACCUM_COIL, MISSED_DEEP_RUBBER_BAND, MISSED_NEAR_THRESHOLD, OTHER_UNCLASSIFIED).
- Candidate archive serialization and retrieval.
- Strict no-lookahead verification (appending future bars leaves past results unchanged).
- Real data integration test on session 2026-10-26.
"""
from __future__ import annotations

import os
import sys
import tempfile
import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import top_movers_audit as TMA


class MockBar:
    def __init__(self, o=100.0, h=105.0, l=99.0, c=104.0, prev=100.0, avg=102.0, qty=100000.0, turn=1500.0, trades=2500.0, dq=50000.0):
        self.o, self.h, self.l, self.c, self.prev, self.avg = o, h, l, c, prev, avg
        self.qty, self.turn, self.trades, self.dq = qty, turn, trades, dq


class MockStockData:
    def __init__(self, sym: str, bars: list, adr_pct: float = 3.0):
        self.sym = sym
        self.bars = bars
        self.ret = [((b.c / b.prev - 1.0) * 100.0) if (b and b.prev and b.c) else None for b in bars]
        self.tv = [b.turn if b else None for b in bars]
        self.trd = [b.trades if b else None for b in bars]
        self._adr = adr_pct
        self._fp = {}

    def adr(self, i: int):
        return self._adr

    def fp(self, i: int):
        if i not in self._fp:
            self._fp[i] = {
                'dvz': 1.0,
                'tz': 1.0,
                'class': 'QUIET',
            }
        return self._fp[i]

    def chain(self):
        c = [b.c for b in self.bars if b]
        return (c, c)


class MockCtx:
    def __init__(self, dates: list[str], S: dict, liquid: list[str], tax: dict = None):
        self.dates = dates
        self.N = len(dates)
        self.i = self.N - 1
        self.session = dates[-1]
        self.S = S
        self.liquid = liquid
        self.tax = tax or {}


# ---------------------------------------------------------------- Anti-operator gate tests
def test_anti_operator_synthetic_pass():
    """Stock meeting all anti-operator gates qualifies as top mover."""
    bars = [MockBar(turn=1200.0, trades=3000.0) for _ in range(30)]
    # Day 29: ret = 6.0% (106 / 100 - 1), ADR = 3.0% -> ret_adr = 2.0 >= 1.75
    bars[-1] = MockBar(o=100.0, h=106.5, l=99.5, c=106.0, prev=100.0, turn=2000.0, trades=4000.0, dq=70000.0)
    sd = MockStockData('GOODSTOCK', bars, adr_pct=3.0)
    ctx = MockCtx(['2026-10-01' for _ in range(30)], {'GOODSTOCK': sd}, ['GOODSTOCK'])

    ok, stats = TMA.check_anti_operator_gates(sd, 29, ctx)
    assert ok is True
    assert stats['pass_gates'] is True
    assert stats['ret_pct'] == 6.0
    assert stats['ret_adr'] == 2.0
    assert stats['med_turnover_lacs'] == 1200.0
    assert stats['med_trades'] == 3000


def test_anti_operator_fails_on_turnover_floor():
    """Stock with median turnover < ₹10 Cr (1,000 Lacs) is rejected."""
    bars = [MockBar(turn=500.0, trades=3000.0) for _ in range(30)]
    bars[-1] = MockBar(o=100.0, h=106.0, l=99.5, c=106.0, prev=100.0, turn=5000.0)  # today spike doesn't rescue
    sd = MockStockData('THINSTOCK', bars, adr_pct=3.0)
    ctx = MockCtx(['2026-10-01' for _ in range(30)], {'THINSTOCK': sd}, ['THINSTOCK'])

    ok, stats = TMA.check_anti_operator_gates(sd, 29, ctx)
    assert ok is False
    assert 'below_1000L' in stats['reject_reason']


def test_anti_operator_fails_on_trades_floor():
    """Stock with median trades < 2,000 trades/day is rejected (kills operator corners)."""
    bars = [MockBar(turn=2500.0, trades=800.0) for _ in range(30)]
    bars[-1] = MockBar(o=100.0, h=106.0, l=99.5, c=106.0, prev=100.0)
    sd = MockStockData('OPERATORCORNER', bars, adr_pct=3.0)
    ctx = MockCtx(['2026-10-01' for _ in range(30)], {'OPERATORCORNER': sd}, ['OPERATORCORNER'])

    ok, stats = TMA.check_anti_operator_gates(sd, 29, ctx)
    assert ok is False
    assert 'below_2000' in stats['reject_reason']


def test_anti_operator_fails_on_missing_dq_or_be_series():
    """BE/BZ trade-to-trade series where dq is None are excluded."""
    bars = [MockBar(turn=2000.0, trades=3000.0) for _ in range(30)]
    bars[-1] = MockBar(o=100.0, h=106.0, l=99.5, c=106.0, prev=100.0, dq=None)
    sd = MockStockData('BESTOCK', bars, adr_pct=3.0)
    ctx = MockCtx(['2026-10-01' for _ in range(30)], {'BESTOCK': sd}, ['BESTOCK'])

    ok, stats = TMA.check_anti_operator_gates(sd, 29, ctx)
    assert ok is False
    assert stats['reject_reason'] == 'missing_dq_or_trade_to_trade_series'


def test_anti_operator_fails_on_circuit_locks():
    """Stock with >= 3 circuit locked sessions (h == l and h > 0) in last 60 sessions is excluded."""
    bars = [MockBar(turn=2000.0, trades=3000.0) for _ in range(65)]
    # Add 3 circuit locked bars
    bars[10] = MockBar(o=100.0, h=100.0, l=100.0, c=100.0, prev=95.0)
    bars[20] = MockBar(o=105.0, h=105.0, l=105.0, c=105.0, prev=100.0)
    bars[30] = MockBar(o=110.0, h=110.0, l=110.0, c=110.0, prev=105.0)
    bars[-1] = MockBar(o=100.0, h=106.0, l=99.5, c=106.0, prev=100.0)
    sd = MockStockData('CIRCUITPUMP', bars, adr_pct=3.0)
    ctx = MockCtx(['2026-10-01' for _ in range(65)], {'CIRCUITPUMP': sd}, ['CIRCUITPUMP'])

    ok, stats = TMA.check_anti_operator_gates(sd, 64, ctx)
    assert ok is False
    assert stats['circuit_count_60d'] == 3
    assert 'circuit_locked_3_times_in_60d' in stats['reject_reason']


def test_anti_operator_fails_on_excessive_wick_noise():
    """Stock with wick noise >= 0.78 is rejected as too noisy/hair-trigger."""
    bars = []
    # Create 30 bars with long shadows and tiny body: range = 10, body = 1 -> wick share = 0.90
    for _ in range(30):
        bars.append(MockBar(o=100.0, h=108.0, l=98.0, c=101.0, turn=2000.0, trades=3000.0))
    bars[-1] = MockBar(o=100.0, h=108.0, l=98.0, c=106.0, prev=100.0, turn=2000.0, trades=3000.0)
    sd = MockStockData('WICKYSTOCK', bars, adr_pct=3.0)
    ctx = MockCtx(['2026-10-01' for _ in range(30)], {'WICKYSTOCK': sd}, ['WICKYSTOCK'])

    ok, stats = TMA.check_anti_operator_gates(sd, 29, ctx)
    assert ok is False
    assert stats['wick_noise'] >= 0.78
    assert 'exceeds_0.78' in stats['reject_reason']


def test_anti_operator_fails_on_ret_or_ret_adr_threshold():
    """Stock requires ret >= 4.0% AND ret_adr >= 1.75."""
    bars = [MockBar(turn=2000.0, trades=3000.0) for _ in range(30)]
    # ret = 3.5% (< 4.0%), adr = 2.0% -> ret_adr = 1.75
    bars[-1] = MockBar(o=100.0, h=104.0, l=99.5, c=103.5, prev=100.0)
    sd1 = MockStockData('LOWRET', bars, adr_pct=2.0)
    ctx1 = MockCtx(['2026-10-01' for _ in range(30)], {'LOWRET': sd1}, ['LOWRET'])
    ok1, stats1 = TMA.check_anti_operator_gates(sd1, 29, ctx1)
    assert ok1 is False
    assert 'below_4%' in stats1['reject_reason']

    # ret = 5.0% (>= 4.0%), adr = 4.0% -> ret_adr = 1.25 (< 1.75)
    bars2 = [MockBar(turn=2000.0, trades=3000.0) for _ in range(30)]
    bars2[-1] = MockBar(o=100.0, h=106.0, l=99.5, c=105.0, prev=100.0)
    sd2 = MockStockData('LOWRADR', bars2, adr_pct=4.0)
    ctx2 = MockCtx(['2026-10-01' for _ in range(30)], {'LOWRADR': sd2}, ['LOWRADR'])
    ok2, stats2 = TMA.check_anti_operator_gates(sd2, 29, ctx2)
    assert ok2 is False
    assert 'below_1.75' in stats2['reject_reason']


# ---------------------------------------------------------------- Catalyst join tests
def test_catalyst_join_all_types():
    """Synthetic test verifying all catalyst types: earnings, order, deal, insider, fno, theme wave, unannounced tape."""
    dates = ['2026-10-21', '2026-10-22', '2026-10-23', '2026-10-26']
    bars = [MockBar(turn=2000.0, trades=3000.0) for _ in dates]
    sd = MockStockData('TESTSYM', bars, adr_pct=3.0)
    ctx = MockCtx(dates, {'TESTSYM': sd}, ['TESTSYM'], tax={'TESTSYM': {'sub': 'Aerospace'}})

    feeds = {
        'earnings': {
            'TESTSYM': [{'filing_day': '2026-10-24', 'quarter_label': 'Q2 FY27', 'revenue_yoy': 25.0, 'eps_yoy': 35.0, 'quality': 'HIGH'}]
        },
        'announcements': {
            'TESTSYM': [{'date': '2026-10-26', 'ts': '2026-10-26T11:00:00', 'category': 'Bagging/Receiving of orders/contracts', 'subject': 'Won defense order'}]
        },
        'deals': {
            'TESTSYM': [{'date': '2026-10-23', 'client_class': 'MF', 'value_cr': 45.0, 'client': 'HDFC Mutual Fund'}]
        },
        'insider': {
            'TESTSYM': [{'filed_date': '2026-10-26', 'person_name': 'Promoter Group', 'is_promoter': True, 'value': 5000000.0}]
        },
        'fo_oi': {
            'TESTSYM': [
                {'date': f'2026-10-{k:02d}', 'oi_chg_pct': float(k % 5)} for k in range(1, 15)
            ] + [{'date': '2026-10-26', 'oi_chg_pct': 25.0}]
        },
    }
    wave_themes = {'Aerospace': ['TESTSYM', 'PEER1', 'PEER2']}

    cats = TMA.join_catalysts('TESTSYM', 3, ctx, feeds, wave_themes)
    cat_types = {c['type'] for c in cats}
    assert 'EARNINGS_SURPRISE' in cat_types
    assert 'ORDER_OR_CAPEX' in cat_types
    assert 'INSTITUTIONAL_DEAL' in cat_types
    assert 'INSIDER_PROMOTER_BUY' in cat_types
    assert 'FNO_LONG_SQUEEZE' in cat_types
    assert 'THEME_WAVE' in cat_types


def test_catalyst_unannounced_tape_accumulation():
    """Pure tape buying (dvz >= 2.0, tz >= 1.2) triggers UNANNOUNCED_INST_ACCUMULATION when no public filings exist."""
    dates = ['2026-10-23', '2026-10-26']
    bars = [MockBar(turn=2000.0, trades=3000.0) for _ in dates]
    sd = MockStockData('TAPESTOCK', bars, adr_pct=3.0)
    sd._fp[1] = {'dvz': 2.5, 'tz': 1.8, 'class': 'ACCUMULATION'}
    ctx = MockCtx(dates, {'TAPESTOCK': sd}, ['TAPESTOCK'])

    feeds = {'earnings': {}, 'announcements': {}, 'deals': {}, 'insider': {}, 'fo_oi': {}}
    cats = TMA.join_catalysts('TAPESTOCK', 1, ctx, feeds, {})
    assert len(cats) == 1
    assert cats[0]['type'] == 'UNANNOUNCED_INST_ACCUMULATION'
    assert cats[0]['dvz'] == 2.5
    assert cats[0]['tz'] == 1.8


# ---------------------------------------------------------------- T-1 Hindcast classification tests
def test_hindcast_caught_on_t_minus_1():
    """Stock in T-1 candidate archive is classified as CAUGHT_ON_T_MINUS_1."""
    ctx = MockCtx(['2026-10-23', '2026-10-26'], {}, [])
    feeds = {'earnings': {}, 'announcements': {}}
    t1_cands = {'SSWL', 'CYIENT'}

    res = TMA.hindcast_top_mover('SSWL', 1, ctx, feeds, t1_cands, None, {})
    assert res['bucket'] == 'CAUGHT_ON_T_MINUS_1'
    assert 'candidate lists' in res['reason']


def test_hindcast_overnight_filing():
    """Results filed after T-1 close classify as OVERNIGHT_FILING (the old OVERNIGHT_NEWS_SHOCK is now the sum of the two filing buckets)."""
    ctx = MockCtx(['2026-10-23', '2026-10-26'], {}, [])
    feeds = {
        'earnings': {
            'DRREDDY': [{'filing_day': '2026-10-23', 'timing': 'After', 'nse_filed_at': '2026-10-23T17:29:45', 'quarter_label': 'Q2 FY27'}]
        },
        'announcements': {},
    }
    res = TMA.hindcast_top_mover('DRREDDY', 1, ctx, feeds, set(), None, {})
    assert res['bucket'] == 'OVERNIGHT_FILING'
    assert 'DELAYED_EP' in res['reason']


def test_hindcast_missed_deep_rubber_band():
    """Stock with >= 3 consecutive lower closes on T-1 is classified as MISSED_DEEP_RUBBER_BAND."""
    # 5 bars with declining closes: 105, 104, 103, 102, 101 on T-1 (index 4)
    bars = [
        MockBar(c=105.0),
        MockBar(c=104.0),
        MockBar(c=103.0),
        MockBar(c=102.0),
        MockBar(c=101.0),
        MockBar(c=108.0),  # day T bounce
    ]
    sd = MockStockData('WASHOUT', bars)
    ctx = MockCtx(['2026-10-20', '2026-10-21', '2026-10-22', '2026-10-23', '2026-10-24', '2026-10-26'], {'WASHOUT': sd}, ['WASHOUT'])
    feeds = {'earnings': {}, 'announcements': {}}

    res = TMA.hindcast_top_mover('WASHOUT', 5, ctx, feeds, set(), None, {})
    assert res['bucket'] == 'MISSED_DEEP_RUBBER_BAND'
    assert 'down days into support' in res['reason']


def test_hindcast_missed_silent_accum_coil():
    """Stock with tight coil (<= 1.1 ADR), positive delivery, but sub-70 RS63 classifies as MISSED_SILENT_ACCUM_COIL."""
    bars = [MockBar(o=100.0, h=101.0, l=99.5, c=100.5, turn=1500.0, trades=2500.0) for _ in range(30)]
    sd = MockStockData('COILSTOCK', bars)
    sd._fp[28] = {'dvz': 1.5}
    ctx = MockCtx([f'2026-10-{k:02d}' for k in range(1, 31)], {'COILSTOCK': sd}, ['COILSTOCK'])
    feeds = {'earnings': {}, 'announcements': {}}
    lp_cache = {
        'sym_to_col': {'COILSTOCK': 0},
        'p63_arr': np.array([58.0]),
        'p5_arr': np.array([35.0]),
        's50_arr': np.array([98.0]),
        's50p_arr': np.array([97.0]),
        'C_prev': np.array([100.5]),
    }

    res = TMA.hindcast_top_mover('COILSTOCK', 29, ctx, feeds, set(), None, lp_cache)
    assert res['bucket'] == 'MISSED_SILENT_ACCUM_COIL'
    assert res['miss_gate'] == 'rs63_min'
    assert res['miss_distance'] == 12.0


def test_hindcast_missed_near_threshold():
    """Stock missing exactly one LP gate by < 10% is classified as MISSED_NEAR_THRESHOLD."""
    bars = [MockBar(turn=2000.0, trades=3000.0) for _ in range(30)]
    sd = MockStockData('NEARLP', bars)
    ctx = MockCtx([f'2026-10-{k:02d}' for k in range(1, 31)], {'NEARLP': sd}, ['NEARLP'])
    feeds = {'earnings': {}, 'announcements': {}}

    class MockPanel:
        dates = [f'2026-10-{k:02d}' for k in range(1, 30)]
        low = np.full((35, 1), 95.0)

    lp_cache = {
        'sym_to_col': {'NEARLP': 0},
        'p63_arr': np.array([66.5]),  # 66.5 vs 70.0 -> 3.5 miss = 5.0% < 10%
        'p5_arr': np.array([40.0]),   # passes (<= 50)
        's50_arr': np.array([98.0]),  # passes (100.5 > 98.0)
        's50p_arr': np.array([97.0]), # passes (98.0 > 97.0)
        'C_prev': np.array([100.5]),
    }

    res = TMA.hindcast_top_mover('NEARLP', 29, ctx, feeds, set(), MockPanel(), lp_cache)
    assert res['bucket'] == 'MISSED_NEAR_THRESHOLD'
    assert res['miss_gate'] == 'rs63'
    assert res['miss_distance'] == 3.5


# ---------------------------------------------------------------- Candidate archive tests
def test_candidate_archive_serialization_and_loading():
    """Test saving candidate symbols to archive and reloading."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        session = '2026-10-26'
        snipes = ['ONEPOINT', 'SSWL']
        archetypes = ['CYIENT', 'SSWL']
        in_play = ['DRREDDY', 'ATHERENERG']

        path = TMA.archive_candidate_symbols(session, snipes, archetypes, in_play, archive_dir=tmp_dir)
        assert os.path.exists(path)

        doc = TMA.load_candidate_archive(session, archive_dir=tmp_dir)
        assert doc is not None
        assert doc['session'] == session
        assert doc['counts']['all'] == 5
        assert set(doc['all']) == {'ONEPOINT', 'SSWL', 'CYIENT', 'DRREDDY', 'ATHERENERG'}


# ---------------------------------------------------------------- No-lookahead strict verification
def test_no_lookahead_gate_check():
    """Future bars appended to a series must not change the gate outcome at session i."""
    bars_orig = [MockBar(turn=1500.0, trades=2500.0) for _ in range(30)]
    bars_orig[-1] = MockBar(o=100.0, h=106.0, l=99.0, c=105.0, prev=100.0, turn=2000.0, trades=3000.0)
    sd_orig = MockStockData('CAUSAL', bars_orig, adr_pct=2.5)
    ctx_orig = MockCtx([f'2026-10-{k:02d}' for k in range(1, 31)], {'CAUSAL': sd_orig}, ['CAUSAL'])
    ok1, stats1 = TMA.check_anti_operator_gates(sd_orig, 29, ctx_orig)

    # Append 5 future bars with wild moves and operator pumps
    bars_future = list(bars_orig) + [MockBar(o=100.0, h=120.0, l=90.0, c=115.0, turn=10.0, trades=50.0) for _ in range(5)]
    sd_future = MockStockData('CAUSAL', bars_future, adr_pct=2.5)
    ctx_future = MockCtx([f'2026-10-{k:02d}' for k in range(1, 36)], {'CAUSAL': sd_future}, ['CAUSAL'])
    ok2, stats2 = TMA.check_anti_operator_gates(sd_future, 29, ctx_future)

    assert ok1 == ok2
    assert stats1['ret_pct'] == stats2['ret_pct']
    assert stats1['ret_adr'] == stats2['ret_adr']
    assert stats1['med_turnover_lacs'] == stats2['med_turnover_lacs']
    assert stats1['med_trades'] == stats2['med_trades']
    assert stats1['wick_noise'] == stats2['wick_noise']


# ---------------------------------------------------------------- Real data integration test
def test_real_data_audit_2026_10_26():
    """Run real audit on session 2026-10-26 and verify top movers and catalyst joins."""
    res = TMA.run_audit(upto='2026-10-26', num_sessions=1, write=False)
    doc = res['doc']
    assert doc['meta']['session'] == '2026-10-26'
    sess_list = doc['sessions']
    assert len(sess_list) == 1
    s_obj = sess_list[0]
    assert s_obj['date'] == '2026-10-26'
    assert s_obj['movers_count'] == 12

    syms = [m['symbol'] for m in s_obj['movers']]
    expected = {'ATHERENERG', 'DRREDDY', 'SSWL', 'MRPL', 'JSWSTEEL', 'APOLLO', 'YASHO', 'CARBORUNIV', 'ACUTAAS', 'ITCHOTELS', 'LAURUSLABS', 'CONCORDBIO'}
    assert set(syms) == expected

    # Verify rank descending by ret_adr
    radrs = [m['ret_adr'] for m in s_obj['movers']]
    assert radrs == sorted(radrs, reverse=True)

    # Check that ATHERENERG is #1 mover
    m_top = s_obj['movers'][0]
    assert m_top['symbol'] == 'ATHERENERG'
    assert m_top['ret'] >= 14.0
    assert m_top['ret_adr'] >= 3.8
    # ATHERENERG results were filed 2026-10-26 14:27:42 (feed: timing During) - during T's session, not overnight (spec 9.2e)
    assert m_top['hindcast']['bucket'] == 'INTRADAY_FILING'

    # Check DRREDDY catalyst (Earnings filed)
    drreddy = next(m for m in s_obj['movers'] if m['symbol'] == 'DRREDDY')
    cat_types = [c['type'] for c in drreddy['catalysts']]
    assert 'EARNINGS_SURPRISE' in cat_types
    assert drreddy['hindcast']['bucket'] in ('CAUGHT_ON_T_MINUS_1', 'OVERNIGHT_FILING', 'INTRADAY_FILING')

    # Check Pharma theme wave members
    pharma_syms = {'ACUTAAS', 'CONCORDBIO', 'DRREDDY', 'LAURUSLABS'}
    for psym in pharma_syms:
        p_mover = next(m for m in s_obj['movers'] if m['symbol'] == psym)
        assert any(c['type'] == 'THEME_WAVE' for c in p_mover['catalysts'])


# ================================================================ Presence lane (spec 4.1, 9.2e)
import datetime as _dt
import json as _json


def _write_presence(path, session, rows, window=None):
    doc = {'session': session, 'status': 'UNTESTED', 'rows': rows, 'windowRows': window or [], 'counts': {}, 'hindcast': None,
           '_meta': {'as_of': session, 'builder': 'web/tools/presence.py'}}
    with open(path, 'w', encoding='utf-8') as fh:
        _json.dump(doc, fh)


def _prow(s, tier, rank, exc=5, window='results in 1 session (meeting 28-Oct, intimated 22-Oct)', score=0.7, veto=None):
    row = {'s': s, 'tier': tier, 'presentSet': tier in ('PRESENT', 'IGNITED'), 'score': score, 'rank': rank,
           'parts': {'dvz': 3.0, 'catalystWindow': window}, 'exceptionCount': exc, 'catalystKey': 'results_in_1'}
    if veto:
        row['veto'] = veto
    return row


def test_archive_stores_presence_rows_with_rank_and_tier_and_keeps_all_as_the_symbol_union(tmp_path, monkeypatch):
    pres = tmp_path / 'presence.json'
    _write_presence(str(pres), '2026-10-26',
                    [_prow('ACUTAAS', 'IGNITED', 1, exc=7, window='results filed today'), _prow('ONESOURCE', 'BUILDING', 12),
                     _prow('AMBUJACEM', 'NOISE', None, veto='DISTRIBUTION')],
                    window=[{'s': 'EMKAY', 'sessionsAhead': 1, 'score': 0.77}, {'s': 'TVSHLTD', 'sessionsAhead': 3}])
    data = tmp_path / 'data'
    data.mkdir()
    (data / 'setups.json').write_text(_json.dumps({'session': '2026-10-26', 'snipes': {'candidates': [{'s': 'SSWL'}]}}), encoding='utf-8')
    (data / 'archetypes.json').write_text(_json.dumps({'session': '2026-10-26', 'candidates': [{'s': 'CYIENT'}]}), encoding='utf-8')
    (data / 'in_play.json').write_text(_json.dumps({'meta': {'session': '2026-10-26'}, 'rows': [{'s': 'DRREDDY'}]}), encoding='utf-8')
    monkeypatch.setattr(TMA.W, 'DATA_DIR', str(data))
    arch = tmp_path / 'arch'

    doc = TMA.archive_current_disk_if_matching('2026-10-26', str(arch), str(pres))
    assert doc['all'] == ['CYIENT', 'DRREDDY', 'SSWL'], 'presence symbols must NOT join `all` (it stays the list union)'
    assert doc['counts']['all'] == 3 and doc['counts']['presence'] == 3
    by_s = {x['s']: x for x in doc['presence']}
    assert by_s['ACUTAAS'] == {'s': 'ACUTAAS', 'tier': 'IGNITED', 'score': 0.7, 'rank': 1, 'exceptionCount': 7,
                               'catalystWindow': 'results filed today', 'catalystKey': 'results_in_1'}
    assert by_s['ONESOURCE']['tier'] == 'BUILDING' and by_s['ONESOURCE']['rank'] == 12
    assert by_s['AMBUJACEM']['veto'] == 'DISTRIBUTION' and by_s['AMBUJACEM']['rank'] is None
    assert doc['presenceWindow'] == [{'s': 'EMKAY', 'sessionsAhead': 1}, {'s': 'TVSHLTD', 'sessionsAhead': 3}]
    assert 'presenceNote' not in doc


def test_archive_writes_presence_null_with_a_note_when_presence_json_is_missing_or_for_another_session(tmp_path):
    arch = str(tmp_path / 'arch')
    pres = tmp_path / 'presence.json'
    _write_presence(str(pres), '2026-10-23', [_prow('X', 'PRESENT', 1)])
    rows, window, note = TMA.load_presence_for_archive('2026-10-26', str(pres), str(tmp_path / 'no_fallback'))
    assert rows is None and window is None and '2026-10-23' in note
    TMA.archive_candidate_symbols('2026-10-26', ['A'], [], [], arch, presence=rows, presence_window=window, presence_note=note)
    doc = TMA.load_candidate_archive('2026-10-26', arch)
    assert doc['presence'] is None and '2026-10-23' in doc['presenceNote'] and doc['counts']['presence'] is None
    rows, window, note = TMA.load_presence_for_archive('2026-10-26', str(tmp_path / 'nope.json'), str(tmp_path / 'no_fallback'))
    assert rows is None and 'missing' in note


def test_a_later_archive_write_without_presence_does_not_erase_presence_rows_already_archived(tmp_path):
    arch = str(tmp_path / 'arch')
    keep = [{'s': 'ACUTAAS', 'tier': 'PRESENT', 'score': 0.8, 'rank': 1, 'exceptionCount': 6, 'catalystWindow': None}]
    TMA.archive_candidate_symbols('2026-10-26', ['A'], [], [], arch, presence=keep, presence_window=[{'s': 'Z', 'sessionsAhead': 2}])
    TMA.archive_candidate_symbols('2026-10-26', ['A', 'B'], [], [], arch, presence=None, presence_note='presence.json is for another session')
    doc = TMA.load_candidate_archive('2026-10-26', arch)
    assert doc['presence'] == keep and doc['presenceWindow'] == [{'s': 'Z', 'sessionsAhead': 2}]
    assert doc['snipes'] == ['A', 'B'] and 'earlier archive write' in doc['presenceNote']


def test_write_false_leaves_the_archive_untouched(tmp_path, monkeypatch):
    pres = tmp_path / 'presence.json'
    _write_presence(str(pres), '2026-10-27', [_prow('A', 'PRESENT', 1)])
    arch = tmp_path / 'arch'
    monkeypatch.setattr(TMA.W, 'load_ctx', lambda upto=None, sessions=0: MockCtx(['2026-10-26', '2026-10-27'], {}, []))
    monkeypatch.setattr(TMA, 'load_feeds', lambda d=None: {'earnings': {}, 'announcements': {}, 'deals': {}, 'insider': {}, 'fo_oi': {}})
    monkeypatch.setattr(TMA, 'precompute_lp_cache_for_session', lambda d: {})
    TMA.run_audit(upto='2026-10-27', num_sessions=1, archive_dir=str(arch), write=False, presence_path=str(pres))
    assert not arch.exists()
    assert _json.loads(pres.read_text(encoding='utf-8'))['hindcast'] is None


# ---------------------------------------------------------------- filing split
PREV, CUR = '2026-10-26', '2026-10-27'


@pytest.mark.parametrize('fd,ts,timing,expected', [
    (CUR, '2026-10-27T12:50:00', 'During', 'INTRADAY_FILING'),         # ACUTAAS pattern: filed 12:50 on T
    (PREV, '2026-10-26T18:20:00', 'After', 'OVERNIGHT_FILING'),        # filed 18:20 on T-1
    (CUR, '2026-10-27T08:40:00', 'Pre', 'OVERNIGHT_FILING'),           # before the open
    (CUR, '2026-10-27T09:14:00', 'Pre', 'OVERNIGHT_FILING'),
    (CUR, '2026-10-27T09:15:00', 'During', 'INTRADAY_FILING'),         # the open itself is intraday
    (PREV, '2026-10-26T15:30:00', 'During', None),                     # exactly at the T-1 close: not after it
    (PREV, '2026-10-26T15:31:00', 'After', 'OVERNIGHT_FILING'),
    (PREV, '2026-10-26T14:00:00', 'During', None),                     # filed before the T-1 close: knowable at T-1
    (PREV, '', 'After', 'OVERNIGHT_FILING'),                           # no timestamp: timing decides
    (PREV, '', 'During', None),
    (CUR, '', 'Pre', 'OVERNIGHT_FILING'),
    (CUR, '', 'During', 'INTRADAY_FILING'),
    ('2026-10-28', '2026-10-28T10:00:00', 'During', None),             # after T
    ('2026-10-25', '2026-10-25T20:00:00', 'After', None),              # before T-1
])
def test_filing_phase_table(fd, ts, timing, expected):
    assert TMA.filing_phase(PREV, CUR, fd, ts, timing) == expected


def test_filing_on_a_weekend_between_sessions_is_overnight():
    assert TMA.filing_phase('2026-10-23', '2026-10-26', '2026-10-25', '2026-10-25T11:00:00', 'Holiday') == 'OVERNIGHT_FILING'


def test_hindcast_splits_intraday_from_overnight_for_earnings_and_announcements():
    ctx = MockCtx([PREV, CUR], {}, [])
    feeds = {
        'earnings': {
            'ACUTAAS': [{'filing_day': CUR, 'timing': 'During', 'nse_filed_at': '2026-10-27T12:50:00', 'quarter_label': 'Q2 FY27'}],
            'LATEFILER': [{'filing_day': PREV, 'timing': 'After', 'nse_filed_at': '2026-10-26T18:20:00', 'quarter_label': 'Q2 FY27'}],
        },
        'announcements': {
            'ORDERCO': [{'date': CUR, 'ts': '2026-10-27T10:07:00', 'category': 'Bagging/Receiving of orders/contracts'}],
            'ORDERPRE': [{'date': CUR, 'ts': '2026-10-27T07:30:00', 'category': 'Awarding of order(s)/contract(s)'}],
            'IMMATERIAL': [{'date': CUR, 'ts': '2026-10-27T10:07:00', 'category': 'Resignation'}],
        },
    }
    h = lambda sym: TMA.hindcast_top_mover(sym, 1, ctx, feeds, set(), None, {})
    assert h('ACUTAAS')['bucket'] == 'INTRADAY_FILING' and '12:50' in h('ACUTAAS')['reason']
    assert h('LATEFILER')['bucket'] == 'OVERNIGHT_FILING' and '18:20' in h('LATEFILER')['reason']
    assert h('ORDERCO')['bucket'] == 'INTRADAY_FILING'
    assert h('ORDERPRE')['bucket'] == 'OVERNIGHT_FILING'
    assert h('IMMATERIAL')['bucket'] not in ('INTRADAY_FILING', 'OVERNIGHT_FILING')


# ---------------------------------------------------------------- PRESENCE_HIT bucket
def test_presence_hit_is_evaluated_before_caught_and_flags_also_caught_by():
    ctx = MockCtx([PREV, CUR], {}, [])
    feeds = {'earnings': {}, 'announcements': {}}
    t1_presence = {
        'BOTH': {'s': 'BOTH', 'tier': 'BUILDING', 'score': 0.55, 'rank': 40, 'exceptionCount': 4, 'catalystWindow': 'results in 1 session'},
        'ONLYP': {'s': 'ONLYP', 'tier': 'PRESENT', 'score': 0.8, 'rank': 2, 'exceptionCount': 6, 'catalystWindow': None},
        'IGN': {'s': 'IGN', 'tier': 'IGNITED', 'score': 0.9, 'rank': 1, 'exceptionCount': 7, 'catalystWindow': None},
        'NZ': {'s': 'NZ', 'tier': 'NOISE', 'score': 0.4, 'rank': None, 'exceptionCount': 3, 'catalystWindow': None},
    }
    t1_cands = {'BOTH', 'NZ'}
    both = TMA.hindcast_top_mover('BOTH', 1, ctx, feeds, t1_cands, None, {}, t1_presence=t1_presence)
    assert both['bucket'] == 'PRESENCE_HIT' and both['alsoCaughtBy'] == ['CAUGHT_ON_T_MINUS_1']
    assert both['presence'] == {'tier': 'BUILDING', 'score': 0.55, 'rank': 40, 'exceptionCount': 4, 'catalystWindow': 'results in 1 session'}
    assert TMA.hindcast_top_mover('ONLYP', 1, ctx, feeds, t1_cands, None, {}, t1_presence=t1_presence)['alsoCaughtBy'] == []
    assert TMA.hindcast_top_mover('IGN', 1, ctx, feeds, set(), None, {}, t1_presence=t1_presence)['bucket'] == 'PRESENCE_HIT'
    # a NOISE-tier archived row is not "shown": the plain list membership decides
    nz = TMA.hindcast_top_mover('NZ', 1, ctx, feeds, t1_cands, None, {}, t1_presence=t1_presence)
    assert nz['bucket'] == 'CAUGHT_ON_T_MINUS_1'
    # without presence data the classic order is unchanged
    assert TMA.hindcast_top_mover('BOTH', 1, ctx, feeds, t1_cands, None, {})['bucket'] == 'CAUGHT_ON_T_MINUS_1'


def test_presence_hit_also_lists_the_filing_that_arrived_the_same_session():
    ctx = MockCtx([PREV, CUR], {}, [])
    feeds = {'earnings': {'ACUTAAS': [{'filing_day': CUR, 'timing': 'During', 'nse_filed_at': '2026-10-27T12:50:00'}]}, 'announcements': {}}
    t1_presence = {'ACUTAAS': {'s': 'ACUTAAS', 'tier': 'PRESENT', 'score': 0.8, 'rank': 4, 'exceptionCount': 6, 'catalystWindow': None}}
    res = TMA.hindcast_top_mover('ACUTAAS', 1, ctx, feeds, set(), None, {}, t1_presence=t1_presence)
    assert res['bucket'] == 'PRESENCE_HIT' and res['alsoCaughtBy'] == ['INTRADAY_FILING']


# ---------------------------------------------------------------- inverse table, precision, recall (hand-computed)
def _stock(sym, ret_pct, turn=1500.0, n=31):
    """n-1 default bars then a last bar returning ret_pct on prev 100; ADR fixed 3.0 (so ret_adr = ret_pct / 3)."""
    bars = [MockBar(turn=turn, trades=3000.0) for _ in range(n - 1)]
    c = 100.0 * (1.0 + ret_pct / 100.0)
    bars.append(MockBar(o=100.0, h=max(c, 100.0) + 0.3, l=min(c, 100.0) - 0.3, c=c, prev=100.0, turn=turn, trades=3000.0, dq=70000.0))
    return MockStockData(sym, bars, adr_pct=3.0)


def _presence_scenario(tmp_path):
    dates = [(_dt.date(2026, 8, 1) + _dt.timedelta(days=k)).isoformat() for k in range(31)]
    t, t1 = dates[30], dates[29]
    stocks = {
        'MOV1': _stock('MOV1', 6.0),          # +2.00 ADR, qualifying mover, PRESENT   -> PRESENCE_HIT
        'MOV2': _stock('MOV2', 7.0),          # +2.33 ADR, qualifying mover, BUILDING + in `all` -> PRESENCE_HIT also CAUGHT
        'MOV3': _stock('MOV3', 6.0),          # qualifying mover, archived as NOISE tier only -> not a presence hit
        'MOV4': _stock('MOV4', 6.0),          # qualifying mover, results filed 12:50 on T, not archived -> INTRADAY_FILING
        'FLAT': _stock('FLAT', 1.0),          # +0.33 ADR -> PRESENCE_MISS
        'FALL': _stock('FALL', -4.0),         # -1.33 ADR -> PRESENCE_FALSE
        'MID': _stock('MID', 4.0),            # +1.33 ADR -> PRESENCE_OTHER
        'THIN': _stock('THIN', 8.0, turn=500.0),  # +2.67 ADR but fails the turnover gate: raw HIT, not a mover
    }
    ctx = MockCtx(dates, stocks, list(stocks))
    arch = str(tmp_path / 'arch')
    pres_rows = [x for x in (TMA.presence_archive_row(r_) for r_ in [
        _prow('MOV1', 'PRESENT', 1), _prow('FLAT', 'PRESENT', 2), _prow('FALL', 'IGNITED', 3), _prow('MID', 'PRESENT', 4),
        _prow('MOV2', 'BUILDING', 5), _prow('THIN', 'PRESENT', 6), _prow('GONE', 'PRESENT', 7), _prow('MOV3', 'NOISE', None)]) if x]
    TMA.archive_candidate_symbols(t1, ['MOV2'], [], [], arch, presence=pres_rows)
    feeds = {'earnings': {'MOV4': [{'filing_day': t, 'timing': 'During', 'nse_filed_at': f'{t}T12:50:00', 'quarter_label': 'Q2'}]},
             'announcements': {}, 'deals': {}, 'insider': {}, 'fo_oi': {}}
    return ctx, feeds, arch, t, t1


def test_presence_inverse_table_precision_and_recall_match_hand_computation(tmp_path):
    ctx, feeds, arch, t, t1 = _presence_scenario(tmp_path)
    res = TMA.audit_session(30, ctx, feeds, arch, {})
    buckets = {m['symbol']: m['hindcast']['bucket'] for m in res['movers']}
    assert buckets['MOV1'] == 'PRESENCE_HIT' and buckets['MOV2'] == 'PRESENCE_HIT'
    assert buckets['MOV4'] == 'INTRADAY_FILING'
    assert buckets['MOV3'] not in ('PRESENCE_HIT', 'CAUGHT_ON_T_MINUS_1')
    assert set(buckets) == {'MOV1', 'MOV2', 'MOV3', 'MOV4'}, 'FLAT/FALL/MID are below 4%, THIN fails the turnover gate'
    assert next(m for m in res['movers'] if m['symbol'] == 'MOV2')['hindcast']['alsoCaughtBy'] == ['CAUGHT_ON_T_MINUS_1']

    ps = res['presenceScore']
    assert ps['status'] == 'SCORED' and ps['listSession'] == t1
    # rows shown = PRESENT/IGNITED/BUILDING archived rows: MOV1 FLAT FALL MID MOV2 THIN GONE = 7 (MOV3 is NOISE)
    assert ps['rowsShown'] == 7
    # movers caught = 2 (MOV1, MOV2) of 4 qualifying movers
    assert (ps['moversCaught'], ps['movers']) == (2, 4)
    assert ps['precision'] == round(2 / 7, 4) == 0.2857
    assert ps['recall'] == 0.5
    # PRESENT + IGNITED rows: MOV1 HIT, FLAT MISS, FALL FALSE, MID OTHER, THIN HIT, GONE noData -> 6 rows, 5 scored
    assert ps['presentSetRows'] == 6 and ps['scored'] == 5
    assert ps['counts'] == {'PRESENCE_HIT': 2, 'PRESENCE_MISS': 1, 'PRESENCE_FALSE': 1, 'PRESENCE_OTHER': 1, 'noData': 1}
    assert ps['hitRate'] == 0.4 and ps['falseRate'] == 0.2
    assert ps['byTier']['BUILDING']['PRESENCE_HIT'] == 1 and ps['byTier']['BUILDING']['n'] == 1
    assert ps['byTier']['IGNITED']['PRESENCE_FALSE'] == 1
    outcome = {x['s']: x['outcome'] for x in ps['rows']}
    assert outcome == {'MOV1': 'PRESENCE_HIT', 'FLAT': 'PRESENCE_MISS', 'FALL': 'PRESENCE_FALSE', 'MID': 'PRESENCE_OTHER',
                       'THIN': 'PRESENCE_HIT', 'GONE': 'noData'}
    assert [x['s'] for x in ps['rows']] == ['MOV1', 'FLAT', 'FALL', 'MID', 'THIN', 'GONE'], 'sorted by archived rank'


def test_presence_summary_and_hindcast_block_written_back_to_presence_json(tmp_path):
    ctx, feeds, arch, t, t1 = _presence_scenario(tmp_path)
    res = TMA.audit_session(30, ctx, feeds, arch, {})
    prior_day = {'date': t1, 'movers_count': 0, 'movers': [], 'presenceScore': {'status': 'NO_ARCHIVE', 'listSession': 'x'}}
    summ = TMA.summarize_presence([res, prior_day])
    assert summ['sessionsScored'] == 1 and summ['sessionsWithoutPresenceArchive'] == [t1]
    assert (summ['rowsShown'], summ['moversCaught'], summ['movers']) == (7, 2, 4)
    assert summ['precision'] == 0.2857 and summ['recall'] == 0.5
    assert summ['counts']['PRESENCE_HIT'] == 2 and summ['presentSetRows'] == 6

    pres = tmp_path / 'presence.json'
    _write_presence(str(pres), t, [_prow('Q', 'PRESENT', 1)])
    before = _json.loads(pres.read_text(encoding='utf-8'))
    msg = TMA.write_presence_hindcast(str(pres), [res, prior_day])
    assert msg.startswith('written')
    after = _json.loads(pres.read_text(encoding='utf-8'))
    assert {k: v for k, v in after.items() if k != 'hindcast'} == {k: v for k, v in before.items() if k != 'hindcast'}, 'only the hindcast key may change'
    hc = after['hindcast']
    assert hc['status'] == 'SCORED' and hc['asOf'] == t and hc['listSession'] == t1
    assert hc['counts']['PRESENCE_HIT'] == 2 and hc['counts']['PRESENCE_FALSE'] == 1 and hc['presentSetRows'] == 6
    assert hc['precision'] == 0.2857 and hc['recall'] == 0.5

    other = tmp_path / 'other.json'
    _write_presence(str(other), '2030-01-01', [])
    assert TMA.write_presence_hindcast(str(other), [res]).startswith('skipped')
    assert _json.loads(other.read_text(encoding='utf-8'))['hindcast'] is None


def test_session_without_a_presence_archive_reports_it_instead_of_inventing_counts(tmp_path):
    ctx, feeds, arch, t, t1 = _presence_scenario(tmp_path)
    os.remove(os.path.join(arch, f'{t1}.json'))
    assert TMA.audit_session(30, ctx, feeds, arch, {})['presenceScore']['status'] == 'NO_ARCHIVE'
    TMA.archive_candidate_symbols(t1, ['MOV2'], [], [], arch, presence=None, presence_note='presence.json missing or unreadable')
    ps = TMA.audit_session(30, ctx, feeds, arch, {})['presenceScore']
    assert ps['status'] == 'NO_PRESENCE_KEY' and 'missing' in ps['note'] and 'counts' not in ps


def test_presence_archive_fallback_is_used_when_presence_json_is_missing_or_for_another_session(tmp_path):
    fb = tmp_path / 'presence_archive'
    fb.mkdir()
    _write_presence(str(fb / 'presence_2026-10-26.json'), '2026-10-26', [_prow('ACUTAAS', 'PRESENT', 4, exc=6)],
                    window=[{'s': 'EMKAY', 'sessionsAhead': 1}])
    other = tmp_path / 'presence.json'
    _write_presence(str(other), '2026-10-27', [_prow('Z', 'PRESENT', 1)])
    for primary in (str(other), str(tmp_path / 'absent.json')):   # another session / missing
        rows, window, note = TMA.load_presence_for_archive('2026-10-26', primary, str(fb))
        assert note is None and [x['s'] for x in rows] == ['ACUTAAS'] and rows[0]['rank'] == 4 and rows[0]['exceptionCount'] == 6
        assert window == [{'s': 'EMKAY', 'sessionsAhead': 1}]
    # primary for the right session wins over the fallback
    _write_presence(str(other), '2026-10-26', [_prow('PRIMARY', 'PRESENT', 1)])
    assert [x['s'] for x in TMA.load_presence_for_archive('2026-10-26', str(other), str(fb))[0]] == ['PRIMARY']
    # no fallback file for the session, or a fallback file for another session: null + a note naming both
    rows, window, note = TMA.load_presence_for_archive('2026-10-23', str(other), str(fb))
    assert rows is None and 'no fallback presence_2026-10-23.json' in note and '2026-10-26' in note
    _write_presence(str(fb / 'presence_2026-10-23.json'), '2026-10-22', [_prow('W', 'PRESENT', 1)])
    assert 'is for session 2026-10-22' in TMA.load_presence_for_archive('2026-10-23', str(other), str(fb))[2]


def test_archive_current_disk_uses_the_presence_archive_fallback_and_cli_accepts_presence_path(tmp_path, monkeypatch):
    fb = tmp_path / 'presence_archive'
    fb.mkdir()
    _write_presence(str(fb / 'presence_2026-10-26.json'), '2026-10-26', [_prow('ACUTAAS', 'IGNITED', 1)])
    data = tmp_path / 'data'
    data.mkdir()
    (data / 'archetypes.json').write_text(_json.dumps({'session': '2026-10-26', 'candidates': [{'s': 'CYIENT'}]}), encoding='utf-8')
    monkeypatch.setattr(TMA.W, 'DATA_DIR', str(data))
    doc = TMA.archive_current_disk_if_matching('2026-10-26', str(tmp_path / 'arch'), str(tmp_path / 'absent.json'), str(fb))
    assert doc['presence'][0]['s'] == 'ACUTAAS' and doc['presence'][0]['tier'] == 'IGNITED' and 'presenceNote' not in doc
    seen = {}
    monkeypatch.setattr(TMA, 'run_audit', lambda **kw: (seen.update(kw), (_ for _ in ()).throw(SystemExit(0)))[1])
    with pytest.raises(SystemExit):
        TMA.main(['--session', '2026-10-26', '--presence-path', 'X.json', '--presence-archive-dir', 'D'])
    assert seen['presence_path'] == 'X.json' and seen['presence_archive_dir'] == 'D'

"""PE_TEACHERS tests: setup fixtures (fire / no fire), the dispatcher gate, no look-ahead, manual-precedence flags, base-count weights,
the NSE reaction-day rule, the MBI-EM read, the teachers.json writer and the decisions integration. Every writer points at tmp_path.
2026-10-30 is a Friday, so fixtures that end on it exercise the weekly rule."""
import datetime as dt
import json
import os

import numpy as np
import pandas as pd

from teachers import dispatcher as D
from teachers import chhirag, manas, sakata_dalton, shared, umang
from teachers.base import (ArchWrap, DOC_ONLY, MarketCtx, PROVISIONAL, Setup, StockCtx, TagWrap, base_number, base_weight, reaction_day_index)
from teachers.market import mbi_em


# ---------------------------------------------------------------------------------------------------------------- fixtures
def business_dates(n, end=dt.date(2026, 10, 30)):
    out, d = [], end
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d -= dt.timedelta(days=1)
    return out[::-1]


def mk(closes, vols=None, rng=0.01, opens=None, highs=None, lows=None, deliv=None):
    c = np.asarray(closes, float)
    n = len(c)
    o = np.concatenate([[c[0]], c[:-1]]) if opens is None else np.asarray(opens, float)
    h = np.maximum(o, c) * (1 + rng) if highs is None else np.asarray(highs, float)
    l = np.minimum(o, c) * (1 - rng) if lows is None else np.asarray(lows, float)
    v = np.full(n, 1e6) if vols is None else np.asarray(vols, float)
    dl = None if deliv is None else np.asarray(deliv, float)
    return StockCtx('TST', business_dates(n), o, h, l, c, v, dl, adtv_cr=5.0)


MKT_UP = MarketCtx(router='EXPANDING', phase='TREND')
MKT_CHOP = MarketCtx(router='CHOPPY', phase='FAILED_RALLY')


def fires(setup, s, m=MKT_UP):
    return setup.detect(s, m) is not None


# ---------------------------------------------------------------------------------------------------------------- registry and labels
def test_registry_counts_and_unique_ids():
    ids = [s.setup_id for s in D.ALL_SETUPS]
    assert len(ids) == len(set(ids)) == 51
    counts = {}
    for s in D.ALL_SETUPS:
        counts[s.teacher] = counts.get(s.teacher, 0) + 1
    assert counts == {'MANAS': 12, 'UMANG': 11, 'SAKATA_DALTON': 14, 'CHHIRAG': 13, 'SHARED': 1}


def test_every_evidence_id_exists_in_the_ledgers():
    ids = set()
    for fname in D.LEDGERS:
        doc = json.load(open(os.path.join(D.LEDGER_DIR, fname), encoding='utf-8'))
        ids |= {r['id'] for r in doc['rules'] if 'id' in r}
    cited = D.referenced_ids()
    assert cited <= ids, sorted(cited - ids)


def test_doc_only_setups_are_labelled_and_provisional():
    by = {s.setup_id: s for s in D.ALL_SETUPS}
    for sid in ('MANAS_SVRO', 'MANAS_QUIET_BASE_BREAKOUT', 'UMANG_RECURSION', 'UMANG_SPURT', 'SAKATA_SAN_PO_DELIVERY', 'DALTON_3TO1_EOD',
                'DALTON_ONE_TIMEFRAMING', 'CHHIRAG_WIB_MOTHER_CHILD', 'CHHIRAG_DEEP_BASE_LOW_CHEAT', 'LAUNCH_PAD'):
        assert by[sid].source == DOC_ONLY, sid
        assert by[sid].describe()['provisional'] is True, sid
    assert 'no SVRO' in by['MANAS_SVRO'].precedence
    assert 'manual wins' in by['CHHIRAG_DEPTH_DURATION_BREAKOUT'].precedence.lower()
    unv = by['UMANG_UNVERIFIED_SURGE']
    assert unv.disabled_reason and not unv.intended(MKT_UP)
    # a manual-sourced setup with our numbers is still flagged PROVISIONAL
    assert by['MANAS_TREND_CONTINUATION'].params_status == PROVISIONAL
    assert by['MANAS_TREND_CONTINUATION'].describe()['provisional'] is True


def test_every_signal_row_carries_the_flags():
    sig = manas.ManasSVRO().fire(10.0, 9.0, None)
    row = sig.as_dict()
    assert row['provisional'] is True and row['source'] == DOC_ONLY and row['precedence']


# ---------------------------------------------------------------------------------------------------------------- dispatcher gate
class _Spy(Setup):
    teacher = 'MANAS'
    setup_id = 'SPY_EXPANDING_ONLY'
    intended_states = ('EXPANDING',)
    calls = 0

    def detect(self, s, m):
        type(self).calls += 1
        return None


class _SpyChop(_Spy):
    setup_id = 'SPY_CHOPPY_ONLY'
    intended_states = ('CHOPPY',)
    calls = 0


def test_dispatcher_does_not_run_a_setup_outside_its_state():
    _Spy.calls = 0
    _SpyChop.calls = 0
    stocks = {'A': mk(np.linspace(100, 120, 80)), 'B': mk(np.linspace(100, 90, 80))}
    res = D.dispatch(stocks, MKT_CHOP, setups=[_Spy(), _SpyChop()], shadow=False)
    assert _Spy.calls == 0
    assert _SpyChop.calls == 2
    assert res['diag']['SPY_EXPANDING_ONLY']['intended_today'] is False
    assert 'router is CHOPPY' in res['diag']['SPY_EXPANDING_ONLY']['suppressed_reason']


def test_shadow_counts_suppressed_would_fire_but_never_fires_it():
    class Always(Setup):
        teacher = 'MANAS'
        setup_id = 'ALWAYS_EXP'
        intended_states = ('EXPANDING',)

        def detect(self, s, m):
            return self.fire(s.c[-1] + 1, s.c[-1] - 1, s)

    res = D.dispatch({'A': mk(np.linspace(100, 120, 80))}, MKT_CHOP, setups=[Always()], shadow=True)
    assert res['diag']['ALWAYS_EXP']['shadow_would_fire'] == 1
    assert res['fired'] == {}


def test_run_writes_only_under_tmp_and_gates_by_state(tmp_path):
    rng = np.random.default_rng(7)
    syms = [f'S{i:03d}' for i in range(60)]
    n = 260
    idx = business_dates(n)
    frames = {k: {} for k in ('open', 'high', 'low', 'close', 'volume')}
    for s in syms:
        c = 100 * np.exp(np.cumsum(rng.normal(0.0008, 0.02, n)))
        o = np.concatenate([[c[0]], c[:-1]])
        frames['open'][s] = o
        frames['high'][s] = np.maximum(o, c) * 1.01
        frames['low'][s] = np.minimum(o, c) * 0.99
        frames['close'][s] = c
        frames['volume'][s] = rng.uniform(5e5, 2e6, n)
    wide = {k: pd.DataFrame(v, index=pd.to_datetime(idx)) for k, v in frames.items()}
    ms = dict(session=idx[-1], router=dict(state=dict(value='CHOPPY')), phase=dict(value='FAILED_RALLY'), days_since_flush=dict(value=4))
    data = tmp_path / 'data'
    data.mkdir()
    (data / 'market_state.json').write_text(json.dumps(ms))
    (data / 'structure.json').write_text(json.dumps(dict(session=idx[-1], stocks={s: dict(fired={}) for s in syms})))
    out = tmp_path / 'teachers.json'
    doc = D.run(session=idx[-1], data_dir=str(data), out=str(out), write=True, shadow=True, wide=wide, deliv=None, now='2026-11-01T00:00:00+05:30')
    on_disk = json.loads(out.read_text(encoding='utf-8'))
    assert on_disk['schema'] == D.SCHEMA and on_disk['market']['router'] == 'CHOPPY'
    gated = {x['setup_id'] for x in on_disk['setups'] if not x['intended_today']}
    assert gated, 'some setups must be state-gated out in CHOPPY'
    for blk in on_disk['stocks'].values():
        for row in blk['fired']:
            assert row['setup_id'] not in gated, row['setup_id']
            assert row['router'] == 'CHOPPY'
    assert on_disk['counts']['stocks_evaluated'] == len(syms)
    assert doc['inputs']['delivery_loaded'] is False


# ---------------------------------------------------------------------------------------------------------------------- no look-ahead
def test_no_lookahead_future_bars_do_not_change_a_signal():
    """Signals on day k must be identical when every bar after k is replaced. Bar-only setups, 20 days, both router states."""
    rng = np.random.default_rng(11)
    n = 300
    c = 100 * np.exp(np.cumsum(rng.normal(0.001, 0.02, n)))
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.01, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.01, n)))
    v = rng.uniform(5e5, 2e6, n)
    dl = rng.uniform(20, 80, n)
    bar_only = [s for s in D.ALL_SETUPS if not s.needs and not s.disabled_reason and not isinstance(s, (TagWrap, ArchWrap))]
    compared = 0
    for k in range(260, 280):
        c2, h2, l2 = c.copy(), h.copy(), l.copy()
        c2[k:] *= 1.5
        h2[k:] *= 1.5
        l2[k:] *= 1.5
        a = StockCtx('L', business_dates(n), o, h, l, c, v, dl).truncated(k)
        b = StockCtx('L', business_dates(n), o, h2, l2, c2, v, dl).truncated(k)
        for m in (MKT_UP, MKT_CHOP):
            for s in bar_only:
                if not s.intended(m):
                    continue
                sa, sb = s.detect(a, m), s.detect(b, m)
                compared += 1
                assert (sa is None) == (sb is None), (s.setup_id, k)
                if sa is not None:
                    assert sa.trigger == sb.trigger and sa.stop == sb.stop, (s.setup_id, k)
    assert compared >= 400, compared          # 20 days x both router states x the bar-only setups that are intended in that state


# ---------------------------------------------------------------------------------------------------------------- base helpers
def test_base_weight_rule_from_the_doc():
    assert base_weight(1, True)[0] == 1.25
    assert base_weight(2, False)[0] == 1.25
    assert base_weight(3, True)[0] == 0.75
    w, veto, _ = base_weight(4, True)
    assert veto is True and w == 0.0
    w, veto, _ = base_weight(5, False)
    assert veto is False and w == 1.0
    assert base_weight(None, True)[0] == 1.0


def test_base_number_needs_an_ignition():
    assert base_number(mk(np.linspace(100, 120, 120))) is None


def test_reaction_day_rule():
    dates = business_dates(10)
    assert reaction_day_index(dates[5], 'During', dates) == 5
    assert reaction_day_index(dates[5], 'After', dates) == 6
    assert reaction_day_index(dates[5], None, dates) is None
    assert reaction_day_index('1999-01-01', 'During', dates) is None


def test_mbi_em_reads_six_components_or_nothing():
    rng = np.random.default_rng(3)
    n = 260
    cols = {f'X{i}': 100 * np.exp(np.cumsum(rng.normal(0, 0.02, n))) for i in range(120)}
    close = pd.DataFrame(cols, index=pd.to_datetime(business_dates(n)))
    res = mbi_em(close)
    assert res['state'] in ('GREEN', 'NEUTRAL', 'RED')
    assert len(res['components']) == 7
    assert 'UM-069' in res['components']['pct_above_20ema']['basis']
    assert mbi_em(close.iloc[:, :10])['state'] is None


# ---------------------------------------------------------------------------------------------------------------------- setups
def test_manas_trend_continuation_fires_on_break_only():
    closes = np.concatenate([np.full(30, 100.0), np.linspace(100, 160, 50), 150 + np.array([-0.5, 0.5, -0.4, 0.4, -0.5, 0.3, -0.3, 0.5, -0.2, 0.2]),
                             [153.0]])
    vols = np.concatenate([np.full(80, 1e6), np.full(10, 0.5e6), [2e6]])
    highs, lows = closes * 1.004, closes * 0.996      # explicit, so the consolidation opening gap cannot set the trigger
    assert fires(manas.ManasTrendContinuation(), mk(closes, vols, highs=highs, lows=lows))
    closes_no = closes.copy()
    closes_no[-1] = 149.0
    assert not fires(manas.ManasTrendContinuation(), mk(closes_no, vols, highs=highs, lows=lows))


def test_manas_inside_week_friday_fires_on_the_friday_break():
    n = 70
    closes = np.concatenate([np.linspace(120, 140, n - 10), np.full(5, 140.0), [141.0, 142.0, 141.5, 143.0, 148.5]])
    highs = closes * 1.001
    lows = closes * 0.999
    highs[n - 10:n - 5] = 150.0          # mother week (Mon-Fri before today's week)
    lows[n - 10:n - 5] = 130.0
    highs[n - 5:n - 1] = [146.0, 146.5, 147.0, 147.5]    # current week so far: inside the mother week
    lows[n - 5:n - 1] = [138.0, 138.5, 139.0, 139.5]
    highs[-1] = 149.0
    lows[-1] = 147.5
    s = mk(closes, highs=highs, lows=lows)
    assert s.dates[-1] == '2026-10-30' and dt.date.fromisoformat(s.dates[-1]).weekday() == 4
    assert fires(manas.ManasInsideWeekFriday(), s)
    closes2 = closes.copy()
    closes2[-1] = 146.0                   # no close through the inside-week high (147.5)
    assert not fires(manas.ManasInsideWeekFriday(), mk(closes2, highs=highs, lows=lows))


def test_umang_ep_gap_volume_needs_gap_and_volume():
    closes = np.concatenate([np.linspace(100, 101, 40), [105.0]])
    opens = np.concatenate([[closes[0]], closes[:-1]])
    opens[-1] = 104.0
    highs = np.maximum(opens, closes) * 1.0005
    lows = np.minimum(opens, closes) * 0.998
    vols = np.full(len(closes), 1e6)
    vols[-1] = 5e6
    # the EP needs a results filing on its Day 0 (see test_teachers_r2.py for the day-zero cases)
    s = mk(closes, vols, opens=opens, highs=highs, lows=lows)
    s.filing = dict(date='2026-10-30', ts='2026-10-30T11:00:00', time='11:00', timing='During')
    assert fires(umang.UmangEpGapVolume(), s)
    s2 = mk(closes, np.full(len(closes), 1e6), opens=opens, highs=highs, lows=lows)
    s2.filing = dict(date='2026-10-30', ts='2026-10-30T11:00:00', time='11:00', timing='During')
    assert not fires(umang.UmangEpGapVolume(), s2)


def test_umang_oversold_undercut_reclaim_fires_on_engulfing_reclaim():
    closes = np.concatenate([np.full(28, 100.0), [89.0, 101.0]])
    opens = np.concatenate([np.full(28, 100.0), [100.0, 88.0]])
    highs = np.concatenate([np.full(28, 100.5), [100.5, 101.5]])
    lows = np.concatenate([np.full(28, 99.5), [88.5, 87.0]])
    assert fires(umang.UmangOversoldUndercut(), mk(closes, opens=opens, highs=highs, lows=lows), MKT_CHOP)
    opens2 = opens.copy()
    opens2[-1] = 95.0                     # no undercut of the 88.5 low
    lows2 = lows.copy()
    lows2[-1] = 94.0
    assert not fires(umang.UmangOversoldUndercut(), mk(closes, opens=opens2, highs=highs, lows=lows2), MKT_CHOP)


def test_umang_recursion_fires_in_a_pause_and_is_blocked_by_red_mbi():
    closes = np.concatenate([np.full(40, 100.0), np.linspace(101, 112, 16), [111.9, 112.2]])
    highs = closes * 1.01
    lows = closes * 0.99
    highs[-2:] = [112.3, 112.4]
    lows[-2:] = [111.6, 111.7]
    s = mk(closes, highs=highs, lows=lows)
    assert fires(umang.UmangRecursion(), s)
    red = MarketCtx(router='EXPANDING', phase='TREND', mbi_state='RED')
    assert not fires(umang.UmangRecursion(), s, red)


def test_sakata_stage2_pivot_breaks_out_of_a_stage2_base():
    closes = np.concatenate([np.linspace(60, 130, 210), np.linspace(128.5, 129.5, 40), [131.0]])
    vols = np.full(len(closes), 1e6)
    vols[-1] = 2e6
    assert fires(sakata_dalton.SakataStage2Pivot(), mk(closes, vols, rng=0.003))
    closes2 = closes.copy()
    closes2[-1] = 129.0
    assert not fires(sakata_dalton.SakataStage2Pivot(), mk(closes2, vols, rng=0.003))


def test_sakata_san_po_never_runs_without_delivery():
    s = mk(np.full(40, 100.0))
    assert sakata_dalton.SakataSanPo().needs == ('deliv',)
    assert not fires(sakata_dalton.SakataSanPo(), s)


def test_sakata_san_po_fires_on_marubozu_inside_days_and_delivery_trigger():
    n = 40
    c = np.full(n, 100.0)
    o = np.full(n, 100.0)
    h = np.full(n, 100.6)
    l = np.full(n, 99.6)
    v = np.full(n, 1e6)
    dl = np.full(n, 30.0)
    d1 = n - 5
    o[d1], l[d1], h[d1], c[d1] = 100.0, 100.0, 104.0, 104.0
    v[d1], dl[d1] = 3e6, 60.0
    for i in range(d1 + 1, n - 1):
        o[i], h[i], l[i], c[i] = 101.5, 103.0, 101.0, 102.0
        v[i], dl[i] = 4e5, 30.0
    o[-1], c[-1], h[-1], l[-1], v[-1], dl[-1] = 103.0, 104.5, 105.0, 102.5, 2e6, 60.0
    assert fires(sakata_dalton.SakataSanPo(), mk(c, v, opens=o, highs=h, lows=l, deliv=dl))


def test_sakata_contraction_pivot_needs_shrinking_legs_and_volume():
    n = 80
    c = np.full(n, 100.0)
    h = np.full(n, 100.0)
    l = np.full(n, 100.0)
    v = np.full(n, 1e6)
    legs = [(n - 31, n - 21, 0.20, 2e6), (n - 21, n - 11, 0.11, 1.5e6), (n - 11, n - 1, 0.05, 1e6)]
    for a, b, depth, vol in legs:
        hi = 110.0
        h[a:b], l[a:b], c[a:b], v[a:b] = hi, hi * (1 - depth), (hi + hi * (1 - depth)) / 2, vol
    c[-2], c[-1], h[-1], v[-1] = 104.0, 111.0, 111.5, 3e6
    assert fires(sakata_dalton.SakataContractionPivot(), mk(c, v, highs=h, lows=l))
    v2 = v.copy()
    v2[n - 21:n - 11] = 0.8e6            # volume no longer shrinking leg by leg
    assert not fires(sakata_dalton.SakataContractionPivot(), mk(c, v2, highs=h, lows=l))


def test_chhirag_momentum_burst_needs_close_near_high_and_tight_stop():
    closes = np.concatenate([np.full(40, 100.0), [112.0]])
    opens = np.concatenate([np.full(40, 100.0), [101.0]])
    highs = np.concatenate([np.full(40, 100.5), [112.5]])
    lows = np.concatenate([np.full(40, 99.5), [110.5]])
    vols = np.concatenate([np.full(40, 1e6), [3e6]])
    assert fires(chhirag.ChhiragMomentumBurst(), mk(closes, vols, opens=opens, highs=highs, lows=lows))
    lows2 = lows.copy()
    lows2[-1] = 100.8
    assert not fires(chhirag.ChhiragMomentumBurst(), mk(closes, vols, opens=opens, highs=highs, lows=lows2))


def test_chhirag_depth_duration_breaks_a_shallow_narrow_base():
    n = 124
    c = np.concatenate([np.linspace(100, 120, 100), [128.0], 124 + np.tile([0.0, -1.0, 0.5, -1.5], 6)[:22], [131.0]])
    h = c * 1.003
    l = c * 0.997
    h[100], l[100] = 130.0, 127.5
    l[101:-1] = np.maximum(l[101:-1], 120.5)
    v = np.full(n, 1e6)
    v[-1] = 2e6
    res = chhirag.ChhiragDepthDuration().detect(mk(c, v, highs=h, lows=l), MKT_UP)
    assert res is not None and res.params.get('klass') == 'SHALLOW_NARROW'
    assert res.trigger == 130.0


def test_chhirag_low_cheat_is_choppy_only_and_needs_a_deep_base():
    # 80 bars: the 130 peak sits at index 39 (first bar of the 40-bar base window), decline over 20 bars, flat 16 bars, 4-bar tail
    closes = np.concatenate([np.full(39, 100.0), [130.0], np.linspace(129, 100, 20), np.full(16, 102.0), [102.6, 102.8, 103.0, 103.6]])
    highs = closes * 1.01
    lows = closes * 0.99
    highs[-4:-1] = closes[-4:-1] + 0.05
    lows[-4:-1] = closes[-4:-1] - 0.05
    highs[-1], lows[-1] = 103.8, 103.2
    s = mk(closes, highs=highs, lows=lows)
    assert fires(chhirag.ChhiragLowCheat(), s, MKT_CHOP)
    # the state gate lives in intended(), which the dispatcher checks before detect()
    assert chhirag.ChhiragLowCheat().intended(MKT_CHOP) and not chhirag.ChhiragLowCheat().intended(MKT_UP)


def test_sakata_oops_reclaim_needs_gap_below_prior_low_and_same_day_reclaim():
    closes = np.full(30, 100.0)
    opens = np.full(30, 100.0)
    highs = np.full(30, 100.5)
    lows = np.full(30, 99.5)
    lows[-2] = 99.0
    opens[-1], highs[-1], lows[-1], closes[-1] = 97.5, 100.5, 97.2, 100.0
    assert fires(sakata_dalton.DaltonOopsReversal(), mk(closes, opens=opens, highs=highs, lows=lows), MKT_CHOP)
    closes2 = closes.copy()
    closes2[-1] = 98.5                     # no reclaim of the prior low
    assert not fires(sakata_dalton.DaltonOopsReversal(), mk(closes2, opens=opens, highs=highs, lows=lows), MKT_CHOP)


def test_sakata_shakeout_reclaim_breaks_support_then_reclaims_it():
    closes = np.full(30, 100.0)
    opens = np.full(30, 100.0)
    highs = np.full(30, 100.5)
    lows = np.full(30, 99.5)
    lows[-14] = 99.0                       # support = min low of bars -16..-4
    closes[-3], lows[-3] = 98.5, 98.0      # break within the last 3 bars
    opens[-1], closes[-1], highs[-1], lows[-1] = 99.5, 100.0, 100.4, 99.4
    assert fires(sakata_dalton.SakataShakeoutReclaim(), mk(closes, opens=opens, highs=highs, lows=lows), MKT_CHOP)
    closes2 = closes.copy()
    closes2[-1] = 98.7                     # the reclaim fails
    assert not fires(sakata_dalton.SakataShakeoutReclaim(), mk(closes2, opens=opens, highs=highs, lows=lows), MKT_CHOP)


def test_dalton_one_timeframing_fires_on_the_third_higher_low_day():
    closes = np.concatenate([np.linspace(104, 100, 27), [100.5, 101.0, 102.0]])   # falling leg, then exactly three higher-low up days
    s = mk(closes, rng=0.01)
    assert fires(sakata_dalton.DaltonOneTimeframing(), s)
    closes2 = np.concatenate([np.linspace(104, 100, 27), [99.0, 101.0, 102.0]])   # third bar undercuts: streak is only 2
    assert not fires(sakata_dalton.DaltonOneTimeframing(), mk(closes2, rng=0.01))


def test_dalton_3to1_fires_on_acceptance_above_a_one_sided_day():
    closes = np.full(30, 100.0)
    opens = np.full(30, 100.0)
    highs = np.full(30, 100.5)
    lows = np.full(30, 99.5)
    opens[-2], highs[-2], lows[-2], closes[-2] = 100.0, 104.0, 99.8, 103.9   # opened in the low third, closed in the top fifth
    closes[-1], highs[-1], lows[-1] = 104.5, 104.8, 103.5
    assert fires(sakata_dalton.Dalton3to1(), mk(closes, opens=opens, highs=highs, lows=lows))
    closes2 = closes.copy()
    closes2[-1] = 103.8                    # no acceptance above the one-sided day's high (104.0)
    assert not fires(sakata_dalton.Dalton3to1(), mk(closes2, opens=opens, highs=highs, lows=lows))


def test_every_setup_runs_error_free_on_random_bars():
    """All 51 setups, both router states, on two random stocks with and without delivery: no exception (the dispatcher counts any)."""
    rng = np.random.default_rng(5)
    for k in range(2):
        n = 320
        c = 100 * np.exp(np.cumsum(rng.normal(0.0005, 0.025, n)))
        o = np.concatenate([[c[0]], c[:-1]])
        h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.012, n)))
        l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.012, n)))
        v = rng.uniform(5e5, 3e6, n)
        dl = rng.uniform(10, 90, n) if k else None
        s = StockCtx('R', business_dates(n), o, h, l, c, v, dl, adtv_cr=3.0)
        s.tags = {'MA_PULLBACK': dict(pivot=c[-1] * 1.02, stop=c[-1] * 0.97, state='at', band='normal'),
                  'UNDERCUT_RALLY': dict(pivot=c[-1] * 1.01, stop=c[-1] * 0.98, state='at', band='normal')}
        s.arch = [dict(archetype='UR_PULLBACK', state='STALKING', status='TRIGGER_READY', trigger=dict(price=c[-1] * 1.01), stop=dict(price=c[-1] * 0.98))]
        for m in (MKT_UP, MKT_CHOP):
            res = D.dispatch({'R': s}, m, shadow=True)
            for sid, d in res['diag'].items():
                assert d['errors'] == 0, (sid, d['error_sample'])


def test_launch_pad_needs_two_hundred_bars():
    assert not fires(shared.LaunchPad(), mk(np.full(60, 100.0)))


def test_cited_manual_numbers_are_the_manuals():
    assert umang.UmangEpGapVolume().params['GAP_MIN_PCT'] == 2.5
    assert 'manual 2.5%' in umang.UmangEpGapVolume().precedence
    assert chhirag.ChhiragDepthDuration().params['DEEP_MAX_PCT'] == 35.0


# ---------------------------------------------------------------------------------------------------------------------- wrappers
def test_tag_wrap_reads_the_builder_plan_and_rejects_a_bad_stop():
    w = TagWrap()
    w.tag, w.setup_id, w.teacher, w.intended_states = 'MA_PULLBACK', 'WRAP_T', 'MANAS', ('EXPANDING',)
    s = mk(np.full(40, 100.0))
    s.tags = {'MA_PULLBACK': dict(pivot=101.0, stop=99.0, state='at', band='normal')}
    sig = w.detect(s, MKT_UP)
    assert sig is not None and sig.trigger == 101.0 and sig.stop == 99.0
    s.tags = {'MA_PULLBACK': dict(pivot=101.0, stop=102.0)}
    assert w.detect(s, MKT_UP) is None


def test_arch_wrap_skips_invalidated_candidates():
    w = ArchWrap()
    w.archetype, w.setup_id, w.teacher = 'EP', 'WRAP_A', 'UMANG'
    s = mk(np.full(40, 100.0))
    s.arch = [dict(archetype='EP', state='INVALIDATED', trigger=dict(price=101.0), stop=dict(price=99.0)),
              dict(archetype='EP', state='STALKING', trigger=dict(price=102.0), stop=dict(price=100.0), status='TRIGGER_READY')]
    sig = w.detect(s, MKT_UP)
    assert sig is not None and sig.trigger == 102.0


def test_builder_tags_are_types_setups_json_declares():
    path = os.path.join(D.WEB, 'public', 'data', 'setups.json')
    if not os.path.exists(path):
        return
    types = {t['k'] for t in json.load(open(path, encoding='utf-8'))['types']}
    tags = {s.tag for s in D.ALL_SETUPS if isinstance(s, TagWrap)}
    assert tags <= types, sorted(tags - types)


# ---------------------------------------------------------------------------------------------------------------------- decisions
def test_decisions_teacher_rows_are_attention_only_experimental_and_unsized():
    import decisions as DEC
    doc = dict(schema=1, session='2026-10-30', stocks={
        'AAA': dict(fired=[dict(setup_id='MANAS_SVRO', teacher='MANAS', trigger=101.0, stop=99.0, exit_policy='MANAS_MA20_TRAIL', horizon=15,
                                evidence=['MA-049'], mechanism='settled range', provisional=True, params={'RANGE_LOOK': 10}, precedence='doc only',
                                missing=[], gate='EXPANDING', note='x', adtv_cr=12.0)])})
    rows = DEC.obs_teachers(doc)
    assert len(rows) == 1 and rows[0]['lane'] == 'MANAS:MANAS_SVRO'
    assert DEC.lane_maturity('MANAS:MANAS_SVRO', None, None, None)[0] == 'EXPERIMENTAL'
    assert rows[0]['attention_only'] is True and rows[0]['teacher'] == 'MANAS'


def test_decisions_without_teachers_is_not_stale_and_with_teachers_adds_lanes():
    import decisions as DEC
    inputs = dict(presence=None, setups=None, archetypes=None, in_play=None, theme_tells=None, snipe_ledger=None)
    base = DEC.build(inputs, '2026-10-30', [], None, None, None, now='2026-11-01T00:00:00+05:30')
    assert 'teachers' not in base['sources']          # the sources contract is unchanged when teachers.json is absent
    assert not any('teachers' in r for r in base['run_status_reasons'])
    inputs['teachers'] = dict(schema=1, session='2026-10-30', stocks={'BBB': dict(fired=[dict(
        setup_id='CHHIRAG_POWER_PLAY', teacher='CHHIRAG', trigger=50.0, stop=48.0, exit_policy='X', horizon=10, evidence=[], mechanism='m',
        provisional=True, params={}, precedence=None, missing=[], gate='EXPANDING', note='n', adtv_cr=None)])})
    with_t = DEC.build(inputs, '2026-10-30', [], None, None, None, now='2026-11-01T00:00:00+05:30')
    assert with_t['sources']['teachers']['status'] in ('OK', 'STALE', 'AHEAD')
    row = [r for r in with_t['rows'] if r['lane'] == 'CHHIRAG:CHHIRAG_POWER_PLAY']
    assert len(row) == 1
    row = row[0]
    assert row['sizing']['shares'] == 0 and row['maturity'] == 'EXPERIMENTAL'
    assert row['teacher'] == 'CHHIRAG' and row['provisional'] is True
    assert row['attention_role'] == 'ATTENTION_ONLY'
    assert DEC.validate_doc(with_t) == []


def test_teacher_writer_writes_to_the_given_path_only(tmp_path):
    doc = D.build_doc('2026-10-30', MKT_UP, {}, dict(diag={}, fired={}, vetoes={}), D.ALL_SETUPS, {}, 'now', {})
    assert D._write_atomic(str(tmp_path / 't.json'), doc) > 0
    assert json.loads((tmp_path / 't.json').read_text(encoding='utf-8'))['schema'] == D.SCHEMA

"""Regression tests for the 2026-11-01 PE engine review (teachers): as-of inputs for historical runs, universal checks graded not dropped,
the SK-089 candle-family grade, missing liquidity never counted as passed, and builder-wrapped setups labelled provisional.
Writers point at tmp_path only."""
import json

import numpy as np
import pandas as pd

from teachers import dispatcher as D
from teachers import grade as G
from teachers.base import ArchWrap, Setup, Signal, StockCtx, TagWrap
from test_teachers import MKT_UP, business_dates, mk


def _frames(n=260, syms=('S000', 'S001'), seed=3):
    rng = np.random.default_rng(seed)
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
    return {k: pd.DataFrame(v, index=pd.to_datetime(idx)) for k, v in frames.items()}, idx


def _ctx(o, h, l, c, adtv=5.0):
    n = len(c)
    return StockCtx('TST', business_dates(n), np.asarray(o, float), np.asarray(h, float), np.asarray(l, float), np.asarray(c, float),
                    np.full(n, 1e6), None, adtv_cr=adtv)


def _with_last3(bars3):
    """40 flat bars at 100 (+-1 pct range), with the last three replaced by (open, high, low, close) tuples."""
    c = np.full(40, 100.0)
    o, h, l = c.copy(), c * 1.01, c * 0.99
    for k, (oo, hh, ll, cc) in enumerate(bars3):
        i = 40 - 3 + k
        o[i], h[i], l[i], c[i] = oo, hh, ll, cc
    return o, h, l, c


NON_MATCHING = [(101, 101.5, 99.5, 100), (100, 101, 99.8, 100.5), (100.6, 102, 100.5, 101.5)]
PIN_BAR = [(101, 101.5, 99.5, 100), (100, 101, 99.8, 100.5), (101, 101.2, 95, 101.1)]    # hammer: tail 6 over body 0.1


# ---------------------------------------------------------------- finding 3: historical run never reads another session's artifacts
def test_historical_run_skips_artifacts_from_another_session(tmp_path):
    wide, idx = _frames()
    requested, stale = idx[-2], idx[-1]                      # replay 2026-10-29 against 2026-10-30 artifacts
    data = tmp_path / 'data'
    data.mkdir()
    (data / 'market_state.json').write_text(json.dumps(dict(session=stale, router=dict(state=dict(value='EXPANDING')),
                                                             phase=dict(value='TREND'), days_since_flush=dict(value=4))))
    (data / 'structure.json').write_text(json.dumps(dict(session=stale, stocks={'S000': dict(fired={'X': True})})))
    (data / 'setups.json').write_text(json.dumps(dict(session=stale, stocks={'S000': dict(plans={'FLAT_BASE_CHEAT': dict(pivot=101.0, stop=99.0)})})))
    doc = D.run(session=requested, data_dir=str(data), out=str(tmp_path / 't.json'), write=False, shadow=True, wide=wide, deliv=None,
                now='2026-11-01T00:00:00+05:30')
    assert set(doc['inputs']['inputs_mismatch']) == {'market_state', 'structure', 'setups'}
    assert set(doc['inputs']['inputs_mismatch'].values()) == {stale}
    assert doc['market']['router'] == 'UNKNOWN'                       # the stale router is not used
    assert doc['counts']['fired_rows'] == 0
    tag_diag = doc['diagnostics']['CHHIRAG_FLAT_BASE_CHEAT_TAG']
    assert tag_diag['missing_input'] > 0 and tag_diag['fired'] == 0   # a setup that needs the skipped tags is missing_input, never fired


def test_injected_future_bars_are_not_used(tmp_path, monkeypatch):
    wide, idx = _frames()
    requested = idx[-2]
    (tmp_path / 'market_state.json').write_text(json.dumps(dict(session=requested)))
    seen = {}
    original = D.liquid_universe
    def inspect(frames, session):
        seen['last'] = str(frames['close'].index[-1])[:10]
        return original(frames, session)
    monkeypatch.setattr(D, 'liquid_universe', inspect)
    D.run(session=requested, data_dir=str(tmp_path), write=False, wide=wide, with_delivery=False, filings={})
    assert seen['last'] == requested


def test_late_base_breakout_is_graded_not_vetoed(monkeypatch):
    class Breakout(Setup):
        teacher = 'SAKATA_DALTON'
        setup_id = 'TEST_BREAKOUT'
        intended_states = ('EXPANDING',)
        breakout = True
        def detect(self, s, m):
            return self.fire(101.5, 96, s)
    monkeypatch.setattr(D, 'base_number', lambda s: 4)
    result = D.dispatch({'X': _ctx(*_with_last3(PIN_BAR))}, MKT_UP, setups=[Breakout()])
    assert 'LATE_BASE_BREAKOUT' in result['fired']['X'][0]['grade']['failed']
    assert result['diag']['TEST_BREAKOUT']['vetoed'] == 0


# ---------------------------------------------------------------- finding 6: SK-089 candle-family grade
def test_sk089_is_graded_on_the_candle_and_cited_only_when_the_candle_matches():
    shake = Signal('SAKATA_SHAKEOUT_RECLAIM', 'SAKATA_DALTON', 101.5, 96, 'E', 10, ['SK-088', 'SK-089'], 'm', 'S', {}, 'PROVISIONAL')
    g = G.grade('SAKATA_DALTON', _ctx(*_with_last3(NON_MATCHING)), MKT_UP, shake)
    assert 'REJECTION_CANDLE' in g['failed'] and 'SK-089' in g['rules_failed'] and 'SK-089' not in g['rules_passed']
    g2 = G.grade('SAKATA_DALTON', _ctx(*_with_last3(PIN_BAR)), MKT_UP, shake)
    assert 'REJECTION_CANDLE' in g2['passed'] and 'SK-089' in g2['rules_passed']


def test_sk089_static_citation_is_removed_from_the_row_when_the_candle_does_not_match():
    class Shake(Setup):
        teacher = 'SAKATA_DALTON'
        setup_id = 'SAKATA_SHAKEOUT_RECLAIM'
        intended_states = ('EXPANDING',)
        evidence = ('SK-088', 'SK-089')

        def detect(self, s, m):
            return self.fire(101.5, 96, s)
    rows = D.dispatch({'X': _ctx(*_with_last3(NON_MATCHING))}, MKT_UP, setups=[Shake()], shadow=False)['fired']['X']
    assert 'SK-089' not in rows[0]['evidence'] and 'SK-088' in rows[0]['evidence']
    rows2 = D.dispatch({'X': _ctx(*_with_last3(PIN_BAR))}, MKT_UP, setups=[Shake()], shadow=False)['fired']['X']
    assert 'SK-089' in rows2[0]['evidence']


# ---------------------------------------------------------------- finding 7: missing liquidity is missing, not passed
def test_missing_liquidity_is_never_counted_as_passed_or_cited():
    s = mk(np.full(40, 100.0))
    s.adtv_cr = None
    g = G.grade('MANAS', s, MKT_UP, Signal('X', 'MANAS', 101, 99, 'E', 5, [], 'm', 'S', {}, 'MANUAL'))
    assert 'LIQUIDITY_FLOOR' in g['missing'] and 'LIQUIDITY_FLOOR' not in g['passed']
    assert not {'CK-039', 'CK-040', 'MA-005', 'MA-175'} & set(g['rules_passed'])
    assert {'CK-039', 'MA-005'} <= set(g['rules_missing'])

    class Plain(Setup):
        teacher = 'MANAS'
        setup_id = 'PLAIN_TEST'
        intended_states = ('EXPANDING',)

        def detect(self, st, m):
            return self.fire(101, 80, st)                    # a wide stop: a size issue, never a graded-down check
    res = D.dispatch({'X': s}, MKT_UP, setups=[Plain()], shadow=False)
    row = res['fired']['X'][0]
    assert not {'CK-039', 'CK-040', 'MA-005', 'MA-175'} & set(row['evidence'])
    assert 'LIQUIDITY_FLOOR' in row['grade']['missing']
    assert res['diag']['PLAIN_TEST']['graded_down'] == 0          # missing is not graded down either


# ---------------------------------------------------------------- finding 5: wrapped builder setups are provisional, not manual
def test_wrapped_builder_setups_are_provisional_and_never_calibrated_to_manual():
    wraps = [x for x in D.ALL_SETUPS if isinstance(x, (TagWrap, ArchWrap))]
    assert len(wraps) >= 8
    for x in wraps:
        d = x.describe()
        assert x.params_status in ('BUILDER', 'PROVISIONAL'), x.setup_id   # never MANUAL for a builder wrapper
        assert d['provisional'] is True and d['calibrated_to_manual'] is False, x.setup_id
    dep = next(x for x in D.ALL_SETUPS if x.setup_id == 'UMANG_DEP_ARCH')
    assert dep.describe()['cites_manual'] is True                 # cites a manual rule, but its thresholds are the builder's


def test_grade_checks_block_names_the_three_universal_checks_and_no_veto():
    assert G.UNIVERSAL_CHECKS == ['LIQUIDITY_FLOOR', 'NO_CHASE_FOUR_DAY_RUN', 'STOP_WIDTH_VALIDITY']
    assert G.HARD_VETOES == {}
    assert not hasattr(D, 'GATES') and not hasattr(D, 'apply_gates')

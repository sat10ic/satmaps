"""PE_TEACHERS round 2: fire / no-fire fixtures for every setup not covered in test_teachers.py, the results-filing Day 0 rule, the
liquid universe, the context gates, the seven-component MBI read and the rule-coverage map. Writers point at tmp_path only."""
import json

import numpy as np
import pandas as pd
import pytest

from teachers import chhirag, dispatcher as D, manas, sakata_dalton, shared, umang, rule_map
from teachers.base import ArchWrap, Signal, TagWrap, ema, sma, timing_from_clock, reaction_day_index
from teachers.market import mbi_em
from test_teachers import MKT_CHOP, MKT_UP, business_dates, fires, mk


def filed(s, date, time_hhmm, timing):
    s.filing = dict(date=date, ts=f'{date}T{time_hhmm}:00', time=time_hhmm, timing=timing)
    return s


# ---------------------------------------------------------------------------------------------------------------- Manas
def test_manas_linear_50_pullback_turns_above_a_touched_rising_50ma():
    closes = np.linspace(80, 120, 70)
    s50 = sma(closes, 50)
    lows = closes * 0.998
    highs = closes * 1.002
    lows[-4:-1] = s50[-1] * 1.0            # touches the rising 50-session average
    highs[-2] = closes[-2] * 1.005
    closes = closes.copy()
    closes[-1] = closes[-2] * 1.03         # close above the prior high and the 50MA
    s = mk(closes, highs=highs, lows=lows)
    assert fires(manas.ManasLinear50Pullback(), s)
    lows2 = lows.copy()
    lows2[-4:-1] = s50[-1] * 1.10          # never touches the 50MA
    assert not fires(manas.ManasLinear50Pullback(), mk(closes, highs=highs, lows=lows2))


def test_manas_bottom_reversal_needs_strong_prior_advance_falling_volume_and_turn():
    closes = np.concatenate([np.linspace(50, 100, 123), [96.0, 94.5, 93.0, 92.0, 91.0, 90.5, 91.5]])
    opens = np.concatenate([[closes[0]], closes[:-1]])
    opens[-1] = 91.0
    highs = np.maximum(opens, closes) * 1.002
    lows = np.minimum(opens, closes) * 0.998
    highs[-2] = 91.8                        # the prior bar's high; today closes above it
    vols = np.full(len(closes), 1e6)
    vols[-6:-1] = [2.0e6, 1.8e6, 1.5e6, 1.0e6, 0.9e6]   # falling volume on the down days
    closes2 = closes.copy()
    closes2[-1] = 93.0                       # a rebound that closes above the prior high
    s = mk(closes2, vols, opens=opens, highs=highs, lows=lows)
    assert fires(manas.ManasBottomReversal(), s, MKT_CHOP)
    vols2 = vols.copy()
    vols2[-6:-1] = [0.9e6, 1.0e6, 1.5e6, 1.8e6, 2.0e6]   # rising volume on the sell-off: no exhaustion
    assert not fires(manas.ManasBottomReversal(), mk(closes2, vols2, opens=opens, highs=highs, lows=lows), MKT_CHOP)


def test_manas_quiet_base_breakout_after_advance_and_range_contraction():
    closes = np.concatenate([np.linspace(60, 100, 70), 100 + 0.3 * np.sin(np.arange(40)), [102.0]])
    highs = closes * 1.01
    lows = closes * 0.99
    highs[-11:-1] = closes[-11:-1] * 1.001      # last ten bars: tight ranges
    lows[-11:-1] = closes[-11:-1] * 0.999
    vols = np.full(len(closes), 1e6)
    vols[-1] = 2e6
    s = mk(closes, vols, highs=highs, lows=lows)
    assert fires(manas.ManasQuietBaseBreakout(), s)
    closes2 = closes.copy()
    closes2[-1] = 100.5                          # no close through the base high
    assert not fires(manas.ManasQuietBaseBreakout(), mk(closes2, highs=highs, lows=lows))


def test_manas_svro_settled_volume_range_breakout():
    closes = np.concatenate([np.linspace(80, 100, 80), np.full(10, 99.5), [101.5]])
    highs = closes * 1.01
    lows = closes * 0.99
    highs[80:90] = 99.8
    lows[80:90] = 99.2
    vols = np.concatenate([np.full(80, 1.5e6), np.full(10, 0.5e6), [2.0e6]])
    s = mk(closes, vols, highs=highs, lows=lows)
    assert fires(manas.ManasSVRO(), s)
    closes2 = closes.copy()
    closes2[-1] = 100.5                          # inside the old range top
    assert not fires(manas.ManasSVRO(), mk(closes2, vols, highs=highs, lows=lows))


# ---------------------------------------------------------------------------------------------------------------- Umang
def test_umang_spurt_needs_ma_confluence_touch_and_range_expansion():
    closes = np.full(70, 100.0) + 0.1 * np.sin(np.arange(70))
    closes = closes.copy()
    highs = closes * 1.005
    lows = closes * 0.995
    e21 = ema(closes, 21)[-2]
    s50 = sma(closes, 50)[-2]
    lows[-4:-1] = min(e21, s50) * 0.999     # the low touches both the 21-EMA and the 50-SMA
    closes[-1] = closes[-2] + 2.0
    highs[-2] = closes[-2] * 1.002
    highs[-1], lows[-1] = closes[-1] + 3.0, closes[-1] - 2.0
    s = mk(closes, highs=highs, lows=lows)
    assert fires(umang.UmangSpurt(), s)
    lows2 = lows.copy()
    lows2[-4:-1] = 110.0                    # no touch of the moving averages
    assert not fires(umang.UmangSpurt(), mk(closes, highs=highs, lows=lows2))


def test_umang_ep_fires_only_on_the_filing_day_zero():
    closes = np.concatenate([np.linspace(100, 101, 40), [105.0]])
    opens = np.concatenate([[closes[0]], closes[:-1]])
    opens[-1] = 104.0
    highs = np.maximum(opens, closes) * 1.0005
    lows = np.minimum(opens, closes) * 0.998
    vols = np.full(len(closes), 1e6)
    vols[-1] = 5e6
    base = mk(closes, vols, opens=opens, highs=highs, lows=lows)
    assert not fires(umang.UmangEpGapVolume(), base)                          # no filing: no event
    assert fires(umang.UmangEpGapVolume(), filed(mk(closes, vols, opens=opens, highs=highs, lows=lows), '2026-10-30', '11:00', 'During'))
    # filed after the close on the previous session: the next session is Day 0 (today)
    assert fires(umang.UmangEpGapVolume(), filed(mk(closes, vols, opens=opens, highs=highs, lows=lows), '2026-10-29', '17:00', 'After'))
    # filed during market hours on the previous session: that session was Day 0, so today is not the event day
    assert not fires(umang.UmangEpGapVolume(), filed(mk(closes, vols, opens=opens, highs=highs, lows=lows), '2026-10-29', '11:00', 'During'))


def test_umang_dep_and_ep_wrappers_read_the_archetype_row():
    s = mk(np.full(40, 100.0))
    s.arch = [dict(archetype='dEP', state='STALKING', status='WATCH', trigger=dict(price=102.0), stop=dict(price=99.0))]
    dep = [x for x in umang.SETUPS if getattr(x, 'archetype', None) == 'dEP'][0]
    assert dep.detect(s, MKT_CHOP).trigger == 102.0
    assert dep.intended(MKT_CHOP) and not dep.intended(MKT_UP)


# ---------------------------------------------------------------------------------------------------------------- Sakata / Dalton
def test_sakata_cheat_pivot_breaks_a_tight_range_in_the_middle_third():
    closes = np.concatenate([np.linspace(60, 100, 210), np.tile([90.0, 110.0], 20), [101.0, 101.1, 101.2, 102.0]])
    highs = closes * 1.01
    lows = closes * 0.99
    highs[-4:-1] = closes[-4:-1] + 0.1
    lows[-4:-1] = closes[-4:-1] - 0.1
    s = mk(closes, highs=highs, lows=lows)
    assert fires(sakata_dalton.SakataCheatPivot(), s, MKT_CHOP)
    closes2 = closes.copy()
    closes2[-1] = 101.1                     # no break of the tight range
    assert not fires(sakata_dalton.SakataCheatPivot(), mk(closes2, highs=highs, lows=lows), MKT_CHOP)


def test_sakata_flag_breaks_a_shallow_mast_after_a_pole():
    closes = np.concatenate([np.full(30, 100.0), np.linspace(101, 130, 15), np.linspace(128.0, 127.0, 12), [126.5, 127.8, 129.0]])
    highs = closes * 1.002
    lows = closes * 0.998
    highs[-9:-1] = 128.3
    s = mk(closes, highs=highs, lows=lows)
    assert fires(sakata_dalton.SakataFlag(), s)
    closes2 = closes.copy()
    closes2[-1] = 127.0                     # no close through the flag high
    assert not fires(sakata_dalton.SakataFlag(), mk(closes2, highs=highs, lows=lows))


def test_sakata_flush_reclaim_after_a_flush_below_the_20_day_low():
    closes = np.full(40, 100.0)
    closes[-4] = 92.0
    closes[-2] = 98.0
    closes[-1] = 101.0
    lows = closes * 0.998
    lows[-4] = 91.5
    vols = np.full(40, 1e6)
    vols[-4] = 3e6
    vols[-1] = 2e6
    s = mk(closes, vols, lows=lows, highs=closes * 1.002)
    assert fires(sakata_dalton.SakataFlushReclaimOrDefault(), s, MKT_CHOP) if False else fires(
        [x for x in sakata_dalton.SETUPS if x.setup_id == 'SAKATA_FLUSH_RECLAIM'][0], s, MKT_CHOP)
    closes2 = closes.copy()
    closes2[-1] = 98.5                      # the reclaim of the 20-SMA fails
    assert not fires([x for x in sakata_dalton.SETUPS if x.setup_id == 'SAKATA_FLUSH_RECLAIM'][0],
                     mk(closes2, vols, lows=lows, highs=closes2 * 1.002), MKT_CHOP)


# ---------------------------------------------------------------------------------------------------------------- Chhirag
def test_chhirag_first_pocket_pivot_after_decline_and_ma_convergence():
    closes = np.concatenate([np.full(24, 120.0), [130.0], np.linspace(129, 100, 16), 100.0 + 0.2 * (np.arange(44) % 2)])
    closes = closes[:85]
    highs = closes * 1.01
    lows = closes * 0.99
    highs[-7:-1] = closes[-7:-1] * 1.001
    lows[-7:-1] = closes[-7:-1] * 0.999
    closes[-2] = 100.2
    closes[-1] = 100.9
    highs[-1], lows[-1] = 101.0, 100.4
    vols = np.full(85, 1e6)
    vols[-1] = 1.5e6
    s = mk(closes, vols, highs=highs, lows=lows)
    assert fires(chhirag.ChhiragFirstPocketPivot(), s, MKT_CHOP)
    assert chhirag.ChhiragFirstPocketPivot().intended(MKT_CHOP) and not chhirag.ChhiragFirstPocketPivot().intended(MKT_UP)


def test_chhirag_continuation_pivot_in_an_uptrend_pullback():
    closes = np.concatenate([np.linspace(50, 118, 220), np.tile([118.0, 118.3], 5), [119.5]])
    highs = closes * 1.01
    lows = closes * 0.99
    highs[-7:-1] = closes[-7:-1] * 1.002
    lows[-7:-1] = closes[-7:-1] * 0.998
    highs[-1], lows[-1] = 119.8, 118.8
    vols = np.full(len(closes), 1e6)
    vols[-1] = 2e6
    s = mk(closes, vols, highs=highs, lows=lows)
    assert fires(chhirag.ChhiragContinuationPivot(), s)
    closes2 = closes.copy()
    closes2[-1] = 116.0                    # below the rising 50-session average: no pivot
    assert not fires(chhirag.ChhiragContinuationPivot(), mk(closes2, vols, highs=highs, lows=lows))


def test_chhirag_power_play_impulse_shallow_pullback_and_reaction():
    closes = np.concatenate([np.full(20, 100.0), np.linspace(101, 130, 10), [128.0, 127.5, 128.5, 127.0, 128.0, 127.8, 128.2, 127.6],
                             [128.0, 129.5]])
    highs = closes * 1.003
    lows = closes * 0.997
    vols = np.concatenate([np.full(20, 1e6), np.full(10, 2e6), np.full(8, 0.8e6), [1e6, 1e6]])
    s = mk(closes, vols, highs=highs, lows=lows)
    assert fires(chhirag.ChhiragPowerPlay(), s)
    closes2 = closes.copy()
    closes2[-1] = 128.0                    # no reaction above the prior-day high
    assert not fires(chhirag.ChhiragPowerPlay(), mk(closes2, vols, highs=highs, lows=lows))


def test_chhirag_wib_mother_child_needs_structure_and_delivery_z():
    n = 100
    closes = np.concatenate([np.linspace(60, 100, 70), 100 + np.linspace(0, 3, 30)])
    highs = closes * 1.004
    lows = closes * 0.996
    highs[-11:-1] = closes[-11:-1] * 1.001    # recent ten bars are tight (compression)
    lows[-11:-1] = closes[-11:-1] * 0.999
    highs[-2], lows[-2] = 103.3, 101.0        # mother bar on the right side of the base
    highs[-1], lows[-1] = 102.8, 101.5        # inside bar
    vols = np.full(n, 1e6)
    vols[-6:-1] = 0.5e6
    rng = np.random.default_rng(2)
    deliv = 30 + rng.normal(0, 1.5, n)
    deliv[-1] = 70.0
    s = mk(closes, vols, highs=highs, lows=lows, deliv=deliv)
    setup = chhirag.ChhiragWibMotherChild()
    assert setup.needs == ('deliv',)
    deliv2 = deliv.copy()
    deliv2[-1] = 31.0                       # no delivery spike: Z below 2
    assert not fires(setup, mk(closes, vols, highs=highs, lows=lows, deliv=deliv2))
    assert not fires(setup, mk(closes, vols, highs=highs, lows=lows, deliv=None))   # missing input never fires


def test_chhirag_launch_pad_breaks_a_converged_tight_band():
    closes = np.full(230, 100.0) + 0.1 * np.sin(np.arange(230))
    highs = closes * 1.01
    lows = closes * 0.99
    highs[-11:-1] = closes[-11:-1] * 1.001
    lows[-11:-1] = closes[-11:-1] * 0.999
    closes = closes.copy()
    closes[-1] = 101.5
    vols = np.full(230, 1e6)
    vols[-1] = 2e6
    assert fires(shared.LaunchPad(), mk(closes, vols, highs=highs, lows=lows))


# ---------------------------------------------------------------------------------------------------------------- wrappers (all)
def test_every_builder_and_archetype_wrapper_fires_only_when_its_row_is_present():
    wrappers = [s for s in D.ALL_SETUPS if isinstance(s, (TagWrap, ArchWrap))]
    assert len(wrappers) == 23
    for w in wrappers:
        s = mk(np.full(40, 100.0))
        if isinstance(w, TagWrap):
            s.tags = {w.tag: dict(pivot=101.0, stop=99.0, state='at', band='normal')}
        else:
            s.arch = [dict(archetype=w.archetype, state='STALKING', status='TRIGGER_READY', trigger=dict(price=101.0), stop=dict(price=99.0))]
        if w.disabled_reason:
            assert not w.intended(MKT_UP) and not w.intended(MKT_CHOP), w.setup_id
            continue
        if w.setup_id == 'SAKATA_UNDERCUT_RALLY_TAG':          # strict tag: needs bar structure too (see test_teachers_r3.py)
            continue
        assert w.detect(s, MKT_UP) is not None or w.detect(s, MKT_CHOP) is not None, w.setup_id
        assert w.detect(mk(np.full(40, 100.0)), MKT_UP) is None, w.setup_id


# ---------------------------------------------------------------------------------------------------------------- filings, universe, gates
def test_timing_from_clock_uses_the_market_hours_window():
    assert timing_from_clock('09:14') == 'Pre'
    assert timing_from_clock('09:15') == 'During'
    assert timing_from_clock('15:30') == 'During'
    assert timing_from_clock('15:31') == 'After'
    assert timing_from_clock(None) is None


def test_results_loader_keeps_latest_results_filing_and_its_timing(tmp_path):
    rows = [
        dict(symbol='AAA', is_results=True, ts='2026-10-30T11:05:00'),
        dict(symbol='AAA', is_results=True, ts='2026-10-28T17:20:00'),       # older: the 10:30 filing wins
        dict(symbol='BBB', is_results=True, ts='2026-10-29T16:10:00'),
        dict(symbol='CCC', is_results=False, ts='2026-10-30T10:00:00'),       # not a results filing
        dict(symbol='DDD', is_results=True, ts='2026-09-01T10:00:00'),        # outside the window
    ]
    p = tmp_path / 'ann.jsonl'
    p.write_text('\n'.join(json.dumps(r) for r in rows) + '\n', encoding='utf-8')
    got = D.load_results_filings('2026-10-30', path=str(p))
    assert got['AAA']['timing'] == 'During' and got['AAA']['date'] == '2026-10-30'
    assert got['BBB']['timing'] == 'After' and got['BBB']['date'] == '2026-10-29'
    assert 'CCC' not in got and 'DDD' not in got


def test_reaction_day_for_a_pre_open_filing_is_the_filing_day():
    dates = business_dates(5)
    assert reaction_day_index(dates[-1], 'Pre', dates) == 4


def test_liquid_universe_uses_trailing_median_turnover_and_prints():
    n = 30
    dates = pd.to_datetime(business_dates(n))
    close = pd.DataFrame({'GOOD': np.full(n, 100.0), 'THIN': np.full(n, 100.0), 'FEW': np.full(n, 100.0)}, index=dates)
    turn = pd.DataFrame({'GOOD': np.full(n, 150.0), 'THIN': np.full(n, 40.0), 'FEW': np.full(n, 500.0)}, index=dates)
    turn.loc[dates[:-10], 'FEW'] = np.nan                         # only 10 prints in the window
    uni, rule = D.liquid_universe({'close': close, 'turnover_lacs': turn}, dates[-1].strftime('%Y-%m-%d'))
    assert uni == ['GOOD']
    assert 'Rs 1 Cr' in rule


def test_thin_chasing_and_tight_stop_are_graded_down_not_dropped():
    # owner rule (2026-11-01): grade, do not block. The three universal checks lower the score and name the failed rule; the row stays.
    from teachers.base import Setup, Signal
    from teachers import grade as G
    m = MKT_UP
    s = mk(np.full(40, 100.0))
    s.adtv_cr = 0.5
    g = G.grade('MANAS', s, m, Signal('X', 'MANAS', 101, 99, 'E', 5, [], 'm', 'S', {}, 'MANUAL'))
    assert 'LIQUIDITY_FLOOR' in g['failed'] and 'CK-039' in g['rules_failed']
    s2 = mk(np.r_[np.full(36, 100.0), [110, 118, 122, 122]])
    s2.adtv_cr = 5.0
    g2 = G.grade('MANAS', s2, m, Signal('X', 'MANAS', 122.5, 110, 'E', 5, [], 'm', 'S', {}, 'MANUAL'))
    assert 'NO_CHASE_FOUR_DAY_RUN' in g2['failed'] and 'MA-062' in g2['rules_failed']
    s3 = mk(np.full(40, 100.0), rng=0.01)
    s3.adtv_cr = 5.0
    tight = G.grade('MANAS', s3, m, Signal('X', 'MANAS', 101, 99.5, 'E', 5, [], 'm', 'S', {}, 'MANUAL'))
    assert 'STOP_WIDTH_VALIDITY' in tight['failed'] and 'MA-179' in tight['rules_failed']      # 1.5 pct stop vs ~2 pct ADR: too tight
    wide = G.grade('MANAS', s3, m, Signal('X', 'MANAS', 101, 80, 'E', 5, [], 'm', 'S', {}, 'MANUAL'))
    assert 'STOP_WIDTH_VALIDITY' in wide['passed']                                                 # a wide stop is a size issue, not a failed grade
    # and the dispatcher no longer drops a fired row over these checks
    class Chase(Setup):
        teacher = 'MANAS'
        setup_id = 'CHASE_TEST'
        intended_states = ('EXPANDING',)
        evidence = ('MA-062',)

        def detect(self, st, mk_):
            return self.fire(122.5, 110, st)
    res = D.dispatch({'X': s2}, MKT_UP, setups=[Chase()], shadow=False)
    rows = res['fired'].get('X') or []
    assert len(rows) == 1 and 'NO_CHASE_FOUR_DAY_RUN' in rows[0]['grade']['failed']
    assert res['diag']['CHASE_TEST']['graded_down_by'] == {'NO_CHASE_FOUR_DAY_RUN': 1}
    assert 'MA-062' not in rows[0]['evidence']                                                      # a failed rule is never cited as evidence


# ---------------------------------------------------------------------------------------------------------------- MBI, coverage
def test_mbi_scores_all_seven_candidates_and_flags_the_oversold_direction():
    rng = np.random.default_rng(3)
    n = 260
    cols = {f'X{i}': 100 * np.exp(np.cumsum(rng.normal(0, 0.02, n))) for i in range(120)}
    close = pd.DataFrame(cols, index=pd.to_datetime(business_dates(n)))
    res = mbi_em(close)
    assert res['state'] in ('GREEN', 'NEUTRAL', 'RED')
    assert len(res['components']) == 7
    for span in (10, 20, 50, 200):
        c = res['components'][f'pct_above_{span}ema']
        assert c['colour'] in ('green', 'orange', 'white') and 'UM-069' in c['basis']
    assert set(res['not_scored']) == {'new_52w_highs_lows', 'roc_of_ratios'}


def test_coverage_map_accounts_for_every_eod_rule_and_names_a_reason_for_each_gap():
    res = rule_map.build_map()
    ids = [r['id'] for r in res['rows']]
    assert len(ids) == len(set(ids)) and len(ids) > 500
    for r in res['rows']:
        assert r['status'] in ('IN_SETUP', 'IN_GATE', 'IN_GRADE', 'PARTIAL', 'IN_MARKET', 'IN_FEATURE', 'IN_EXIT', 'IN_SIZING', 'IN_STATE',
                               'IN_FOOTPRINT', 'NOT_SCORED', 'ROUTINE', 'NOT_YET'), r
        assert r['where'], r
    s = res['summary']
    assert s['total_eod_rules'] == len(res['rows'])
    assert sum(s['by_status'].values()) == s['total_eod_rules']

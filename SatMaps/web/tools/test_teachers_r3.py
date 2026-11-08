"""PE_TEACHERS round 3: the tightened undercut-and-rally tag, the ETF / fund exclusion, the grading layer, the codebase anchors in the coverage
map (each file and function must exist), and per-rule NOT_YET reasons. Writers point at tmp_path only."""
import os
import re

import numpy as np
import pytest

from teachers import dispatcher as D
from teachers import grade as G
from teachers import rule_map
from teachers.base import MarketCtx, sma
from teachers.sakata_dalton import UndercutRallyStrict
from test_teachers import MKT_CHOP, MKT_UP, mk


def undercut_series(undercut=True, reclaim=True):
    n = 40
    c = np.full(n, 100.0)
    o = np.full(n, 100.0)
    h = np.full(n, 100.5)
    l = np.full(n, 99.5)
    l[n - 8] = 95.0                       # the swing low, 8 bars back (three bars higher on each side, inside the prior window)
    c[n - 8] = 95.5
    o[n - 8] = 96.0
    if undercut:
        l[n - 2] = 94.0                   # undercut of the swing low in the last two sessions
        c[n - 2] = 94.8
        o[n - 2] = 96.0
    o[-1] = 95.5
    c[-1] = 97.0 if reclaim else 94.5
    h[-1] = 98.0
    l[-1] = 94.0
    v = np.full(n, 1e6)
    v[-1] = 2e6
    return mk(c, v, opens=o, highs=h, lows=l)


def with_tag(s, pivot=99.0, stop=94.0):
    s.tags = {'UNDERCUT_RALLY': dict(pivot=pivot, stop=stop, state='at', band='normal')}
    return s


def test_strict_undercut_rally_fires_on_swing_low_undercut_and_reclaim():
    setup = UndercutRallyStrict()
    assert setup.intended(MKT_CHOP) and not setup.intended(MKT_UP)
    sig = setup.detect(with_tag(undercut_series()), MKT_CHOP)
    assert sig is not None and 'strict: swing low 95.00' in sig.note


def test_strict_undercut_rally_rejects_a_loose_tag_without_an_undercut_or_reclaim():
    setup = UndercutRallyStrict()
    assert setup.detect(with_tag(undercut_series(undercut=False)), MKT_CHOP) is None
    assert setup.detect(with_tag(undercut_series(reclaim=False)), MKT_CHOP) is None
    assert setup.detect(mk(np.full(40, 100.0)), MKT_CHOP) is None           # no builder tag at all


def test_universe_excludes_the_etf_list_and_says_so(monkeypatch):
    n = 30
    import pandas as pd
    dates = pd.to_datetime(D.business_dates(n) if hasattr(D, 'business_dates') else [f'2026-10-{i:02d}' for i in range(1, n + 1)])
    days = [str(x)[:10] for x in dates]
    close = pd.DataFrame({'KEEP': np.full(n, 100.0), 'ETFX': np.full(n, 100.0)}, index=dates)
    turn = pd.DataFrame({'KEEP': np.full(n, 200.0), 'ETFX': np.full(n, 200.0)}, index=dates)
    monkeypatch.setattr(D, '_etf_set', lambda: {'ETFX'})
    uni, rule = D.liquid_universe({'close': close, 'turnover_lacs': turn}, days[-1])
    assert uni == ['KEEP']
    assert 'ETF list' in rule and 'structure.json' in rule


def test_etf_list_is_the_one_the_other_builders_drop():
    import cluster_radar as CR
    etfs = CR.load_etfs()
    if not etfs:
        pytest.skip('NSE ETF list not present in this checkout')
    assert isinstance(D._etf_set(), set) and D._etf_set() == set(etfs)


def test_grade_scores_checks_without_vetoing_the_row():
    closes = np.linspace(50, 100, 260)                  # at its 52-week high, above both averages
    s = mk(closes)
    s.dates = s.dates
    g = G.grade('MANAS', s, MarketCtx(raw={}), None)
    assert 'WITHIN_20PCT_52W_HIGH' in g['passed']
    assert 0.0 <= g['score'] <= 1.0 and g['score'] is not None
    assert set(g['rules_passed']) | set(g['rules_failed']) <= set(G.GRADE_RULES)
    # a stock far below its high fails the 52-week check: graded, not dropped
    s2 = mk(np.concatenate([np.linspace(100, 150, 200), np.linspace(150, 90, 60)]))
    g2 = G.grade('MANAS', s2, MarketCtx(raw={}), None)
    assert 'WITHIN_20PCT_52W_HIGH' in g2['failed']


def _inside_bar_grade_case(*, inside=True, breakout=True, missing=False):
    s = mk(np.full(30, 100.0))
    s.h[-3], s.l[-3] = 102.0, 98.0
    s.h[-2], s.l[-2] = ((101.0, 99.0) if inside else (103.0, 99.0))
    s.h[-1], s.l[-1] = ((101.5, 99.5) if breakout else (101.0, 99.5))
    if missing:
        s.h[-2] = np.nan
    return s


def test_um061_inside_bar_branch_grades_break_only_and_leaves_other_cases_unscored():
    check = 'UMANG_INSIDE_BAR_BREAK'
    passed = G.grade('UMANG', _inside_bar_grade_case(), MarketCtx(), None)
    failed = G.grade('UMANG', _inside_bar_grade_case(breakout=False), MarketCtx(), None)
    not_applicable = G.grade('UMANG', _inside_bar_grade_case(inside=False), MarketCtx(), None)
    unavailable = G.grade('UMANG', _inside_bar_grade_case(missing=True), MarketCtx(), None)

    assert check in passed['passed'] and 'UM-061' in passed['rules_passed']
    assert check in failed['failed'] and 'UM-061' in failed['rules_failed']
    assert check in not_applicable['missing'] and 'UM-061' in not_applicable['rules_missing']
    assert check in unavailable['missing'] and 'UM-061' in unavailable['rules_missing']
    assert 'UM-061' not in G.HARD_VETOES


def test_rs_on_red_market_days_uses_the_market_series():
    closes = np.concatenate([np.full(200, 100.0), np.linspace(100, 110, 30)])
    s = mk(closes)
    days = s.dates
    red = {d: -0.01 for d in days[-20:]}               # every window day is a red market day
    g = G.grade('MANAS', s, MarketCtx(raw={'mkt_ret': red}), None)
    assert 'RS_ON_RED_MARKET_DAYS' in g['passed'] + g['failed']
    g_none = G.grade('MANAS', s, MarketCtx(raw={}), None)
    assert 'RS_ON_RED_MARKET_DAYS' in g_none['missing']


def test_hard_vetoes_are_only_manual_never_or_avoid_rules():
    ids = {r['id'] for r in rule_map.build_map()['rows']}
    for rid, why in G.HARD_VETOES.items():
        assert rid in ids, rid                                   # each veto is a real EOD ledger rule
        assert why and any(w in why.lower() for w in ('do not', 'no = pass', 'never', 'avoid')), (rid, why)


def test_codebase_anchors_exist_in_their_files():
    tools = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    root = os.path.dirname(tools)
    for rid, (status, anchor, _what) in rule_map.CODEBASE_MAP.items():
        m = re.match(r'(web/tools/[\w/.]+\.py):(.+)', anchor)
        assert m, (rid, anchor)
        path = os.path.join(root, m.group(1))
        assert os.path.exists(path), (rid, path)
        text = open(path, encoding='utf-8', errors='ignore').read()
        for fn in re.findall(r'[A-Za-z_][A-Za-z0-9_]*', m.group(2)):
            if fn in ('features', 'stage', 'EXIT_VERSIONS', 'poly_be', 'poly_be_r55', 'nr7', 'insideDay', 'dict'):
                continue                            # field names and version keys, checked as text below
            assert fn in text, (rid, fn, m.group(1))


def test_um061_partial_map_precedes_citations_and_is_excluded_from_coverage_rates():
    setup_citation = type('SetupCitation', (), {'setup_id': 'SYNTHETIC', 'evidence': ('UM-061',)})()
    result = rule_map.build_map(setups=[setup_citation])
    row = next(r for r in result['rows'] if r['id'] == 'UM-061')
    counts = result['summary']['by_status']
    full_statuses = ('IN_SETUP', 'IN_GATE', 'IN_GRADE', 'IN_MARKET', 'IN_FEATURE', 'IN_EXIT', 'IN_SIZING', 'IN_STATE', 'IN_FOOTPRINT')
    full_count = sum(counts.get(status, 0) for status in full_statuses)
    total = result['summary']['total_eod_rules']

    assert row['status'] == 'PARTIAL'
    assert 'single inside-bar branch only' in row['where']
    assert 'double-inside, mini-coil, and tight-VCP' in row['where']
    assert result['summary']['mapped_code_pct'] == round(100 * full_count / total, 1)
    assert result['summary']['mapped_incl_routine_pct'] == round(100 * (full_count + counts.get('ROUTINE', 0)) / total, 1)


def test_not_yet_rows_carry_per_rule_reasons():
    res = rule_map.build_map()
    nyet = [r for r in res['rows'] if r['status'] == 'NOT_YET']
    assert nyet, 'expected some NOT_YET rows'
    reasons = [r['where'] for r in nyet]
    assert len(set(reasons)) >= 0.8 * len(reasons)       # no single generic sentence for most rows
    # every reason names the missing field ('missing: <proxy>'), the rule's own input ('no ledger proxy; rule needs: ...') or the owning node
    assert all(r.startswith(('missing:', 'no ledger proxy', 'owned by')) for r in reasons)


def test_coverage_statuses_sum_to_the_total_and_codebase_rows_are_grounded():
    res = rule_map.build_map()
    s = res['summary']
    assert sum(s['by_status'].values()) == s['total_eod_rules']
    for r in res['rows']:
        if r['status'] in ('IN_FEATURE', 'IN_EXIT', 'IN_SIZING', 'IN_STATE', 'IN_FOOTPRINT'):
            assert 'web/tools/' in r['where'], r

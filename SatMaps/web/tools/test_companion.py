"""PE_COMPANION: bundle shape, router fallback, size cap, glossary parse, journal import (idempotent, rejects, positions/trades schema), and the
refresh_all wiring. Every write goes to tmp_path; the only real file read is the glossary.ts parse (read-only)."""
import datetime as dt
import json
import os
import sys
import types

import pytest

import companion as CP
import positions as P
import refresh_all as R
import w6_common as C

SESSION = '2026-10-30'
NEXT = '2026-11-02'
DAY = dt.date(2026, 10, 30)
IGIL_ROW = '2026-10-30|security:IGIL|EARNINGS_REACTION'

BHAV = (
    'SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN_PRICE, HIGH_PRICE, LOW_PRICE, LAST_PRICE, CLOSE_PRICE, AVG_PRICE\n'
    'IGIL, EQ, 30-Oct-2026, 410, 416, 425, 415, 420, 421, 420\n'
    'BEX, BE, 30-Oct-2026, 10, 10, 10.5, 9, 9.8, 9.9, 9.8\n'
)

GLOSSARY_TS = '''export const GLOSSARY: Readonly<Record<string, GlossaryEntry>> = {
  // comment line
  STRIKE: e("Bounce window", "Bounce window (code STRIKE): the market is bouncing."),
  "brake.ON": e("Sizes halved", "Brake ON (x0.5). Code: brake.active."),
  NOISE: { face: "", hover: "Presence state NOISE: counted.", hidden: true },
  NOTE: e("Quote", "Says \\"legacy\\" name: sell-off."),
};

// trailing code
'''


def _arm_row(**over):
    row = {'row_id': IGIL_ROW, 'subject': 'IGIL', 'lane': 'EARNINGS_REACTION', 'variant': 'dEP', 'lifecycle_state': 'ARMED',
           'attention_rank': 1, 'maturity': 'HISTORICALLY_STUDIED', 'actionable': {'value': True, 'reasons': ['x']},
           'trigger': {'type': 'dEP-A', 'price': 420.65}, 'invalidation': [{'rule': 'l1_kill_switch', 'hit': False}],
           'exit_policy': {'text': 'T1'}, 'horizon': {'sessions': 8}, 'expiry': NEXT, 'sizing': {'label': 'PILOT', 'shares': 7},
           'evidence': [{'ref': 'x', 'kind': 'inferred', 'text': 't'}], 'countercase': ['c'],
           'plan': {'entry': 420.65, 'stop': 372.04, 'target': None}, 'stale': False, 'big': 'x' * 50}
    row.update(over)
    return row


@pytest.fixture
def env(tmp_path):
    """Every input and output of companion.py under tmp_path. Returns the path overrides dict."""
    data = tmp_path / 'data'
    bundle = data / 'companion'
    pos = tmp_path / 'positions'
    decisions = tmp_path / 'decisions'
    bhav = tmp_path / 'bhav'
    for d in (data, bundle, pos, decisions, bhav):
        d.mkdir(parents=True, exist_ok=True)
    (data / 'decisions.json').write_text(json.dumps({
        'session': SESSION, 'run_status': 'OK', 'rows': [
            _arm_row(),
            _arm_row(row_id='2026-10-30|security:AAA|PRESENCE', subject='AAA', lane='PRESENCE', lifecycle_state='TRIGGERED', attention_rank=2),
            _arm_row(row_id='2026-10-30|security:BBB|IN_PLAY', subject='BBB', lane='IN_PLAY', lifecycle_state='DISCOVERED'),
        ]}), encoding='utf-8')
    (decisions / f'decisions_{NEXT}.json').write_text(json.dumps({'session': NEXT, 'rows': [{
        'ledger_key': f'{NEXT}|IGIL|EP|v1.1.0', 'symbol': 'IGIL', 'lane': 'EP', 'version': 'v1.1.0', 'maturity': 'EXPERIMENTAL',
        'status': 'STALK', 'reason': 'gated: not ACT', 'size_mult': 0.0, 'entry': 420.65, 'stop': 372.04, 'entry_mode': 'E2',
        'exit_rule': 'X5', 'liquidity_tier': '10to50cr', 'horizon': 5, 'rank': 999, 'act_ok': False, 'cell': None}]}), encoding='utf-8')
    (data / 'setups.json').write_text(json.dumps({'session': SESSION, 'regime': {'state': 'RECOVERY', 'daysSinceFlush': 4,
                                                  'context': {'breadthAbove50Pct': 22.8}},
                                                  'snipes': {'sizeMultiplier': 0.5, 'brake': {'active': False}}}), encoding='utf-8')
    (data / 'presence.json').write_text(json.dumps({'session': SESSION, 'regime': {'state': 'RECOVERY'}, 'rows': [
        {'s': 'AAA', 'rank': 1, 'tier': 'IGNITED', 'score': 0.9, 'chips': ['x'], 'internal': 'drop me'},
        {'s': 'BBB', 'rank': 2, 'tier': 'BUILDING', 'score': 0.5}]}), encoding='utf-8')
    (data / 'today_slice.json').write_text(json.dumps({'session': SESSION, 'groups': {
        'industry': [{'name': 'Chemicals', 'ind': 'Chemicals', 'count': 3, 'up20': [['2026-10-30', 60, 10]], 'win': {'1D': {}}}],
        'theme': []}}), encoding='utf-8')
    (data / 'ep.json').write_text(json.dumps({'session': SESSION, 'counts': {'n': 1}, 'study': {}, 'recent': [{'s': 'BOROLTD'}]}), encoding='utf-8')
    (data / 'ipo.json').write_text(json.dumps({'session': SESSION, 'nseListAsOf': '2026-10-28', 'counts': {}, 'cohort': [],
                                               'items': [{'s': 'ZZZ', 'kind': 'IPO'}]}), encoding='utf-8')
    (data / 'positions_copilot.json').write_text(json.dumps({'asof': SESSION, 'status': 'NO_POSITIONS', 'positions': [], 'limits': {},
                                                             'summary': {}}), encoding='utf-8')
    glossary = tmp_path / 'glossary.ts'
    glossary.write_text(GLOSSARY_TS, encoding='utf-8')
    holidays = tmp_path / 'nse_holidays.json'
    holidays.write_text(json.dumps({'2026': ['2026-01-26'], 'status': {'2026': 'official'}}), encoding='utf-8')
    (bhav / 'sec_bhavdata_full_30102026.csv').write_text(BHAV, encoding='utf-8')
    return {
        'data': str(data), 'bundle_dir': str(bundle), 'latest': str(bundle / 'companion_latest.json'),
        'journal': str(bundle / f'companion_journal_{SESSION}.jsonl'),
        'positions': str(pos / 'positions.json'), 'trades': str(pos / 'trades.jsonl'), 'ledger': str(pos / 'applied.json'),
        'rejects': str(pos / f'rejects_{SESSION}.jsonl'), 'bhav_dir': str(bhav),
        'decisions': str(data / 'decisions.json'), 'decisions_lanes': str(decisions / f'decisions_{NEXT}.json'),
        'setups': str(data / 'setups.json'), 'presence': str(data / 'presence.json'), 'today_slice': str(data / 'today_slice.json'),
        'ep': str(data / 'ep.json'), 'ipo': str(data / 'ipo.json'), 'positions_copilot': str(data / 'positions_copilot.json'),
        'market_state': str(data / 'market_state.json'), 'glossary': str(glossary), 'holidays': str(holidays),
        'risk': str(tmp_path / 'no_risk.json'), 'fno': ['IGIL'],
    }


def _write_journal(env, lines):
    with open(env['journal'], 'w', encoding='utf-8') as fh:
        for ln in lines:
            fh.write(ln if isinstance(ln, str) else json.dumps(ln))
            fh.write('\n')


GOOD_LINES = [
    {'type': 'fill', 'symbol': 'IGIL', 'qty': 7, 'price': 421.0, 'time': '09:31:05', 'row_id': IGIL_ROW},
    {'type': 'fill', 'symbol': 'IGIL', 'qty': 3, 'price': 423.0, 'time': '2026-10-30T10:02:00+05:30', 'row_id': None},
    {'type': 'exit', 'symbol': 'IGIL', 'qty': 4, 'price': 424.0, 'time': '11:15:00'},
    {'type': 'signal_fired', 'symbol': 'IGIL', 'time': '09:20:00', 'row_id': IGIL_ROW},
    {'type': 'note', 'text': 'tablet restarted', 'time': '12:00:00'},
]


# ---------------------------------------------------------------- bundle
def test_bundle_round_trip_has_the_contract_shape(env):
    res = CP.write_bundle(SESSION, env)
    assert res['status'] == 'OK' and res['bytes'] < CP.MAX_BUNDLE_BYTES
    doc = json.load(open(os.path.join(env['bundle_dir'], f'companion_{SESSION}.json'), encoding='utf-8'))
    assert json.load(open(env['latest'], encoding='utf-8')) == doc, 'latest is the same bundle'
    for key in ('schema', 'session', 'generated', 'router', 'profile', 'plans', 'positions', 'presence', 'groups', 'ep', 'ipo', 'glossary',
                'fnoAuction', 'holidays', 'thresholds', 'journal', 'sources', 'notes'):
        assert key in doc, key
    assert doc['schema'] == 'satmaps-companion-1' and doc['session'] == SESSION and doc['planSession'] == NEXT
    assert doc['thresholds']['preChecks']['firstFifteenRunRatePct'] == 150
    assert doc['thresholds']['preChecks']['entryCutoffIst'] == '12:00'
    assert doc['glossary']['NOISE'] == {'face': '', 'hover': 'Presence state NOISE: counted.', 'hidden': True}


def test_plans_are_armed_or_triggered_decisions_plus_the_frozen_lane_rows(env):
    doc = CP.build_bundle(SESSION, env)
    subjects = [(p['source'], p['subject'], p['lifecycle']) for p in doc['plans']]
    assert ('decisions.json', 'IGIL', 'ARMED') in subjects
    assert ('decisions.json', 'AAA', 'TRIGGERED') in subjects
    assert not any(s == 'BBB' for _, s, _ in subjects), 'DISCOVERED rows are not plans'
    lane = [p for p in doc['plans'] if p['source'] == 'decisions_lanes']
    assert len(lane) == 1 and lane[0]['actionable'] is False and lane[0]['lifecycle'] == 'STALK', 'frozen lane row kept with its own gate'
    assert doc['counts']['plans'] == len(doc['plans']) == 3


def test_missing_market_state_falls_back_to_setups_and_says_so(env):
    doc = CP.build_bundle(SESSION, env)
    r = doc['router']
    assert r['source'].startswith('setups.json') and r['regime'] == 'RECOVERY' and r['daysSinceFlush'] == 4
    assert r['state'] == 'CHOPPY' and r['breadthPct'] == 22.8 and r['sizeMultiplier'] == 0.5


def test_market_state_is_used_when_it_exists(env):
    with open(env['market_state'], 'w', encoding='utf-8') as fh:
        json.dump({'session': SESSION, 'state': 'EXPANDING', 'regime': 'STRIKE', 'daysSinceFlush': 1, 'breadthPct': 61,
                   'sizeMultiplier': 1.0, 'brake': {'active': False}}, fh)
    doc = CP.build_bundle(SESSION, env)
    assert doc['router']['state'] == 'EXPANDING' and doc['router']['source'] == 'market_state.json'


def test_no_setups_means_unknown_router_not_a_guessed_state(env):
    os.remove(env['setups'])
    doc = CP.build_bundle(SESSION, env)
    assert doc['router']['state'] is None and 'MISSING' in doc['router']['source']
    assert any(s['file'] == 'setups.json' and s['status'] == 'MISSING' for s in doc['sources'])


def test_size_cap_trims_lists_and_says_so():
    bundle = {'plans': [], 'notes': [], 'ipo': {'items': [{'s': 'X', 'pad': 'y' * 800} for _ in range(4000)]}}
    text = CP.fit_to_cap(bundle, cap=1_000_000)
    assert len(text.encode('utf-8')) <= 1_000_000
    assert any('size cap: ipo.items trimmed' in n for n in bundle['notes'])
    assert len(bundle['ipo']['items']) < 4000 and json.loads(text)['ipo']['items'] is not None


def test_size_cap_that_cannot_be_met_is_a_named_failure():
    bundle = {'plans': [{'row_id': 'x', 'pad': 'z' * 5000}], 'notes': []}
    with pytest.raises(RuntimeError, match='cap is 100'):
        CP.fit_to_cap(bundle, cap=100)


def test_real_bundle_size_for_the_contract_is_under_the_cap(env):
    # the real glossary parse plus the lists above: the bundle is under the 2 MB cap without trimming in the fixture
    doc = CP.build_bundle(SESSION, env)
    assert len(CP.fit_to_cap(doc).encode('utf-8')) < CP.MAX_BUNDLE_BYTES


# ---------------------------------------------------------------- glossary
def test_glossary_parses_all_three_shapes_and_escapes(tmp_path):
    p = tmp_path / 'g.ts'
    p.write_text(GLOSSARY_TS, encoding='utf-8')
    g = CP._glossary(str(p))
    assert set(g) == {'STRIKE', 'brake.ON', 'NOISE', 'NOTE'}
    assert g['STRIKE']['face'] == 'Bounce window' and 'bouncing' in g['STRIKE']['hover']
    assert g['NOISE']['hidden'] is True and 'hidden' not in g['STRIKE']
    assert g['NOTE']['hover'] == 'Says "legacy" name: sell-off.'


def test_glossary_unreadable_line_fails_loudly(tmp_path):
    with pytest.raises(ValueError, match='unknown shape'):
        CP.parse_glossary('export const GLOSSARY: X = {\n  BAD: foo,\n};\n')
    with pytest.raises(ValueError, match='unreadable line'):
        CP.parse_glossary('export const GLOSSARY: X = {\n  BAD: e("a", "b"),\n  ??? nonsense\n};\n')


def test_real_glossary_is_parsed_from_the_ts_source():
    real = os.path.join(C.WEB, 'src', 'lib', 'glossary.ts')
    g = CP.parse_glossary(open(real, encoding='utf-8').read())
    assert len(g) == 53 and g['NOISE']['hidden'] is True and g['ARMED']['face'] == 'Watch · trigger set'


# ---------------------------------------------------------------- journal
def test_no_journal_writes_nothing(env):
    res = CP.import_journal(SESSION, env)
    assert res['status'] == 'NO_JOURNAL'
    assert not os.path.exists(env['positions']) and not os.path.exists(env['trades']) and not os.path.exists(env['ledger'])


def test_journal_import_merges_fills_and_exits_then_is_idempotent(env):
    _write_journal(env, GOOD_LINES)
    res = CP.import_journal(SESSION, env)
    assert res['status'] == 'OK' and res['applied'] == 5 and res['rejected'] == 0 and res['bhav_checked'] is True
    book = json.load(open(env['positions'], encoding='utf-8'))['positions']
    assert len(book) == 1
    igil = book[0]
    assert igil['symbol'] == 'IGIL' and igil['qty'] == 6
    assert abs(igil['avg_price'] - 421.6) < 1e-9 and igil['entry_date'] == SESSION and igil['source'] == 'companion'
    trades = P.load_trades(env['trades'])[0]
    assert [(t.side, t.qty, t.tag) for t in trades] == [('BUY', 7, 'fill'), ('BUY', 3, 'fill'), ('SELL', 4, 'trim')]
    assert trades[2].realised_pnl == pytest.approx((424.0 - 421.6) * 4)
    assert all(t.id and t.id.startswith('companion:') for t in trades)

    pos_before = open(env['positions'], encoding='utf-8').read()
    trades_before = open(env['trades'], encoding='utf-8').read()
    again = CP.import_journal(SESSION, env)
    assert again['applied'] == 0 and again['duplicates'] == 5
    assert open(env['positions'], encoding='utf-8').read() == pos_before
    assert open(env['trades'], encoding='utf-8').read() == trades_before


def test_full_exit_removes_the_position(env):
    _write_journal(env, [{'type': 'fill', 'symbol': 'IGIL', 'qty': 5, 'price': 420, 'time': '09:40:00'},
                         {'type': 'exit', 'symbol': 'IGIL', 'qty': 5, 'price': 418, 'time': '13:00:00'}])
    res = CP.import_journal(SESSION, env)
    assert res['applied'] == 2
    assert json.load(open(env['positions'], encoding='utf-8'))['positions'] == []
    assert P.load_trades(env['trades'])[0][-1].tag == 'exit'


def test_bad_lines_are_rejected_with_reasons_and_nothing_else_changes(env):
    lines = [
        '{not json',
        '[1, 2]',
        {'type': 'buy', 'symbol': 'IGIL', 'qty': 1, 'price': 420, 'time': '10:00'},
        {'type': 'fill', 'qty': 1, 'price': 420, 'time': '10:00'},
        {'type': 'fill', 'symbol': 'NIFTY 50', 'qty': 1, 'price': 420, 'time': '10:00'},
        {'type': 'fill', 'symbol': 'IGIL', 'qty': 1, 'price': 420, 'time': '2026-10-29T10:00:00+05:30'},
        {'type': 'fill', 'symbol': 'IGIL', 'qty': 0, 'price': 420, 'time': '10:00'},
        {'type': 'fill', 'symbol': 'IGIL', 'qty': 2.5, 'price': 420, 'time': '10:00'},
        {'type': 'fill', 'symbol': 'IGIL', 'qty': 1, 'price': 900, 'time': '10:00'},
        {'type': 'fill', 'symbol': 'BEX', 'qty': 1, 'price': 9.5, 'time': '10:00'},
        {'type': 'fill', 'symbol': 'IGIL', 'qty': 1, 'price': 420, 'time': '10:00', 'side': 'SELL'},
        {'type': 'note', 'time': '10:00'},
        {'type': 'exit', 'symbol': 'XYZ', 'qty': 1, 'price': 50, 'time': '10:00'},
        {'type': 'fill', 'symbol': 'IGIL', 'qty': 1, 'price': 420, 'time': 'garbage'},
        {'type': 'fill', 'symbol': 'IGIL', 'qty': 1, 'price': 420, 'time': '10:00'},
    ]
    _write_journal(env, lines)
    res = CP.import_journal(SESSION, env)
    assert res['rejected'] == 14 and res['applied'] == 1
    rows = [json.loads(x) for x in open(env['rejects'], encoding='utf-8')]
    assert len(rows) == 14 and all(r['reason'] and r['line'] for r in rows)
    reasons = ' | '.join(r['reason'] for r in rows)
    for needle in ('not valid JSON', 'not a JSON object', "type 'buy'", 'symbol missing', 'not an NSE equity symbol', 'not the session date',
                   'positive whole number', 'outside the session range', "series 'BE' is not EQ", 'conflicts with type', 'note needs text',
                   'no open position', 'is not parseable'):
        assert needle in reasons, needle
    book = json.load(open(env['positions'], encoding='utf-8'))['positions']
    assert book[0]['qty'] == 1 and len(P.load_trades(env['trades'])[0]) == 1


def test_exit_larger_than_the_open_quantity_is_rejected(env):
    _write_journal(env, [{'type': 'fill', 'symbol': 'IGIL', 'qty': 5, 'price': 420, 'time': '09:40:00'},
                         {'type': 'exit', 'symbol': 'IGIL', 'qty': 6, 'price': 421, 'time': '10:40:00'}])
    res = CP.import_journal(SESSION, env)
    assert res['applied'] == 1 and res['rejected'] == 1
    assert 'exceeds open qty 5' in open(env['rejects'], encoding='utf-8').read()


def test_positions_and_trades_load_through_the_positions_module(env):
    _write_journal(env, GOOD_LINES)
    CP.import_journal(SESSION, env)
    res = P.load_manual(env['positions'])
    assert res.status == 'OK' and [p.symbol for p in res.items] == ['IGIL'] and res.items[0].qty == 6
    trades, warns = P.load_trades(env['trades'])
    assert not warns and len(trades) == 3 and {t.source for t in trades} == {'companion'}


def test_duplicate_fill_lines_in_one_file_apply_once(env):
    _write_journal(env, [GOOD_LINES[0], GOOD_LINES[0]])
    res = CP.import_journal(SESSION, env)
    assert res['applied'] == 1 and res['duplicates'] == 1
    assert json.load(open(env['positions'], encoding='utf-8'))['positions'][0]['qty'] == 7


# ---------------------------------------------------------------- nightly wiring
def test_companion_step_names_each_failure_and_never_raises(monkeypatch):
    steps = []
    monkeypatch.setattr(R, 'log', lambda msg: None)
    monkeypatch.setattr(R, 'note_step', lambda label, status, reason='': steps.append((label, status)))
    fake = types.SimpleNamespace(import_journal=lambda s: (_ for _ in ()).throw(RuntimeError('bad ledger')),
                                 write_bundle=lambda s: {'status': 'OK'})
    monkeypatch.setitem(sys.modules, 'companion', fake)
    R.companion_step(DAY)
    assert ('companion journal import', 'FAILED') in steps and ('companion bundle', 'OK') in steps

    fake2 = types.SimpleNamespace(import_journal=lambda s: {'status': 'NO_JOURNAL', 'applied': 0, 'rejected': 0},
                                  write_bundle=lambda s: (_ for _ in ()).throw(OSError('disk full')))
    steps.clear()
    monkeypatch.setitem(sys.modules, 'companion', fake2)
    R.companion_step(DAY)
    assert ('companion journal import', 'OK') in steps and ('companion bundle', 'FAILED') in steps


def test_companion_market_data_only_skips_journal_but_builds_bundle(monkeypatch):
    steps, calls = [], []
    monkeypatch.setattr(R, 'note_step', lambda label, status, reason='': steps.append((label, status)))
    def forbidden(_):
        raise AssertionError('journal import must not be called')
    fake = types.SimpleNamespace(import_journal=forbidden, write_bundle=lambda s: calls.append(s) or {'bytes': 10, 'plans': 1})
    monkeypatch.setitem(sys.modules, 'companion', fake)
    R.companion_step(DAY, import_journal=False)
    assert calls == [DAY.isoformat()]
    assert ('companion journal import', 'BLOCKED') in steps and ('companion bundle', 'OK') in steps

"""presence.py tests: synthetic hand-computed rows (fast), then a replay of 2026-10-26 / 2026-10-27 on the real bhavcopy store (one ctx load, ~1 min + features).

Run (from SatMaps):  pytest web/tools/test_presence.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_presB
"""
import copy
import json
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import presence as P
import registry as RG

D = '2026-10-26'      # a Monday


# ---------------------------------------------------------------- synthetic builders
def srow(d=D, cls='QUIET', dvz=0.0, tz=0.0, ls=0.0, dcr=0.5, ret=0.0):
    return dict(d=d, cls=cls, dvz=dvz, tz=tz, ls=ls, svz=0.0, dcr=dcr, ret=ret)


def stock(today, prior=(), feat=None, h=100.0, l=96.0, mdvt=30.0, series_ok=True, circuits=0, wick=0.4, sub=None):
    strip = list(prior) + [today]
    f = dict(adrPct=2.0, volumeZ=0.0, pocketPivot=False, rs21=50.0, nr7=False, insideDay=False, coil3Adr=2.0, wickNoise=wick)
    f.update(feat or {})
    return dict(strip=strip, feat=f, px=dict(h=h, l=l, c=(h + l) / 2), gates=dict(mdvtCr=mdvt, seriesOk=series_ok, circuits60=circuits, wickNoise=wick), sub=sub)


def quiet(i):
    return stock(srow(dvz=0.1 * (i % 5), tz=0.1, ls=0.0, dcr=0.5, ret=0.2))


IP_EMPTY = dict(meta=dict(session=D), rows=[], eventsAhead=[], unavailable=[])
REG = dict(state='FLUSH', daysSinceFlush=1, source='test')


# ---------------------------------------------------------------- 3. hand-computed score, tier, entry, stop
def test_exception_flags_each_threshold_and_missing_inputs_never_fire():
    t = srow(dvz=2.0, tz=1.5, ls=0.5, dcr=0.85, ret=3.0)
    f = dict(adrPct=2.0, volumeZ=2.0, pocketPivot=True, rs21=90.0, nr7=False, insideDay=True, coil3Adr=1.1)
    assert P.exception_flags(t, f) == ['dvz', 'tz', 'ls', 'dcr', 'volumeZ', 'pocketPivot', 'retAdr', 'rs21', 'compression', 'coil']   # all 10, at the boundary
    just_under = srow(dvz=1.99, tz=1.49, ls=0.49, dcr=0.84, ret=2.99)
    f2 = dict(adrPct=2.0, volumeZ=1.99, pocketPivot=False, rs21=89.9, nr7=False, insideDay=False, coil3Adr=1.11)
    assert P.exception_flags(just_under, f2) == []
    assert P.exception_flags(srow(dvz=None, tz=None, ls=None, dcr=None, ret=None), dict(adrPct=None, volumeZ=None, pocketPivot=None, rs21=None, coil3Adr=None)) == []


def test_score_hand_value():
    # ACUTAAS-like: dvz 3.4 tz 1.31 ls 0.39 dcr 0.93 ret 6.73 adr 3.0; volumeZ 5.4, pocket pivot, RS21 97; persist 1; results in 1 session
    today = srow(cls='ACCUMULATION', dvz=3.4, tz=1.31, ls=0.39, dcr=0.93, ret=6.73)
    st = stock(today, feat=dict(adrPct=3.0, volumeZ=5.4, pocketPivot=True, rs21=97.0), h=3364.8, l=3136.2)
    ev = dict(s='X', meetingDate='2026-10-27', sessionsAhead=1, intimated='2026-10-22')
    rec = P.score_stock('X', st, ev, [], 0)
    assert rec['exceptions'] == ['dvz', 'dcr', 'volumeZ', 'pocketPivot', 'retAdr', 'rs21'] and rec['exceptionCount'] == 6
    # family cap IN the score: dvz + volumeZ + retAdr are 3 flags but count 2 -> effective 6 - 3 + 2 = 5 (exceptionCount stays 6)
    assert rec['effectiveExceptionCount'] == 5 and rec['exceptionCount'] == 6 and rec['flagFamilyCapped'] is True
    # 0.5*5/10 + 0.25*((3.4/4 + 1.31/4)/2) + 0.10*(0.39/2) + 0.15*((0.93-0.4)/0.5) + 0.05*1/5 + 0.15
    expect = 0.25 + 0.25 * ((0.85 + 0.3275) / 2) + 0.10 * 0.195 + 0.15 * 1.0 + 0.01 + 0.15
    assert math.isclose(rec['score'], expect, abs_tol=1e-9)
    assert math.isclose(rec['score'], 0.727, abs_tol=1e-3)
    assert rec['catalystKey'] == 'results_in_1' and 'meeting 27-Oct, intimated 22-Oct' in rec['catalystText']
    assert rec['persist'] == 1


def test_z_and_dcr_parts_are_clipped():
    assert P.z_part(-3) == 0 and P.z_part(9) == 1 and P.z_part(2) == 0.5 and P.z_part(None) == 0
    assert P.g_dcr(0.4) == 0 and P.g_dcr(0.9) == 1 and math.isclose(P.g_dcr(0.65), 0.5) and P.g_dcr(0.2) == 0 and P.g_dcr(1.0) == 1


def test_late_lift_negative_does_not_zero_the_row():
    """The HILINFRA bug (spec 2.2): a dvz 3.69 day with LS -0.24 must still score; LS only adds when positive."""
    today = srow(cls='HEAVY_DELIVERY_UP', dvz=3.69, tz=2.01, ls=-0.24, dcr=0.66, ret=12.86)
    rec = P.score_stock('H', stock(today, feat=dict(adrPct=5.0, volumeZ=3.0, pocketPivot=True, rs21=95.0)), None, [], 0)
    assert rec['score'] > 0.45 and 'ls' not in rec['exceptions'] and {'dvz', 'tz', 'retAdr'} <= set(rec['exceptions'])


def test_persist_counts_last_five_sessions_only():
    strip = [srow(d=f'2026-10-{10 + k}', dvz=2.0, dcr=0.7) for k in range(7)]       # 7 qualifying sessions; only the last 5 count
    assert P.persist_count(strip) == 5
    strip[-1] = srow(dvz=0.5, dcr=0.9)                                              # today fails dvz
    assert P.persist_count(strip) == 4
    strip[-2] = srow(dvz=3.0, dcr=0.54)                                             # DCR just under
    assert P.persist_count(strip) == 3


def test_catalyst_window_boosts_and_precedence():
    ev = dict(sessionsAhead=2, meetingDate='2026-10-28', intimated='2026-10-20')
    k, text, b = P.catalyst_window(ev, [dict(type='ORDER_WIN', when='after the close')])
    assert k == 'results_in_2' and math.isclose(b, 0.25) and 'results in 2 sessions' in text and 'order' in text
    k2, t2, b2 = P.catalyst_window(None, [dict(type='RESULTS_AFTER', when='after the close')])
    assert k2 == 'filed_today' and math.isclose(b2, 0.10)
    assert P.catalyst_window(None, [dict(type='INSTITUTION_BUY')]) == ('none', None, 0.0)         # a deal is a stack item, not a filing boost
    assert P.catalyst_window(dict(sessionsAhead=4, meetingDate='x', intimated='y'), [])[0] == 'none'   # outside the 1..3 window


def test_hard_rejects_and_floor_is_one_crore_not_twenty():
    ok = dict(mdvtCr=1.32, seriesOk=True, circuits60=0, wickNoise=0.7177)
    assert P.hard_reject(ok, 'HEAVY_DELIVERY_UP', 12.86) == []                                    # the HILINFRA row
    assert 'BE_BZ' in P.hard_reject(dict(ok, seriesOk=False), 'QUIET', 1.0)
    assert 'CIRCUIT_LOCKED' in P.hard_reject(dict(ok, circuits60=3), 'QUIET', 1.0) and 'CIRCUIT_LOCKED' not in P.hard_reject(dict(ok, circuits60=2), 'QUIET', 1.0)
    assert 'LIQUIDITY' in P.hard_reject(dict(ok, mdvtCr=0.99), 'QUIET', 1.0)
    assert 'WICK_NOISE' in P.hard_reject(dict(ok, wickNoise=0.78), 'QUIET', 1.0) and 'WICK_NOISE' not in P.hard_reject(dict(ok, wickNoise=0.77), 'QUIET', 1.0)
    assert P.hard_reject(dict(ok, wickNoise=None), 'QUIET', 1.0) == ['WICK_NOISE_MISSING']          # not computable = rejected (top_movers_audit:316)
    assert 'NO_RETURN_OR_SCALE_BREAK' in P.hard_reject(ok, 'QUIET', None)
    assert P.hard_reject(ok, 'DISTRIBUTION', 1.0) == ['DISTRIBUTION']


def _universe(n=100):
    st = {f'Q{i:03d}': quiet(i) for i in range(n)}
    return st


def test_synthetic_rows_entry_stop_tier_cell_and_plain():
    st = _universe(100)
    # a strong name: all four z/close terms high, 3-day persistence, results tomorrow, wide stop
    prior = [srow(d='2026-10-22', cls='ABSORPTION', dvz=1.5, dcr=0.7), srow(d='2026-10-23', cls='ACCUMULATION', dvz=2.2, dcr=0.8), srow(d='2026-10-24', dvz=0.2)]
    today = srow(cls='ACCUMULATION', dvz=3.0, tz=2.0, ls=0.6, dcr=0.9, ret=5.0)
    st['STRONG'] = stock(today, prior, feat=dict(adrPct=2.0, volumeZ=2.5, pocketPivot=True, rs21=92.0), h=200.0, l=192.0, mdvt=60.0)
    ip = dict(meta=dict(session=D), rows=[], eventsAhead=[dict(s='STRONG', meetingDate='2026-10-27', sessionsAhead=1, intimated='2026-10-22', purpose='Financial Results')], unavailable=[])
    doc = P.evaluate(dict(session=D, stocks=st), ip, REG, D)
    x = next(r for r in doc['rows'] if r['s'] == 'STRONG')
    assert x['exceptionCount'] == 8 and x['exceptions'] == ['dvz', 'tz', 'ls', 'dcr', 'volumeZ', 'pocketPivot', 'retAdr', 'rs21']
    assert x['parts']['persist'] == 3                                    # 22-Oct (1.5, 0.7) + 23-Oct (2.2, 0.8) + today (3.0, 0.9); 24-Oct dvz 0.2 does not
    # family cap in the score: dvz + volumeZ + retAdr count 2, so effective = 8 - 3 + 2 = 7 (exceptionCount stays 8)
    expect = 0.5 * 7 / 10 + 0.25 * ((3.0 / 4 + 2.0 / 4) / 2) + 0.10 * (0.6 / 2) + 0.15 * 1.0 + 0.05 * 3 / 5 + 0.15
    assert math.isclose(x['score'], round(expect, 3), abs_tol=1e-9)
    assert x['tier'] == 'IGNITED' and x['presentSet'] and x['rank'] == 1       # ret 5.0 >= 2 x 2.0 ADR
    assert x['entry'] == dict(basis="next-session buy-stop above today's high", level=200.05, alt='next open')
    assert x['stop'] == dict(basis="today's low", level=192.0)                # risk (200.05-192)/200.05 = 4.02% < 2.5 x 2.0 ADR = 5% -> no 'wide' note
    assert x['lane'] == 'PRESENCE' and x['evidence'] == 'UNTESTED'
    assert x['cell'] == 'FLUSH|IGNITED|results_in_1|ge50cr'
    assert x['direction'] == 'confirmed' and x['stackCount'] >= 2
    assert 'Monday' in x['plain'] and 'tomorrow' in x['plain'] and 'x normal' not in x['plain']
    assert doc['hindcast'] is None and doc['counts']['PRESENT'] == 20 and doc['counts']['eligible'] == 101   # min 20 names; 101 eligible
    assert [w['s'] for w in doc['windowRows']] == ['STRONG']


def test_wide_stop_note_and_thin_capacity_note():
    st = _universe(100)
    today = srow(cls='ACCUMULATION', dvz=3.0, tz=2.0, ls=0.6, dcr=0.9, ret=5.0)
    st['W'] = stock(today, feat=dict(adrPct=2.0, volumeZ=2.5, pocketPivot=True, rs21=92.0), h=200.0, l=180.0, mdvt=2.0)     # risk ~10% = 5 ADR
    doc = P.evaluate(dict(session=D, stocks=st), IP_EMPTY, REG, D)
    x = next(r for r in doc['rows'] if r['s'] == 'W')
    assert x['stop']['note'] == 'wide' and 'thin' in x['capacityNote'] and x['cell'].endswith('|ge1cr')


def test_distribution_is_a_negative_row_with_no_entry():
    st = _universe(100)
    today = srow(cls='DISTRIBUTION', dvz=2.5, tz=1.0, ls=-0.3, dcr=0.3, ret=1.0)
    st['MAHLIKE'] = stock(today, feat=dict(adrPct=2.0, volumeZ=2.5))                  # flags: dvz, volumeZ = 2
    doc = P.evaluate(dict(session=D, stocks=st), IP_EMPTY, REG, D)
    x = next(r for r in doc['rows'] if r['s'] == 'MAHLIKE')
    assert x['tier'] == 'NOISE' and x['chips'][0] == 'DISTRIBUTION' and x['entry'] is None and x['stop'] is None and x['veto'] == 'DISTRIBUTION' and x['rank'] is None
    assert 'not a buy' in x['plain']
    assert doc['counts']['negativeRows'] == 1 and doc['counts']['eligible'] == 100 and not any(r['s'] == 'MAHLIKE' for r in doc['rows'] if r['presentSet'])
    st['ONEFLAG'] = stock(srow(cls='DISTRIBUTION', dvz=2.5, dcr=0.3), feat=dict(adrPct=2.0))     # 1 flag: not written
    doc2 = P.evaluate(dict(session=D, stocks=st), IP_EMPTY, REG, D)
    assert not any(r['s'] == 'ONEFLAG' for r in doc2['rows'])


def test_building_needs_persist_inside_top_ten_percent():
    st = _universe(200)
    prior = [srow(d='2026-10-22', dvz=1.2, dcr=0.7), srow(d='2026-10-23', dvz=1.2, dcr=0.7), srow(d='2026-10-24', dvz=0.0)]
    t = dict(cls='ACCUMULATION', dvz=1.2, tz=1.0, ls=0.3, dcr=0.8, ret=1.0)
    mid = dict(adrPct=2.0, volumeZ=2.2, pocketPivot=True, rs21=91.0)
    st['PERS'] = stock(srow(**t), prior, feat=mid)                    # persist 3, mid score
    st['FLAT'] = stock(srow(**t), feat=mid)                           # same today, no persistence
    for k in range(21):                                               # 21 stronger names: PERS is rank 22, FLAT rank 23, eligible 223 -> top 10% = 23
        st[f'TOP{k:02d}'] = stock(srow(cls='ACCUMULATION', dvz=3.0, tz=2.0, ls=0.6, dcr=0.9, ret=1.0 + k * 0.01), feat=dict(adrPct=2.0, volumeZ=3.0, pocketPivot=True, rs21=95.0))
    doc = P.evaluate(dict(session=D, stocks=st), IP_EMPTY, REG, D)
    by = {r['s']: r for r in doc['rows']}
    assert doc['counts']['eligible'] == 223 and doc['counts']['PRESENT'] == 20
    assert by['PERS']['tier'] == 'BUILDING' and by['PERS']['rank'] == 22 and by['PERS']['parts']['persist'] == 3 and not by['PERS']['presentSet']
    assert 'FLAT' not in by                                           # in the top 10% but persist 0 and no results window: NOISE, counted not written
    assert doc['counts']['BUILDING'] == 1


def test_plain_sentence_is_layman_and_never_calls_a_z_score_a_multiple():
    t = srow(dvz=3.4, tz=1.3, ls=0.6, dcr=0.93, ret=6.7)
    rec = dict(persist=3, veto=None)
    s = P.plain_sentence(D, rec, t, dict(adrPct=3.0), 'PRESENT', 'results due tomorrow')
    assert s.startswith('Big buyers were here on Monday:') and 'far above its normal' in s and 'closed near the high' in s and s.endswith('Results due tomorrow.')
    assert '3.4' not in s and ' z ' not in s


def test_registry_entries_are_untested_display_and_cannot_act():
    for fid in ('presence_score', 'presence_exception_count'):
        e = RG.entry(fid)
        assert e and e['status'] == 'UNTESTED' and e['role'] == 'display' and e['source'] == 'web/tools/presence.py'
        assert RG.status(fid) == 'UNTESTED' and RG.can_act(fid) is False


def test_document_is_json_serialisable_and_has_meta():
    st = _universe(60)
    doc = P.evaluate(dict(session=D, stocks=st), IP_EMPTY, REG, D)
    json.dumps(doc)
    doc2 = P.build(inputs=dict(session=D, stocks=st), in_play=IP_EMPTY, regime=REG)
    assert doc2['_meta']['builder'] == 'web/tools/presence.py' and doc2['_meta']['as_of'] == D and 'built_at' in doc2['_meta'] and doc2['_meta']['sources']
    assert doc2['status'].startswith('UNTESTED') and doc2['hindcast'] is None


def test_score_is_clamped_to_one_with_raw_kept():
    prior = [srow(d=f'2026-10-{20 + k}', dvz=3.0, dcr=0.9) for k in range(4)]
    today = srow(cls='ACCUMULATION', dvz=4.0, tz=4.0, ls=2.0, dcr=0.95, ret=9.0)
    feat = dict(adrPct=2.0, volumeZ=3.0, pocketPivot=True, rs21=99.0, nr7=True, coil3Adr=0.5)
    st = stock(today, prior, feat=feat)
    cats = [dict(type='RESULTS_AFTER', when='after the close')]
    ev = dict(s='X', meetingDate='2026-10-27', sessionsAhead=1, intimated='2026-10-22', purpose='Financial Results')
    rec = P.score_stock('X', st, ev, cats, 0)
    assert rec['exceptionCount'] == 10 and rec['rawScore'] > 1.0 and rec['score'] == 1.0
    st2 = _universe(60); st2['X'] = st
    ip = dict(meta=dict(session=D), rows=[dict(s='X', catalysts=cats)], eventsAhead=[ev], unavailable=[])
    doc = P.evaluate(dict(session=D, stocks=st2), ip, REG, D)
    x = next(r for r in doc['rows'] if r['s'] == 'X')
    assert x['score'] == 1.0 and x['parts']['rawScore'] > 1.0 and all(0.0 <= r['score'] <= 1.0 for r in doc['rows'])


def test_stack_catalysts_are_chips_and_never_score():
    st = _universe(60)
    today = srow(cls='ACCUMULATION', dvz=3.0, tz=2.0, ls=0.6, dcr=0.9, ret=5.0)
    st['K'] = stock(today, feat=dict(adrPct=2.0, volumeZ=2.5, pocketPivot=True, rs21=92.0))
    types = ['INSTITUTION_BUY', 'PROMOTER_BUY', 'INSIDER_BUY', 'FNO_LONG_BUILDUP', 'CLUSTER_ACCUM', 'NEW_52W_HIGH']
    ip = dict(meta=dict(session=D), rows=[dict(s='K', catalysts=[dict(type=t) for t in types])], eventsAhead=[], unavailable=[])
    base = P.evaluate(dict(session=D, stocks=st), IP_EMPTY, REG, D)
    doc = P.evaluate(dict(session=D, stocks=st), ip, REG, D)
    a, b = (next(r for r in d['rows'] if r['s'] == 'K') for d in (base, doc))
    assert a['score'] == b['score'] and a['catalystKey'] == b['catalystKey'] == 'none'               # a deal / insider / F&O / cluster / 52wh item never boosts
    assert b['stackCount'] == a['stackCount'] + 5            # institution, promoter+insider (one chip), F&O, cluster, 52-week high
    for words in ('bulk/block deal', 'promoter or insider', 'F&O OI build-up', 'sector group', '52-week high'):
        assert any(words in c for c in b['chips']), words


def test_results_text_is_tomorrow_only_on_the_next_calendar_day():
    fri = '2026-10-23'                                                      # a Friday
    ev = dict(meetingDate='2026-10-26', sessionsAhead=1, intimated='2026-10-20')       # Monday meeting, one SESSION ahead
    assert P._event_plain('results_in_1', ev, fri) == 'results due Monday'
    assert P._event_plain('results_in_1', dict(ev, meetingDate='2026-10-24'), fri) == 'results due tomorrow'
    assert P._event_plain('results_in_2', dict(ev, meetingDate='2026-10-28', sessionsAhead=2), D) == 'results due Wednesday'
    assert P._event_plain('none', None, D) is None


def test_row_carries_meeting_and_intimation_dates_and_no_action_word():
    st = _universe(60)
    st['R'] = stock(srow(cls='ACCUMULATION', dvz=3.0, tz=2.0, ls=0.6, dcr=0.9, ret=5.0), feat=dict(adrPct=2.0, volumeZ=2.5, pocketPivot=True, rs21=92.0))
    ip = dict(meta=dict(session=D), rows=[], eventsAhead=[dict(s='R', meetingDate='2026-10-27', sessionsAhead=1, intimated='2026-10-22', purpose='Financial Results')], unavailable=[])
    doc = P.evaluate(dict(session=D, stocks=st), ip, REG, D)
    x = next(r for r in doc['rows'] if r['s'] == 'R')
    assert x['meetingDate'] == '2026-10-27' and x['intimated'] == '2026-10-22'
    assert 'ACT' not in _text_without_symbols(doc) and 'ACT' not in P.STATUS and doc['status'].startswith('UNTESTED')


def test_hindcast_is_carried_only_for_the_same_session(tmp_path):
    path = str(tmp_path / 'presence.json')
    hc = dict(moved=6, shown=31, fell=9)
    json.dump(dict(session=D, hindcast=hc), open(path, 'w'))
    st = _universe(60)
    mk = lambda: P.build(inputs=dict(session=D, stocks=st), in_play=IP_EMPTY, regime=REG)
    assert P.carry_hindcast(mk(), path)['hindcast'] == hc                      # same session, non-null: preserved unchanged
    json.dump(dict(session='2026-10-23', hindcast=hc), open(path, 'w'))
    assert P.carry_hindcast(mk(), path)['hindcast'] is None                    # different session: null
    json.dump(dict(session=D, hindcast=None), open(path, 'w'))
    assert P.carry_hindcast(mk(), path)['hindcast'] is None                    # same session, null: stays null
    assert P.carry_hindcast(mk(), str(tmp_path / 'missing.json'))['hindcast'] is None
    json.dump(dict(session=D, hindcast=hc), open(path, 'w'))
    res = P.run(out=path, inputs=dict(session=D, stocks=st), in_play=IP_EMPTY, regime=REG)       # run(): the rewrite keeps the block
    assert json.load(open(path))['hindcast'] == hc and res['doc']['hindcast'] == hc


# ---------------------------------------------------------------- real data: replay 26-Oct and 27-Oct from one loaded ctx
@pytest.fixture(scope='module')
def real():
    import w4c_common as W
    try:
        ctx = W.load_ctx('2026-10-27', sessions=P.LOAD_SESSIONS)
    except RuntimeError as e:
        pytest.skip(f'bhavcopy store not available for 2026-10-27: {e}')
    # NOT PUBLISHED rows (NOISE) are dropped from the output, so the 26-Oct ATHERENERG outcome is read by wrapping the tier call during that build only
    seen, orig_tier = {}, P._tier

    def spy(rec, rank, *a):
        t = orig_tier(rec, rank, *a)
        if rec['s'] == 'ATHERENERG':
            seen.update(tier=t, rank=rank, score=rec.get('score'))
        return t
    P._tier = spy
    try:
        d26 = P.build(session='2026-10-26', ctx=ctx)       # nothing injected: in_play.build and regime.compute_regime run as-of 26-Oct on the replayed ctx
    finally:
        P._tier = orig_tier
    d27 = P.build(session='2026-10-27', ctx=ctx)
    return dict(ctx=ctx, d26=d26, d27=d27, a26=seen)


# Known misses: cases the presence engine gets wrong on purpose or by a documented rule. A test that pins one asserts its actual outcome; it never tunes
# a threshold to the outcome. Each entry says why.
KNOWN_MISSES = [
    dict(session='2026-10-26', symbol='ATHERENERG', tier='NOISE', rank=31, score=0.44775, floor=0.45,
         why='RB_AUCTION_FIX: the 26-Oct close is an auction price and carries no LS term, so the score sits just under the PRESENT floor (0.45). The floor is unchanged.'),
]


def _text_without_symbols(doc):
    out = []

    def walk(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k != 's': walk(v)
        elif isinstance(x, list):
            for v in x: walk(v)
        elif isinstance(x, str): out.append(x)
    walk(doc)
    return json.dumps(out)


def _by(doc):
    return {r['s']: r for r in doc['rows']}


def test_replay_2026_10_26_fixtures(real):
    d = real['d26']; by = _by(d)
    assert d['session'] == '2026-10-26'
    present = {s for s, r in by.items() if r['presentSet']}
    assert {'ACUTAAS', 'HILINFRA'} <= present                                       # spec 4.5-1 / 9.3
    assert by['ONESOURCE']['tier'] in ('PRESENT', 'IGNITED', 'BUILDING') and by['ONESOURCE']['catalystKey'] == 'results_in_1'
    win = {w['s']: w for w in d['windowRows']}
    assert {'ACUTAAS', 'BBL', 'ONESOURCE'} <= set(win) and all(win[s]['sessionsAhead'] == 1 for s in ('ACUTAAS', 'BBL', 'ONESOURCE'))
    assert by['ACUTAAS']['parts']['catalystWindow'].startswith('results in 1 session (meeting 27-Oct, intimated 22-Oct)')
    assert win['BBL']['intimated'] == '2026-09-24' and win['ONESOURCE']['intimated'] == '2026-10-21'
    m = by['MAHLOG']                                                                 # negative fixture
    assert m['tier'] == 'NOISE' and 'DISTRIBUTION' in m['chips'] and m['entry'] is None and m['stop'] is None
    assert {'DRREDDY', 'SSWL'} <= present                                            # the honest false positives
    # RB_AUCTION_FIX: auction-close bars carry no LS term, so ATHERENERG scores 0.4478 at rank 31 and is NOISE (under the PRESENT floor 0.45). That is the
    # auction-aware outcome; the floor is not lowered. The case is pinned in KNOWN_MISSES.
    a26 = real['a26']
    assert a26['tier'] == 'NOISE' and a26['rank'] == 31 and a26['score'] == pytest.approx(0.44775, abs=1e-4)
    assert 'ATHERENERG' not in by and 'ATHERENERG' not in present                        # NOISE rows are not published
    assert any(k['symbol'] == 'ATHERENERG' and k['tier'] == a26['tier'] and k['rank'] == a26['rank'] for k in KNOWN_MISSES)
    h = by['HILINFRA']
    assert h['parts']['persist'] == 3 and h['liqTier'] == 'ge1cr' and 'capacityNote' in h
    assert 20 <= d['counts']['PRESENT'] <= 40 and d['counts']['PRESENT'] == len(present)
    assert all(r['evidence'] == 'UNTESTED' and r['lane'] == 'PRESENCE' for r in d['rows'])
    assert 'ACT' not in _text_without_symbols(d)                                    # no action signal anywhere in the output (symbols excluded: FACT is a ticker)


def test_no_lookahead_future_bars_changing_changes_nothing(real):
    """Replace every 27-Oct bar with wildly different numbers (price x1.31, volume / trades / delivery multiplied) and rebuild 26-Oct, recomputing features,
    in_play and regime inside the build (nothing injected): identical rows. The replayed ctx also holds exactly the sessions up to 26-Oct in `dates`."""
    import cluster_radar as CR
    from footprint import Bar
    ctx = real['ctx']
    k = ctx.N - 1
    assert ctx.dates[k] == '2026-10-27'
    S2 = {}
    for s, sd in ctx.S.items():
        bars = list(sd.bars)
        b = bars[k]
        if b is not None:
            m = lambda x, f: None if x is None else x * f
            bars[k] = Bar(o=m(b.o, 1.31), h=m(b.h, 1.31), l=m(b.l, 1.31), c=m(b.c, 1.31), prev=b.prev, avg=m(b.avg, 1.31), qty=m(b.qty, 7), turn=m(b.turn, 7), trades=m(b.trades, 5), dq=m(b.dq, 9))
        S2[s] = CR.StockData(s, bars)
    ctx2 = copy.copy(ctx)
    ctx2.S = S2
    c_at = P._ctx_at(ctx2, '2026-10-26')
    assert len(c_at.dates) == ctx.dates.index('2026-10-26') + 1 and c_at.dates[-1] == '2026-10-26' and c_at.N == len(c_at.dates) and c_at.i == c_at.N - 1
    d_b = P.build(session='2026-10-26', ctx=ctx2)      # in_play and regime recomputed on the perturbed ctx, not injected
    a = {k_: v for k_, v in real['d26'].items() if k_ not in ('_meta', 'notes')}
    b = {k_: v for k_, v in d_b.items() if k_ not in ('_meta', 'notes')}
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert len(a['rows']) > 50


def test_counts_sane_on_2026_10_27(real):
    d = real['d27']
    n = d['counts']['PRESENT']
    assert d['session'] == '2026-10-27' and 20 <= n <= 40 and 5 <= n <= 80
    assert d['counts']['PRESENT'] == sum(1 for r in d['rows'] if r['presentSet'])
    top = [r for r in d['rows'] if r['presentSet']][:10]
    assert len(top) == 10 and [r['score'] for r in top] == sorted((r['score'] for r in top), reverse=True)
    assert {'ACUTAAS', 'HILINFRA'} <= {r['s'] for r in d['rows'] if r['presentSet']}


def test_ctx_footprint_rows_match_the_nightly_strips_on_disk(real):
    """The ctx-derived last rows must equal footprint/<SYM>.json (the nightly strips) for the same session: same dvz / tz / ls / dcr / ret to 2 dp."""
    base = os.path.join(os.path.dirname(HERE), 'public', 'data', 'footprint')
    inp = P.collect_inputs(real['ctx'], features={s: {} for s in real['ctx'].liquid})
    n = 0
    for s in [r['s'] for r in real['d27']['rows'] if r['presentSet']][:10]:
        try:
            disk = json.load(open(os.path.join(base, s + '.json'), encoding='utf-8'))
        except (OSError, ValueError):
            continue
        # the ctx is replayed as-of 27-Oct, so compare against the disk strip's own 27-Oct row (the strips roll forward every night; the
        # row of a past session does not change) instead of requiring the file's latest session to be 27-Oct
        row = next((x for x in disk.get('strip', []) if x['d'] == '2026-10-27'), None)
        if row is None: continue
        mine = inp['stocks'][s]['strip'][-1]
        for key in ('dvz', 'tz', 'ls', 'svz', 'dcr', 'ret'):
            if key == 'ls' and mine.get('auctionClose'):           # RB_AUCTION_FIX: a strip written before the fix still carries the old auction-close LS until the nightly footprint_build rewrites it
                assert mine['ls'] is None and mine['ls_auction'] is not None, (s, mine)
                continue
            assert row[key] == mine[key], (s, key, row[key], mine[key])
        n += 1
    assert n >= 5                    # at least half of the top 10 had a readable disk strip for the session


def test_features_recomputed_on_ctx_match_features_json(real):
    """features_for(ctx) is the body of features.build on this ctx: the fields the score reads equal the nightly features.json for 2026-10-27."""
    try:
        disk = json.load(open(P.FEATURES_PATH, encoding='utf-8'))
    except (OSError, ValueError):
        pytest.skip('features.json unreadable')
    if str(disk.get('session'))[:10] != '2026-10-27': pytest.skip('features.json is not for 2026-10-27')
    mine = P.features_for(real['ctx'])
    keys = ('adrPct', 'volumeZ', 'pocketPivot', 'rs21', 'nr7', 'insideDay', 'coil3Adr', 'wickNoise')
    bad = [(s, k) for s in mine for k in keys if s in disk['stocks'] and mine[s].get(k) != disk['stocks'][s].get(k)]
    assert len(mine) > 1000 and not bad, bad[:10]


# ---------------------------------------------------------------- 4. RB_PRESENCE_V2 upgrades
def test_presence_v2_six_dimensions():
    """Verify presence v2 computes explicit 6 dimensions {V, A, G, C, F, P} and dim_scores."""
    st = _universe(10)
    prior = [srow(d=f'2026-10-{20 + i}', dvz=2.0, dcr=0.8) for i in range(4)]
    today = srow(cls='ACCUMULATION', dvz=3.0, tz=2.0, ls=0.4, dcr=0.85, ret=4.0)
    st['DIMTEST'] = stock(today, prior=prior, feat=dict(adrPct=2.0, volumeZ=3.0, nr7=True, insideDay=True, coil3Adr=0.8, rs21=85.0), sub='Auto')
    ip = dict(meta=dict(session=D), rows=[], eventsAhead=[dict(s='DIMTEST', sessionsAhead=1, meetingDate='2026-10-27')], unavailable=[])
    doc = P.evaluate(dict(session=D, stocks=st), ip, REG, D)
    x = next(r for r in doc['rows'] if r['s'] == 'DIMTEST')

    assert 'dimensions' in x and 'dim_scores' in x
    dims = x['dimensions']
    assert set(dims.keys()) == {'V', 'A', 'G', 'C', 'F', 'P'}
    assert dims == x['dim_scores']
    for k, v in dims.items():
        assert isinstance(v, float)
        assert 0.0 <= v <= 1.0
    assert dims['V'] >= 0.75
    assert dims['A'] >= 0.8
    assert dims['C'] >= 0.7
    assert dims['F'] == 0.85
    assert dims['P'] == 1.0


def test_presence_v2_sequence_tags_and_micro_tells():
    """Verify compute_tells for QUIET_COIL, POST_WASH_ABSORB and DISTRIB_STREAK. Micro-tells are structure.py's, passed in as `micro`."""
    # 1. QUIET_COIL: tight coil/nr7 and quiet return
    t_quiet = srow(ret=1.0)
    feat_coil = dict(coil3Adr=0.9, adrPct=2.0, nr7=True)
    tags, _ = P.compute_tells([], t_quiet, feat_coil)
    assert 'QUIET_COIL' in tags

    # 2. POST_WASH_ABSORB: wash in past 3 sessions + absorption today
    past_wash = [srow(cls='DISTRIBUTION', ret=-3.0, dcr=0.2)]
    t_absorb = srow(cls='ABSORPTION', dvz=1.5, dcr=0.7, ret=0.5)
    tags, _ = P.compute_tells(past_wash + [t_absorb], t_absorb, dict(adrPct=2.0))
    assert 'POST_WASH_ABSORB' in tags

    # 3. DISTRIB_STREAK: >= 2 distribution bars in past 5
    past_distrib = [srow(cls='DISTRIBUTION'), srow(cls='CHURN')]
    t_normal = srow(cls='QUIET')
    tags, _ = P.compute_tells(past_distrib + [t_normal], t_normal, dict(adrPct=2.0))
    assert 'DISTRIB_STREAK' in tags


def test_micro_tells_come_only_from_structure_py_no_copy_in_presence():
    """Single source (RB_PRESENCE_V2 'no duplicate tells'): presence holds no T1b / T3 thresholds and reports the chips structure.py fired."""
    for name in ('T1B_NAV_ADR', 'T1B_SWEEP_ADR', 'T3_KYLE_RANGE_ADR', 'KY_DVZ', 'KY_TZ'):
        assert not hasattr(P, name), name
    assert P.micro_tell_chips({'t1b': True, 't3_kyle': False}) == ['T1B_NAV_FIX_POST_RMS_SWEEP']
    assert P.micro_tell_chips({'t1b': None, 't3_kyle': True}) == ['T3_KYLE_INVERSE']
    assert P.micro_tell_chips({}) == [] and P.micro_tell_chips(None) == []
    tags, chips = P.compute_tells([], srow(), dict(adrPct=2.0), {'t1b': True, 't3_kyle': True})
    assert chips == ['T1B_NAV_FIX_POST_RMS_SWEEP', 'T3_KYLE_INVERSE']


def test_structure_micro_is_structure_py_on_real_bars_and_none_on_auction_rows():
    """The presence micro-tell is the structure.py detector's answer on the same bars (T1b fires on cash, is None on an F&O auction row)."""
    import test_structure as TS
    import structure as STR
    H = TS.t1b_drawing(last=101.2).hist()
    assert P.structure_micro(STR, H, H.n - 1)['t1b'] is True
    assert STR.t1b_nav_fix_post_rms_sweep_at(H, H.n - 1)['fired'] is True
    Ha = TS.t1b_drawing(last=101.2, auction=True).hist(fno=True)
    m = P.structure_micro(STR, Ha, Ha.n - 1)
    assert m['t1b'] is None                                  # auction close: not evaluated, never False
    assert P.micro_tell_chips(m) == []
    H3 = TS.t1b_drawing(last=None).hist()
    assert P.structure_micro(STR, H3, H3.n - 1)['t1b'] is None   # no LAST_PRICE: unknown


def test_structure_micro_turns_a_detector_error_into_not_evaluated():
    class Boom:
        @staticmethod
        def t1b_nav_fix_post_rms_sweep_at(H, t): raise ValueError('bad series')
        @staticmethod
        def t3_kyle_inverse_at(H, t): return dict(fired=True)
    assert P.structure_micro(Boom, None, 0) == {'t1b': None, 't3_kyle': True}


def test_weight_fit_refuses_until_20_live_scored_sessions(tmp_path):
    """PRESENCE_WEIGHT_FIT is calendar-gated: fit_weights refuses with 'needs ≥ 20 live scored sessions' below the gate."""
    for k in range(19):
        (tmp_path / f'2026-10-{k + 1:02d}.json').write_text(json.dumps(dict(session=f'2026-10-{k + 1:02d}', presence=[dict(s='X')])), encoding='utf-8')
    (tmp_path / '2026-11-01.json').write_text(json.dumps(dict(session='2026-11-01', presence=[])), encoding='utf-8')      # empty: not scored
    with pytest.raises(RuntimeError, match='needs ≥ 20 live scored sessions'):
        P.fit_weights(str(tmp_path))
    assert len(P.live_scored_sessions(str(tmp_path))) == 19
    (tmp_path / '2026-12-01.json').write_text(json.dumps(dict(session='2026-12-01', presence=[dict(s='Y')])), encoding='utf-8')
    assert len(P.live_scored_sessions(str(tmp_path))) == 20
    with pytest.raises(NotImplementedError):
        P.fit_weights(str(tmp_path))                          # gate passed: the fit itself is not written yet, never silently the constants
    assert P.fit_weights.__module__ == P.__name__ and P.MIN_FIT_SESSIONS == 20


def test_presence_v2_dpc5_weak_rs_reclaim():
    """Verify DPC 5 copy and flag on weak RS with positive absorption."""
    st = _universe(10)
    today = srow(cls='ABSORPTION', dvz=1.8, tz=1.2, dcr=0.75, ret=1.5)
    st['RECLAIM_STOCK'] = stock(today, feat=dict(adrPct=2.5, rs63=35.0, volumeZ=1.5))
    doc = P.evaluate(dict(session=D, stocks=st), IP_EMPTY, REG, D)
    r = next((x for x in doc['rows'] if x['s'] == 'RECLAIM_STOCK'), None)
    assert r is not None
    assert r['reclaim_hypothesis'] is True
    assert 'Reclaim try: weak stock bought' in r['chips']
    assert 'Reclaim try: weak stock bought' in r['plain']

    st['STRONG_RS'] = stock(today, feat=dict(adrPct=2.5, rs63=75.0, volumeZ=1.5))
    doc2 = P.evaluate(dict(session=D, stocks=st), IP_EMPTY, REG, D)
    r2 = next((x for x in doc2['rows'] if x['s'] == 'STRONG_RS'), None)
    assert r2 is not None
    assert r2['reclaim_hypothesis'] is False
    assert 'Reclaim try: weak stock bought' not in r2['chips']


def test_presence_v2_correlated_family_cap():
    """Verify correlated family cap: effective_flags and MAX_PER_FAMILY."""
    flags = ['dvz', 'volumeZ', 'retAdr', 'pocketPivot']
    assert P.effective_flags(flags) == 3
    assert P.effective_flags(['dvz', 'volumeZ']) == 2
    assert P.effective_flags(['dvz']) == 1

    stocks = []
    for i in range(6):
        stocks.append(dict(s=f'METAL_{i}', score=0.90 - i * 0.01, rawScore=0.90 - i * 0.01, effectiveExceptionCount=5, sub='Metals'))
    for i in range(25):
        stocks.append(dict(s=f'OTHER_{i}', score=0.80 - i * 0.01, rawScore=0.80 - i * 0.01, effectiveExceptionCount=3, sub=f'Fam_{i}'))

    order, n_present, n_top10 = P._tier_sets(stocks, max_per_family=4)
    present = order[:n_present]
    metals_in_present = [x for x in present if x['sub'] == 'Metals']
    assert len(metals_in_present) <= 4


def test_archetypes_v2_day1_burst_and_turnover_floor():
    """Verify Day-1 results burst classification and lowered discovery floor in archetypes.py."""
    import archetypes as ARCH
    assert ARCH.MIN_TURN_CR == 1.0
    assert ARCH.INSTITUTIONAL_TURN_CR == 20.0

    A = dict(
        gapPct=1.2, adrPct=2.5, adr1=25.0, prev=1000.0,
        o1=1012.0, c1=1060.0, h10=1020.0, dcr1=0.80, rvol1=3.5,
        medTurnCr=15.0, preRun10d=3.0, closeRetPct=6.0
    )
    kind, why = ARCH.classify_day1(A)
    assert kind == 'EP_BURST'
    assert why is None

    # Discovery floor: medTurnCr = 1.5 (thin liquidity cap tier, but not dropped)
    A_thin = dict(A, medTurnCr=1.5)
    kind_thin, why_thin = ARCH.classify_day1(A_thin)
    assert kind_thin == 'EP_BURST'
    assert why_thin is None

    # Under 1.0 Cr is dropped as illiquid
    A_illiquid = dict(A, medTurnCr=0.8)
    kind_ill, why_ill = ARCH.classify_day1(A_illiquid)
    assert kind_ill is None
    assert why_ill == 'illiquid'

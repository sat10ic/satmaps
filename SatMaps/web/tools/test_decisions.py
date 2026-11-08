"""EGE_A tests: the decision record (web/tools/decisions.py).

Lifecycle transitions, maturity mapping, stale propagation, sizing zero without the registry gate, JSON schema round-trip, a fixture session, and the
refresh_all / stamps wiring. No network, no real data files: every source is a small synthetic document written (or passed) per test.
"""
import ast
import copy
import itertools
import json
from pathlib import Path

import pytest

import decisions as D
import refresh_all as R
import registry as RG
import risk_profile as P
import stamps as S

S1, S2, S3 = '2026-10-26', '2026-10-27', '2026-10-28'   # three consecutive NSE sessions (Mon, Tue, Wed)


# ------------------------------------------------------------------------------------------------------------------ fixtures
def presence_doc(session=S2, rows=None):
    base = [
        dict(s='AAA', tier='IGNITED', rank=1, score=0.9, parts=dict(persist=1), exceptionCount=7, chips=['c1'], plain='big buyers', cell='STRIKE|IGNITED|none|ge5cr',
             entry=dict(level=110.0, basis='next-session buy-stop'), stop=dict(level=100.0), mdvtCr=12.0, footprintClass='ACCUMULATION', direction='confirmed', catalystKey='none'),
        dict(s='BBB', tier='PRESENT', rank=2, score=0.8, parts=dict(persist=0), exceptionCount=5, chips=[], plain='unusual', mdvtCr=8.0, direction='partial', catalystKey='results_in_2',
             meetingDate='2026-10-30', intimated='2026-10-24'),
        dict(s='CCC', tier='BUILDING', rank=3, score=0.7, parts=dict(persist=3), exceptionCount=3, chips=[], plain='building', mdvtCr=3.0),
        dict(s='DDD', tier='PRESENT', rank=4, score=0.6, parts=dict(persist=1), exceptionCount=4, chips=[], plain='selling', veto='DISTRIBUTION', mdvtCr=9.0),
        dict(s='EEE', tier='NOISE', rank=None, score=0.1, parts={}, exceptionCount=1, chips=[], plain='noise'),
    ]
    return dict(schema=1, session=session, regime=dict(state='STRIKE'), rows=base if rows is None else rows)


def lp_cand(sym, plan=True, veto=None, **kw):
    pl = dict(entry=100.0, entryBasis="buy-stop above today's high, next session", stop=95.0, stopBasis='5-session low', risk=5.0,
              timeStop=dict(rule='exit at the day-3 close if below +0.5R'), maxHold=dict(date='2026-11-02', rule='otherwise exit at day 5'),
              optionalExit=dict(oneR=105.0, rule='sell half at +1R'), size=dict(shares=10, sizeVetoReason=veto)) if plan else None
    return dict(s=sym, status='STALK' if plan else 'UNKNOWN', reasons=['RS63 74 pct', 'above a rising 50-day average'], plan=pl, eventStatus='CLEAR', rsQuality=1,
                unknown=[] if plan else ['ADR20 not computable'], **kw)


def setups_doc(session=S2, cands=None, regime='STRIKE'):
    st = lambda sym, light, status, **kw: dict(s=sym, owner='MA_PULLBACK', light=light, status=status, adtv=30.0, selection=dict(status='READY' if light == 'READY' else 'WATCH'),
                                               plan=dict(pivot=200.0, stop=190.0, target=230.0, entry=201.0), block=[], hblock=[], hflag=[], **kw)
    return dict(session=session, regime=dict(state=regime), selectionPolicy=dict(version='shared-stock-selection-1'),
                snipes=dict(status='STALK', candidates=[lp_cand('LP1'), lp_cand('LPU', plan=False)] if cands is None else cands, blocked=[dict(s='BLK')]),
                stocks={'LP1': dict(adtv=50.0), 'LPU': dict(adtv=2.0), 'SET1': st('SET1', 'READY', 'Trigger tomorrow'), 'SET2': st('SET2', 'WATCH', 'Tightening')},
                cards={'SET1': dict(entry='Buy only if the price comes back to 200', exit='sell half at the target (default, not validated)', drop=['close under 190'], warn=[])},
                shortlist=['SET1'], watch=['SET2'], readyAll=[], almost=[])


def arch(sym, name, state, status, **kw):
    return dict(archetype=name, s=sym, status=status, state=state, firstSeen=kw.pop('firstSeen', S2), untested=True, why=f'{name} why',
                trigger=dict(type='EOD_CONFIRM', price=50.0, why='confirm'), stop=dict(price=47.0, why='under vwap'),
                anchors=dict(medTurnoverCr=40.0, filing=dict(day='2026-10-26', timing='After')), invalidations=[dict(rule='gap_and_crap', hit=False)],
                exitPlan=dict(rule='T1 at +1R', mode='CHOPPY', tested=False), warnings=None, **kw)


def arch_doc(session=S2, cands=None):
    return dict(schema=1, session=session, candidates=[
        arch('XXX', 'EP', 'STALKING', 'TRIGGER_READY'), arch('YYY', 'dEP', 'TRIGGERED', 'WATCH'),
        arch('ZZZ', 'IPO', 'INVALIDATED', 'INVALIDATED'), arch('WWW', 'UR_PULLBACK', 'EXPIRED', 'EXPIRED')] if cands is None else cands)


def in_play_doc(session=S2):
    return dict(meta=dict(session=session, schema=1), rows=[
        dict(s='IP1', verdict='IN PLAY', score=7.5, rank=1, reasons=['results filed after the close'], footprint=dict(cls='ACCUMULATION'), medTurnCr=5.0, lock=None,
             catalysts=[dict(type='RESULTS_AFTER', text='Q2 results filed', weight=3), dict(type='NEW_52W_HIGH', text='new 52-week high', weight=2)]),
        dict(s='IP2', verdict='AVOID', score=1.0, rank=2, reasons=[], footprint=dict(cls='DISTRIBUTION'), medTurnCr=9.0, lock=None, catalysts=[])], eventsAhead=[])


def theme_doc(session=S2):
    return dict(schema=1, session=session, themes={
        'sub:T1': dict(silentSurge=dict(flag=True, medRetPct=1.2, deliveryZ=2.1), preRotation=False),
        'sub:T2': dict(silentSurge=dict(flag=False), preRotation=False)})


def ledger_doc(asof=S2, lane_block=None, brake=1.0):
    return dict(asof=asof, brake=dict(strikeMultiplier=brake, active=brake < 1), byLane=lane_block or {})


def inputs(session=S2, **over):
    d = dict(presence=presence_doc(session), setups=setups_doc(session), archetypes=arch_doc(session), in_play=in_play_doc(session),
             theme_tells=theme_doc(session), snipe_ledger=ledger_doc(session))
    d.update(over)
    return d


def registry_file(tmp_path, extra=()):
    feats = [dict(id='lp_post_flush', name='lp', status='UNPROVEN', evidence='x'), dict(id='ep', name='ep', status='UNPROVEN', evidence='x'),
             dict(id='dep', name='dep', status='UNPROVEN', evidence='x'), dict(id='presence_score', name='p', status='UNTESTED', evidence='x'),
             dict(id='in_play_score', name='i', status='UNTESTED', evidence='x'), *extra]
    p = tmp_path / 'feature_registry.json'
    p.write_text(json.dumps(dict(schema='x', features=feats)), encoding='utf-8')
    return str(p)


def profiles(tmp_path, name='HIGH'):
    cfg = tmp_path / 'risk.json'
    cfg.write_text(json.dumps(dict(capital=150000, risk_profile=name, risk_per_trade_pct=1.0, heat_pct=5.0, max_positions=6, profiles=P.DEFAULT_PROFILES)), encoding='utf-8')

    class L:
        names = [P.LEGACY, 'BALANCED', 'HIGH', 'ULTRA_HIGH']
        def __call__(self, n): return P.load(str(cfg), name=n)
    return P.load(str(cfg), name=name), L()


def make(tmp_path, ins=None, session=S2, prior=None, prior_session=None, profile_name='HIGH', reg_extra=()):
    prof, loader = profiles(tmp_path, profile_name)
    return D.build(ins or inputs(session), session, prior, prior_session, prof, loader, registry_file(tmp_path, reg_extra), now='2026-10-28T00:00:00+05:30')


def row(doc, subject, lane=None):
    rs = [r for r in doc['rows'] if r['subject'] == subject and (lane is None or r['lane'] == lane)]
    assert len(rs) == 1, (subject, lane, [r['lane'] for r in rs])
    return rs[0]


# ------------------------------------------------------------------------------------------------------------------ lifecycle
NEW = dict(invalidated=False, expired=False, triggered=False, armed=False, forming=False)


@pytest.mark.parametrize('prev, flags, session, expiry, state', [
    (None, {}, S2, None, 'DISCOVERED'),
    (None, dict(forming=True), S2, None, 'FORMING'),
    (None, dict(armed=True), S2, None, 'ARMED'),
    (None, dict(triggered=True), S2, None, 'TRIGGERED'),
    (None, dict(invalidated=True), S2, None, 'INVALIDATED'),
    (None, dict(expired=True), S2, None, 'EXPIRED'),
    ('FORMING', dict(armed=True), S2, None, 'ARMED'),                       # step up
    ('ARMED', {}, S2, None, 'DISCOVERED'),                                  # evidence weakened: step down
    ('ARMED', dict(forming=True), S2, None, 'FORMING'),
    ('ARMED', dict(armed=True, triggered=True), S2, None, 'TRIGGERED'),     # trigger beats armed
    ('TRIGGERED', dict(armed=True), S2, None, 'TRIGGERED'),                 # a fired trigger never steps back to ARMED
    ('TRIGGERED', {}, S2, None, 'TRIGGERED'),
    ('ARMED', dict(armed=True, triggered=True, invalidated=True), S2, None, 'INVALIDATED'),   # invalidation beats everything
    ('TRIGGERED', dict(invalidated=True), S2, None, 'INVALIDATED'),
    ('ARMED', dict(armed=True, expired=True), S2, None, 'EXPIRED'),
    ('ARMED', dict(armed=True), S3, S2, 'EXPIRED'),                         # horizon over: the session is after the expiry date
    ('TRIGGERED', dict(triggered=True), S3, S2, 'EXPIRED'),                 # also from TRIGGERED
    ('ARMED', dict(armed=True), S2, S2, 'ARMED'),                           # the expiry day itself is still live
    ('INVALIDATED', dict(invalidated=True), S2, None, 'INVALIDATED'),       # terminal stays terminal
    ('EXPIRED', dict(expired=True), S2, None, 'EXPIRED'),
    ('INVALIDATED', {}, S2, None, 'DISCOVERED'),                            # seen live again: a new cycle
    ('EXPIRED', dict(armed=True), S2, None, 'ARMED'),
])
def test_lifecycle_transition_table(prev, flags, session, expiry, state):
    got, why = D.next_state(prev, dict(NEW, **flags), session, expiry)
    assert got == state and isinstance(why, str) and why


def test_every_transition_lands_inside_the_legal_table_and_the_hard_rules_hold():
    keys = list(NEW)
    for prev in [None, *D.LIFECYCLE]:
        for combo in itertools.product([False, True], repeat=len(keys)):
            fl = dict(zip(keys, combo))
            for expiry in (None, S1, S2, S3):
                got, _ = D.next_state(prev, fl, S2, expiry)
                assert got in D.LEGAL[prev], (prev, fl, expiry, got)
                if fl['invalidated']: assert got == 'INVALIDATED'
                if prev == 'TRIGGERED': assert got in ('TRIGGERED', 'INVALIDATED', 'EXPIRED')
                if prev in D.TERMINAL and (fl['invalidated'] or fl['expired']): assert got in D.TERMINAL
    assert set(D.LEGAL) == {None, *D.LIFECYCLE}
    assert len(D.TRANSITION_RULES) >= 7                      # the rules are written down in the file, not just in code


def test_session_sequence_first_detected_carries_and_a_new_cycle_opens_after_a_terminal_state(tmp_path):
    d1 = make(tmp_path, inputs(S2), S2)
    assert row(d1, 'LP1')['first_detected'] == S2 and row(d1, 'LP1')['lifecycle_prev'] is None and row(d1, 'DDD')['lifecycle_state'] == 'INVALIDATED'
    assert row(d1, 'XXX')['lifecycle_state'] == 'ARMED' and row(d1, 'YYY')['lifecycle_state'] == 'TRIGGERED'
    ins2 = inputs(S3)
    ins2['presence'] = presence_doc(S3, rows=[r for r in presence_doc(S3)['rows'] if r['s'] != 'AAA'])                    # AAA no longer listed
    ins2['archetypes'] = arch_doc(S3, [arch('XXX', 'EP', 'TRIGGERED', 'WATCH'), arch('YYY', 'dEP', 'STALKING', 'TRIGGER_READY'),
                                      arch('ZZZ', 'IPO', 'STALKING', 'STALK', firstSeen=S3), arch('WWW', 'UR_PULLBACK', 'EXPIRED', 'EXPIRED')])
    d2 = make(tmp_path, ins2, S3, prior=d1['rows'], prior_session=S2)
    lp = row(d2, 'LP1')
    assert lp['first_detected'] == S2 and lp['lifecycle_prev'] == 'ARMED' and lp['lifecycle_state'] == 'ARMED' and lp['lifecycle_changed'] is False and lp['cycle'] == 1
    assert row(d2, 'XXX')['lifecycle_state'] == 'TRIGGERED' and row(d2, 'XXX')['lifecycle_changed'] is True
    assert row(d2, 'YYY')['lifecycle_state'] == 'TRIGGERED', 'a fired trigger does not step back to ARMED'
    z = row(d2, 'ZZZ')
    assert z['cycle'] == 2 and z['first_detected'] == S3 and z['lifecycle_state'] == 'FORMING' and z['lifecycle_prev'] == 'INVALIDATED'
    ddd = row(d2, 'DDD')
    assert ddd['lifecycle_state'] == 'INVALIDATED' and ddd['first_detected'] == S2 and ddd['cycle'] == 1      # still vetoed: no new cycle
    aaa = row(d2, 'AAA')                                                   # source fresh and it dropped the name -> EXPIRED, not silently gone
    assert aaa['lifecycle_state'] == 'EXPIRED' and aaa['carried'] is True and 'no longer listed' in aaa['lifecycle_reason'] and aaa['actionable']['value'] is False
    assert aaa['attention_rank'] is None
    assert D.validate_doc(d2) == []


def test_a_terminal_row_the_source_no_longer_lists_is_dropped_not_carried_forever(tmp_path):
    d1 = make(tmp_path, inputs(S2), S2)
    ins2 = inputs(S3); ins2['archetypes'] = arch_doc(S3, [])
    d2 = make(tmp_path, ins2, S3, prior=d1['rows'], prior_session=S2)
    assert not [r for r in d2['rows'] if r['subject'] in ('ZZZ', 'WWW')]          # were INVALIDATED / EXPIRED already
    assert row(d2, 'XXX')['lifecycle_state'] == 'EXPIRED'                           # was ARMED, source fresh and silent


# ------------------------------------------------------------------------------------------------------------------ maturity
def proven_registry(tmp_path, n=400, ci_low=0.1, last12=0.05, with_source=True):
    src = tmp_path / 'study.md'
    src.write_text(f'study result n = {n}', encoding='utf-8')
    e = dict(id='lp_post_flush', name='lp', status='PROVEN', evidence='x', n=n, ciLow=ci_low, last12mMeanR=last12)
    if with_source: e['source'] = str(src)
    p = tmp_path / 'reg_proven.json'
    p.write_text(json.dumps(dict(schema='x', features=[e, dict(id='rej', status='REJECTED'), dict(id='unp', status='UNPROVEN'), dict(id='unt', status='UNTESTED'), dict(id='prom', status='PROMISING')])), encoding='utf-8')
    return str(p)


def test_maturity_mapping_from_the_registry_status(tmp_path):
    reg = proven_registry(tmp_path)
    m = lambda feat, lane='LEADER_PULLBACK', led=None: D.lane_maturity(lane, feat, None, led, reg)[0]
    assert m('rej') == 'CONTRADICTED'
    assert m('unp') == 'HISTORICALLY_STUDIED'
    assert {m('unt'), m('prom'), m('not_in_registry'), m(None)} == {'EXPERIMENTAL'}            # a missing / unregistered id never promotes
    assert m('lp_post_flush', led=ledger_doc()) == 'SUPPORTED'                                    # PROVEN and the machine gate passes
    assert D.lane_maturity('LEADER_PULLBACK', 'lp_post_flush', None, None, str(tmp_path / 'absent.json'))[0] == 'EXPERIMENTAL'   # unreadable registry fails closed


def test_proven_without_the_machine_gate_is_not_supported(tmp_path):
    for kw in (dict(n=250), dict(ci_low=-0.01), dict(last12=-0.02), dict(with_source=False)):
        reg = proven_registry(tmp_path, **kw)
        assert D.lane_maturity('LEADER_PULLBACK', 'lp_post_flush', None, ledger_doc(), reg)[0] == 'HISTORICALLY_STUDIED', kw


def test_forward_observed_and_decay(tmp_path):
    reg = proven_registry(tmp_path)
    blk = lambda n, mean: {'LEADER_PULLBACK': dict(all=dict(n=n, meanR=mean))}
    # studied + forward rows accumulating -> FORWARD_OBSERVED; nothing forward -> stays HISTORICALLY_STUDIED; EXPERIMENTAL never skips the ladder
    assert D.lane_maturity('LEADER_PULLBACK', 'unp', None, ledger_doc(lane_block=blk(5, 0.3)), reg)[0] == 'FORWARD_OBSERVED'
    assert D.lane_maturity('LEADER_PULLBACK', 'unp', None, ledger_doc(), reg)[0] == 'HISTORICALLY_STUDIED'
    assert D.lane_maturity('LEADER_PULLBACK', 'unt', None, ledger_doc(lane_block=blk(5, 0.3)), reg)[0] == 'EXPERIMENTAL'
    # decay: enough forward rows and a non-positive mean net R -> CONTRADICTED, whatever the registry says (even PROVEN)
    for feat in ('unp', 'unt', 'lp_post_flush'):
        mat, basis = D.lane_maturity('LEADER_PULLBACK', feat, None, ledger_doc(lane_block=blk(D.DECAY_MIN_N, -0.2)), reg)
        assert mat == 'CONTRADICTED' and 'decay' in basis
    assert D.lane_maturity('LEADER_PULLBACK', 'unp', None, ledger_doc(lane_block=blk(D.DECAY_MIN_N - 1, -0.9)), reg)[0] == 'FORWARD_OBSERVED'   # too few rows to call decay


def test_presence_is_contradicted_as_an_entry_and_attention_only(tmp_path):
    d = make(tmp_path)
    r = row(d, 'AAA')
    assert r['maturity'] == 'CONTRADICTED' and 'EDGE plan' in r['maturity_basis'] and r['attention_role'] == 'ATTENTION_ONLY'
    assert r['actionable']['value'] is False and r['sizing']['shares'] == 0


# ------------------------------------------------------------------------------------------------------------------ stale propagation
def test_all_fresh_is_ok_and_rows_are_not_stale(tmp_path):
    d = make(tmp_path)
    assert d['run_status'] == 'OK' and d['run_status_reasons'] == [] and all(not r['stale'] for r in d['rows'])
    assert {k: v['status'] for k, v in d['sources'].items()} == {k: 'OK' for k in ('presence', 'setups', 'archetypes', 'in_play', 'theme_tells', 'snipe_ledger', 'registry')}


def test_a_stale_source_marks_the_run_and_its_rows_never_actionable_never_sized(tmp_path):
    ins = inputs(S2); ins['setups'] = setups_doc(S1)                   # setups is one session behind
    d = make(tmp_path, ins)
    assert d['run_status'] == 'STALE' and d['sources']['setups']['status'] == 'STALE' and d['sources']['setups']['lag'] == 1
    assert any('setups' in x for x in d['run_status_reasons']) and any('stale' in n for n in d['notes'])
    for sym, lane in (('LP1', 'LEADER_PULLBACK'), ('SET1', 'SETUP')):
        r = row(d, sym, lane)
        assert r['stale'] is True and r['stale_sources'][0] == 'setups' and r['observed_session'] == S1
        assert r['actionable']['value'] is False and r['sizing']['shares'] == 0 and 'stale' in r['sizing']['reason']
    assert row(d, 'XXX')['stale'] is False and row(d, 'XXX')['actionable']['value'] is True        # other sources are unaffected
    assert d['counts']['stale'] == 4 and d['counts']['rows'] == 15
    assert D.validate_doc(d) == []


def test_a_missing_source_is_stale_not_empty_and_all_missing_is_failed(tmp_path):
    d = make(tmp_path, inputs(S2, presence=None))
    assert d['run_status'] == 'STALE' and d['sources']['presence']['status'] == 'MISSING' and d['sources']['presence']['rows'] == 0
    assert not [r for r in d['rows'] if r['lane'] == 'PRESENCE'] and d['counts']['rows'] == 11
    none = {k: None for k in D.SOURCES}
    f = make(tmp_path, none)
    assert f['run_status'] == 'FAILED' and f['rows'] == [] and f['run_status_reasons']


def test_a_stale_source_carries_prior_rows_instead_of_expiring_them(tmp_path):
    d1 = make(tmp_path, inputs(S2), S2)
    ins2 = inputs(S3, presence=None)                                    # presence did not run tonight
    d2 = make(tmp_path, ins2, S3, prior=d1['rows'], prior_session=S2)
    a = row(d2, 'AAA')
    assert a['carried'] is True and a['stale'] is True and a['lifecycle_state'] == 'ARMED' and a['stale_sources'][0] == 'presence'
    assert a['actionable']['value'] is False and a['sizing']['shares'] == 0 and a['attention_rank'] is not None
    assert d2['run_status'] == 'STALE'


def test_a_stale_ledger_keeps_prices_actionable_but_zeroes_every_size(tmp_path):
    d = make(tmp_path, inputs(S2, snipe_ledger=ledger_doc(S1)))
    assert d['run_status'] == 'STALE' and d['sources']['snipe_ledger']['status'] == 'STALE'
    r = row(d, 'LP1')
    assert r['stale'] is False and r['actionable']['value'] is True and 'snipe_ledger' in r['stale_sources']
    assert r['sizing']['shares'] == 0 and 'snipe_ledger' in r['sizing']['reason']


def test_a_future_dated_source_is_not_trusted(tmp_path):
    d = make(tmp_path, inputs(S2, in_play=in_play_doc(S3)))
    assert d['sources']['in_play']['status'] == 'AHEAD' and d['run_status'] == 'STALE'


# ------------------------------------------------------------------------------------------------------------------ sizing
def test_sizing_is_zero_without_the_gate_and_follows_the_profile_formula_with_it(tmp_path):
    # HIGH: HISTORICALLY_STUDIED -> experiment sleeve only: 150000 x 1% x 0.25 = 375 Rs of risk / 5 Rs per share = 75 shares, labelled PILOT
    d = make(tmp_path, profile_name='HIGH')
    lp = row(d, 'LP1')
    assert lp['maturity'] == 'HISTORICALLY_STUDIED' and lp['sizing']['shares'] == 75 and lp['sizing']['label'] == 'PILOT' and lp['sizing']['tier'] == 'HISTORICALLY_STUDIED'
    assert lp['sizing']['risk_rs'] == 375.0 and lp['actionable']['value'] and lp['suitable']['value']
    assert lp['sizing']['mandates']['HIGH'] == 75 and lp['sizing']['mandates']['AGGRESSIVE'] == 0 and set(lp['sizing']['mandates']) == {P.LEGACY, 'BALANCED', 'HIGH', 'ULTRA_HIGH'}
    # AGGRESSIVE has no experiment sleeve: the same call is not promoted by the registry -> 0 shares, with the reason, and the row is not "suitable"
    a = make(tmp_path, profile_name=P.LEGACY)
    r = row(a, 'LP1')
    assert r['sizing']['shares'] == 0 and r['sizing']['label'] == 'NONE' and 'no experiment sleeve' in r['sizing']['reason'] and r['suitable']['value'] is False


def test_supported_maturity_sizes_the_main_budget_only_when_the_gate_passes(tmp_path):
    reg = proven_registry(tmp_path)
    ins = inputs(S2, snipe_ledger=ledger_doc(S2, lane_block={'LEADER_PULLBACK': dict(all=dict(n=40, meanR=0.3))}))
    prof, loader = profiles(tmp_path, P.LEGACY)
    d = D.build(ins, S2, None, None, prof, loader, reg, now='x')
    r = row(d, 'LP1')
    assert r['maturity'] == 'SUPPORTED' and r['sizing']['label'] == 'FULL' and r['sizing']['shares'] == 300     # 150000 x 1% x STRIKE 1.0 / 5 Rs per share
    ref = prof.size('SUPPORTED', 'STRIKE', 1.0, None, 100.0, 50.0, risk_per_share=5.0)
    assert r['sizing']['shares'] == ref['shares'] == 300 and r['sizing']['binding'] == ref['binding']              # the formula is risk_profile.size, nothing else
    bad = D.build(ins, S2, None, None, prof, loader, proven_registry(tmp_path, n=250), now='x')                     # gate fails -> not SUPPORTED -> 0 under AGGRESSIVE
    rb = row(bad, 'LP1')
    assert rb['maturity'] == 'FORWARD_OBSERVED' and rb['sizing']['shares'] == 0 and 'no experiment sleeve' in rb['sizing']['reason']   # studied + forward rows, but not promoted


@pytest.mark.parametrize('what, mutate, needle', [
    ('contradicted', lambda i: i.__setitem__('snipe_ledger', ledger_doc(S2, lane_block={'LEADER_PULLBACK': dict(all=dict(n=40, meanR=-1.0))})), 'CONTRADICTED'),
    ('vetoed', lambda i: i['setups']['snipes'].__setitem__('candidates', [lp_cand('LP1', veto='results 0-1 sessions ahead')]), 'vetoed'),
    ('no stop', lambda i: i['setups']['snipes']['candidates'][0]['plan'].__setitem__('stop', None), 'entry/stop'),
    ('stop above entry', lambda i: i['setups']['snipes']['candidates'][0]['plan'].__setitem__('stop', 120.0), 'entry/stop'),
    ('unknown regime', lambda i: i['setups'].__setitem__('regime', dict(state='FLUSH')), 'regime'),
])
def test_other_things_that_size_zero(tmp_path, what, mutate, needle):
    ins = inputs(S2); mutate(ins)
    r = row(make(tmp_path, ins), 'LP1')
    assert r['sizing']['shares'] == 0 and needle in r['sizing']['reason'], (what, r['sizing']['reason'])
    assert r['sizing']['label'] == 'NONE'
    if what != 'unknown regime': assert r['actionable']['value'] is False        # an unknown regime still has a defined entry; only the size is refused


def test_only_an_armed_row_is_sized_and_triggered_rows_are_positions_to_manage(tmp_path):
    d = make(tmp_path)
    y = row(d, 'YYY')
    assert y['lifecycle_state'] == 'TRIGGERED' and y['sizing']['shares'] == 0 and 'manage the position' in y['sizing']['reason'] and y['actionable']['value'] is False
    u = row(d, 'LPU')
    assert u['lifecycle_state'] == 'DISCOVERED' and u['sizing']['shares'] == 0 and u['missing_inputs']
    for r in d['rows']:
        if r['sizing']['shares'] > 0: assert r['lifecycle_state'] == 'ARMED' and not r['stale'] and r['maturity'] != 'CONTRADICTED' and r['attention_role'] == 'ENTRY_LANE'


def test_capacity_floor_decides_suitability(tmp_path):
    ins = inputs(S2)
    ins['setups']['stocks']['LP1']['adtv'] = 0.5                                            # under HIGH's 5 Cr floor
    r = row(make(tmp_path, ins, profile_name='HIGH'), 'LP1')
    assert r['capacity']['meets_floor'] is False and r['suitable']['value'] is False and r['sizing']['shares'] == 0
    assert 'floor' in ' '.join(r['suitable']['reasons']) and r['capacity']['tier'] == 'lt1cr'
    ins['setups']['stocks']['LP1'].pop('adtv')
    r2 = row(make(tmp_path, ins), 'LP1')
    assert r2['capacity']['mdvt_cr'] is None and 'median daily traded value' in r2['missing_inputs'] and r2['suitable']['value'] is False


# ------------------------------------------------------------------------------------------------------------------ fixture session, ranking, passthrough
def test_fixture_session_counts_ranks_and_reasons(tmp_path):
    d = make(tmp_path)
    c = d['counts']
    assert d['schema'] == D.SCHEMA and d['session'] == S2 and d['run_status'] == 'OK' and c['rows'] == 15 and c['subjects'] == 15
    assert c['byLifecycle'] == {'DISCOVERED': 1, 'FORMING': 5, 'ARMED': 4, 'TRIGGERED': 1, 'INVALIDATED': 3, 'EXPIRED': 1}
    assert c['byLane'] == {'PRESENCE': 4, 'LEADER_PULLBACK': 2, 'SETUP': 2, 'EARNINGS_REACTION': 2, 'IPO_WINDOW': 1, 'PULLBACK_REACCUM': 1, 'IN_PLAY': 2, 'THEME_ROTATION': 1}
    assert c['actionable'] == 3 and c['sized'] == 3 and c['excluded']['snipes_blocked'] == 1
    ranked = [r['subject'] for r in sorted((r for r in d['rows'] if r['attention_rank']), key=lambda r: r['attention_rank'])]
    # M6: EP is EXPERIMENTAL in lanes.py, below LP1's HISTORICALLY_STUDIED maturity, so LP1 ranks first (maturity before lane priority)
    assert ranked[:3] == ['LP1', 'XXX', 'SET1']
    assert ranked[3] == 'YYY' and ranked[4] == 'AAA'                                         # then TRIGGERED, then the attention-only ARMED name
    assert sorted(r['attention_rank'] for r in d['rows'] if r['attention_rank']) == list(range(1, 12))
    assert all(r['attention_rank'] is None for r in d['rows'] if r['lifecycle_state'] in D.TERMINAL)
    x = row(d, 'XXX')
    assert x['lane'] == 'EARNINGS_REACTION' and x['variant'] == 'EP' and x['strategy_version'] == 'EP@archetypes-1' and x['maturity'] == 'EXPERIMENTAL'   # M6: the EP lane config is EXPERIMENTAL
    assert x['trigger']['price'] == 50.0 and x['plan'] == dict(entry=50.0, stop=47.0, target=None) and x['exit_policy']['tested'] is False
    assert x['horizon']['sessions'] == 3 and x['expiry'] == D.add_sessions(x['first_detected'], 3) and x['countercase'] and x['invalidation'][0]['rule'] == 'gap_and_crap'
    assert {e['kind'] for e in x['evidence']} == {'disclosed', 'inferred'}                  # the results filing is disclosed, the archetype rule is inferred
    ip = row(d, 'IP1')
    assert [e['kind'] for e in ip['evidence']] == ['disclosed', 'inferred'] and ip['lifecycle_state'] == 'FORMING' and ip['actionable']['value'] is False
    assert row(d, 'IP2')['lifecycle_state'] == 'INVALIDATED' and row(d, 'IP2')['interesting']['value'] is False
    th = row(d, 'sub:T1')
    assert th['subject_kind'] == 'theme' and th['lane'] == 'THEME_ROTATION' and th['lifecycle_state'] == 'FORMING'
    assert d['bySubject']['LP1'] == [row(d, 'LP1')['row_id']] and row(d, 'LP1')['row_id'] == f'{S2}|security:LP1|LEADER_PULLBACK'
    bbb = row(d, 'BBB')
    assert any(e['kind'] == 'disclosed' for e in bbb['evidence']) and bbb['lifecycle_state'] == 'FORMING' and bbb['interesting']['value']
    assert row(d, 'DDD')['interesting']['value'] is False and row(d, 'DDD')['invalidation'][-1]['hit'] is True
    assert row(d, 'SET1')['exit_policy']['text'].startswith('sell half') and row(d, 'SET1')['maturity'] == 'EXPERIMENTAL'


def test_auction_close_is_passed_through_defensively(tmp_path):
    ins = inputs(S2)
    ins['presence']['rows'][0]['footprint'] = dict(auctionClose=True, ls_auction=0.31)          # lives on a nested footprint dict
    ins['setups']['snipes']['candidates'][0]['auctionClose'] = False                           # or directly on the candidate
    ins['archetypes']['candidates'][0]['anchors']['auctionNote'] = 'close printed in the closing auction'
    ins['in_play']['rows'][0]['footprint']['auctionClose'] = 'weird'                            # any shape is copied, never interpreted
    d = make(tmp_path, ins)
    assert row(d, 'AAA')['auctionClose'] == dict(auctionClose=True, ls_auction=0.31)
    assert row(d, 'LP1')['auctionClose'] == dict(auctionClose=False)
    assert row(d, 'XXX')['auctionClose'] == dict(auctionNote='close printed in the closing auction')
    assert row(d, 'IP1')['auctionClose'] == dict(auctionClose='weird')
    assert row(d, 'BBB')['auctionClose'] is None and D.validate_doc(d) == []


def test_garbage_in_a_source_does_not_crash_the_build(tmp_path):
    ins = inputs(S2)
    ins['presence']['rows'] = [None, 'x', dict(s='GOOD', tier='PRESENT', rank=1, score=0.5), dict(tier='PRESENT')]
    ins['archetypes']['candidates'] = [None, dict(s='NOARCH'), dict(s='ODD', archetype='NEWTYPE', state='STALKING', status='WATCH')]
    ins['setups']['snipes']['candidates'] = [dict(s='LP1', plan='not a dict'), 'junk']
    d = make(tmp_path, ins)
    assert row(d, 'GOOD')['lane'] == 'PRESENCE' and row(d, 'ODD')['lane'] == 'ARCHETYPE_NEWTYPE' and D.validate_doc(d) == []


# ------------------------------------------------------------------------------------------------------------------ schema / files
def test_json_round_trip_and_schema(tmp_path):
    d = make(tmp_path)
    assert D.validate_doc(d) == []
    assert json.loads(json.dumps(d)) == d                                   # strict JSON: no NaN / tuples / non-string keys
    assert set(d) == set(D.DOC_FIELDS)
    for r in d['rows']:
        assert tuple(r) == tuple(D.ROW_FIELDS), r['row_id']                 # every row carries every field, in the schema order
    assert len(D.ROW_FIELDS) == 38
    bad = copy.deepcopy(d['rows'][0])
    bad.pop('maturity'); bad['lifecycle_state'] = 'LIVE'; bad['evidence'] = [dict(kind='guess')]
    errs = D.validate_row(bad)
    assert any('missing field maturity' in e for e in errs) and any('lifecycle_state' in e for e in errs) and any('disclosed or inferred' in e for e in errs)
    sized_stale = copy.deepcopy(row(d, 'LP1')); sized_stale['stale'] = True
    assert any('shares > 0' in e for e in D.validate_row(sized_stale))
    assert D.validate_doc(dict(d, run_status='GREEN')) and D.validate_doc([]) == ['document is not an object']


def test_jsonl_and_json_files_round_trip_and_history_feeds_the_next_night(tmp_path):
    ddir, out = tmp_path / 'decisions', tmp_path / 'decisions.json'
    d = make(tmp_path)
    info = D.write_outputs(d, str(out), str(ddir))
    lines = D.read_jsonl(str(ddir / f'{S2}.jsonl'))
    assert lines == d['rows'] and info['jsonl_bytes'] > 0 and json.loads(out.read_text(encoding='utf-8')) == d
    assert D.prior_file(S3, str(ddir)).endswith(f'{S2}.jsonl') and D.prior_file(S2, str(ddir)) is None
    (ddir / 'bad.jsonl').write_text('x', encoding='utf-8')
    (ddir / f'{S1}.jsonl').write_text('{"half": \n' + json.dumps(d['rows'][0]) + '\n', encoding='utf-8')      # a corrupt line is skipped, not fatal
    assert D.read_jsonl(str(ddir / f'{S1}.jsonl')) == [d['rows'][0]]
    assert D.prior_file(S3, str(ddir)).endswith(f'{S2}.jsonl')


def write_sources(data_dir, ins):
    data_dir.mkdir(parents=True, exist_ok=True)
    for k, (fname, _) in D.SOURCES.items():
        if ins.get(k) is not None: (data_dir / fname).write_text(json.dumps(ins[k]), encoding='utf-8')


@pytest.mark.live_profile
def test_run_end_to_end_writes_both_files_and_a_failed_run_never_overwrites_history(tmp_path, monkeypatch):
    profiles(tmp_path)                                                       # writes tmp_path/risk.json (risk_profile HIGH)
    monkeypatch.setattr(P, 'RISK_CONFIG', str(tmp_path / 'risk.json'))
    monkeypatch.setattr(RG, 'PATH', registry_file(tmp_path)); RG._CACHE.clear()
    data, ddir, out = tmp_path / 'data', tmp_path / 'decisions', tmp_path / 'data' / 'decisions.json'
    write_sources(data, inputs(S2))
    doc = D.run(S2, str(data), str(out), str(ddir), now='t')
    assert doc['run_status'] == 'OK' and doc['profile']['name'] == 'HIGH' and (ddir / f'{S2}.jsonl').exists() and json.loads(out.read_text(encoding='utf-8'))['session'] == S2
    hist = (ddir / f'{S2}.jsonl').read_text(encoding='utf-8')
    empty = tmp_path / 'empty'; empty.mkdir()
    fail = D.run(S3, str(empty), str(out), str(ddir), now='t')
    assert fail['run_status'] == 'FAILED' and fail['rows'] == [] and fail['lastGoodSession'] == S2
    on_disk = json.loads(out.read_text(encoding='utf-8'))
    assert on_disk['run_status'] == 'FAILED' and on_disk['lastGoodSession'] == S2 and on_disk['rows'] == []      # the UI sees FAILED, never "no opportunities"
    assert not (ddir / f'{S3}.jsonl').exists() and (ddir / f'{S2}.jsonl').read_text(encoding='utf-8') == hist
    assert D.main(['--session', S3, '--data-dir', str(empty), '--out', str(out), '--dir', str(ddir), '--no-write']) == 1


def test_a_builder_exception_becomes_a_failed_document(tmp_path, monkeypatch):
    monkeypatch.setattr(D, 'build', lambda *a, **k: (_ for _ in ()).throw(RuntimeError('boom')))
    data = tmp_path / 'data'; write_sources(data, inputs(S2))
    doc = D.run(S2, str(data), str(tmp_path / 'o.json'), str(tmp_path / 'dec'), now='t')
    assert doc['run_status'] == 'FAILED' and 'boom' in doc['error'] and D.validate_doc(doc) == []


# ------------------------------------------------------------------------------------------------------------------ wiring
def test_decisions_json_is_a_registered_stamped_output_but_not_in_the_hard_gate():
    assert S.OUTPUTS['decisions.json'] == ('web/tools/decisions.py', ['prices']) and 'decisions.json' not in S.FILES


def _main_tree():
    tree = ast.parse(Path(R.__file__).read_text(encoding='utf-8'))
    return next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')


def test_decisions_step_runs_after_presence_setups_audit_and_ledger_before_today_final():
    """The record reads setups.json (build_setups, then the risk-lock guard) and the ledger summary, so it follows presence AND build_setups AND the snipe ledger."""
    main = _main_tree()
    calls = lambda name: [n for n in ast.walk(main) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == name]
    runs = lambda label: [n for n in calls('run') if n.args and isinstance(n.args[0], ast.Constant) and n.args[0].value == label]
    hook, ledger, final = calls('decisions_step'), calls('snipe_ledger_step'), runs('today final')
    resolve = calls('ledger_resolve_step')
    assert len(hook) == 1 and ledger and final and resolve
    assert calls('w2_wire')[0].lineno < runs('build_setups')[0].lineno < hook[0].lineno
    assert resolve[0].lineno < runs('build_setups')[0].lineno, 'coordinator fix: the ledger summary is built before build_setups sizes the cards'
    assert hook[0].lineno < ledger[0].lineno < final[0].lineno, 'the append (phase B) runs after the decision record, before today final'
    owners = [n for n in ast.walk(main) if isinstance(n, ast.Try) and hook[0] in list(ast.walk(n)) and final[0] in list(ast.walk(n))]
    assert owners, 'inside the try that owns the rollback, like the other steps'


def test_decisions_step_is_non_fatal_and_stamps_the_output(monkeypatch, tmp_path):
    calls, stamped, logs = [], [], []
    monkeypatch.setattr(R, 'DATA', str(tmp_path))   # the failure branch writes decisions.json: never the real one
    monkeypatch.setattr(R, 'run', lambda label, args, cwd=None, env=None: calls.append((label, args)))
    monkeypatch.setattr(R.stamps, 'stamp_output', lambda data, f, E, run_id, **k: stamped.append(f) or {'as_of': E.isoformat()})
    monkeypatch.setattr(R, 'log', lambda msg: logs.append(msg))
    import datetime as dt
    R.decisions_step(dt.date(2026, 10, 26), {}, 'run-1')
    assert calls[0][0] == 'decisions' and Path(calls[0][1][1]).name == 'decisions.py' and calls[0][1][-2:] == ['--session', '2026-10-26'] and stamped == ['decisions.json']

    def boom(*a, **k): raise RuntimeError('decisions failed (exit 1)')
    monkeypatch.setattr(R, 'run', boom); stamped.clear()
    R.decisions_step(dt.date(2026, 10, 26), {}, 'run-1')                    # does not raise; nothing stamped
    assert stamped == [] and any('decisions not rebuilt' in m for m in logs)

"""W3b regression tests (design/LIVE_AUDIT_BACKLOG_2026-10-26.md section 3): snipe demotion tiers, event status computed inside snipes from RAW feeds,
the post-results catalyst window, edge display fields, the theme handshake and the Model 3 gate wording. Synthetic fixtures only; every disk input is injected.
Nothing here tests an edge: tiers, boosts and labels are ranking and display, and one test pins that the LP plan, status and ACT gating do not move."""
import copy
import json
import os
import sys
from datetime import date

import pytest

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
import archetypes as AR  # noqa: E402
import event_guard as EG  # noqa: E402
import jlaw_edges as JL  # noqa: E402
import snipes as SN  # noqa: E402
import test_archetypes as TA  # noqa: E402
import test_w3_snipes as T  # noqa: E402

SESSION = '2026-10-23'                    # the session of the leader_panel fixture (a Friday); 2026-10-26 is one session ahead


# ------------------------------------------------------------------ fixtures
def write_feeds(tmp_path, meetings=(), filings=()):
    """(ep path, announcements path). meetings = (symbol, ts of the intimation, meeting date); filings = (symbol, filing day, timing)."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    ep, ann = tmp_path / 'ep.jsonl', tmp_path / 'ann.jsonl'
    with open(ep, 'w', encoding='utf-8') as fh:
        for s, d, tm in filings: fh.write(json.dumps(dict(symbol=s, filing_day=d, timing=tm)) + '\n')
    with open(ann, 'w', encoding='utf-8') as fh:
        for s, ts, md in meetings:
            fh.write(json.dumps(dict(kind='BOARD_MEETING', symbol=s, ts=ts, meeting_date=md, purpose='Financial Results', is_results=True)) + '\n')
        fh.write(json.dumps(dict(kind='ANNOUNCEMENT', symbol='ZZZ', ts='2026-10-01T10:00:00', purpose=None)) + '\n')
    return str(ep), str(ann)


def feeds_for(tmp_path, **kw):
    return SN.load_event_feeds(*write_feeds(tmp_path, **kw))


def theme(name, members, tag='NEUTRAL', pressure='NONE', surge=False, pre=False, exit_mode='NORMAL', ft=0.5):
    return dict(lens='sub', name=name, memberSyms=list(members), tag=tag, exitPressure=dict(state=pressure, on=2 if pressure == 'ROLLING_OVER' else 0, of=4),
                silentSurge=dict(flag=surge), preRotation=pre, exitMode=exit_mode, followThroughRate=ft)


def theme_doc(session, *themes):
    return dict(session=session, themes={f"sub:{t['name']}": t for t in themes})


NO_THEME, NO_RS = {}, {}


def scan(p, **kw):
    kw.setdefault('theme_doc', NO_THEME); kw.setdefault('rs_doc', NO_RS)
    kw.setdefault('events', dict(filings={}, meetings={}, ok=True, warnings=[], label='feed'))
    return T.scan(p, **kw)


# ------------------------------------------------------------------ item 1: rank tiers
def row(s, impulse=0.5, **kw):
    base = dict(s=s, rs63=90.0, er60=0.5, themeBreadth=50.0, impulseEr=impulse, supplyWall=False, gaveItBack=False,
                trigger=dict(status='RECLAIMED'), footprint=dict(latest='QUIET'), eventStatus='CLEAR', eventSessionsAway=None, themeStatus='NEUTRAL')
    base.update(kw)
    return base


def test_tiers_push_worst_last_in_the_stated_order():
    rows = [row('WALL', 0.9, supplyWall=True), row('BACK', 0.9, gaveItBack=True), row('RESULTS', 0.9, eventStatus='RESULTS_AHEAD', eventSessionsAway=1),
            row('DIST', 0.9, footprint=dict(latest='DISTRIBUTION')), row('WAIT', 0.9, trigger=dict(status='WAIT_RECLAIM')),
            row('ROLL', 0.9, themeStatus='ROLLING_OVER'), row('FADE', 0.9, themeStatus='FADE_PRONE'), row('CLEAN', 0.1)]   # FADE_PRONE is NOT a demotion for a pullback
    got = [r['s'] for r in sorted(rows, key=SN.rank_key)]
    assert got[:2] == ['FADE', 'CLEAN']                                   # undemoted names (FADE_PRONE on a pullback is not a demotion) beat every demoted name
    # badness grows 5 < 4 < 3 < 2 < 1 (tier 1, supply wall / gave it back, is the worst); impulse is equal, so the tier alone decides
    assert got == ['FADE', 'CLEAN', 'ROLL', 'WAIT', 'DIST', 'RESULTS', 'BACK', 'WALL']
    # FADE (impulse 0.9, no demotion) leads CLEAN (0.1); ROLLING_OVER is the only theme demotion


def test_fade_prone_demotes_only_breakout_archetypes():
    assert SN.rank_tiers(row('LP', themeStatus='FADE_PRONE'))[4] == 0
    for a in ('UR_PULLBACK', 'dEP', 'EP', 'EP_SPRING', 'STRETCH_SNAPBACK', 'IPO', 'LEADER_PULLBACK'):
        assert SN.rank_tiers(row('X', themeStatus='FADE_PRONE', archetype=a))[4] == 0
    for a in ('TIGHT_PIVOT', 'HTF_POWER'):
        assert SN.rank_tiers(row('X', themeStatus='FADE_PRONE', archetype=a))[4] == 1
    for a in (None, 'UR_PULLBACK', 'dEP', 'TIGHT_PIVOT'):                       # ROLLING_OVER demotes every archetype
        assert SN.rank_tiers(row('X', themeStatus='ROLLING_OVER', archetype=a))[4] == 1
    assert SN.rank_demotions(row('X', themeStatus='FADE_PRONE')) == []


def test_inside_a_tier_impulse_then_er60_then_rs63_then_breadth_then_symbol():
    rows = [row('B', 0.50, er60=0.6), row('A', 0.50, er60=0.6), row('C', 0.80, er60=0.1), row('D', 0.50, er60=0.7), row('E', 0.50, er60=0.6, rs63=95.0),
            row('F', 0.50, er60=0.6, themeBreadth=70.0)]
    assert [r['s'] for r in sorted(rows, key=SN.rank_key)] == ['C', 'D', 'E', 'F', 'A', 'B']


def test_results_two_or_three_sessions_ahead_do_not_demote():
    far = row('FAR', 0.5, eventStatus='RESULTS_AHEAD', eventSessionsAway=2)
    assert SN.rank_tiers(far)[1] == 0 and SN.rank_tiers(row('NEAR', 0.5, eventStatus='RESULTS_AHEAD', eventSessionsAway=0))[1] == 1
    assert SN.rank_tiers(row('REP', 0.5, eventStatus='JUST_REPORTED', eventSessionsAway=-1))[1] == 0


def test_skygold_case_ranks_below_the_reclaimed_clear_names():
    sky = row('SKYGOLD', 0.631, trigger=dict(status='WAIT_RECLAIM'), footprint=dict(latest='DISTRIBUTION'), eventStatus='RESULTS_AHEAD', eventSessionsAway=1)
    others = [row(s, i) for s, i in (('SAMBHV', 0.347), ('ONEPOINT', 0.795), ('FILATEX', 0.434), ('KOPRAN', 0.344), ('SMSPHARMA', 0.379))]
    got = [r['s'] for r in sorted([sky] + others, key=SN.rank_key)]
    assert got[-1] == 'SKYGOLD' and got[0] == 'ONEPOINT'
    assert SN.rank_demotions(sky) == ['results in 1 session', "today's footprint is distribution", 'waiting to reclaim']


# ------------------------------------------------------------------ item 1: event status inside snipes, from raw feeds
def test_event_status_from_raw_feeds_results_ahead_just_reported_and_clear(tmp_path):
    feeds = feeds_for(tmp_path, meetings=[('SKYGOLD', '2026-10-22T17:38:41', '2026-10-27')], filings=[('CYIENT', '2026-10-22', 'After')])
    cal = EG.TradingCalendar(EG.DEFAULT_ROOT)
    sky = SN.event_status('SKYGOLD', '2026-10-26', feeds, cal)
    assert sky['eventStatus'] == 'RESULTS_AHEAD' and sky['eventSessionsAway'] == 1 and sky['eventDate'] == '2026-10-27' and '27-Oct' in sky['eventChip']
    cy = SN.event_status('CYIENT', '2026-10-26', feeds, cal)
    assert cy['eventStatus'] == 'JUST_REPORTED' and cy['eventChip']
    assert SN.event_status('SAMBHV', '2026-10-26', feeds, cal)['eventStatus'] == 'CLEAR'
    # no lookahead: a meeting intimated after the session is not known yet, and a filing after the session is not read
    late = feeds_for(tmp_path / 'late', meetings=[('SKYGOLD', '2026-10-27T09:00:00', '2026-10-28')], filings=[('CYIENT', '2026-10-27', 'After')])
    assert SN.event_status('SKYGOLD', '2026-10-26', late, cal)['eventStatus'] == 'CLEAR'
    assert SN.event_status('CYIENT', '2026-10-26', late, cal)['eventStatus'] == 'CLEAR'


def test_event_status_latest_intimation_wins_so_a_postponement_clears_the_flag(tmp_path):
    feeds = feeds_for(tmp_path, meetings=[('SKYGOLD', '2026-10-15T10:00:00', '2026-10-27'), ('SKYGOLD', '2026-10-22T10:00:00', '2026-11-14')])
    assert SN.event_status('SKYGOLD', '2026-10-26', feeds, EG.TradingCalendar(EG.DEFAULT_ROOT))['eventStatus'] == 'CLEAR'


def test_missing_feeds_make_the_event_unknown_never_clear(tmp_path):
    out = SN.load_event_feeds(str(tmp_path / 'nope.jsonl'), str(tmp_path / 'nope2.jsonl'))
    assert out['ok'] is False
    r = SN.event_status('X', SESSION, out, EG.TradingCalendar(EG.DEFAULT_ROOT))
    assert r['eventStatus'] is None and r['eventChip'] is None and 'unknown' in r['eventNote']


def test_snipes_never_reads_the_late_built_json_files():
    src = open(os.path.join(H, 'snipes.py'), encoding='utf-8').read()
    assert "in_play.json'" not in src and "event_guard.json'" not in src and 'IN_PLAY' not in src


def test_scan_sinks_the_results_tomorrow_name_and_leaves_plan_status_and_act_alone(tmp_path):
    p, _ = T.leader_panel()
    base = scan(p, display=False)
    feeds = feeds_for(tmp_path, meetings=[('L07', '2026-10-20T10:00:00', '2026-10-26')])
    out = scan(p, events=feeds)
    assert [c['s'] for c in base['candidates']] == ['L07', 'L10', 'L09']
    assert [c['s'] for c in out['candidates']] == ['L10', 'L09', 'L07'] and [c['rank'] for c in out['candidates']] == [1, 2, 3]
    l07 = out['candidates'][-1]
    assert l07['eventStatus'] == 'RESULTS_AHEAD' and l07['eventSessionsAway'] == 1 and l07['eventChip'] and l07['rankDemotions'][0] == 'results in 1 session'
    assert all(c['eventStatus'] == 'CLEAR' and c['eventChip'] for c in out['candidates'][:2])
    old = {c['s']: c for c in base['candidates']}
    for c in out['candidates']:
        if c['s'] == 'L07':
            # Wave 5: results 0-1 sessions ahead vetoes size to 0
            assert c['plan']['size']['shares'] == 0 and c['plan']['size']['binding'] == 'veto'
            assert 'results 0-1 sessions ahead' in c['plan']['size']['sizeVetoReason']
        else:
            for k in ('status', 'plan', 'sizeMultiplier', 'reasons', 'warnings', 'supplyWall', 'gaveItBack', 'er60', 'impulseEr', 'rs63'):
                assert c[k] == old[c['s']][k], (c['s'], k)
    assert out['status'] == base['status'] == 'STALK' and out['universe'] == base['universe']
    assert all('eventStatus' not in c for c in base['candidates'])      # display=False (historical replays) adds none of the W3b fields


def test_replay_mode_stays_off_the_display_fields():
    p, _ = T.leader_panel()
    out = T.scan(p, check_hazards=False)
    assert all(not any(k in c for k in ('eventStatus', 'themeStatus', 'confluence', 'rsQuality')) for c in out['candidates'])


# ------------------------------------------------------------------ item 4: theme handshake
def test_theme_status_words_and_priority():
    f = SN.theme_status_of
    assert f(theme('T', [], pressure='ROLLING_OVER', tag='FADE_PRONE', surge=True)) == 'ROLLING_OVER'
    assert f(theme('T', [], tag='FADE_PRONE', surge=True)) == 'FADE_PRONE'
    assert f(theme('T', [], surge=True, pre=True)) == 'SILENT_SURGE' and f(theme('T', [], pre=True)) == 'PRE_ROTATION'
    assert f(theme('T', [], tag='TRENDING')) == 'TRENDING' and f(theme('T', [], tag='INSUFFICIENT')) == 'NEUTRAL'


def test_theme_handshake_session_rules_and_fast_let_run_text():
    rolling = theme('Gems', ['A'], pressure='ROLLING_OVER', exit_mode='FAST')
    same = SN.theme_handshake('A', None, '2026-10-26', theme_doc('2026-10-26', rolling))
    assert same['themeStatus'] == 'ROLLING_OVER' and same['themeExit'] == 'FAST' and same['themeLabel'] is None and '+1R' in same['themeExitWhy'] and 'day 3' in same['themeExitWhy']
    stale = SN.theme_handshake('A', None, '2026-10-26', theme_doc('2026-10-23', rolling))
    assert stale['themeStatus'] == 'ROLLING_OVER' and stale['themeLabel'] == 'theme as of 2026-10-23' and stale['themeExitWhy'].endswith('(theme as of 2026-10-23)')
    future = SN.theme_handshake('A', None, '2026-10-23', theme_doc('2026-10-26', rolling))
    assert future['themeStatus'] is None and 'no future data' in future['themeReason'] and future['themeExit'] is None
    assert SN.theme_handshake('A', None, '2026-10-26', None)['themeStatus'] is None
    assert SN.theme_handshake('Q', 'No Such', '2026-10-26', theme_doc('2026-10-26', rolling))['themeReason'].startswith('no theme record')
    fade = SN.theme_handshake('B', None, '2026-10-26', theme_doc('2026-10-26', theme('Fade', ['B'], tag='FADE_PRONE', exit_mode='FAST', ft=0.25)))
    assert fade['themeExit'] == 'FAST' and '25%' in fade['themeExitWhy']
    run = SN.theme_handshake('C', None, '2026-10-26', theme_doc('2026-10-26', theme('Run', ['C'], tag='TRENDING', exit_mode='LET_RUN', ft=0.7)))
    assert run['themeExit'] == 'LET_RUN' and 'do not cap at T1' in run['themeExitWhy']
    steady = SN.theme_handshake('C', None, '2026-10-26', theme_doc('2026-10-26', theme('Run', ['C'], tag='TRENDING', exit_mode='NORMAL')))
    assert steady['themeStatus'] == 'TRENDING' and steady['themeExit'] is None            # TRENDING alone is not LET_RUN
    assert SN.theme_handshake('C', 'Run', '2026-10-26', theme_doc('2026-10-26', theme('Run', [], tag='TRENDING')))['themeStatus'] == 'TRENDING'   # falls back to the name


def test_scan_theme_penalty_boost_chip_and_exit_plans():
    p, _ = T.leader_panel()
    doc = theme_doc(SESSION, theme('Roll', ['L07'], pressure='ROLLING_OVER', exit_mode='FAST'), theme('Quiet', ['L09'], surge=True),
                    theme('Run', ['L10'], tag='TRENDING', exit_mode='LET_RUN', ft=0.7))
    out = scan(p, theme_doc=doc)
    by = {c['s']: c for c in out['candidates']}
    # L07 (ROLLING_OVER) sinks to the last tier though it led on ER60; L09 (SILENT_SURGE) gets +0.05 on a 1.0 impulse and moves ahead of L10
    assert [c['s'] for c in out['candidates']] == ['L09', 'L10', 'L07']
    assert by['L07']['themeStatus'] == 'ROLLING_OVER' and 'theme rolling over' in by['L07']['rankDemotions']
    fast = by['L07']['exitPlan']
    assert fast['mode'] == 'FAST' and fast['t1']['at'] == '+1R' and fast['t1']['level'] == by['L07']['plan']['optionalExit']['oneR'] and fast['timeStopDay'] == 3 and fast['exitWhy']
    assert by['L09']['chips'] == ['Theme being bought quietly'] and by['L09']['themeBoost'] == SN.THEME_BOOST and 'exitPlan' not in by['L09']
    assert by['L10']['exitPlan']['mode'] == 'LET_RUN' and by['L10']['exitPlan']['t1'] is None
    assert by['L07']['plan']['timeStop'] == scan(p, display=False)['candidates'][0]['plan']['timeStop']      # the LP plan itself is untouched


def test_theme_boost_is_small_and_only_reorders_near_ties():
    near = [row('PLAIN', 0.50), row('QUIET', 0.46, themeStatus='SILENT_SURGE')]
    assert [r['s'] for r in sorted(near, key=SN.rank_key)] == ['QUIET', 'PLAIN']             # 0.46 + 0.05 = 0.51 beats 0.50
    far = [row('PLAIN', 0.60), row('QUIET', 0.46, themeStatus='PRE_ROTATION')]
    assert [r['s'] for r in sorted(far, key=SN.rank_key)] == ['PLAIN', 'QUIET']              # a clear impulse gap is not overturned
    assert SN.THEME_BOOST <= 0.05


# ------------------------------------------------------------------ item 3: edge fields (display only)
def test_confluence_and_rs_quality_fields_on_snipes():
    p, _ = T.leader_panel()
    rs = dict(meta=dict(session=SESSION), stocks=dict(L07=dict(state='SPENT', rsFp=0.2), L10=dict(state=None, rsFp=None)))
    out = scan(p, rs_doc=rs)
    by = {c['s']: c for c in out['candidates']}
    m = JL.Market.from_panel(p); direct = JL.confluence(m, 'L07', len(p.dates) - 1)
    assert by['L07']['confluence'] == dict(count=direct['count'], present=direct['present'], text=direct['text']) and set(by['L07']['confluence']) == {'count', 'present', 'text'}
    assert by['L07']['rsQuality'] == {'class': 'SPENT', 'rsFp': 0.2} and by['L07']['rsQualityReason'] is None
    assert by['L10']['rsQuality'] == {'class': None, 'rsFp': None}
    assert by['L09']['rsQuality'] is None and 'not in rs_quality.json' in by['L09']['rsQualityReason']
    wrong = scan(p, rs_doc=dict(meta=dict(session='2026-10-22'), stocks=rs['stocks']))
    assert all(c['rsQuality'] is None and '2026-10-22' in c['rsQualityReason'] for c in wrong['candidates'])


def test_rs_quality_field_guards():
    assert SN.rs_quality_field(None, 'X', SESSION)[0] is None
    assert SN.rs_quality_field(dict(meta=dict(session=SESSION), stocks={'X': dict(state='BORROWED', rsFp=0.1)}), 'X', SESSION) == ({'class': 'BORROWED', 'rsFp': 0.1}, None)


def test_confluence_field_never_raises():
    class Boom:
        def index(self, s): raise RuntimeError('boom')
    f = SN.confluence_field(Boom(), 'X', 5)
    assert f['count'] is None and f['present'] == [] and 'not computed' in f['text']


# ------------------------------------------------------------------ item 2: catalyst window in event_guard
def _filings(sym, day, timing):
    return [dict(s=sym, filing_day=date.fromisoformat(day), timing=timing)]


def test_just_reported_ep_archetypes_get_the_catalyst_window_chip():
    cal = EG.TradingCalendar(EG.DEFAULT_ROOT)
    for arch in ('EP', 'dEP', 'EP_SPRING'):
        r = EG.classify('CYIENT', '2026-10-26', [], _filings('CYIENT', '2026-10-22', 'After'), cal, 'feed', (arch,))
        assert r['eventStatus'] == 'JUST_REPORTED' and r['catalystWindow'] is True and r['chip'] == '✓ Post-results catalyst window'
        assert 'no fresh entry' not in r['chip'] and r['chipDetail'].startswith('Reported 22-Oct') and 'no fresh entry' not in r['chipDetail']
    other = EG.classify('CYIENT', '2026-10-26', [], _filings('CYIENT', '2026-10-22', 'After'), cal, 'feed', ('UR_PULLBACK',))
    assert other['catalystWindow'] is False and 'no fresh entry' in other['chip']
    plain = EG.classify('CYIENT', '2026-10-26', [], _filings('CYIENT', '2026-10-22', 'After'), cal, 'feed')
    assert plain['catalystWindow'] is False and 'no fresh entry' in plain['chip']


def test_unknown_timing_just_reported_is_also_a_window_for_ep_archetypes():
    cal = EG.TradingCalendar(EG.DEFAULT_ROOT)
    r = EG.classify('X', '2026-10-26', [], _filings('X', '2026-10-26', 'Unknown'), cal, 'feed', ('EP',))
    assert r['eventStatus'] == 'JUST_REPORTED' and r['catalystWindow'] is True and r['chip'].startswith('✓')


def test_results_ahead_keeps_its_warning_for_every_archetype():
    cal = EG.TradingCalendar(EG.DEFAULT_ROOT)
    ahead = [dict(s='SKYGOLD', date=date(2026, 10, 27), purpose='Financial Results', intimated='2026-10-22')]
    for archs in ((), ('EP',), ('dEP',), ('EP_SPRING',), ('UR_PULLBACK',)):
        r = EG.classify('SKYGOLD', '2026-10-26', ahead, [], cal, 'feed', archs)
        assert r['eventStatus'] == 'RESULTS_AHEAD' and r['catalystWindow'] is False and "don't enter before" in r['chip']


def test_clear_rows_carry_catalyst_window_false():
    r = EG.classify('X', '2026-10-26', [], [], EG.TradingCalendar(EG.DEFAULT_ROOT), 'feed', ('dEP',))
    assert r['eventStatus'] == 'CLEAR' and r['catalystWindow'] is False and r['chipDetail'] is None


def test_report_passes_the_archetype_names_through(tmp_path):
    import test_event_guard_w2 as W2
    paths = W2.make_tree(tmp_path, snipes=['CYIENT', 'SAMBHV'], archetypes=['CYIENT'], filings=[W2.filing('CYIENT', '2026-10-22', 'After')])
    W2._write(paths['archetypes_path'], {'session': '2026-10-26', 'candidates': [dict(s='CYIENT', archetype='dEP'), dict(s='CYIENT', archetype='UR_PULLBACK')]})
    rep = EG.build_report('2026-10-26', setups_path=paths['setups_path'], archetypes_path=paths['archetypes_path'], in_play_path=paths['in_play_path'],
                          filings_paths=paths['filings_paths'], root=EG.DEFAULT_ROOT, calendar=EG.TradingCalendar(EG.DEFAULT_ROOT))
    rows = {r['s']: r for r in rep['candidates']}
    assert rows['CYIENT']['catalystWindow'] is True and rows['CYIENT']['chip'] == '✓ Post-results catalyst window'
    assert rows['SAMBHV']['catalystWindow'] is False and rows['SAMBHV']['eventStatus'] == 'CLEAR'


# ------------------------------------------------------------------ archetypes: edge fields, theme exit, rank boosts
def _ur():
    r, kr = TA.ur_prepare()
    b = r.make()
    c = AR.ur_candidates(b, kr - 1, TA.CTX)
    assert c is not None
    return b, kr - 1, c


def test_archetype_edge_fields_and_session_guards():
    _, _, c = _ur()
    c['s'] = 'L07'
    p, _fr = T.leader_panel()
    market = JL.Market.from_panel(p)
    cs = [dict(c, s='L07'), dict(c, s='NOPE', exitPlan=copy.deepcopy(c['exitPlan']))]
    rs = dict(meta=dict(session=SESSION), stocks=dict(L07=dict(state='FRESH_EARNED', rsFp=0.9)))
    AR.add_edge_fields(cs, session=SESSION, market=market, rsq_doc=rs, theme_doc=theme_doc(SESSION, theme('Q', ['L07'], surge=True)))
    a, b = cs
    direct = JL.confluence(market, 'L07', len(market.dates) - 1)
    assert a['confluence'] == dict(count=direct['count'], present=direct['present'], text=direct['text'])
    assert a['rsQuality'] == {'class': 'FRESH_EARNED', 'rsFp': 0.9} and a['chips'] == ['Theme being bought quietly'] and a['themeStatus'] == 'SILENT_SURGE'
    assert b['confluence']['count'] is None and 'no price panel' in b['confluence']['text'] and b['rsQuality'] is None and b['themeStatus'] is None
    cs2 = [dict(c, s='L07')]
    AR.add_edge_fields(cs2, session=SESSION, market=market, rsq_doc=dict(meta=dict(session='2026-10-22'), stocks=rs['stocks']), theme_doc=theme_doc('2026-10-26', theme('Q', ['L07'], surge=True)))
    assert cs2[0]['rsQuality'] is None and '2026-10-22' in cs2[0]['rsQualityReason'] and cs2[0]['themeStatus'] is None and 'no future data' in cs2[0]['themeReason']


def test_archetype_theme_exit_fast_pulls_t1_to_1r_and_let_run_trails():
    _, _, c = _ur()
    plan = copy.deepcopy(c['exitPlan']); mode = plan['mode']
    expanding = dict(c, exitPlan=dict(plan, mode='EXPANDING', rule='T1: 1/3 at +2R; then trail under the 21-day EMA on closes',
                                      tranches=[dict(n=1, size='1/3', at='+2R', level=120.0, then='keep the rest'), dict(n=2, size='2/3', at='trail', level=110.0, then='x')]), R=5.0, s='A')
    AR.add_edge_fields([expanding], session=SESSION, market=None, rsq_doc=None, theme_doc=theme_doc(SESSION, theme('Roll', ['A'], pressure='ROLLING_OVER', exit_mode='FAST')))
    ep = expanding['exitPlan']
    assert ep['themeMode'] == 'FAST' and ep['tranches'][0]['at'] == '+1R' and ep['tranches'][0]['level'] == 115.0 and ep['timeStop']['day'] == 3 and ep['exitWhy'] and ep['mode'] == 'EXPANDING'
    chop = dict(c, s='A', exitPlan=copy.deepcopy(plan))
    AR.add_edge_fields([chop], session=SESSION, market=None, rsq_doc=None, theme_doc=theme_doc(SESSION, theme('F', ['A'], tag='FADE_PRONE', exit_mode='FAST')))
    assert chop['exitPlan']['themeMode'] == 'FAST' and chop['exitPlan']['mode'] == mode and chop['exitPlan']['tranches'][0]['level'] == plan['tranches'][0]['level']
    run = dict(c, s='A', exitPlan=copy.deepcopy(plan))
    AR.add_edge_fields([run], session=SESSION, market=None, rsq_doc=None, theme_doc=theme_doc(SESSION, theme('R', ['A'], tag='TRENDING', exit_mode='LET_RUN')))
    assert run['exitPlan']['themeMode'] == 'LET_RUN' and 'do not cap at T1' in run['exitPlan']['rule'] and run['exitPlan']['baseRule'] == plan['rule']
    dead = dict(c, s='A', status='EXPIRED', exitPlan=copy.deepcopy(plan))
    AR.add_edge_fields([dead], session=SESSION, market=None, rsq_doc=None, theme_doc=theme_doc(SESSION, theme('F', ['A'], tag='FADE_PRONE', exit_mode='FAST')))
    assert 'themeMode' not in dead['exitPlan']                                              # a closed setup keeps nothing to exit


def test_archetype_rank_boost_is_small_and_penalty_sinks():
    mk = lambda s, th='NEUTRAL', n=None, a='UR_PULLBACK': dict(s=s, themeStatus=th, confluence=dict(count=n), archetype=a)
    rows = [mk('PLAIN'), mk('STACK', n=3), mk('QUIET', 'SILENT_SURGE'), mk('BOTH', 'PRE_ROTATION', 4), mk('ROLL', 'ROLLING_OVER', 5), mk('FADE', 'FADE_PRONE'), mk('FADEBRK', 'FADE_PRONE', a='TIGHT_PIVOT')]
    key = lambda c: (*AR._boost_rank(c), c['s'])
    assert [c['s'] for c in sorted(rows, key=key)] == ['BOTH', 'QUIET', 'STACK', 'FADE', 'PLAIN', 'ROLL', 'FADEBRK']   # FADE_PRONE on a pullback is unpenalised (symbol order with PLAIN); ROLLING_OVER and a FADE_PRONE breakout archetype sink, ROLL's 5-floor stack ordering it first
    assert AR.CONFLUENCE_BOOST_MIN == 3


# ------------------------------------------------------------------ item 5: Gate 2 wording and the features VDU verdict
def test_gate_two_wording_and_features_vdu_do_not_contradict():
    b, i, c = _ur()
    ctx = dict(TA.CTX, features={'TST': dict(pullbackVdu=0.81, vduOk=False, pullbackRedDays=3)})
    c = AR.ur_candidates(b, i, ctx)
    g = c['gateNotes']
    assert g['dip']['rule'] == 'had at least one quiet day in the dip' == AR.DIP_RULE
    assert g['dip']['quietDay'] is True and g['dip']['text'].startswith('had at least one quiet day in the dip: yes')
    assert g['overallSelling'] == dict(available=True, ratio=0.81, dried=False, redDays=3, text='overall selling on red days: 81% of normal: not dried up')
    assert g['text'] == f"{g['dip']['text']}; overall selling on red days: 81% of normal: not dried up"      # both verdicts in one line, each naming its own measure
    ok = AR.ur_candidates(b, i, dict(TA.CTX, features={'TST': dict(pullbackVdu=0.5, vduOk=True, pullbackRedDays=2)}))['gateNotes']['overallSelling']
    assert ok['text'] == 'overall selling on red days: 50% of normal: dried up'
    none = AR.ur_candidates(b, i, dict(TA.CTX, features={'TST': dict(pullbackVdu=None, vduOk=None, pullbackRedDays=0)}))['gateNotes']['overallSelling']
    assert none['dried'] is None and 'no red day' in none['text']
    gone = AR.ur_candidates(b, i, dict(TA.CTX, features=None, featuresNote='features.json is for 2026-10-22, not 2026-10-23'))['gateNotes']['overallSelling']
    assert gone['available'] is False and '2026-10-22' in gone['text']
    assert AR.ur_candidates(b, i, TA.CTX)['gateNotes']['overallSelling']['available'] is False     # no features supplied at all


def test_gate_two_reports_no_quiet_day_when_every_dip_day_is_busy():
    r, kr = TA.ur_prepare()
    for j in range(116, 119): r.v[j] = 3_000_000.0
    c = AR.ur_candidates(r.make(), kr - 1, TA.CTX)
    d = c['gateNotes']['dip']
    assert d['quietDay'] is False and d['text'].startswith('had at least one quiet day in the dip: no') and d['quietestRvol'] > AR.UR_VDU_RVOL


# ------------------------------------------------------------------ catalyst-window severity
def test_catalyst_window_rows_are_info_not_warnings():
    cal = EG.TradingCalendar(EG.DEFAULT_ROOT)
    win = EG.classify('CYIENT', '2026-10-26', [], _filings('CYIENT', '2026-10-22', 'After'), cal, 'feed', ('dEP',))
    assert win['catalystWindow'] is True and win['severity'] == 'INFO'
    plain = EG.classify('CYIENT', '2026-10-26', [], _filings('CYIENT', '2026-10-22', 'After'), cal, 'feed', ('UR_PULLBACK',))
    assert plain['catalystWindow'] is False and plain['severity'] == 'MEDIUM'
    ahead = EG.classify('X', '2026-10-26', [dict(s='X', date=date(2026, 10, 27), purpose='Financial Results', intimated='2026-10-22')], [], cal, 'feed', ('EP',))
    assert ahead['severity'] == 'HIGH'                                        # RESULTS_AHEAD keeps its warning severity for EP archetypes too

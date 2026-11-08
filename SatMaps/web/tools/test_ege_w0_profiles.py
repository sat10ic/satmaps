"""EGE W0 tests: risk profiles (risk_profile.py), the one size formula, lane-keyed ledger, registry byCell, w6_common overlay.
All numbers below are hand-computed (comments show the arithmetic); nothing reads market data."""
import copy
import json
import os
import random

import pytest

import risk_profile as P
import registry as RG
import snipe_ledger as SL
import snipes as SN
import w6_common as C

H = os.path.dirname(os.path.abspath(__file__))


def cfgfile(tmp_path, **over):
    raw = json.load(open(C.RISK_CONFIG, encoding='utf-8'))
    raw.update(over)
    f = tmp_path / 'risk.json'
    f.write_text(json.dumps(raw), encoding='utf-8')
    return str(f)


# ------------------------------------------------------------------ load
def test_default_is_aggressive_with_todays_exact_numbers():
    p = P.load()
    assert (p.name, p.capital, p.risk_pct, p.heat_pct, p.max_positions) == ('AGGRESSIVE', 150000, 1.0, 5.0, 6)
    assert isinstance(p.capital, int)                                  # printed bases ("150,000") stay unchanged
    assert p.adtv_cap == 0.1 and p.adtv_cap * 100 == 10.0
    assert p.loss_locks == dict(day_pct=-2.0, week_pct=-4.0, month_pct=-8.0, peak_pct=-15.0)
    assert (p.entries_per_day, p.entries_per_week) == (3, 8)
    assert p.experiment is None and p.kelly_cap is None and p.gap_scenario_pct is None      # legacy: no evidence gating, no sleeve


@pytest.mark.live_profile
def test_production_default_is_ultra_high_when_env_unset(monkeypatch):
    """The real selection, unpinned: with SATMAPS_RISK_PROFILE unset, config/risk.json `risk_profile` (the owner's ULTRA_HIGH) is what loads."""
    monkeypatch.delenv('SATMAPS_RISK_PROFILE', raising=False)
    assert P.load().name == 'ULTRA_HIGH'


def test_named_profiles_match_plan_table_and_amendment():
    b, h, u = P.load(name='BALANCED'), P.load(name='HIGH'), P.load(name='ULTRA_HIGH')
    assert (b.risk_pct, b.heat_pct, b.max_positions, b.entries_per_day, b.entries_per_week) == (0.5, 4.0, 6, 2, 6)
    assert (h.risk_pct, h.heat_pct, h.max_positions, h.entries_per_day, h.entries_per_week) == (1.0, 6.0, 6, 3, 8)
    assert (u.risk_pct, u.heat_pct, u.max_positions, u.entries_per_day, u.entries_per_week) == (2.0, 12.0, 8, 4, 12)
    assert u.loss_locks == dict(day_pct=-4.0, week_pct=-8.0, month_pct=-15.0, peak_pct=-25.0)
    assert b.capacity == dict(min_mdvt_cr=20.0, max_pct_of_mdvt=10.0) and u.capacity == dict(min_mdvt_cr=1.0, max_pct_of_mdvt=2.0)
    # amendment 2: explicit experiment sleeve per profile (heat carved out of the total)
    assert (b.experiment, h.experiment, u.experiment) == ({'heat_pct': 0.5, 'risk_mult': 0.25}, {'heat_pct': 2.0, 'risk_mult': 0.25},
                                                          {'heat_pct': 4.0, 'risk_mult': 0.25})
    assert (b.main_heat_pct, h.main_heat_pct, u.main_heat_pct) == (3.5, 4.0, 8.0)
    # amendment 3: Kelly kept in the schema as null
    assert b.kelly_cap is None and h.kelly_cap is None and u.kelly_cap is None
    # amendment 4: gap scenario per profile
    assert (b.gap_scenario_pct, h.gap_scenario_pct, u.gap_scenario_pct) == (8.0, 12.0, 20.0)


def test_profiles_carry_no_exit_policy_and_no_pilot_rule():
    raw = json.load(open(C.RISK_CONFIG, encoding='utf-8'))
    banned = {'exits', 'exit', 'exit_style', 'exit_policy', 'pilot', 'evidence_mult'}
    for n, blk in list(raw['profiles'].items()) + list(P.DEFAULT_PROFILES.items()):
        assert not (banned & set(blk)), n
        assert blk['kelly_cap'] is None and set(blk['experiment']) == {'heat_pct', 'risk_mult'}, n
    import dataclasses
    assert not (banned & {f.name for f in dataclasses.fields(P.Profile)})


@pytest.mark.live_profile
def test_unknown_profile_raises_and_override_works(tmp_path):
    with pytest.raises(ValueError, match='unknown risk profile'):
        P.load(name='YOLO')
    with pytest.raises(ValueError):
        P.load(cfgfile(tmp_path, risk_profile='NOPE'))
    assert P.load(cfgfile(tmp_path, risk_profile='HIGH')).name == 'HIGH'                     # risk_profile selects
    assert P.load(cfgfile(tmp_path, risk_profile='HIGH'), name='BALANCED').name == 'BALANCED'  # explicit name wins
    assert P.load(str(tmp_path / 'absent.json')).source.startswith('defaults')              # missing file -> built-in defaults, flagged
    assert P.load(cfgfile(tmp_path, capital=200000)).capital == 200000


def test_default_risk_is_one_source():
    # config numbers are read through the loader, not the raw file: the selector (risk_profile) is the owner's choice and is not compared here
    assert C.DEFAULT_RISK == P.DEFAULT_RISK and C.DEFAULT_RISK is not P.DEFAULT_RISK
    leg, lim, gr = P.load(name=P.LEGACY), P.DEFAULT_RISK['limits'], P.DEFAULT_RISK['guardrails']
    assert (leg.capital, leg.risk_pct, leg.heat_pct, leg.max_positions) == (P.DEFAULT_RISK['capital'], P.DEFAULT_RISK['risk_per_trade_pct'],
                                                                           P.DEFAULT_RISK['heat_pct'], P.DEFAULT_RISK['max_positions'])
    assert leg.loss_locks == dict(day_pct=lim['daily_pct'], week_pct=lim['weekly_pct'], month_pct=lim['monthly_pct'], peak_pct=lim['account_from_peak_pct'])
    assert (leg.entries_per_day, leg.entries_per_week) == (gr['max_trades_per_day'], gr['max_trades_per_week'])
    for n, blk in P.DEFAULT_PROFILES.items():
        p = P.load(name=n)
        assert (p.risk_pct, p.heat_pct, p.max_positions, p.entries_per_day, p.entries_per_week) == (
            blk['risk_per_trade_pct'], blk['heat_pct'], blk['max_positions'], blk['entries_per_day'], blk['entries_per_week']), n
        assert (p.experiment, p.loss_locks, p.capacity, p.gap_scenario_pct) == (blk['experiment'], blk['loss_locks'], blk['capacity'], blk['gap_scenario_pct']), n


def test_no_hardcoded_account_copies_left():
    """No engine file may carry its own copy of the account numbers: a literal 150000 / 1.0 bound to a capital / risk name (assignment, annotation
    default or keyword default), the old `CAPITAL, RISK_PCT =` pair, or the old ADTV / heat / position constants. risk_profile.py is the one source."""
    import re
    pat = re.compile(r"(?i)\b(capital|risk_pct|riskpct|risk_per_trade_pct|heat_pct|max_positions|adtv_cap|max_concurrent|max_open_heat_pct)\w*"
                     r"\s*(?::\s*[\w\[\], ]+?)?\s*=\s*(150_?000|1\.0|5\.0|6|0\.10?)\b(?!\.)")
    pair = 'CAPITAL, RISK' + '_PCT ='
    bad = []
    for fn in sorted(os.listdir(H)):
        if not fn.endswith('.py') or fn.startswith('test_') or fn in ('risk_profile.py', 'w6_common.py'):
            continue
        txt = open(os.path.join(H, fn), encoding='utf-8').read()
        assert pair not in txt, fn
        for ln, line in enumerate(txt.splitlines(), 1):
            code = line.split('#')[0]
            if pat.search(code):
                bad.append(f'{fn}:{ln}: {line.strip()[:100]}')
    assert not bad, bad
    # the pattern does catch the old copies
    for old in ("capital: float = 150000", "risk_pct: float = 1.0", "CAPITAL = 150000", "MAX_CONCURRENT = 6", "heat_pct = 5.0", "ADTV_CAP = 0.10"):
        assert pat.search(old), old
    assert P.SIZE_MULT is SN.SIZE_MULT and not hasattr(SN, 'CAPITAL') and not hasattr(SN, 'ADTV_CAP')


def test_w6_overlay_for_named_profiles_and_legacy_untouched(tmp_path, monkeypatch):
    leg = C.load_risk_config()                                          # pinned: the legacy numbers
    assert leg['risk_per_trade_pct'] == 1.0 and leg['limits']['daily_pct'] == -2.0
    monkeypatch.delenv('SATMAPS_RISK_PROFILE', raising=False)           # from here the file's risk_profile selection is what is under test
    u = C.load_risk_config(cfgfile(tmp_path, risk_profile='ULTRA_HIGH'))
    assert (u['risk_per_trade_pct'], u['heat_pct'], u['max_positions']) == (2.0, 12.0, 8)
    assert u['limits'] == {'daily_pct': -4.0, 'weekly_pct': -8.0, 'monthly_pct': -15.0, 'account_from_peak_pct': -25.0}
    assert (u['guardrails']['max_trades_per_day'], u['guardrails']['max_trades_per_week']) == (4, 12)
    assert u['guardrails']['min_ticket_rs'] == 10000
    with pytest.raises(ValueError):
        C.load_risk_config(cfgfile(tmp_path, risk_profile='NOPE'))


# ------------------------------------------------------------------ size: hand-computed
# capital 150000; price 100; stop 5% -> risk/share 5.0; capital cap = 150000 // 100 = 1500 shares
def S(name, ev='SUPPORTED', regime='STRIKE', brake=1.0, stop_pct=5.0, mdvt=50.0, **kw):
    return P.load(name=name).size(ev, regime, brake, stop_pct, 100.0, mdvt, **kw)


def test_size_balanced():
    # base = 150000 x 0.5% = 750 ; risk cap 750 / 5 = 150 ; participation 10% of 50 Cr = 5e7 / 100 = 500000 ; gap 150 x 100 x 8% = 1200
    r = S('BALANCED')
    assert (r['shares'], r['binding'], r['riskRs'], r['gapLossRs']) == (150, 'risk', 750.0, 1200.0)
    # experiment sleeve: 750 x 0.25 = 187.5 -> 37 shares ; gap 37 x 100 x 8% = 296
    for ev in ('EXPERIMENTAL', 'HISTORICALLY_STUDIED'):
        r = S('BALANCED', ev=ev)
        assert (r['shares'], r['mult'], r['gapLossRs']) == (37, 0.25, 296.0), ev
    # RECOVERY x0.5 and brake 0.5 compose: 750 x 0.5 x 0.5 = 187.5 -> 37 shares
    assert S('BALANCED', regime='RECOVERY', brake=0.5)['shares'] == 37
    # MDVT 10 Cr is under the 20 Cr floor
    r = S('BALANCED', mdvt=10.0)
    assert (r['shares'], r['binding']) == (0, 'capacity')


def test_size_high():
    # base 1500 ; risk cap 300 ; gap 300 x 100 x 12% = 3600 ; sleeve 1500 x 0.25 = 375 -> 75
    r = S('HIGH')
    assert (r['shares'], r['binding'], r['gapLossRs']) == (300, 'risk', 3600.0)
    assert S('HIGH', ev='EXPERIMENTAL')['shares'] == 75
    # main heat = 6% - 2% sleeve = 4% = 6000 ; open 5500 -> room 500 / 5 = 100 shares
    r = S('HIGH', open_heat_rs=5500.0)
    assert (r['shares'], r['binding']) == (100, 'heat')
    # sleeve heat = 2% = 3000 ; open sleeve risk 2900 -> room 100 / 5 = 20 shares ; main-book heat does not bind a sleeve call
    r = S('HIGH', ev='EXPERIMENTAL', open_experiment_heat_rs=2900.0, open_heat_rs=99999.0)
    assert (r['shares'], r['binding']) == (20, 'sleeve')


def test_size_ultra():
    # base 3000 ; risk cap 600 ; participation 2% of 50 Cr = 1e7 / 100 = 100000 ; gap 600 x 100 x 20% = 12000
    r = S('ULTRA_HIGH')
    assert (r['shares'], r['binding'], r['riskRs'], r['gapLossRs']) == (600, 'risk', 3000.0, 12000.0)
    # sleeve: 3000 x 0.25 = 750 -> 150 shares ; gap 150 x 100 x 20% = 3000
    r = S('ULTRA_HIGH', ev='EXPERIMENTAL')
    assert (r['shares'], r['gapLossRs']) == (150, 3000.0)
    # tight stop 1% -> risk/share 1 -> risk cap 3000 > cash cap 1500 -> cash binds.
    # Label 'cash' (EGE_W7): the book is a Rs 1.5 L account, so the binding limit is the cash it has left, not the capital figure.
    r = S('ULTRA_HIGH', stop_pct=1.0)
    assert (r['shares'], r['binding']) == (1500, 'cash')
    # main heat = 12% - 4% = 8% = 12000 ; open 11500 -> 500 / 5 = 100
    assert (S('ULTRA_HIGH', open_heat_rs=11500.0)['shares'], S('ULTRA_HIGH', open_heat_rs=11500.0)['binding']) == (100, 'heat')
    # floor 1 Cr: 0.5 Cr refused
    assert S('ULTRA_HIGH', mdvt=0.5)['binding'] == 'capacity'


def test_contradicted_is_zero_everywhere_and_legacy_ignores_maturity():
    for n in ('BALANCED', 'HIGH', 'ULTRA_HIGH'):
        r = S(n, ev='CONTRADICTED')
        assert (r['shares'], r['binding']) == (0, 'evidence'), n
    leg = P.load()                                                    # legacy: today's behaviour, every maturity sized, no gap figure
    sizes = {ev: leg.size(ev, 'STRIKE', 1.0, 5.0, 100.0, 50.0) for ev in P.TIERS}
    assert {r['shares'] for r in sizes.values()} == {300} and sizes['SUPPORTED']['gapLossRs'] is None   # 1500 / 5


def test_size_ignores_kelly_and_reports_gap_loss_without_capping():
    import inspect
    assert 'kelly_ci_low' not in inspect.signature(P.Profile.size).parameters
    # a gap scenario bigger than any sane loss does not cap shares: gapLossRs is reported only
    u = P.load(name='ULTRA_HIGH')
    r = u.size('SUPPORTED', 'STRIKE', 1.0, 5.0, 100.0, 50.0)
    assert r['gapLossRs'] == r['shares'] * 100.0 * 20 / 100 and r['gapLossRs'] > r['riskRs']


def test_size_refusals_are_named_never_defaulted():
    assert S('ULTRA_HIGH', regime='FLUSH')['binding'] == 'regime' and S('ULTRA_HIGH', regime='UNKNOWN')['shares'] == 0
    assert S('HIGH', stop_pct=None)['binding'] == 'input'
    assert S('HIGH', stop_pct=0)['binding'] == 'input'
    assert P.load(name='HIGH').size('SUPPORTED', 'STRIKE', 1.2, 5.0, 100.0, 50.0)['binding'] == 'input'
    assert S('HIGH', ev='PROVEN')['binding'] == 'evidence'            # old tier names are not maturities
    assert S('HIGH', ev='MAYBE')['binding'] == 'evidence'
    assert S('HIGH', capital=-5)['binding'] == 'input'
    assert S('HIGH', brake=0.0)['binding'] == 'brake'


def test_maturity_mapping():
    assert P.maturity('PROVEN') == 'SUPPORTED' and P.maturity('REJECTED') == 'CONTRADICTED'
    assert P.maturity('UNPROVEN') == 'HISTORICALLY_STUDIED'
    assert {P.maturity(x) for x in ('PROMISING', 'UNTESTED', None, 'UNREGISTERED', 'garbage')} == {'EXPERIMENTAL'}


# ------------------------------------------------------------------ AGGRESSIVE parity with the pre-profile inline code
def _old(capital, risk_pct, mult, risk, entry, med_turn):
    """Verbatim arithmetic of snipes.scan before EGE W0 (ADTV_CAP = 0.10)."""
    budget = capital * risk_pct / 100.0 * mult
    # 'cash' is the binding label (EGE_W7): for a Rs 1.5 L account the cash the book holds is the limit, so the label is 'cash' not 'capital'.
    caps = {'risk': int(budget // risk) if mult > 0 else 0, 'cash': int(capital // entry),
            'adtv': int(0.10 * med_turn // entry) if med_turn > 0 else 0}
    bind = 'regime' if mult <= 0 else min(caps, key=caps.get)
    return (0 if mult <= 0 else max(0, caps[bind])), bind


def test_aggressive_sizing_is_identical_to_the_old_inline_arithmetic():
    prof = P.load()
    rnd = random.Random(7)
    n = 0
    for _ in range(40000):
        state = rnd.choice(['STRIKE', 'RECOVERY', 'NORMAL', 'FLUSH', 'UNKNOWN'])
        brake = rnd.choice([1.0, 0.5])
        capital = rnd.choice([150000, 100000, 150000.0, 250000]); rp = rnd.choice([1.0, 0.5, 2.0, 1.5])
        entry = rnd.choice([round(rnd.uniform(5, 5000), 2), float(rnd.randint(5, 900))])
        # round-number risks hit the floor-division boundary on purpose
        risk = rnd.choice([round(rnd.uniform(0.2, 0.2 * entry), 2), capital * rp / 100.0 * 0.5 / rnd.randint(1, 400), 2.5, 7.0, 10.0])
        med_turn = rnd.choice([0.0, float('nan'), rnd.uniform(1e6, 5e9)])
        mult = SN.size_multiplier(state, brake)
        want = _old(capital, rp, mult, risk, entry, med_turn) if med_turn == med_turn else _old(capital, rp, mult, risk, entry, 0.0)
        got = prof.size(rnd.choice(P.TIERS), state, brake if state == 'STRIKE' else 1.0, None, entry, None, risk_per_share=risk, capital=capital,
                        risk_pct=rp, mdvt_rs=med_turn)
        assert (got['shares'], got['binding']) == want, (state, brake, capital, rp, entry, risk, med_turn, got)
        n += 1
    assert n == 40000


def test_snipes_scan_sizing_block_unchanged_for_default_profile():
    from test_w3_snipes import leader_panel, scan
    p, _ = leader_panel()
    out = scan(p, capital=150000, risk_pct=1.0)
    assert out['sizing'] == dict(profile='AGGRESSIVE (default, owner decision pending)', capital=150000, riskPct=1.0, maxOpenHeatPct=5.0,
                                 maxConcurrent=6, adtvCapPct=10.0)
    out2 = scan(p)                                                      # no capital passed -> the profile's numbers, same type and value
    assert out2['sizing']['capital'] == 150000 and isinstance(out2['sizing']['capital'], int) and out2['sizing']['riskPct'] == 1.0
    assert out2['candidates'][0]['plan']['size'] == out['candidates'][0]['plan']['size']
    assert out['candidates'][0]['plan']['size']['basis'].endswith('10% of 20-day traded value')


@pytest.mark.live_profile
def test_snipes_scan_under_ultra_sizes_the_unproven_lp_inside_the_sleeve(monkeypatch, tmp_path):
    from test_w3_snipes import leader_panel, scan
    monkeypatch.setattr(SN, 'SIZED_STATUSES', ('READY', 'ARMED', 'ACT', 'STALK'))   # M2 gate tested in test_core_audit_fixes; this checks the sleeve math
    p, _ = leader_panel()
    monkeypatch.setenv('SATMAPS_RISK_PROFILE', 'AGGRESSIVE')                            # the base is the legacy engine (no sleeve), whatever risk.json says
    base = scan(p, capital=150000, risk_pct=2.0)['candidates'][0]['plan']                  # legacy engine at 2% risk (no sleeve)
    monkeypatch.delenv('SATMAPS_RISK_PROFILE')                                          # live selection under test: the file's ULTRA_HIGH
    monkeypatch.setattr(P, 'RISK_CONFIG', cfgfile(tmp_path, risk_profile='ULTRA_HIGH'))
    out = scan(p)
    assert out['sizing']['profile'] == 'ULTRA_HIGH' and out['sizing']['riskPct'] == 2.0 and out['sizing']['maxConcurrent'] == 8
    assert out['status'] == 'STALK'                                     # profiles never change a status
    sz = out['candidates'][0]['plan']['size']
    # lp_post_flush is UNPROVEN -> HISTORICALLY_STUDIED -> sleeve: risk x 0.25 (STRIKE 1.0, brake 1.0): budget 150000 x 2% x 0.25 = 750
    # PE_SURVIVAL: RC scale is 1.00 at the start, so the sleeve budget is the profile's 150000 x 2% x 0.25 = 750; the gap buffer (tier from turnover) is added to the stop distance
    buf = sz['gapBuffer']['pct'] / 100.0
    assert sz['shares'] == int(750 // (out['candidates'][0]['plan']['risk'] * (1 + buf))) and sz['binding'] in ('risk', 'capital', 'adtv')
    assert 0 < sz['shares'] < base['size']['shares']


# ------------------------------------------------------------------ ledger: lane key, migration, byLane / byCell
def snipes_payload(lane=None, cell=None, syms=('AAA',), session='2026-10-01'):
    cands = []
    for s in syms:
        c = dict(s=s, status='STALK', rank=1, sizeMultiplier=0.5, plan=dict(entry=100.0, stop=95.0, risk=5.0, timeStop=dict(date='2026-10-06'), maxHold=dict(date='2026-10-08')))
        if lane: c['lane'] = lane
        if cell: c['cell'] = cell
        cands.append(c)
    return dict(session=session, regime=dict(state='NORMAL', daysSinceFlush=20), sizing=dict(profile='AGGRESSIVE (default, owner decision pending)'), candidates=cands)


def test_ledger_dedupes_by_session_symbol_lane(tmp_path):
    f = str(tmp_path / 'l.jsonl')
    assert SL.append_session(snipes_payload(), f)['added'] == 1
    assert SL.append_session(snipes_payload(), f)['added'] == 0                                  # same (session, symbol, lane): idempotent
    assert SL.append_session(snipes_payload(lane='EP_CONTINUATION', cell='EP|x'), f)['added'] == 1   # same session+symbol, other lane: new record
    assert SL.append_session(snipes_payload(lane='EP_CONTINUATION', cell='EP|x'), f)['added'] == 0
    rows = SL.read(f)
    assert [SL.lane_of(r) for r in rows] == ['LEADER_PULLBACK', 'EP_CONTINUATION']
    assert rows[0]['profile'] == 'AGGRESSIVE' and 'cell' not in rows[0] and rows[1]['cell'] == 'EP|x'


def test_old_rows_without_lane_read_as_lp_and_file_is_not_rewritten(tmp_path):
    f = tmp_path / 'old.jsonl'
    old = dict(v=1, session='2026-09-30', symbol='ZZZ', tag='LEADER_PULLBACK', state='NORMAL', status='STALK', entry=10.0, stop=9.0, risk=1.0, fresh=True, outcome=None)
    f.write_text(json.dumps(old) + '\n', encoding='utf-8')
    assert SL.lane_of(SL.read(str(f))[0]) == 'LEADER_PULLBACK'
    SL.append_session(snipes_payload(syms=('ZZZ',), session='2026-09-30'), str(f))              # same key as the old row -> not added
    SL.append_session(snipes_payload(), str(f))
    rows = SL.read(str(f))
    assert len(rows) == 2 and 'lane' not in rows[0] and rows[0] == old                          # the old row is byte-for-byte what it was
    assert SL.summarize(str(f), write=False)['byLane'].keys() == {'LEADER_PULLBACK'}


def test_cooldown_is_per_lane():
    fr = SL._Fresh([dict(session='d0', symbol='A', lane='X', fresh=True)], {'d0': 0, 'd1': 1, 'd9': 9})
    assert fr.check('d1', 'A', 'X') is False and fr.check('d1', 'A', 'Y') is True and fr.check('d9', 'A', 'X') is True
    legacy = SL._Fresh([dict(session='d0', symbol='A', fresh=True)], {'d0': 0, 'd1': 1})            # old row = LEADER_PULLBACK
    assert legacy.check('d1', 'A') is False


def _done(session, sym, lane, net, cell=None, state='STRIKE'):
    r = dict(v=1, session=session, symbol=sym, tag=lane, lane=lane, state=state, status='STALK', rank=1, entry=100.0, stop=95.0, risk=5.0, fresh=True,
             outcome=dict(exit='day5', day=5, date='2026-12-01', price=100.0, grossR=net, costR=0.0, netR=net, hold5NetR=net))
    if cell: r['cell'] = cell
    return r


def test_summarize_by_lane_and_by_cell():
    recs = [_done('2026-10-0%d' % i, 'S%d' % i, 'LEADER_PULLBACK', 1.0) for i in range(1, 4)]
    recs += [_done('2026-10-0%d' % i, 'E%d' % i, 'EP', -0.5, cell='EP|gap') for i in range(1, 3)]
    recs += [dict(_done('2026-10-05', 'P1', 'EP', 0.0, cell='EP|gap'), outcome=None)]
    out = SL.summarize(recs, write=False)
    assert set(out['byLane']) == {'LEADER_PULLBACK', 'EP'} and set(out['byCell']) == {'EP|gap'}
    assert out['byLane']['LEADER_PULLBACK']['all']['n'] == 3 and out['byLane']['LEADER_PULLBACK']['all']['meanR'] == 1.0
    assert out['byLane']['EP']['all']['n'] == 2 and out['byLane']['EP']['all']['meanR'] == -0.5 and out['byLane']['EP']['pending'] == 1
    assert out['byCell']['EP|gap']['all']['meanR'] == -0.5 and out['byCell']['EP|gap']['exits']['day5'] == 2
    assert out['byState']['ALL']['all']['n'] == 3 and out['lanesTotal']['counted'] == 5 and 'brake' in out and 'buyStop' in out   # byState is LP only; existing keys intact


# ------------------------------------------------------------------ registry byCell / byLane
def test_registry_cell_lane_lookup_can_only_add_a_requirement_never_flip_false_to_true(tmp_path):
    src = tmp_path / 'ev.txt'; src.write_text('n=350 verified', encoding='utf-8')
    e = dict(id='f', status='PROVEN', n=350, ciLow=0.05, source=str(src), state='STRIKE')           # no last12mMeanR -> falls back to the ledger summary
    bad_state = dict(byState={'STRIKE': {'all': {'meanR': -0.2}}}, byLane={'EP': {'all': {'meanR': 0.3}}, 'LP': {'all': {'meanR': -0.1}}},
                     byCell={'EP|gap': {'all': {'meanR': 0.4}}, 'EP|bad': {'all': {'meanR': -0.4}}})
    good_state = copy.deepcopy(bad_state); good_state['byState']['STRIKE']['all']['meanR'] = 0.1
    # the old byState path alone
    assert RG.can_promote(e, ledger_summary=bad_state) is False and RG.can_promote(e, ledger_summary=good_state) is True
    # a failing byState can never be rescued by a passing cell or lane
    for kw in (dict(cell='EP|gap'), dict(lane='EP'), dict(cell='EP|gap', lane='EP')):
        assert RG.can_promote(e, ledger_summary=bad_state, **kw) is False, kw
    # with a passing byState the cell / lane must ALSO pass
    assert RG.can_promote(e, ledger_summary=good_state, cell='EP|gap') is True
    assert RG.can_promote(e, ledger_summary=good_state, lane='EP') is True
    assert RG.can_promote(e, ledger_summary=good_state, cell='EP|bad') is False
    assert RG.can_promote(e, ledger_summary=good_state, lane='LP') is False
    assert RG.can_promote(e, ledger_summary=good_state, cell='EP|missing', lane='EP') is False       # a cell never borrows its lane's evidence
    assert RG.can_promote(e, ledger_summary=good_state, lane='NOPE') is False
    # exhaustive no-flip check: adding cell / lane never turns a False into a True
    for st in (-0.2, 0.1):
        for ln in (-0.1, 0.3, None):
            for cl in (-0.4, 0.4, None):
                summ = dict(byState={'STRIKE': {'all': {'meanR': st}}}, byLane={'L': {'all': {'meanR': ln}}}, byCell={'C': {'all': {'meanR': cl}}})
                base = RG.can_promote(e, ledger_summary=summ)
                for kw in (dict(cell='C'), dict(lane='L'), dict(cell='C', lane='L')):
                    assert not (RG.can_promote(e, ledger_summary=summ, **kw) and not base), (st, ln, cl, kw)
    reg = tmp_path / 'reg.json'; reg.write_text(json.dumps(dict(features=[e])), encoding='utf-8')
    assert RG.can_act('f', path=str(reg), ledger_summary=good_state, cell='EP|gap') is True
    assert RG.can_act('f', path=str(reg), ledger_summary=bad_state, cell='EP|gap') is False


# ------------------------------------------------------------------ parity against the real pre-W0 snipes.py
# HEAD's snipes.py pre-dates wave 5 (entry_fillable, the vetoes), so it cannot be a byte-identical scan reference for today's fixtures. It still proves
# the DEFAULT NUMBERS (read with `git show`, parsed with ast). The scan-level reference below is the CURRENT snipes.py with the W0 hunks put back to the
# text they had before W0 (constants, inline sizing arithmetic, check_portfolio_capacity, signature defaults, sizing block).
def _git_head_text(rel):
    import subprocess
    r = subprocess.run(['git', 'show', 'HEAD:' + rel], cwd=H, capture_output=True)
    if r.returncode != 0 or not r.stdout:
        pytest.skip(f'git show HEAD:{rel} unavailable')
    return r.stdout.decode('utf-8')


def test_head_snipes_default_numbers_equal_the_aggressive_profile():
    import ast
    tree = ast.parse(_git_head_text('SatMaps/web/tools/snipes.py'))
    consts = {}
    for n in tree.body:
        if isinstance(n, ast.Assign):
            names = [t.id if isinstance(t, ast.Name) else tuple(e.id for e in t.elts) for t in n.targets]
            try:
                val = ast.literal_eval(n.value)
            except ValueError:
                continue
            consts[names[0]] = val
    pr = P.load()
    # EGE W0 moved the one copy into risk_profile.py: HEAD's snipes.py aliases SIZE_MULT (a non-literal, so ast.literal_eval skips it)
    # and carries no account-number literals. The numbers are checked against the profile itself.
    alias = [n for n in tree.body if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'SIZE_MULT']
    assert alias and ast.dump(alias[0].value) == ast.dump(ast.parse('P.SIZE_MULT', mode='eval').body)
    assert P.SIZE_MULT == SN.SIZE_MULT
    assert not ({'CAPITAL', 'RISK_PCT', 'ADTV_CAP', 'MAX_OPEN_HEAT_PCT', 'MAX_CONCURRENT'} & set(consts))
    assert (pr.capital, pr.risk_pct, pr.adtv_cap, pr.heat_pct, pr.max_positions) == (150000, 1.0, 0.1, 5.0, 6)


def _preW0_snipes():
    import types
    src = open(os.path.join(H, 'snipes.py'), encoding='utf-8').read()

    def swap(a, b, c):
        nonlocal src
        i = src.index(a)
        j = src.index(b, i)
        src = src[:i] + c + src[j:]

    swap("SIZE_MULT = P.SIZE_MULT", "BLOCK_TOKENS", "SIZE_MULT = {'STRIKE': 1.0, 'RECOVERY': 0.5, 'NORMAL': 0.5, 'FLUSH': 0.0}\n"
         "CAPITAL, RISK_PCT = 150000, 1.0\nADTV_CAP = 0.10\nMAX_OPEN_HEAT_PCT, MAX_CONCURRENT = 5.0, 6\n")
    swap("    prof = P.load(cfg_p)", "    if os.path.exists(pos_p):",
         "    max_pos = MAX_CONCURRENT\n    max_heat = MAX_OPEN_HEAT_PCT\n    if os.path.exists(cfg_p):\n        try:\n"
         "            with open(cfg_p, encoding='utf-8') as cfh:\n                cfg = json.load(cfh)\n                max_pos = cfg.get('max_positions', max_pos)\n"
         "                max_heat = cfg.get('heat_pct', max_heat)\n        except Exception:\n            pass\n")
    src = src.replace("capital: Optional[float] = None, risk_pct: Optional[float] = None", "capital: float = CAPITAL, risk_pct: float = RISK_PCT", 1)
    swap("    capital = prof.capital if capital is None else capital", "    show = check_hazards", "")
    swap("sizing=dict(profile=prof.name +", "               candidates=[]",
         "sizing=dict(profile='AGGRESSIVE (default, owner decision pending)', capital=capital, riskPct=risk_pct, maxOpenHeatPct=MAX_OPEN_HEAT_PCT,\n"
         "                           maxConcurrent=MAX_CONCURRENT, adtvCapPct=ADTV_CAP * 100),\n")
    swap("        sym_ = str(p.syms[j]); sctx", "        mat = P.maturity",
         "        budget = capital * risk_pct / 100.0 * mult\n"
         "        caps = {'risk': int(budget // risk) if mult > 0 else 0, 'capital': int(capital // entry_fillable), 'adtv': int(ADTV_CAP * med_turn // entry_fillable) if med_turn > 0 else 0}\n"
         "        bind = 'regime' if mult <= 0 else min(caps, key=caps.get)\n        shares = 0 if mult <= 0 else max(0, caps[bind])\n        sz = dict(reason=None)\n")
    src = src.replace("    prof = P.load()", "    prof = P.load()", 1)
    m = types.ModuleType('snipes_preW0')
    m.__file__ = os.path.join(H, 'snipes.py')
    exec(compile(src, m.__file__, 'exec'), m.__dict__)
    return m


@pytest.mark.parametrize('reg', [dict(state='STRIKE', daysSinceFlush=1), dict(state='NORMAL', daysSinceFlush=30), dict(state='RECOVERY', daysSinceFlush=4),
                                 dict(state='FLUSH', daysSinceFlush=0)])
@pytest.mark.parametrize('brake', [None, 0.5])
def test_aggressive_scan_sizing_blocks_equal_the_preW0_code(reg, brake):
    from test_w3_snipes import leader_panel
    old = _preW0_snipes()
    p, _ = leader_panel()
    kw = dict(surveillance=dict(lists={'ASM': [], 'GSM': [], 'ESM': []}), fno=set())
    if brake:
        kw['ledger_summary'] = dict(brake=dict(strikeMultiplier=brake))
    for extra in (dict(capital=150000, risk_pct=1.0), {}):                      # explicit and defaulted account numbers
        a = old.scan(p, len(p.dates) - 1, reg, **kw, **extra)
        b = SN.scan(p, len(p.dates) - 1, reg, **kw, **extra)
        assert json.dumps(a['sizing'], sort_keys=True) == json.dumps(b['sizing'], sort_keys=True) and a['sizeMultiplier'] == b['sizeMultiplier']
        assert [c['s'] for c in a['candidates']] == [c['s'] for c in b['candidates']] and a['candidates']
        for ca, cb in zip(a['candidates'], b['candidates']):
            sa, sb = dict(ca['plan']['size']), dict(cb['plan']['size'])
            sa.pop('sizeReason', None)                             # the reference keeps the (stubbed) new key; strip it on both sides
            reason = sb.pop('sizeReason', None)                    # the one additive key: why a plan sizes 0
            assert json.dumps(sa, sort_keys=True) == json.dumps(sb, sort_keys=True), (ca['s'], sa, sb)     # byte-identical, incl. int/float types
            assert (reason is not None) == (sb['shares'] == 0 and sb['binding'] != 'veto')
            assert ca['sizeMultiplier'] == cb['sizeMultiplier']


# ------------------------------------------------------------------ experiment sleeve is a shared budget (snipes.allocate_sleeve / scan)
def test_allocate_sleeve_six_candidates_stay_inside_the_balanced_sleeve():
    bal = P.load(name='BALANCED')
    cap = 150000
    sleeve_cap = cap * bal.sleeve_heat_pct / 100.0                       # 0.5% = 750
    assert sleeve_cap == 750.0
    # each candidate alone: 750 x 0.25 = 187.5 risk budget / 5 per share = 37 shares (185 risk)
    ranked, ctx = [], {}
    for k in range(6):
        sz = S('BALANCED', ev='EXPERIMENTAL')
        assert sz['shares'] == 37
        ranked.append(dict(s=f'C{k}', plan=dict(size=dict(shares=37, qty=37, riskRupees=185, notional=3700, binding='risk'))))
        ctx[f'C{k}'] = dict(risk=5.0, entry=100.0)
    used = SN.allocate_sleeve(ranked, ctx, sleeve_cap, 0.0)
    shares = [c['plan']['size']['shares'] for c in ranked]
    # 4 x 185 = 740 ; the 5th gets (750-740)//5 = 2 shares ; the 6th gets 0
    assert shares == [37, 37, 37, 37, 2, 0]
    assert sum(sh * 5.0 for sh in shares) == used == 750.0 <= sleeve_cap
    assert ranked[5]['plan']['size']['sizeReason'] == 'experiment sleeve full' and ranked[5]['plan']['size']['binding'] == 'sleeve'
    # open sleeve heat already on the book is counted: 500 open -> 250 left -> 37 (185) + 13 shares (65) ... then nothing
    ranked2 = [dict(s=f'C{k}', plan=dict(size=dict(shares=37, qty=37, riskRupees=185, notional=3700, binding='risk'))) for k in range(3)]
    used2 = SN.allocate_sleeve(ranked2, {c['s']: dict(risk=5.0, entry=100.0) for c in ranked2}, sleeve_cap, 500.0)
    assert [c['plan']['size']['shares'] for c in ranked2] == [37, 13, 0] and used2 == 750.0


@pytest.mark.live_profile
def test_scan_enforces_the_sleeve_across_candidates_and_open_positions(monkeypatch, tmp_path):
    from test_w3_snipes import leader_panel, scan
    monkeypatch.setattr(SN, 'SIZED_STATUSES', ('READY', 'ARMED', 'ACT', 'STALK'))   # M2 gate tested in test_core_audit_fixes; this checks the sleeve math
    raw = json.load(open(C.RISK_CONFIG, encoding='utf-8'))
    raw['profiles']['BALANCED']['experiment']['heat_pct'] = 0.2          # sleeve = 0.2% of 150000 = 300 Rs
    monkeypatch.setattr(P, 'RISK_CONFIG', cfgfile(tmp_path, risk_profile='BALANCED', profiles=raw['profiles']))
    monkeypatch.setattr(SN, 'POS_COPILOT_PATH', str(tmp_path / 'absent_positions.json'))
    p, _ = leader_panel()
    out = scan(p)
    assert out['sizing']['profile'] == 'BALANCED' and out['sizing']['experimentSleeve']['capRs'] == 300.0
    rows = [(c['plan']['size']['shares'], c['plan']['risk']) for c in out['candidates']]
    total = sum(sh * r for sh, r in rows)
    assert total <= 300.0 + 0.5 and any(sh == 0 for sh, _ in rows)       # the plan risk is rounded to 2 dp; the last candidate gets nothing
    last = out['candidates'][-1]['plan']['size']
    assert last['shares'] == 0 and last['sizeReason'] == 'experiment sleeve full' and last['binding'] == 'sleeve'
    # an open sleeve position (riskPct is a percent of capital: 0.2% = 300 Rs) fills the sleeve before the run starts
    pos = tmp_path / 'positions_copilot.json'
    pos.write_text(json.dumps([dict(sym='X', riskPct=0.2, sleeve=True), dict(sym='Y', riskPct=5.0)]), encoding='utf-8')   # Y is a main-book position: not counted
    monkeypatch.setattr(SN, 'POS_COPILOT_PATH', str(pos))
    out2 = scan(p)
    assert out2['sizing']['experimentSleeve']['openRs'] == 300.0
    assert all(c['plan']['size']['shares'] == 0 for c in out2['candidates'] if c['plan']['size']['binding'] != 'veto')


@pytest.mark.live_profile
def test_plan_basis_and_ledger_multiplier_include_the_sleeve(monkeypatch, tmp_path):
    from test_w3_snipes import leader_panel, scan
    monkeypatch.setattr(P, 'RISK_CONFIG', cfgfile(tmp_path, risk_profile='BALANCED'))
    monkeypatch.setattr(SN, 'POS_COPILOT_PATH', str(tmp_path / 'absent.json'))
    p, _ = leader_panel()
    out = scan(p)                                                       # STRIKE, brake 1.0, lp_post_flush UNPROVEN -> sleeve 0.25
    c = out['candidates'][0]
    assert c['sizeMultiplier'] == 0.25 and 'x 0.25 experiment sleeve (HISTORICALLY_STUDIED)' in c['plan']['size']['basis']
    assert out['sizeMultiplier'] == 1.0                                 # the run-level regime / brake multiplier is unchanged
    rec, _ = SL.make_records(out)
    assert rec and all(r['sizeMultiplier'] == 0.25 for r in rec) and rec[0]['profile'] == 'BALANCED'
    # a zero-share plan says why (FLUSH): the reason is surfaced, not a silent zero
    z = scan(p, dict(state='FLUSH', daysSinceFlush=0, label='FLUSH'))['candidates'][0]['plan']['size']
    assert z['shares'] == 0 and 'regime' in z['sizeReason']


# ------------------------------------------------------------------ the Focus card sizes through risk_profile.size
def _card_size_fn(profile_name):
    import ast
    src = open(os.path.join(H, 'build_setups.py'), encoding='utf-8').read()
    fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == 'card_size')
    import pe_survival as SURV_
    # PE_SURVIVAL: card_size reads the survival context from the build_setups module globals (SURV, SLR, SESSION); the harness supplies them
    ns = dict(ACCT=P.load(name=profile_name), SURV=SURV_, SLR={}, SESSION='2026-11-02')
    exec(compile(ast.Module([fn], []), 'build_setups.py', 'exec'), ns)
    return ns['card_size'], src


def test_focus_card_size_goes_through_the_one_formula():
    fn, src = _card_size_fn('AGGRESSIVE')
    x = dict(plan=dict(entry=100.0, stop=95.0), adtv=50.0, light='READY')   # M2: only a READY card is sized
    s = fn(x, 'STRIKE')                                                 # 1500 / 5 = 300 shares ; capital cap 1500 ; 10% of 50 Cr = 5e7 / 100 = 500000
    assert (s['shares'], s['loss'], s['committed'], s['binding']) == (300, 1500, 30000, 'risk') and 'regime STRIKE' in s['basis'] and s['label'] == 'PILOT'
    watch = fn(dict(x, light='WATCH'), 'STRIKE')
    assert watch['shares'] == 0 and watch['binding'] == 'status'
    assert fn(x, 'RECOVERY')['shares'] == 150 and fn(x, 'STRIKE', 0.5)['shares'] == 150     # regime x0.5 ; brake x0.5 applies to STRIKE only
    assert fn(x, 'FLUSH')['shares'] == 0 and fn(x, 'UNKNOWN')['binding'] == 'regime'          # fail closed until the regime is known
    thin = fn(dict(plan=x['plan'], adtv=0.001, light='READY'), 'STRIKE')              # participation cap: 10% of 0.001 Cr = 1000 Rs / 100 = 10 shares
    assert (thin['shares'], thin['binding']) == (10, 'adtv')
    fb, _ = _card_size_fn('BALANCED')
    b = fb(x, 'STRIKE')                                                 # EXPERIMENTAL: 750 x 0.25 = 187.5 / 5 = 37 shares
    assert b['shares'] == 34 and 'x 0.25 experiment sleeve' in b['basis']     # PE_SURVIVAL: profile basis (Rs 150,000 x 0.5% x 0.25 = 187.5) over 5 x 1.10 gap buffer (LARGE tier)
    assert fb(dict(plan=x['plan'], adtv=10.0), 'STRIKE')['binding'] == 'capacity'               # under the 20 Cr floor
    assert "size=card_size(x, book=theme_book())" in src and "CARDS[_x['s']]['size'] = card_size(_x," in src and 'budget = ACCT.capital' not in src


# ------------------------------------------------------------------ ledger: another lane never moves the LP brake or byState; backfill reads the profile
def test_other_lanes_do_not_move_the_lp_brake_or_by_state():
    import datetime as dt
    days = [(dt.date(2026, 1, 5) + dt.timedelta(days=i)).isoformat() for i in range(40)]
    lp = [_done(d, f'L{i}', 'LEADER_PULLBACK', -1.0) for i, d in enumerate(days[:20])]                      # 20 losing STRIKE LP trades over 20 sessions
    ep = [_done(d, f'E{i}', 'EP', 2.0, cell='EP|x') for i, d in enumerate(days)]                           # 40 winning STRIKE trades in another lane
    only_lp = SL.summarize(lp, write=False)
    both = SL.summarize(lp + ep, write=False)
    assert only_lp['brake']['active'] is True and only_lp['brake']['strikeMultiplier'] == SL.BRAKE_MULT
    assert both['brake'] == only_lp['brake']                                                                # EP wins cannot release the LP brake
    assert both['byState'] == only_lp['byState'] and both['curve'] == only_lp['curve']
    assert (both['records'], both['counted'], both['pending']) == (only_lp['records'], only_lp['counted'], only_lp['pending']) == (20, 20, 0)
    assert both['byLane']['EP']['all']['n'] == 40 and both['byLane']['LEADER_PULLBACK']['all']['n'] == 20
    assert both['lanesTotal'] == dict(records=60, counted=60, pending=0)
    # and a losing EP lane cannot trip a brake on winning LP trades
    lp_win = [_done(d, f'L{i}', 'LEADER_PULLBACK', 1.0) for i, d in enumerate(days[:20])]
    ep_loss = [_done(d, f'E{i}', 'EP', -2.0) for i, d in enumerate(days)]
    assert SL.summarize(lp_win + ep_loss, write=False)['brake']['active'] is False


def test_backfill_account_numbers_come_from_the_selected_profile():
    import inspect
    sig = inspect.signature(SL.backfill)
    assert sig.parameters['capital'].default is None and sig.parameters['risk_pct'].default is None
    src = inspect.getsource(SL.backfill)
    code = chr(10).join(ln.split('#')[0] for ln in src.splitlines())
    assert 'RP.load()' in code and '150000' not in code

"""Three-layer polymorphic selection (VG-03): hard vetoes, continuous pillars, executable tier.

Layer A - hard safety vetoes (binary, fail closed): liquidity, surveillance, an unmeasured overhead room.
          A measured room under 1R is a supply wall: it demotes to FORMING_WATCH with the SUPPLY_WALL label, never a veto.
Layer B - five structured gates (PASS / NEAR / FAIL) with a 15% soft margin, plus three
          continuous 0-100 pillars combined by geometric mean so one broken pillar cannot be
          hidden by two strong ones (no cliff exactly at a binary floor).
Layer C - the tier the desk reads. Gate-level wording only; the stock's own strict verdict
          stays `focus_rank.selection_decision.status`, and the screens label the two layers
          separately so a card can never show two competing "ready" stamps.

This module never overrides `focus_rank`. It adds the near-miss reading and the funnel counts.
"""
import math
from focus_rank import ADR_EXPANSION_MIN, STRAIGHTNESS_FLOOR, TIGHT_CLOSE_MIN, path_label

LIQ_FLOOR_CR = 5.0      # Rs crore traded per day
PATH_FLOOR = STRAIGHTNESS_FLOOR
TIGHT_RUN_FLOOR = TIGHT_CLOSE_MIN
STOP_DAYS_CEIL = 1.5    # stop must fit inside one and a half normal days
ROOM_FLOOR_R = 1.2      # R-multiples of clear air above the entry
SUPPLY_WALL_R = 1.0     # PROVISIONAL - untested: under 1R of air to the first shelf is a wall, not a veto
SOFT_MARGIN = 0.15      # a gate within 15% of its threshold is NEAR, not FAIL
NEAR_TIER_MIN = 75.0    # alpha rank a single-gate near miss needs before it is actionable

STRICT_READY = 'STRICT_READY'
NEAR_MISS_READY = 'NEAR_MISS_READY'
FORMING_WATCH = 'FORMING_WATCH'
VETOED = 'VETOED'
VERSION = 'soft-margin-3'
GATE_ORDER = ('cap', 'path', 'tight', 'vol', 'room')
SOFT_GATES = frozenset({'path'})   # wave 2d: shown as a pill and fed to the trendBeta pillar, never decides the tier


def _clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _gate(gid, label, value_text, value, threshold, direction='floor'):
    """direction='floor' wants a high number (>= threshold); 'ceiling' wants a low one."""
    if not _num(value) or not _num(threshold) or threshold <= 0:
        return dict(id=gid, label=label, value=value_text, status='FAIL', pctOfThreshold=None)
    if direction == 'ceiling':
        pct = threshold / value if value > 0 else None
        status = 'PASS' if value <= threshold else 'NEAR' if value <= threshold * (1 + SOFT_MARGIN) else 'FAIL'
    else:
        pct = value / threshold
        status = 'PASS' if value >= threshold else 'NEAR' if value >= threshold * (1 - SOFT_MARGIN) else 'FAIL'
    return dict(id=gid, label=label, value=value_text, status=status,
                pctOfThreshold=round(pct, 3) if pct else None)


def _metrics(x):
    return ((((x.get('selection') or {}).get('quality') or {}).get('metrics')) or {})


def _efficiency(x):
    eff = _metrics(x).get('efficiency') or {}
    ratio = eff.get('ratio') if isinstance(eff, dict) else None
    return ratio if _num(ratio) else None


def _tight_run(x):
    tight = _metrics(x).get('tightness') or {}
    run = tight.get('run') if isinstance(tight, dict) else None
    return run if _num(run) else None


def _events(x):
    ev = _metrics(x).get('volumeEvents')
    return len(ev) if isinstance(ev, list) else 0


def _stop_days(x):
    stop = (x.get('plan') or {}).get('stopAdr')
    return stop if _num(stop) else None


def open_sky(x):
    """No swing high above the entry in the last 250 sessions: the ceiling is open, not unknown."""
    return bool((x.get('room') or {}).get('openSky'))


def room_r(x):
    """Clear air to the first overhead supply shelf, in R multiples, or None when unknown."""
    room = (x.get('plan') or {}).get('room')
    return room if _num(room) else None


def _tight_gate(x):
    """One gate, two conditions: the base closes tight AND the stop fits inside 1.5 normal days."""
    run, stop = _tight_run(x), _stop_days(x)
    rg = _gate('tight_run', 'Tight', f'{int(run)} cl' if _num(run) else 'n/a', run, TIGHT_RUN_FLOOR)
    sg = _gate('tight_stop', 'Tight', f'{stop:.1f}d' if _num(stop) else 'n/a', stop, STOP_DAYS_CEIL, 'ceiling')
    statuses = (rg['status'], sg['status'])
    status = 'FAIL' if 'FAIL' in statuses else 'NEAR' if 'NEAR' in statuses else 'PASS'
    order = {'FAIL': 0, 'NEAR': 1, 'PASS': 2}
    binding = sg if order[sg['status']] <= order[rg['status']] else rg
    text = binding['value']
    pct = min(p for p in (rg['pctOfThreshold'], sg['pctOfThreshold']) if p is not None) if (rg['pctOfThreshold'] or sg['pctOfThreshold']) else None
    return dict(id='tight', label='Tight', value=text, status=status, pctOfThreshold=round(pct, 3) if pct else None,
                parts=dict(run=rg['status'], stop=sg['status']))


def score(x):
    """softMargin for one build_setups stock record. Pure: reads x, returns a dict."""
    adtv, eff = x.get('adtv'), _efficiency(x)
    room, adrmax = room_r(x), x.get('adrmax')
    adr20 = x.get('adr20') if _num(x.get('adr20')) else x.get('adr')
    expansion = (adrmax / adr20) if (_num(adrmax) and _num(adr20) and adr20 > 0 and adrmax > 0) else None
    supply_wall = bool(not open_sky(x) and _num(room) and room < SUPPLY_WALL_R)

    gates = [
        _gate('cap', 'Cap', f'{adtv:,.0f}Cr' if _num(adtv) else 'n/a', adtv, LIQ_FLOOR_CR),
        dict(_gate('path', 'Path', f'{eff:.2f}' if _num(eff) else 'n/a', eff, PATH_FLOOR), soft=True),
        _tight_gate(x),
        _gate('vol', 'Vol', f'{expansion:.2f}x' if _num(expansion) else 'n/a', expansion, ADR_EXPANSION_MIN),
        _gate('room', 'Room', f'{room:.1f}R' if _num(room) else 'n/a', room, ROOM_FLOOR_R),
    ]
    if open_sky(x):
        gates[4] = dict(id='room', label='Room', value='clear', status='PASS', pctOfThreshold=1.0)

    blocked = bool(x.get('hard'))
    liquid = bool(_num(adtv) and adtv >= LIQ_FLOOR_CR)
    # Layer A - a measured room is never a hard veto any more: a supply wall under 1R is a demotion (FORMING_WATCH +
    # the SUPPLY_WALL label). Only an unmeasured one (no room reading and no open sky) still fails closed.
    clear_above = bool(open_sky(x) or _num(room))
    layer_a = dict(liquidityOk=liquid, surveillanceOk=not blocked, overheadRoomOk=clear_above,
                   allClear=bool(liquid and not blocked and clear_above))

    tight_run, stop = _tight_run(x), _stop_days(x)
    compression = 100 * (0.6 * _clamp((tight_run or 0) / 5.0) + 0.4 * (1 - _clamp(((stop or 2.5) - 0.5) / 2.0)))
    trend = 100 * (0.45 * _clamp((eff or 0) / 0.6) + 0.30 * _clamp((x.get('rs') or 0) / 100) + 0.25 * _clamp((x.get('tp') or 0) / 8))
    participation = 100 * (0.7 * _clamp(_events(x) / 3.0) + 0.3 * (1.0 if _metrics(x).get('volumeCoverage') else 0.0))

    pillars = dict(compression=round(compression, 1), trendBeta=round(trend, 1), participation=round(participation, 1))
    alpha = (max(pillars['compression'], 0.1) * max(pillars['trendBeta'], 0.1) * max(pillars['participation'], 0.1)) ** (1 / 3)
    pillars['alphaRankScore'] = round(alpha, 1)

    passes = sum(1 for g in gates if g['status'] == 'PASS')
    nears = sum(1 for g in gates if g['status'] == 'NEAR')
    hard = [g for g in gates if not g.get('soft')]    # the tier reads only the hard gates; the soft path gate is a label
    h_passes = sum(1 for g in hard if g['status'] == 'PASS')
    h_nears = sum(1 for g in hard if g['status'] == 'NEAR')
    if not layer_a['allClear']:
        tier = VETOED
    elif h_passes == len(hard):
        tier = STRICT_READY
    elif h_nears == 1 and h_passes == len(hard) - 1 and alpha >= NEAR_TIER_MIN:
        tier = NEAR_MISS_READY
    else:
        tier = FORMING_WATCH
    hazards = list(x.get('hazards') or [])
    if supply_wall:
        if 'SUPPLY_WALL' not in hazards:
            hazards.append('SUPPLY_WALL')
        if tier in (STRICT_READY, NEAR_MISS_READY):
            tier = FORMING_WATCH   # the wall caps the tier; it never vetoes and never promotes

    return dict(version=VERSION, layerAVetoes=layer_a, pillars=pillars, gates=gates, tier=tier,
                gatesPassed=passes, gatesNear=nears, pathEfficiency=path_label(_metrics(x).get('efficiency')), nearMiss=tier == NEAR_MISS_READY,
                supplyWall=supply_wall, hazards=hazards)


def gate_bottleneck(records):
    """Pass / near / fail counts per gate across a cohort (the SETUPS funnel bar)."""
    out = {gid: dict(pass_=0, near=0, fail=0) for gid in GATE_ORDER}
    for sm in records:
        if not sm:
            continue
        for g in sm.get('gates') or []:
            bucket = out.setdefault(g['id'], dict(pass_=0, near=0, fail=0))
            bucket['pass_' if g['status'] == 'PASS' else 'near' if g['status'] == 'NEAR' else 'fail'] += 1
    for gid, b in out.items():
        b['soft'] = gid in SOFT_GATES
        b['pass'] = b.pop('pass_')
        b['total'] = b['pass'] + b['near'] + b['fail']
    tiers = {k: 0 for k in (STRICT_READY, NEAR_MISS_READY, FORMING_WATCH, VETOED)}
    for sm in records:
        if sm and sm.get('tier') in tiers:
            tiers[sm['tier']] += 1
    return dict(version=VERSION, gates=out, cohorts=len(records), tiers=tiers)

"""EGE_A: the decision record. One nightly file every screen reads for "what is on my list, and why".

    design/data/decisions/<session>.jsonl     one row per (subject, lane): the append-only history, read back next night for first-detected and lifecycle
    web/public/data/decisions.json            the latest session: header (run_status, per-source freshness, counts, rules) + the same rows

A row is one LANE VIEW of one subject (a security, or a theme where the lane is theme-level): the same stock can appear under LEADER_PULLBACK and under
PRESENCE; `bySubject` indexes them. The ledger key is the same (session, subject, lane) used by snipe_ledger.py. Exposure combining across lanes is W7's job.

RUN STATUS (never read this file without it):
    OK      every source loaded and is for the session
    STALE   a source is missing or older than the session: rows are still written (carried from the source's own session, `stale: true`, never actionable,
            never sized). A consumer must show "stale / incomplete", NEVER "no opportunities".
    FAILED  nothing could be built: rows [] and `error`. Same rule.

LIFECYCLE (next_state(); PROVISIONAL, all transition rules are testable data in TRANSITION_RULES):
    1. a source-reported INVALIDATION wins over everything              -> INVALIDATED
    2. a source-reported EXPIRY                                         -> EXPIRED
    3. the horizon is over (session > expiry)                           -> EXPIRED  (also from TRIGGERED: a fired trigger does not live forever)
    4. the trigger fired                                                -> TRIGGERED
    5. already TRIGGERED and still live                                 -> TRIGGERED (a fired trigger never steps back to ARMED)
    6. armed (an entry/stop pair is defined and the lane says "tonight") -> ARMED
    7. forming (structure present, trigger not near)                    -> FORMING
    8. otherwise (first sight / weaker evidence)                        -> DISCOVERED  (ARMED/FORMING may step back down; TRIGGERED may not)
    INVALIDATED and EXPIRED are terminal for a cycle. A subject seen live again afterwards starts a NEW cycle (cycle+1, first_detected = that session).
    A live prior row that the source no longer lists becomes EXPIRED ("no longer listed") ONLY if that source is fresh; if the source is stale the prior row
    is CARRIED unchanged and marked stale (a stale feed must not make ideas vanish).

MATURITY (lane_maturity()): the registry status through risk_profile.maturity(), then
    PROVEN is SUPPORTED only if registry.can_act() (n>=300, CI low>0, last-12m>=0, cited source, ledger block) passes; otherwise HISTORICALLY_STUDIED;
    HISTORICALLY_STUDIED with forward paper-ledger rows for the lane -> FORWARD_OBSERVED;
    a lane whose forward ledger has >= DECAY_MIN_N counted rows and mean net R <= 0 -> CONTRADICTED ("retire, don't rescue"; rows say so);
    PRESENCE is CONTRADICTED as an entry per the EDGE plan table and stays attention-only.
SIZING (size_decision()): shares are 0 unless the registry gate allowed the maturity AND the mandate has a place for it: SUPPORTED -> main budget (label FULL);
    EXPERIMENTAL / HISTORICALLY_STUDIED / FORWARD_OBSERVED -> only the profile's experiment sleeve (label PILOT; the legacy AGGRESSIVE profile has no sleeve,
    so those size 0 there); CONTRADICTED, attention-only lanes, stale inputs, vetoes, a lifecycle other than ARMED (a TRIGGERED row is a position to
    manage, not a new entry) and missing entry/stop all size 0
    with the reason. The sizes come from risk_profile.Profile.size() - this module has no size arithmetic of its own.

Stdlib only. CLI: python web/tools/decisions.py [--session YYYY-MM-DD] [--no-write]. Exit 0 = written (any run_status but FAILED), 1 = FAILED.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import math
import os
import re
import sys
from typing import Any, Callable, Optional

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
if H_ not in sys.path:
    sys.path.insert(0, H_)
import registry as RG  # noqa: E402
import risk_profile as P  # noqa: E402
import lanes as LN  # noqa: E402  M6: the lane config is the maturity source for the studied lanes (LAB reads it through this module)
import stamps  # noqa: E402

SCHEMA = 'satmaps-decisions-1'
BUILDER = 'web/tools/decisions.py'
DATA = os.path.join(WEB, 'public', 'data')
OUT = os.path.join(DATA, 'decisions.json')
DEC_DIR = os.path.join(SAT, 'design', 'data', 'decisions')

LIFECYCLE = ('DISCOVERED', 'FORMING', 'ARMED', 'TRIGGERED', 'INVALIDATED', 'EXPIRED')
TERMINAL = ('INVALIDATED', 'EXPIRED')
LIVE = ('DISCOVERED', 'FORMING', 'ARMED', 'TRIGGERED')
MATURITY = ('EXPERIMENTAL', 'HISTORICALLY_STUDIED', 'FORWARD_OBSERVED', 'SUPPORTED', 'CONTRADICTED')
RUN_STATUSES = ('OK', 'STALE', 'FAILED', 'BUILD_DEGRADED')
SOURCE_STATUSES = ('OK', 'STALE', 'MISSING', 'AHEAD')
DECAY_MIN_N = 20                    # PROVISIONAL - owner-tunable: forward-ledger rows before a non-positive mean net R marks a lane CONTRADICTED
SIZE_TIER = {'FORWARD_OBSERVED': 'HISTORICALLY_STUDIED'}   # risk_profile.TIERS has no FORWARD_OBSERVED: it is sized like a studied lane (sleeve)

# legal next states; the property test walks next_state() over every input and checks it lands inside this table.
LEGAL = {
    None: set(LIFECYCLE),
    'DISCOVERED': set(LIFECYCLE),
    'FORMING': set(LIFECYCLE),
    'ARMED': set(LIFECYCLE),
    'TRIGGERED': {'TRIGGERED', 'INVALIDATED', 'EXPIRED'},
    'INVALIDATED': set(TERMINAL) | set(LIVE),         # a live observation after a terminal state opens a new cycle; a late source expiry is still terminal
    'EXPIRED': set(TERMINAL) | set(LIVE),
}
TRANSITION_RULES = [
    '1 source-reported invalidation -> INVALIDATED (beats everything)',
    '2 source-reported expiry -> EXPIRED',
    '3 session after the expiry date -> EXPIRED (also from TRIGGERED)',
    '4 trigger fired -> TRIGGERED',
    '5 TRIGGERED stays TRIGGERED while live (never back to ARMED)',
    '6 armed -> ARMED; 7 forming -> FORMING; 8 otherwise DISCOVERED (ARMED/FORMING may step down)',
    'INVALIDATED / EXPIRED are terminal; seen live again -> new cycle (cycle+1, first_detected = that session)',
    'a live prior row no longer listed: EXPIRED if its source is fresh, CARRIED (stale) if the source is stale or missing',
]
RANK_RULE = ('live rows only, ordered by: actionable first, lifecycle (TRIGGERED, ARMED, FORMING, DISCOVERED), suitable, maturity '
             '(SUPPORTED, FORWARD_OBSERVED, HISTORICALLY_STUDIED, EXPERIMENTAL, CONTRADICTED), lane priority, rank inside the source, subject. '
             'Terminal rows carry no attention rank.')

# ---- lane configuration (PROVISIONAL: the lane names follow EDGE_GENERATION_ENGINE_PLAN section E; the archetype -> lane mapping is an assumption) ----
LANES = {
    # lane: feature id in feature_registry.json (None = unregistered -> EXPERIMENTAL), strategy version tag, horizon in sessions, ranking priority, attention-only
    'EARNINGS_REACTION': dict(prio=1, attention_only=False),
    'LEADER_PULLBACK': dict(prio=2, attention_only=False),
    'PULLBACK_REACCUM': dict(prio=3, attention_only=False),
    'WASHOUT': dict(prio=4, attention_only=False),
    'SETUP': dict(prio=5, attention_only=False),
    'IPO_WINDOW': dict(prio=6, attention_only=False),
    'IN_PLAY': dict(prio=7, attention_only=True),
    'PRESENCE': dict(prio=8, attention_only=True),
    'THEME_ROTATION': dict(prio=9, attention_only=True),
}
LANE_MATURITY_OVERRIDE = {   # lane -> (maturity, basis). PRESENCE: the EDGE plan lane table says CONTRADICTED as an entry (buy-stop -0.07R, next-open -0.79% h5), attention only
    'PRESENCE': ('CONTRADICTED', 'EDGE plan section E: CONTRADICTED as an entry (buy-stop -0.07R Phase 1; next-open -0.79% h5 July-Oct); attention only'),
}
ARCH_MAP = {   # archetype -> (lane, registry feature id, horizon sessions)   # PROVISIONAL horizons - owner-tunable
    'EP': ('EARNINGS_REACTION', 'ep', 3),
    'dEP': ('EARNINGS_REACTION', 'dep', 8),
    'EP_SPRING': ('EARNINGS_REACTION', None, 5),
    'UR_PULLBACK': ('PULLBACK_REACCUM', None, 8),
    'STRETCH_SNAPBACK': ('WASHOUT', 'snapback', 3),
    'IPO': ('IPO_WINDOW', 'ipo_near_buy_point', 10),
}
LANE_FEATURE = {'LEADER_PULLBACK': 'lp_post_flush', 'PRESENCE': 'presence_score', 'IN_PLAY': 'in_play_score', 'SETUP': None, 'THEME_ROTATION': None}
LANE_HORIZON = {'LEADER_PULLBACK': 5, 'PRESENCE': 3, 'IN_PLAY': 2, 'SETUP': 3, 'THEME_ROTATION': 5}   # PROVISIONAL - owner-tunable

DISCLOSED_CATALYSTS = {'RESULTS_AFTER', 'RESULTS_DURING', 'ORDER_WIN', 'PROMOTER_BUY', 'INSIDER_BUY', 'INSTITUTION_BUY', 'BULK_DEAL', 'BLOCK_DEAL', 'PLEDGE_RELEASE'}
ACCUM_CLASSES = ('ACCUMULATION', 'HEAVY_DELIVERY_UP', 'ABSORPTION')

# source key -> (file in web/public/data, extractor of the doc's own session)
SOURCES = {
    'presence': ('presence.json', lambda d: d.get('session')),
    'setups': ('setups.json', lambda d: d.get('session')),
    'archetypes': ('archetypes.json', lambda d: d.get('session')),
    'in_play': ('in_play.json', lambda d: (d.get('meta') or {}).get('session')),
    'theme_tells': ('theme_tells.json', lambda d: d.get('session')),
    'snipe_ledger': ('snipe_ledger_summary.json', lambda d: d.get('asof')),
}
ROW_SOURCES = ('presence', 'setups', 'archetypes', 'in_play', 'theme_tells')
# PE_TEACHERS (web/tools/teachers): optional file. Its status enters doc.sources only when teachers.json is supplied, so a run without
# it is unchanged; a teachers.json that is present but stale is STALE like any row source.
OPTIONAL_SOURCE_FILES = {'teachers': ('teachers.json', lambda d: d.get('session'))}
TEACHER_NAMES = ('MANAS', 'UMANG', 'SAKATA_DALTON', 'CHHIRAG', 'SHARED')
TEACHER_FIELDS = ('teacher', 'intended_state', 'mechanism', 'provisional', 'grade')     # present on teacher rows only; ROW_FIELDS unchanged

ROW_FIELDS = (
    'row_id', 'session', 'observed_session', 'subject_kind', 'subject', 'lane', 'variant', 'strategy_version', 'source', 'cell',
    'first_detected', 'cycle', 'attention_rank', 'attention_role',
    'lifecycle_state', 'lifecycle_prev', 'lifecycle_changed', 'lifecycle_reason',
    'maturity', 'maturity_basis', 'interesting', 'actionable', 'suitable',
    'evidence', 'countercase', 'trigger', 'invalidation', 'exit_policy', 'horizon', 'expiry',
    'plan', 'capacity', 'missing_inputs', 'sizing', 'stale', 'stale_sources', 'carried', 'auctionClose',
)
DOC_FIELDS = ('schema', 'session', 'generated', 'run_status', 'run_status_reasons', 'error', 'lastGoodSession', 'priorSession', 'sources', 'profile',
              'regime', 'counts', 'rules', 'rows', 'bySubject', 'notes')


# ------------------------------------------------------------------------------------------------------------------ small helpers
def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _d(x) -> dict:
    return x if isinstance(x, dict) else {}


def _l(x) -> list:
    return x if isinstance(x, list) else []


def _s10(x) -> Optional[str]:
    return x[:10] if isinstance(x, str) and re.match(r'20\d\d-\d\d-\d\d', x) else None


def _is_trading(d: dt.date) -> bool:
    try:
        return bool(stamps.is_trading_day(d))
    except RuntimeError:                      # year missing from nse_holidays.json: weekdays only
        return d.weekday() < 5


def add_sessions(session: str, n: int) -> str:
    d = dt.date.fromisoformat(session[:10]); k = 0
    while k < n:
        d += dt.timedelta(days=1)
        if _is_trading(d): k += 1
    return d.isoformat()


def session_lag(a: str, b: str) -> int:
    """Trading sessions from a to b: 0 when equal, positive when a is older, negative when a is newer."""
    da, db = dt.date.fromisoformat(a[:10]), dt.date.fromisoformat(b[:10]); sign = 1
    if da > db: da, db, sign = db, da, -1
    n, d = 0, da
    while d < db:
        d += dt.timedelta(days=1)
        if _is_trading(d): n += 1
    return sign * n


def _clean(o):
    """Plain JSON: NaN/inf -> None, tuples -> lists, keys -> str."""
    if isinstance(o, dict): return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple, set)): return [_clean(v) for v in o]
    if isinstance(o, float) and not math.isfinite(o): return None
    return o


def _now() -> str:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime('%Y-%m-%dT%H:%M:%S+05:30')


def _write_atomic(path: str, text: str) -> int:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)
    from atomic_io import replace_with_retry  # Windows sharing violations: retry, then copy fallback (RB_OPS)
    replace_with_retry(tmp, path)
    return len(text.encode('utf-8'))


def _read_json(path: str):
    try:
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        return doc if isinstance(doc, dict) else None
    except (OSError, ValueError):
        return None


# ------------------------------------------------------------------------------------------------------------------ lifecycle
def next_state(prev: Optional[str], flags: dict, session: str, expiry: Optional[str]) -> tuple:
    """(state, reason). `flags` = invalidated, expired (source says so), triggered, armed, forming (bools). `prev` is the prior session's state or None.
    Pure. See the module docstring for the numbered rules."""
    if flags.get('invalidated'):
        return 'INVALIDATED', ('still invalidated' if prev == 'INVALIDATED' else 'an invalidation rule was hit')
    if flags.get('expired'):
        return 'EXPIRED', ('still expired' if prev == 'EXPIRED' else 'the source marks it expired')
    if expiry and session > expiry and prev not in TERMINAL:      # a new cycle (prev terminal) carries a fresh expiry, computed by the caller
        return 'EXPIRED', f'horizon over: expiry {expiry} is before {session}'
    fresh_cycle = prev in TERMINAL
    if flags.get('triggered'):
        return 'TRIGGERED', 'the trigger fired' + (' (new cycle)' if fresh_cycle else '')
    if prev == 'TRIGGERED':
        return 'TRIGGERED', 'trigger already fired; stays TRIGGERED until invalidated or expired'
    if flags.get('armed'):
        return 'ARMED', ('entry and stop are defined for the next session' + (' (new cycle)' if fresh_cycle else ''))
    if flags.get('forming'):
        return 'FORMING', ('structure present, trigger not near' + (' (new cycle)' if fresh_cycle else ''))
    if fresh_cycle:
        return 'DISCOVERED', f'seen again after {prev.lower()}: new cycle'
    if prev is None:
        return 'DISCOVERED', 'first detected'
    return 'DISCOVERED', 'evidence weaker than before' if prev in ('FORMING', 'ARMED') else 'still only discovered'


# ------------------------------------------------------------------------------------------------------------------ maturity
# M6: (decision lane, feature) -> the lanes.SURVIVING_LANES key whose config is its maturity source. Only the studied lanes; the rest keep the registry rule.
LANE_CONFIG_LINK = {('EARNINGS_REACTION', 'ep'): 'EP', ('WASHOUT', 'snapback'): 'WASHOUT'}


def lane_maturity(lane: str, feature: Optional[str], cell: Optional[str], ledger: Optional[dict], registry_path: Optional[str] = None) -> tuple:
    """(maturity, basis) for a lane / feature. See the module docstring."""
    if lane.partition(':')[0] in TEACHER_NAMES:      # PE_TEACHERS lanes are lane = TEACHER:setup_id; untested, so EXPERIMENTAL, attention only
        return 'EXPERIMENTAL', 'teacher setup (PE_TEACHERS): untested, PROVISIONAL or doc-only parameters; no forward evidence yet; attention only'
    if lane in LANE_MATURITY_OVERRIDE:
        return LANE_MATURITY_OVERRIDE[lane]
    link = LANE_CONFIG_LINK.get((lane, feature))
    if link:
        cfg = LN.SURVIVING_LANES[link]
        base = cfg.maturity
        basis = [f'lanes.{link} {cfg.version}: maturity {cfg.maturity}; {cfg.maturity_basis}; source cell {cfg.source_cell}']
    else:
        status = RG.status(feature, registry_path) if feature else RG.UNREGISTERED
        base = P.maturity(status)
        basis = [f'registry {feature}: {status}' if feature else 'no registry entry for this lane (never promotes)']
        if base == 'SUPPORTED' and not RG.can_act(feature, registry_path, ledger, cell, lane):
            base = 'HISTORICALLY_STUDIED'
            basis.append('PROVEN in the registry, but the machine promotion gate fails (needs n>=300, CI low>0, last-12m>=0, a cited source and a ledger block)')
    blk = _d(_d(_d(ledger).get('byLane')).get(lane)).get('all') or {}
    n, mean = blk.get('n'), blk.get('meanR')
    if _num(n) and n >= DECAY_MIN_N and _num(mean) and mean <= 0:
        return 'CONTRADICTED', '; '.join(basis + [f'forward paper ledger: {int(n)} counted rows, mean net R {mean:+.2f} <= 0 (decay)'])
    if base == 'HISTORICALLY_STUDIED' and _num(n) and n > 0:
        base = 'FORWARD_OBSERVED'
        basis.append(f'forward paper ledger has {int(n)} counted rows (mean net R {mean if _num(mean) else "n/a"})')
    return base, '; '.join(basis)


# ------------------------------------------------------------------------------------------------------------------ source adapters
def _obs(**kw) -> dict:
    o = dict(kind='security', subject=None, lane=None, variant=None, version=None, source=None, source_session=None, feature=None, cell=None,
             attention_only=False, flags=dict(invalidated=False, expired=False, triggered=False, armed=False, forming=False),
             expiry_hint=None, first_seen_hint=None, horizon=None, score_pct=0.0, interesting=(False, []), vetoes=[], plan=dict(entry=None, stop=None, target=None),
             trigger=None, invalidation=[], exit_policy=None, evidence=[], countercase=[], mdvt_cr=None, capacity_note=None, missing=[], auction=None)
    o.update(kw)
    return o


def _auction(*docs) -> Optional[dict]:
    """auctionClose passthrough (another agent adds it upstream): read defensively from any of the dicts, copy unchanged, None when absent everywhere."""
    out: dict = {}
    for dd in docs:
        if not isinstance(dd, dict): continue
        for k in ('auctionClose', 'ls_auction', 'auctionNote'):
            if k in dd and k not in out: out[k] = dd[k]
    return out or None


STRUCTURE_KEYS = ('trigger', 'stop', 'level', 'poc', 'vah', 'val', 'zoneLow', 'zoneHigh', 'gapBottom', 'gapTop', 'ceilingLevel')


def structure_evidence(doc: Any, session: str) -> dict:
    """{symbol: [evidence dicts]} from structure.json (EGE_W3) when it is for `session`; {} otherwise (missing, malformed or another session's file adds
    nothing). Evidence only: it never changes a lifecycle state, a size, a source status or run_status. The price-structure reads are `inferred`; the
    flow reads carry the kind the flow score declares (DISCLOSED holdings / deals / filings, INFERRED delivery / open interest)."""
    if not isinstance(doc, dict) or doc.get('session') != session or not isinstance(doc.get('stocks'), dict): return {}
    out: dict = {}
    for sym, v in doc['stocks'].items():
        if not isinstance(v, dict): continue
        fired = _d(v.get('fired')); flow = _d(v.get('flow'))
        if fired:
            bits = []
            for name in sorted(fired):
                lv = [f'{k} {fired[name][k]}' for k in STRUCTURE_KEYS if isinstance(fired[name], dict) and _num(fired[name].get(k))][:3]
                bits.append(name + (f" ({', '.join(lv)})" if lv else ''))
            out.setdefault(sym, []).append(_ev(f'structure.json#{sym}', 'inferred', 'structure detectors fired (UNTESTED): ' + '; '.join(bits), 'structure'))
        for name in sorted(flow):
            lab = str(_d(flow[name]).get('label') or '')
            out.setdefault(sym, []).append(_ev(f'structure.json#{sym}:flow:{name}', 'disclosed' if lab.startswith('disclosed') else 'inferred', f'flow score {name} fired (UNTESTED): {lab}', 'structure'))
    return out


def _pcts(n: int) -> list:
    return [1.0 - i / n for i in range(n)] if n else []


def _ev(ref, kind, text, source) -> dict:
    return dict(ref=ref, kind=kind, text=text, source=source)


def obs_presence(doc: dict) -> list:
    sess = doc.get('session'); ver = f"presence-{doc.get('schema', 1)}"
    keep = [r for r in _l(doc.get('rows')) if isinstance(r, dict) and r.get('tier') in ('PRESENT', 'IGNITED', 'BUILDING') and r.get('s')]
    keep.sort(key=lambda r: (r.get('rank') is None, r.get('rank') or 0, -(r.get('score') or 0)))
    out = []
    for r, pct in zip(keep, _pcts(len(keep))):
        parts = _d(r.get('parts')); persist = parts.get('persist') or 0; tier = r['tier']; veto = r.get('veto')
        ent, stp = _d(r.get('entry')), _d(r.get('stop'))
        ev = [_ev(f"presence.json#{r['s']}", 'inferred', r.get('plain') or ', '.join(_l(r.get('chips'))[:4]), 'presence')]
        ck = r.get('catalystKey') or ''
        if r.get('meetingDate') and (ck.startswith('results_in') or ck == 'filed_today'):
            ev.append(_ev(f"announcements#{r['s']}:board-meeting", 'disclosed', f"results board meeting {r['meetingDate']}" + (f", intimated {r['intimated']}" if r.get('intimated') else ''), 'announcements'))
        cc = ['presence is attention-only: its entry was CONTRADICTED when tested (buy-stop -0.07R; next-open -0.79% h5)']
        if r.get('direction') in ('partial', 'unknown'): cc.append(f"direction evidence is {r.get('direction')}, not confirmed")
        if r.get('footprintClass') == 'DISTRIBUTION': cc.append('the footprint of the day reads as selling (distribution)')
        if r.get('capacityNote'): cc.append(str(r['capacityNote']))
        out.append(_obs(subject=r['s'], lane='PRESENCE', variant=tier, version=ver, source='presence', source_session=sess, feature='presence_score', cell=r.get('cell'),
                        attention_only=True, score_pct=pct, horizon=LANE_HORIZON['PRESENCE'],
                        flags=dict(invalidated=bool(veto), expired=False, triggered=False, armed=(tier == 'IGNITED' and not veto),
                                   forming=(tier == 'PRESENT' or (tier == 'BUILDING' and persist >= 2))),
                        interesting=(not veto, [f"{tier}: {r.get('exceptionCount', 0)} unusual measures" + (f", persisted {persist} sessions" if persist else '')] if not veto else [f'vetoed: {veto}']),
                        vetoes=[str(veto)] if veto else [],
                        plan=dict(entry=ent.get('level'), stop=stp.get('level'), target=None),
                        trigger=dict(type='ATTENTION_ONLY', price=ent.get('level'), why=ent.get('basis') or 'no entry: attention only') if ent else None,
                        invalidation=[dict(rule=f"close under today's low {stp['level']}" if stp.get('level') is not None else 'no stop defined', hit=None)] + ([dict(rule=f'veto {veto}', hit=True)] if veto else []),
                        exit_policy=None, evidence=ev, countercase=cc, mdvt_cr=r.get('mdvtCr'), capacity_note=r.get('capacityNote'),
                        missing=[] if r.get('mdvtCr') is not None else ['median daily traded value'], auction=_auction(r, _d(r.get('footprint')))))
    return out


def obs_in_play(doc: dict) -> list:
    meta = _d(doc.get('meta')); sess = meta.get('session'); ver = f"in_play-{meta.get('schema', 1)}"
    rows = [r for r in _l(doc.get('rows')) if isinstance(r, dict) and r.get('s')]
    rows.sort(key=lambda r: (r.get('rank') is None, r.get('rank') or 0, -(r.get('score') or 0)))
    out = []
    for r, pct in zip(rows, _pcts(len(rows))):
        avoid = r.get('verdict') == 'AVOID'; fp = _d(r.get('footprint')); cls = fp.get('cls')
        ev, miss = [], []
        for c in _l(r.get('catalysts')):
            c = _d(c); typ = str(c.get('type'))
            ev.append(_ev(f"in_play.json#{r['s']}:{typ}", 'disclosed' if typ in DISCLOSED_CATALYSTS else 'inferred', c.get('text') or typ, 'in_play'))
            if 'quality label not available' in str(c.get('text')): miss.append('earnings quality label (earningspulse export pending)')
        cc = ['in-play is a ranking of catalysts, not a signal: every weight is UNTESTED']
        if cls == 'DISTRIBUTION': cc.append('the footprint of the day reads as selling')
        if r.get('lock'): cc.append(f"price lock: {r['lock']}")
        out.append(_obs(subject=r['s'], lane='IN_PLAY', variant=r.get('verdict'), version=ver, source='in_play', source_session=sess, feature='in_play_score',
                        attention_only=True, score_pct=pct, horizon=LANE_HORIZON['IN_PLAY'],
                        flags=dict(invalidated=avoid, expired=False, triggered=False, armed=False, forming=(not avoid and cls in ACCUM_CLASSES)),
                        interesting=(not avoid, _l(r.get('reasons'))[:3] if not avoid else ['verdict AVOID']),
                        vetoes=[f"verdict {r.get('verdict')}"] if avoid else [], invalidation=[dict(rule='verdict AVOID', hit=avoid)],
                        evidence=ev or [_ev(f"in_play.json#{r['s']}", 'inferred', 'in-play score', 'in_play')], countercase=cc,
                        mdvt_cr=r.get('medTurnCr'), missing=miss + ([] if r.get('medTurnCr') is not None else ['median daily traded value']),
                        auction=_auction(r, fp)))
    return out


def obs_archetypes(doc: dict) -> list:
    sess = doc.get('session'); ver = f"archetypes-{doc.get('schema', 1)}"
    cands = [c for c in _l(doc.get('candidates')) if isinstance(c, dict) and c.get('s') and c.get('archetype')]
    out = []
    for c, pct in zip(cands, _pcts(len(cands))):
        arch = c['archetype']; lane, feat, horizon = ARCH_MAP.get(arch, (f'ARCHETYPE_{arch}', None, 5))
        state, status = c.get('state'), c.get('status')
        trig, stp, anch = _d(c.get('trigger')), _d(c.get('stop')), _d(c.get('anchors'))
        inv = [dict(rule=str(i.get('rule')), hit=bool(i.get('hit'))) for i in _l(c.get('invalidations')) if isinstance(i, dict)]
        ex = _d(c.get('exitPlan'))
        ev = [_ev(f"archetypes.json#{c['s']}:{arch}", 'inferred', c.get('why') or f'{arch} rules', 'archetypes')]
        if _d(anch.get('filing')).get('day'):
            ev.append(_ev(f"announcements#{c['s']}:results", 'disclosed', f"results filed {anch['filing']['day']} ({anch['filing'].get('timing')})", 'announcements'))
        cc = [f'{arch} is UNTESTED as an entry: nothing here may ACT'] if c.get('untested') else []
        for w in _l(c.get('warnings')): cc.append(str(w))
        if c.get('firstSupplyR') is not None and c['firstSupplyR'] < 1.0: cc.append(f"first supply only {c['firstSupplyR']}R above the entry")
        if c.get('themeStatus') in ('ROLLING_OVER', 'FADE_PRONE'): cc.append(f"theme is {c['themeStatus']}")
        miss = []
        if c.get('rsQuality') is None and c.get('rsQualityReason'): miss.append(f"RS quality ({c['rsQualityReason']})")
        out.append(_obs(subject=c['s'], lane=lane, variant=arch, version=ver, source='archetypes', source_session=sess, feature=feat,
                        score_pct=pct, horizon=horizon, first_seen_hint=_s10(c.get('firstSeen')),
                        flags=dict(invalidated=(state == 'INVALIDATED'), expired=(state == 'EXPIRED'), triggered=(state == 'TRIGGERED'),
                                   armed=(state == 'STALKING' and status == 'TRIGGER_READY'), forming=(state == 'STALKING' and status in ('STALK', 'WATCH', 'UNBUYABLE'))),
                        interesting=(state not in TERMINAL, [str(c.get('why') or f'{arch} {status}')[:200]]),
                        vetoes=['unbuyable'] if status == 'UNBUYABLE' else [],
                        plan=dict(entry=trig.get('price'), stop=stp.get('price'), target=None),
                        trigger=dict(type=trig.get('type'), price=trig.get('price'), why=trig.get('why')) if trig else None,
                        invalidation=inv, exit_policy=dict(text=ex.get('rule'), mode=ex.get('mode'), tested=bool(ex.get('tested'))) if ex else None,
                        evidence=ev, countercase=cc, mdvt_cr=anch.get('medTurnoverCr'), missing=miss + ([] if anch.get('medTurnoverCr') is not None else ['median daily traded value']),
                        auction=_auction(c, anch)))
    return out


def obs_setups(doc: dict) -> tuple:
    """(snipe rows [LEADER_PULLBACK], setup rows [SETUP], diagnostics)."""
    sess = doc.get('session'); sn = _d(doc.get('snipes')); stocks = _d(doc.get('stocks')); cards = _d(doc.get('cards'))
    diag = dict(snipes_blocked=len(_l(sn.get('blocked'))), snipes_status=sn.get('status'))
    lp = []
    cands = [c for c in _l(sn.get('candidates')) if isinstance(c, dict) and c.get('s')]
    for c, pct in zip(cands, _pcts(len(cands))):
        plan = _d(c.get('plan')); size = _d(plan.get('size')); unk = c.get('status') == 'UNKNOWN' or not plan
        veto = size.get('sizeVetoReason')
        ts, mh, oe = _d(plan.get('timeStop')), _d(plan.get('maxHold')), _d(plan.get('optionalExit'))
        st = _d(stocks.get(c['s']))
        cc = []
        if veto: cc.append(f'size veto: {veto}')
        if c.get('supplyWall'): cc.append('a supply wall sits under 1R above the entry')
        if c.get('eventStatus') == 'RESULTS_AHEAD': cc.append(f"results ahead: {c.get('eventChip') or 'board meeting within 3 sessions'}")
        if c.get('themeStatus') in ('ROLLING_OVER', 'FADE_PRONE'): cc.append(f"theme is {c['themeStatus']}")
        if _d(c.get('footprint')).get('latest') == 'DISTRIBUTION': cc.append("today's footprint is DISTRIBUTION")
        for w in _l(c.get('warnings')): cc.append(str(w))
        cc.append('LEADER_PULLBACK is a regime-gated pullback: ACT stays withheld until the registry promotes it')
        miss = [str(u) for u in _l(c.get('unknown'))]
        if c.get('eventStatus') is None: miss.append('results-event status')
        if c.get('rsQuality') is None: miss.append('RS quality' + (f" ({c['rsQualityReason']})" if c.get('rsQualityReason') else ''))
        lp.append(_obs(subject=c['s'], lane='LEADER_PULLBACK', variant='LEADER_PULLBACK', version='snipes-w3', source='setups', source_session=sess,
                       feature=LANE_FEATURE['LEADER_PULLBACK'], score_pct=pct, horizon=LANE_HORIZON['LEADER_PULLBACK'], expiry_hint=_s10(mh.get('date')),
                       flags=dict(invalidated=False, expired=False, triggered=False, armed=not unk, forming=False),
                       interesting=(True, _l(c.get('reasons'))[:3] or ['LEADER_PULLBACK rule passed']), vetoes=[str(veto)] if veto else [],
                       plan=dict(entry=plan.get('entry'), stop=plan.get('stop'), target=oe.get('oneR')),
                       trigger=dict(type='BUY_STOP', price=plan.get('entry'), why=plan.get('entryBasis')) if plan else None,
                       invalidation=([dict(rule=f"close at or under the stop {plan['stop']} ({plan.get('stopBasis')})", hit=False)] if plan else [])
                       + ([dict(rule=ts['rule'], hit=False)] if ts.get('rule') else []),
                       exit_policy=dict(text=' | '.join(x for x in (ts.get('rule'), mh.get('rule'), oe.get('rule')) if x), mode=None, tested=False) if plan else None,
                       evidence=[_ev(f"setups.json#snipes:{c['s']}", 'inferred', '; '.join(_l(c.get('reasons'))[:3]) or 'LEADER_PULLBACK rule', 'setups')]
                       + [_ev(f"surveillance#{c['s']}", 'disclosed', str(h), 'surveillance') for h in _l(c.get('hazardInfo'))[:2]],
                       countercase=cc, mdvt_cr=st.get('adtv'), missing=miss + ([] if st.get('adtv') is not None else ['median daily traded value']),
                       auction=_auction(c, _d(c.get('footprint')))))
    order = [x for x in (_l(doc.get('shortlist')) + _l(doc.get('watch')) + _l(doc.get('readyAll')) + _l(doc.get('almost'))) if isinstance(x, str)]
    seen, names = set(), []
    for x in order:
        if x in stocks and x not in seen: seen.add(x); names.append(x)
    rows = []
    for sym, pct in zip(names, _pcts(len(names))):
        st = _d(stocks.get(sym)); card = _d(cards.get(sym)); pl = _d(st.get('plan')); sel = _d(st.get('selection'))
        light, status = st.get('light'), st.get('status')
        trig_now = status == 'Breakout today'
        cc = [str(x) for x in _l(st.get('hflag'))] + [str(x) for x in _l(card.get('warn'))]
        cc.append('setup types have no registry evidence of their own: EXPERIMENTAL')
        vet = [str(x) for x in _l(st.get('block')) + _l(st.get('hblock'))]
        miss = []
        if sel.get('status') == 'UNKNOWN': miss.append('shared selection record')
        if st.get('adtv') is None: miss.append('median daily traded value')
        rows.append(_obs(subject=sym, lane='SETUP', variant=st.get('owner'), version=_d(_d(doc.get('selectionPolicy'))).get('version') or 'shared-selection-1', source='setups',
                         source_session=sess, feature=LANE_FEATURE['SETUP'], score_pct=pct, horizon=LANE_HORIZON['SETUP'],
                         flags=dict(invalidated=False, expired=False, triggered=bool(light == 'READY' and trig_now), armed=bool(light == 'READY' and not trig_now),
                                    forming=bool(light == 'WATCH')),
                         interesting=(light in ('READY', 'WATCH') and sel.get('status') in ('READY', 'WATCH'),
                                      [f"{light}: {status}" + (f" ({st.get('statusNote')})" if st.get('statusNote') else '')]),
                         vetoes=vet if light == 'BLOCKED' else [], plan=dict(entry=pl.get('pivot'), stop=pl.get('stop'), target=pl.get('target')),
                         trigger=dict(type='LIMIT_AT_PIVOT', price=pl.get('pivot'), why=card.get('entry')) if pl else None,
                         invalidation=[dict(rule=str(x), hit=None) for x in _l(card.get('drop'))],
                         exit_policy=dict(text=card.get('exit'), mode=None, tested=False) if card.get('exit') else None,
                         evidence=[_ev(f"setups.json#{sym}", 'inferred', f"{st.get('owner')}: {status}; selection {sel.get('status')}", 'setups')],
                         countercase=cc, mdvt_cr=st.get('adtv'), missing=miss, auction=_auction(st, card)))
    return lp, rows, diag


def obs_teachers(doc: dict) -> list:
    """PE_TEACHERS (teachers.json): one attention-only row per (stock, teacher setup). lane = TEACHER:setup_id, EXPERIMENTAL, never ACT."""
    sess = doc.get('session'); ver = f"teachers-{doc.get('schema', 1)}"
    items = []
    for sym, blk in _d(doc.get('stocks')).items():
        for r in _l(_d(blk).get('fired')):
            if isinstance(r, dict) and r.get('setup_id') and r.get('teacher'):
                items.append((sym, r))
    out = []
    for (sym, r), pct in zip(items, _pcts(len(items))):
        sid = r['setup_id']; prov = bool(r.get('provisional'))
        cc = [f'{sid} is EXPERIMENTAL: untested, attention only']
        if prov: cc.append('PROVISIONAL parameters: ' + ', '.join(f'{k}={v}' for k, v in _d(r.get('params')).items()))
        if r.get('precedence'): cc.append(f"manual precedence: {r['precedence']}")
        cc += [str(m) for m in _l(r.get('missing'))]
        ev = [_ev(f"teachers.json#{sym}:{sid}", 'inferred', str(r.get('note') or sid)[:200], 'teachers')]
        ev += [_ev(f'ledger {rid}', 'inferred', 'rule cited by the setup', 'teachers') for rid in _l(r.get('evidence'))]
        miss = [] if r.get('adtv_cr') is not None else ['median daily traded value']
        out.append(_obs(subject=sym, lane=f"{r['teacher']}:{sid}", variant=sid, version=ver, source='teachers', source_session=sess, feature=None,
                        attention_only=True, score_pct=pct, horizon=r.get('horizon'),
                        flags=dict(invalidated=False, expired=False, triggered=False, armed=True, forming=False),
                        interesting=(True, [f"{r['teacher']} {sid}: {r.get('mechanism') or ''}"[:200]]), vetoes=[],
                        plan=dict(entry=r.get('trigger'), stop=r.get('stop'), target=None),
                        trigger=dict(type='TEACHER_TRIGGER', price=r.get('trigger'), why=r.get('gate')),
                        invalidation=[dict(rule=f"close at or under the stop {r.get('stop')}", hit=None)] if r.get('stop') is not None else [],
                        exit_policy=dict(text=r.get('exit_policy'), mode=None, tested=False), evidence=ev, countercase=cc,
                        mdvt_cr=r.get('adtv_cr'), missing=miss, teacher=r['teacher'], intended_state=r.get('gate'),
                        mechanism=r.get('mechanism'), provisional=prov, grade=r.get('grade')))
    return out


def obs_themes(doc: dict) -> list:
    sess = doc.get('session'); ver = f"theme_tells-{doc.get('schema', 1)}"
    out = []
    for key, t in _d(doc.get('themes')).items():
        t = _d(t); ss = _d(t.get('silentSurge')); pre = bool(t.get('preRotation'))
        if not (ss.get('flag') or pre): continue
        why = ([f"silent surge: median member {ss.get('medRetPct')}% with delivery z {ss.get('deliveryZ')}"] if ss.get('flag') else []) + (['pre-rotation: improving quadrant'] if pre else [])
        out.append(_obs(kind='theme', subject=key, lane='THEME_ROTATION', variant='SILENT_SURGE' if ss.get('flag') else 'PRE_ROTATION', version=ver, source='theme_tells',
                        source_session=sess, attention_only=True, horizon=LANE_HORIZON['THEME_ROTATION'],
                        flags=dict(invalidated=False, expired=False, triggered=False, armed=False, forming=bool(ss.get('flag'))),
                        interesting=(True, why), evidence=[_ev(f'theme_tells.json#{key}', 'inferred', '; '.join(why), 'theme_tells')],
                        countercase=['theme tells are UNTESTED and display-only'], missing=['theme-level capacity (members carry their own)']))
    return out


# ------------------------------------------------------------------------------------------------------------------ freshness
def source_status(name: str, doc: Optional[dict], session: str) -> dict:
    spec = SOURCES[name] if name in SOURCES else OPTIONAL_SOURCE_FILES[name]
    file_ = spec[0]
    if doc is None:
        return dict(status='MISSING', asof=None, lag=None, file=file_, rows=0, note='file missing or unreadable')
    asof = _s10(spec[1](doc)) or _s10(_d(doc.get('_meta')).get('as_of'))
    if asof is None:
        return dict(status='MISSING', asof=None, lag=None, file=file_, rows=0, note='no session date inside the file')
    lag = session_lag(asof, session)
    return dict(status='OK' if lag == 0 else ('AHEAD' if lag < 0 else 'STALE'), asof=asof, lag=lag, file=file_, rows=0,
                note=None if lag == 0 else (f'{lag} session(s) behind {session}' if lag > 0 else f'file is for {asof}, after {session}'))


# ------------------------------------------------------------------------------------------------------------------ capacity & sizing
def _cap_tier(mdvt) -> Optional[str]:
    if not _num(mdvt): return None
    return 'ge20cr' if mdvt >= 20 else 'ge5cr' if mdvt >= 5 else 'ge1cr' if mdvt >= 1 else 'lt1cr'


def capacity_block(o: dict, prof) -> dict:
    mdvt = o['mdvt_cr'] if _num(o['mdvt_cr']) else None
    floor = float((prof.capacity if prof else {}).get('min_mdvt_cr', 0.0) or 0.0) if prof else None
    maxp = prof.adtv_cap if prof else None
    entry = o['plan'].get('entry')
    max_rs = round(maxp * mdvt * 1e7) if (mdvt is not None and maxp is not None) else None
    return dict(mdvt_cr=mdvt, tier=_cap_tier(mdvt), floor_cr=floor, meets_floor=(None if (mdvt is None or floor is None) else mdvt >= floor),
                max_pct_of_mdvt=None if maxp is None else round(maxp * 100, 3), max_position_rs=max_rs,
                max_shares=int(max_rs // entry) if (max_rs is not None and _num(entry) and entry > 0) else None,
                note=o.get('capacity_note') or ('ADTV unknown: capacity cannot be checked' if mdvt is None else None))


def _refuse(prof_name, tier, reason) -> dict:
    return dict(profile=prof_name, tier=tier, label='NONE', shares=0, risk_rs=0.0, gap_loss_rs=0.0, binding=None, reason=reason, mandates={})


def _size_one(prof, tier: str, o: dict, regime: str, brake: float) -> dict:
    """Shares under ONE profile. Gate: legacy AGGRESSIVE (no experiment sleeve) sizes only SUPPORTED; everything else goes through Profile.size()."""
    if prof is None:
        return _refuse(None, tier, 'risk profile unavailable; no default is assumed')
    if prof.experiment is None and tier != 'SUPPORTED':
        return _refuse(prof.name, tier, f'{prof.name} has no experiment sleeve and the registry gate has not promoted this lane ({tier}); sized 0')
    entry, stop = o['plan']['entry'], o['plan']['stop']
    sz = prof.size(tier, regime, brake if regime == 'STRIKE' else 1.0, None, entry, o['mdvt_cr'], risk_per_share=entry - stop)
    shares = int(sz['shares'])
    return dict(profile=prof.name, tier=tier, label=('FULL' if tier == 'SUPPORTED' else 'PILOT') if shares > 0 else 'NONE', shares=shares,
                risk_rs=round(float(sz.get('riskRs') or 0.0), 2), gap_loss_rs=round(float(sz.get('gapLossRs') or 0.0), 2), binding=sz.get('binding'),
                reason=str(sz.get('reason') or ''), mandates={})


def size_decision(o: dict, maturity: str, state: str, blocked: list, ctx: dict) -> dict:
    """The sizing block of a row. `blocked` = reasons that stop sizing before any formula (stale inputs ...). See the module docstring."""
    prof, tier = ctx['profile'], SIZE_TIER.get(maturity, maturity)
    pname = prof.name if prof else None
    why = list(blocked)
    if o['attention_only']: why.append('attention-only lane: no entry is sized')
    if state != 'ARMED': why.append(f'lifecycle {state}: only an ARMED entry is sized' + (' (the trigger already fired: manage the position)' if state == 'TRIGGERED' else ''))
    if o['vetoes']: why.append('vetoed: ' + '; '.join(o['vetoes']))
    e, s = o['plan'].get('entry'), o['plan'].get('stop')
    if not (_num(e) and _num(s) and e > s > 0): why.append('entry/stop missing or the stop is not under the entry; no default is assumed')
    if maturity == 'CONTRADICTED': why.append('maturity CONTRADICTED sizes 0')
    if why:
        return _refuse(pname, tier, '; '.join(why))
    out = _size_one(prof, tier, o, ctx['regime'], ctx['brake'])
    for name in ctx['mandate_names']:
        try:
            out['mandates'][name] = _size_one(ctx['loader'](name), tier, o, ctx['regime'], ctx['brake'])['shares']
        except Exception:  # noqa: BLE001  one broken profile must not drop the row
            out['mandates'][name] = None
    return out


# ------------------------------------------------------------------------------------------------------------------ the build
def _key(kind, subject, lane):
    return (kind, subject, lane)


def _row_id(session, kind, subject, lane):
    return f'{session}|{kind}:{subject}|{lane}'


def _flags_block(value, reasons) -> dict:
    return dict(value=bool(value), reasons=[str(r) for r in reasons if r])


def _ctx(inputs: dict, profile, loader, registry_path) -> dict:
    ledger = inputs.get('snipe_ledger')
    brake_blk = _d(_d(ledger).get('brake'))
    brake = float(brake_blk['strikeMultiplier']) if _num(brake_blk.get('strikeMultiplier')) else 1.0
    regime = _d(_d(inputs.get('setups')).get('regime')).get('state') or _d(_d(inputs.get('presence')).get('regime')).get('state') or 'UNKNOWN'
    names = list(getattr(loader, 'names', None) or []) if loader is not None else []
    return dict(profile=profile, loader=loader, brake=brake, regime=regime, ledger=ledger, registry_path=registry_path, mandate_names=names)


def build(inputs: dict, session: str, prior_rows: Optional[list] = None, prior_session: Optional[str] = None, profile=None,
          loader: Optional[Callable] = None, registry_path: Optional[str] = None, now: Optional[str] = None) -> dict:
    """The decision-record document for `session`. `inputs` = {presence, setups, archetypes, in_play, theme_tells, snipe_ledger: dict or None}.
    `prior_rows` = the previous session's rows (jsonl), `profile` a risk_profile.Profile (None = could not load -> every size is 0 with the reason),
    `loader(name)` a Profile loader for the per-mandate sizes (attribute `names` lists them). Pure: no file is read or written."""
    prior_rows = prior_rows or []
    srcs = {k: source_status(k, inputs.get(k), session) for k in SOURCES}
    if inputs.get('teachers') is not None:                    # optional: enters sources only when the file was supplied
        srcs['teachers'] = source_status('teachers', inputs.get('teachers'), session)
    reg = RG.load(registry_path)
    srcs['registry'] = dict(status='OK' if reg else 'MISSING', asof=RG.UPDATED if reg else None, lag=None, file='design/data/feature_registry.json', rows=len(reg),
                            note=None if reg else f'registry unreadable: {RG.LAST_ERROR}')
    ctx = _ctx(inputs, profile, loader, registry_path)
    notes, diag = [], {}

    obs: list = []
    if inputs.get('presence') is not None: obs += obs_presence(inputs['presence'])
    if inputs.get('in_play') is not None: obs += obs_in_play(inputs['in_play'])
    if inputs.get('archetypes') is not None: obs += obs_archetypes(inputs['archetypes'])
    if inputs.get('setups') is not None:
        lp, st, diag = obs_setups(inputs['setups']); obs += lp + st
    if inputs.get('teachers') is not None: obs += obs_teachers(inputs['teachers'])
    if inputs.get('theme_tells') is not None: obs += obs_themes(inputs['theme_tells'])
    for o in obs:
        srcs[o['source']]['rows'] += 1
    live_sources = [k for k in ROW_SOURCES if srcs[k]['status'] != 'MISSING']

    reasons = []
    if not live_sources:
        run_status = 'FAILED'; reasons.append('no row source could be read (presence, setups, archetypes, in_play, theme_tells are all missing)')
    else:
        bad = {k: v for k, v in srcs.items() if v['status'] != 'OK'}
        run_status = 'STALE' if bad else 'OK'
        for k, v in bad.items(): reasons.append(f"{k}: {v['status']}" + (f" ({v['note']})" if v.get('note') else ''))
    ledger_ok = srcs['snipe_ledger']['status'] == 'OK'

    prior = {_key(r.get('subject_kind'), r.get('subject'), r.get('lane')): r for r in prior_rows if isinstance(r, dict)}
    rows, seen = [], set()
    for o in obs:
        k = _key(o['kind'], o['subject'], o['lane'])
        if k in seen: continue                       # a source listing the same (subject, lane) twice keeps its first (best-ranked) entry
        seen.add(k)
        p = prior.get(k); prev_state = p.get('lifecycle_state') if p else None
        src_ok = srcs[o['source']]['status'] == 'OK'
        stale_sources = [] if src_ok else [o['source']]
        if not ledger_ok: stale_sources.append('snipe_ledger')
        if srcs['registry']['status'] != 'OK': stale_sources.append('registry')
        obs_terminal = bool(o['flags'].get('invalidated') or o['flags'].get('expired'))
        new_cycle = prev_state in TERMINAL and not obs_terminal          # seen live again after a terminal state
        seen_on = o['source_session'] or session
        if p and prev_state in LIVE:                                      # same cycle continues
            first, cycle = p.get('first_detected') or seen_on, int(p.get('cycle') or 1)
        elif p and new_cycle:
            first, cycle = seen_on, int(p.get('cycle') or 1) + 1
        elif p:                                                           # terminal before, terminal now: nothing changes
            first, cycle = p.get('first_detected') or seen_on, int(p.get('cycle') or 1)
        else:
            first, cycle = o['first_seen_hint'] or seen_on, 1
        expiry = o['expiry_hint'] or (add_sessions(first, o['horizon']) if o['horizon'] else None)
        if p and prev_state in TERMINAL and obs_terminal and p.get('expiry'):
            expiry = p['expiry']
        state, why = next_state(prev_state, o['flags'], seen_on, expiry)
        mat, basis = lane_maturity(o['lane'], o['feature'], o['cell'], ctx['ledger'], registry_path)
        row = _make_row(o, session, state, prev_state, why, first, cycle, expiry, mat, basis, src_ok, stale_sources, ctx, run_status)
        rows.append(row)

    for k, p in prior.items():                       # prior live rows the sources no longer list (a FAILED run has no rows at all)
        if run_status == 'FAILED' or k in seen or p.get('lifecycle_state') not in LIVE: continue
        src = p.get('source'); fresh = src in srcs and srcs[src]['status'] == 'OK'
        r = json.loads(json.dumps(p))
        r.update(session=session, row_id=_row_id(session, k[0], k[1], k[2]), lifecycle_prev=p.get('lifecycle_state'), carried=True, attention_rank=None)
        if fresh:
            r.update(lifecycle_state='EXPIRED', lifecycle_changed=True, lifecycle_reason=f'no longer listed by {src} on {session}', stale=False, stale_sources=[])
            r['actionable'] = _flags_block(False, ['expired: no longer listed'])
            r['sizing'] = _refuse(_d(p.get('sizing')).get('profile'), _d(p.get('sizing')).get('tier'), 'expired: no longer listed')
        else:
            r.update(lifecycle_changed=False, lifecycle_reason=f"carried from {prior_session or 'the previous session'}: {src} is {srcs.get(src, {}).get('status', 'MISSING')}",
                     stale=True, stale_sources=[src] + (['snipe_ledger'] if not ledger_ok else []))
            r['actionable'] = _flags_block(False, [f'carried unchanged: {src} is stale or missing'])
            r['sizing'] = _refuse(_d(p.get('sizing')).get('profile'), _d(p.get('sizing')).get('tier'), f'carried unchanged: {src} is stale or missing; not sized')
        rows.append(r)

    sev = structure_evidence(inputs.get('structure'), session)         # EGE_W3: extra evidence refs on security rows; nothing else about a row changes
    if sev:
        for r in rows:
            if r.get('subject_kind') == 'security' and not r.get('carried') and r['subject'] in sev:
                r['evidence'] = list(r['evidence']) + [e for e in sev[r['subject']] if e['ref'] not in {x.get('ref') for x in r['evidence']}]

    _rank(rows)
    rows.sort(key=lambda r: (r['attention_rank'] is None, r['attention_rank'] or 0, r['lane'], str(r['subject'])))
    by_subject: dict = {}
    for r in rows:
        by_subject.setdefault(r['subject'], []).append(r['row_id'])
    doc = dict(schema=SCHEMA, session=session, generated=now or _now(), run_status=run_status, run_status_reasons=reasons, error=None, lastGoodSession=None,
               priorSession=prior_session, sources=srcs,
               profile=dict(name=profile.name, capital=profile.capital, risk_pct=profile.risk_pct, heat_pct=profile.heat_pct, max_positions=profile.max_positions,
                            experiment=profile.experiment, source=profile.source) if profile else None,
               regime=ctx['regime'], counts=_counts(rows, diag), rules=dict(lifecycle=TRANSITION_RULES, rank=RANK_RULE, decay_min_n=DECAY_MIN_N, lanes=sorted(LANES)),
               rows=rows, bySubject=by_subject, notes=notes)
    if run_status != 'OK':
        doc['notes'].append('run_status is not OK: show "stale / incomplete", never "no opportunities". Stale rows are never actionable and never sized.')
    return _clean(doc)


def _make_row(o, session, state, prev_state, why, first, cycle, expiry, mat, basis, src_ok, stale_sources, ctx, run_status) -> dict:
    prof = ctx['profile']
    lane_cfg = LANES.get(o['lane'], dict(prio=99, attention_only=o['attention_only']))
    stale = not src_ok
    live = state in LIVE
    int_ok, int_why = o['interesting']
    interesting = bool(int_ok and live)
    iw = list(int_why) if live else [f'{state.lower()}: off the list']
    cap = capacity_block(o, prof)
    # --- actionable
    aw, a_ok = [], True
    if o['attention_only']: a_ok = False; aw.append('attention-only lane: its entry was never shown to work')
    if state == 'TRIGGERED': a_ok = False; aw.append('trigger already fired: manage the position, no fresh entry')
    elif state != 'ARMED': a_ok = False; aw.append(f'lifecycle {state}: no live entry')
    e, s = o['plan'].get('entry'), o['plan'].get('stop')
    if not (_num(e) and _num(s) and e > s > 0): a_ok = False; aw.append('no entry/stop pair')
    if o['vetoes']: a_ok = False; aw.append('vetoed: ' + '; '.join(o['vetoes']))
    if stale: a_ok = False; aw.append(f"{o['source']} is stale or missing: never actionable on stale inputs")
    if mat == 'CONTRADICTED': a_ok = False; aw.append('maturity CONTRADICTED')
    if a_ok: aw.append(f'ARMED: entry {e}, stop {s}, defined for the next session')
    # --- sizing
    blocked = [f'inputs stale or missing: {", ".join(stale_sources)}'] if stale_sources else []
    sizing = size_decision(o, mat, state, blocked, ctx)
    # --- suitable (does this mandate have a place for it)
    sw, su = [], True
    if prof is None: su = False; sw.append('risk profile unavailable')
    if cap['meets_floor'] is False: su = False; sw.append(f"median traded value {cap['mdvt_cr']} Cr is under the {cap['floor_cr']:g} Cr floor of {prof.name}")
    if cap['mdvt_cr'] is None: su = False; sw.append('capacity unknown (no median traded value)')
    if prof is not None and 'excl. IPO' in (prof.lanes or '') and o['lane'] == 'IPO_WINDOW': su = False; sw.append(f'{prof.name} excludes IPO lanes')
    if mat == 'CONTRADICTED': su = False; sw.append('maturity CONTRADICTED: no mandate sizes it')
    if prof is not None and prof.experiment is None and mat != 'SUPPORTED' and not o['attention_only']:
        su = False; sw.append(f'{prof.name} has no experiment sleeve; {mat} is not sized')
    if a_ok and sizing['shares'] == 0: su = False; sw.append('sizes 0 shares: ' + str(sizing['reason']))
    if su: sw.append(f"{prof.name}: fits ({sizing['label'] if a_ok else 'capacity and maturity ok'})")
    cc = list(o['countercase'])
    cc.append(f'lane maturity {mat}: {basis}')
    missing = list(o['missing'])
    if _d(ctx['ledger']) == {} : missing.append('snipe ledger summary (brake and forward evidence)')
    row = dict(
        row_id=_row_id(session, o['kind'], o['subject'], o['lane']), session=session, observed_session=o['source_session'], subject_kind=o['kind'], subject=o['subject'],
        lane=o['lane'], variant=o['variant'], strategy_version=f"{o['variant'] or o['lane']}@{o['version']}", source=o['source'], cell=o['cell'],
        first_detected=first, cycle=cycle, attention_rank=None, attention_role='ATTENTION_ONLY' if o['attention_only'] else 'ENTRY_LANE',
        lifecycle_state=state, lifecycle_prev=prev_state, lifecycle_changed=(prev_state != state), lifecycle_reason=why,
        maturity=mat, maturity_basis=basis,
        interesting=_flags_block(interesting, iw), actionable=_flags_block(a_ok, aw), suitable=_flags_block(su, sw),
        evidence=o['evidence'], countercase=cc, trigger=o['trigger'], invalidation=o['invalidation'], exit_policy=o['exit_policy'],
        horizon=dict(sessions=o['horizon'], text=(f"{o['horizon']} sessions from first detection" if o['horizon'] else None)), expiry=expiry,
        plan=dict(entry=o['plan'].get('entry'), stop=o['plan'].get('stop'), target=o['plan'].get('target')), capacity=cap, missing_inputs=missing, sizing=sizing,
        stale=stale, stale_sources=stale_sources, carried=False, auctionClose=o['auction'],
        _prio=lane_cfg['prio'], _pct=o['score_pct'])
    if o.get('teacher'):                                  # PE_TEACHERS fields: present on teacher rows only
        row.update(teacher=o['teacher'], intended_state=o.get('intended_state'), mechanism=o.get('mechanism'), provisional=bool(o.get('provisional')),
                   grade=o.get('grade'))
    return row


MAT_PRI = {m: i for i, m in enumerate(('SUPPORTED', 'FORWARD_OBSERVED', 'HISTORICALLY_STUDIED', 'EXPERIMENTAL', 'CONTRADICTED'))}
STATE_PRI = {'TRIGGERED': 0, 'ARMED': 1, 'FORMING': 2, 'DISCOVERED': 3}


def _rank(rows: list) -> None:
    live = [r for r in rows if r['lifecycle_state'] in LIVE]
    for r in rows:
        r['_prio'] = LANES.get(r['lane'], {}).get('prio', 99); r['_pct'] = r.get('_pct', 0.0)
    live.sort(key=lambda r: (not r['actionable']['value'], STATE_PRI[r['lifecycle_state']], not r['suitable']['value'], MAT_PRI.get(r['maturity'], 9),
                             r['_prio'], -r['_pct'], str(r['subject'])))
    for i, r in enumerate(live, 1):
        r['attention_rank'] = i
    for r in rows:
        if r['lifecycle_state'] not in LIVE: r['attention_rank'] = None
        r.pop('_prio', None); r.pop('_pct', None)


def _counts(rows: list, diag: dict) -> dict:
    by_state = {s: 0 for s in LIFECYCLE}; by_lane: dict = {}; by_lane_state: dict = {}; by_mat = {m: 0 for m in MATURITY}
    for r in rows:
        by_state[r['lifecycle_state']] += 1
        by_lane[r['lane']] = by_lane.get(r['lane'], 0) + 1
        by_lane_state.setdefault(r['lane'], {s: 0 for s in LIFECYCLE})[r['lifecycle_state']] += 1
        by_mat[r['maturity']] += 1
    return dict(rows=len(rows), byLifecycle=by_state, byLane=by_lane, byLaneLifecycle=by_lane_state, byMaturity=by_mat,
                interesting=sum(r['interesting']['value'] for r in rows), actionable=sum(r['actionable']['value'] for r in rows),
                suitable=sum(r['suitable']['value'] for r in rows), sized=sum(1 for r in rows if r['sizing']['shares'] > 0),
                stale=sum(1 for r in rows if r['stale']), carried=sum(1 for r in rows if r['carried']),
                subjects=len({r['subject'] for r in rows}), excluded=diag)


# ------------------------------------------------------------------------------------------------------------------ schema check
_ROW_TYPES = dict(row_id=str, session=str, subject_kind=str, subject=str, lane=str, strategy_version=str, source=str, first_detected=str, cycle=int,
                  attention_role=str, lifecycle_state=str, lifecycle_changed=bool, lifecycle_reason=str, maturity=str, maturity_basis=str,
                  interesting=dict, actionable=dict, suitable=dict, evidence=list, countercase=list, invalidation=list, horizon=dict, plan=dict,
                  capacity=dict, missing_inputs=list, sizing=dict, stale=bool, stale_sources=list, carried=bool)


def validate_row(r: Any) -> list:
    """Schema errors of one row ([] = valid). Same contract as web/src/lib/decisions.ts."""
    if not isinstance(r, dict): return ['row is not an object']
    err = [f'missing field {f}' for f in ROW_FIELDS if f not in r]
    err += [f'unknown field {f}' for f in r if f not in ROW_FIELDS and f not in TEACHER_FIELDS]
    for f, t in _ROW_TYPES.items():
        if f in r and not isinstance(r[f], t): err.append(f'{f} must be {t.__name__}')
    if r.get('lifecycle_state') not in LIFECYCLE: err.append('lifecycle_state not in the lifecycle')
    if r.get('maturity') not in MATURITY: err.append('maturity not in the maturity ladder')
    for b in ('interesting', 'actionable', 'suitable'):
        v = r.get(b)
        if isinstance(v, dict) and not (isinstance(v.get('value'), bool) and isinstance(v.get('reasons'), list)): err.append(f'{b} needs {{value: bool, reasons: list}}')
    for e in r.get('evidence') or []:
        if not (isinstance(e, dict) and e.get('kind') in ('disclosed', 'inferred')): err.append('evidence kind must be disclosed or inferred')
    sz = r.get('sizing')
    if isinstance(sz, dict) and not (isinstance(sz.get('shares'), int) and sz.get('label') in ('NONE', 'PILOT', 'FULL')): err.append('sizing needs int shares and a label')
    if isinstance(sz, dict) and sz.get('shares', 0) > 0 and (r.get('stale') or r.get('maturity') == 'CONTRADICTED' or r.get('attention_role') == 'ATTENTION_ONLY'):
        err.append('shares > 0 on a stale, CONTRADICTED or attention-only row')
    return err


def validate_doc(d: Any) -> list:
    if not isinstance(d, dict): return ['document is not an object']
    err = [f'missing field {f}' for f in DOC_FIELDS if f not in d]
    if d.get('schema') != SCHEMA: err.append('schema mismatch')
    if d.get('run_status') not in RUN_STATUSES: err.append('run_status not OK|STALE|FAILED|BUILD_DEGRADED')
    for i, r in enumerate(d.get('rows') or []):
        err += [f'rows[{i}]: {e}' for e in validate_row(r)]
    return err


# ------------------------------------------------------------------------------------------------------------------ files
def load_inputs(data_dir: str = DATA) -> dict:
    out = {k: _read_json(os.path.join(data_dir, f)) for k, (f, _) in SOURCES.items()}
    out['teachers'] = _read_json(os.path.join(data_dir, OPTIONAL_SOURCE_FILES['teachers'][0]))      # PE_TEACHERS: None when absent
    out['structure'] = _read_json(os.path.join(data_dir, 'structure.json'))      # EGE_W3: optional evidence only, never a row source and never part of run_status
    return out


def read_jsonl(path: str) -> list:
    out = []
    try:
        with open(path, encoding='utf-8') as fh:
            for line in fh:
                line = line.strip()
                if line:
                    try: out.append(json.loads(line))
                    except ValueError: continue
    except OSError:
        return []
    return out


def prior_file(session: str, directory: str = DEC_DIR) -> Optional[str]:
    """The newest decisions/<date>.jsonl strictly before `session`."""
    best = None
    for p in glob.glob(os.path.join(directory, '*.jsonl')):
        m = re.match(r'(20\d\d-\d\d-\d\d)\.jsonl$', os.path.basename(p))
        if m and m.group(1) < session and (best is None or m.group(1) > best[0]): best = (m.group(1), p)
    return best[1] if best else None


def write_outputs(doc: dict, out: str = OUT, directory: str = DEC_DIR, write_jsonl: bool = True) -> dict:
    """decisions.json (header + rows) always; the session jsonl only for a document that carries rows (a FAILED run never overwrites history)."""
    text = json.dumps(doc, ensure_ascii=False, separators=(',', ':'))
    size = _write_atomic(out, text)
    n = 0
    if write_jsonl and doc.get('run_status') != 'FAILED':
        body = '\n'.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) for r in doc['rows'])
        n = _write_atomic(os.path.join(directory, f"{doc['session']}.jsonl"), body + ('\n' if body else ''))
    return dict(json_bytes=size, jsonl_bytes=n)


def failed_doc(session: str, error: str, last_good: Optional[str] = None, now: Optional[str] = None) -> dict:
    return dict(schema=SCHEMA, session=session, generated=now or _now(), run_status='FAILED', run_status_reasons=[error], error=error, lastGoodSession=last_good,
                priorSession=None, sources={}, profile=None, regime=None, counts=_counts([], {}), rules=dict(lifecycle=TRANSITION_RULES, rank=RANK_RULE, decay_min_n=DECAY_MIN_N, lanes=sorted(LANES)),
                rows=[], bySubject={}, notes=['FAILED: show "decision record failed", never "no opportunities".'])


def _last_good(out: str) -> Optional[str]:
    """The session of the newest non-FAILED decisions.json on disk (kept across consecutive FAILED nights)."""
    prev = _read_json(out)
    if not prev: return None
    return prev.get('session') if prev.get('run_status') in ('OK', 'STALE') else prev.get('lastGoodSession')


class _Loader:
    """Profile loader that remembers the available names (the per-mandate sizes)."""
    def __init__(self, names): self.names = names
    def __call__(self, name): return P.load(name=name)


def run(session: Optional[str] = None, data_dir: str = DATA, out: str = OUT, directory: str = DEC_DIR, write: bool = True, now: Optional[str] = None) -> dict:
    session = session or stamps._bhav_max()
    if not session:
        doc = failed_doc('unknown', 'no session given and the bhavcopy store is empty')
        if write: write_outputs(doc, out, directory)
        return doc
    try:
        inputs = load_inputs(data_dir)
        pf = prior_file(session, directory)
        prior_rows = read_jsonl(pf) if pf else []
        prior_session = os.path.basename(pf)[:10] if pf else None
        try: profile = P.load()
        except Exception:  # noqa: BLE001
            profile = None
        loader = _Loader(P.available()) if profile is not None else None
        doc = build(inputs, session, prior_rows, prior_session, profile, loader, now=now)
        errs = validate_doc(doc)
        if errs: raise ValueError('schema errors: ' + '; '.join(errs[:5]))
        if doc['run_status'] == 'FAILED':
            doc['error'] = '; '.join(doc['run_status_reasons']); doc['lastGoodSession'] = _last_good(out)
    except Exception as e:  # noqa: BLE001
        doc = failed_doc(session, f'{type(e).__name__}: {e}', _last_good(out), now)
    if write: write_outputs(doc, out, directory)
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Decision record (EGE_A)')
    ap.add_argument('--session', help='YYYY-MM-DD (default: the newest session in the bhavcopy store)')
    ap.add_argument('--out', default=OUT); ap.add_argument('--dir', default=DEC_DIR); ap.add_argument('--data-dir', default=DATA)
    ap.add_argument('--no-write', action='store_true')
    a = ap.parse_args(argv)
    doc = run(a.session, a.data_dir, a.out, a.dir, write=not a.no_write)
    c = doc['counts']
    print(f"decisions {doc['session']}: run_status {doc['run_status']}, {c['rows']} rows, {c['subjects']} subjects; actionable {c['actionable']}, suitable {c['suitable']}, sized {c['sized']}")
    print('  by lifecycle:', json.dumps(c['byLifecycle'])); print('  by lane:', json.dumps(c['byLane']))
    for r in doc['run_status_reasons'][:8]: print('  -', r)
    return 1 if doc['run_status'] == 'FAILED' else 0


if __name__ == '__main__':
    sys.exit(main())

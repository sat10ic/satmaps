"""PE_COMPANION: the nightly bundle for the Android tablet companion, and the import of the tablet's journal.

Contract: design/handoffs/GROK_ANDROID_COMPANION_HANDOFF_2026-11-01.md section 3 (bundle shape satmaps-companion-1, the file list, the two-way
journal) and section 5 (the engine rules the app mirrors; the numbers are in THRESHOLDS below).

Bundle (written to web/public/data/companion/):
  companion_<session>.json and companion_latest.json. The session is the trading day that just closed; plans are for the NEXT session.
  Read-only over the nightly outputs. Missing inputs are recorded in `sources` and never invented. Size cap: MAX_BUNDLE_BYTES.

Journal (read from web/public/data/companion/companion_journal_<session>.jsonl, one JSON object per line):
  {"type": "signal_fired" | "fill" | "exit" | "note", "symbol": "IGIL", "qty": 7, "price": 421.0,
   "time": "2026-10-30T09:31:05+05:30" or "09:31:05" (on the session date, IST), "row_id": "<plan row_id or null>",
   "side": optional, must match the type (fill = BUY, exit = SELL), "text": required for note}
  - fills and exits change design/data/positions/positions.json and append to design/data/positions/trades.jsonl (positions.py schemas);
  - signal_fired and note change nothing but the applied ledger;
  - idempotent: each valid line gets a content hash, applied hashes live in companion_journal_applied.json and re-import skips them;
  - a bad line is written to companion_journal_rejects_<session>.jsonl with its reason and never applied;
  - no broker credentials and no .env are read here.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys
from typing import Optional

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import atomic_io  # noqa: E402
import archetypes as AR  # noqa: E402  exit_mode(): the one copy of the CHOPPY / EXPANDING rule
import auction as AU  # noqa: E402  fno_symbols(): F&O membership for the auction-close label
import positions as P  # noqa: E402  the positions.py schemas (position_from_row, append_trade, load_trades, load_manual)
import risk_profile as RP  # noqa: E402  load(): the selected risk profile
import w6_common as C  # noqa: E402

SCHEMA = 'satmaps-companion-1'
JOURNAL_SCHEMA = 'satmaps-companion-journal-1'
MAX_BUNDLE_BYTES = 2_000_000          # "< 2 MB" in the owner's brief
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
JOURNAL_TYPES = ('signal_fired', 'fill', 'exit', 'note')
PRESENCE_TOP = 60
EP_RECENT = 80
IPO_ITEMS = 400
_SYM_RX = re.compile(r'^[A-Z0-9][A-Z0-9&\-]{0,19}$')

# Section 5 numbers, mirrored by the app. Anything the handoff does not state is None, never a guess.
THRESHOLDS = {
    'source': 'design/handoffs/GROK_ANDROID_COMPANION_HANDOFF_2026-11-01.md section 5',
    'sessionOpen': '09:15', 'sessionClose': '15:30', 'sessionMinutes': 375,
    'appWindow': {'start': '08:55', 'end': '15:35'},
    'preChecks': {
        'firstFifteenRunRatePct': 150,            # first-15-minute volume run-rate >= 150% of its 15-minute average
        'entryCutoffIst': '12:00',                # no new entries after 12:00 that are not on the plan list
        'requireEqSeries': True,
        'requireNotCircuitLocked': True,
        'gapHoldVsGapFill': True,
        'priceVsVwap': True,
    },
    'barMinutes': [5, 15, 75],                    # 375 minutes = five 75-minute bars a day
    'openingRangeMinutes': [5, 15, 30],
    'volumeFactor': {'windowMinutes': 30, 'baselineSessions': 7},
    'staircaseMinRisingRuns': None,               # not stated in section 5: the app must not guess it
    'lunchAnomaly': {'windowIst': ['12:15', '13:45'], 'vfMin': 1.5, 'requiresAboveVwap': True},
    'position': {
        'stopBreachAlwaysExit': True,
        'choppyBreakevenAfterR': 1.0,             # +1R or a +5% trim: move the stop to breakeven
        'choppyBreakevenAfterTrimPct': 5.0,
        'expandingHoldStopUntilR': [2.5, 3.0],    # EXPANDING: hold the original stop until +2.5 to 3R
        'extensionTrimAdrAboveEma21': 2.0,        # trim at >= 2 ADR above the 21-EMA
        'extensionTrimPctAboveEma5': 20.0,        # or 20% above the 5-EMA
        'deadVolumeEarlyExitCloses': 2,           # two 15-min closes below the entry-candle low on dead volume
        'consecutiveLossesHalveSize': 3,
        'timeStopFrom': 'plan horizon',
    },
    'auctionSwitchDate': AU.AUCTION_SWITCH_DATE,
    'notStatedInHandoff': ['staircaseMinRisingRuns', 'dead-volume definition', 'extension trim exact EMA period beyond 5 and 21'],
}


# ---------------------------------------------------------------- paths
def _paths(session: str, over: Optional[dict] = None) -> dict:
    """Every file the module reads or writes. Tests pass tmp paths; the nightly uses the repo defaults (looked up at call time)."""
    sd = dt.date.fromisoformat(session)
    nxt = C.next_session(session)[0]   # (ISO date, exact?)
    bundle_dir = os.path.join(C.DATA_DIR, 'companion')
    d = dict(
        data=C.DATA_DIR,
        bundle_dir=bundle_dir,
        journal=os.path.join(bundle_dir, f'companion_journal_{session}.jsonl'),
        latest=os.path.join(bundle_dir, 'companion_latest.json'),
        positions=C.POSITIONS_JSON,
        trades=C.TRADES_JSONL,
        ledger=os.path.join(C.POS_DIR, 'companion_journal_applied.json'),
        rejects=os.path.join(C.POS_DIR, f'companion_journal_rejects_{session}.jsonl'),
        bhav_dir=os.path.join(C.KG, 'data', 'bhavcopy'),
        decisions=os.path.join(C.DATA_DIR, 'decisions.json'),
        decisions_lanes=os.path.join(C.SAT, 'design', 'data', 'decisions', f'decisions_{nxt}.json'),
        setups=os.path.join(C.DATA_DIR, 'setups.json'),
        presence=os.path.join(C.DATA_DIR, 'presence.json'),
        today_slice=os.path.join(C.DATA_DIR, 'today_slice.json'),
        ep=os.path.join(C.DATA_DIR, 'ep.json'),
        ipo=os.path.join(C.DATA_DIR, 'ipo.json'),
        positions_copilot=os.path.join(C.DATA_DIR, 'positions_copilot.json'),
        market_state=os.path.join(C.DATA_DIR, 'market_state.json'),
        glossary=os.path.join(C.WEB, 'src', 'lib', 'glossary.ts'),
        holidays=C.HOLIDAYS,
        risk=None,
        fno=None,
        next_session=nxt,
    )
    d.update(over or {})
    d['_session_date'] = sd
    return d


# ---------------------------------------------------------------- helpers
def _camel(d):
    if not isinstance(d, dict):
        return d
    return {re.sub(r'_([a-z0-9])', lambda m: m.group(1).upper(), str(k)): v for k, v in d.items()}


def _load(path: str, asof_key: str, session: str, name: str):
    """(doc or None, source record). Status: OK (asof matches), OTHER_SESSION, MISSING, UNREADABLE."""
    if not os.path.exists(path):
        return None, {'file': name, 'status': 'MISSING'}
    doc = C.load_json(path)
    if not isinstance(doc, dict):
        return None, {'file': name, 'status': 'UNREADABLE'}
    asof = doc.get(asof_key) or doc.get('session') or doc.get('asof')
    status = 'OK' if asof == session else 'OTHER_SESSION'
    return doc, {'file': name, 'status': status, 'asOf': asof}


def _unesc(s: str) -> str:
    try:
        return json.loads('"' + s + '"')
    except ValueError:
        return s.replace('\\"', '"').replace('\\\\', '\\')


def parse_glossary(text: str) -> dict:
    """{code: {face, hover, hidden?}} from the GLOSSARY object in glossary.ts. Single source of truth: the TS file is parsed, never copied.
    Fails loudly on any line it cannot read, so a new entry shape cannot be dropped silently."""
    start = text.index('export const GLOSSARY')
    end = text.index('\n};', start)
    key_rx = re.compile(r'^\s{2}("?)([A-Za-z0-9_.]+)\1\s*:\s*(.*)$')
    out, key_lines = {}, 0
    for line in text[start:end].split('\n')[1:]:
        s = line.strip()
        if not s or s.startswith('//'):
            continue
        m = key_rx.match(line)
        if not m:
            raise ValueError(f'glossary.ts: unreadable line: {s[:80]}')
        key_lines += 1
        key, rest = m.group(2), m.group(3)
        if rest.startswith('e('):
            strs = re.findall(r'"((?:[^"\\]|\\.)*)"', rest)
            if len(strs) != 2:
                raise ValueError(f'glossary.ts: entry {key} is not e(face, hover)')
            out[key] = {'face': _unesc(strs[0]), 'hover': _unesc(strs[1])}
        elif rest.startswith('{'):
            face = re.search(r'face:\s*"((?:[^"\\]|\\.)*)"', rest)
            hover = re.search(r'hover:\s*"((?:[^"\\]|\\.)*)"', rest)
            if not face or not hover:
                raise ValueError(f'glossary.ts: entry {key} has no face/hover')
            entry = {'face': _unesc(face.group(1)), 'hover': _unesc(hover.group(1))}
            if re.search(r'hidden:\s*true', rest):
                entry['hidden'] = True
            out[key] = entry
        else:
            raise ValueError(f'glossary.ts: entry {key} has an unknown shape')
    if key_lines != len(out):
        raise ValueError('glossary.ts: entry count mismatch')
    return out


def _glossary(path: str):
    if not os.path.exists(path):
        return None
    with open(path, encoding='utf-8') as fh:
        return parse_glossary(fh.read())


def _holiday_dates(h) -> list:
    if not isinstance(h, dict):
        return []
    return sorted({d for k, v in h.items() if re.fullmatch(r'\d{4}', str(k)) and isinstance(v, list) for d in v if isinstance(d, str)})


# ---------------------------------------------------------------- bundle sections
def _router(p: dict, setups: Optional[dict]):
    ms, ms_src = _load(p['market_state'], 'asof', p['_session_str'], 'market_state.json')
    if ms is not None and ms.get('state') in ('EXPANDING', 'CHOPPY'):
        return dict(state=ms.get('state'), regime=ms.get('regime'), daysSinceFlush=ms.get('daysSinceFlush'), breadthPct=ms.get('breadthPct'),
                    sizeMultiplier=ms.get('sizeMultiplier'), brake=ms.get('brake'), source='market_state.json'), 'market_state.json'
    if setups is None:
        return dict(state=None, regime=None, daysSinceFlush=None, breadthPct=None, sizeMultiplier=None, brake=None,
                    source='MISSING: setups.json'), 'setups.json missing'
    reg = setups.get('regime') or {}
    ctx = reg.get('context') or {}
    breadth = C.num(ctx.get('breadthAbove50Pct'))
    if breadth is None:
        breadth = C.num(ctx.get('breadthPct'))
    state, basis = AR.exit_mode(breadth)
    snipes = setups.get('snipes') or {}
    return dict(state=state, regime=reg.get('state'), daysSinceFlush=reg.get('daysSinceFlush'), breadthPct=breadth,
                sizeMultiplier=snipes.get('sizeMultiplier'), brake=snipes.get('brake'),
                source='setups.json regime + snipes (market_state.json absent)', basis=basis), None


def _decision_plan(r: dict) -> dict:
    out = {'row_id': r.get('row_id'), 'subject': r.get('subject'), 'lane': r.get('lane'), 'variant': r.get('variant'),
           'lifecycle': r.get('lifecycle_state'), 'source': 'decisions.json', 'actionable': (r.get('actionable') or {}).get('value'),
           'trigger': r.get('trigger'), 'invalidation': r.get('invalidation'), 'exit_policy': r.get('exit_policy'), 'horizon': r.get('horizon'),
           'expiry': r.get('expiry'), 'sizing': r.get('sizing'), 'maturity': r.get('maturity'), 'evidence': r.get('evidence') or [],
           'countercase': r.get('countercase') or [], 'plan': r.get('plan'), 'stale': r.get('stale')}
    return out


def _lane_plan(r: dict) -> dict:
    """A frozen lane row (decisions_<next>.json). Kept whatever its status: the app shows act_ok false as Watch, never as a buy."""
    return {'row_id': r.get('ledger_key'), 'subject': r.get('symbol'), 'lane': r.get('lane'), 'variant': r.get('version'),
            'lifecycle': r.get('status'), 'source': 'decisions_lanes', 'actionable': r.get('act_ok'),
            'trigger': {'price': r.get('entry'), 'entryMode': r.get('entry_mode')},
            'invalidation': [{'stop': r.get('stop')}], 'exit_policy': {'rule': r.get('exit_rule')}, 'horizon': {'sessions': r.get('horizon')},
            'expiry': None, 'sizing': {'sizeMult': r.get('size_mult'), 'liquidityTier': r.get('liquidity_tier')},
            'maturity': r.get('maturity'), 'evidence': [], 'countercase': [r.get('reason')] if r.get('reason') else [],
            'plan': {'entry': r.get('entry'), 'stop': r.get('stop'), 'target': None}, 'stale': None, 'rank': r.get('rank'), 'cell': r.get('cell')}


PRESENCE_FIELDS = ('s', 'tier', 'score', 'rank', 'footprintClass', 'chips', 'sequenceTags', 'lane', 'entry', 'stop', 'retPct', 'adrPct',
                   'liqTier', 'mdvtCr', 'meetingDate', 'catalystKey', 'intimated', 'direction', 'plain', 'microTells')


def _group(g: dict) -> dict:
    keys = ('name', 'sector', 'ind', 'count', 'state', 'turnoverCr', 'volumeX', 'vsMarket1M', 'rel', 'legacyRank3M', 'up20')
    return {k: g.get(k) for k in keys if k in g}


# ---------------------------------------------------------------- build
def build_bundle(session: str, paths: Optional[dict] = None) -> dict:
    p = _paths(session, paths)
    p['_session_str'] = session
    sources = []
    notes = []

    dec, s = _load(p['decisions'], 'session', session, 'decisions.json'); sources.append(s)
    setups, s = _load(p['setups'], 'session', session, 'setups.json'); sources.append(s)
    pres, s = _load(p['presence'], 'session', session, 'presence.json'); sources.append(s)
    ts, s = _load(p['today_slice'], 'session', session, 'today_slice.json'); sources.append(s)
    ep, s = _load(p['ep'], 'session', session, 'ep.json'); sources.append(s)
    ipo, s = _load(p['ipo'], 'session', session, 'ipo.json'); sources.append(s)
    pc, s = _load(p['positions_copilot'], 'asof', session, 'positions_copilot.json'); sources.append(s)
    lanes, s = _load(p['decisions_lanes'], 'session', p['next_session'], os.path.basename(p['decisions_lanes'])); sources.append(s)
    if lanes is None:
        notes.append(f'frozen lane decisions for {p["next_session"]} not usable ({s["status"]}): no lane plans in this bundle')

    router, router_note = _router(p, setups)
    if router_note:
        notes.append(f'router: {router_note}')

    profile_obj = RP.load(p['risk'])
    profile = {'name': profile_obj.name, 'capital': profile_obj.capital, 'riskPct': profile_obj.risk_pct, 'heatPct': profile_obj.heat_pct,
               'maxPositions': profile_obj.max_positions, 'entriesPerDay': profile_obj.entries_per_day,
               'entriesPerWeek': profile_obj.entries_per_week, 'experiment': _camel(profile_obj.experiment),
               'lossLocks': _camel(profile_obj.loss_locks), 'capacity': _camel(profile_obj.capacity),
               'sizeMult': profile_obj.size_mult, 'source': profile_obj.source}

    plans = []
    if dec is not None:
        arm = [r for r in (dec.get('rows') or []) if isinstance(r, dict) and r.get('lifecycle_state') in ('ARMED', 'TRIGGERED')]
        arm.sort(key=lambda r: (r.get('attention_rank') is None, r.get('attention_rank') or 0))
        plans += [_decision_plan(r) for r in arm]
        if dec.get('run_status') not in (None, 'OK'):
            notes.append(f'decisions.json run_status is {dec.get("run_status")}: plans may be degraded')
    if lanes is not None:
        plans += [_lane_plan(r) for r in (lanes.get('rows') or []) if isinstance(r, dict)]

    presence = None
    if pres is not None:
        rows = [r for r in (pres.get('rows') or []) if isinstance(r, dict)]
        rows.sort(key=lambda r: (r.get('rank') is None, r.get('rank') or 0))
        presence = {'session': pres.get('session'), 'regime': pres.get('regime'),
                    'rows': [{k: r[k] for k in PRESENCE_FIELDS if k in r} for r in rows[:PRESENCE_TOP]]}

    groups = None
    if ts is not None:
        g = ts.get('groups') or {}
        groups = {'session': ts.get('session'),
                  'industry': [_group(x) for x in (g.get('industry') or []) if isinstance(x, dict)],
                  'theme': [_group(x) for x in (g.get('theme') or []) if isinstance(x, dict)]}

    ep_out = None
    if ep is not None:
        ep_out = {'session': ep.get('session'), 'counts': ep.get('counts'), 'study': ep.get('study'),
                  'recent': (ep.get('recent') or [])[:EP_RECENT]}

    ipo_out = None
    if ipo is not None:
        ipo_out = {'session': ipo.get('session'), 'nseListAsOf': ipo.get('nseListAsOf'), 'counts': ipo.get('counts'),
                   'cohort': ipo.get('cohort'), 'items': (ipo.get('items') or [])[:IPO_ITEMS]}

    positions_out = None
    if pc is not None:
        positions_out = {'asof': pc.get('asof'), 'status': pc.get('status'), 'positions': pc.get('positions') or [],
                         'limits': pc.get('limits'), 'summary': pc.get('summary')}

    try:
        fno = sorted(p['fno']) if p['fno'] is not None else sorted(AU.fno_symbols())
    except RuntimeError as e:
        fno = None   # null, not []: an empty list would read as "no auction names"
        notes.append(f'fnoAuction unavailable: {e}')

    gl = _glossary(p['glossary'])
    if gl is None:
        notes.append('glossary.ts missing: glossary is empty')
    hol = C.load_json(p['holidays'])
    holidays_src = {k: v for k, v in (hol or {}).items() if k in ('status', 'unverified_years')} if isinstance(hol, dict) else None

    bundle = {
        'schema': SCHEMA, 'session': session, 'generated': C.now_iso(), 'planSession': p['next_session'],
        'router': router, 'profile': profile, 'plans': plans, 'positions': positions_out, 'presence': presence,
        'groups': groups, 'ep': ep_out, 'ipo': ipo_out, 'glossary': gl or {},
        'fnoAuction': fno, 'holidays': _holiday_dates(hol), 'holidayStatus': holidays_src,
        'thresholds': THRESHOLDS,
        'journal': {'schema': JOURNAL_SCHEMA, 'file': f'companion_journal_{session}.jsonl', 'types': list(JOURNAL_TYPES),
                    'fields': {'symbol': 'NSE symbol', 'qty': 'positive whole shares', 'price': 'rupees', 'time': 'IST ISO or HH:MM[:SS]',
                               'row_id': 'plan row_id or null', 'side': 'optional; fill=BUY, exit=SELL', 'text': 'note only'}},
        'sources': sources, 'notes': notes,
        'counts': {'plans': len(plans), 'presence': len(presence['rows']) if presence else 0},
    }
    return bundle


def _dump(bundle: dict) -> str:
    return json.dumps(bundle, ensure_ascii=False, separators=(',', ':'), default=str)


_TRIM = (('ipo', 'items'), ('ep', 'recent'), ('groups', 'theme'), ('presence', 'rows'), ('groups', 'industry'))


def fit_to_cap(bundle: dict, cap: int = MAX_BUNDLE_BYTES) -> str:
    """Compact JSON within the cap. Trims the lowest-priority lists in halves and records each cut in notes; plans are never trimmed.
    Raises when the cap cannot be met: a silent over-size bundle would fail the tablet's download."""
    text = _dump(bundle)
    while len(text.encode('utf-8')) > cap:
        cut = False
        for sec, key in _TRIM:
            node = bundle.get(sec)
            if isinstance(node, dict) and isinstance(node.get(key), list) and len(node[key]) > 10:
                before = len(node[key])
                node[key] = node[key][: before // 2]
                bundle['notes'].append(f'size cap: {sec}.{key} trimmed {before} -> {len(node[key])}')
                cut = True
                break
        if not cut:
            raise RuntimeError(f'companion bundle is {len(text.encode("utf-8"))} bytes after trimming; cap is {cap}')
        text = _dump(bundle)
    return text


def write_bundle(session: str, paths: Optional[dict] = None) -> dict:
    p = _paths(session, paths)
    bundle = build_bundle(session, paths)
    text = fit_to_cap(bundle)
    size = atomic_io.write_text_atomic(os.path.join(p['bundle_dir'], f'companion_{session}.json'), text)
    atomic_io.write_text_atomic(p['latest'], text)
    return {'status': 'OK', 'path': os.path.join(p['bundle_dir'], f'companion_{session}.json'), 'bytes': size,
            'plans': len(bundle['plans']), 'notes': list(bundle['notes'])}


# ---------------------------------------------------------------- journal
def _parse_time(raw, session: dt.date):
    if not isinstance(raw, str) or not raw.strip():
        return None, 'time missing'
    s = raw.strip()
    try:
        m = re.fullmatch(r'(\d{2}):(\d{2})(?::(\d{2}))?', s)
        if m:
            t = dt.datetime.combine(session, dt.time(int(m[1]), int(m[2]), int(m[3] or 0)), tzinfo=IST)
        else:
            t = dt.datetime.fromisoformat(s.replace('Z', '+00:00'))
            t = (t.replace(tzinfo=IST) if t.tzinfo is None else t).astimezone(IST)
    except ValueError:
        return None, f'time {s!r} is not parseable'
    if t.date() != session:
        return None, f'time {t.date()} is not the session date {session}'
    return t.isoformat(timespec='seconds'), None


def load_bhav(session: dt.date, bhav_dir: str) -> Optional[dict]:
    """{SYMBOL: {series, high, low}} for the session's bhavcopy, the EQ row preferred. None when the file is absent (price check then skipped)."""
    path = os.path.join(bhav_dir, f'sec_bhavdata_full_{session:%d%m%Y}.csv')
    if not os.path.exists(path):
        return None
    out = {}
    with open(path, encoding='utf-8-sig', newline='') as fh:
        rd = csv.reader(fh)
        header = [h.strip().upper() for h in next(rd)]
        for row in rd:
            d = dict(zip(header, [x.strip() for x in row]))
            sym = d.get('SYMBOL')
            if not sym:
                continue
            rec = {'series': d.get('SERIES', ''), 'high': C.num(d.get('HIGH_PRICE')), 'low': C.num(d.get('LOW_PRICE'))}
            if sym not in out or rec['series'] == 'EQ':
                out[sym] = rec
    return out


def _validate(raw: dict, session: dt.date, bhav: Optional[dict]):
    """(record, None) for a valid line, (None, reason) otherwise."""
    typ = raw.get('type')
    if typ not in JOURNAL_TYPES:
        return None, f'type {typ!r} is not one of {", ".join(JOURNAL_TYPES)}'
    sym = P.clean_symbol(raw.get('symbol'))
    if typ != 'note' and not sym:
        return None, 'symbol missing'
    if sym and not _SYM_RX.match(sym):
        return None, f'symbol {sym!r} is not an NSE equity symbol'
    time_iso, why = _parse_time(raw.get('time'), session)
    if why:
        return None, why
    row_id = raw.get('row_id')
    if row_id is not None and not isinstance(row_id, str):
        return None, 'row_id must be a string or null'
    expected = {'fill': 'BUY', 'exit': 'SELL'}.get(typ)
    if raw.get('side') is not None and expected and str(raw.get('side')).upper() != expected:
        return None, f'side {raw.get("side")!r} conflicts with type {typ}'
    rec = {'session': session.isoformat(), 'type': typ, 'symbol': sym, 'time': time_iso, 'row_id': row_id, 'side': expected,
           'qty': None, 'price': None, 'text': None, 'bhav_checked': False}
    if typ in ('fill', 'exit'):
        q, px = C.num(raw.get('qty')), C.num(raw.get('price'))
        if q is None or not math.isfinite(q) or q <= 0 or q != int(q):
            return None, 'qty must be a positive whole number of shares'
        if px is None or not math.isfinite(px) or px <= 0:
            return None, 'price must be a positive number'
        rec.update(qty=int(q), price=float(px))
        if bhav is not None and sym in bhav:
            row = bhav[sym]
            if row['series'] != 'EQ':
                return None, f'{sym} series {row["series"]!r} is not EQ'
            if row['low'] is None or row['high'] is None or not (row['low'] <= px <= row['high']):
                return None, f'price {px:g} is outside the session range {row["low"]}-{row["high"]}'
            rec['bhav_checked'] = True
    if typ == 'note':
        text = raw.get('text')
        if not isinstance(text, str) or not text.strip() or len(text) > 500:
            return None, 'note needs text (1 to 500 characters)'
        rec['text'] = text.strip()
    return rec, None


def _line_hash(rec: dict) -> str:
    key = {k: rec.get(k) for k in ('session', 'type', 'symbol', 'time', 'row_id', 'side', 'qty', 'price', 'text')}
    return hashlib.sha256(json.dumps(key, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()[:24]


def _plan_stops(latest_path: str) -> dict:
    doc = C.load_json(latest_path)
    if not isinstance(doc, dict):
        return {}
    out = {}
    for pl in doc.get('plans') or []:
        if isinstance(pl, dict) and pl.get('row_id'):
            out[pl['row_id']] = C.num(((pl.get('plan') or {}).get('stop')))
    return out


def import_journal(session: str, paths: Optional[dict] = None) -> dict:
    """Merge the session's journal into positions.json and trades.jsonl. Idempotent; bad lines go to the rejects file. Writes nothing when no journal exists."""
    p = _paths(session, paths)
    sd = p['_session_date']
    if not os.path.exists(p['journal']):
        return {'status': 'NO_JOURNAL', 'lines': 0, 'applied': 0, 'duplicates': 0, 'rejected': 0, 'journal': p['journal']}

    bhav = load_bhav(sd, p['bhav_dir'])
    ledger = C.load_json(p['ledger'], default=None)
    applied = dict(ledger.get('applied') or {}) if isinstance(ledger, dict) else {}
    stops = _plan_stops(p['latest'])
    doc = C.load_json(p['positions'], default=None)
    if isinstance(doc, dict):
        rows = doc.get('positions') or []
    elif isinstance(doc, list):
        rows = doc
    else:
        rows = []
    book, order = {}, []
    for r in rows:
        if isinstance(r, dict) and P.clean_symbol(r.get('symbol')) and P.clean_symbol(r.get('symbol')) not in book:
            book[P.clean_symbol(r.get('symbol'))] = dict(r)
            order.append(P.clean_symbol(r.get('symbol')))
    trade_ids = {t.id for t in P.load_trades(p['trades'])[0] if t.id}

    rejects, valid, seen, dup = [], [], set(), 0
    n_lines = 0
    with open(p['journal'], encoding='utf-8') as fh:
        for ln, line in enumerate(fh, 1):
            text = line.strip()
            if not text:
                continue
            n_lines += 1
            try:
                raw = json.loads(text)
            except ValueError:
                rejects.append({'line': ln, 'reason': 'not valid JSON', 'raw': text[:300]}); continue
            if not isinstance(raw, dict):
                rejects.append({'line': ln, 'reason': 'line is not a JSON object', 'raw': text[:300]}); continue
            rec, why = _validate(raw, sd, bhav)
            if why:
                rejects.append({'line': ln, 'reason': why, 'raw': text[:300]}); continue
            h = _line_hash(rec)
            if h in applied or h in seen:
                dup += 1; continue
            seen.add(h)
            valid.append((rec['time'], ln, h, rec))
    valid.sort(key=lambda x: (x[0], x[1]))

    n_applied, changed = 0, False
    for _t, ln, h, rec in valid:
        sym = rec['symbol']
        if rec['type'] == 'fill':
            q, px = rec['qty'], rec['price']
            cur = book.get(sym)
            if cur is None:
                book[sym] = {'symbol': sym, 'qty': q, 'avg_price': round(px, 4), 'entry_date': rec['time'][:10],
                             'planned_stop': stops.get(rec['row_id']) if rec['row_id'] else None, 'setup': None, 'source': 'companion',
                             'notes': f'companion fill, plan {rec["row_id"]}' if rec['row_id'] else 'companion fill, no plan row'}
                order.append(sym)
            else:
                old_q = float(cur.get('qty') or 0); old_avg = float(cur.get('avg_price') or 0)
                new_q = old_q + q
                cur['avg_price'] = round((old_q * old_avg + q * px) / new_q, 4)
                cur['qty'] = int(new_q) if float(new_q).is_integer() else new_q
            tag, pnl = 'fill', None
        elif rec['type'] == 'exit':
            cur = book.get(sym)
            held = float(cur.get('qty') or 0) if cur else 0.0
            if cur is None or held <= 0:
                rejects.append({'line': ln, 'reason': f'exit of {sym} with no open position', 'raw': rec['time']}); continue
            if rec['qty'] > held:
                rejects.append({'line': ln, 'reason': f'exit qty {rec["qty"]} exceeds open qty {int(held)} of {sym}', 'raw': rec['time']}); continue
            pnl = round((rec['price'] - float(cur.get('avg_price') or 0)) * rec['qty'], 2)
            remaining = held - rec['qty']
            if remaining <= 0:
                del book[sym]; order = [s for s in order if s != sym]
                tag = 'exit'
            else:
                cur['qty'] = int(remaining) if float(remaining).is_integer() else remaining
                tag = 'trim'
        else:
            tag, pnl = None, None
        if rec['type'] in ('fill', 'exit'):
            tid = f'companion:{h}'
            if tid not in trade_ids:
                P.append_trade(rec['time'][:10], sym, rec['side'], rec['qty'], rec['price'], realised_pnl=pnl,
                               tag=tag, source='companion', path=p['trades'], trade_id=tid)
                trade_ids.add(tid)
            changed = True
        applied[h] = {'session': session, 'type': rec['type'], 'symbol': sym, 'row_id': rec['row_id'], 'time': rec['time'], 'line': ln}
        n_applied += 1

    if changed:
        out_rows = [book[s] for s in order if s in book]
        out_doc = dict(doc) if isinstance(doc, dict) else {}
        out_doc.setdefault('version', 1)
        out_doc['positions'] = out_rows
        C.write_json(p['positions'], out_doc)
    C.write_json(p['ledger'], {'schema': JOURNAL_SCHEMA, 'applied': applied})
    rj_text = ''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in rejects)
    atomic_io.write_text_atomic(p['rejects'], rj_text)
    return {'status': 'OK', 'lines': n_lines, 'applied': n_applied, 'duplicates': dup, 'rejected': len(rejects),
            'bhav_checked': bhav is not None, 'rejects_file': p['rejects']}


# ---------------------------------------------------------------- nightly entry
def nightly(session: str, paths: Optional[dict] = None) -> dict:
    """Journal import first (the bundle's plan stops feed the import), then the bundle. Each raises on its own failure."""
    j = import_journal(session, paths)
    b = write_bundle(session, paths)
    return {'journal': j, 'bundle': b}


def main(argv=None) -> int:
    atomic_io.configure_utf8_stdio()
    ap = argparse.ArgumentParser(description='PE_COMPANION: bundle + journal import for the Android tablet companion')
    ap.add_argument('--session', required=True, help='the trading day that just closed, YYYY-MM-DD')
    ap.add_argument('--bundle-only', action='store_true', help='write the bundle and do not read any journal')
    a = ap.parse_args(argv)
    if a.bundle_only:
        res = {'bundle': write_bundle(a.session)}
    else:
        res = nightly(a.session)
    print(json.dumps(res, ensure_ascii=False, indent=1, default=str))
    return 0


if __name__ == '__main__':
    sys.exit(main())

"""Immutable exact-session wrapper inputs. No builder imports, historical fallback or implicit file reads.

capture(session, paths, directory, known_by) records the bytes read now, not a claimed historical capture time.
load(path, source_session, known_by) verifies session, cutoff and hashes. evaluate(path, setup_id, stock, source_session, known_by)
uses only archived market/artifact data and caller-supplied bars ending exactly at source_session.
Unavailable inputs never become a negative signal. Archives are research inputs, not frozen paper decisions.
"""
from __future__ import annotations

import base64
import dataclasses
import datetime as dt
import hashlib
import json
import math
import os
import tempfile
from pathlib import Path

import numpy as np

from . import teachers

SCHEMA = 'pe-wrapper-archive-1'
REQUIRED = ('setups', 'archetypes', 'market_state')
UNAVAILABLE = {
    'SAKATA_THREE_BAR_RESET_TAG': 'builder supplies no plan pivot/stop for this signal-only tag',
    'UMANG_UNVERIFIED_SURGE': 'disabled by teacher catalyst rule',
}


class ArchiveUnavailable(ValueError):
    """Missing, late, inconsistent or corrupt archive input."""


def _time(value):
    try:
        result = dt.datetime.fromisoformat(value.replace('Z', '+00:00'))
    except (AttributeError, TypeError, ValueError) as exc:
        raise ArchiveUnavailable('known_by must be an ISO timestamp with timezone') from exc
    if result.tzinfo is None or result.utcoffset() is None:
        raise ArchiveUnavailable('known_by must include a timezone')
    return result.astimezone(dt.timezone.utc)


def _session(value):
    try:
        if dt.date.fromisoformat(value).isoformat() != value:
            raise ValueError(value)
    except (TypeError, ValueError) as exc:
        raise ArchiveUnavailable('source_session must be YYYY-MM-DD') from exc
    return value


def _now():
    return dt.datetime.now(dt.timezone.utc)


def _manifest_hash(obj):
    body = {k: v for k, v in obj.items() if k != 'manifest_sha256'}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode('utf-8')).hexdigest()


def _source_doc(name, raw, session, mode, recorded_at):
    try:
        doc = json.loads(raw)
    except (ValueError, UnicodeDecodeError) as exc:
        raise ArchiveUnavailable(f'{name}: invalid JSON') from exc
    if not isinstance(doc, dict) or doc.get('session') != session:
        raise ArchiveUnavailable(f'{name}: source_session mismatch or missing')
    meta = doc.get('_meta') or {}
    if not isinstance(meta, dict):
        raise ArchiveUnavailable(f'{name}: invalid metadata')
    if meta.get('as_of') is not None and meta['as_of'] != session:
        raise ArchiveUnavailable(f'{name}: metadata as_of mismatch')
    if not isinstance(meta.get('sources'), list) or not meta['sources']:
        raise ArchiveUnavailable(f'{name}: source provenance missing')
    mixed = False
    local_date = recorded_at.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30))).date()
    for src in meta['sources']:
        if not isinstance(src, dict) or not src.get('id') or not src.get('as_of'):
            raise ArchiveUnavailable(f'{name}: invalid source metadata')
        stamp = src.get('as_of')
        if stamp:
            try:
                date = dt.date.fromisoformat(str(stamp)[:10])
            except ValueError as exc:
                raise ArchiveUnavailable(f'{name}: invalid source as_of') from exc
            if len(str(stamp)) > 10 and _time(str(stamp)) > recorded_at:
                raise ArchiveUnavailable(f'{name}: source {src["id"]} as_of {stamp} is after capture')
            if date > local_date:
                raise ArchiveUnavailable(f'{name}: source {src.get("id", "unknown")} as_of {stamp} is after capture')
            if date > dt.date.fromisoformat(session):
                mixed = True
                if mode == 'strict_session':
                    raise ArchiveUnavailable(f'{name}: source {src.get("id", "unknown")} as_of {stamp} is after source_session')
    for stamp in (doc.get('generated'), doc.get('built_at'), meta.get('built_at')):
        if stamp and _time(stamp) > recorded_at:
            raise ArchiveUnavailable(f'{name}: producer timestamp is after capture')
    return doc, mixed


def load(path, *, source_session, known_by):
    session = _session(source_session)
    cutoff = _time(known_by)
    try:
        obj = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError) as exc:
        raise ArchiveUnavailable('archive missing or unreadable') from exc
    if not isinstance(obj, dict) or obj.get('schema') != SCHEMA or obj.get('source_session') != session:
        raise ArchiveUnavailable('archive schema or source_session mismatch')
    if obj.get('manifest_sha256') != _manifest_hash(obj):
        raise ArchiveUnavailable('archive manifest hash mismatch')
    mode = obj.get('mode')
    if mode not in ('strict_session', 'forward_snapshot'):
        raise ArchiveUnavailable('archive mode invalid')
    captured = _time(obj.get('recorded_at'))
    if captured > cutoff:
        raise ArchiveUnavailable('archive captured after known_by cutoff')
    sources = obj.get('sources')
    if not isinstance(sources, dict) or set(sources) != set(REQUIRED):
        raise ArchiveUnavailable('archive required sources missing')
    docs, mixed = {}, False
    for name in REQUIRED:
        record = sources[name]
        try:
            raw = base64.b64decode(record['content_base64'], validate=True)
            expected = record['sha256']
        except (KeyError, TypeError, ValueError) as exc:
            raise ArchiveUnavailable(f'{name}: invalid archive record') from exc
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ArchiveUnavailable(f'{name}: source hash mismatch')
        docs[name], source_mixed = _source_doc(name, raw, session, mode, captured)
        mixed = mixed or source_mixed
    if obj.get('contains_post_market_session_context') is not mixed:
        raise ArchiveUnavailable('archive mixed-context flag mismatch')
    return {'source_session': session, 'recorded_at': obj['recorded_at'], 'mode': mode,
            'contains_post_market_session_context': mixed, 'sources': sources, 'docs': docs}


def capture(source_session, *, paths, directory, known_by, mode='strict_session'):
    session = _session(source_session)
    cutoff = _time(known_by)
    if set(paths) != set(REQUIRED):
        raise ArchiveUnavailable('paths must contain exactly setups, archetypes and market_state')
    if mode not in ('strict_session', 'forward_snapshot'):
        raise ArchiveUnavailable('mode must be strict_session or forward_snapshot')
    records = {}
    for name in REQUIRED:
        path = Path(paths[name])
        try:
            before = path.stat()
            raw = path.read_bytes()
            after = path.stat()
        except OSError as exc:
            raise ArchiveUnavailable(f'{name}: source unavailable') from exc
        if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns):
            raise ArchiveUnavailable(f'{name}: source changed while reading')
        records[name] = {'path': str(path), 'sha256': hashlib.sha256(raw).hexdigest(),
                         'source_mtime_ns': after.st_mtime_ns, 'content_base64': base64.b64encode(raw).decode('ascii')}
    captured = _now()
    if captured > cutoff:
        raise ArchiveUnavailable('capture occurred after known_by cutoff')
    if captured.astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30))).date() < dt.date.fromisoformat(session):
        raise ArchiveUnavailable('source_session is in the future')
    mixed = False
    for name in REQUIRED:
        raw = base64.b64decode(records[name]['content_base64'])
        _, source_mixed = _source_doc(name, raw, session, mode, captured)
        mixed = mixed or source_mixed
    key = {'mode': mode, 'sources': {n: records[n]['sha256'] for n in REQUIRED}}
    version = hashlib.sha256(json.dumps(key, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()
    out = Path(directory) / f'{session}-{version}.json'
    obj = {'schema': SCHEMA, 'source_session': session, 'recorded_at': captured.isoformat(), 'mode': mode,
           'contains_post_market_session_context': mixed, 'sources': records}
    obj['manifest_sha256'] = _manifest_hash(obj)
    out.parent.mkdir(parents=True, exist_ok=True)
    staging = None
    try:
        fd, staging = tempfile.mkstemp(prefix=f'.{session}.', suffix='.tmp', dir=out.parent)
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(obj, fh, ensure_ascii=True, separators=(',', ':'))
            fh.write('\n')
            fh.flush()
            os.fsync(fh.fileno())
        os.link(staging, out)
    except FileExistsError:
        old = load(out, source_session=session, known_by=known_by)
        if old['mode'] == mode and all(old['sources'][n]['sha256'] == records[n]['sha256'] for n in REQUIRED):
            return {'status': 'EXISTS_IDENTICAL', 'path': str(out), 'recorded_at': old['recorded_at'],
                    'contains_post_market_session_context': old['contains_post_market_session_context']}
        raise ArchiveUnavailable('archive already exists with different source hashes; never overwritten')
    finally:
        if staging is not None:
            os.unlink(staging)
    return {'status': 'CAPTURED', 'path': str(out), 'recorded_at': obj['recorded_at'],
            'contains_post_market_session_context': mixed}


def _value(doc, *keys):
    for key in keys:
        if not isinstance(doc, dict):
            return None
        doc = doc.get(key)
    return doc.get('value') if isinstance(doc, dict) else None


def evaluate(path, setup_id, stock, *, source_session, known_by):
    """Return FIRED, NO_SIGNAL, SUPPRESSED or UNAVAILABLE and an optional Signal."""
    provenance = None
    def unavailable(reason):
        return {'status': 'UNAVAILABLE', 'reason': reason, 'signal': None, 'provenance': provenance}
    if setup_id in UNAVAILABLE:
        return unavailable(UNAVAILABLE[setup_id])
    try:
        snapshot = load(path, source_session=source_session, known_by=known_by)
    except ArchiveUnavailable as exc:
        return unavailable(str(exc))
    provenance = {k: snapshot[k] for k in ('source_session', 'recorded_at', 'mode', 'contains_post_market_session_context')}
    try:
        setup = teachers.get_setup(setup_id)
        from teachers.base import ArchWrap, MarketCtx, TagWrap
    except (KeyError, ImportError) as exc:
        return unavailable(f'setup unavailable: {exc}')
    if not isinstance(setup, (TagWrap, ArchWrap)):
        return unavailable('setup is not an archived wrapper')
    session = snapshot['source_session']
    dates = [str(d)[:10] for d in stock.dates]
    if not dates or dates[-1] != session or any(a >= b for a, b in zip(dates, dates[1:])):
        return unavailable('stock bars must be ordered and end exactly at source_session')
    if any(len(getattr(stock, k)) != len(dates) for k in ('o', 'h', 'l', 'c', 'v')):
        return unavailable('stock OHLCV lengths do not match dates')
    try:
        finite = all(np.isfinite(np.asarray(getattr(stock, k), dtype=float)).all() for k in ('o', 'h', 'l', 'c', 'v'))
    except (TypeError, ValueError):
        finite = False
    if not finite:
        return unavailable('stock OHLCV contains missing or nonfinite values')
    if stock.deliv is not None and len(stock.deliv) != len(dates):
        return unavailable('stock delivery length does not match dates')
    docs = snapshot['docs']
    router = _value(docs['market_state'], 'router', 'state')
    phase = _value(docs['market_state'], 'phase')
    if router not in ('EXPANDING', 'CHOPPY') or phase not in ('FLUSH', 'BOUNCE', 'FAILED_RALLY', 'TREND', 'ROTATION'):
        return unavailable('market router or phase unavailable')
    stocks = docs['setups'].get('stocks')
    candidates = docs['archetypes'].get('candidates')
    if not isinstance(stocks, dict) or not isinstance(candidates, list):
        return unavailable('setups.stocks or archetypes.candidates missing')
    tags, arch = {}, []
    if isinstance(setup, TagWrap):
        row = stocks.get(stock.sym)
        plans = row.get('plans') if isinstance(row, dict) else None
        plan = plans.get(setup.tag) if isinstance(plans, dict) else None
        if not isinstance(plan, dict):
            return unavailable(f'setups.stocks[{stock.sym}].plans[{setup.tag}] unavailable')
        tags = {setup.tag: plan}
        levels = (plan.get('pivot'), plan.get('stop'))
    else:
        arch = [c for c in candidates if isinstance(c, dict) and c.get('s') == stock.sym and c.get('archetype') == setup.archetype]
        if not arch:
            return unavailable(f'archetypes candidate {setup.archetype} for {stock.sym} unavailable')
        if any(not c.get('state') for c in arch):
            return unavailable('archetype candidate state missing')
        active = [c for c in arch if c['state'] not in ('INVALIDATED', 'EXPIRED')]
        if not active:
            return {'status': 'NO_SIGNAL', 'reason': 'all matching candidates are terminal', 'signal': None, 'provenance': provenance}
        candidate = active[0]
        trigger, stop = candidate.get('trigger'), candidate.get('stop')
        if not isinstance(trigger, dict) or not isinstance(stop, dict):
            return unavailable('archetype trigger or stop missing or invalid')
        levels = (trigger.get('price'), stop.get('price'))
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in levels) or not 0 < levels[1] < levels[0]:
        return unavailable('required trigger/pivot or stop missing or invalid')
    market = MarketCtx(router=router, phase=phase, days_since_flush=_value(docs['market_state'], 'days_since_flush'))
    if not setup.intended(market):
        return {'status': 'SUPPRESSED', 'reason': 'outside intended router/phase', 'signal': None, 'provenance': provenance}
    if setup_id == 'SAKATA_UNDERCUT_RALLY_TAG' and len(dates) < 37:
        return unavailable('strict undercut/rally needs at least 37 bars')
    safe_stock = dataclasses.replace(stock, tags=tags, arch=arch, fired={}, filing=None, adtv_cr=None)
    try:
        sig = setup.detect(safe_stock, market)
    except (IndexError, KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        return unavailable(f'wrapper context unavailable: {type(exc).__name__}: {exc}')
    return {'status': 'FIRED' if sig is not None else 'NO_SIGNAL', 'reason': None, 'signal': sig, 'provenance': provenance}


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description='Capture immutable exact-session wrapper sources')
    parser.add_argument('--source-session', required=True)
    parser.add_argument('--known-by', required=True, help='ISO timestamp with timezone; capture must finish by this cutoff')
    parser.add_argument('--setups', required=True)
    parser.add_argument('--archetypes', required=True)
    parser.add_argument('--market-state', required=True)
    parser.add_argument('--directory', required=True)
    parser.add_argument('--mode', choices=('strict_session', 'forward_snapshot'), default='strict_session')
    args = parser.parse_args(argv)
    try:
        result = capture(args.source_session, paths={'setups': args.setups, 'archetypes': args.archetypes,
                                                    'market_state': args.market_state},
                         directory=args.directory, known_by=args.known_by, mode=args.mode)
    except ArchiveUnavailable as exc:
        print(json.dumps({'status': 'UNAVAILABLE', 'reason': str(exc)}))
        return 1
    print(json.dumps(result))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())

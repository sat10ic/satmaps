"""Serial, checkpointed FAO archive backfill; no-file dates are not observations."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import time
from pathlib import Path

from . import feedlib as fl
from .nse_http import FeedFetchError, default_client
from .participant_oi import parse_participant_csv, url_for, weekdays


def coverage(rows, since=2012, until=2026):
    return {str(y): len({r['date'] for r in rows if r['date'].startswith(str(y))})
            for y in range(since, until + 1)}


def run(since, until, *, out_dir=fl.OUT_DIR, client=None, minutes=60, retry_dates=(), sessions_only=False):
    out_dir = Path(out_dir)
    client = client or default_client(timeout=15, retries=1)
    path = out_dir / 'participant_oi.jsonl'
    cursor_path = out_dir / 'participant_oi_backfill.cursor.json'
    rows = fl.read_jsonl(path)
    held = {}
    for r in rows:
        held.setdefault(r['date'], set()).add(r['participant'])
    done = {d for d, parts in held.items() if {'fii', 'dii', 'pro', 'client'} <= parts}
    cursor = fl.read_json(cursor_path) or {}
    no_file = set(cursor.get('no_file', []))
    retry_dates = set(retry_dates)
    done -= retry_dates
    no_file -= retry_dates
    # Include observed special Saturday/Sunday sessions, not merely weekdays.
    known_sessions = {
        fl.parse_date(r['date']) for r in fl.read_jsonl(out_dir / 'index_history.jsonl')
        if r.get('index') == 'NIFTY 50' and fl.parse_date(r.get('date')) is not None
        and since <= fl.parse_date(r['date']) <= until}
    days = sorted(set(weekdays(since, until)) | known_sessions)
    turnover_sessions = {r['date'] for r in fl.read_jsonl(out_dir / 'nse_cash_turnover.jsonl')
                         if str(since) <= r['date'] <= str(until)}
    if sessions_only:
        days = sorted({dt.date.fromisoformat(d) for d in turnover_sessions | retry_dates})
    deadline = time.monotonic() + min(60, max(0, minutes)) * 60
    errors, added, attempted, consecutive_errors = [], 0, 0, 0
    for day in days:
        ds = day.isoformat()
        if ds in done or ds in no_file:
            continue
        # Reserve time for the bounded retry budget, serialization and checkpoint.
        if time.monotonic() + 100 >= deadline:
            break
        attempted += 1
        try:
            raw = client.get_bytes(url_for(day), cache=ds not in retry_dates, cache_ttl=30 * 86400)
            parsed = parse_participant_csv(raw.decode('utf-8-sig'), day, url_for(day))
            if parsed['title_date'] != day:
                raise FeedFetchError(f'title date {parsed["title_date"]} differs from requested session', url=url_for(day))
            if not {'fii', 'dii', 'pro', 'client'} <= {r['participant'] for r in parsed['rows']}:
                raise FeedFetchError('participant file incomplete', url=url_for(day))
            fresh = parsed['rows']
            # Preserve official published values, as the existing daily feed does.
            # An option-total discrepancy must not erase valid index-futures data.
            for r in fresh:
                r['validation_status'] = 'PARTIAL' if parsed['sum_mismatches'] else 'OK'
                r['validation_issues'] = parsed['sum_mismatches']
                bad_index = [issue for issue in parsed['sum_mismatches'] if issue.startswith(('future_index_long:', 'future_index_short:'))]
                r['idx_fut_validation'] = 'NOT-COVERED' if bad_index else 'OK'
                if bad_index:
                    r['idx_fut_validation_reason'] = '; '.join(bad_index)
            fl.stamp_pit(fresh, key=lambda r: (r['date'], r['participant']))
            rows = [r for r in rows if r['date'] != ds] + fresh
            fl.write_jsonl_atomic(path, sorted(rows, key=lambda r: (r['date'], r['participant'])))
            done.add(ds)
            added += 1
            consecutive_errors = 0
        except (FeedFetchError, UnicodeError, csv.Error, ValueError) as exc:
            if getattr(exc, 'status', None) == 404:
                no_file.add(ds)
                consecutive_errors = 0
            else:
                errors.append(f'{ds}: {exc}')
                consecutive_errors += 1
        fl.write_json_atomic(cursor_path, {'last_attempt': ds, 'no_file': sorted(no_file),
                                           'errors': errors[-10:], 'updated': fl.now_ist().isoformat()})
        # Avoid hammering an unavailable archive; transient failures remain retryable.
        if consecutive_errors >= 3:
            break
    pending = [d.isoformat() for d in days
               if d.isoformat() not in done | no_file]
    missing_known = sorted(d.isoformat() for d in known_sessions if d.isoformat() not in done)
    quality_sessions = sorted({r['date'] for r in rows if r.get('validation_status') == 'PARTIAL'})
    meta = {'feed': 'participant_oi_backfill', 'row_count': len(rows),
            'status': 'PARTIAL' if pending or missing_known or quality_sessions else 'OK', 'since': str(since), 'until': str(until),
            'sessions_added': added, 'attempted': attempted, 'pending_weekdays': len(pending),
            'next_pending': pending[0] if pending else None, 'coverage_by_year': coverage(rows),
            'no_file_days': len(no_file), 'errors': errors, 'asof': max(done, default=None),
            'reason': '404 means unavailable archive/holiday, not a verified exchange calendar'}
    meta['session_calendar'] = 'weekdays plus all observed NIFTY 50 sessions, including special weekends'
    meta['missing_known_sessions'] = missing_known
    meta['expected_known_sessions'] = len(known_sessions)
    meta['source_quality_sessions'] = quality_sessions
    meta['invalid_index_futures_sessions'] = sorted({r['date'] for r in rows if r.get('idx_fut_validation') == 'NOT-COVERED'})
    meta['missing_turnover_sessions'] = sorted(turnover_sessions - done)
    meta['refetched_dates'] = sorted(retry_dates)
    fl.write_json_atomic(out_dir / 'participant_oi_backfill.meta.json', meta)
    return meta


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--since', default='2012-01-02')
    ap.add_argument('--until', default='2026-10-31')
    ap.add_argument('--minutes', type=float, default=60)
    ap.add_argument('--out-dir', type=Path, default=fl.OUT_DIR)
    ap.add_argument('--retry-invalid', action='store_true')
    ap.add_argument('--sessions-only', action='store_true')
    a = ap.parse_args()
    retries = {r['date'] for r in fl.read_jsonl(a.out_dir / 'participant_oi.jsonl')
               if r.get('idx_fut_validation') == 'NOT-COVERED' or r.get('validation_status') == 'PARTIAL'} if a.retry_invalid else set()
    # Retry known missing dates even when an earlier request returned 404.
    if a.sessions_only:
        held = {r['date'] for r in fl.read_jsonl(a.out_dir / 'participant_oi.jsonl')}
        retries |= {r['date'] for r in fl.read_jsonl(a.out_dir / 'nse_cash_turnover.jsonl')
                    if a.since <= r['date'] <= a.until and r['date'] not in held}
    fl.print_meta(run(dt.date.fromisoformat(a.since), dt.date.fromisoformat(a.until),
                      out_dir=a.out_dir, minutes=a.minutes, retry_dates=retries, sessions_only=a.sessions_only))


if __name__ == '__main__':
    main()

# tools/ingest_ep_earnings.py - deterministic Earnings Pulse (earningspulse.ai) filing ingest.
# PHASE 2b, data-only slice. Attribution-ID: attr-satmaps-ep-ingest-20260920-160
#
# Source : indicators/90_reference/EP.txt - a raw Next.js RSC payload snapshot of the
#          earningspulse.ai page for the declared capture window (2026-07-01..2026-09-21).
# Output : design/data/ep_earnings.jsonl  - one filing per line, only non-empty fields kept;
#          design/data/ep_earnings.meta.json - provenance + counts.
#
# Third-party facts (Earnings Pulse). Absent field -> omitted, never defaulted, never invented.
# Nothing in here is a trigger; the ledger discipline is unchanged.
#
# Recipe (proven against the dump): unescape \" -> " once, then every object literal carrying
# "eps_yoy" is one filing record. Dedupe by (symbol, quarter_label, filing_day) keeping the
# max event_ts. Deterministic: fixed sort, LF-only writes, captured_at from the source mtime
# (no wall clock), so two runs are byte-identical.
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

ATTRIBUTION_ID = 'attr-satmaps-ep-ingest-20260920-160'
SRC = ROOT / 'indicators' / '90_reference' / 'EP.txt'
OUT_JSONL = ROOT / 'design' / 'data' / 'ep_earnings.jsonl'
OUT_META = ROOT / 'design' / 'data' / 'ep_earnings.meta.json'

CAPTURED_AT_WINDOW = '2026-07-01..2026-09-21'
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

RECORD_RX = re.compile(r'\{[^{}]{0,3000}?"eps_yoy"[^{}]{0,3000}?\}')

# Empty in the dump (locked / client-side): listed in the meta note so nobody claims them later.
EMPTY_IN_DUMP = [
    'eps_estimate', 'eps_actual', 'eps_surprise_pct', 'actual_eps', 'actual_surprise_pct',
    'eps_forecast', 'estimates_detail', 'brief_quality',
    'rev_estimate', 'rev_actual', 'rev_surprise_pct',
    'opportunity_rating', 'opportunity_score', 'pct_move', 'time_slot',
]
# Always-null in the dump even though the key rides on every record (dropped by slim()).
DROP_ALWAYS_EMPTY = set(EMPTY_IN_DUMP)


def is_empty(value):
    """A field is empty when the dump carried no fact: None, '', blank, [], {}.
    False and 0 are FACTS (e.g. ed_low_broken=false) and are kept."""
    if value is None:
        return True
    if isinstance(value, str):
        return not value.strip()
    if isinstance(value, (list, dict)):
        return not value
    return False


def slim(row):
    """Keep only non-empty fields, in the dump's own key order (deterministic)."""
    return {k: v for k, v in row.items() if not is_empty(v)}


def extract_raw_rows(text):
    """Unescape the RSC payload once, then pull every eps_yoy-bearing object literal."""
    rows = []
    for match in RECORD_RX.findall(text.replace('\\"', '"')):
        try:
            obj = json.loads(match)
        except ValueError:
            continue                      # not a record literal - skip, never guess
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def _event_ts(row):
    try:
        return float(row.get('event_ts'))
    except (TypeError, ValueError):
        return float('-inf')


def dedupe_rows(rows):
    """One row per (symbol, quarter_label, filing_day), keeping the max event_ts."""
    best = {}
    for row in rows:
        key = (row.get('symbol') or '', row.get('quarter_label') or '', row.get('filing_day') or '')
        prev = best.get(key)
        if prev is None or _event_ts(row) > _event_ts(prev):
            best[key] = row
    return list(best.values())


def _sort_key(row):
    return (row.get('filing_day') or '', row.get('symbol') or '', row.get('quarter_label') or '')


def build_rows(src=SRC):
    """Parse -> dedupe -> slim -> sort. Pure; same source bytes give the same rows."""
    text = Path(src).read_text(encoding='utf-8', errors='replace')
    rows = dedupe_rows(extract_raw_rows(text))
    return [slim(r) for r in sorted(rows, key=_sort_key)]


def render_jsonl(rows):
    """Compact LF-only JSONL, non-ASCII kept readable, dump key order preserved."""
    return ''.join(json.dumps(r, ensure_ascii=False, separators=(',', ':')) + '\n' for r in rows)


def _captured_at(src=SRC):
    """Source snapshot time (mtime) fixed to IST - deterministic, never the wall clock."""
    ts = Path(src).stat().st_mtime
    return datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc) \
        .astimezone(IST).replace(microsecond=0).isoformat()


def build_meta(rows, src=SRC):
    src = Path(src)
    days = [r['filing_day'] for r in rows if r.get('filing_day')]
    return {
        'attribution_id': ATTRIBUTION_ID,
        'source': 'earningspulse.ai page dump (raw Next.js RSC payload)',
        'source_path': src.relative_to(ROOT).as_posix(),
        'source_sha256': hashlib.sha256(src.read_bytes()).hexdigest(),
        'source_captured_at': _captured_at(src),
        'captured_at': _captured_at(src),
        'window': CAPTURED_AT_WINDOW,
        'filing_day_span': '%s..%s' % (min(days), max(days)) if days else None,
        'row_count': len(rows),
        'symbol_count': len({r.get('symbol') for r in rows if r.get('symbol')}),
        'sort': ['filing_day', 'symbol', 'quarter_label'],
        'dedupe_key': ['symbol', 'quarter_label', 'filing_day'],
        'note': ('third-party facts (Earnings Pulse, NSE/BSE filings). estimates and surprise '
                 'fields are empty in the dump (%s) and are omitted per row, never defaulted; an '
                 'absent field is an omission with a reason, not a zero. Data-only slice: no UI, no '
                 'prototype files; nothing here is a trigger.' % ', '.join(EMPTY_IN_DUMP)),
    }


def write_outputs(rows, jsonl_path=OUT_JSONL, meta_path=OUT_META, src=SRC):
    jsonl_path, meta_path = Path(jsonl_path), Path(meta_path)
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    meta_path.parent.mkdir(parents=True, exist_ok=True)
    jsonl_path.write_text(render_jsonl(rows), encoding='utf-8', newline='\n')
    meta_path.write_text(json.dumps(build_meta(rows, src), ensure_ascii=False, indent=1) + '\n',
                         encoding='utf-8', newline='\n')
    return jsonl_path, meta_path


def main():
    rows = build_rows()
    jsonl_path, meta_path = write_outputs(rows)
    body = jsonl_path.read_bytes()
    days = [r['filing_day'] for r in rows if r.get('filing_day')]
    print('EP ingest - %s' % ATTRIBUTION_ID)
    print('  source     : %s (%s)' % (SRC.relative_to(ROOT).as_posix(), _captured_at()))
    print('  rows       : %d filings, %d symbols, window %s'
          % (len(rows), len({r['symbol'] for r in rows if r.get('symbol')}),
             '%s..%s' % (min(days), max(days)) if days else 'EMPTY'))
    print('  wrote      : %s (%d bytes, sha256 %s)'
          % (jsonl_path.relative_to(ROOT).as_posix(), len(body), hashlib.sha256(body).hexdigest()[:16]))
    print('  wrote      : %s' % meta_path.relative_to(ROOT).as_posix())
    baf = [r for r in rows if r.get('symbol') == 'BAFNAPH']
    if baf:
        print('  BAFNAPH    : %s' % json.dumps(baf[0], ensure_ascii=False, separators=(',', ':'))[:400])
    else:
        print('  BAFNAPH    : absent from this dump')
    return 0


if __name__ == '__main__':
    sys.exit(main())

# tools/test_ep_ingest.py - fixtures + acceptance for tools/ingest_ep_earnings.py
# PHASE 2b (TDD): this file is written and run BEFORE the implementation exists.
# Attribution-ID: attr-satmaps-ep-ingest-20260920-160
#
# Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/test_ep_ingest.py
# RED  : ImportError - tools/ingest_ep_earnings.py absent.
# GREEN: all checks pass; the emitted artifacts are byte-reproducible.
#
# Third-party facts (Earnings Pulse). Nothing here is a trigger.
import hashlib
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import ingest_ep_earnings as ep   # <- RED: module does not exist yet

P = F = 0


def ok(cond, msg):
    global P, F
    print((' [PASS] ' if cond else ' [FAIL] ') + msg)
    P += bool(cond)
    F += (not cond)


# ---------------------------------------------------------------- fixtures ---

_ESCAPED = (
    '{"symbol":"ZZZ","company_name":"Zed Ltd","filing_day":"2026-07-01",'
    '"event_ts":1000,"eps_yoy":12,"revenue_yoy":5,"ed_low":10.5}'
)
# raw dump shape: the RSC payload carries escaped quotes and a non-record prefix
FIXTURE_TEXT = 'self.__next_f.push([1,"prefix \\" noise ' + _ESCAPED.replace('"', '\\"') + ' trailing"])\n'

fx_rows = ep.extract_raw_rows(FIXTURE_TEXT)
ok(len(fx_rows) == 1 and fx_rows[0].get('symbol') == 'ZZZ',
   'extract_raw_rows: escaped RSC fixture yields 1 parsed record (%d)' % len(fx_rows))

fx_dedup = ep.dedupe_rows([
    {'symbol': 'AAA', 'quarter_label': 'Q12027', 'filing_day': '2026-07-02', 'event_ts': 10, 'eps_yoy': 1},
    {'symbol': 'AAA', 'quarter_label': 'Q12027', 'filing_day': '2026-07-02', 'event_ts': 30, 'eps_yoy': 2},
    {'symbol': 'AAA', 'quarter_label': 'Q12027', 'filing_day': '2026-07-02', 'event_ts': 20, 'eps_yoy': 3},
    {'symbol': 'AAA', 'quarter_label': 'Q22027', 'filing_day': '2026-07-02', 'event_ts': 5, 'eps_yoy': 4},
])
ok(len(fx_dedup) == 2 and sorted(r['event_ts'] for r in fx_dedup) == [5, 30]
   and [r['eps_yoy'] for r in fx_dedup if r['event_ts'] == 30] == [2],
   'dedupe_rows: (symbol, quarter_label, filing_day) key keeps max event_ts (%s)'
   % [r['event_ts'] for r in fx_dedup])

fx_slim = ep.slim({'symbol': 'AAA', 'filing_day': '2026-07-02', 'a_none': None, 'b_empty': '',
                   'c_list': [], 'd_dict': {}, 'e_false': False, 'f_zero': 0, 'g_blank_ws': '   '})
ok(set(fx_slim) == {'symbol', 'filing_day', 'e_false', 'f_zero'},
   'slim: empty (None/"":[]/{}/blank) dropped, False/0 kept (%s)' % sorted(fx_slim))

ok(ep.CAPTURED_AT_WINDOW == '2026-07-01..2026-09-21',
   'module declares the capture window %s' % ep.CAPTURED_AT_WINDOW)

# --------------------------------------------------------------- real dump ---

ROWS = ep.build_rows()
ok(len(ROWS) == 1985, 'dump yields exactly 1985 deduped filing rows (%d)' % len(ROWS))

missing_id = [r for r in ROWS if not (isinstance(r.get('symbol'), str) and r['symbol']
                                      and isinstance(r.get('filing_day'), str) and r['filing_day'])]
ok(not missing_id, 'every row carries a non-empty symbol + filing_day (%d offenders)' % len(missing_id))

baf = [r for r in ROWS if r.get('symbol') == 'BAFNAPH']
ok(len(baf) == 1 and baf[0]['filing_day'] == '2026-08-11',
   "BAFNAPH.filing_day == '2026-08-11' (%s)" % [r['filing_day'] for r in baf])

def nn(key):
    return sum(1 for r in ROWS if r.get(key) not in (None, '', [], {}))

for key, floor in (('revenue_yoy', 1900), ('ed_low', 1850), ('post_earnings_pct', 1900)):
    c = nn(key)
    ok(c >= floor, 'non-null %s == %d (floor %d)' % (key, c, floor))

days = sorted(r['filing_day'] for r in ROWS)
ok(days[0] == '2026-07-01' and days[-1] == '2026-09-21',
   'window covered by filings == 2026-07-01..2026-09-21 (%s..%s)' % (days[0], days[-1]))

def is_empty(v):
    return v is None or v == '' or v == [] or v == {} or (isinstance(v, str) and not v.strip())

empty_vals = sum(1 for r in ROWS for v in r.values() if is_empty(v))
ok(empty_vals == 0, 'no empty value survives into a row (only non-empty fields kept, %d offenders)' % empty_vals)

ALWAYS_EMPTY = ('eps_estimate', 'eps_actual', 'eps_surprise_pct', 'actual_eps', 'actual_surprise_pct',
                'eps_forecast', 'rev_estimate', 'rev_actual', 'rev_surprise_pct', 'opportunity_rating',
                'opportunity_score', 'pct_move', 'time_slot', 'estimates_detail', 'brief_quality')
claimed = sorted({k for r in ROWS for k in ALWAYS_EMPTY if k in r})
ok(not claimed, 'empty-in-dump fields are never emitted as keys (%s)' % claimed)

keys = [(r['filing_day'], r.get('symbol'), r.get('quarter_label')) for r in ROWS]
ok(keys == sorted(keys), 'rows sorted by (filing_day, symbol, quarter_label)')
ok(len(set(keys)) == len(keys),
   'sort key is a total order (dedupe left no duplicate (symbol, quarter_label, filing_day))')

# --------------------------------------------------------------- artifacts ---

jsonl_path = ep.OUT_JSONL
meta_path = ep.OUT_META
body = ep.render_jsonl(ROWS)
want = hashlib.sha256(body.encode('utf-8')).hexdigest()

ok(jsonl_path.exists(), 'artifact exists: %s' % jsonl_path.name)
if jsonl_path.exists():
    disk = jsonl_path.read_bytes()
    ok(hashlib.sha256(disk).hexdigest() == want,
       'on-disk jsonl == in-memory render (sha256 %s)' % want[:12])
    ok(b'\r' not in disk and disk.endswith(b'\n'), 'jsonl is LF-only and newline-terminated')
    lines = disk.decode('utf-8').splitlines()
    ok(len(lines) == 1985 and all(json.loads(l) for l in lines),
       'jsonl holds 1985 parseable JSON lines (%d)' % len(lines))

ok(meta_path.exists(), 'artifact exists: %s' % meta_path.name)
if meta_path.exists():
    meta = json.loads(meta_path.read_text(encoding='utf-8'))
    need = ('attribution_id', 'source', 'window', 'row_count', 'captured_at', 'note')
    ok(all(k in meta for k in need), 'meta carries %s' % (', '.join(need),))
    ok(meta.get('attribution_id') == 'attr-satmaps-ep-ingest-20260920-160',
       'meta attribution_id == attr-satmaps-ep-ingest-20260920-160')
    ok(meta.get('window') == ep.CAPTURED_AT_WINDOW and meta.get('row_count') == 1985,
       'meta window/row_count match the payload (%s / %s)' % (meta.get('window'), meta.get('row_count')))
    ok('estimate' in meta.get('note', '') and 'third-party' in meta.get('note', ''),
       'meta note records third-party provenance + empty estimates')

# determinism: same rows -> same bytes, twice, and the real artifacts are that render
with tempfile.TemporaryDirectory() as td:
    a = Path(td) / 'a.jsonl'
    b = Path(td) / 'b.jsonl'
    w1 = ep.write_outputs(ROWS, jsonl_path=a, meta_path=Path(td) / 'a.meta.json')
    w2 = ep.write_outputs(ROWS, jsonl_path=b, meta_path=Path(td) / 'b.meta.json')
    ok(hashlib.sha256(a.read_bytes()).hexdigest() == hashlib.sha256(b.read_bytes()).hexdigest(),
       'double run is byte-identical (jsonl)')
    ok((Path(td) / 'a.meta.json').read_bytes() == (Path(td) / 'b.meta.json').read_bytes(),
       'double run is byte-identical (meta)')
    if jsonl_path.exists():
        ok(a.read_bytes() == jsonl_path.read_bytes(), 'checked-in jsonl is the deterministic render')
        ok(w1[0] == a and w2[0] == b, 'write_outputs honours an explicit output path')

print('\nEP INGEST: %d PASSED, %d FAILED' % (P, F))
sys.exit(1 if F else 0)

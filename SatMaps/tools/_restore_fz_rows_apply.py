"""Restore the 2026-09-25 focus-zone rows erased by the 4-stock build (DEC-019),
then recompute zoneDay for the log's newest session's rows on the restored basis.

Idempotent. Writes tmp + os.replace. NEVER invents trigger/stop/target: levels come
from the pre-spec 09-25 artifact's OWN planPivot/planStop/planTarget for the zone's
three names (fzZone.names), and zoneDay is the builder's own arithmetic
(prior-days count + 1) over the surviving rows.

Proof the rows existed (recorded here so the reasoning survives):
  the pre-spec artifact's fzZone.header carries "replaced": 3 for its 09-25 write,
  and the 09-29 log's 09-28 rows carried zoneDay 2 for SUNDRMFAST — both impossible
  without the 09-25 rows. The erasure happened at 02:31:12 (log mtime).
"""
import io
import json
import os
import pathlib
import shutil

LOG = pathlib.Path('design/data/focus_zone_log.jsonl')
BAK = pathlib.Path('design/data/focus_zone_log.bak_20260929_post_incident.jsonl')
ART = 'market_map_preview_signal_pre_spec_20260929.html'
SYMS = ('DIVGIITTS', 'SUNDRMFAST', 'COFORGE')   # the artifact's fzZone.names, 09-25
DAY = '2026-09-25'

# ---- 1) decode the artifact levels -------------------------------------------------
src = io.open(ART, encoding='utf-8').read()
anchor = 'const DATA = window.DATA = '
i = src.index(anchor) + len(anchor)
d, instr, esc, j = 0, False, False, i
BS = chr(92)
while j < len(src):
    ch = src[j]
    if instr:
        if esc:
            esc = False
        elif ch == BS:
            esc = True
        elif ch == '"':
            instr = False
    else:
        if ch == '"':
            instr = True
        elif ch == '{':
            d += 1
        elif ch == '}':
            d -= 1
            if d == 0:
                j += 1
                break
    j += 1
D = json.loads(src[i:j])
cols = D['rows']['cols']
xi = {c: n for n, c in enumerate(cols)}
levels = {}
for r in D['rows']['data']:
    s = r[xi['s']]
    if s in SYMS:
        levels[s] = (r[xi['planPivot']], r[xi['planStop']], r[xi['planTarget']])
missing = [s for s in SYMS if s not in levels]
if missing:
    raise SystemExit('artifact carries no plan levels for: %s' % missing)

# ---- 2) read the log ---------------------------------------------------------------
rows = [json.loads(line) for line in io.open(LOG, encoding='utf-8') if line.strip()]
if not BAK.exists():
    shutil.copy(LOG, BAK)

# ---- 3) build the restored rows (idempotent) ---------------------------------------
existing_keys = {(str(r['date'])[:10], str(r['sym'])) for r in rows}
kept_counts = {}
for r in rows:
    if str(r['date'])[:10] != DAY:
        kept_counts[str(r['sym'])] = kept_counts.get(str(r['sym']), 0) + 1
new = []
for sym in SYMS:
    if (DAY, sym) in existing_keys:
        continue
    piv, stop, tgt = levels[sym]
    new.append({
        'date': DAY, 'sym': sym, 'cohort': 'Delayed EP',
        'status': 'restored — original status string not recorded in any surviving source',
        'trigger': piv, 'stop': stop, 'target': tgt,
        'zoneDay': kept_counts.get(sym, 0) + 1,
        'triggered': None, 'triggeredDate': None, 'stopped': None, 'stoppedDate': None,
        'r5': None, 'r10': None,
        'restored': 'DEC-019 2026-09-29: erased by the 4-stock degenerate build at '
                    '02:31:12; trigger/stop/target from '
                    'market_map_preview_signal_pre_spec_20260929.html plan levels; '
                    'zoneDay by arithmetic on surviving rows.',
    })

# insert chronologically (after the last row whose date <= DAY)
if new:
    idx = 0
    for k, r in enumerate(rows):
        if str(r['date'])[:10] <= DAY:
            idx = k + 1
    rows = rows[:idx] + new + rows[idx:]

# ---- 4) recompute zoneDay for the newest session's rows on the restored basis ------
dates = sorted({str(r['date'])[:10] for r in rows})
newest = dates[-1]
fixes = []
if newest != DAY:
    prior = {}
    for r in rows:
        if str(r['date'])[:10] != newest:
            prior[str(r['sym'])] = prior.get(str(r['sym']), 0) + 1
    for r in rows:
        if str(r['date'])[:10] == newest and 'restored' not in r:
            want = prior.get(str(r['sym']), 0) + 1
            if r.get('zoneDay') != want:
                fixes.append((r['sym'], r.get('zoneDay'), want))
                r['zoneDay'] = want

# ---- 5) write ----------------------------------------------------------------------
tmp = LOG.with_suffix('.jsonl.tmp')
with io.open(tmp, 'w', encoding='utf-8', newline='\n') as f:
    for r in rows:
        f.write(json.dumps(r, separators=(',', ':'), ensure_ascii=False) + '\n')
os.replace(tmp, LOG)

print('restored rows added:', [r['sym'] for r in new] or '(already present)')
print('newest session:', newest, '| zoneDay fixes:', fixes or 'none')
print('log rows now:', len(rows))

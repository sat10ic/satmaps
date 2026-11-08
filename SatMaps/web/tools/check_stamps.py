"""Fails (exit 1) when any web/ data file is unstamped, from another run, or not at the expected trading day."""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import stamps
D = os.path.join(os.path.dirname(H), 'public', 'data')
fr = stamps.read_freshness(D); bad = []
if not fr: print('freshness.json missing'); sys.exit(1)
E, rid = fr['expected'], fr['run_id']
if fr.get('status') != 'OK': bad.append(f"freshness status {fr.get('status')}: {fr.get('error')}")
for f, (_, _, frozen) in stamps.FILES.items():
    p = os.path.join(D, f)
    if not os.path.exists(p): bad.append(f'{f}: missing'); continue
    m = (json.load(open(p, encoding='utf-8')) or {}).get('_meta')
    if not m: bad.append(f'{f}: no _meta'); continue
    if m.get('run_id') != rid: bad.append(f"{f}: run_id {m.get('run_id')} != {rid}")
    if not frozen and m.get('as_of') != E: bad.append(f"{f}: as_of {m.get('as_of')} != {E}")
    if not frozen and not m.get('built_at'): bad.append(f'{f}: no built_at')
    if frozen and not m.get('frozen'): bad.append(f'{f}: frozen file not marked frozen')
for sd in stamps.SERIES:
    p = os.path.join(D, sd, '_meta.json')
    if os.path.isdir(os.path.join(D, sd)):
        m = json.load(open(p)) if os.path.exists(p) else {}
        if m.get('run_id') != rid or m.get('as_of') != E: bad.append(f'{sd}/_meta.json: {m.get("as_of")} {m.get("run_id")}')
for sc, s in fr['screens'].items():
    if not s['frozen'] and s['as_of'] != E: bad.append(f"screen {sc}: {s['as_of']} != {E}")
print('\n'.join(bad) if bad else f'stamps OK: every live file and screen at {E} (run {rid})')
sys.exit(1 if bad else 0)

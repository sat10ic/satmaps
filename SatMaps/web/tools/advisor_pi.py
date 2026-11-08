"""Ask Pi for a nuance on every Ready and Watch plan, using the last sessions as a chart strip.

SatMaps does not read Pi's auth file. The engine still owns the Focus list. A note is not a new list
and must not add a name, a price, a stop, or a target.
Usage: python web/tools/advisor_pi.py
"""
import json, os, subprocess, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H); DATA = os.path.join(WEB, 'public', 'data')
WIDE = os.path.join(H, '.bhav_wide'); OUT = os.path.join(DATA, 'advisor.json')
MODEL = os.environ.get('SATMAPS_PI_MODEL') or 'xai/grok-4.7'
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))) if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path else None  # fable: safe_path interpreters skip the script dir
from atomic_io import write_json_atomic
PI = os.environ.get('SATMAPS_PI') or (r'C:\Users\satta\AppData\Roaming\npm\pi.cmd' if os.name == 'nt' else 'pi')
BATCH = 18

PROMPT = (
    "Read the JSON on stdin. You are the SatMaps advisor for that session only. "
    "Each card is Ready or Watch. The numbers are distances, not new prices. "
    "chartVsTrigger is the last closes in normal days from the trigger. 0 is the trigger. Negative is below it. "
    "vol is volume versus the prior 20 sessions. 1 is usual. "
    "closeInRange is 0 at the low and 1 at the high. "
    "Use only these facts. Do not invent a name, a price, a stop, or a target. Do not write a rupee price. "
    "Write Simplified Technical English. One idea in each sentence. Use short words. "
    "Write a note only when the chart shows a trap or an edge that the engine note does not already say. "
    "If the chart agrees with the engine, omit that symbol. "
    "Return JSON only. No markdown. "
    "Shape: {\"notes\": {\"SYMBOL\": \"two short sentences\"}}. This is not an order."
)

def chart_strip(names):
    meta = json.load(open(os.path.join(WIDE, 'meta.json'), encoding='utf-8'))
    dates, syms = meta['dates'], meta['symbols']
    si = {s: i for i, s in enumerate(syms)}
    want = [s for s in names if s in si]
    if not want: return {}
    idx = np.array([si[s] for s in want])
    n, m, rows = len(dates), len(syms), 40
    def tail(field):
        mm = np.memmap(os.path.join(WIDE, field + '.dat'), dtype='float64', mode='r', shape=(n, m))
        return np.array(mm[-rows:, idx])
    O, H, L, C, V = (tail(k) for k in ('open', 'high', 'low', 'close', 'volume'))
    out = {}
    for j, s in enumerate(want):
        c, h, l, v = C[:, j], H[:, j], L[:, j], V[:, j]
        ok = np.isfinite(c)
        if ok.sum() < 8: continue
        c, h, l, v = c[ok], h[ok], l[ok], v[ok]
        out[s] = dict(c=c, h=h, l=l, v=v)
    return out

def facts_for(x, bars):
    if not bars: return None
    P = x.get('plan') or {}
    piv, adr = P.get('pivot'), x.get('adr') or 0
    c, h, l, v = bars['c'], bars['h'], bars['l'], bars['v']
    if not piv or not adr: return None
    vs = [round(float((c[-i] - piv) / piv * 100 / adr), 2) for i in range(min(12, len(c)), 0, -1)]
    base = v[-25:-5] if len(v) >= 25 else v[:-5]
    usual = float(np.nanmean(base)) if len(base) else 0
    vol = [round(float(v[-i] / usual), 2) if usual else None for i in range(min(8, len(v)), 0, -1)]
    rng = float(h[-1] - l[-1])
    loc = round(float((c[-1] - l[-1]) / rng), 2) if rng else None
    r5 = float(np.nanmax(h[-5:]) - np.nanmin(l[-5:])) if len(c) >= 5 else None
    r15 = float(np.nanmax(h[-20:-5]) - np.nanmin(l[-20:-5])) if len(c) >= 20 else None
    return dict(
        s=x['s'], light=x.get('light'), status=x.get('status'), theme=x.get('th'),
        stopDays=P.get('stopAdr'), engineNote=x.get('statusNote'),
        closeVsTrigger=round(float((c[-1] - piv) / piv * 100 / adr), 2),
        closeVsStop=round(float((c[-1] - P['stop']) / piv * 100 / adr), 2) if P.get('stop') else None,
        chartVsTrigger=vs, vol=vol, closeInRange=loc,
        rangeShrink=round(r5 / r15, 2) if r5 and r15 else None)

def names_of(S):
    rows = []
    for s, x in (S.get('stocks') or {}).items():
        if x.get('light') in ('READY', 'WATCH') and x.get('plan'): rows.append(x)
    rows.sort(key=lambda x: (0 if x['light'] == 'READY' else 1, -(x.get('plan') or {}).get('rr') or 0))
    return rows

def ask(batch, verdict):
    body = dict(verdict=verdict, cards=batch)
    return subprocess.run(
        [PI, '--print', '--no-session', '--model', MODEL, '--exclude-tools', '*', PROMPT],
        input=json.dumps(body), capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=200)

def parse(text):
    t = (text or '').strip()
    if t.startswith('```'): t = t.split('\n', 1)[-1].rsplit('```', 1)[0]
    i, j = t.find('{'), t.rfind('}')
    if i < 0 or j < i: return None
    try: return json.loads(t[i:j + 1])
    except json.JSONDecodeError: return None

def main():
    S = json.load(open(os.path.join(DATA, 'setups.json'), encoding='utf-8'))
    rows = names_of(S)
    bars = chart_strip([x['s'] for x in rows])
    cards = [f for x in rows if (f := facts_for(x, bars.get(x['s']) or {})) ]
    allowed = {c['s'] for c in cards}
    notes, failed = {}, 0
    verdict = S.get('verdict')
    batches = [cards[i:i + BATCH] for i in range(0, len(cards), BATCH)] or [[]]
    for i, batch in enumerate(batches, 1):
        if not batch: continue
        print(f'batch {i}/{len(batches)} {len(batch)}', flush=True)
        try:
            p = ask(batch, verdict)
        except Exception as e:
            failed += 1; print('batch failed', e, flush=True); continue
        got = parse(p.stdout)
        if not got:
            failed += 1; print('no json', (p.stderr or '')[-180:], flush=True); continue
        for s, t in (got.get('notes') or {}).items():
            if s in allowed and isinstance(t, str) and t.strip(): notes[s] = t.strip()[:240]
    ready = sum(1 for c in cards if c['light'] == 'READY')
    watch = sum(1 for c in cards if c['light'] == 'WATCH')
    write_json_atomic(OUT, dict(connected=bool(notes) or failed == 0, runner='pi', model=MODEL, session=S.get('session'),
                                read=dict(ready=ready, watch=watch, noted=len(notes), batches=len(batches), failed=failed),
                                notes=notes, error=None if not failed else f'{failed} batch(es) failed', uncalibrated=True),
                      ensure_ascii=False, indent=1)
    print('advisor', len(notes), 'notes on', len(cards), 'plans', failed, 'failed')
    return 0 if notes or not cards else 1

if __name__ == '__main__':
    sys.exit(main())

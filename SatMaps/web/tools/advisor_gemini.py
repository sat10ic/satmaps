"""Local Gemini call for the SatMaps advisor. The key never leaves this process.

A Gemini chat subscription (gemini.google.com) is not an API login. Put an API key
from the same Google account in web/.env as GEMINI_API_KEY. This script reads that
file or the environment, calls the Gemini API, and writes public/data/advisor.json.
It does not print the key. A missing key writes connected:false and exits 0.
"""
import json, os, sys, urllib.request, urllib.error
H = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H); DATA = os.path.join(WEB, 'public', 'data')
OUT = os.path.join(DATA, 'advisor.json')
MODEL = os.environ.get('GEMINI_MODEL') or 'gemini-2.5-flash'
import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))) if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path else None  # fable: safe_path interpreters skip the script dir
from atomic_io import write_json_atomic

def _env_file(path):
    if not os.path.exists(path): return {}
    out = {}
    for line in open(path, encoding='utf-8'):
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line: continue
        k, v = line.split('=', 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out

def key():
    k = (os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY') or '').strip()
    if k: return k
    for p in (os.path.join(WEB, '.env'), os.path.join(os.path.dirname(WEB), '.env')):
        k = _env_file(p).get('GEMINI_API_KEY') or _env_file(p).get('GOOGLE_API_KEY') or ''
        if k.strip(): return k.strip()
    return ''

def pack():
    S = json.load(open(os.path.join(DATA, 'setups.json'), encoding='utf-8'))
    R = json.load(open(os.path.join(DATA, 'readings.json'), encoding='utf-8')) if os.path.exists(os.path.join(DATA, 'readings.json')) else {'stocks': {}, 'groups': {}}
    names = list(S.get('shortlist') or []) + list(S.get('watch') or [])
    cards = []
    allowed = set()
    for s in names:
        c = (S.get('cards') or {}).get(s) or {}
        rd = (R.get('stocks') or {}).get(s) or {}
        for n in (c.get('px'), (c.get('stop') or {}).get('px'), (c.get('plan') or {}).get('pivot'), (c.get('target') or {}).get('px'), c.get('rr'), (c.get('stop') or {}).get('adr')):
            if isinstance(n, (int, float)): allowed.add(round(float(n), 2))
        cards.append(dict(s=s, light=c.get('light'), status=c.get('status'), theme=c.get('th'), note=c.get('note'),
                          stopAdr=(c.get('stop') or {}).get('adr'), cap15=(c.get('stop') or {}).get('cap15'), rr=c.get('rr'),
                          tailwind=(rd.get('tailwind') or {}).get('why'), tq=(rd.get('tq') or {}).get('why'), kell=(rd.get('kell') or {}).get('on')))
    return S, dict(session=S.get('session'), verdict=S.get('verdict'), style=S.get('styleWords'), cards=cards), allowed, set(names)

def call(k, facts):
    body = json.dumps(dict(
        system_instruction=dict(parts=[dict(text=(
            "You are the SatMaps advisor. Cite only the JSON facts. Do not invent a symbol, a price, a stop, or a target. "
            "Do not output a buy order. Aggressive means: a Ready name with stopAdr at or under 1.5 is worth a limit at the engine trigger. "
            "Strict stop means: wider than 1.5 normal days, or sitting on the stop, is a trap — say so, do not widen the stop. "
            "Return JSON only: {\"market\": string, \"notes\": {symbol: one sentence}}. Uncalibrated. Not an order."
        ))]),
        contents=[dict(role='user', parts=[dict(text=json.dumps(facts, ensure_ascii=False))])]
    )).encode()
    req = urllib.request.Request(
        f'https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent',
        data=body, method='POST',
        headers={'Content-Type': 'application/json', 'x-goog-api-key': k})
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            raw = json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return None, f'Gemini refused the request (HTTP {e.code}). The key was not logged.'
    except Exception:
        return None, 'Gemini request failed. The key was not logged.'
    text = ''
    for p in (((raw.get('candidates') or [{}])[0].get('content') or {}).get('parts') or []):
        text += p.get('text') or ''
    text = text.strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[-1].rsplit('```', 1)[0]
    try:
        return json.loads(text), None
    except json.JSONDecodeError:
        return None, 'Gemini did not return a readable note.'

def main():
    if '--status' in sys.argv:
        print(json.dumps(dict(connected=bool(key()), model=MODEL)))
        return 0
    k = key()
    if not k:
        write_json_atomic(OUT, dict(connected=False, model=None, market=None, notes={},
                                    reason='No GEMINI_API_KEY in web/.env. A Gemini chat subscription is not an API login.'),
                          ensure_ascii=False, indent=1)
        print('advisor not connected')
        return 0
    S, facts, allowed, names = pack()
    got, err = call(k, facts)
    notes = {}
    if got:
        for s, t in (got.get('notes') or {}).items():
            if s not in names or not isinstance(t, str): continue
            notes[s] = t[:280]
    write_json_atomic(OUT, dict(connected=err is None, model=MODEL, session=S.get('session'), market=(got or {}).get('market'),
                                notes=notes, error=err, uncalibrated=True),
                      ensure_ascii=False, indent=1)
    print('advisor', 'ok' if not err else 'failed')
    return 0 if not err else 1

if __name__ == '__main__':
    sys.exit(main())

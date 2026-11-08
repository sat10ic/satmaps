import re, json, sys

text = open('market_map_2026-10-01.html', encoding='utf-8', errors='replace').read()
i = text.find('window.DATA = ')
print(repr(text[i:i+40]))
start = text.index('{', i)
depth = 0
instr = False
esc = False
BS = chr(92)
end = None
for j in range(start, len(text)):
    c = text[j]
    if instr:
        if esc:
            esc = False
        elif c == BS:
            esc = True
        elif c == '"':
            instr = False
        continue
    if c == '"':
        instr = True
    elif c == '{':
        depth += 1
    elif c == '}':
        depth -= 1
        if depth == 0:
            end = j + 1
            break
print('end at', end, repr(text[end:end+40]))
payload = json.loads(text[start:end])
print('top keys:', sorted(payload.keys()))
eb = payload.get('epBoard')
print('epBoard status:', eb and eb.get('status'))
print('epBoard counts:', json.dumps(eb.get('counts'), indent=1))
evs = eb.get('events') or []
print('n events', len(evs))
if evs:
    print('FIRST EVENT:')
    print(json.dumps(evs[0], indent=1))
    cand = [e for e in evs if e['state'] == 'candidate']
    print('candidates', len(cand))
    if cand:
        print('FIRST CANDIDATE:')
        print(json.dumps(cand[0], indent=1)[:1600])
    nonear = [e for e in evs if e['cause'] == 'non-earnings']
    print('non-earnings', len(nonear))
    if nonear:
        print('FIRST NON-EARNINGS:')
        print(json.dumps(nonear[0], indent=1)[:1600])
    # check filing-day-null / ts-null coverage
    ts_null = sum(1 for e in evs if not e['catalyst'].get('sourceEventTsMs'))
    fd_null = sum(1 for e in evs if not e['catalyst'].get('filingDay'))
    print('events with null ts:', ts_null, 'null filingDay:', fd_null)
    # epsYoy coverage
    eps = sum(1 for e in evs if isinstance(e.get('sourceStatus'), dict) and isinstance(e['sourceStatus'].get('epsYoy'), (int, float)))
    rev = sum(1 for e in evs if isinstance(e.get('sourceStatus'), dict) and isinstance(e['sourceStatus'].get('revYoy'), (int, float)))
    print('epsYoy present:', eps, 'revYoy present:', rev)
ft = eb.get('followThrough') or {}
print('followThrough status', ft.get('status'), 'episodes', len(ft.get('episodes') or []), 'counts', json.dumps(ft.get('counts') or {}, indent=1)[:600])
eps0 = (ft.get('episodes') or [])
if eps0:
    print('FIRST EPISODE keys:', sorted(eps0[0].keys()))
    print(json.dumps(eps0[0], indent=1)[:2000])

import re, json, sys

p = 'views/staging/s60_data_needed_20261004_hermes_sub01.html'
data = open(p, encoding='utf-8', errors='replace').read()
i = data.find('const DATA = window.DATA = ')
print('marker at', i)
j = data.find('{', i)
depth = 0
instr = False
esc = False
end = None
for k in range(j, len(data)):
    ch = data[k]
    if instr:
        if esc:
            esc = False
        elif ch == chr(92):
            esc = True
        elif ch == '"':
            instr = False
    else:
        if ch == '"':
            instr = True
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                end = k + 1
                break
print('json bytes', end - j)
payload = json.loads(data[j:end])
rad = payload.get('ipoRadar') or {}
print('ipoRadar keys:', list(rad.keys()))
print('session', rad.get('session'), 'cohort len', len(rad.get('cohort') or []), 'fresh len', len(rad.get('fresh') or []))
co = rad.get('cohort') or []
row = [r for r in co if r.get('symbol') == 'AEQUS']
row = row[0] if row else co[0]
print('ROW symbol:', row.get('symbol'))


def shape(o, depth=0, maxd=3):
    if isinstance(o, dict):
        return {k: shape(v, depth + 1, maxd) for k, v in list(o.items())[:40]} if depth < maxd else '...'
    if isinstance(o, list):
        return [shape(o[0], depth + 1, maxd)] if o and depth < maxd else ('list[%d]' % len(o))
    return type(o).__name__ + ':' + repr(o)[:60]


print(json.dumps(shape(row), indent=1)[:6000])

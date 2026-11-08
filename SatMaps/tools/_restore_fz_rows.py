"""Scratch (S-03/S-05 prep, 2026-09-29): read zone-name levels from the pre-spec
09-25 artifact. NOT a product tool; read-only."""
import io
import json

ART = 'market_map_preview_signal_pre_spec_20260929.html'
src = io.open(ART, encoding='utf-8').read()
anchor = 'const DATA = window.DATA = '
i = src.index(anchor) + len(anchor)
d = 0
instr = False
esc = False
j = i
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
for r in D['rows']['data']:
    s = r[xi['s']]
    if s in ('DIVGIITTS', 'SUNDRMFAST', 'COFORGE'):
        print(s, '| pivot', r[xi['planPivot']], '| stop', r[xi['planStop']],
              '| target', r[xi['planTarget']],
              '| family', r[xi['planFamily']] if 'planFamily' in xi else None,
              '| px', r[xi['px']],
              '| stage', r[xi['stage']] if 'stage' in xi else None)
print('fzZone names:', D['fzZone']['names'])
print('fzZone header:', json.dumps(D['fzZone'].get('header'), ensure_ascii=False))

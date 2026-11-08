"""S-12 evidence (2026-09-29): industry-join whitespace fix, before/after.
Decodes the CANONICAL artifact (before fix) and the NEW preview (after fix) and
counts: rows whose values contain "(lookup failed)", rows per Telecom sub-name
variant, and the Telecom theme's member count. Read-only."""
import io
import json
import sys


def decode(path):
    src = io.open(path, encoding='utf-8').read()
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
    return json.loads(src[i:j])


def report(path, label):
    D = decode(path)
    cols = D['rows']['cols']
    xi = {c: n for n, c in enumerate(cols)}
    sub_i = xi.get('sub')
    fail_rows = []
    for r in D['rows']['data']:
        if any(isinstance(v, str) and '(lookup failed)' in v for v in r):
            fail_rows.append(r[xi['s']])
    single = 'Telecom - Equipment & Accessories'
    dbl = 'Telecom -  Equipment & Accessories'
    n_single = sum(1 for r in D['rows']['data'] if sub_i is not None and r[sub_i] == single)
    n_dbl = sum(1 for r in D['rows']['data'] if sub_i is not None and r[sub_i] == dbl)
    theme = None
    for t in (D.get('themes') or []):
        nm = str(t.get('name') or '')
        if 'telecom' in nm.lower() and 'equipment' in nm.lower():
            theme = {'name': nm, 'members': len(t.get('members') or []),
                     'member_sample': (t.get('members') or [])[:8], 'burstState': t.get('burstState')}
    print('== %s (%s) ==' % (label, path))
    print('  rows with "(lookup failed)": %d  %s' % (len(fail_rows), sorted(fail_rows)[:12]))
    print('  sub == "%s": %d' % (single, n_single))
    print('  sub == "%s": %d' % (dbl, n_dbl))
    print('  telecom-equipment theme: %s' % json.dumps(theme, ensure_ascii=False))
    print('  unmapped rows (sub == "(unmapped)"): %d' % (
        sum(1 for r in D['rows']['data'] if sub_i is not None and r[sub_i] == '(unmapped)')))


report('market_map_2026-09-28.html', 'BEFORE (canonical 09-28)')
report('market_map_preview_signal.html', 'AFTER (new preview 09-28)')

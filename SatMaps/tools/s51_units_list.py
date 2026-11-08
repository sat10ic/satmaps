import json
d = json.load(open('design/data/ipo_manual_coverage_manifest.json'))
ents = d['entries']
s51 = [e for e in ents if e.get('mapping', {}).get('owning_node') == 'S-51']
print('S-51 units:', len(s51))
for e in s51:
    pages = e.get('provenance', {}).get('pages', [])
    print('---')
    print(e['uid'], '|', e['kind'], '|', e['title'], '| pages', pages, '|', e['fidelity_class'])
    m = e.get('mapping', {})
    print('   home:', m.get('home_helper'), '/', m.get('home_screen'), '/', m.get('status'))
    pl = e.get('payload', {})
    t = pl.get('text') or (' | '.join(pl.get('claims', [])) if pl.get('claims') else '')
    print('   payload:', t[:600])

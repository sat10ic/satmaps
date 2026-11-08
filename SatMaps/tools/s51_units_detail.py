import json
d = json.load(open('design/data/ipo_manual_coverage_manifest.json'))
ents = d['entries']
s51 = [e for e in ents if e.get('mapping', {}).get('owning_node') == 'S-51']
ids = ['NOL-STEP-05', 'NOL-STEP-06', 'NOL-CHAIN-05', 'NOL-CHAIN-06', 'NOL-CONFLICT-02', 'NOL-CONFLICT-04', 'NOL-CONFLICT-05', 'NOL-BASEAGE-01', 'S1-SEC-04']
for e in s51:
    if e['uid'] in ids:
        print(json.dumps(e, indent=1))
        print('=====')

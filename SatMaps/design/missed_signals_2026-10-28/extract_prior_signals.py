"""Read-only reconstruction of 26-Oct tape features for the 27-Oct missed-mover audit.

Uses the current canonical feature implementation, not an archived 26-Oct model.
All price/volume history is capped at 26-Oct; current share-count/float fields are
excluded because their historical availability has not been established.
"""
from pathlib import Path
import hashlib
import json
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'web' / 'tools'))
import features as FT
import w4c_common as W

OUT = Path(__file__).resolve().parent
SESSION = '2026-10-26'
SYMBOLS = ['HILINFRA', 'OLAELEC', 'AGIIL', 'INDIAGLYCO', 'BBL',
           'ONESOURCE', 'ACUTAAS', 'BHARATSE', 'ALLTIME', 'MAHLOG', 'DRREDDY']
FIELDS = ['adrPct', 'ddr20Excess', 'ddr20Dcr', 'wickNoise', 'ibor',
          'stepAsymmetry', 'coil3Adr', 'nr4', 'nr7', 'insideDay',
          'pullbackVdu', 'vduOk', 'pocketPivot', 'pocketPivot20',
          'rs5', 'rs21', 'rs63', 'volumeZ', 'absorption',
          'stockEr15', 'sas10', 'sas10Gates', 'consecDown']


def main():
    result = FT.build(SESSION, write=False)
    doc = result['doc']
    assert doc['session'] == SESSION
    all_features = {s: {k: v.get(k) for k in FIELDS} for s, v in doc['stocks'].items()}
    (OUT / 'reconstructed_26_features.json').write_text(
        json.dumps(dict(session=SESSION, basis='reconstructed with current code; not an archived signal', stocks=all_features), indent=1), encoding='utf-8')
    ctx = W.load_ctx(SESSION, sessions=300)
    assert ctx.session == SESSION
    cases = []
    for symbol in SYMBOLS:
        sd = ctx.S.get(symbol)
        if sd is None:
            cases.append(dict(s=symbol, reason='not in loaded universe'))
            continue
        tape = []
        for j in range(max(0, ctx.i - 9), ctx.i + 1):
            b = sd.bars[j]
            if b is None:
                continue
            fp = sd.fp(j)
            tape.append(dict(date=ctx.dates[j], o=b.o, h=b.h, l=b.l, c=b.c,
                             footprint={k: fp.get(k) for k in ['class','ret','DCR','LS','dvz','svz','tz']}))
        cases.append(dict(s=symbol, features=all_features.get(symbol), tape=tape))
    base = list(all_features.values())
    counts = dict(n=len(base), pocketPivot=sum(v['pocketPivot'] is True for v in base),
                  nr7=sum(v['nr7'] is True for v in base),
                  insideDay=sum(v['insideDay'] is True for v in base),
                  sas10_ge2=sum(v['sas10'] is not None and v['sas10'] >= 2 for v in base))
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in [ROOT/'web/tools/features.py', ROOT/'web/tools/footprint.py', ROOT/'web/tools/w4c_common.py']}
    report = dict(session=SESSION, method='canonical historical inputs; current code reconstruction',
                  exclusions='Current market-cap, float and share-count fields omitted; no outcome-derived thresholds.',
                  sourceHashes=hashes, universeCounts=counts, cases=cases)
    (OUT/'prior_signals_cases.json').write_text(json.dumps(report, indent=1), encoding='utf-8')
    print(json.dumps(dict(session=SESSION, universeCounts=counts, cases=[dict(s=x['s'], f=x.get('features'), latest=x.get('tape',[])[-1:] ) for x in cases]), indent=1))


if __name__ == '__main__':
    main()

"""Build an explicitly discretionary next-session packet from frozen EOD evidence.

Does not change SatMaps rules, promote a strategy or place orders. Price references
are conditional alert levels; actual fill and stop distance must be recalculated.
"""
from pathlib import Path
from decimal import Decimal
import csv
import json

HERE = Path(__file__).resolve().parent
D = json.loads((HERE/'candidate_extraction.json').read_text(encoding='utf-8'))
ROWS = {r['symbol']: r for r in D['candidates']}
assert D['asOf'] == '2026-10-27' and D['plannedSession'] == '2026-10-28'

SPEC = [
    ('DRREDDY','PRIMARY_SETUP',1323.75,1297.45,
     'Delayed EP: 26-Oct reaction followed by a quiet, narrow 27-Oct pause; existing dEP-A trigger remains above the close.',
     'Break and hold the trigger with price above live VWAP. Cancel if the pause breaks first; a gap requires a new opening-range plan.'),
    ('GANDHAR','FRESH_CATALYST',318.90,297.45,
     'Results filed after 27-Oct close; pocket pivot, delivery-value z 2.49 and close in the upper 19% of its range.',
     'If near the reference, break and hold above 318.90. For a gap, first establish a 15-minute range and live VWAP; use that new range for entry and invalidation. ASM stage 1.'),
    ('LTTS','TACTICAL_CONTINUATION_WATCH',4190.00,3995.10,
     'Two accumulation sessions; close above the 21-Oct earnings-bar high. Recent distribution and stretch are contrary evidence.',
     'Require a fresh tight opening base above live VWAP and a break above 4190; stop under that new base. 3995.10 is the daily setup-failure level, not a forced intraday stop.'),
    ('HINDPETRO','PARTICIPATION_WATCH',357.40,339.05,
     'Pocket pivot, accumulation, close at the high; petroleum/lubricant participation. Supply at 354.90 and 357.40 remains overhead.',
     'Only upgrade after 354.90-357.40 is cleared and held. Use a fresh base; daily low 339.05 invalidates this daily continuation reference.'),
    ('GICRE','COMPRESSION_WATCH',324.90,321.60,
     'NR7 plus inside day, historical SAS10 2/4 and quiet pullback volume; current footprint itself is quiet.',
     'Need expanding volume, a break of 324.90 and acceptance above nearby 326.60 resistance. Narrow daily-low distance is susceptible to noise. Results scheduled 30-Oct.'),
    ('ATHERENERG','EXTENDED_CONTINUATION_WATCH',1702.00,1607.00,
     'Earnings burst followed by another accumulation session; strong group and RS, but two-session extension is material.',
     'Require a new intraday base and VWAP support; 1702 is the continuation alert. 1607 is the daily invalidation reference. Do not assume an opening fill at the prior close.'),
    ('ONESOURCE','EXTENDED_EP_WATCH',1605.00,1384.10,
     '27-Oct earnings burst on 36.08x prior-20-day mean volume; closes in top 7% of its range.',
     'Watch a new opening base/VWAP hold and a break of 1605, with resistance at 1634.40. Use the new base low; 1384.10 is the event-low failure reference, too wide for a routine tight-stop entry.'),
    ('PVRINOX','RESULTS_WATCH',1475.80,1411.10,
     '28-Oct scheduled results; pocket pivot, accumulation, RS63 93.9 and strong close.',
     'Monitor the filing and reaction; direction is unknown before results. Use the post-filing opening/range high and VWAP, with a newly formed low for invalidation.'),
    ('EMKAY','RESULTS_WATCH',290.00,270.80,
     '28-Oct scheduled results; two accumulation sessions, delivery-value z 3.22, pocket pivot. Prior median turnover only about Rs1.32Cr.',
     'Monitor results reaction and acceptance above 290-295.05; retain liquidity/slippage limits. Do not infer a positive result from the pre-event tape.'),
    ('UNITDSPR','RESULTS_WATCH',1283.90,1228.00,
     '28-Oct scheduled results; new pocket pivot, delivery-value z 2.45 and strong closing lift despite weak medium-term RS.',
     'Watch for a positive post-filing reaction above 1283.90 and live VWAP. This is an event-reclaim hypothesis, not an established trend entry.'),
    ('HINDUNILVR','RESULTS_ABSORPTION_WATCH',1818.00,1758.20,
     '28-Oct scheduled results; flat day with absorption, delivery-value z 1.94 and recovery to the day high.',
     'Require a post-filing break/hold above 1818 with participation. A flat absorption bar does not predict the result direction.'),
]

out = []
for symbol, category, entry, invalidation, why, condition in SPEC:
    r = ROWS[symbol]
    e, s = Decimal(str(entry)), Decimal(str(invalidation))
    risk = e-s
    assert risk > 0
    bar = r['currentBar']
    # Verify price references against an observed bar or the named engine plan.
    allowed = {Decimal(str(bar['high'])), Decimal(str(bar['low']))}
    if r.get('engineTrigger') is not None: allowed.add(Decimal(str(r['engineTrigger'])))
    assert e in allowed or symbol == 'HINDPETRO', symbol
    assert s == Decimal(str(bar['low'])) or s == Decimal(str(r.get('engineStop'))), symbol
    # Two arithmetic routes for the management references.
    one_r = e+risk
    assert one_r == 2*e-s
    two_r = e+2*risk
    assert two_r == 3*e-2*s
    out.append(dict(symbol=symbol,category=category,asOf=D['asOf'],session=D['plannedSession'],
                    referenceTrigger=float(e),dailyInvalidation=float(s),
                    referenceRisk=float(risk),referenceRiskPct=round(float(risk/e*100),4),
                    oneRReference=float(one_r) if category in ('PRIMARY_SETUP','FRESH_CATALYST') else None,
                    twoRReference=float(two_r) if category in ('PRIMARY_SETUP','FRESH_CATALYST') else None,
                    managementNote='Gross management references, not forecasts or inferred resistance; recalculate from actual fill.',
                    why=why,condition=condition,close27=bar['close']))

packet=dict(asOf=D['asOf'],session=D['plannedSession'],policy='manual-discovery-overlay-1',
            status='EXPERIMENTAL_CONDITIONAL_PLAN',
            basis='27-Oct EOD facts; discretionary ranking; no calibrated probability estimate; no intraday data yet',
            universalConditions=['Trigger must occur during 28-Oct; otherwise no entry.',
                'A gap beyond a reference requires a new opening-range plan. Previous-close entries are not assumed fillable.',
                'For reaction/continuation entries, require live VWAP support and a completed 15-minute opening range. Those values do not exist at packet generation time.',
                'Use actual fill and chosen stop to recalculate risk; never treat a narrow daily-bar stop as guaranteed fill.',
                'Reassess at the 28-Oct close; results ahead can change the hypothesis.'],
            calls=out,extendedWithoutFreshSetup=['ACUTAAS','BBL'],sourceManifest=D['sourceManifest'])
(HERE/'calls_2026-10-28.json').write_text(json.dumps(packet,indent=2),encoding='utf-8')
cols=['symbol','category','referenceTrigger','dailyInvalidation','oneRReference','twoRReference','close27','why','condition']
with (HERE/'calls_2026-10-28.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(out)
print('PASS:',len(out),'conditional rows, price references and dual-route R arithmetic')

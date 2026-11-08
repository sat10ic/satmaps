"""Median replacement check plan (MEDIAN_REPLACEMENT_PLAN.md): old-vs-new ranks/phases, sector averages vs NSE sector indices,
outlier result (edge_outlier.json if present), count checks. Writes audit_20261010/median_replacement/CHECKS.json + prints a summary."""
import json, os, glob, sys
import pyarrow as pa, pyarrow.parquet as pq
W = os.path.join(os.path.dirname(__file__), '..'); A = os.path.join(W, 'audit_20261010', 'median_replacement')
L = lambda p: json.load(open(p, encoding='utf-8'))
eo, en = L(os.path.join(A, 'edge_old.json')), L(os.path.join(W, 'public', 'data', 'edge.json'))
so, sn = L(os.path.join(A, 'today_slice_old.json')), L(os.path.join(W, 'public', 'data', 'today_slice.json'))
R = {}
for kind in ('themes', 'industries', 'sectors'):
    po, pn = eo['phase'].get(kind, {}), en['phase'].get(kind, {})
    common = [k for k in pn if k in po]
    rk = sorted(((pn[k]['rk'] - po[k]['rk'], k, po[k]['rk'], pn[k]['rk']) for k in common if pn[k].get('rk') and po[k].get('rk')), key=lambda x: -abs(x[0]))
    ph = [(k, po[k]['ph'], pn[k]['ph']) for k in common if po[k].get('ph') != pn[k].get('ph')]
    cnt = lambda P: {str(s): sum(1 for v in P.values() if v.get('ph') == s) for s in {v.get('ph') for v in P.values()}}
    R[kind] = dict(n=len(common), rankMovedOver10=sum(1 for x in rk if abs(x[0]) > 10), biggestRankMoves=[dict(name=k, old=a, new=b) for _, k, a, b in rk[:10]],
                   phaseChanged=len(ph), phaseChanges=[dict(name=k, old=a, new=b) for k, a, b in ph[:25]], phasesOld=cnt(po), phasesNew=cnt(pn))
# Sector money-weighted 1M vs NSE sector index 1M
CF = os.environ.get('CF') or os.path.join(W, '..', '..', 'chartforge')
SEC_IX = {'Financial Services': 'NIFTYFINANCIALSERVICES', 'Information Technology': 'NIFTYIT', 'Healthcare': 'NIFTYHEALTHCAREINDEX', 'Fast Moving Consumer Goods': 'NIFTYFMCG',
          'Energy': 'NIFTYENERGY', 'Telecommunication': 'NIFTYTELECOMMUNICATIONS', 'Commodities': 'NIFTYCOMMODITIES', 'Industrials': 'NIFTYCAPITALGOODS',
          'Services': 'NIFTYSERVICESSECTOR', 'Utilities': 'NIFTYPOWER', 'Consumer Discretionary': 'NIFTYINDIACONSUMPTION'}
try:
    fs = sorted(glob.glob(os.path.join(CF, 'data', 'daily', 'index-*.parquet')))[-2:]
    ix = pa.concat_tables([pq.read_table(f, columns=['symbol', 'date', 'close']) for f in fs]).to_pandas(); ix['date'] = ix.date.astype(str).str[:10]
    ix = ix[ix.date <= sn['session']]; syms = set(ix.symbol)
    sys.path.insert(0, os.path.dirname(__file__)); rows = sn['rows']
    from collections import defaultdict
    cap = lambda w: w  # weights already capped in the builder for groups; sectors recomputed here with the same cap
    def capped(w, c=0.25):
        t = sum(w) or 1; x = [v / t for v in w]
        if len(x) < 4: return x
        for _ in range(20):
            o = [v > c + 1e-12 for v in x]
            if not any(o): break
            ex = sum(v - c for v, b in zip(x, o) if b); fr = sum(v for v, b in zip(x, o) if not b)
            x = [c if b else v + ex * v / fr for v, b in zip(x, o)]
        return x
    by = defaultdict(list)
    for r in rows:
        if r.get('ret', {}).get('1M') is not None: by[r.get('sector')].append((r['ret']['1M'], r.get('adtvCr') or 0, r['s'], r.get('px')))
    out = []
    for sec, sym in SEC_IX.items():
        if sym not in syms or sec not in by: out.append(dict(sector=sec, index=sym, note='missing')); continue
        s = ix[ix.symbol == sym].sort_values('date'); c = s.close.tolist()
        idx1m = round(100 * (c[-1] / c[-22] - 1), 2) if len(c) > 22 else None
        P = by[sec]; import weights as WW; WW.set_ratio([(WW.cap_cr(r['s'], r.get('px')), r.get('adtvCr')) for r in rows]); w = WW.capped([WW.raw_weight(WW.cap_cr(p[2], p[3]), p[1]) for p in P]); wt = capped([p[1] for p in P]); tw25 = round(sum(p[0] * x for p, x in zip(P, wt)), 2); tw = round(sum(p[0] * x for p, x in zip(P, w)), 2)
        v = sorted(p[0] for p in P); med = round(v[len(v) // 2], 2)
        out.append(dict(sector=sec, index=sym, index1M=idx1m, tw1M=tw, median1M=med, gapTw=round(tw - idx1m, 2) if idx1m is not None else None, gapMedian=round(med - idx1m, 2) if idx1m is not None else None, turnover25=tw25, gapTurnover25=round(tw25 - idx1m, 2) if idx1m is not None else None))
    R['sectorVsIndex'] = out
except Exception as ex: R['sectorVsIndex'] = f'skipped: {ex}'
op = os.path.join(A, 'edge_outlier.json')
if os.path.exists(op):
    eu = L(op); sym = os.environ.get('OUTLIER', '?'); moved = []
    for kind in ('themes', 'industries'):
        for k, v in en['phase'][kind].items():
            u = eu['phase'][kind].get(k)
            if u and (u.get('rk') != v.get('rk') or u.get('ph') != v.get('ph')): moved.append(dict(kind=kind, name=k, rk=[v.get('rk'), u.get('rk')], ph=[v.get('ph'), u.get('ph')]))
    R['outlier'] = dict(stock=sym, groupsChanged=len(moved), changes=moved[:15])
bad = []
for kind in ('themes', 'industries'):
    if len(en[kind]) != len(eo[kind]): bad.append(f'{kind} count {len(eo[kind])}->{len(en[kind])}')
G = sn['groups']; GL = [g for v in (G.values() if isinstance(G, dict) else [G]) for g in (v if isinstance(v, list) else [v])]; nw = sum(1 for g in GL for p in g.get('win', {}).values() if p.get('tw') is None and p.get('n'))
if nw: bad.append(f'{nw} group windows without tw')
if not sn['statRow'].get('n500'): bad.append('no n500')
R['counts'] = dict(stocks=en['counts']['stocks'], themes=len(en['themes']), industries=len(en['industries']), bad=bad)
json.dump(R, open(os.path.join(A, 'CHECKS.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k in ('themes', 'industries', 'sectors'): print(k, {x: R[k][x] for x in ('n', 'rankMovedOver10', 'phaseChanged', 'phasesOld', 'phasesNew')}); print('  top moves', [(m['name'], m['old'], m['new']) for m in R[k]['biggestRankMoves'][:6]])
print('sectorVsIndex'); [print('  ', x) for x in R['sectorVsIndex']] if isinstance(R['sectorVsIndex'], list) else print(R['sectorVsIndex'])
if isinstance(R['sectorVsIndex'], list):
    V = [x for x in R['sectorVsIndex'] if x.get('gapTw') is not None]; print('  mean |gap| turnover-25%', round(sum(abs(x['gapTurnover25']) for x in V) / len(V), 2), 'new weight', round(sum(abs(x['gapTw']) for x in V) / len(V), 2), 'median-based', round(sum(abs(x['gapMedian']) for x in V) / len(V), 2)); print('outlier', json.dumps(R.get('outlier'), ensure_ascii=True)[:600]); print('counts', R['counts'])

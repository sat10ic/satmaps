import sys, json, numpy as np
sys.path.insert(0, '/home/user/satmaps/SatMaps/web/tools')
import panel_fixed
P = panel_fixed.load_panel()
AC, C, H, L, TO = P.AC, P.C, P.Hh, P.L, P.TO
T, N = AC.shape; syms = P.syms if hasattr(P, 'syms') else P.symbols; dates = [str(d) for d in P.dates]
print('panel', T, N, dates[0], dates[-1], 'attrs', [a for a in dir(P) if not a.startswith('_')][:40])
j = syms.index('RELIANCE'); print('RELIANCE turn sample', np.nanmedian(TO[-20:, j]))
unit = 1e7 if np.nanmedian(TO[-20:, j]) > 1e8 else (100.0 if np.nanmedian(TO[-20:, j]) > 1e4 else 1.0)  # -> crore
TOc = TO / unit
Y = 250; s0 = T - 1 - Y
def band(x): return 'A >=5cr' if x >= 5 else ('B 0.5-5cr' if x >= 0.5 else 'C <0.5cr')
out = {'window': [dates[s0], dates[-1]], 'bands': {}}
# 1. year return distribution by turnover band
yr = AC[-1] / AC[s0] - 1; medto = np.nanmedian(TOc[s0:], axis=0); ok = np.isfinite(yr) & np.isfinite(medto)
for b in ('A >=5cr', 'B 0.5-5cr', 'C <0.5cr'):
    m = ok & np.array([band(x) == b if np.isfinite(x) else False for x in medto])
    r = yr[m]
    out['bands'][b] = dict(stocks=int(m.sum()), median_pct=round(float(np.median(r)) * 100, 1), up100=int((r >= 1).sum()), up50=int((r >= .5).sum()), down30=int((r <= -.3).sum()))
# 2. best 60-session run inside the year for every stock
W = 60; rank63 = np.full((T, N), np.nan)
for t in range(63, T):
    r = AC[t] / AC[t - 63] - 1; f = np.isfinite(r)
    if f.sum() > 50: rank63[t, f] = (np.argsort(np.argsort(r[f])) + 0.5) / f.sum() * 100
ma50 = np.full((T, N), np.nan)
cs = np.nancumsum(np.where(np.isfinite(AC), AC, 0), axis=0); cn = np.cumsum(np.isfinite(AC), axis=0)
for t in range(50, T): ma50[t] = (cs[t] - cs[t - 50]) / np.maximum(1, cn[t] - cn[t - 50])
runs = []
for jn in range(N):
    a = AC[:, jn]
    if np.isfinite(a[s0:]).sum() < 150: continue
    best = (0, None, None)
    for t in range(s0, T - 5):
        if not np.isfinite(a[t]): continue
        seg = a[t + 1:t + 1 + W]
        if not np.isfinite(seg).any(): continue
        k = int(np.nanargmax(seg)); g = seg[k] / a[t] - 1
        if g > best[0]: best = (g, t, t + 1 + k)
    g, t0, tp = best
    if t0 is None or g < 1.0: continue
    to20 = np.nanmedian(TOc[max(0, t0 - 20):t0, jn]) if t0 > 0 else np.nan
    # first day inside the run the stock was a leader (rank 95+), and what was still to come from that close
    lead = [t for t in range(t0, tp) if np.isfinite(rank63[t, jn]) and rank63[t, jn] >= 95]
    lead80 = [t for t in range(t0, tp) if np.isfinite(rank63[t, jn]) and rank63[t, jn] >= 80]
    locked = sum(1 for t in range(t0 + 1, min(tp, t0 + 11)) if np.isfinite(P.Hh[t, jn]) and P.Hh[t, jn] == P.L[t, jn] and a[t] > a[t - 1])
    runs.append(dict(sym=syms[jn], gain=round(g * 100, 1), start=dates[t0], peak=dates[tp], days=tp - t0, band=band(to20) if np.isfinite(to20) else 'C <0.5cr', to20=None if not np.isfinite(to20) else round(float(to20), 2),
                     rank_start=None if not np.isfinite(rank63[t0, jn]) else round(float(rank63[t0, jn]), 0), above50_start=bool(np.isfinite(ma50[t0, jn]) and a[t0] > ma50[t0, jn]),
                     up_after5=round(float(a[min(t0 + 5, T - 1)] / a[t0] - 1) * 100, 1) if np.isfinite(a[min(t0 + 5, T - 1)]) else None,
                     lead_day=None if not lead else lead[0] - t0, left_after_lead=None if not lead else round(float(a[tp] / a[lead[0]] - 1) * 100, 1),
                     lead80_day=None if not lead80 else lead80[0] - t0, left_after_lead80=None if not lead80 else round(float(a[tp] / a[lead80[0]] - 1) * 100, 1),
                     locked_first10=locked, after_peak20=None if tp + 20 >= T or not np.isfinite(a[tp + 20]) else round(float(a[tp + 20] / a[tp] - 1) * 100, 1)))
out['doublers'] = len(runs)
def summ(rs):
    if not rs: return {}
    f = lambda k: [r[k] for r in rs if r[k] is not None]
    med = lambda k: round(float(np.median(f(k))), 1) if f(k) else None
    return dict(n=len(rs), median_gain=med('gain'), median_days=med('days'), median_rank_at_start=med('rank_start'), above50_at_start=round(100 * np.mean([r['above50_start'] for r in rs])),
                median_up_after5=med('up_after5'), became_leader95=sum(1 for r in rs if r['lead_day'] is not None), median_day_became_leader=med('lead_day'), median_left_after_leader95=med('left_after_lead'),
                left_after_leader95_ge50=sum(1 for r in rs if (r['left_after_lead'] or 0) >= 50), became_rank80=sum(1 for r in rs if r['lead80_day'] is not None), median_left_after_rank80=med('left_after_lead80'),
                locked3plus_first10=sum(1 for r in rs if r['locked_first10'] >= 3), median_after_peak20=med('after_peak20'))
out['all'] = summ(runs)
for b in ('A >=5cr', 'B 0.5-5cr', 'C <0.5cr'): out[b] = summ([r for r in runs if r['band'] == b])
runs.sort(key=lambda r: -r['gain']); out['top25'] = runs[:25]
# by start month
from collections import Counter
out['by_start_month'] = dict(sorted(Counter(r['start'][:7] for r in runs).items()))
json.dump(out, open(sys.argv[1], 'w'), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != 'top25'}, indent=1))
print([(r['sym'], r['gain'], r['start'], r['days'], r['band'], r['lead_day'], r['left_after_lead'], r['locked_first10']) for r in runs[:25]])

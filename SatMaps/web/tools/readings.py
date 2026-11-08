"""SatMaps readings (approved 2026-10-11; evidence: web/audit_20261010/setups/INDICATORS_REVIEW.md).
Three readings + one warning, written to public/data/readings.json. Group membership and labels come ONLY from
today_slice.json groups (theme / industry) - the same mapping the cards use; no separate map here.

Theme tailwind (themes + industries): group index = turnover^0.3-weighted daily return of liquid members (10% cap per stock).
   persistence = structure-function Hurst on the index (lags 1,2,4,8,16; 120 sessions); straightness = efficiency ratio over 60 sessions;
   direction = index change over 60 sessions. Segments 0-5: 0 when the direction is flat/down (a steadily falling group never reads
   positive); else 1 + persistence third (0/1/2) + straightness third (0/1/2), max 5. In a DEFENSIVE / STAND ASIDE market the reading
   is capped at 2 (the study showed persistent themes lose in weak tapes).
Trend quality (stock): Hurst120 on the stock's log close. Segments by cut points from the 2016-2026 breakout study.
Coil (stock): Leaders' VCP readiness + tight closes (leaders.json, the one VCP definition) + VCP Tightness Score (hover only).
Selling-into-rallies warning (Kell): today volume >= 2x 50-day average, close in the top quarter of the day, up day, while the stock
   is NOT in an uptrend (close > 50-day > 200-day). Fires only on that day. Backtest: -0.92% per trade over 10 sessions after costs.
Each reading also carries the stock's own-history band (p25/p75 of the last 250 sessions) and today's percentile, for the panel bars."""
import os, sys, json, pickle, argparse, numpy as np, pandas as pd, warnings; warnings.filterwarnings('ignore')
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, '..', 'public', 'data'); sys.path.insert(0, H)
from atomic_io import write_json_atomic
import bhav_store as BS, build_monitor as BM
from adr import adr20_pct, ADR_DEFINITION   # the one ADR20 (web/tools/adr.py)
CUT = dict(tq=(0.45, 0.481, 0.545, 0.60), thH=(0.561, 0.628), thER=(0.157, 0.314), indH=(0.561, 0.628), indER=(0.157, 0.314))
LAGS = (1, 2, 4, 8, 16); LQ = np.log(LAGS); XM = LQ.mean(); DEN = ((LQ - XM) ** 2).sum()
def hurst(lc, win=120):
    M = [np.log((lc - lc.shift(q)).abs().rolling(win, min_periods=win - 20).mean()) for q in LAGS]
    mb = sum(M) / len(M); return sum((LQ[i] - XM) * (M[i] - mb) for i in range(len(LAGS))) / DEN
def load(ro, upto, since='2023-01-01'):
    if not ro:
        wd = BS.load_wide('2016-01-01', upto, ('EQ', 'BE'))
        wd = {k: v.loc[v.index >= since] for k, v in wd.items()}
    else:   # read the shared cache without rewriting it (another task may be extending it)
        rec = pickle.load(open(os.path.join(H, '.bhav_wide.pkl'), 'rb'))['rec']
        df = pd.DataFrame([x for x in rec if since <= x[0] <= upto], columns=['date', 'symbol', 'open', 'high', 'low', 'close', 'volume', 'turnover_lacs']).drop_duplicates(['date', 'symbol'], keep='last')
        wd = {k: df.pivot(index='date', columns='symbol', values=k).astype('float64').sort_index() for k in ('open', 'high', 'low', 'close', 'volume', 'turnover_lacs')}
    BM.adjust(wd); return wd
ADR_HIST = 310   # sessions of ADR history the VTS band needs: 250 (band) + 50 (nrm window) + margin
def adr_frame(Hh, L, C, O, cols):
    """Canonical ADR20 (%) per date for the symbols that get a reading, last ADR_HIST sessions; NaN = ADR unknown (never a default)."""
    n = len(C.index); arr = np.full(C.shape, np.nan); pos = {s: j for j, s in enumerate(C.columns)}
    for s in cols:
        j = pos[s]; h, l, c, o = (x.iloc[:, j].to_numpy(float) for x in (Hh, L, C, O))
        for i in range(max(0, n - ADR_HIST), n):
            if not np.isfinite(c[i]): continue
            v = adr20_pct(h[max(0, i - 44): i + 1], l[max(0, i - 44): i + 1], c[max(0, i - 44): i + 1], o[max(0, i - 44): i + 1])
            if v is not None: arr[i, j] = v
    return pd.DataFrame(arr, index=C.index, columns=C.columns)
def seg_cuts(x, cuts):
    if x is None or not np.isfinite(x): return None
    return 1 + sum(x >= c for c in cuts)
def band(s):
    s = s.dropna().iloc[-250:]
    if len(s) < 60: return None
    v = float(s.iloc[-1]); return dict(p25=round(float(s.quantile(.25)), 3), p75=round(float(s.quantile(.75)), 3), lo=round(float(s.min()), 3), hi=round(float(s.max()), 3), pct=int(round((s < v).mean() * 100)))
def r3(x): return None if x is None or not np.isfinite(x) else round(float(x), 3)
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--upto', default=os.environ.get('SATMAPS_ASOF') or '2099-12-31'); ap.add_argument('--ro', action='store_true'); a = ap.parse_args()
    SL = json.load(open(os.path.join(OUT, 'today_slice.json'), encoding='utf-8'))
    LD = json.load(open(os.path.join(OUT, 'leaders.json'), encoding='utf-8'))['stocks']
    MON = json.load(open(os.path.join(OUT, 'monitor.json'), encoding='utf-8'))['verdict']
    weak = MON.get('verdict') in ('DEFENSIVE', 'STAND ASIDE')
    wd = load(a.ro, a.upto); O, Hh, L, C, V = (wd[k] for k in ('open', 'high', 'low', 'close', 'volume'))
    T = wd['turnover_lacs'] / 100.0; d = C.index[-1]
    liq = T.rolling(20, min_periods=10).mean(); U = (liq >= 2.0) & (C >= 20)
    W = liq.clip(lower=0.01) ** 0.3; dr = (C / C.shift(1) - 1).clip(-0.2, 0.2)
    lc = np.log(C); HU = hurst(lc)
    S50, S200 = C.rolling(50).mean(), C.rolling(200).mean(); UP = (C > S50) & (S50 > S200)
    adr = adr_frame(Hh, L, C, O, [s for s in C.columns if s in LD])   # only the symbols that get a reading are ever used
    cs5 = (C.rolling(5).max() / C.rolling(5).min() - 1) * 100 / adr; sw5 = (Hh.rolling(5).max() / L.rolling(5).min() - 1) * 100 / adr
    nrm = lambda x: 100 * (x - x.rolling(50).min()) / (x.rolling(50).max() - x.rolling(50).min())
    VTS = (nrm(cs5) + nrm(sw5)) / 2
    clp = (C - L) / (Hh - L).replace(0, np.nan)
    KELL = (V >= 2 * V.rolling(50).mean()) & (clp >= 0.75) & (C > C.shift(1)) & ~UP
    groups = {}
    for kind, ch, ce in (('theme', CUT['thH'], CUT['thER']), ('industry', CUT['indH'], CUT['indER'])):
        out = {}
        for g in SL['groups'][kind]:
            mem = [s for s in (g.get('members') or []) if s in C.columns]
            if not mem: continue
            u = U[mem]; w = W[mem].where(u & dr[mem].notna()); w = w.div(w.sum(axis=1), axis=0)
            if len(mem) >= 10: w = w.clip(upper=0.10); w = w.div(w.sum(axis=1), axis=0)
            n = u.sum(axis=1); r = (dr[mem] * w).sum(axis=1).where(n >= min(3, len(mem)))
            idx = (1 + r.fillna(0)).cumprod().where(r.notna().cumsum() > 0)
            if idx.notna().sum() < 200: out[g['name']] = dict(n=int(n.iloc[-1]), seg=None, why='too few liquid members for a reading'); continue
            gh = hurst(np.log(idx)); er = (idx - idx.shift(60)).abs() / idx.diff().abs().rolling(60).sum(); d60 = (idx.iloc[-1] / idx.iloc[-61] - 1) * 100
            h_, e_ = float(gh.iloc[-1]), float(er.iloc[-1])
            if not np.isfinite(d60) or d60 <= 0: seg, why = 0, f'falling or flat over 60 sessions ({d60:+.1f}%) - no tailwind'
            else:
                seg = min(5, 1 + sum(h_ >= c for c in ch) + sum(e_ >= c for c in ce)); why = f'up {d60:.1f}% in 60 sessions; trend keeps its direction {"strongly" if h_ >= ch[1] else "somewhat" if h_ >= ch[0] else "weakly"}, path {"straight" if e_ >= ce[1] else "fairly straight" if e_ >= ce[0] else "choppy"}'
                if weak and seg > 2: seg, why = 2, why + f'; capped at 2 while the market is {MON.get("verdict").lower()}'
            out[g['name']] = dict(n=int(n.iloc[-1]), seg=seg, persist=r3(h_), straight=r3(e_), dir60=r3(d60), band=band(gh), why=why)
        groups[kind] = out
    th_of = {s: g['name'] for g in SL['groups']['theme'] for s in (g.get('members') or [])}
    in_of = {s: g['name'] for g in SL['groups']['industry'] for s in (g.get('members') or [])}
    stocks = {}
    for s in C.columns:
        if s not in LD or not np.isfinite(C[s].iloc[-1]) or C[s].index[C[s].notna()][-1] != d: continue
        hv = float(HU[s].iloc[-1]); tq = seg_cuts(hv, CUT['tq'])
        vc = LD[s].get('vcp') or {}; vts = r3(VTS[s].iloc[-1])
        coil = 0
        if vc.get('ready'): coil += 2
        elif vc.get('contracting'): coil += 1
        if vc.get('tight'): coil += 1
        if (vc.get('tightN') or 0) >= 4: coil += 1
        if vts is not None and vts <= 15: coil += 1
        coil = min(5, coil)
        coilWhy = ', '.join(x for x in (('VCP ready' if vc.get('ready') else 'contracting base' if vc.get('contracting') else 'no contracting base'),
                                       (f"{vc.get('tightN') or 0} tight closes"), (f'tightness score {vts:.0f}/100' if vts is not None else None)) if x)
        th = th_of.get(s); ind = in_of.get(s); tw = (groups['theme'].get(th) or {}) if th else {}
        k = bool(KELL[s].iloc[-1])
        stocks[s] = dict(theme=th, industry=ind,
                         tailwind=dict(seg=tw.get('seg'), src='theme', why=tw.get('why')),
                         tq=dict(seg=tq, persist=r3(hv), band=band(HU[s]), why=('holds its trend direction' if (tq or 0) >= 4 else 'trend direction is average' if (tq or 0) >= 3 else 'moves wander - trends do not persist') if tq else None),
                         coil=dict(seg=coil, vts=vts, vtsBand=band(VTS[s]), ready=bool(vc.get('ready')), tightN=vc.get('tightN'), why=coilWhy),
                         kell=dict(on=k, why=('heavy-volume up close while below trend - often sellers using the rally' if k else None)))
    res = dict(session=str(d), adrDefinition=ADR_DEFINITION, verdict=MON.get('verdict'), cuts=CUT, groups=groups, stocks=stocks,
               confidence=dict(rule='score += 2 x (tailwind seg - 2.5) + 2 x (trend quality seg - 2.5); light unchanged', maxShift=10))
    write_json_atomic(os.path.join(OUT, 'readings.json'), res, ensure_ascii=False, separators=(',', ':'))
    print('readings', res['session'], len(stocks), 'stocks', {k: len(v) for k, v in groups.items()}, 'kell today', sum(x['kell']['on'] for x in stocks.values()))
if __name__ == '__main__': main()

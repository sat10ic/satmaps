"""MARKET tab builder (audit_20261010/breadth/MARKET_MONITOR_PLAN.md, approved 2026-10-11) -> public/data/monitor.json + monitor_days/<date>.json.
Universe : NSE EQ/BE series (no SME), re-picked on the first session of each month: average traded value over the prior 60 sessions
           >= Rs 1 Cr and >= 40 sessions traded. Prices back-adjusted for splits/bonuses (open / previous close matching a standard
           factor); a one-day move beyond 20% that no split/bonus explains is a bad price: dropped from that day's counts and from
           any 20/65-day window that contains it, and flagged.
Counts   : advances/declines; Stockbee 4% up/down (move >= 4% on volume above the prior day) and their 5/10-day ratios; 25% up/down
           in a quarter (65 sessions, vs the window low/high) and in a month (20 sessions); share above the 40/50/200-day averages;
           new 52-week (252-session) closing highs/lows. Index lines: Nifty 500 (with volume) and Smallcap 250.
Events   : THRUST (4% up share at/above the 97th percentile of days since 2016, or the share above
           the 40-day going from under 20% to over 50% within 10 sessions); FOLLOW-THROUGH (Nifty 500, day 4+ of a rally attempt
           after a 25-session closing low, up >= 1.25% on higher volume); DISTRIBUTION (Nifty 500 down >= 0.2% on higher volume;
           counted for 25 sessions unless the index closes 5% above it).
Verdict  : four checks -> 4 ATTACK, 3 SELECTIVE, 2 DEFENSIVE, 0-1 STAND ASIDE; the shown verdict changes only after the new level
           holds K sessions in a row (K tuned so the average spell is >= 20 sessions). Percentiles are vs every session since 2016.
End of day only."""
import os, sys, json, glob, math
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import special_sessions as SS  # folder on sys.path first (nightly)
import numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow as pa
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import weights as W
from atomic_io import write_json_atomic
OUT = os.path.join(H, '..', 'public', 'data'); DAYS = os.path.join(OUT, 'monitor_days')
CF = os.environ.get('CHARTFORGE', 'C:/Users/satta/Downloads/koreanguy/chartforge')
SLICE = json.load(open(os.path.join(OUT, 'today_slice.json'), encoding='utf-8')); SESSION = SLICE['session']
EDGE = json.load(open(os.path.join(OUT, 'edge.json'), encoding='utf-8'))
HIST_FROM, LOAD_FROM = '2016-01-01', 2015
R = dict(liqCr=1.0, liqLook=60, liqMinDays=40, move4=0.04, q=65, m=20, mv25=0.25, nh=252, band=0.205, thrustPct=97, ratioThrust=2.0,
         washLo=20, washHi=50, washWin=10, ftdMin=1.25, ftdLowLook=25, distMax=-0.2, distLife=25, distCancel=5.0, distMany=5, calmTarget=20)
MAP = {r['s']: (r.get('sector'), r.get('ind'), r.get('sub')) for r in SLICE['rows']}
PH_T = {k: v.get('ph') for k, v in EDGE.get('phase', {}).get('themes', {}).items()}

def load():
    yrs = [y for y in range(LOAD_FROM, int(SESSION[:4]) + 1)]
    cols = ['symbol', 'series', 'date', 'open', 'high', 'low', 'close', 'volume', 'turnover_lacs']
    # stocks: the complete local NSE bhavcopy store (Chartforge daily misses 62 sessions since 2015, e.g. 2025-05-06..06-19)
    import bhav_store as BS
    wide = BS.load_wide(f'{LOAD_FROM}-01-01', SESSION, ('EQ', 'BE'))
    ix = pa.concat_tables([pq.read_table(os.path.join(CF, 'data', 'daily', f'index-{y}.parquet'), columns=['symbol', 'date', 'close', 'volume']) for y in yrs if os.path.exists(os.path.join(CF, 'data', 'daily', f'index-{y}.parquet'))]).to_pandas()
    ix['date'] = ix.date.astype(str).str[:10]; ix = ix[ix.date <= SESSION]
    idx = {s: ix[ix.symbol == s].drop_duplicates('date').set_index('date')[['close', 'volume']] for s in ('NIFTY500', 'NIFTYSMALLCAP250')}
    return wide, idx

def adjust(wd):
    o, c = wd['open'], wd['close']; pc = c.ffill(limit=5).shift(1)
    r = (o / pc).to_numpy(); f = np.ones_like(r)
    cands = np.array(W.CANDS); m = np.isfinite(r) & (r < 0.72) & (r > 0)
    if m.any():
        rr = r[m]; d = np.abs(np.log(rr[:, None] / cands[None, :])); j = d.argmin(1); ok = d[np.arange(len(rr)), j] < 0.06
        vals = np.where(ok, cands[j], 1.0); f[m] = vals
    # factor for day t = product of event factors strictly after t
    lf = np.log(f); cum = np.flipud(np.cumsum(np.flipud(lf), axis=0)); after = np.vstack([cum[1:], np.zeros((1, cum.shape[1]))])
    F = pd.DataFrame(np.exp(after), index=c.index, columns=c.columns); ev = int((f != 1).sum())
    for k in ('open', 'high', 'low', 'close'): wd[k] = wd[k] * F
    wd['volume'] = wd['volume'] / F
    return ev

import tt_rules as TTR

def main():
    wd, idx = load()
    # W3: the one regime engine (web/tools/regime.py) reads the raw closes BEFORE adjust() rescales splits. Display only: it never gates or empties a list.
    try:
        import regime as RGM
        RG = RGM.compute_regime(wd, upto=SESSION)
    except Exception as e_:  # noqa: BLE001
        RG = dict(state='UNKNOWN', reason=f'regime engine failed: {e_}', label='UNKNOWN')
    nev = adjust(wd)
    C, V, TL = wd['close'], wd['volume'], wd['turnover_lacs'] / 100.0  # Rs Cr
    dates = list(C.index); Dn = len(dates)
    pc = C.ffill(limit=5).shift(1); ret = C / pc - 1; pv = V.ffill(limit=5).shift(1)
    bad = (ret.abs() > R['band']); ret_ok = ret.where(~bad)
    # universe: re-picked on the first session of each month
    mon = pd.Series([d[:7] for d in dates], index=dates); first = mon.ne(mon.shift()).to_numpy()
    KM = ~np.asarray(SS.special_flags(dates), dtype=bool)  # special-session rows skipped in the liquidity window
    liq = TL[KM].rolling(R['liqLook'], min_periods=R['liqMinDays']).mean().shift(1).reindex(TL.index).ffill()
    cnt = C[KM].notna().rolling(R['liqLook']).sum().shift(1).reindex(C.index).ffill()
    pick = (liq >= R['liqCr']) & (cnt >= R['liqMinDays'])
    U = pick.astype(float).where(np.broadcast_to(first[:, None], pick.shape)).ffill().fillna(0).astype(bool) & C.notna()
    s20, s40, s50, s150, s200 = (C.rolling(n, min_periods=n).mean() for n in (20, 40, 50, 150, 200))
    hi = C.rolling(R['nh'], min_periods=R['nh']).max().shift(1); lo = C.rolling(R['nh'], min_periods=R['nh']).min().shift(1)
    badq = bad.rolling(R['q'], min_periods=1).max().astype(bool); badm = bad.rolling(R['m'], min_periods=1).max().astype(bool)
    qlo = C.rolling(R['q'], min_periods=R['q']).min(); qhi = C.rolling(R['q'], min_periods=R['q']).max()
    mlo = C.rolling(R['m'], min_periods=R['m']).min(); mhi = C.rolling(R['m'], min_periods=R['m']).max()
    M = {}
    M["n"] = U.sum(axis=1)
    M['adv'] = (U & (ret_ok > 0)).sum(axis=1); M['dec'] = (U & (ret_ok < 0)).sum(axis=1)
    up4 = U & (ret_ok >= R['move4']) & (V > pv); dn4 = U & (ret_ok <= -R['move4']) & (V > pv)
    M['up4'], M['dn4'] = up4.sum(axis=1), dn4.sum(axis=1)
    q25u = U & ~badq & (C / qlo - 1 >= R['mv25']); q25d = U & ~badq & (C / qhi - 1 <= -R['mv25'])
    m25u = U & ~badm & (C / mlo - 1 >= R['mv25']); m25d = U & ~badm & (C / mhi - 1 <= -R['mv25'])
    for k, v in (('q25up', q25u), ('q25dn', q25d), ('m25up', m25u), ('m25dn', m25d)): M[k] = v.sum(axis=1)
    # trend template: the Leaders board's rules and universe, from the shared tt_rules.market_series (the same cached series build_leaders.py shows; no local copy of the rules)
    MTT = TTR.market_series(wd, SESSION); M['tt'] = MTT['pct'].reindex(C.index)
    for k, s in (('a20', s20), ('a40', s40), ('a50', s50), ('a200', s200)):
        base = U & s.notna(); M[k] = 100 * (base & (C > s)).sum(axis=1) / base.sum(axis=1).replace(0, np.nan)
    nhm = U & hi.notna() & (C > hi) & ~bad; nlm = U & lo.notna() & (C < lo) & ~bad
    M['nh'], M['nl'] = nhm.sum(axis=1), nlm.sum(axis=1)
    D = pd.DataFrame(M)
    thin = D.n < 0.6 * D.n.rolling(20, min_periods=1).median().shift(1).bfill()
    THIN = [d for d in D.index[thin] if d >= HIST_FROM]
    D['up4pct'] = 100 * D.up4 / D.n
    D['r5'] = D.up4.rolling(5).sum() / D.dn4.rolling(5).sum().replace(0, np.nan); D['r10'] = D.up4.rolling(10).sum() / D.dn4.rolling(10).sum().replace(0, np.nan)
    D['nhnl'] = D.nh - D.nl; D['nhnl10'] = D.nhnl.rolling(10).mean(); D['ad'] = D.adv - D.dec; D['ad10'] = D.ad.rolling(10).mean()
    n5 = idx['NIFTY500'].reindex(dates); sc = idx['NIFTYSMALLCAP250'].reindex(dates)
    D['n500'] = n5.close; D['n500v'] = n5.volume; D['n500r'] = 100 * (n5.close / n5.close.shift(1) - 1); D['sc250'] = sc.close
    D['n500ma50'] = n5.close.rolling(50).mean()
    H_ = (D.index >= HIST_FROM) & ~thin.to_numpy()
    # events
    p97 = np.nanpercentile(D.loc[H_, 'up4pct'], R['thrustPct'])
    wash = (D.a40.rolling(R['washWin']).min() < R['washLo']) & (D.a40 > R['washHi']) & ~((D.a40.shift(1).rolling(R['washWin']).min() < R['washLo']) & (D.a40.shift(1) > R['washHi']))
    thr = ((D.up4pct >= p97) | wash) & ~thin
    why = np.where(D.up4pct >= p97, '4% up count in the top 3% of days', 'share above the 40-day went from under 20% to over 50%')
    ftd = pd.Series(False, index=dates); dist = pd.Series(False, index=dates); cday = pd.Series(0, index=dates)
    c5, v5 = D.n500.to_numpy(), D.n500v.to_numpy(); inC, low, count = False, None, 0
    for i in range(1, Dn):
        if not np.isfinite(c5[i]) or not np.isfinite(c5[i - 1]): continue
        r_ = 100 * (c5[i] / c5[i - 1] - 1); hv = np.isfinite(v5[i]) and np.isfinite(v5[i - 1]) and v5[i] > v5[i - 1]
        prior = c5[max(0, i - R['ftdLowLook']):i]; prior = prior[np.isfinite(prior)]
        if len(prior) and c5[i] < prior.min(): inC, low, count = True, c5[i], 0
        elif inC:
            if c5[i] < low: low, count = c5[i], 0
            elif count == 0 and r_ > 0: count = 1
            elif count >= 1: count += 1
            if count >= 4 and r_ >= R['ftdMin'] and hv: ftd.iloc[i] = True; inC, count = False, 0
        cday.iloc[i] = count
        if r_ <= R['distMax'] and hv: dist.iloc[i] = True
    dcount = []
    for i in range(Dn):
        k = 0
        for j in range(max(0, i - R['distLife'] + 1), i + 1):
            if dist.iloc[j] and np.nanmax(c5[j:i + 1]) <= c5[j] * (1 + R['distCancel'] / 100): k += 1
        dcount.append(k)
    D['thrust'], D['ftd'], D['dist'], D['distN'], D['rallyDay'] = thr.astype(bool), ftd, dist, dcount, cday
    # verdict
    chk = pd.DataFrame({'nhnl': D.nhnl10 > 0, 'a50': (D.a50 - D.a50.shift(10)) > 0, 'ratio': D.r10 >= 1, 'index': (D.n500 > D.n500ma50) & (D.distN < R['distMany'])})
    raw = chk.sum(axis=1); LV = {4: 'ATTACK', 3: 'SELECTIVE', 2: 'DEFENSIVE', 1: 'STAND ASIDE', 0: 'STAND ASIDE'}
    rawv = raw.map(LV)
    def calm(K):
        out, cur, run, cand = [], None, 0, None
        for v in rawv:
            if cur is None: cur = v
            elif v != cur:
                if v == cand: run += 1
                else: cand, run = v, 1
                if run >= K: cur, cand, run = v, None, 0
            else: cand, run = None, 0
            out.append(cur)
        return pd.Series(out, index=dates)
    def spells(s):
        s = s[H_]; ch = (s != s.shift()).cumsum(); L = s.groupby(ch).size(); return L
    tune = {}
    for K in (1, 2, 3, 5, 8, 10, 15):
        L = spells(calm(K)); yrs = max(1e-9, H_.sum() / 248)
        tune[K] = dict(flipsPerYear=round((len(L) - 1) / yrs, 1), meanSpell=round(float(L.mean()), 1), medianSpell=float(L.median()))
    Kc = next((K for K in sorted(tune) if tune[K]['meanSpell'] >= R['calmTarget']), 15)
    ver = calm(Kc); D['verdict'], D['raw'] = ver, rawv
    for k in chk: D['c_' + k] = chk[k]
    # percentiles vs all sessions since 2016 (up to that day's knowledge is not needed for display; we rank today's value in the full history)
    PCT = ['up4', 'dn4', 'r5', 'r10', 'q25up', 'q25dn', 'm25up', 'm25dn', 'a40', 'a50', 'a200', 'nh', 'nl', 'nhnl', 'nhnl10', 'ad10', 'n500r', 'adv', 'dec']
    hist = D.loc[H_]
    def prank(k, v):
        a = hist[k].to_numpy(); a = a[np.isfinite(a)]
        return None if v is None or not np.isfinite(v) or not len(a) else int(round(100 * (a < v).mean()))
    last = dates[-1]; L30 = dates[-30:]
    rnd = lambda v, n=1: None if v is None or (isinstance(v, float) and not math.isfinite(v)) else round(float(v), n)
    def theme(s): m = MAP.get(s); return m[2] if m else None
    os.makedirs(DAYS, exist_ok=True)
    def names(mask, d, val):
        ss = [s for s in mask.columns[mask.loc[d].to_numpy()]]
        return sorted([[s, rnd(val(s), 1), theme(s)] for s in ss], key=lambda x: -(abs(x[1]) if x[1] is not None else 0))
    for d in L30:
        rd = ret_ok.loc[d]
        J = dict(date=d, up4=names(up4, d, lambda s: 100 * rd[s]), dn4=names(dn4, d, lambda s: 100 * rd[s]),
                 nh=names(nhm, d, lambda s: 100 * rd[s]), nl=names(nlm, d, lambda s: 100 * rd[s]),
                 q25up=names(q25u, d, lambda s: 100 * (C.at[d, s] / qlo.at[d, s] - 1)), q25dn=names(q25d, d, lambda s: 100 * (C.at[d, s] / qhi.at[d, s] - 1)),
                 m25up=names(m25u, d, lambda s: 100 * (C.at[d, s] / mlo.at[d, s] - 1)), m25dn=names(m25d, d, lambda s: 100 * (C.at[d, s] / mhi.at[d, s] - 1)),
                 adv=int(D.at[d, 'adv']), dec=int(D.at[d, 'dec']), n=int(D.at[d, 'n']))
        write_json_atomic(os.path.join(DAYS, d + '.json'), J, ensure_ascii=False, separators=(',', ':'))
    COLS = ['n', 'adv', 'dec', 'up4', 'dn4', 'r5', 'r10', 'q25up', 'q25dn', 'm25up', 'm25dn', 'a40', 'a50', 'a200', 'nh', 'nl', 'n500r']
    table = []
    for d in reversed(L30):
        row = dict(d=d, **{k: rnd(D.at[d, k], 2 if k in ('r5', 'r10') else 1) for k in COLS})
        row['pct'] = {k: prank(k, D.at[d, k]) for k in COLS if k in PCT}
        row['tags'] = [t for t, k in (('THRUST', 'thrust'), ('FTD', 'ftd'), ('DIST', 'dist')) if bool(D.at[d, k])]
        table.append(row)
    # clusters by theme (today and 5 sessions)
    def clusters(mask, days):
        cnt = {}
        for d in days:
            rd = ret_ok.loc[d]
            for s in mask.columns[mask.loc[d].to_numpy()]:
                t = theme(s) or '(unmapped)'; e = cnt.setdefault(t, {})
                if s not in e or abs(100 * rd[s]) > abs(e[s][1]): e[s] = [s, rnd(100 * rd[s], 1), d]
        size = {}
        for s in U.columns[U.loc[last].to_numpy()]: size[theme(s) or '(unmapped)'] = size.get(theme(s) or '(unmapped)', 0) + 1
        out = [dict(theme=t, n=len(e), size=size.get(t, 0), share=round(100 * len(e) / max(1, size.get(t, 0))), ind=next((MAP[s][1] for s in e if s in MAP), None), ph=PH_T.get(t),
                    names=sorted(e.values(), key=lambda x: -abs(x[1] or 0))) for t, e in cnt.items()]
        return sorted([c for c in out if c['n'] >= 2 and c['theme'] != '(unmapped)'], key=lambda c: (-c['n'], -c['share']))
    CL = dict(up1=clusters(up4, [last]), up5=clusters(up4, dates[-5:]), dn1=clusters(dn4, [last]), dn5=clusters(dn4, dates[-5:]))
    # NH / NL names today and the last 10 sessions; first 52-week high in 6 months
    nh_prior = nhm.iloc[-127:-1].any(axis=0)
    def hl(mask, days, first=None):
        out = {}
        for d in days:
            for s in mask.columns[mask.loc[d].to_numpy()]:
                out[s] = dict(s=s, d=d, th=theme(s), ret1m=rnd(100 * (C.at[last, s] / C[s].iloc[-22] - 1), 1) if np.isfinite(C[s].iloc[-22]) else None, first=bool(first is not None and not first.get(s, False)))
        return sorted(out.values(), key=lambda x: (x['d'], x['ret1m'] or 0), reverse=True)
    NHL = dict(nhToday=hl(nhm, [last], nh_prior), nlToday=hl(nlm, [last]), nh10=hl(nhm, dates[-10:], nh_prior), nl10=hl(nlm, dates[-10:]))
    # sector table (current sector map; weights.py weighting for the 1M return)
    W.set_ratio([(W.cap_cr(r['s'], r.get('px')), r.get('adtvCr')) for r in SLICE['rows']])
    ADTV = {r['s']: r.get('adtvCr') for r in SLICE['rows']}
    i10 = dates[-11]; secs = {}
    for s in U.columns[U.loc[last].to_numpy()]:
        sec = (MAP.get(s) or (None,))[0]
        if sec and sec != '(unmapped)': secs.setdefault(sec, []).append(s)
    n5r1m = 100 * (D.n500.iloc[-1] / D.n500.iloc[-22] - 1); SEC = []
    for sec, mem in secs.items():
        a = [s for s in mem if np.isfinite(s50.at[last, s])]; b = [s for s in mem if np.isfinite(s50.at[i10, s])]
        r1 = [(100 * (C.at[last, s] / C[s].iloc[-22] - 1), s) for s in mem if np.isfinite(C[s].iloc[-22]) and not badm.at[last, s]]
        w = W.capped([W.raw_weight(W.cap_cr(s, C.at[last, s]), ADTV.get(s) or TL[s].iloc[-20:].mean()) for _, s in r1])
        tw = sum(r * x for (r, _), x in zip(r1, w)) if r1 else None
        top = sorted([x for x in r1 if (ADTV.get(x[1]) or 0) >= 5], reverse=True)[:3]
        SEC.append(dict(sector=sec, n=len(mem), a50=rnd(100 * sum(C.at[last, s] > s50.at[last, s] for s in a) / max(1, len(a)), 0),
                        a50Then=rnd(100 * sum(C.at[i10, s] > s50.at[i10, s] for s in b) / max(1, len(b)), 0),
                        nh10=int(nhm.loc[dates[-10:], mem].to_numpy().sum()), nl10=int(nlm.loc[dates[-10:], mem].to_numpy().sum()),
                        r1m=rnd(tw, 1), vsN500=rnd(tw - n5r1m, 1) if tw is not None else None, top=[[s, rnd(r, 1)] for r, s in top]))
    SEC.sort(key=lambda x: -(x['a50'] or 0))
    # charts: last 252 sessions; zigzag turns (10 points) on the 40/50/200 lines
    L252 = dates[-252:]
    def turns(k, th=10.0):
        """zigzag: a top/bottom is confirmed once the line has moved th points the other way."""
        v = D.loc[L252, k].to_numpy(); out = []; hi_i = lo_i = 0; dirn = 0
        for i in range(1, len(v)):
            if not np.isfinite(v[i]): continue
            if v[i] > v[hi_i]: hi_i = i
            if v[i] < v[lo_i]: lo_i = i
            if dirn >= 0 and v[i] <= v[hi_i] - th:
                if hi_i > 0: out.append(dict(d=L252[hi_i], v=rnd(v[hi_i]), kind='top'))
                dirn, lo_i = -1, i
            elif dirn <= 0 and v[i] >= v[lo_i] + th:
                if lo_i > 0: out.append(dict(d=L252[lo_i], v=rnd(v[lo_i]), kind='bottom'))
                dirn, hi_i = 1, i
        return out
    CH = dict(d=L252, a40=[rnd(x) for x in D.loc[L252, 'a40']], a50=[rnd(x) for x in D.loc[L252, 'a50']], a200=[rnd(x) for x in D.loc[L252, 'a200']],
              nh=[int(x) for x in D.loc[L252, 'nh']], nl=[int(x) for x in D.loc[L252, 'nl']], nhnl10=[rnd(x) for x in D.loc[L252, 'nhnl10']],
              n500=[rnd(x, 2) for x in D.loc[L252, 'n500']], verdict=list(D.loc[L252, 'verdict']), turns={k: turns(k) for k in ('a40', 'a50', 'a200')})
    # event log with what followed (20 sessions), since 2016
    fwd = lambda s, i, n=20: rnd(100 * (s.iloc[i + n] / s.iloc[i] - 1), 1) if i + n < Dn and np.isfinite(s.iloc[i]) and np.isfinite(s.iloc[i + n]) else None
    EV, ST = [], {}
    for i, d in enumerate(dates):
        if d < HIST_FROM: continue
        for t, k in (('THRUST', 'thrust'), ('FTD', 'ftd'), ('DIST', 'dist')):
            if bool(D.at[d, k]):
                e = dict(d=d, t=t, f20=fwd(D.n500, i), f20sc=fwd(D.sc250, i), why=str(why[i]) if t == 'THRUST' else None, n500r=rnd(D.at[d, 'n500r'], 2))
                EV.append(e); s_ = ST.setdefault(t, []); s_.append(e)
    base = [fwd(D.n500, i) for i, d in enumerate(dates) if d >= HIST_FROM]; base = [x for x in base if x is not None]
    def stat(L):
        v = [x['f20'] for x in L if x['f20'] is not None]; vs = [x['f20sc'] for x in L if x['f20sc'] is not None]
        return dict(n=len(L), measured=len(v), hit=round(100 * sum(x > 0 for x in v) / len(v)) if v else None, avg=rnd(np.mean(v)) if v else None, avgSc=rnd(np.mean(vs)) if vs else None)
    STATS = {t: stat(L) for t, L in ST.items()}; STATS['ALL DAYS'] = dict(n=len(base), measured=len(base), hit=round(100 * sum(x > 0 for x in base) / len(base)), avg=rnd(np.mean(base)), avgSc=None)
    # what changed in the last 5 sessions
    SENT = []; d5 = dates[-6]
    if D.at[last, 'verdict'] != D.at[d5, 'verdict']:
        dd = next(dates[i] for i in range(Dn - 1, 0, -1) if D.verdict.iloc[i] != D.verdict.iloc[i - 1]); SENT.append(f"The verdict changed to {D.at[last, 'verdict']} on {dd}.")
    WORD = dict(nhnl10='One-year highs minus lows (10-day average)', a50='Stocks above their 50-day average', a40='Stocks above their 40-day average', r10='The 10-day ratio of 4% up to 4% down days', ad10='Rising minus falling stocks (10-day average)')
    UNIT = dict(nhnl10='', a50='%', a40='%', r10='', ad10='')
    for k in ('nhnl10', 'a40', 'a50', 'r10', 'ad10'):
        s = D[k]; v = s.iloc[-1]
        if not np.isfinite(v): continue
        lowerAgo = s.iloc[:-1][s.iloc[:-1] <= v]; higherAgo = s.iloc[:-1][s.iloc[:-1] >= v]
        lo_since = lowerAgo.index[-1] if len(lowerAgo) else None; hi_since = higherAgo.index[-1] if len(higherAgo) else None
        fmt = f"{v:.2f}" if k == 'r10' else f"{v:.0f}{UNIT[k]}"
        if lo_since is None or dates.index(lo_since) < Dn - 61: SENT.append(f"{WORD[k]} is {fmt}, the weakest since {lo_since or 'the start of the data'}.")
        elif hi_since is None or dates.index(hi_since) < Dn - 61: SENT.append(f"{WORD[k]} is {fmt}, the strongest since {hi_since or 'the start of the data'}.")
    for k, lv, txt in (('a40', 20, 'Stocks above their 40-day average'), ('a40', 70, 'Stocks above their 40-day average'), ('a50', 30, 'Stocks above their 50-day average'), ('a50', 70, 'Stocks above their 50-day average'), ('nhnl10', 0, 'One-year highs minus lows (10-day average)'), ('r10', 1, 'The 10-day 4% ratio')):
        a, b = D.at[d5, k], D.at[last, k]
        if np.isfinite(a) and np.isfinite(b) and (a - lv) * (b - lv) < 0: SENT.append(f"{txt} {'rose above' if b > lv else 'fell below'} {lv}{'%' if k in ('a40', 'a50') else ''} (now {b:.2f})." if k == 'r10' else f"{txt} {'rose above' if b > lv else 'fell below'} {lv}{'%' if k in ('a40', 'a50') else ''} (now {b:.0f}).")
    c252 = D.n500.iloc[-253:-1]
    for d in dates[-5:]:
        i = dates.index(d); w = D.n500.iloc[max(0, i - 252):i]
        if len(w) and D.n500.iloc[i] < w.min(): SENT.append(f"The Nifty 500 closed at a one-year low on {d}."); break
        if len(w) and D.n500.iloc[i] > w.max(): SENT.append(f"The Nifty 500 closed at a one-year high on {d}."); break
    for e in EV:
        if e['d'] in dates[-5:]: SENT.append({'THRUST': f"Breadth thrust on {e['d']}: {e['why']}.", 'FTD': f"Follow-through day on {e['d']}: the Nifty 500 rose {e['n500r']}% on higher volume.", 'DIST': f"Distribution day on {e['d']}: the Nifty 500 fell {abs(e['n500r'])}% on higher volume ({int(D.at[last, 'distN'])} in the last 25 sessions)."}[e['t']])
    seen = set(); SENT = [s for s in SENT if not (s in seen or seen.add(s))][:7]
    # verdict block
    sinceV = next((dates[i] for i in range(Dn - 1, 0, -1) if D.verdict.iloc[i] != D.verdict.iloc[i - 1]), dates[0])
    INP = [dict(k='nhnl', label='More new highs than lows', ok=bool(chk.at[last, 'nhnl']), val=f"{D.at[last, 'nhnl10']:.0f} (10-day average of highs minus lows)", pct=prank('nhnl10', D.at[last, 'nhnl10'])),
           dict(k='a50', label='Participation rising', ok=bool(chk.at[last, 'a50']), val=f"{D.at[last, 'a50']:.0f}% above the 50-day, {D.at[last, 'a50'] - D.at[dates[-11], 'a50']:+.0f} pts in 10 sessions", pct=prank('a50', D.at[last, 'a50'])),
           dict(k='ratio', label='More 4% up days than down', ok=bool(chk.at[last, 'ratio']), val=f"10-day ratio {D.at[last, 'r10']:.2f}", pct=prank('r10', D.at[last, 'r10'])),
           dict(k='index', label='Nifty 500 in an uptrend', ok=bool(chk.at[last, 'index']), val=f"{'above' if D.at[last, 'n500'] > D.at[last, 'n500ma50'] else 'below'} its 50-day; {int(D.at[last, 'distN'])} distribution days in 25 sessions", pct=None)]
    legacy_verdict = D.at[last, 'verdict']
    regime_state = RG.get('state') or 'UNKNOWN'
    canonical_breadth = RG.get('breadthPct') if RG.get('breadthPct') is not None else (round(float(D.at[last, 'a50']), 1) if 'a50' in D else None)
    breadth_def = RG.get('breadthDef') or getattr(RGM, 'BREADTH_DEF', 'Percent of the liquid non-ETF universe closing above its own 50-session simple moving average')
    cur = dict(verdict=regime_state, legacyVerdict=legacy_verdict, raw=D.at[last, 'raw'], since=sinceV, sessions=int(Dn - dates.index(sinceV)), inputs=INP, calmK=Kc, tune=tune,
               breadthPct=canonical_breadth, breadthDef=breadth_def,
               flipsPerYear=tune[Kc]['flipsPerYear'], meanSpell=tune[Kc]['meanSpell'], medianSpell=tune[Kc]['medianSpell'], rawFlipsPerYear=tune[1]['flipsPerYear'], distN=int(D.at[last, 'distN']), rallyDay=int(D.at[last, 'rallyDay']))
    cur['regime'] = RG; cur['regimeLabel'] = f"{cur['verdict']} · {RG.get('label') or RG.get('state')}"   # W3: the verdict label stays; the regime state is shown beside it
    TT = None
    LP = os.path.join(OUT, 'leaders.json')
    if os.path.exists(LP):
        LM = json.load(open(LP, encoding='utf-8')).get('market') or {}; SR = [x for x in LM.get('series', []) if x[0] <= last]
        if SR: TT = dict(series=SR, today=SR[-1][1], d=SR[-1][0], n=SR[-1][2], ago10=SR[-11][1] if len(SR) > 10 else None, note=LM.get('note'))
    BADL = [dict(s=s, d=d) for d in dates[-30:] for s in bad.columns[(bad.loc[d] & U.loc[d]).to_numpy()]]
    # ---- chart-grid history since 2016 (dashboard): series, history bands, KPI tiles, sector heat, annotations
    HD = [d for d in dates if d >= HIST_FROM and d not in THIN]
    D['ad'] = D.adv - D.dec; D['q25net'] = D.q25up - D.q25dn
    SER = ['adv', 'dec', 'ad', 'ad10', 'up4', 'dn4', 'r10', 'a20', 'a50', 'a200', 'nh', 'nl', 'nhnl', 'nhnl10', 'tt', 'q25up', 'q25dn', 'q25net', 'n500', 'sc250']
    rs = lambda v, n=2: None if v is None or not np.isfinite(v) else round(float(v), n)
    HIST = dict(d=HD, **{k: [rs(x, 2 if k in ('r10', 'n500', 'sc250') else 1) for x in D.loc[HD, k]] for k in SER})
    BAND = {}
    for k in SER:
        a = D.loc[HD, k].to_numpy(dtype=float); a = a[np.isfinite(a)]
        if len(a): BAND[k] = dict(p10=rs(np.percentile(a, 10)), p50=rs(np.percentile(a, 50)), p90=rs(np.percentile(a, 90)))
    def pr(k, v):
        a = D.loc[HD, k].to_numpy(dtype=float); a = a[np.isfinite(a)]
        return None if v is None or not np.isfinite(v) or not len(a) else int(round(100 * (a < v).mean()))
    i5 = HD[-6]
    def kpi(k, label, unit='', n=0, sub=None):
        v = D.at[last, k]; v5 = D.at[i5, k]
        return dict(k=k, label=label, v=rs(v, n), unit=unit, pct=pr(k, v), d5=rs(v - v5, n if n else 0) if np.isfinite(v) and np.isfinite(v5) else None,
                    spark=[rs(x, n) for x in D.loc[HD[-30:], k]], sub=sub)
    KPI = [kpi('ad10', 'Rising minus falling', '', 0, '10-day average'), kpi('r10', '4% up ÷ 4% down', '', 2, '10-day ratio'), kpi('a50', 'Above 50-day', '%', 0, f"20-day {D.at[last, 'a20']:.0f}% · 200-day {D.at[last, 'a200']:.0f}%"),
           kpi('nhnl10', 'Highs minus lows', '', 0, f"today {int(D.at[last, 'nh'])} highs · {int(D.at[last, 'nl'])} lows"), kpi('tt', 'Trend template', '%', 0, '7 price checks, as on Leaders'), kpi('q25net', '25% up minus down', '', 0, f"quarter: {int(D.at[last, 'q25up'])} up · {int(D.at[last, 'q25dn'])} down")]
    SECH = dict(d=dates[-30:], rows=[])
    for sec, mem in secs.items():
        row = []
        for d in dates[-30:]:
            a = [x for x in mem if np.isfinite(s50.at[d, x]) and np.isfinite(C.at[d, x])]
            row.append(rs(100 * sum(C.at[d, x] > s50.at[d, x] for x in a) / len(a), 0) if a else None)
        SECH['rows'].append(dict(sector=sec, n=len(mem), v=row))
    SECH['rows'].sort(key=lambda r: -(r['v'][-1] or 0))
    # annotations: crossings, 6-month extremes and turns inside the last 10 sessions, per chart
    ANN = []
    LV = dict(a50=[30, 50, 70], a20=[20, 50, 80], a200=[40, 60], nhnl10=[0], r10=[1, 2], tt=[10, 20, 30], ad10=[0], q25net=[0])
    WD = dict(a50='% above 50-day', a20='% above 20-day', a200='% above 200-day', nhnl10='highs−lows (10d)', r10='10-day 4% ratio', tt='trend template %', ad10='rising−falling (10d)', q25net='25% up−down')
    for k, lvls in LV.items():
        for j in range(len(HD) - 10, len(HD)):
            a, b = D.at[HD[j - 1], k], D.at[HD[j], k]
            for lv in lvls:
                if np.isfinite(a) and np.isfinite(b) and (a - lv) * (b - lv) < 0: ANN.append(dict(k=k, d=HD[j], v=rs(b), t=f"{'above' if b > lv else 'below'} {lv}"))
        v = D.at[last, k]; w = D.loc[HD[-127:-1], k]
        if np.isfinite(v) and len(w):
            if v < w.min(): ANN.append(dict(k=k, d=last, v=rs(v), t='6-month low'))
            elif v > w.max(): ANN.append(dict(k=k, d=last, v=rs(v), t='6-month high'))
    HIST['events'] = [dict(d=e['d'], t=e['t']) for e in EV]
    out = dict(session=last, slice=SESSION, rules=R, thrustUp4Pct=round(float(p97), 2), universe=dict(thinDays=THIN, n=int(D.at[last, 'n']), minN=int(D.loc[H_, 'n'].min()), maxN=int(D.loc[H_, 'n'].max()), splitEvents=nev, rule='EQ/BE, avg traded value >= Rs 1 Cr over the prior 60 sessions, re-picked monthly; no SME'),
               verdict=cur, changed=SENT, table=table, clusters=CL, highsLows=NHL, sectors=SEC, chart=CH, events=dict(log=EV[-60:], stats=STATS, counts={t: len(L) for t, L in ST.items()}),
               badPrices=BADL, historyFrom=HIST_FROM, tt=TT, hist=HIST, bands=BAND, kpis=KPI, secHeat=SECH, ann=ANN)
    write_json_atomic(os.path.join(OUT, 'monitor.json'), out, ensure_ascii=False, separators=(',', ':'), default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    print(json.dumps(dict(session=last, universe=out['universe'], verdict=cur['verdict'], raw=cur['raw'], since=sinceV, K=Kc, tune=tune, today={k: table[0][k] for k in ('n', 'adv', 'dec', 'up4', 'dn4', 'r10', 'a40', 'a50', 'a200', 'nh', 'nl')},
                     events=out['events']['counts'], stats=STATS, clusters=len(CL['up1']), clusters5=len(CL['up5']), changed=SENT, bad30=len(BADL), p97=out['thrustUp4Pct']), ensure_ascii=True, default=str))

if __name__ == '__main__':
    main()

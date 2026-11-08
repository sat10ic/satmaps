"""Build step: Leaders & Setups (ANALYTICS_RESEARCH.md items #2 #3 #5 #7 #8) for the Today screen and the stock panel.
Reuses build_edge.py's split/bonus-adjusted NSE bhavcopy series, Nifty 500 closes and group ranks (run in-process, edge.json untouched).
Outputs (web/public/data):
  leaders.json               per stock: trend template (8 checks), RS line new high, VCP / tight closes, momentum burst; named lists;
                             group % passing the template; market-wide % passing (60 sessions, for the Market tab).
  leaders_series/<SYM>.json  (git-ignored) RS line vs Nifty 500 on the last 120 sessions + new-high marker dates (stock panel pane).
Usage: python web/tools/build_leaders.py   (CACHE=1 reuses tools/.leaders_cache.pkl from the last run)"""
import os, sys, json, pickle, statistics as st, runpy, tempfile, time
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import special_sessions as SS  # folder on sys.path first (nightly)
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, '..', 'public', 'data'); SER_DIR = os.path.join(OUT, 'leaders_series')
CACHE = os.path.join(H, '.leaders_cache.pkl')
# The shared trend-template series reads the full bhav store. Build that cache in a child process
# before this process loads the edge universe (the 12:46 failure was both heaps in one process).
if os.environ.get('TT_WARM') != '1':
    import subprocess
    subprocess.run([sys.executable, os.path.join(H, 'tt_rules.py'), '--warm'], check=True, env={**os.environ, 'TT_WARM': '1'})
if os.environ.get('CACHE') and os.path.exists(CACHE):
    G = pickle.load(open(CACHE, 'rb'))
else:
    t0 = time.time(); os.environ['EDGE_OUT'] = os.path.join(tempfile.gettempdir(), 'edge_for_leaders.json')
    g = runpy.run_path(os.path.join(H, 'build_edge.py'), run_name='edge_for_leaders')
    G = {k: g[k] for k in ('S', 'DATES', 'N500', 'ROWS', 'LIQ', 'TE', 'IE', 'THEMES', 'INDS', 'EV', 'SESSION', 'MISSING')}
    pickle.dump(G, open(CACHE, 'wb')); print(f'build_edge in-process {time.time() - t0:.0f}s', file=sys.stderr)
S, DATES, N500, ROWS, LIQ, TE, IE, THEMES, INDS, EV, SESSION = (G[k] for k in ('S', 'DATES', 'N500', 'ROWS', 'LIQ', 'TE', 'IE', 'THEMES', 'INDS', 'EV', 'SESSION'))
NI = len(DATES) - 1
sys.path.insert(0, H); from tt_rules import TT, trend_template, market_series
from atomic_io import write_json_atomic
from adr import ADR_DEFINITION   # the one ADR20 (web/tools/adr.py); EV[s]['ind']['adr20'] already comes from it via build_edge
import pandas as pd

R = dict(  # thresholds (tuned 2026-10-11 so each list is usable; see LEADERS_SETUPS.md)
    **{k: TT[k] for k in ('ttRs', 'ttLow', 'ttHigh', 'ttRising')},  # trend-template rules live in tt_rules.py (shared with build_monitor.py)
    lolRs=90, lolTopGroups=20, lolFromHigh=15, lolTopInTheme=3, liqCr=3.0, lolLiqCr=5.0,
    rsLook=10, rsHiWin=250,
    vcpWin=60, vcpSwing=3, vcpMinC=2, vcpMaxC=4, vcpMaxFirst=35, vcpLastMax=10, vcpLastAdr=2.5, vcpDryUp=0.85, tightN=3, tightPct=1.5, tightAdr=0.6, readyPivot=5, readyAdr=1.25,
    mbPct=4.0, mbAdr=1.0, mbPrevMax=1.0, mbDcr=0.6, mbQuietAdr=1.0, mb3d=10.0, mb3dAdr=2.5, mbDays=3,
    mbTp=6, mbLiqCr=25.0, mbLeaderRs=90,   # NSE calibration 2026-10-11: a burst is a flag inside TT >= 6/8 + (Rs 25 Cr+ or RS 90+ leader)
)

def bars(s):
    ds = [d for d in DATES if d in S[s]]
    return ds, [S[s][d] for d in ds]   # (o,h,l,c,v,dp,pref,pc)

def sma(x, n, end=None):
    end = len(x) if end is None else end
    return sum(x[end - n:end]) / n if end >= n else None

def cp_series(o, h, l, c, v):
    out = [0]
    for i in range(1, len(c)):
        va = v[max(0, i - 50):i]; avg = sum(va) / len(va); rg = h[i] - l[i]; loc = (c[i] - l[i]) / rg if rg > 0 else 0.5
        up, dn = c[i] > c[i - 1], c[i] < c[i - 1]
        out.append(1 if (up and loc >= .5) or (dn and v[i] < avg) else -1 if (up and loc < .5 and v[i] >= avg) or (dn and loc < .5 and v[i] > avg) else 0)
    return out

# trend_template(): imported from tt_rules.py

def swings(h, l, k):
    """Alternating swing highs/lows (pivot = extreme of +-k bars), oldest first: [(i, 'H'|'L', price)]."""
    pts = []
    for i in range(k, len(h) - k):
        if h[i] == max(h[i - k:i + k + 1]): pts.append((i, 'H', h[i]))
        if l[i] == min(l[i - k:i + k + 1]): pts.append((i, 'L', l[i]))
    alt = []
    for p in pts:
        if alt and alt[-1][1] == p[1]:
            if (p[1] == 'H' and p[2] >= alt[-1][2]) or (p[1] == 'L' and p[2] <= alt[-1][2]): alt[-1] = p
        else: alt.append(p)
    return alt

def vcp(o, h, l, c, v, adr):
    W = R['vcpWin']; n = len(c)
    if n < W + 10 or not adr: return None
    off = n - W; hh, ll = h[off:], l[off:]
    sw = swings(hh, ll, R['vcpSwing'])
    # pullbacks: each swing high -> next swing low, depth %
    pb = []
    for a, b in zip(sw, sw[1:]):
        if a[1] == 'H' and b[1] == 'L': pb.append(dict(hi=a[2], lo=b[2], i=a[0] + off, j=b[0] + off, d=round((a[2] - b[2]) / a[2] * 100, 1)))
    # the base starts at the highest swing high of the window; keep the pullbacks from there on
    if not pb: return None
    top = max(range(len(pb)), key=lambda k: pb[k]['hi']); pb = pb[top:]
    # unfinished last leg: from the last swing high to the lowest low after it (counts while the pullback is still forming)
    last_hi_i = pb[-1]['i']; tail = [x for x in sw if x[0] + off > pb[-1]['j']]
    if tail and tail[-1][1] == 'H':
        i0 = tail[-1][0] + off; lo_after = min(l[i0:]); d = round((tail[-1][2] - lo_after) / tail[-1][2] * 100, 1)
        if d >= 1: pb.append(dict(hi=tail[-1][2], lo=lo_after, i=i0, j=l.index(lo_after, i0), d=d, open=True))
    depths = [x['d'] for x in pb][-R['vcpMaxC']:]
    contracting = len(depths) >= R['vcpMinC'] and all(b < a for a, b in zip(depths, depths[1:])) and depths[0] <= R['vcpMaxFirst'] and depths[-1] <= R['vcpLastAdr'] * adr   # NSE: last contraction <= 2.5x ADR (adr is known here: vcp() returns None without it)
    pivot = round(pb[-1]['hi'], 2); dist = round((pivot / c[-1] - 1) * 100, 1)
    v10, v50 = sum(v[-10:]) / 10, sum(v[-60:-10]) / 50; dry = round(v10 / v50, 2) if v50 else None
    tol = max(R['tightPct'], R['tightAdr'] * adr)  # % band for "tight"
    run = 1
    for k in range(2, min(15, n) + 1):
        w = c[-k:]
        if (max(w) - min(w)) / min(w) * 100 <= tol: run = k
        else: break
    tight = run >= R['tightN']
    # NSE: within 1.25 normal days of the pivot, volume drying up (10-day / prior-50-day average <= vcpDryUp). The dry-up and last-low terms were
    # trapped inside the old inline comment and never ran (audit F1); restored 2026-10-26.
    ready = (contracting or tight) and -1.0 <= dist <= R['readyAdr'] * adr and (dry is not None and dry <= R['vcpDryUp']) and c[-1] >= l[-1]
    return dict(depths=depths, n=len(depths), contracting=contracting, pivot=pivot, dist=dist, dry=dry, tightN=run, tightTol=round(tol, 1), tight=tight, ready=bool(ready),
                baseDays=n - 1 - pb[0]['i'] if pb else None)

def burst(o, h, l, c, v, adr, ds):
    """Stockbee momentum burst within the last mbDays sessions. Type '4%': close >= +4% on volume above the prior day, prior day quiet
    (|move| <= 1% or down), close in the top 40% of the range. Type '3d10': up 10%+ over 3 days with each day up."""
    if not adr: return None   # ADR unknown: no burst rule may fire (the caller lists the symbol under adrUnknown)
    out = None
    for back in range(R['mbDays']):
        i = len(c) - 1 - back
        if i < 25: break
        ch = (c[i] / c[i - 1] - 1) * 100; prev = (c[i - 1] / c[i - 2] - 1) * 100; rg = h[i] - l[i]; dcr = (c[i] - l[i]) / rg if rg > 0 else 1.0
        rng5 = st.mean((h[k] - l[k]) / c[k] * 100 for k in range(i - 5, i)); quiet = rng5 <= R['mbQuietAdr'] * adr * 1.0
        if ch >= max(R['mbPct'], R['mbAdr'] * adr) and v[i] > v[i - 1] and prev <= R['mbPrevMax'] and dcr >= R['mbDcr'] and quiet:
            out = dict(kind='4%', d=ds[i], ago=back, ch=round(ch, 1), dcr=round(dcr, 2), vx=round(v[i] / v[i - 1], 1), quiet=quiet); break
        r3 = (c[i] / c[i - 3] - 1) * 100
        if r3 >= max(R['mb3d'], R['mb3dAdr'] * adr) and all(c[k] > c[k - 1] for k in range(i - 2, i + 1)):
            out = dict(kind='3 days', d=ds[i], ago=back, ch=round(r3, 1), dcr=round(dcr, 2), vx=round(v[i] / max(1, st.mean(SS.tail_list(v, SS.special_flags(ds), i - 3, 20))), 1), quiet=quiet); break
    return out

import numpy as np
def newhigh_flags(rl, c, last=120):
    """flags for the last `last` sessions (earlier ones False): value above the max of the previous rsHiWin sessions (needs 20+ before)."""
    n = len(c); W = R['rsHiWin']; a = np.array([np.nan if x is None else x for x in rl], float); p = np.array(c, float)
    fR, fP = [False] * n, [False] * n
    for i in range(max(20, n - last), n):
        lo_ = max(0, i - W); pr = a[lo_:i]; pr = pr[~np.isnan(pr)]
        fR[i] = bool(not np.isnan(a[i]) and pr.size and a[i] > pr.max()); fP[i] = bool(p[i] > p[lo_:i].max())
    return fR, fP
STK, SER = {}, {}
for s in ROWS:
    if s not in S or s not in EV: continue
    ds, b = bars(s)
    if not ds or ds[-1] != SESSION or len(ds) < 30: continue
    o, h, l, c, v = ([x[k] for x in b] for k in range(5)); sme = b[-1][6] >= 3
    r = ROWS[s]; rs = r.get('rs63Pctile'); adr = EV[s]['ind']['adr20']; liq = LIQ[s][NI] or 0
    T, hi52, lo52 = trend_template(c, h, l, rs)
    tp = sum(1 for _, x in T if x); tn = sum(1 for _, x in T if x is None)
    # RS line vs Nifty 500 and new high before price (10-session lookback, highs over up to 250 sessions)
    rl = [(ci / N500[d]) if d in N500 else None for d, ci in zip(ds, c)]
    nhR, nhP = newhigh_flags(rl, c)
    rec = [i for i in range(len(c) - R['rsLook'], len(c)) if nhR[i]]
    pxNh = any(nhP[len(c) - R['rsLook']:])
    rsNh = bool(rec); rsBefore = rsNh and not pxNh
    cp = cp_series(o, h, l, c, v); cp10 = sum(1 for x in cp[-10:] if x == 1); cp20 = sum(1 for x in cp[-20:] if x == 1); cpw20 = sum(1 for x in cp[-20:] if x == -1)
    V = vcp(o, h, l, c, v, adr); B = burst(o, h, l, c, v, adr, ds)
    fromHi = round((1 - c[-1] / hi52) * 100, 1); fromLo = round((c[-1] / lo52 - 1) * 100, 1)
    STK[s] = dict(tt=[[k, x] for k, x in T], tp=tp, tn=tn, rs=rs, fromHi=fromHi, fromLo=fromLo, liq=round(liq, 2), sme=sme, adr=adr,
                  rsNh=rsNh, rsBefore=rsBefore, rsNhDay=ds[rec[-1]] if rec else None, rsChg20=round((rl[-1] / rl[-21] - 1) * 100, 1) if rl[-1] and len(rl) > 21 and rl[-21] else None,
                  vcp=V, mb=B, cp10=cp10, cp20=cp20, cpw20=cpw20, th=r.get('sub'), ind_=r.get('ind'), v=EV[s]['verdict'][0], c=c[-1])
    k0 = max(0, len(ds) - 120); base_ = next((x for x in rl[k0:] if x), None)
    SER[s] = dict(d=ds[k0:], rs=[round(x / base_ * 100, 2) if x and base_ else None for x in rl[k0:]], nh=[ds[i] for i in range(k0, len(ds)) if nhR[i]],
                  pnh=[ds[i] for i in range(k0, len(ds)) if nhP[i]])

# ---- groups: % of members passing all 8 (members with enough history only) ----
def gpass(mem):
    m = [STK[s] for s in mem if s in STK and STK[s]['tn'] == 0]
    return (round(100 * sum(1 for x in m if x['tp'] == 8) / len(m)) if m else None, len(m), sorted((s for s in mem if s in STK and STK[s]['tp'] == 8), key=lambda s: -(STK[s]['rs'] or 0))[:5])
GT = {k: dict(zip(('pct', 'n', 'names'), gpass(g['members']))) for k, g in THEMES.items()}
GI = {k: dict(zip(('pct', 'n', 'names'), gpass(g['members']))) for k, g in INDS.items()}

# ---- market-wide % passing, 60 sessions: tt_rules.market_pct (same function as the Market tab, which runs it since 2016) ----
MP = market_series()   # same cached series the Market tab shows (complete Chartforge data, rules above)
MKT = [[d, None if pd.isna(MP.at[d, 'pct']) else float(MP.at[d, 'pct']), int(MP.at[d, 'n'])] for d in list(MP.index)[-61:]]
UNI = [s for s in STK if not STK[s]['sme'] and STK[s]['liq'] >= TT['mktLiqCr']]

# ---- named lists ----
TR = {k: (t['rank'][-1], t['climb']) for k, t in TE.items() if THEMES[k]['count'] >= 3}
by_rank = sorted(TR, key=lambda k: TR[k][0])[:R['lolTopGroups']]; by_climb = sorted(TR, key=lambda k: -TR[k][1])[:R['lolTopGroups']]
TOPG = set(by_rank) | set(by_climb)
def why_group(k): return ' & '.join(x for x, ok in ((f"rank #{TR[k][0]}", k in by_rank), (f"climbed {TR[k][1]:+d}", k in by_climb)) if ok)
def readiness(x):
    V = x['vcp']
    if not V: return 'no base'
    if V['ready']: return f"ready · {V['dist']:+.1f}% to pivot"
    if V['contracting']: return f"contracting · {V['dist']:+.1f}% to pivot"
    if V['tight']: return f"{V['tightN']} tight closes"
    return f"{V['dist']:+.1f}% to pivot" if V['dist'] > 0 else 'above pivot (extended)'
row = lambda s, **kw: dict(s=s, th=STK[s]['th'], rs=STK[s]['rs'], fromHi=STK[s]['fromHi'], v=STK[s]['v'], tp=STK[s]['tp'], tn=STK[s]['tn'], cp20=STK[s]['cp20'], liq=STK[s]['liq'], **kw)
liquid = lambda s: STK[s]['liq'] >= R['liqCr']

# leader of leaders = also one of the top lolTopInTheme names by RS rank inside its own theme
TOPIN = {}
for k, g in THEMES.items():
    for j, s in enumerate(sorted((s for s in g['members'] if s in STK and STK[s]['rs'] is not None), key=lambda s: -STK[s]['rs'])): TOPIN[s] = j + 1
LOL = [row(s, grp=why_group(STK[s]['th']), ready=readiness(STK[s]), inTheme=TOPIN.get(s)) for s, x in STK.items()
       if x['tp'] == 8 and (x['rs'] or 0) >= R['lolRs'] and x['th'] in TOPG and x['fromHi'] <= R['lolFromHigh'] and x['liq'] >= R['lolLiqCr'] and (TOPIN.get(s) or 99) <= R['lolTopInTheme']]
LOL.sort(key=lambda x: (-(x['rs'] or 0), x['fromHi']))
RSNH = [row(s, day=x['rsNhDay'], chg=x['rsChg20']) for s, x in STK.items() if x['rsBefore'] and liquid(s) and x['tp'] + x['tn'] >= 5]
RSNH.sort(key=lambda x: (-(x['tp']), -(x['rs'] or 0)))
READY = [row(s, depths=x['vcp']['depths'], pivot=x['vcp']['pivot'], dist=x['vcp']['dist'], dry=x['vcp']['dry'], tightN=x['vcp']['tightN'], contracting=x['vcp']['contracting'])
         for s, x in STK.items() if x['vcp'] and x['vcp']['ready'] and x['tp'] >= 6 and liquid(s)]
READY.sort(key=lambda x: (abs(x['dist']), -(x['rs'] or 0)))
MB = [row(s, kind=x['mb']['kind'], d=x['mb']['d'], ago=x['mb']['ago'], ch=x['mb']['ch'], dcr=x['mb']['dcr'], vx=x['mb']['vx'], quiet=x['mb']['quiet'], cp10=x['cp10'])
      for s, x in STK.items() if x['mb'] and liquid(s) and x['tp'] >= R['mbTp'] and (x['liq'] >= R['mbLiqCr'] or (x['rs'] or 0) >= R['mbLeaderRs'])]
MB.sort(key=lambda x: (x['ago'], -x['ch']))

TT8 = [s for s in STK if STK[s]['tp'] == 8]
out = dict(session=SESSION, adrDefinition=ADR_DEFINITION, adrUnknown=dict(n=sum(1 for v in G['MISSING'].values() if str(v).startswith('ADR unknown')), why='no vcp / burst rule fires without a known ADR', symbols=sorted(k for k, v in G['MISSING'].items() if str(v).startswith('ADR unknown'))[:200]), rules=R, counts=dict(stocks=len(STK), tt8=len(TT8), tt7=sum(1 for x in STK.values() if x['tp'] == 7), young=sum(1 for x in STK.values() if x['tn'] > 0),
           lol=len(LOL), rsnh=len(RSNH), rsnhAll=sum(1 for x in STK.values() if x['rsBefore']), ready=len(READY), vcpAll=sum(1 for x in STK.values() if x['vcp'] and x['vcp']['contracting']),
           tightAll=sum(1 for x in STK.values() if x['vcp'] and x['vcp']['tight']), mb=len(MB), mbToday=sum(1 for x in MB if x['ago'] == 0), topGroups=len(TOPG)),
           market=dict(series=MKT, universe=MKT[-1][2], note='tt_rules.market_series (Chartforge daily, same as the Market tab): stock list, non-SME, liquid (20-session median >= Rs 1 Cr) that day, 271+ bars; checks 1-7 (RS rank not stored per day)'),
           stocks={s: {k: x[k] for k in ('tt', 'tp', 'tn', 'fromHi', 'fromLo', 'rsNh', 'rsBefore', 'rsNhDay', 'rsChg20', 'vcp', 'mb', 'cp10', 'cp20', 'cpw20')} for s, x in STK.items()},
           themes=GT, industries=GI, topGroups=sorted(TOPG), lists=dict(lol=LOL, rsnh=RSNH, ready=READY, mb=MB))
write_json_atomic(os.path.join(OUT, 'leaders.json'), out, ensure_ascii=False, separators=(',', ':'))
os.makedirs(SER_DIR, exist_ok=True)
for s, x in SER.items(): write_json_atomic(os.path.join(SER_DIR, s + '.json'), x, separators=(',', ':'))
print(json.dumps(out['counts'])); print('market % passing (last 5):', MKT[-5:])
for k in ('lol', 'rsnh', 'ready', 'mb'): print(k, [x['s'] for x in out['lists'][k][:12]])

"""Build step: indicator values + edge signals/verdicts for every stock and theme on the Today screen.
Inputs: web/public/data/today_slice.json (legacy export, run export_today_slice.cjs first) and raw NSE full bhavcopy
(sec_bhavdata_full_DDMMYYYY.csv, unadjusted). Outputs (only under web/public/data):
  edge.json             per stock: ADR20, ADRMAX, RVOL20, DCR/DCR10, ChopScore, TI + direction, Volume Score, delivery, 5 signals, verdict;
                        per theme: 5 signals, verdict, 60-session derived rank + breadth series, top-3 members.
  edge_series/<SYM>.json  (git-ignored) 120-session closes, TI, delivery, DCR, green-day ranges for the drawer charts.
Rules: audit_20261010/today_rebuild/deeper_drawers/EDGE_RULES.md. Usage: python web/tools/build_edge.py"""
import os, sys, json, glob, statistics as st
from datetime import datetime
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, '..', 'public', 'data'); SER_DIR = os.path.join(OUT, 'edge_series')
sys.path.insert(0, H); from atomic_io import write_json_atomic
BHAV = os.environ.get('BHAV', 'C:/Users/satta/Downloads/koreanguy/data/bhavcopy'); N_SESS = int(os.environ.get('N_SESS', 600))
SL = json.load(open(os.path.join(OUT, 'today_slice.json'), encoding='utf-8'))
ROWS = {r['s']: r for r in SL['rows']}
SESSION = max(d for g in SL['groups']['theme'] for d, _ in (g.get('seq20') or [])) if SL['groups']['theme'] else None
RULES = dict(leaderRs=80, tiStrong=1.05, inZoneLoAdr=-0.5, zoneAdr=1.0, stretchAdr=2.0, minRr=2, catalystSess=15, minAdtvCr=3,
             climbPlaces=20, climbWindow=20, broadPct=50, minAccum=2, tradeablePasses=3, rankSessions=60)
sys.path.insert(0, H); import bhav_store as BS   # both file names + both layouts, keyed by the date inside each file
files = BS.sessions(upto=SESSION)[-N_SESS:]; DATES = [d for d, _ in files]
PREF = {'EQ': 0, 'BE': 1, 'BZ': 2, 'SM': 3, 'ST': 4}; S = {s: {} for s in ROWS}; TURN = {s: {} for s in ROWS}  # TURN = traded value, Rs Cr
for d, f in files:
    for x in BS.rows(f):
        sy, se = x['sym'], x['ser']
        if sy not in S or se not in PREF or None in (x['o'], x['h'], x['l'], x['c'], x['v']): continue
        prev = S[sy].get(d)
        if prev is None or PREF[se] < prev[6]:
            S[sy][d] = (x['o'], x['h'], x['l'], x['c'], x['v'], x['dp'], PREF[se], x['prev'])
            if x['turn'] is not None: TURN[sy][d] = x['turn'] / 100
_OUTL = os.environ.get('OUTLIER')  # check plan: inject a x10 bad print on the last session of one stock
if _OUTL and _OUTL in S and S[_OUTL]:
    _d = max(S[_OUTL]); _x = S[_OUTL][_d]; S[_OUTL][_d] = (_x[0], _x[1] * 10, _x[2], _x[3] * 10) + _x[4:]; TURN[_OUTL][_d] = (TURN[_OUTL].get(_d) or 0) * 10
SER = {s: [(d,) + S[s][d][:6] for d in sorted(S[s])] for s in S}   # (date,o,h,l,c,v,delivPct)
def sma(x, n): return sum(x[-n:]) / n if len(x) >= n else None
def ema_series(x, n):
    k = 2 / (n + 1); out = []; e = None
    for i, v in enumerate(x):
        e = v if e is None else v * k + e * (1 - k); out.append(e if i >= n - 1 else None)
    return out

# ---- legacy-matching ----
from adr import adr20_pct, adr20_detail, ADR_DEFINITION   # the one ADR20 (web/tools/adr.py): prior 20 bars / today's close, split-guarded
def adr20(b):   # None = ADR unknown (short history, bad bar, or an un-rescalable scale break); never a default
    v = adr20_pct([x[2] for x in b[-30:]], [x[3] for x in b[-30:]], [x[4] for x in b[-30:]], [x[1] for x in b[-30:]])
    return None if v is None else round(v, 2)
def adr_reason(b):
    r = adr20_detail([x[2] for x in b[-30:]], [x[3] for x in b[-30:]], [x[4] for x in b[-30:]], [x[1] for x in b[-30:]]).reason
    return 'zero range in the last 20 sessions (halted / locked at a circuit)' if r.startswith('ok') else r
def rvol20(b):  # build_theme_matrix: today's volume / mean of the previous 20 sessions
    if len(b) < 21: return None
    m = st.mean(x[5] for x in b[-21:-1]); return round(b[-1][5] / m, 2) if m else None
def dcr(bar):   # (close-low)/(high-low); 1.0 when high == low (legacy clRange rule)
    rng = bar[2] - bar[3]; return round((bar[4] - bar[3]) / rng, 3) if rng > 0 else 1.0
# ---- ADRMAX (SelfUnmade; X thread confirms lookback 250, top 15% of green candles, 125 -> 18.75 -> 19 candles) ----
def adrmax(b, look=250, frac=0.15, green='candle', denom='low'):
    w = b[-look:]; g = []
    for i, x in enumerate(w):
        pc = b[len(b) - len(w) + i - 1][4] if len(b) - len(w) + i - 1 >= 0 else None
        is_g = x[4] > x[1] if green == 'candle' else (pc is not None and x[4] > pc)
        if not is_g: continue
        den = x[3] if denom == 'low' else pc
        if den: g.append((x[2] - x[3]) / den * 100)
    if len(g) < 4: return None, 0, 0
    g.sort(reverse=True); k = max(1, int(round(len(g) * frac)))
    return round(sum(g[:k]) / k, 2), len(g), k
# ---- ChopScore (open source, CONFIRMED) ----
def chop_bar(x):
    o, h, l, c = x[1], x[2], x[3], x[4]
    body = abs((o - c) / o) * 100 if c >= o else abs((c - o) / c) * 100
    lh = abs((h - l) / l) * 100 if l else 0
    return None if lh == 0 else 100 - body / lh * 100
def chopscore(b, length=1000):
    v = [chop_bar(x) for x in b[-length:]]; v = [x for x in v if x is not None]
    return round(st.mean(v), 2) if v else None
# ---- Trend Intensity ----
def ti_series(b, fast=5, slow=65, kind='ema'):
    c = [x[4] for x in b]
    if kind == 'ema':
        f, s_ = ema_series(c, fast), ema_series(c, slow)
    else:
        f = [sum(c[i-fast+1:i+1]) / fast if i >= fast - 1 else None for i in range(len(c))]
        s_ = [sum(c[i-slow+1:i+1]) / slow if i >= slow - 1 else None for i in range(len(c))]
    return [round(a / z, 4) if a and z else None for a, z in zip(f, s_)]
def ti_bands(series, look=500):
    """INFERRED reading of 'minimum bullish/bearish intensity from the previous 500 bars': the lowest TI seen while the stock was in an
    up-leg (TI>1 and rising for 5 bars) and the highest TI seen in a down-leg (TI<1 and falling 5 bars). Closed code: the real rule may differ."""
    s = [x for x in series[-look-1:-1] if x is not None]; ups, dns = [], []
    for i in range(5, len(s)):
        if s[i] > 1 and all(s[j] > s[j-1] for j in range(i-4, i+1)): ups.append(s[i])
        if s[i] < 1 and all(s[j] < s[j-1] for j in range(i-4, i+1)): dns.append(s[i])
    return (round(min(ups), 4) if ups else None, round(max(dns), 4) if dns else None, len(s))
# ---- Volume Score (closed code; conditions + score rule from the author's description, combination INFERRED) ----
def vscore(b, look=90):
    out = {'count': 0, 'score': 0.0, 'hv1y': 0, 'hvq': 0, 'ppv': 0, 'events': []}
    if len(b) < 64 + look: return None
    for i in range(len(b) - look, len(b)):
        x = b[i]
        if not x[4] > x[1]: continue  # author: candles with close < open are ignored; use close > open
        v = x[5]; v50 = st.mean(y[5] for y in b[i-50:i]); rv = v / v50 if v50 else 0
        hv1y = i >= 252 and v > max(y[5] for y in b[i-252:i])
        hvq = v > max(y[5] for y in b[i-63:i])
        downs = [y[5] for y in b[i-10:i] if y[4] < y[1]]
        ppv = rv >= 2 or (bool(downs) and v > max(downs))
        if hv1y or hvq or ppv:
            out['count'] += 1; out['score'] += rv; out['hv1y'] += hv1y; out['hvq'] += hvq; out['ppv'] += ppv
            out['events'].append([x[0], round(rv, 2), 'HV1Y' if hv1y else 'HVQ' if hvq else 'PPV'])
    out['score'] = round(out['score'], 1); out['hv1yAvail'] = len(b) >= 252 + look
    return out

def r2(x, n=2): return None if x is None else round(x, n)
def ind_values(s):
    b = SER[s]
    if len(b) < 70 or b[-1][0] != SESSION: return None, None
    ti = ti_series(b); am, ng, k = adrmax(b); vs = vscore(b); rng = (b[-1][2] - b[-1][3]) / b[-1][3] * 100 if b[-1][3] else None
    a = adr20(b)
    v = dict(adr20=a, adrmax=am, rvol20=rvol20(b), dcr=dcr(b[-1]), dcr10=round(st.mean(dcr(x) for x in b[-10:]), 3), chop=chopscore(b), chop20=chopscore(b, 20),
             ti=r2(ti[-1], 3), tiRising=bool(ti[-1] and ti[-6] and ti[-1] > ti[-6]), vscore=vs['score'] if vs else None, vcount=vs['count'] if vs else None,
             deliv=b[-1][6], todayRange=r2(rng), thrust=bool(am and rng and rng > am))
    greens = sorted(((x[2] - x[3]) / x[3] * 100 for x in b[-250:] if x[4] > x[1] and x[3]), reverse=True)
    cl = [x[4] for x in b]; e21 = ema_series(cl, 21); s50 = [sum(cl[i-49:i+1]) / 50 if i >= 49 else None for i in range(len(cl))]
    ser = dict(d=[x[0] for x in b[-120:]], o=[x[1] for x in b[-120:]], h=[x[2] for x in b[-120:]], l=[x[3] for x in b[-120:]], c=[x[4] for x in b[-120:]], v=[x[5] for x in b[-120:]],
               ma21=[r2(x) for x in e21[-120:]], ma50=[r2(x) for x in s50[-120:]], ti=[r2(t, 3) for t in ti[-120:]], dl=[x[6] for x in b[-120:]],
               dcr=[dcr(x) for x in b[-20:]], greens=[round(g, 2) for g in greens], k=k)
    return v, ser
def ema_last(vals, n):
    k, e = 2 / (n + 1), None
    for x in vals: e = x if e is None else x * k + e * (1 - k)
    return e
POS = {d: i for i, d in enumerate(DATES)}
def _gaps(s):
    ds = sorted(S[s])[-251:]
    for a_, b_ in zip(ds, ds[1:]):
        pc, c0 = S[s][b_][7], S[s][a_][3]
        if POS[b_] == POS[a_] + 1 and pc and c0 and abs(pc / c0 - 1) > 0.03: yield b_
# A date where many stocks show the gap is a file/date problem (e.g. a missing or special session), not a corporate action.
_dc = {}
for s in ROWS:
    for d in _gaps(s): _dc[d] = _dc.get(d, 0) + 1
BAD_DATES = {d for d, n in _dc.items() if n > 25}
def ca_check(s):
    """NSE adjusts PREV_CLOSE for splits/bonuses/rights. A >3% gap between it and the actual previous session's close, on a date
    that is not market-wide (BAD_DATES), marks a corporate action inside the last 250 sessions: our unadjusted prices are unreliable."""
    hit = None
    for d in _gaps(s):
        if d not in BAD_DATES: hit = d
    return hit
# Corporate-action adjustment. The NSE full bhavcopy does NOT adjust PREV_CLOSE (checked: MWL 1:10 split on 2026-07-10 shows
# PREV_CLOSE 370.25 = the old close), so the adjustment source is the price gap itself: an overnight open/previous-close ratio
# below 0.72 (deeper than the 20% circuit) that matches a standard split/bonus factor within 6% is treated as a corporate action,
# (consecutive bars at most 7 calendar days apart, so the 2025-04-29 -> 2026-03-24 file gap is never read as a split),
# and every earlier bar is back-adjusted by that exact factor (prices x f, volume / f).
from math import log
CANDS = sorted({round(sf * bf, 4) for sf in (1, 1/2, 1/2.5, 1/4, 1/5, 1/10) for bf in (1, 1/2, 2/3, 1/3, 1/4, 1/5, 3/5)} - {1.0})
def _match(r):
    best = min(CANDS, key=lambda c: abs(log(r / c)))
    return best if abs(log(r / best)) < 0.06 else None
RAW_EV = {}
for s in ROWS:
    if s not in S: continue
    ds = sorted(S[s]); ev = []
    for a_, b_ in zip(ds, ds[1:]):
        c0, o1 = S[s][a_][3], S[s][b_][0]
        if (datetime.strptime(b_, '%Y-%m-%d') - datetime.strptime(a_, '%Y-%m-%d')).days <= 7 and c0 and o1 and o1 / c0 < 0.72 and (f := _match(o1 / c0)): ev.append((b_, f))
    RAW_EV[s] = ev
ADJ_BAD = BAD_DATES
ADJ = {}
for s, evs in RAW_EV.items():
    ds = sorted(S[s]); ev = evs
    if not ev: continue
    ADJ[s] = [[d, round(f, 4)] for d, f in ev]
    for d0 in ds:
        f = 1.0
        for d, k in ev:
            if d0 < d: f *= k
        if f != 1.0:
            o, h, l, c, v, dp, pr, pc = S[s][d0]
            S[s][d0] = (o * f, h * f, l * f, c * f, v / f if v else v, dp, pr, pc * f if pc else pc)
    SER[s] = [(d,) + S[s][d][:6] for d in ds]
def ca_check(s):
    """Corporate action in the last 60 sessions: prices are adjusted, but the legacy pivot/plan may still be in old units -> CHECK."""
    ev = [d for d, _ in ADJ.get(s, []) if POS[d] >= len(DATES) - 60]
    return ev[-1] if ev else None
IND, SERIES, MISSING, CA = {}, {}, {}, {}
for s in ROWS:
    v, ser = ind_values(s)
    if v and v['adr20']: IND[s], SERIES[s] = v, ser
    else: MISSING[s] = 'no bhavcopy bar on the session' if not SER[s] or SER[s][-1][0] != SESSION else ('under 70 sessions of history' if len(SER[s]) < 70 else 'ADR unknown: ' + adr_reason(SER[s]))
    if s in IND: CA[s] = ca_check(s)

def stock_eval(s):
    r, a = ROWS[s], IND.get(s)
    if not a or not a['adr20']: return None
    c = SER[s][-1][4]; adr = a['adr20']; plan = r.get('plan') or {}
    piv, src = plan.get('pivot'), 'plan pivot'
    if r.get('lcPivot'): piv, src = r['lcPivot'], 'base pivot'
    if piv is None: piv, src = round(ema_last([x[4] for x in SER[s][-160:]], 21), 2), '21-day average (no pivot)'
    unit = piv * adr / 100; ext = (c - piv) / unit
    zlo, zhi, stretch = r2(piv), r2(piv + RULES['zoneAdr'] * unit), r2(piv + RULES['stretchAdr'] * unit)
    state = 'below' if ext < RULES['inZoneLoAdr'] else 'in' if c <= zhi else 'near' if c <= stretch else 'stretched'
    hist = r.get('reactorHist') or []; nA = sum(h[2] == 'A' for h in hist); nD = sum(h[2] == 'D' for h in hist)
    target, stop = plan.get('target'), plan.get('stop'); rr = r2((target - c) / (c - stop), 1) if target and stop and c > stop else None
    ep, eS = (r.get('id') or {}).get('ep'), (r.get('id') or {}).get('eSess')
    stateTxt = {'in': f'in the entry zone ₹{zlo}–{zhi}', 'near': f'{ext:.1f} ADR above the pivot, just over the zone ₹{zlo}–{zhi}', 'stretched': f'stretched {ext:.1f} ADR above the pivot', 'below': f'{-ext:.1f} ADR below the pivot ₹{zlo}'}[state]
    chk = [
      dict(k='Leader', ok=(r.get('rs63Pctile') or 0) >= RULES['leaderRs'], v=f"RS {int(r.get('rs63Pctile') or 0)}"),
      dict(k='Momentum', ok=(a['ti'] or 0) >= RULES['tiStrong'] and a['tiRising'], v=f"TI {a['ti'] or 0:.2f} {'▲' if a['tiRising'] else '▼'}"),
      dict(k='Accumulation', ok=(nA > nD and nA >= 1) or (not hist and (a['deliv'] or 0) >= 60 and a['dcr10'] >= .6), v=f"{nA} strong / {nD} weak"),
      dict(k='Entry risk', ok=state == 'in' and (rr is None or rr >= RULES['minRr']), v=f"{ext:+.1f} ADR · {state}" + (f" · R:R {rr}" if rr is not None else '')),
      dict(k='Catalyst', ok=bool(ep) or (eS is not None and eS <= RULES['catalystSess']), v='EP' if ep else (f"results {eS}d ago" if eS is not None else 'none'))]
    passes = sum(x['ok'] for x in chk); L, M, A, E = (chk[i]['ok'] for i in range(4))
    risk = r2(stop) if stop else r2(piv - unit)
    ca = bool(r.get('caSuspect')) or bool(CA.get(s))
    hz = r.get('hazards') or []   # NSE calibration 2026-10-11: names that cannot be exited intraday never get an EDGE verdict
    blk = [z for z in hz if z in ('T2T', 'BE', 'BZ', 'CIRCUIT_2PCT', 'GSM') or (z.startswith('ASM') and z[3:].isdigit() and int(z[3:]) >= 2)]
    if blk and not ca: verdict = ['BLOCKED', f"hard to exit ({', '.join(blk)}): no plan card, no shortlist"]
    elif ca: verdict = ['CHECK', f"corporate action on {CA[s]} — prices adjusted, but the plan pivot may be in old units; check the chart" if CA.get(s) else "legacy corporate-action flag — prices may be unadjusted"]
    elif L and (M or A) and E: verdict = ['EDGE', f"leader {stateTxt} — risk below ₹{risk}"]
    elif L and (M or A) and state == 'near': verdict = ['WAIT', f"leader {stateTxt} — wait for ₹{zlo}–{zhi}"]
    elif L and (M or A) and state == 'stretched': verdict = ['WAIT', f"leader but {stateTxt} — wait for a pullback to ₹{zlo}–{zhi}"]
    elif L and (M or A): verdict = ['WATCH', f"leader {stateTxt} — needs to reclaim ₹{zlo}"]
    elif passes >= 3: verdict = ['WATCH', f"{passes}/5 signals but not a leader yet"]
    else: verdict = ['NO EDGE', f"{passes}/5 signals — " + ', '.join(x['k'].lower() for x in chk if not x['ok']) + ' failing']
    return dict(c=c, ind=a, checks=[[x['k'], x['ok'], x['v']] for x in chk], passes=passes, verdict=verdict, state=state, ext=r2(ext, 2),
                pivot=r2(piv), pivotSrc=src, zone=[zlo, zhi], stretch=stretch, risk=risk, rr=rr, nA=nA, nD=nD, ep=bool(ep), eSess=eS, eDate=(r.get('id') or {}).get('eDate'), ca=ca, caDate=CA.get(s), adj=ADJ.get(s))
EV = {s: e for s in ROWS if (e := stock_eval(s))}

THEMES = {g['name']: g for g in SL['groups']['theme']}; INDS = {g['name']: g for g in SL['groups']['industry']}
NR = RULES['rankSessions']; W = DATES[-(NR + 1):]
# ---- Group aggregation (MEDIAN_REPLACEMENT_PLAN.md, approved 2026-10-11) ----
# Weight = 20-session median traded value (Rs Cr; the median is kept here on purpose: one block deal must not set the weight),
# capped at 25% of the group (excess redistributed). Leaders = top max(3, 20%) members by the window return among names with
# >= Rs 1 Cr/day. Market = Nifty 500 (chartforge index-<YYYY>.parquet).
CAP, LEAD_N, LEAD_FRAC, LIQ_MIN = 0.10, 3, 0.20, 1.0
# Second pass (approved 2026-10-11): weight = cap^0.7 x turnover^0.3, 10% cap (tools/weights.py); bad-price guard (20% band unless a
# split/bonus explains it) drops a stock from any return window containing that day.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import weights as WT
BAD = {}; BADLIST = []
for s_ in S:
    ds_ = sorted(S[s_]); bd = WT.bad_days(ds_, [S[s_][d][3] for d in ds_])
    if bd: BAD[s_] = {d for d, _ in bd}; BADLIST += [dict(s=s_, d=d, move=m) for d, m in bd if d in POS]
LIQ = {}
for s_ in S:
    tv = [TURN[s_].get(d) for d in DATES]; out = []
    for i in range(len(DATES)):
        w = [x for x in tv[max(0, i - 19): i + 1] if x is not None]; out.append(st.median(w) if w else None)
    LIQ[s_] = out
WT.set_ratio([(WT.cap_cr(s_, S[s_][DATES[-1]][3]) if DATES[-1] in S[s_] else None, LIQ[s_][-1]) for s_ in S])
WGT = {s_: [WT.raw_weight(WT.cap_cr(s_, S[s_][d][3]) if d in S[s_] else None, LIQ[s_][i]) for i, d in enumerate(DATES)] for s_ in S}
def capped(w): return WT.capped(w)
def _old_capped(w):
    tot = sum(w)
    if not tot: return [1 / len(w)] * len(w)
    w = [x / tot for x in w]
    if len(w) < 4: return w
    for _ in range(20):
        over = [x > CAP + 1e-12 for x in w]
        if not any(over): break
        ex = sum(x - CAP for x, o in zip(w, over) if o); free = sum(x for x, o in zip(w, over) if not o)
        w = [CAP if o else (x + ex * x / free if free else x) for x, o in zip(w, over)]
    return w
def _clean(s, i, n):
    b = BAD.get(s)
    return not b or not any(DATES[j] in b for j in range(i - n + 1, i + 1))
def _rets(syms, i, n):
    return [(S[s][DATES[i]][3] / S[s][DATES[i - n]][3] - 1, s) for s in syms if s in S and DATES[i] in S[s] and DATES[i - n] in S[s] and _clean(s, i, n)]
def tw_ret(syms, i, n):
    rr = _rets(syms, i, n)
    if not rr: return None
    w = capped([WGT[s][i] for _, s in rr]); return sum(r * x for (r, _), x in zip(rr, w))
def lead_ret(syms, i, n):
    rr = _rets(syms, i, n); liq = [r for r, s in rr if (LIQ[s][i] or 0) >= LIQ_MIN] or [r for r, _ in rr]
    if not liq: return None
    k = max(LEAD_N, -(-len(liq) * LEAD_FRAC // 1)); k = int(min(k, len(liq))); top = sorted(liq, reverse=True)[:k]
    return sum(top) / len(top)
def med_ret(syms, i, n):  # OLD rule, kept only for the old-vs-new comparison
    v = [r for r, _ in _rets(syms, i, n)]
    return st.median(v) if v else None
import pyarrow.parquet as _pq, pyarrow as _pa
_CF = os.environ.get('CHARTFORGE', 'C:/Users/satta/Downloads/koreanguy/chartforge')
_yrs = sorted({d[:4] for d in DATES})
_IX = _pa.concat_tables([_pq.read_table(os.path.join(_CF, 'data', 'daily', f'index-{y}.parquet'), columns=['symbol', 'date', 'close']) for y in _yrs]).to_pandas()
_IX = _IX[_IX.symbol == 'NIFTY500']; N500 = {str(d)[:10]: c for d, c in zip(_IX.date, _IX.close)}
def n500_ret(i, n):
    a, b = N500.get(DATES[i]), N500.get(DATES[i - n])
    return a / b - 1 if a and b else None
RANK_FN = lead_ret
def ranks(G):
    rh = {k: [] for k in G}
    for i in range(len(DATES) - (NR + 1), len(DATES)):
        sc = sorted(((RANK_FN(g['members'], i, 63), k) for k, g in G.items()), key=lambda x: -(x[0] if x[0] is not None else -9))
        for j, (_, k) in enumerate(sc): rh[k].append(j + 1)
    return rh
# Industries are judged with the theme rules; their parent is the sector (members = all stocks of the sector's industries).
SECTORS = {}
for g in INDS.values(): SECTORS.setdefault(g.get('sector'), []).extend(g['members'])
def breadth(syms, i):
    v = []
    for s in syms:
        cl = [S[s][d][3] for d in DATES[i - 49:i + 1] if d in S[s]]
        if len(cl) >= 45: v.append(cl[-1] > st.mean(cl))
    return round(100 * sum(v) / len(v)) if v else None
def theme_eval(k, G, RH, parent):
    g = G[k]; mem = [s for s in g['members'] if s in ROWS]; rk = RH[k]; i0 = len(DATES) - (NR + 1)
    br = [breadth(mem, i0 + j) for j in range(NR + 1)]
    climb = rk[-1 - RULES['climbWindow']] - rk[-1]; low_j = max(range(len(rk) - 1), key=lambda j: (rk[j], j)); since = W[low_j]
    sinceTxt = datetime.strptime(since, '%Y-%m-%d').strftime('%b %d')
    hist = [h for s in mem for h in (ROWS[s].get('reactorHist') or [])]; nA = sum(h[2] == 'A' for h in hist); nD = sum(h[2] == 'D' for h in hist)
    pm = parent(g); pl = 'sector' if G is INDS else 'ind'
    t20, i20 = tw_ret(mem, len(DATES) - 1, 20), tw_ret(pm, len(DATES) - 1, 20)
    ms = sorted((s for s in mem if s in EV and not EV[s]['ca']), key=lambda s: (-EV[s]['passes'], -(ROWS[s].get('rs63Pctile') or 0)))
    trad = [s for s in ms if EV[s]['passes'] >= RULES['tradeablePasses'] and EV[s]['checks'][0][1] and (ROWS[s].get('adtvCr') or 0) >= RULES['minAdtvCr']]
    b0, b10 = br[-1] or 0, br[-11] or 0
    chk = [
      ['Climbing', climb >= RULES['climbPlaces'], f"{climb:+d} places · #{rk[-1]}/{len(G)}"],
      ['Broadening', b0 >= RULES['broadPct'] and b0 >= b10, f"{b0}% > 50-day ({b0 - b10:+d} in 10d)"],
      ['Accumulation', nA > nD and nA >= RULES['minAccum'], f"{nA} strong / {nD} weak"],
      ['Beats parent', t20 is not None and i20 is not None and t20 > i20, f"{t20*100:+.1f}% vs {pl} {i20*100:+.1f}%" if t20 is not None and i20 is not None else 'n/a'],
      ['Tradeable', bool(trad), ', '.join(trad[:3]) or 'none']]
    p = sum(x[1] for x in chk)
    if len(mem) < 3: verdict = ['THIN', f"only {len(mem)} stock{'s' if len(mem) != 1 else ''} — judge the stock, not the group"]
    elif chk[0][1] and chk[1][1] and chk[2][1]: verdict = ['EDGE', f"money rotating in since {sinceTxt}, broadening with accumulation — " + (f"act in {', '.join(trad[:2])}" if trad else f"no member at a low-risk entry yet; watch {', '.join(ms[:2])}")]
    elif chk[4][1] and not chk[1][1]: verdict = ['NARROW', f"one-stock move — trade {trad[0]}, not the group"]
    elif chk[0][1]: verdict = ['WATCH', f"climbing since {sinceTxt} but " + ', '.join(x[0].lower() for x in chk if not x[1]) + ' failing']
    else: verdict = ['NO EDGE', f"{p}/5 signals — " + ', '.join(x[0].lower() for x in chk if not x[1]) + ' failing' + (f"; best member {ms[0]} ({EV[ms[0]]['verdict'][0]})" if ms else '')]
    return dict(checks=chk, passes=p, verdict=verdict, since=since, sinceTxt=sinceTxt, climb=climb, nA=nA, nD=nD, t20=r2(t20 * 100 if t20 is not None else None, 1), ind20=r2(i20 * 100 if i20 is not None else None, 1),
                rank=rk, breadth=br, top=[[s, EV[s]['passes'], EV[s]['verdict'][0]] for s in ms[:3]], n=len(mem))
RT, RI = ranks(THEMES), ranks(INDS)
TE = {k: theme_eval(k, THEMES, RT, lambda g: (INDS.get(g['ind']) or {}).get('members', [])) for k in THEMES}
IE = {k: theme_eval(k, INDS, RI, lambda g: SECTORS.get(g.get('sector'), [])) for k in INDS}
# ---- Map phases (map-rebuild). Level = 3-month median return minus the market's (pp); direction = change of that gap over 10 sessions (RS momentum).
PH = dict(level=0.0, dirSess=10, levelBand=4.0, dirBand=8.0, walk=40, minN=4, wk=5, top=25, brMove=10, accMaxT20=2.0, distMinT20=-1.0, oneShare=0.6, oneMinN=4)
MKT = [s for s in ROWS if s in S]; I_ = len(DATES) - 1
_mk = {}
MKT_FN = lambda i: n500_ret(i, 63)
GRP_FN = tw_ret
def mret(i):
    if i not in _mk: _mk[i] = MKT_FN(i)
    return _mk[i]
def rel(mem, i):
    g, m = GRP_FN(mem, i, 63), mret(i)
    return None if g is None or m is None else (g - m) * 100
def phase_of(mem, i, rkc):  # rkc = places climbed over 20 sessions, the tie-break when the RS gap barely moved
    r, r0 = rel(mem, i), rel(mem, i - PH['dirSess'])
    if r is None or r0 is None: return None, r, None
    d = r - r0; strong = r >= PH['level']; up = d > PH['dirBand'] or (abs(d) <= PH['dirBand'] and rkc >= 0)
    return ('POWERING UP' if strong and up else 'COOLING OFF' if strong else 'TURNING UP' if up else 'FALLING BACK'), r, d
def rel_walk(mem):  # rel and d10 for the last `walk` sessions (oldest first)
    out = []
    for i in range(I_ - PH['walk'], I_ + 1):
        r, r0 = rel(mem, i), rel(mem, i - PH['dirSess'])
        out.append(None if r is None or r0 is None else (r, r - r0))
    return out
def hyst(seq, lb, db):  # hysteresis: keep the last level/direction unless the new reading clears the band on the other side
    L = D = None; st_ = []
    for x in seq:
        if x is None: st_.append(None); continue
        r, d = x
        if L is None: L, D = r >= 0, d >= 0
        if L and r < -lb: L = False
        elif not L and r > lb: L = True
        if D and d < -db: D = False
        elif not D and d > db: D = True
        st_.append('POWERING UP' if L and D else 'COOLING OFF' if L else 'TURNING UP' if D else 'FALLING BACK')
    return st_
def edge_core(rk, br, mem, end):  # Climbing + Broadening + Accumulation at session offset `end` (0 = today, -5 = a week ago)
    j = len(rk) - 1 + end; cw = RULES['climbWindow']
    climb = rk[j - cw] - rk[j]; b0, b10 = br[j] or 0, br[j - 10] or 0; cut = W[j]
    hist = [h for s in mem for h in (ROWS[s].get('reactorHist') or []) if h[0] <= cut]; nA = sum(h[2] == 'A' for h in hist); nD = sum(h[2] == 'D' for h in hist)
    return climb >= RULES['climbPlaces'] and b0 >= RULES['broadPct'] and b0 >= b10 and nA > nD and nA >= RULES['minAccum']
def phase_block(G, RH, EVAL):
    out = {}
    for k, g in G.items():
        mem = [s for s in g['members'] if s in ROWS and s in S]
        if not mem: continue
        rk = RH[k]; seq = rel_walk(mem); WALKS[(id(G), k)] = (len(mem), seq); hs = hyst(seq, PH['levelBand'], PH['dirBand']) if len(mem) >= PH['minN'] else [None] * len(seq)
        ph, phw = hs[-1], hs[-1 - PH['wk']]; r, d = (seq[-1] or (None, None))
        e = EVAL.get(k) if EVAL else None
        br = e['breadth'] if e else [breadth(mem, I_ - j) for j in (10, 0)]
        b0, b10 = br[-1], br[-11] if e else br[0]
        t20 = tw_ret(mem, I_, 20); t20 = None if t20 is None else t20 * 100
        hist = [h for s in mem for h in (ROWS[s].get('reactorHist') or [])]; nA = sum(h[2] == 'A' for h in hist); nD = sum(h[2] == 'D' for h in hist)
        db = None if b0 is None or b10 is None else b0 - b10
        warn = None
        if t20 is not None and db is not None:
            if nA >= 2 and nA > nD and db > 0 and t20 <= PH['accMaxT20']: warn = 'acc'
            elif ((nD >= 2 and nD > nA) or db <= -PH['brMove']) and t20 >= PH['distMinT20']: warn = 'dist'
        div = None
        if t20 is not None and db is not None:
            if t20 > 0 and db <= -PH['brMove']: div = 'narrowing'
            elif t20 <= 0 and db >= PH['brMove']: div = 'early'
        one = None
        rr = sorted(((S[s][DATES[I_]][3] / S[s][DATES[I_ - 20]][3] - 1) * 100, s) for s in mem if DATES[I_] in S[s] and DATES[I_ - 20] in S[s])
        P = sum(x for x, _ in rr if x > 0)
        if len(rr) >= PH['oneMinN'] and P > 0 and rr[-1][0] / P >= PH['oneShare']: one = [rr[-1][1], round(rr[-1][0] / P, 2)]
        out[k] = dict(few=len(mem) < PH['minN'], ph=ph, phWk=phw, rel=r2(r, 1), d10=r2(d, 1), rk=rk[-1], rk5=rk[-6] - rk[-1], rk20=rk[-21] - rk[-1], rkWk=rk[-6], n=len(G),
                      br=b0, dbr=db, t20=r2(t20, 1), nA=nA, nD=nD, warn=warn, div=div, one=one,
                      edge=(e['verdict'][0] == 'EDGE') if e else None, edgeWk=edge_core(rk, br, mem, -PH['wk']) if e else None)
    return out
WALKS = {}
SECG = {k: {'members': v} for k, v in SECTORS.items() if k}
RS_ = ranks(SECG)
from collections import Counter
def _share(G, lb, db):
    v = [hyst(s, lb, db) for (g, k), (n, s) in WALKS.items() if g == id(G) and n >= PH['minN']]
    v = [h for h in v if h[-1] and h[-1 - PH['wk']]]; return round(100 * sum(h[-1] != h[-1 - PH['wk']] for h in v) / max(1, len(v)), 1)
# Re-tune the calming bands on the new (turnover-weighted vs Nifty 500) scale: pick the pair whose weekly change is 10-20% for both
# themes and industries, closest to 15%; ties -> the smaller bands.
_ = phase_block(INDS, RI, None), phase_block(THEMES, RT, None)
GRID = [(lb, db) for lb in (2, 3, 4, 5, 6, 8) for db in (4, 6, 8, 10, 12, 15)]
TUNE = {f"{lb}/{db}": (_share(THEMES, lb, db), _share(INDS, lb, db)) for lb, db in GRID}
ok = [(abs(t - 15) + abs(i - 15), lb + db, lb, db) for lb, db in GRID for t, i in [TUNE[f"{lb}/{db}"]] if 10 <= t <= 20 and 10 <= i <= 20]
if ok: _, _, PH['levelBand'], PH['dirBand'] = min(ok)
else: _, _, PH['levelBand'], PH['dirBand'] = min((abs(TUNE[f"{lb}/{db}"][0] - 15) + abs(TUNE[f"{lb}/{db}"][1] - 15), lb + db, lb, db) for lb, db in GRID)
PH['tuneGrid'] = TUNE; PH['method'] = 'group = cap^0.7 x turnover^0.3 weighted (10% cap) 63-session return minus Nifty 500, bad prices dropped; rank = leaders (top 3 / 20%)'
WALKS.clear()
PHASE = dict(rules=PH, sectors=phase_block(SECG, RS_, None), industries=phase_block(INDS, RI, IE), themes=phase_block(THEMES, RT, TE))
PH['weeklyChange'] = dict(themes=_share(THEMES, PH['levelBand'], PH['dirBand']), industries=_share(INDS, PH['levelBand'], PH['dirBand']))
print('TUNE chosen', PH['levelBand'], PH['dirBand'], PH['weeklyChange'])
print('PHASES', {k: dict(Counter(v['ph'] for v in PHASE[k].values())) for k in ('sectors', 'industries', 'themes')})
# Rebased indexes for the dashboards: turnover-weighted (25% cap, weights fixed at the window start) member return since the first of
# the last 120 sessions (%), per group; the market line is the Nifty 500.
ID = DATES[-120:]; _i0 = DATES.index(ID[0])
def idx(syms):
    mem = [s for s in syms if s in S and ID[0] in S[s] and _clean(s, len(DATES) - 1, len(ID) - 1)]
    if not mem: return [None] * len(ID)
    w = dict(zip(mem, capped([WGT[s][_i0] for s in mem]))); out = []
    for d in ID:
        v = [(S[s][d][3] / S[s][ID[0]][3] - 1, w[s]) for s in mem if d in S[s]]; tw = sum(x for _, x in v)
        out.append(round(sum(r * x for r, x in v) / tw * 100, 2) if tw else None)
    return out
IDX = dict(market=[round((N500[d] / N500[ID[0]] - 1) * 100, 2) if d in N500 and ID[0] in N500 else None for d in ID], themes={k: idx(g['members']) for k, g in THEMES.items()}, industries={k: idx(g['members']) for k, g in INDS.items()}, sectors={k: idx(v) for k, v in SECTORS.items() if k})
# Surge follow-through per stock: close 5 sessions after each reactor surge (None when too recent).
for s, e in EV.items():
    ds = [x[0] for x in SER[s]]; cs = [x[4] for x in SER[s]]; sf = []
    for d, sc, dr in (ROWS[s].get('reactorHist') or []):
        i = ds.index(d) if d in ds else -1
        sf.append([d, sc, dr, round((cs[i + 5] / cs[i] - 1) * 100, 2) if 0 <= i and i + 5 < len(cs) else None])
    e['sf'] = sf
cnt = lambda d: {v: sum(1 for e in d.values() if e['verdict'][0] == v) for v in sorted({e['verdict'][0] for e in d.values()})}
out = dict(session=SESSION, adrDefinition=ADR_DEFINITION, rules=RULES, rankDates=W, missing=MISSING, caBadDates=sorted(ADJ_BAD), counts=dict(stocks=len(EV), missing=len(MISSING), themes=len(TE), industries=len(IE), stockVerdicts=cnt(EV), themeVerdicts=cnt(TE), industryVerdicts=cnt(IE), caCheck=sum(e['ca'] for e in EV.values()), adjusted=len(ADJ)),
           stocks=EV, themes=TE, industries=IE, idxDates=ID, idx=IDX, phase=PHASE)
out['badPrices'] = BADLIST[-200:]; out['counts']['badPrices'] = len(BADLIST)
write_json_atomic(os.environ.get('EDGE_OUT') or os.path.join(OUT, 'edge.json'), out, ensure_ascii=False, separators=(',', ':'))
os.makedirs(SER_DIR, exist_ok=True)
for s, ser in ({} if os.environ.get('EDGE_OUT') else SERIES).items(): write_json_atomic(os.path.join(SER_DIR, s + '.json'), ser, separators=(',', ':'))
print(json.dumps(out['counts'], ensure_ascii=False))
for s in ('STLNETWORK', 'HLEGLAS'): print(s, ascii((EV[s]['verdict'], EV[s]['state'], EV[s]['c'], EV[s]['zone'])))

"""Build step: SETUPS tab (web/audit_20261010/setups/SETUPS_PLAN.md, approved 2026-10-11).
All 17 legacy setup types, plain-language names + explainers, trade plan (trigger / stop / target), one ranking, regime cap.
Inputs : tools/.leaders_cache.pkl (build_edge series, same bars as Leaders), leaders.json (trend template, the ONE base/VCP definition,
         constructive days), today_slice.json (legacy-builder tags that need feeds: EP_EVENT, EP_DELAYED, UNVERIFIED, EP_AHEAD,
         REACTOR_SURGE, ACCUM_IN_BASE), ep.json / ipo.json (links), monitor.json (regime verdict).
Price-only detectors are recomputed here with the fixed, vendored code (vendor/usic_setups.py) + ports of the legacy rules.
Output : public/data/setups.json.   Usage: python web/tools/build_setups.py"""
import os, sys, json, pickle, math, time
H = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(H, '..', '..')); OUT = os.path.join(H, '..', 'public', 'data')
sys.path.insert(0, ROOT); sys.path.insert(0, H)
from atomic_io import write_json_atomic
from vendor.usic_setups import (hvc_reclaim, ma_reclaim, flat_base_cheat, undercut_and_rally, three_bar_reset, base_on_base,
                                d2_inside_day_continuation, avwap_pocket_pivot)
from focus_rank import (ADR_EXPANSION_MIN, ADRMAX_FLOOR, focus_order, high_volume_history, path_linearity,
                        selection_decision, simple_volume_history,
                        validate_daily_history)
import adr as ADR
import features as FEAT
import build_ipo as IPOB          # PE_IPO: Chhirag IPO base class and breakout gate (build_ipo.py)
import snipes as SNP
import risk_profile as PROF   # EGE W0: web/tools/risk_profile.py
import pe_survival as SURV    # PE_SURVIVAL: RC_t, loss / conviction state, liquidity, turnover, stop rules, validators (same profile)
import weights as W
import shared_selection
import coil_breadth as CB         # FLOW: true RMV tightness (today_slice rows[].rmv), adr20Pct, prime coil zone
import setup_edge_stats as ES     # SETUPS: win rate, net mean R with CI, n (replaces the stop-saturated median)
import snipe_ledger as LEDGER     # cost tiers for net R (same model as the forward ledger)
t0 = time.time()
G = pickle.load(open(os.path.join(H, '.leaders_cache.pkl'), 'rb'))
S, DATES, ROWS, TE, THEMES, EV, SESSION = (G[k] for k in ('S', 'DATES', 'ROWS', 'TE', 'THEMES', 'EV', 'SESSION'))
J = lambda f: json.load(open(os.path.join(OUT, f), encoding='utf-8'))
LD, SL, EPJ, IPJ, MON = J('leaders.json'), J('today_slice.json'), J('ep.json'), J('ipo.json'), J('monitor.json')
_rd_path = os.path.join(OUT, 'readings.json')
RD = {}
if os.path.exists(_rd_path):
    _rj = json.load(open(_rd_path, encoding='utf-8'))
    RD = (_rj.get('stocks') or {}) if _rj.get('session') == SL.get('session') else {}
    if not RD and _rj.get('stocks'): print(f"readings {_rj.get('session')} != {SL.get('session')}; score unchanged", file=sys.stderr)
SLR = {r['s']: r for r in SL['rows']}
# edge.json is the only feed that carries the industry ADRMAX / delivery / DCR readings the 5-gate matrix needs.
# Reading it once here keeps every downstream record (stocks, cards, flow cohort) on the same numbers.
EDGEIND = {k: (v.get('ind') or {}) for k, v in (J('edge.json').get('stocks') or {}).items()}
_surv = os.path.join(ROOT, 'design', 'data', 'surveillance_asm_esm.json')
SURV_REASONS = {}   # symbol -> why it is blocked / unclear (shown in the card's flags); ASM stage 1 is a flag only and is worded by hz_flag
if os.path.exists(_surv):
    # W2/F5: stage parsing lives in tools/fetch_surveillance.py (same code that wrote `stages` / `stageNum`); loaded by path so no name on sys.path is shadowed.
    import importlib.util
    _sp = importlib.util.spec_from_file_location('fetch_surveillance', os.path.join(ROOT, 'tools', 'fetch_surveillance.py'))
    FS = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(FS)
    _doc = json.load(open(_surv, encoding='utf-8'))
    _lists = _doc.get('lists') or {}
    for s in sorted(set(_lists.get('GSM') or []) | set(_lists.get('ASM') or [])):
        row = SLR.get(s)
        if row is None: continue
        _tok, _why = FS.surveillance_hazards(_doc, s)
        row['hazards'] = list(row.get('hazards') or []) + [z for z in _tok if z not in (row.get('hazards') or [])]
        _w = [x for x in _why if not x.endswith('flag only')]
        if _w: SURV_REASONS[s] = _w
    _n = lambda k: len((_doc.get('stageNum') or {}).get(k) or {})
    print(f"surveillance applied: GSM {len(_lists.get('GSM') or [])} names; ASM {len(_lists.get('ASM') or [])} names, "
          f"{_n('ASM')} with a stage ({sum(1 for z in SLR.values() if any(h.startswith('ASM') and h[3:].isdigit() and int(h[3:]) >= 2 for h in z.get('hazards') or []))} blocked at stage 2+)"
          + ('' if _doc.get('stages') else '; this artifact has no `stages` map (old fetch) so ASM2+ cannot block - rerun tools/fetch_surveillance.py'), file=sys.stderr)
VERDICT = MON['verdict']['verdict']
CAP = {'ATTACK': 8, 'SELECTIVE': 5}.get(VERDICT, 3)
SHIFT = {'ATTACK': 0.5, 'SELECTIVE': 0.0}.get(VERDICT, -0.5)
STYLE = {'ATTACK': 'E1', 'SELECTIVE': 'E2'}.get(VERDICT, 'E3')
STYLE_WORDS = {'E1': 'buy as it trades through the trigger (buy-stop order)', 'E2': 'buy on a strong close above the trigger, at most trigger + half a normal day',
               'E3': 'wait for the price to come back to the trigger and buy there with a limit order (valid 3 sessions)'}
R = dict(liqCr=5.0, leaderTp=6, leaderRs=70, atBand=0.5, extBand=1.5, chaseBand=3.0, ipoAt=1.0, ipoExt=2.5, ipoChase=4.0, below=-0.5, almostAdr=-3.0,
         stopNormal=2.5, stopWide=4.0, ipoStopNormal=3.5, ipoStopWide=5.0, refusePct=25.0, minRR=1.5, adrK=4, swingK=5, histSessions=15)

# ---- the 17 types: plain name, short code for the matrix, family, explainer (what / trigger / stop) ----
T = [
 ('EP_EVENT', 'Results-day gap', 'EP', 'event', 'A stock gaps or jumps 5%+ on heavy volume on the day it reports results. Entry: above the results-day high. Stop: under the results-day low.'),
 ('EP_DELAYED', 'Results drift', 'EP', 'event', 'Days or weeks after a strong results jump, the stock holds the top of that day and rests above its 20-day line. Entry: above the results-day high. Stop: under the results-day low.'),
 ('UNVERIFIED', 'Surge, no news', 'EP', 'event', 'A big up day on very heavy volume with no results filed. It may be news we cannot see. Entry: above that day\'s high. Stop: under that day\'s low, never more than 2.5 normal days.'),
 ('EP_AHEAD', 'Quiet before results', 'EP', 'event', 'A tight, quiet stock above its 20 and 50-day lines, about one quarter after its last results. Entry: above the 10-day range high. Stop: under the 10-day low. Results day is a risk.'),
 ('IPO_BREAKOUT', 'New listing breakout', 'IPO', 'ipo', 'A recent listing breaks above the top of its first base (no more than 28% deep) on good volume. Entry: above the base high. Stop: under the base low.'),
 ('IPO_SETUP', 'New listing near the top', 'IPO', 'ipo', 'A recent listing sits within 4% under the top of its first base. Entry: above the base high. Stop: under the base low.'),
 ('MA_PULLBACK', 'Pullback to the 10/20-day line', 'PB', 'trend', 'In an uptrend, the stock dips at least half a normal day off its high back to within half a normal day of its 10 or 20-day line on light volume. Entry: above the high of the pullback day. Stop: under that day\'s low or a little under the line.'),
 ('MA_RECLAIM', 'Shakeout below the 20-day, then back', 'MR', 'trend', 'In an uptrend, the stock dips under its 20-day line, then closes back above it on more volume. Entry: above today\'s high. Stop: under the dip low.'),
 ('HVC_RECLAIM', 'Back above the big-volume day', 'HV', 'trend', 'A day with 2.5x normal volume set a price level. The stock fell under it and has now closed back above it. Entry: above today\'s high. Stop: under the low since that day.'),
 ('UNDERCUT_RALLY', 'Undercut and rally', 'UR', 'trend', 'The stock dips under its recent swing low, shakes out sellers, and closes back above it. Entry: above today\'s high. Stop: under the undercut low.'),
 ('SQUEEZE', 'Squeeze: ranges shrinking', 'SQ', 'base', 'Daily ranges shrink to under 80% of normal inside a 10-day box no wider than 3 normal days above the 20 and 50-day lines, on quiet volume. Entry: above the box high. Stop: under the box low.'),
 ('FLAT_BASE_CHEAT', 'Tight flat base near the high', 'FB', 'base', 'The stock sits within 3% of its 20-day ceiling with a small range and dry volume. Entry: above the ceiling. Stop: under the 10-day low.'),
 ('BASE_ON_BASE', 'Base on top of a base', 'BB', 'base', 'After one breakout, a second, shallower base forms above the first, over a rising 50-day line. Entry: above the second base high. Stop: under the second base low.'),
 ('AVWAP_PP', 'Volume pivot at the swing-low VWAP', 'AV', 'base', 'Today is an up day on more volume than any down day in 10 sessions, closing just above the average price paid since the last swing low. Entry: above today\'s high. Stop: under that average price or today\'s low.'),
 ('HTF', 'High tight flag', 'HT', 'momentum', 'The stock rose 90%+ in 8 weeks, then rested in a flag no more than 25% deep and closes near the flag top. Entry: above the flag high. Stop: under the flag low.'),
 ('D2_CONTINUATION', 'Day-2 inside day, then break', 'D2', 'momentum', 'Day 1 jumps 2-4 normal days (about 8-16%) on 2x volume, day 2 rests inside day 1 on light volume, day 3 closes above day 1. Entry: above day 1\'s high. Stop: under day 2\'s low.'),
 ('THREE_BAR_RESET', 'Three-bar reset (signal only)', '3B', 'momentum', 'After a jump of 1.75+ normal days, three bars of lower highs on falling volume, then a close above yesterday\'s high. A signal only: it carries no plan of its own.'),
 ('REACTOR_SURGE', 'Unusual activity (signal only)', 'RX', 'signal', 'Trading activity is in the top 8% of the market today. Blue when it closed above its average price, pink when below. A signal only, no plan.'),
 ('ACCUM_IN_BASE', 'Steady buying in a base (signal only)', 'AC', 'signal', 'Three or more days in a row of unusual activity while the stock is still inside its base. A signal only, no plan.'),
]
# 18 types: every tag the legacy builder can write (17 appear in the 10-07 payload; EP_EVENT had no hit that day)
BASE_FAM = {'BASE_ON_BASE', 'FLAT_BASE_CHEAT', 'SQUEEZE', 'EP_AHEAD'}
EVIDENCE = {'THREE_BAR_RESET', 'REACTOR_SURGE', 'ACCUM_IN_BASE'}
NOISY = {'HTF', 'UNDERCUT_RALLY', 'BASE_ON_BASE', 'HVC_RECLAIM', 'MA_PULLBACK', 'REACTOR_SURGE', 'UNVERIFIED'}   # tamed: need a leader to be shortlisted
PRIORITY = ['EP_EVENT', 'EP_DELAYED', 'IPO_BREAKOUT', 'IPO_SETUP', 'HTF', 'HVC_RECLAIM', 'MA_RECLAIM', 'BASE_ON_BASE', 'MA_PULLBACK', 'SQUEEZE',
            'FLAT_BASE_CHEAT', 'AVWAP_PP', 'D2_CONTINUATION', 'UNDERCUT_RALLY', 'EP_AHEAD', 'UNVERIFIED']
FROM_LEGACY = {'EP_EVENT', 'EP_DELAYED', 'UNVERIFIED', 'EP_AHEAD', 'REACTOR_SURGE', 'ACCUM_IN_BASE'}

def bars(s, end=None, limit=253):
    ds = [d for d in DATES if d in S[s]]
    if end is not None: ds = [d for d in ds if d <= end]
    if limit is not None: ds = ds[-limit:]
    b = [S[s][d] for d in ds]   # detector default stays 253; selection requests its own evidence window
    return ds, [x[0] for x in b], [x[1] for x in b], [x[2] for x in b], [x[3] for x in b], [x[4] for x in b], [x[5] for x in b]

def ema(x, n):
    k = 2 / (n + 1); e = x[0]; out = []
    for v in x: e = v * k + e * (1 - k); out.append(e)
    return out

IPO_GATE = {}   # symbol -> PE_IPO breakout gate record for the bars being built (the static 28% rule is kept inside as `legacy`)

def ipo_breakout_gate(o, h, l, c, v, rvol):
    """PE_IPO: IPO_BREAKOUT from the Chhirag base class (build_ipo.classify_ipo_base) and its class gate (build_ipo.breakout_permitted).
    Trigger: up close at or above the class pivot (left-side high, CK-260) on volume (rvol >= 1.4 or turnover >= Rs 1 Cr, as before).
    Stop: base low. The series must start at the listing day (young listings only, as the caller passes them).
    legacy = the static rule kept for comparison: box of the last 19 bars, depth <= 28%, same volume test on the box high."""
    n = len(c)
    hb, lb = (h[-20:-1], l[-20:-1]) if n >= 21 else (h[1:-1], l[1:-1])
    ph, pl = max(hb), min(lb); depth = (ph - pl) / ph if ph else 1
    turn = c[-1] * v[-1] / 1e7
    vol_ok = rvol is None or rvol >= 1.4 or turn >= 1.0
    up = c[-1] > c[-2]
    legacy_tag = 'IPO_BREAKOUT' if (depth <= 0.28 and c[-1] >= ph and up and vol_ok) else None
    cl = IPOB.classify_ipo_base(dict(o=o, h=h, l=l, c=c, v=v))
    permitted, why = IPOB.breakout_permitted(cl['baseClass'], cl['cheatPocket'], cl['durationD'])
    pivot = cl['classPivot']
    tag = 'IPO_BREAKOUT' if (pivot is not None and c[-1] >= pivot and up and vol_ok and permitted) else None
    return dict(tag=tag, pivot=pivot if tag else None, stop=cl['baseLow'] if tag else None, baseClass=cl['baseClass'],
                cheatPocket=cl['cheatPocket'], breakPermit=permitted, permitReason=why, classPivot=pivot,
                legacy=dict(depthPct=round(depth * 100, 2), maxDepthPct=28.0, tag=legacy_tag, pivot=round(ph, 2), stop=round(pl, 2)))

def detect(s, ds, o, h, l, c, v, dp, adr, rvol, ipo_listed):
    """price-only tags with their plan levels {tag: (pivot, stop)}"""
    n = len(c); out = {}
    if n < 12: return out
    sma = lambda k: sum(c[-k:]) / k if n >= k else None
    s20, s50, s200 = sma(20), sma(50), sma(200); px = c[-1]
    a20, a50 = s20 is not None and px > s20, s50 is not None and px > s50
    a200 = (px > s200) if s200 is not None else None
    # IPO base (PE_IPO): IPO_BREAKOUT is class-gated; IPO_SETUP keeps the legacy 28% gate (not in the PE_IPO scope)
    if ipo_listed and n >= 12:
        g = ipo_breakout_gate(o, h, l, c, v, rvol); IPO_GATE[s] = g
        if g['tag']: out[g['tag']] = (g['pivot'], g['stop'])
        hb, lb = (h[-20:-1], l[-20:-1]) if n >= 21 else (h[1:-1], l[1:-1])
        ph, pl = max(hb), min(lb); depth = (ph - pl) / ph if ph else 1
        if depth <= 0.28 and 'IPO_BREAKOUT' not in out and pl <= px < ph and px >= ph * 0.96: out['IPO_SETUP'] = (ph, pl)
    # MA pullback: EXACT legacy rule (build_theme_matrix.py A4.3): above the 50 AND 200-day average (a young listing with
    # < 200 bars fails, as in legacy), price within 2% of EMA10 (seeded 20 bars back) / EMA20 (seeded 30 back) / SMA20,
    # rVol <= 1.2, 10-day high >= 2% above the close, RS vs the market median: 3M >= +2.5 pts or 1M >= +1.0 pt.
    if a50 and a200 is True and n >= 20:
        e10 = c[-20]
        for x in c[-19:]: e10 = x * 2 / 11 + e10 * 9 / 11
        e20 = c[-30] if n >= 30 else c[0]
        for x in c[(-29 if n >= 30 else 1):]: e20 = x * 2 / 21 + e20 * 19 / 21
        near = min(abs(px - e10), abs(px - e20), abs(px - s20)) / px <= (0.5 * adr / 100 if adr else 0.02)   # NSE: within 0.5 ADR
        rv = v[-1] / (sum(v[-21:-1]) / 20) if n >= 21 and sum(v[-21:-1]) else None
        c21 = (px / c[-22] - 1) * 100 if n >= 22 else None; c63 = (px / c[-64] - 1) * 100 if n >= 64 else None
        rsq = (c63 is not None and c63 - MKT[63] >= 2.5) or (c21 is not None and c21 - MKT[21] >= 1.0)
        if near and rv is not None and rv <= 1.2 and max(h[-10:]) >= px * (1 + (0.5 * adr / 100 if adr else 0.02)) and rsq:   # NSE: 10-day high >= 0.5 ADR above
            i = min(range(n - 5, n), key=lambda k: l[k]); stop = l[i]
            ma = min((e10, e20, s20), key=lambda m: abs(px - m))      # legacy _ma_pullback_levels: the MA that was tested
            if adr: stop = min(stop, ma - 0.25 * adr / 100 * px)
            out['MA_PULLBACK'] = (h[i], stop)
    # Squeeze (legacy §4.1)
    if n >= 26 and adr and adr >= 1.5:
        tr = [max(h[-i] - l[-i], abs(h[-i] - c[-i - 1]), abs(l[-i] - c[-i - 1])) for i in range(1, 25)]
        r0 = (sum(tr[:5]) / 5) / (sum(tr[:20]) / 20); r1 = (sum(tr[1:6]) / 5) / (sum(tr[1:21]) / 20)
        bh, bl = max(h[-10:]), min(l[-10:])   # NSE calibration: box <= 3x ADR (was a fixed 12%)
        if r0 < 0.78 and r1 < 0.82 and (bh - bl) / px * 100 <= 3 * adr and a20 and a50 and rvol is not None and rvol <= 1.25: out['SQUEEZE'] = (bh, bl)
    # High tight flag (NSE calibration 2026-10-11): +90% in 40 sessions (low -> peak), flag since the peak <= 25% deep,
    # close in the top 20% of the flag. Gated later like the noisy types (leader = TT >= 6/8 and RS 70+).
    if n >= 45 and adr:
        pk = max(range(n - 40, n), key=lambda k: h[k]); lo0 = min(l[n - 40:pk + 1])
        if pk < n - 2 and lo0 and h[pk] / lo0 - 1 >= 0.90:
            fl = min(l[pk:]); fh = h[pk]
            if (fh - fl) / fh <= 0.25 and (px - fl) / (fh - fl) >= 0.80: out['HTF'] = (fh, fl)
    if n >= 35:
        r = hvc_reclaim(h, l, c, v)
        if r.present: a = r.levels['anchor_index']; out['HVC_RECLAIM'] = (h[-1], min(l[a + 1:]))
        r = ma_reclaim(h, l, c, v)
        if r.present: fi = r.levels.get('flush_index'); out['MA_RECLAIM'] = (h[-1], min(l[fi] if fi is not None else l[-2], l[-1]))
        r = flat_base_cheat(h, l, c, v)
        if r.present: out['FLAT_BASE_CHEAT'] = (r.levels['ceiling'], min(l[-10:]))
        r = undercut_and_rally(h, l, c, dp[-1])
        if r.present: out['UNDERCUT_RALLY'] = (h[-1], min(l[-2:]))
        r = three_bar_reset(h, c, v, adr=adr)
        if r.present: out['THREE_BAR_RESET'] = (r.levels['trigger_level'], None)
        r = base_on_base(h, l, c, adr=adr, small=(sum(c[i] * v[i] for i in range(-20, 0)) / 20 / 1e7) < 25)
        if r.present: out['BASE_ON_BASE'] = (r.levels['leg_high'], r.levels['base2_shelf_low'])
        r = d2_inside_day_continuation(o, h, l, c, v, adr=adr)
        if r.present: out['D2_CONTINUATION'] = (r.levels['day1_high'], r.levels['day2_low'])
        sw = min(range(n - 20, n), key=lambda k: l[k])
        r = avwap_pocket_pivot(o, h, l, c, v, anchor_high=h[sw], anchor_low=l[sw], anchor_index=sw)
        if r.present: out['AVWAP_PP'] = (h[-1], min(r.levels['avwap'], l[-1]))
    return out

def swing_highs(h):
    k = R['swingK']; return [h[i] for i in range(max(k, len(h) - 250), len(h) - k) if h[i] > max(h[i - k:i]) and h[i] > max(h[i + 1:i + 1 + k])]

def plan(tag, pivot, stop, h, px, adr, young):
    if pivot is None or stop is None or not (0 < stop < pivot): return None
    past = ((px - pivot) / pivot * 100) / adr if adr else None
    at, ext, chase = (R['ipoAt'], R['ipoExt'], R['ipoChase']) if young else (R['atBand'], R['extBand'], R['chaseBand'])
    at, ext, chase = at + SHIFT, ext + SHIFT, chase + SHIFT
    state = None if past is None else 'below' if past < R['below'] else 'at' if past <= at else 'extended' if past <= ext else 'chase' if past <= chase else 'wait'
    entry = px if state in ('extended', 'chase', 'wait') else pivot
    risk = entry - stop; stopPct = risk / entry * 100; stopAdr = stopPct / adr if adr else None
    cands = sorted(x for x in swing_highs(h) + ([max(h[-250:])] if len(h) >= 250 else []) if x > entry * 1.0025)
    tgt, src = None, None
    for x in cands:
        if (x - entry) / risk >= R['minRR']: tgt, src = x, 'swing high'; break
    if tgt is None: tgt, src = (entry * (1 + R['adrK'] * adr / 100), 'four normal days') if adr else (None, None)
    room = round((cands[0] - entry) / risk, 2) if cands else None
    nb, wb = (R['ipoStopNormal'], R['ipoStopWide']) if young else (R['stopNormal'], R['stopWide'])
    band = 'refuse' if stopPct > R['refusePct'] else 'normal' if stopAdr is not None and stopAdr <= nb else 'wide' if stopAdr is not None and stopAdr <= wb else 'too wide'
    return dict(pivot=round(pivot, 2), stop=round(stop, 2), target=round(tgt, 2) if tgt else None, tsrc=src, entry=round(entry, 2), state=state,
                pastAdr=round(past, 2) if past is not None else None, stopPct=round(stopPct, 1), stopAdr=round(stopAdr, 2) if stopAdr is not None else None,
                rr=round((tgt - entry) / risk, 2) if tgt else None, room=room, band=band)

def pick_owner(plans):
    """The plan a stock is judged by: the best qualified-and-ready one, not the first in a fixed list.
    Ready = price at the trigger, a normal or wide stop band, and a real reward:risk. Ties fall back to PRIORITY order;
    when nothing is ready, the old fixed PRIORITY still decides."""
    order = {t: i for i, t in enumerate(PRIORITY)}
    ready = [(t, p) for t, p in plans.items()
             if p.get('state') == 'at' and p.get('band') in ('normal', 'wide') and isinstance(p.get('rr'), (int, float))]
    if ready:
        ready.sort(key=lambda tp: (-tp[1]['rr'], order.get(tp[0], len(PRIORITY))))
        return ready[0][0]
    return next((t for t in PRIORITY if t in plans), None)

def _mkt(end_i):
    out = {}
    for k in (21, 63):
        r = []
        for s_, b_ in S.items():
            d1, d0 = DATES[end_i], DATES[end_i - k] if end_i >= k else None
            if d0 and d1 in b_ and d0 in b_ and b_[d0][3]: r.append((b_[d1][3] / b_[d0][3] - 1) * 100)
        r.sort(); out[k] = r[len(r) // 2] if r else 0.0
    return out
LS = LD['stocks']; NI = len(DATES) - 1
MKT = _mkt(NI)   # legacy mkt_comp: the market's middle 1M / 3M return (kept as legacy computes it, for an exact port)
TRANK = {k: t['rank'][-1] for k, t in TE.items() if THEMES[k]['count'] >= 3}; NTH = max(TRANK.values()) if TRANK else 1
EPBY = {}
for e in EPJ['recent']: EPBY.setdefault(e['s'], e)
# NSE calibration 2026-10-11: exit-risk classes. BLOCK = never a plan card / shortlist; FLAG = shown with a note + hollow dot.
def hz_block(hz): return [z for z in hz if z in ('T2T', 'BE', 'BZ', 'CIRCUIT_2PCT', 'GSM') or (z.startswith('ASM') and z[3:].isdigit() and int(z[3:]) >= 2)]
def hz_flag(hz, adtv):
    """Every surveillance token as a chip: ASM at any stage and GSM (they also block, but the card still shows why)."""
    words = {'CIRCUIT_5PCT': '5% price band', 'GSM': 'GSM listed'}
    f = []
    for z in hz:
        if z in words: f.append(words[z])
        elif z.startswith('ASM') and z[3:].isdigit(): f.append(f'ASM stage {z[3:]}')
    return f + (['under Rs 5 Cr a day'] if adtv < 5 else [])
def band_of(hz): return 2 if 'CIRCUIT_2PCT' in hz else 5 if 'CIRCUIT_5PCT' in hz else None   # 10/20% bands are not in the feed
# RAYMOND (2026-10-23) showed a light READY card while its own selection said WATCH. The card light is now derived from the
# selection verdict, and the note carries the first blocking reason in plain words.
PLAIN_REASONS = {
    'setup is not execution-ready': 'the price is not at the trigger',
    'reward:risk is unavailable': 'there is no honest target above the entry',
    'room to stop is below 0.5 normal days or unknown': 'the stop sits closer than half a normal day',
    'planned stop exceeds 1.5 normal days or is unknown': 'the stop is wider than one and a half normal days',
}
def plain_reason(text):
    """One blocking reason in words a non-trader can act on; an unmapped diagnostic keeps its own wording."""
    if not text: return None
    if text in PLAIN_REASONS: return PLAIN_REASONS[text]
    low = text.lower()
    if low.startswith('adrmax') or low.startswith('adr today'): return 'the stock is already running at its usual daily heat'
    if low.startswith('price path'): return 'the rise into this base was not a straight, rising path'
    if low.startswith('path efficiency is unknown'): return 'not enough price history to judge the rise into the base'
    if low.startswith('current base has') and 'tight closes' in low: return 'the base has not closed tight for three sessions yet'
    if low.startswith('current base'): return 'the base tightness could not be measured'
    if low.startswith('no bullish'): return 'no heavy buying has shown up in the last 60 sessions'
    if low.startswith('historical participation volume coverage'): return 'not enough volume history to judge heavy buying'
    if low.startswith('current source session'): return 'the data behind this card is not from today'
    return text
def blocking_reason(decision):
    """The first blocking reason in plain words: a quality failure, else the execution gate."""
    quality = decision.get('quality') or {}
    if quality.get('status') != 'QUALIFIED':
        for reason in quality.get('reasons') or []:
            if reason: return plain_reason(reason)
    for reason in (decision.get('execution') or {}).get('reasons') or []:
        if reason: return plain_reason(reason)
    return None
def card_light(status, decision):
    """READY only when the shared selection is eligible; a blocked plan stays BLOCKED. Never outruns the verdict."""
    if not status: return None
    if status == 'Blocked': return 'BLOCKED'
    return 'READY' if (decision.get('status') == 'READY' and decision.get('eligible') is True) else 'WATCH'
def results_ep(s):   # chartforge results filings (build_ep.py tag 'Results*') label a results EP; anything else is a surge with no news
    e = EPBY.get(s); return bool(e and e.get('type') == 'EP' and (e.get('tag') or '').startswith('Results'))
IPOBY = {x['s']: x for x in IPJ['items']}
STK = {}
for s, r in ROWS.items():
    if s not in S or s not in EV: continue
    ds, o, h, l, c, v, dp = bars(s)
    if not ds or ds[-1] != SESSION or len(ds) < 12: continue
    ind = EV[s]['ind']; adr, rvol = ind.get('adr20'), ind.get('rvol20')
    adtv = sum(c[i] * v[i] for i in range(-min(20, len(c)), 0)) / min(20, len(c)) / 1e7
    sl = SLR.get(s, {}); ld = LS.get(s, {})
    young = bool(r.get('ipo')) and len(ds) < 200
    tags = detect(s, ds, o, h, l, c, v, dp, adr, rvol, young)
    for t in FROM_LEGACY & set(sl.get('setups') or []):
        if t in ('EP_EVENT', 'EP_DELAYED') and not results_ep(s): t = 'UNVERIFIED'   # no results filing on the event day
        tags.setdefault(t, None)
    if not tags: continue
    hz = sl.get('hazards') or []; hblock = hz_block(hz); hard = bool(hblock); hflag = hz_flag(hz, adtv) + [w for w in SURV_REASONS.get(s, []) if w not in hz_flag(hz, adtv)]   # NSE: block T2T/BE/BZ, 2% band, ASM2+/GSM
    tp, rs = ld.get('tp'), r.get('rs63Pctile'); leader = (tp or 0) >= R['leaderTp'] and (rs or 0) >= R['leaderRs']
    th = r.get('sub'); trk = TRANK.get(th)
    vcp = ld.get('vcp') or {}
    plans = {}
    for t, lv in tags.items():
        if t in EVIDENCE: continue
        if lv is None:   # legacy-tag families: levels from the legacy plan / EP event / day range
            p = sl.get('plan') or {}; ep = EPBY.get(s)
            if p.get('pivot') and p.get('stop'): lv = (p['pivot'], p['stop'])
            elif ep: lv = (ep['h'], ep['l'])
            elif t == 'EP_AHEAD': lv = (max(h[-10:]), min(l[-10:]))
            else:
                lv = (h[-1], l[-1])
                if adr and h[-1] - l[-1] > 2.5 * adr / 100 * c[-1]: lv = (h[-1], h[-1] - 2.5 * adr / 100 * c[-1])
        vp, dps = vcp.get('pivot'), vcp.get('depths') or []
        if t in BASE_FAM and vp:
            # ONE trigger per stock: the Leaders base check's pivot (build_leaders.py vcp.pivot); stop under the last
            # contraction's low (pivot x (1 - last depth)). Above the pivot the name reads Extended, as on Leaders.
            lv = (vp, round(vp * (1 - dps[-1] / 100), 2) if dps else lv[1])
        if lv[1] is not None and adr and lv[0] and (lv[0] - lv[1]) / lv[0] * 100 / adr < 0.5:
            # a stop closer than half a normal day is noise (it made 200R 'targets'): use the 10-day low, at least 0.5 ADR
            lv = (lv[0], min(lv[1], min(l[-10:]), lv[0] * (1 - 0.5 * adr / 100)))
        pl = plan(t, lv[0], lv[1], h, c[-1], adr, young or t.startswith('EP'))
        if pl: plans[t] = pl
    owner = pick_owner(plans)
    P = plans.get(owner) if owner else None
    # ONE ranking: chart + liquidity only (no capital settings)
    score = None
    if P:
        score = round(30 * (tp or 0) / 8 + 25 * (rs or 0) / 100 + 15 * ((1 - (trk - 1) / max(1, NTH - 1)) if trk else 0.3) + 15 * (ld.get('cp10') or 0) / 10
                      + 15 * max(0.0, 1 - (P['stopAdr'] or 4) / 4), 1)
        _rd = RD.get(s) or {}; _tw = (_rd.get('tailwind') or {}).get('seg'); _tq = (_rd.get('tq') or {}).get('seg')
        if _tw is not None: score += 2 * (_tw - 2.5)
        if _tq is not None: score += 2 * (_tq - 2.5)
        score = round(score, 1)
    why = []
    if not P: why.append('signal only')
    else:
        if adtv < R['liqCr']: why.append('thin')
        if hard: why.append('hard to sell')
        if owner in NOISY and not leader: why.append('not a leader')
        if P['band'] in ('too wide', 'refuse'): why.append('stop too wide')
        if P['state'] in ('extended', 'chase', 'wait'): why.append('already ran')
    bucket = 'signal' if not P else 'skip' if why else 'ready' if P['state'] == 'at' else 'almost' if P['state'] == 'below' and (P['pastAdr'] or -99) >= R['almostAdr'] else 'skip'
    if bucket == 'skip' and not why: why.append('far below trigger')
    # legacy status words (card.js K2 ladder, simplified to one word per name)
    block = [w for w in why if w in ('thin', 'hard to sell', 'not a leader', 'stop too wide')]
    status, note = None, None
    if P:
        pa = P['pastAdr'] if P['pastAdr'] is not None else -99
        if block: status = 'Blocked'
        elif len(c) >= 2 and c[-2] <= P['pivot'] < c[-1] and P['state'] in ('at', 'extended'): status = 'Breakout today'
        elif P['state'] == 'at': status = 'Trigger tomorrow'
        elif P['state'] in ('extended', 'chase', 'wait'): status = 'Extended'
        elif (vcp.get('contracting') or vcp.get('tight')) and pa >= R['almostAdr']: status = 'Tightening'
        elif pa >= R['almostAdr']: status = 'Forming'
        else: status = 'Far below'
        rv = v[-1] / (sum(v[-21:-1]) / 20) if len(v) >= 21 and sum(v[-21:-1]) else None
        if owner in ('MA_PULLBACK', 'MA_RECLAIM') and rv is not None and rv > 0.85:
            note = f'no volume dry-up yet ({rv:.2f}x of usual, legacy ceiling 0.85x)'   # status only, never ON HOLD (decision 2026-10-11)
    light = None if not status else 'READY' if status in ('Breakout today', 'Trigger tomorrow') else 'BLOCKED' if status == 'Blocked' else 'WATCH'
    kell = bool(((RD.get(s) or {}).get('kell') or {}).get('on'))
    if kell and bucket == 'ready':
        why.append('selling into rallies'); bucket = 'skip'
    if kell and light == 'READY':
        status, light = 'Blocked', 'BLOCKED'
        note = 'selling into rallies' + (f'; {note}' if note else '')
    cnd = [[ds[i][5:], round(o[i], 2), round(h[i], 2), round(l[i], 2), round(c[i], 2)] for i in range(max(0, len(c) - 40), len(c))]
    _ei = EDGEIND.get(s) or {}
    STK[s] = dict(s=s, th=th, ind=r.get('ind'), px=c[-1], adr=adr, adtv=round(adtv, 2), rs=rs, tp=tp, leader=leader, tags=sorted(tags), owner=owner, plan=P,
                  adrmax=_ei.get('adrmax'), adr20=_ei.get('adr20'), rvol20=_ei.get('rvol20'), deliv=_ei.get('deliv'), dcr=_ei.get('dcr'), dcr10=_ei.get('dcr10'),
                  plans=plans, bucket=bucket, why=why, score=score, cp10=ld.get('cp10'), base=('ready' if vcp.get('ready') else 'contracting' if vcp.get('contracting') else
                  'tight closes' if vcp.get('tight') else None), basePivot=vcp.get('pivot'), ep=s in EPBY, ipo=s in IPOBY and IPOBY[s].get('kind') == 'ipo',
                  react=sl.get('reactorDir'), themeRank=trk, status=status, statusNote=note, light=light, block=block, hard=hard, hblock=hblock, hflag=hflag, bandPct=band_of(hz), _c=cnd, _vol=c[-1] * v[-1] / 1e7)
print(f'{len(STK)} names with a tag  {time.time() - t0:.0f}s', file=sys.stderr)

# ---- shortlist: ready, dedup per stock, by the one score, cut at the regime cap ----
ready_raw = sorted((x for x in STK.values() if x['bucket'] == 'ready'), key=lambda x: -x['score'])
almost_raw = sorted((x for x in STK.values() if x['bucket'] == 'almost' and x['adtv'] >= R['liqCr'] and (x['owner'] not in NOISY or x['leader'])), key=lambda x: -(x['plan']['pastAdr']))
# ---- FOCUS: Ready, stop within 1.5 normal days, at least 0.5 normal days of room. Rank is focus_order.
# Cap is 8 in ATTACK, else 5. The next 12 Ready tight-stop names are watch next. ----
FCAP = 8 if VERDICT == 'ATTACK' else 5
OKST = ('Breakout today', 'Trigger tomorrow', 'Tightening', 'Forming')
def cushion(x):
    return ((x['px'] - x['plan']['stop']) / x['px'] * 100 / x['adr']) if x.get('adr') and x.get('plan') else 0
for x in STK.values():
    if x.get('status') in OKST and x.get('plan') and cushion(x) < 0.5:
        x['statusNote'] = 'sitting on stop' + (f"; {x['statusNote']}" if x['statusNote'] else '')
EJ = J('edge.json')

def _swing_depths(history, k=3, lookback=120, want=4):
    """Depths of the last VCP pullbacks, oldest first: (swing high - lowest low after it) / swing high."""
    h = [b['h'] for b in history[-lookback:]]; l = [b['l'] for b in history[-lookback:]]
    peaks = [i for i in range(k, len(h) - k) if h[i] > max(h[i - k:i]) and h[i] > max(h[i + 1:i + 1 + k])]
    out = []
    for a, b in zip(peaks, peaks[1:]):
        hi, lo = h[a], min(l[a:b + 1])
        if hi > 0 and lo > 0: out.append(round((hi - lo) / hi * 100, 1))
    if not out and len(h) > 20:
        hi = max(h); lo = min(l[h.index(hi):]) if hi in h else min(l)
        if hi > 0: out = [round((hi - lo) / hi * 100, 1)]
    return out[-want:]

def _supply_profile(history, entry, risk, bins=4, low_r=-1.0, high_r=4.0):
    """Past volume at price, bucketed in R space around the entry trigger (-1R .. +4R)."""
    if not entry or not risk or risk <= 0: return None
    lo, hi = entry + low_r * risk, entry + high_r * risk
    vol = [0.0] * bins
    for b in history[-180:]:
        px, v = b['c'], b['v']
        if not (lo <= px < hi) or not v: continue
        i = min(bins - 1, int((px - lo) / (hi - lo) * bins))
        vol[i] += v
    tot = sum(vol)
    if not tot: return None
    overhead = sum(vol[i] for i in range(bins) if lo + (hi - lo) * i / bins >= entry)
    return dict(supplyBins=[round(100 * x / tot, 1) for x in vol], vosrRatio=round(overhead / tot, 3),
                bandLow=round(lo, 2), bandHigh=round(hi, 2))

def room_payload(first_supply, entry, risk, supply):
    """First-obstacle room around the entry: price and R of the nearest swing high above entry (None = open sky) plus the volume-at-price profile."""
    return dict(firstSupplyPrice=round(first_supply, 2) if first_supply else None,
                firstSupplyR=round((first_supply - entry) / risk, 2) if first_supply and risk else None,
                openSky=first_supply is None,
                vosrRatio=(supply or {}).get('vosrRatio'), supplyBins=(supply or {}).get('supplyBins'),
                bandLow=(supply or {}).get('bandLow'), bandHigh=(supply or {}).get('bandHigh'))

def focus_row(x):
    s = x['s']
    ind = ((EJ.get('stocks') or {}).get(s) or {}).get('ind') or {}
    tw = ((RD.get(s) or {}).get('tailwind') or {})
    qds, qo, qh, ql, qc, qv, _ = bars(s, limit=312)
    history = [dict(d=qds[i], o=qo[i], h=qh[i], l=ql[i], c=qc[i], v=qv[i]) for i in range(len(qds))]
    date_ix = {d: i for i, d in enumerate(DATES)}
    first_all = next((d for d in DATES if d in S[s]), None)
    first_ix = date_ix.get(first_all, len(DATES)) if first_all else len(DATES)
    current_ix = date_ix.get(SESSION, -1)
    expected = DATES[max(first_ix, current_ix - 311):current_ix + 1] if current_ix >= 0 else []
    history_ok = bool(history) and validate_daily_history(history, expected)['valid']
    recent = history[-60:]
    closes = [r['c'] for r in history[-61:]] if history_ok else []
    ep_source_current = EPJ.get('session') == SESSION
    is_fresh_breakout = x.get('status') == 'Breakout today' or (ep_source_current and bool((EPBY.get(s) or {}).get('age') == 0))
    tight_closes = closes[:-1] if is_fresh_breakout else closes
    volume_events, volume_coverage = [], history_ok
    if history_ok:
        pp, highs = simple_volume_history(history), high_volume_history(history)
        by_date = {}
        for snap in pp[-60:]:
            if snap['bullPP']: by_date.setdefault(snap['d'], set()).add('bullPP')
        for snap in highs[-60:]:
            if snap['label'] in ('HVE', 'HVY252', 'HVQ63'): by_date.setdefault(snap['d'], set()).add(snap['label'])
        volume_events = [dict(d=d, type=t) for d in sorted(by_date) for t in sorted(by_date[d])]
    current_sources = all((source.get('session') == SESSION) for source in (LD, SL, EJ))
    adr20 = ADR.adr20_pct(qh, ql, qc, qo) if qds else None   # the one ADR20 definition (adr.py), same bars as the base
    q = dict(s=s, sourceCurrent=history_ok and bool(qds) and qds[-1] == SESSION and current_sources,
             sourceSession=qds[-1] if qds else None, adrmax=ind.get('adrmax'), adr20=adr20,
             efficiency=path_linearity(closes), tightCloses=tight_closes, adr=x.get('adr'),
             volumeEvents=volume_events, volumeCoverage=volume_coverage and current_sources,
             status=x.get('status'), light=x.get('light'), rr=(x.get('plan') or {}).get('rr'),
             cushion=cushion(x), stopAdr=(x.get('plan') or {}).get('stopAdr'))
    plan = x.get('plan') or {}
    entry, stop = plan.get('entry'), plan.get('stop')
    risk = (entry - stop) if entry and stop and entry > stop else None
    vols = [b['v'] for b in history]
    vdu_blind = (sum(vols[-10:]) / 10) / (sum(vols[-50:]) / 50) if len(vols) >= 50 and sum(vols[-50:]) else None
    # Pullback VDU, not the direction-blind 10/50 means: median volume of the RED days since the latest 20-session high
    # (at most 10 sessions back) over the 50-session median. features.pullback_vdu is the one implementation.
    rets = [((history[i]['c'] / history[i - 1]['c'] - 1) * 100 if i and history[i - 1]['c'] else None)
            for i in range(len(history))]
    hist_h = FEAT.Hist([b['o'] for b in history], [b['h'] for b in history], [b['l'] for b in history],
                       [b['c'] for b in history], [b['v'] for b in history], rets)
    vdu, vdu_ok, vdu_red, vdu_days = FEAT.pullback_vdu(hist_h, len(history) - 1) if history else (None, None, 0, 0)
    supply = _supply_profile(history, entry, risk)
    swings = swing_highs([b['h'] for b in history]) if history else []
    first_supply = min((p for p in swings if entry and p > entry * 1.0025), default=None)
    room = room_payload(first_supply, entry, risk, supply)
    # W2/F9: EMIT ONLY. room (first-obstacle R) and openSky ride in the selection input and in the selection output's
    # execution.metrics so they reach setups.json; selection_decision does not gate on them (W3 decides the gate).
    q.update(room=room['firstSupplyR'], openSky=room['openSky'])
    decision = selection_decision(q)
    decision['execution'] = dict(decision['execution'], metrics=dict(room=room['firstSupplyR'], openSky=room['openSky']))
    depths = _swing_depths(history) if history else []
    ep, ipo = EPBY.get(s), IPOBY.get(s)
    ep_meta = None
    if ep:
        hold = ep.get('hold'); epx = ep.get('close') or (history[-1]['c'] if history else None)
        ep_meta = dict(eventDate=ep.get('d'), gapPct=ep.get('gap'), eventRvol=ep.get('rvol'), epAvwap=hold,
                       epAvwapDistPct=round((epx / hold - 1) * 100, 2) if hold and epx else None,
                       dEpPivot=plan.get('pivot'), dEpStop=plan.get('stop'), flagDays=ep.get('age'),
                       flagRangePct=round((ep['h'] - ep['l']) / ep['c'] * 100, 2) if ep.get('h') and ep.get('l') and ep.get('c') else None,
                       state=ep.get('state'), actionable=ep.get('actionable'))
    ipo_meta = None
    if ipo and ipo.get('kind') == 'ipo':
        seg = [b for b in history if ipo.get('listed') and b['d'] >= ipo['listed']]
        vsum = sum(b['v'] for b in seg)
        avwap = sum(b['c'] * b['v'] for b in seg) / vsum if vsum else None
        age = ipo.get('age')
        ipo_meta = dict(listDate=ipo.get('listed'), ipoSess=age, issuePrice=ipo.get('issue'), day1High=ipo.get('ldh'),
                        listAvwap=round(avwap, 2) if avwap else None,
                        listAvwapDistPct=round((history[-1]['c'] / avwap - 1) * 100, 2) if avwap and history else None,
                        dIpoPivot=plan.get('pivot'), dIpoStop=plan.get('stop'),
                        lockin30d=max(0, 30 - (age or 0)), lockin90d=max(0, 90 - (age or 0)), lockin180d=max(0, 180 - (age or 0)),
                        breakoutGate=IPO_GATE.get(s))
    result = dict(q)
    result.update(selection=decision, score=x.get('score') or 0,
                  themeSeg=tw.get('seg') or 0, adrmax=ind.get('adrmax'),
                  efficiency=decision['quality']['metrics']['efficiency'],
                  volumeChar=bool(volume_events), tightness=decision['quality']['metrics']['tightness'],
                  room=room, vcpContractions=depths, vcpShrinking=bool(len(depths) >= 2 and all(a > b for a, b in zip(depths, depths[1:]))),
                  vduRatio=round(vdu, 3) if vdu is not None else None, vduRatioBlind=round(vdu_blind, 3) if vdu_blind else None,
                  vduRedDays=vdu_red, vduPullbackDays=vdu_days, vduOk=vdu_ok,
                  # the PRIOR impulse leg (lowest close of the 40 before the peak -> highest close of the last 15),
                  # never the pullback that followed it. snipes.prior_impulse_er is the one implementation.
                  impulseEfficiency=(SNP.prior_impulse_er(closes) if len(closes) >= SNP.IMPULSE_MIN_BARS else None),
                  adr20=round(adr20, 2) if adr20 is not None else None,
                  epMeta=ep_meta, ipoMeta=ipo_meta)
    return result
rows = [focus_row(x) for x in STK.values()]
by = {x['s']: x for x in STK.values()}
GEOM = ('room', 'vcpContractions', 'vcpShrinking', 'vduRatio', 'vduRatioBlind', 'vduRedDays', 'vduPullbackDays', 'vduOk',
        'impulseEfficiency', 'epMeta', 'ipoMeta', 'adr20')
for row in rows:
    x = by[row['s']]
    x['selection'] = row['selection']
    x.update({k: row.get(k) for k in GEOM})
    x['light'] = card_light(x.get('status'), row['selection'])   # the card light follows the selection verdict (RAYMOND)
    if row['selection'].get('eligible') is not True:
        reason = blocking_reason(row['selection'])
        if reason:
            x['statusNote'] = reason if not x.get('statusNote') else f'{reason}; {x["statusNote"]}'
for x in STK.values():
    x['softMargin'] = shared_selection.score(x)
for row in rows:
    row['softMargin'] = by[row['s']].get('softMargin') or {}    # focus_order reads the alpha rank from here
COHORT = [x['softMargin'] for x in STK.values() if x['bucket'] in ('ready', 'almost')]
TIER_RANK = {shared_selection.STRICT_READY: 0, shared_selection.NEAR_MISS_READY: 1, shared_selection.FORMING_WATCH: 2, shared_selection.VETOED: 3}
# Tonight's desk board: gate-level order over the same 179-name cohort the funnel counts.
# `shortlist` stays the strict focus list; this board is what the screen shows when it is empty.
DESK = sorted((x for x in STK.values() if x['bucket'] in ('ready', 'almost')),
              key=lambda x: (TIER_RANK.get((x.get('softMargin') or {}).get('tier'), 3),
                             -((x.get('softMargin') or {}).get('pillars', {}).get('alphaRankScore') or 0), -(x.get('score') or 0)))
ready = [x for x in ready_raw if x['selection']['status'] == 'READY' and x['selection']['eligible']]
almost = [x for x in almost_raw if x['selection']['quality']['eligible']]
order = focus_order(rows, FCAP + 12)
short = [by[s] for s in order[:FCAP]]
watch = [by[s] for s in order[FCAP:FCAP + 12]]
keep_c = {x['s'] for x in short + watch + ready[:24] + almost[:30]} | {x['s'] for x in DESK[:10]}

# ---- counts per type: all / liquid / liquid leaders / ready ----
counts = {}
for t, *_ in T:
    xs = [x for x in STK.values() if t in x['tags']]
    counts[t] = dict(all=len(xs), liquid=sum(1 for x in xs if x['adtv'] >= R['liqCr']), leader=sum(1 for x in xs if x['adtv'] >= R['liqCr'] and x['leader']),
                     readyRaw=sum(1 for x in xs if x['bucket'] == 'ready' and x['owner'] == t),
                     ready=sum(1 for x in xs if x['bucket'] == 'ready' and x['owner'] == t and x['selection']['status'] == 'READY' and x['selection']['eligible']),
                     almostRaw=sum(1 for x in xs if x['bucket'] == 'almost' and x['owner'] == t),
                     almost=sum(1 for x in xs if x['bucket'] == 'almost' and x['owner'] == t and x['selection']['quality']['eligible']))

# ---- type x theme matrix, weighted (cap^0.7 x turnover^0.3, 10% cap per stock): share of the theme's weight carrying the tag ----
try:
    W.set_ratio([(W.cap_cr(s, x['px']), x['_vol']) for s, x in STK.items()]); capf = lambda s, x: W.cap_cr(s, x['px'])
except Exception as e:
    print('cap unavailable, turnover only:', e, file=sys.stderr); capf = lambda s, x: None
def wts(mem):
    raw = {}
    for s in mem:
        if s in S and s in ROWS:
            ds_ = [d for d in DATES[-20:] if d in S[s]]
            if not ds_: continue
            turn = sum(S[s][d][3] * S[s][d][4] for d in ds_) / len(ds_) / 1e7; cl = S[s][ds_[-1]][3]
            raw[s] = W.raw_weight(capf(s, {'px': cl}), turn)
    if not raw: return {}
    ks = list(raw); return dict(zip(ks, W.capped([raw[k] for k in ks])))
TH = sorted((k for k in TRANK), key=lambda k: TRANK[k])
mat = []
for k in TH:
    w = wts(THEMES[k]['members']); tot = sum(w.values()) or 1
    lead = [s for s in THEMES[k]['members'] if s in STK and STK[s]['adtv'] >= R['liqCr'] and STK[s]['leader']]
    row = {}
    for t, *_ in T:
        mem = [s for s in THEMES[k]['members'] if s in STK and t in STK[s]['tags']]
        if mem: row[t] = dict(w=round(100 * sum(w.get(s, 0) for s in mem) / tot, 1), n=len(mem), names=sorted(mem, key=lambda s: -w.get(s, 0))[:4])
    if row: mat.append(dict(theme=k, rank=TRANK[k], n=THEMES[k]['count'], lead=len(lead), cells=row,
                            score=round(sum(c_['w'] for t_, c_ in row.items() if t_ not in EVIDENCE), 1)))
mat.sort(key=lambda m: (-m['lead'], m['rank'])); mat = mat[:14]

# ---- since the trigger: last N sessions, liquid leaders, plan-owning tags, R path after the trigger day ----
hist = []
BACK = {}
for i in range(NI - R['histSessions'], NI):
    d0 = DATES[i]; MKT = _mkt(i)
    for s, x in STK.items():
        if x['adtv'] < R['liqCr'] or not x['leader']: continue
        ds, o, h, l, c, v, dp = bars(s, d0)
        if not ds or ds[-1] != d0: continue
        tg = detect(s, ds, o, h, l, c, v, dp, x['adr'], None, False)
        own = next((t for t in PRIORITY if t in tg and tg[t][1]), None)
        if not own: continue
        pv, st_ = tg[own]
        if not (0 < st_ < pv): continue
        pl0 = plan(own, pv, st_, h, c[-1], x['adr'], False)
        if pl0 and pl0['rr'] is not None and pl0['band'] in ('normal', 'wide') and pl0['state'] in ('at', 'below') and (pl0['pastAdr'] or -99) >= R['almostAdr'] and not x['hard']:
            BACK.setdefault(d0, []).append((min(pl0['rr'], 10), s, own, pl0['pivot'], pl0['stop']))
        dsa, oa, ha, la, ca, va, _ = bars(s); j = dsa.index(d0); fut = list(range(j + 1, len(ca)))
        trig = next((k for k in fut if ha[k] >= pv), None)
        if trig is None: continue
        rk = pv - st_; path = []; stopped = False
        for k in range(trig, len(ca)):
            if la[k] <= st_: path.append(-1.0); stopped = True; break   # exit at the stop: the path ends at -1R
            path.append(round((ca[k] - pv) / rk, 2))
        hist.append(dict(s=s, t=own, d=d0, trig=dsa[trig], path=path, stopped=stopped, now=path[-1], pv=pv, stop=st_, adtvCr=x['adtv']))
seen = set(); H2 = []
for x in sorted(hist, key=lambda x: x['trig']):   # oldest triggers first: their paths are long enough to read
    if x['s'] in seen: continue
    seen.add(x['s']); H2.append(x)
ft = dict(n=len(H2), up1=sum(1 for x in H2 if x['now'] >= 1), stopped=sum(1 for x in H2 if x['stopped']), avg=round(sum(x['now'] for x in H2) / len(H2), 2) if H2 else None)

# ---- setup-family expectancy (VG-04): what each pattern actually did after its trigger ----
# The old medianR15d was the median of a stop-saturated sample (-1.0 for every type). Replaced by win rate, net mean R with CI, and n (setup_edge_stats).
EDGE = []
for t, name, code, fam, _explain in T:
    tr = [h_ for h_ in H2 if h_['t'] == t]
    gross15, net15 = [], []
    for h_ in tr:
        if not h_['path']: continue
        g_ = h_['path'][14] if len(h_['path']) > 14 else h_['path'][-1]   # R at session 15 (or the last observed close if shorter)
        gross15.append(g_)
        cb_, cs_ = LEDGER.tier_costs(LEDGER.liquidity_tier_cr(h_['adtvCr']))
        nr_ = ES.net_r(g_, h_['pv'], h_['stop'], cb_, cs_)
        if nr_ is not None: net15.append(nr_)
    m_net, ci_net = ES.mean_ci95(net15)
    m_gross, _ = ES.mean_ci95(gross15)
    rooms = [(x['plan'] or {}).get('room') for x in STK.values() if t in x['tags'] and x['bucket'] in ('ready', 'almost')]
    rooms = [r_ for r_ in rooms if isinstance(r_, (int, float))]
    near = sum(1 for x in STK.values() if t in x['tags'] and (x.get('softMargin') or {}).get('tier') == shared_selection.NEAR_MISS_READY)
    EDGE.append(dict(setupType=t, name=name, code=code, family=fam, triggeredCount=len(tr),
                     winRate1R=ES.win_rate_pct([h_['now'] for h_ in tr]), winRate1RBasis='last observed close at or above +1R',
                     meanR15d=m_net, meanR15dCI95=ci_net, meanR15dN=len(net15), meanR15dGross=m_gross,
                     meanR15dBasis='net R after snipe_ledger costs by liquidity tier, at session 15 (last observed close if the path is shorter); 95% bootstrap CI',
                     fullPathCount=sum(1 for h_ in tr if len(h_['path']) > 14),
                     avgRoomR=round(sum(rooms) / len(rooms), 2) if rooms else None,
                     readyCount=counts[t]['ready'], nearMissCount=near, status='MEASURED' if len(tr) >= 5 else 'LOW_SAMPLE'))
EDGE.sort(key=lambda e_: (-e_['triggeredCount'], -(e_['readyCount'] + e_['nearMissCount'])))
EDGE = EDGE[:12]

# ---- flow cohort (VG-04): the liquid universe in compression x leadership space ----
# `rmv` here was never RMV: it is the 20-session average daily range in %, now adr20Pct. `rmv` stays as an alias for one release.
# True tightness is the RMV in today_slice rows[].rmv (rmvTrue); the coil rule (primeCoil) reads only that.
SLICE_RMV, SLICE_RMV_NOTE = CB.load_slice_rmv(os.path.join(OUT, 'today_slice.json'))
FLOW_COHORT = []
for x in STK.values():
    if (x.get('adtv') or 0) < R['liqCr']: continue
    ds_, o_, h_, l_, c_, v_, _ = bars(x['s'], limit=60)
    if len(c_) < 21: continue
    adr20 = CB.adr20_pct(h_, l_, c_, 20)
    rvol = v_[-1] / (sum(v_[-21:-1]) / 20) if sum(v_[-21:-1]) else None
    piv = (x.get('plan') or {}).get('pivot')
    sm = x.get('softMargin') or {}
    rmv_t = SLICE_RMV.get(x['s'])
    if adr20 is None: continue   # a non-positive close in the window: no honest ADR, so the name is not listed
    FLOW_COHORT.append(dict(s=x['s'], ind=x.get('ind'), theme=x.get('th'), adr20Pct=round(adr20, 1), rmv=round(adr20, 1), rmvTrue=rmv_t,
                            tightState=CB.tight_state(rmv_t), primeCoil=CB.prime_coil(x.get('rs'), rmv_t), rvol20=round(rvol, 2) if rvol else None,
                            rsPct=x.get('rs'), ti=round(100 * (x.get('tp') or 0) / 8), distToPivotPct=round((x['px'] / piv - 1) * 100, 2) if piv else None,
                            pocketPivotToday=bool(SESSION in ((((x.get('selection') or {}).get('quality') or {}).get('metrics') or {}).get('volumeEventDates') or [])),
                            vduQuiet=bool(x.get('vduRatio') is not None and x['vduRatio'] <= 0.65), tier=sm.get('tier'), alphaRank=sm.get('pillars', {}).get('alphaRankScore')))

MKT = _mkt(NI)

# ---- daily focus log (days in zone + past-picks score). Tonight's rows replace any earlier run for the same session.
# Sessions before the log existed are back-filled from the same detectors at that date (flag backfill=True; simplified:
# no base-pivot history, cap 5). ----
LOG = os.path.join(H, '..', 'data', 'focus_log.jsonl'); os.makedirs(os.path.dirname(LOG), exist_ok=True)
rows_log = [json.loads(x) for x in open(LOG, encoding='utf-8')] if os.path.exists(LOG) else []
have = {r_['d'] for r_ in rows_log if not r_.get('backfill')}
rows_log = [r_ for r_ in rows_log if r_['d'] != SESSION and (not r_.get('backfill') or r_['d'] not in have)]
bf_have = {r_['d'] for r_ in rows_log}
for d0, lst in BACK.items():
    if d0 in bf_have: continue
    for rk_, (rr_, s_, t_, pv_, st_) in enumerate(sorted(lst, key=lambda z: -z[0])[:5]):
        rows_log.append(dict(d=d0, s=s_, t=t_, pivot=pv_, stop=st_, rank=rk_ + 1, backfill=True))
for rk_, x in enumerate(short):
    rows_log.append(dict(d=SESSION, s=x['s'], t=x['owner'], pivot=x['plan']['pivot'], stop=x['plan']['stop'], rank=rk_ + 1))
rows_log.sort(key=lambda r_: (r_['d'], r_['rank']))
with open(LOG, 'w', encoding='utf-8') as f:
    for r_ in rows_log: f.write(json.dumps(r_) + '\n')
LD_ = sorted({r_['d'] for r_ in rows_log}); BYD = {}
for r_ in rows_log: BYD.setdefault(r_['d'], set()).add(r_['s'])
def days_in_zone(s_):
    n_ = 0
    for d_ in reversed(LD_):
        if s_ in BYD[d_]: n_ += 1
        else: break
    return n_
picks = {}
for r_ in rows_log:
    if r_['d'] < SESSION: picks.setdefault(r_['s'], r_)   # first entry of each name = the pick
pp = []
for s_, r_ in picks.items():
    if s_ not in S: continue
    dsa = [d for d in DATES if d in S[s_] and d > r_['d']]
    pv_, st_ = r_['pivot'], r_['stop']; rk = pv_ - st_
    if rk <= 0: continue
    trig = next((i_ for i_, d in enumerate(dsa) if S[s_][d][1] >= pv_), None)
    if trig is None: pp.append(dict(s=s_, d=r_['d'], trig=False)); continue
    now, stp = None, False
    for d in dsa[trig:]:
        if S[s_][d][2] <= st_: now, stp = -1.0, True; break
        now = (S[s_][d][3] - pv_) / rk
    pp.append(dict(s=s_, d=r_['d'], trig=True, now=round(now, 2), stopped=stp))
tr_ = [p_ for p_ in pp if p_['trig']]
SCORE = dict(since=LD_[0] if LD_ else SESSION, n=len(pp), triggered=len(tr_), above1r=sum(1 for p_ in tr_ if p_['now'] >= 1), stopped=sum(1 for p_ in tr_ if p_['stopped']),
             avgR=round(sum(p_['now'] for p_ in tr_) / len(tr_), 2) if tr_ else None, backfilled=sum(1 for r_ in rows_log if r_.get('backfill')), picks=pp)

# ---- the plan card (legacy Focus Zone card: light, status, watch, alerts, entry, stop, target, size, exit, drop, day N) ----
ACCT = PROF.load()   # EGE W0: capital / risk % of the selected risk profile (was a hardcoded 150000 / 1.0 copy)
THEME_BOOK = None
def theme_book():
    """PE_SURVIVAL rule 7: the one correlated-theme book for the Focus cards (real open positions + this build's pending sizes). Built once per process."""
    global THEME_BOOK
    if THEME_BOOK is None:
        THEME_BOOK = SURV.open_book(SESSION, lambda s_: (SLR.get(s_) or {}).get('sub'), SURV.context(SESSION, ACCT.capital)['idx']) if ACCT.name != PROF.LEGACY else []
    return THEME_BOOK
def card_size(x, regime_state='UNKNOWN', brake=1.0, book=None):
    """EGE W0 + PE_SURVIVAL: the Focus card's size through the one formula (risk_profile.size) with the survival rules (pe_survival.size_entry):
    RC_t-adjusted risk, loss halving, liquidity cap, turnover gate, gap buffer, EQ / circuit validator, cascade veto, pre-earnings trim, theme cap.
    A setup type has no registry evidence of its own, so a card is EXPERIMENTAL (a sleeve size under a gated profile; legacy AGGRESSIVE ignores maturity).
    `regime_state` is the W3 regime, known only after the cards are first built - card() starts at UNKNOWN (0 shares, named) and the regime pass
    below re-sizes every card. `book` is the shared theme book (theme_book(), the real open positions plus the pending sizes of the cards sized
    before this one); it is passed in so the card-size harness can extract this function without the module-level helper. Limitation: the card's
    displayed stop is not moved (shading applies to the size only here)."""
    P_ = x['plan']; ent, stp = P_['entry'], P_['stop']
    th_book = book if book is not None else []
    sym = x.get('s'); slr = SLR.get(sym) or {}; hz = list(slr.get('hazards') or [])
    sctx = SURV.context(SESSION, ACCT.capital); idx = sctx['idx']
    dates = SURV.event_dates(sym, SESSION, idx)
    nxt = min((d for d in dates if d >= SESSION), default=None)
    washout = x.get('owner') in SURV.WASHOUT_OWNERS
    cascade = SURV.cascade_veto(washout, sym, SESSION, idx)
    adtv = x.get('adtv'); px = x.get('px') or ent
    series = next((z for z in hz if z in ('T2T', 'BE', 'BZ')), 'EQ' if 'hazards' in slr else None)
    sz = SURV.size_entry(ACCT, symbol=sym, cell_evidence='EXPERIMENTAL', regime=regime_state,
                         brake=brake if regime_state == 'STRIKE' else 1.0, entry=ent, stop=stp, rc_t=sctx['rc_t'], rc0=sctx['rc']['rc0'],
                         loss_mult=sctx['loss']['mult'], conv_mult=sctx['conv']['applied_mult'], turnover_cr=adtv,
                         mcap_cr_val=SURV.mcap_cr(sym, px, SESSION, idx), adv_shares=(adtv * 1e7 / ent) if adtv and ent else None,
                         series=series, band_pct=2 if 'CIRCUIT_2PCT' in hz else None, washout=washout, cascade=cascade,
                         pre_trim=SURV.pre_earnings_trim(SESSION, dates),
                         theme_info=SURV.theme_check(sym, slr.get('sub'), nxt, th_book, sctx['rc_t']))
    sh = sz['shares']; f = ACCT.sleeve_factor('EXPERIMENTAL')
    light = x.get('light'); binding, rules, reason = sz['bindingCap'], list(sz['binding']), sz['reason']
    if sh and light != 'READY':        # M2 (owner rule, 2026-11-01): only a READY card is sized; WATCH / BLOCKED sizes 0 with the reason
        sh, binding = 0, 'status'
        rules = [f'card light {light}: only a READY card is sized']; reason = rules[0]
    if book is not None:
        SURV.book_allocate(book, sym, slr.get('sub'), nxt, sz['riskRs'] if sh else 0)
    rc_basis = f"RC_t Rs {sctx['rc_t']:,.0f} ({sctx['rc']['source']}), RC scale {sz.get('rcScale') or 1.0:.2f}x"
    return dict(shares=sh, loss=round(sz['riskRs']) if sh else 0, committed=round(sh * ent),
                basis=f'default account ₹{ACCT.capital:,} · profile {ACCT.name} · {ACCT.risk_pct:g}% risk = ₹{sz["profileRiskRs"]:,.0f} profile, '
                      f'₹{sz["rcAdjustedRiskRs"] or 0:,.0f} RC-adjusted ({rc_basis})' + (f' x {f:g} experiment sleeve' if f != 1.0 else '') + f' · regime {regime_state}',
                binding=binding, bindingRules=rules, profileRiskRs=sz['profileRiskRs'], rcAdjustedRiskRs=sz['rcAdjustedRiskRs'],
                gapBuffer=sz['gapBuffer'], stopUsed=sz['stop'], unknown=sz['unknown'], reason=reason,
                label=('PILOT' if sh else 'NONE'))   # M2: EXPERIMENTAL is never SUPPORTED, so every sized card is PILOT
def card(x):
    P_ = x['plan']; adr_ = x['adr'] or 0; piv, stp, ent = P_['pivot'], P_['stop'], P_['entry']
    rps = ent - stp
    near = round(piv * (1 - 0.5 * adr_ / 100), 2); gap = round(piv * (1 + 0.5 * adr_ / 100), 2)
    entry = {'E1': f'Buy-stop order at ₹{piv:.2f}: it fills only if the price trades through the trigger.',
             'E2': f'Buy only on a close above ₹{piv:.2f}, no higher than ₹{gap:.2f}.',
             'E3': f'Buy only if the price comes back to ₹{piv:.2f}. Limit order at that price, valid 3 sessions.'}[STYLE]
    EPS = ('EP_EVENT', 'EP_DELAYED', 'UNVERIFIED')
    if x['owner'] in EPS:   # NSE: the pre-open auction prices the news at the open; next-open buys lost money (NSE_CALIBRATION.md)
        e_ = EPBY.get(x['s']) or {}
        entry = (f"Event day: buy only above the opening-range high (first 15 minutes) once it holds - not at the next open."
                 if e_.get('age') == 0 else
                 f"Delayed EP: wait for the pullback to rest 3-15 sessions above ₹{stp:.2f}, then buy back through ₹{piv:.2f}. Never at the next open after the event.")
    warn = []
    if x.get('bandPct') and P_['stopPct'] > x['bandPct']:
        warn.append(f"Stop is {P_['stopPct']:.1f}% away, more than one {x['bandPct']}% price band: a locked day can jump it, the real loss can be bigger.")
    risk = piv - stp; r_to = round((piv - x['px']) / risk, 2) if risk > 0 else None
    cap_ok = P_['stopAdr'] is not None and P_['stopAdr'] <= 1.5
    if P_['stopAdr'] is not None and not cap_ok:
        warn.append(f"Stop is {P_['stopAdr']:.1f} normal days, over the 1.5-day anticipation cap.")
    watch_ = [f'closes above ₹{piv:.2f} on at least 1.5x usual volume', f'stays above ₹{stp:.2f}']
    if x['status'] == 'Tightening': watch_.append('daily ranges keep shrinking')
    if x['statusNote']: watch_.append(x['statusNote'])
    return dict(s=x['s'], light=x['light'], status=x['status'], note=x['statusNote'], flags=x['hflag'], warn=warn, selection=x['selection'], results=results_ep(x['s']) if x['owner'] in EPS else None, type=x['owner'], th=x['th'], px=x['px'], rr=P_['rr'],
                day=days_in_zone(x['s']), watch=watch_, softMargin=x.get('softMargin'), room=x.get('room'),
                deliv=x.get('deliv'), dcr=x.get('dcr'), adrmax=x.get('adrmax'), rvol20=x.get('rvol20'),
                volumeEventDates=((((x.get('selection') or {}).get('quality') or {}).get('metrics') or {}).get('volumeEventDates') or []), vcpContractions=x.get('vcpContractions'),
                vcpShrinking=x.get('vcpShrinking'), vduRatio=x.get('vduRatio'), impulseEfficiency=x.get('impulseEfficiency'), epMeta=x.get('epMeta'), ipoMeta=x.get('ipoMeta'),
                alerts=[f'₹{near:.2f} getting close (half a normal day below)', f'₹{piv:.2f} trigger', f'₹{stp:.2f} stop'],
                entry=entry, skip=f'Skip if it opens above ₹{gap:.2f} (more than half a normal day past the trigger).',
                stop=dict(px=stp, pct=P_['stopPct'], adr=P_['stopAdr'], band=P_['band'], perShare=round(rps, 2), cap15=cap_ok),
                rToTrigger=r_to,
                target=dict(px=P_['target'], src=P_['tsrc'], rr=P_['rr']),
                size=card_size(x, book=theme_book()),
                exit='Sell half at the target or +20%, whichever comes first; after +1R move the stop to the entry; sell the rest on a close under the 10-day line. (default, not validated)',
                drop=[f'close under ₹{stp:.2f}', '10 sessions in the zone without a trigger', '3 sessions extended past the trigger'],
                plan=P_)
CARDS = {x['s']: card(x) for x in short + watch + DESK[:10]}
SHORT_S = {x['s'] for x in short}

# ---- the four leader lists (moved from Today's table into Setups as a chart; Today keeps the theme chart) ----
def hard_of(s_):   # hollow dot: blocked or flagged (5% band, ASM1, under Rs 5 Cr)
    hz = (SLR.get(s_) or {}).get('hazards') or []; return bool(hz_block(hz) or [z for z in hz if z in ('CIRCUIT_5PCT', 'ASM1')] or (LS.get(s_) or {}).get('liq', 99) < 5)
LEAD = {k: [dict(s=r_['s'], th=r_.get('th'), rs=r_.get('rs'), hard=hard_of(r_['s']), tp=(LS.get(r_['s']) or {}).get('tp'),
                 selection=by[r_['s']]['selection'] if r_['s'] in by else dict(status='UNKNOWN', eligible=False, reasons=['no current shared selection record']),
                 focus=r_['s'] in SHORT_S) for r_ in LD['lists'][k]] for k in ('lol', 'rsnh', 'ready', 'mb')}

def desk_row(x):
    sm = x.get('softMargin') or {}
    P_ = x.get('plan') or {}
    return dict(s=x['s'], setupType=x.get('owner'), tier=sm.get('tier'), gatesPassed=sm.get('gatesPassed'),
                gatesNear=sm.get('gatesNear'), alphaRank=(sm.get('pillars') or {}).get('alphaRankScore'),
                selectionStatus=(x.get('selection') or {}).get('status'), status=x.get('status'), light=x.get('light'),
                px=x.get('px'), pivot=P_.get('pivot'), stop=P_.get('stop'), rr=P_.get('rr'), roomR=P_.get('room'),
                distToTriggerPct=round((x['px'] / P_['pivot'] - 1) * 100, 2) if P_.get('pivot') else None,
                gates=sm.get('gates'))
DESK_BOARD = [desk_row(x) for x in DESK[:8]]

# ---- W3: regime-first snipe engine (design/W3_SPEC_REGIME_SNIPE_ENGINE_2026-10-26.md). Reads only the tail of the bhav memmaps (no writes).
# Non-fatal: a failure ships state/status UNKNOWN with the reason, never a default, and never empties the other lists.
try:
    import regime as RGM, snipes as SNP
    _fr = RGM.load_frames(SESSION, refresh=False)
    W3_REGIME = RGM.compute_regime(_fr, upto=SESSION)
    W3_LEDGER = SNP.load_ledger_summary()
    W3_SNIPES = SNP.jsonable(SNP.compute_snipes(
        _fr, upto=SESSION, regime=W3_REGIME, surveillance=SNP.load_surveillance(), fno=SNP.load_fno(),
        themes={r_['s']: r_.get('sub') for r_ in SL['rows'] if r_.get('sub')},          # theme = the row's sub-industry, as above
        series_flags={r_['s']: list(r_.get('hazards') or []) for r_ in SL['rows']},     # T2T / BE / 2% band + the ASM/GSM tokens merged above
        ledger_summary=W3_LEDGER, capital=ACCT.capital, risk_pct=ACCT.risk_pct))
    del _fr
    _b = SNP.brake_from_summary(W3_LEDGER)[0]
    SURV.book_reset(theme_book())              # the re-size pass allocates the theme book again, in card order
    for _x in short + watch + DESK[:10]:       # EGE W0: re-size the Focus cards now that the regime and the live-evidence brake are known
        CARDS[_x['s']]['size'] = card_size(_x, W3_REGIME.get('state') or 'UNKNOWN', _b, book=theme_book())
    print(f"W3 regime {W3_REGIME['state']} ({W3_REGIME.get('label')}); snipes {W3_SNIPES['status']} {len(W3_SNIPES['candidates'])} listed, {len(W3_SNIPES['blocked'])} blocked", file=sys.stderr)
except Exception as e_:  # noqa: BLE001
    W3_REGIME = dict(state='UNKNOWN', reason=f'regime engine failed: {e_}', label='UNKNOWN'); W3_LEDGER = None
    W3_SNIPES = dict(status='UNKNOWN', reason=f'snipe engine failed: {e_}', candidates=[], blocked=[], regime=dict(state='UNKNOWN', reason=str(e_)))
    print(f'W3 engine failed: {e_}', file=sys.stderr)

clean = lambda x: {k: v for k, v in x.items() if not k.startswith('_')}
cand = {x['s']: x['_c'] for x in STK.values() if x['s'] in keep_c}
skipc = {}
for x in STK.values():
    if x['bucket'] == 'skip':
        for w_ in x['why']: skipc.setdefault(w_, []).append(x['s'])
for k in skipc: skipc[k] = dict(n=len(skipc[k]), names=sorted(skipc[k], key=lambda s: -STK[s]['adtv'])[:8])
out = dict(session=SESSION, verdict=VERDICT, cap=CAP, style=STYLE, styleWords=STYLE_WORDS[STYLE], rules=R,
           selectionPolicy=dict(version='shared-stock-selection-1', session=SESSION,
             quality=dict(adr=dict(method='ADRMAX / ADR20 expansion ratio (adr.py ADR20); the ADR level is a size/profile label, not a reject',
                                    expansionMin=ADR_EXPANSION_MIN, profileAt=ADRMAX_FLOOR), path=dict(method='net positive close move / sum absolute close moves', minChanges=20, maxChanges=60, efficiencyMin=0.314),
               tightness=dict(method='consecutive close-range run', minCloses=3, maxCloses=15, tolerance='max(1.5%, 0.6 × ADR)'),
               participation=dict(lookbackSessions=60, qualifying=['Simple Vol bullish PP (close vs previous close; prior 10 opposite bars)', 'Simple Volume Pro HVQ63/HVY252 (close > open; full inclusive window; ties count once by tier)'],
                 volumeCoverageSessions=312, currentQuietAllowed=True, unsupported=['HVO', 'HVIPO', 'HVE unless full lifetime coverage is proven'])),
             execution=dict(existingStatus=OKST, cushionMin=0.5, stopAdrMax=1.5, rr='finite positive; never promotes failed quality')),
           types=[dict(k=k, name=n, code=c, group=g, explain=e, evidence=k in EVIDENCE, noisy=k in NOISY, source='legacy builder (needs results / activity feeds)' if k in FROM_LEGACY else 'recomputed here') for k, n, c, g, e in T],
           counts=counts, totals=dict(names=len(STK), ready=len(ready), readyRaw=len(ready_raw), almost=len(almost), almostRaw=len(almost_raw),
                                      selectionUnknown=sum(1 for x in STK.values() if x['selection']['status'] == 'UNKNOWN'),
                                      selectionRejected=sum(1 for x in STK.values() if x['selection']['status'] == 'REJECTED'),
                                      skip=sum(1 for x in STK.values() if x['bucket'] == 'skip'), signal=sum(1 for x in STK.values() if x['bucket'] == 'signal')),
           shortlist=[x['s'] for x in short], watch=[x['s'] for x in watch], focusCap=FCAP, cards=CARDS, score=SCORE, leaders=LEAD, readyAll=[x['s'] for x in ready], almost=[x['s'] for x in almost[:30]], skip=skipc,
           stocks={s: clean(x) for s, x in STK.items()}, candles=cand, matrix=mat, since=dict(rows=sorted(H2, key=lambda x: (-len(x['path']), -STK[x['s']]['adtv']))[:14], stats=ft, sessions=R['histSessions'],
                      all=[dict(s=x['s'], t=x['t'], trig=x['trig'], now=x['now'], stopped=x['stopped'], path=x['path']) for x in H2]),
           backtest=dict(status='pending', note='Trade-level backtest per setup type and regime (in R, 2016+, leader/turnover weighted) is not run yet.'),
           setupTypeEdge=EDGE, flowCohort=FLOW_COHORT, flowCohortAsOf=SESSION, flowCohortRmvSource=SLICE_RMV_NOTE,
           deskBoard=DESK_BOARD, gateBottleneck=shared_selection.gate_bottleneck(COHORT))
# W3: new blocks. The v1 selection above stays untouched and is also exposed as `selectionV1` (shadow, one release: spec section 5).
out['regime'] = W3_REGIME; out['snipes'] = W3_SNIPES
out['selectionV1'] = dict(shadow=True, shortlist=out['shortlist'], watch=out['watch'], focusCap=out['focusCap'], readyAll=out['readyAll'], almost=out['almost'],
                          policy=out['selectionPolicy'], note='v1 gates (ADRMAX, ER60, tight closes, 1.5 ADR stop) are retired from decisions; kept for comparison (W3 spec section 5)')
if W3_LEDGER: out['ledgerSummary'] = W3_LEDGER
write_json_atomic(os.path.join(OUT, 'setups.json'), out, ensure_ascii=False, separators=(',', ':'))
print(json.dumps(out['totals']), 'cap', CAP, VERDICT, f'{time.time() - t0:.0f}s')
for t in counts: print(f"{t:16s} {counts[t]}")
print('FOCUS', [(x['s'], x['owner'], x['status'], x['plan']['rr']) for x in short]); print('WATCH', out['watch']); print('SCORE', {k: v for k, v in SCORE.items() if k != 'picks'})
print('shortlist', out['shortlist']); print('almost', out['almost'][:12]); print('since', ft)

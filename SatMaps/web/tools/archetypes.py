"""Archetype engines for SatMaps: the setups the W3 spec retired from READY and never rebuilt (design/DOC_COVERAGE_BUILT_STATUS_2026-10-26.md,
docs 2/3/4 and blueprint III.1/III.2).  Output: web/public/data/archetypes.json  +  persistent state design/data/archetype_state.json.

EVERYTHING HERE IS UNTESTED.  Statuses are WATCH / STALK / TRIGGER_READY / INVALIDATED / EXPIRED / UNBUYABLE, never ACT (W3 spec section 1: only a PROVEN
feature may ACT; none of these is).  Every constant is `# PROVISIONAL - untested`.  No backtest, no tuning.

Archetypes
  EP             Day 1 = first market-reaction bar after the filing (footprint_build.event_anchor: After/Holiday -> next session, During/Pre -> same).
                 Gates: gap >= max(2.5%, 1 ADR) and open above the 10-day high; gap > 10% or > 3.5 ADR is routed to dEP; prior-10d run <= 12%;
                 median turnover >= Rs 20 Cr.  Circuit-locked non-F&O -> UNBUYABLE (+ day-2 note).  Veto: DCR <= 0.35.  EOD confirm: DCR >= 0.70, RVOL >= 3.
  dEP            Days 2-8 (3-8 prime; 9+ EXPIRED).  Anchors H1, L1, VWAP1 (bhavcopy AVG_PRICE = the exact day VWAP).  Healthy digestion = closes > VWAP1,
                 depth <= 1.8 ADR off the post-EP peak, pause volume <= 0.45 V1 (or an RVOL <= 0.85 day), an inside day / NR4 in the flag.
                 dEP-A flag high + tick (stop 0.15% under the flag low); dEP-B undercut-and-reclaim of VWAP1 / rising EMA10, DCR >= 0.60 (stop 0.2% under
                 the pullback low).  Invalidations: gap-and-crap; day-2 dump; two closes < VWAP1 - 0.5 ADR; the L1 kill switch.
  EP_SPRING      Bad-results gap of -3% to -5% that closes green with DCR >= 0.75 and RVOL > 2.5.
  UR_PULLBACK    Model 3: close > rising SMA50; >= 2-session pullback touching EMA21/SMA50 with a VDU day; reclaim bar DCR >= 0.58 back above the touched
                 average; >= 1.2R of room to the prior 20-day high; stop under the 3-day pullback low.  SHAKEOUT_WATCH re-entry after a stop-hunt.
  STRETCH_SNAPBACK  Close >= 2.5 ADR below EMA21 while above a rising SMA50 or SMA200; liquid names only; not in FLUSH; target EMA21.
  IPO            Calendar days since listing: CLEAN d15-75 and d95-150, ANCHOR_UNLOCK_WATCH d25-35 and d85-95, PRE_IPO_CLIFF_BLACKOUT d160-195; listing-day
                 AVWAP (exact, AVG_PRICE x qty); day 31-35 absorption-reclaim trigger; lockinState with a provenance note.

Shared: dual-mode ruler (reclaim vs breakout: entry / stop / R to first supply + verdict), regime-adaptive rule-of-thirds exitPlan (breadth % above SMA50
picks CHOPPY or EXPANDING), a persisted state machine STALKING -> TRIGGERED -> SHAKEOUT_WATCH | INVALIDATED | EXPIRED.

Daily bars only, so intraday filters (15-minute ORB, intraday VWAP) are DEFERRED; when a trigger fires on a bar that also touches the stop we assume the
stop was hit (conservative).  No lookahead: every evaluation at bar k reads bars[<= k] only (the tests mutate the future and compare).

Run:  <python> web/tools/archetypes.py [--session YYYY-MM-DD] [--out PATH] [--state PATH] [--no-write] [--diag SYM ...] [--refresh]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import warnings
from bisect import bisect_right
from typing import Optional

import numpy as np

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
if H_ not in sys.path: sys.path.insert(0, H_)
import adr as ADR  # noqa: E402
from atomic_io import write_json_atomic  # noqa: E402

OUT_PATH = os.path.join(WEB, 'public', 'data', 'archetypes.json')
STATE_PATH = os.path.join(SAT, 'design', 'data', 'archetype_state.json')
RESULTS_PATH = os.path.join(SAT, 'design', 'data', 'feeds', 'ep_earnings_merged.jsonl')
IPO_PATH = os.path.join(WEB, 'public', 'data', 'ipo.json')
RSQ_PATH = os.path.join(WEB, 'public', 'data', 'rs_quality.json')
FNO_PATH = os.path.join(SAT, 'fno_symbols.json')

SCHEMA = 1
STATUSES = ('WATCH', 'STALK', 'TRIGGER_READY', 'INVALIDATED', 'EXPIRED', 'UNBUYABLE')
STATES = ('STALKING', 'TRIGGERED', 'SHAKEOUT_WATCH', 'INVALIDATED', 'EXPIRED')
TERMINAL = ('INVALIDATED', 'EXPIRED')
ARCHETYPES = ('EP', 'dEP', 'EP_SPRING', 'UR_PULLBACK', 'STRETCH_SNAPBACK', 'IPO')
STATUS_NOTE = 'UNTESTED: nothing here may ACT (W3 spec section 1). Every cut-off is a provisional constant in web/tools/archetypes.py.'

# ---------------------------------------------------------------- constants (all PROVISIONAL - untested)
TICK = 0.05                       # PROVISIONAL - untested   "a tick" (NSE minimum price step, Rs)
MIN_TURN_CR = 1.0                 # PROVISIONAL - untested: visibility floor, Rs Cr median daily turnover (DPC 3 / §9.2b)
INSTITUTIONAL_TURN_CR = 20.0      # PROVISIONAL - untested: institutional capacity tier threshold (Rs 20 Cr)
TURN_LOOK = 20                    # PROVISIONAL - untested   sessions before Day 1 used for the median turnover
LAKH_PER_CR = 100.0
EP_GAP_MIN_PCT = 2.5              # PROVISIONAL - untested
EP_GAP_MIN_ADR = 1.0              # PROVISIONAL - untested
EP_H10_LOOK = 10                  # PROVISIONAL - untested   gap must open above the highest high of the last 10 sessions
EP_GAP_CAP_PCT = 10.0             # PROVISIONAL - untested   gap above this routes to dEP
EP_GAP_CAP_ADR = 3.5              # PROVISIONAL - untested
EP_PRERUN_MAX_PCT = 12.0          # PROVISIONAL - untested   prior 10-session return
EP_PRERUN_LOOK = 10               # PROVISIONAL - untested
DEP_PRERUN_MAX_PCT = 15.0         # PROVISIONAL - untested   regime-split playbook: avoid a stock that rallied > 15% in the 10 days before earnings (leakage)
TERMINAL_VISIBLE_SESSIONS = 5     # PROVISIONAL - untested   an INVALIDATED / EXPIRED candidate is listed this many sessions after its last transition
GAP_CRAP_DCR = 0.35               # PROVISIONAL - untested
GAP_CRAP_DROP_ADR = 1.0           # PROVISIONAL - untested   closes below the open by more than this on heavy volume
GAP_CRAP_HEAVY_RVOL = 2.0         # PROVISIONAL - untested   "heavy volume" is not defined in the playbook
EOD_DCR = 0.70                    # PROVISIONAL - untested
EOD_RVOL = 3.0                    # PROVISIONAL - untested
STOP_NARROW_RANGE_PCT = 5.5       # PROVISIONAL - untested   Day-1 range <= this: stop = L1 - 0.15%; wider: VWAP1 - 0.30%
STOP_L1_BUF = 0.0015              # PROVISIONAL - untested
STOP_VWAP1_BUF = 0.003            # PROVISIONAL - untested
DEP_FIRST_DAY, DEP_PRIME_FROM, DEP_LAST_DAY = 2, 3, 8   # PROVISIONAL - untested   day 9+ is EXPIRED
DEP_DEPTH_MAX_ADR = 1.8           # PROVISIONAL - untested
DEP_PAUSE_VOL_MAX = 0.45          # PROVISIONAL - untested   x V1
DEP_PAUSE_RVOL_MAX = 0.85         # PROVISIONAL - untested
DEP_FLAG_LEN = 4                  # PROVISIONAL - untested   sessions in the flag
DEP_A_STOP_BUF = 0.0015           # PROVISIONAL - untested
DEP_B_STOP_BUF = 0.002            # PROVISIONAL - untested
DEP_B_DCR = 0.60                  # PROVISIONAL - untested
DEP_B_LOOK = 3                    # PROVISIONAL - untested   pullback sessions inspected for the touch
EMA10_RISE_LAG = 3                # PROVISIONAL - untested   EMA10 is "rising" when above its value this many sessions ago
DUMP_DAYS = (2,)                  # PROVISIONAL - untested   the playbook table says "Day 2/3"; the brief says day 2
DUMP_V_FRAC = 0.8                 # PROVISIONAL - untested
DUMP_DCR = 0.25                   # PROVISIONAL - untested
DUMP_ADR = 1.2                    # PROVISIONAL - untested
VWAP_BREACH_ADR = 0.5             # PROVISIONAL - untested
VWAP_BREACH_CLOSES = 2            # PROVISIONAL - untested
L1_KILL_BUF = 0.0015              # PROVISIONAL - untested
EVENT_VISIBLE_DAYS = 12           # PROVISIONAL - untested   dEP candidates are listed through this day count (EXPIRED / INVALIDATED stay visible)
MAX_TRADE_SESSIONS = 20           # PROVISIONAL - untested   hypothetical trade window before a TRIGGERED track is closed as EXPIRED
SPRING_GAP_MIN, SPRING_GAP_MAX = -5.0, -3.0   # PROVISIONAL - untested  percent
SPRING_DCR = 0.75                 # PROVISIONAL - untested
SPRING_RVOL = 2.5                 # PROVISIONAL - untested   strictly greater
SPRING_WINDOW = 5                 # PROVISIONAL - untested   sessions after the spring bar in which the break may fire
SPRING_STOP_BUF = 0.002           # PROVISIONAL - untested
UR_SMA_LAG = 5                    # PROVISIONAL - untested   SMA50 is "rising" when above its value this many sessions ago
UR_MIN_RUN = 2                    # PROVISIONAL - untested   pullback sessions touching EMA21/SMA50
UR_RUN_CAP = 10                   # PROVISIONAL - untested
UR_VDU_RVOL = 0.85                # PROVISIONAL - untested
UR_RECLAIM_DCR = 0.58             # PROVISIONAL - untested
UR_MIN_ROOM_R = 1.2               # PROVISIONAL - untested
UR_STOP_LOOK = 4                  # PROVISIONAL - untested   reclaim bar + 3 sessions before it (the 3-day pullback low)
UR_STOP_BUF = 0.002               # PROVISIONAL - untested
UR_ROOM_LOOK = 20                 # PROVISIONAL - untested
UR_SCAN_BACK = 10                 # PROVISIONAL - untested   signals older than this are only followed if the state file already holds them
UR_SHAKEOUT_WINDOW = 10           # PROVISIONAL - untested
UR_REENTRY_MAX = 1                # PROVISIONAL - untested
SNAP_STRETCH_ADR = 2.5            # PROVISIONAL - untested
SNAP_SMA200_LAG = 20              # PROVISIONAL - untested
SNAP_STOP_LOOK = 3                # PROVISIONAL - untested
SNAP_STOP_BUF = 0.002             # PROVISIONAL - untested
SNAP_MAX_HOLD = 8                 # PROVISIONAL - untested
LIQ_TURN_LAKH = 1000.0            # PROVISIONAL - untested   UR / snapback universe: median turnover >= Rs 10 Cr (regime.py liquidity rule)
IPO_CLEAN = ((15, 75), (95, 150))                 # PROVISIONAL - untested  calendar days since listing
IPO_ANCHOR = ((25, 35), (85, 95))                 # PROVISIONAL - untested
IPO_BLACKOUT = (160, 195)                         # PROVISIONAL - untested
IPO_ABSORB = (31, 35)                             # PROVISIONAL - untested
IPO_ABSORB_DCR = 0.60             # PROVISIONAL - untested
IPO_ABSORB_RVOL = 1.0             # PROVISIONAL - untested
IPO_ABSORB_LOOK = 3               # PROVISIONAL - untested   the undercut is judged against the prior 3 sessions' low
IPO_FIRE_SESSIONS = 3             # PROVISIONAL - untested
IPO_EXPIRED_VISIBLE_DAYS = 10     # PROVISIONAL - untested
IPO_STOP_LOOK = 5                 # PROVISIONAL - untested
IPO_STOP_BUF = 0.0015             # PROVISIONAL - untested
IPO_BREAKOUT_LOOK = 20            # PROVISIONAL - untested
EXPAND_BREADTH_PCT = 50.0         # PROVISIONAL - untested   breadth % above SMA50 at or above this = EXPANDING exits, below = CHOPPY
EXPAND_T1_R = 2.0                 # PROVISIONAL - untested
CHOPPY_T1_R = 1.0                 # PROVISIONAL - untested
CHOPPY_T2_ADR = 2.0               # PROVISIONAL - untested   stretch above EMA21, in ADR
STRETCH_HIGH_PCT = 80.0           # PROVISIONAL - untested   fallback for rs_quality constants.stretchHighPct
MIN_ROOM_R = 1.2                  # PROVISIONAL - untested   dual-mode verdict: less than this before first supply = cramped
SWING_K, ROOM_LOOK, ROOM_BUFFER = 5, 250, 1.0025   # first_supply(): same 5-bar swing rule as build_setups / snipes
SPLIT_LO, SPLIT_HI = ADR.SPLIT_LO, ADR.SPLIT_HI    # scale-break band (adr.py)
BREAK_LOOK = 30                   # PROVISIONAL - untested   sessions before an event that must be free of a scale break
BANDS, BAND_TOL = (0.05, 0.10, 0.20), 0.003        # circuit bands (snipes.circuit_lock)
LOCK_PROVENANCE = 'SEBI lock-in summary UNVERIFIED pending owner check, not legal advice'

DEFS = {
    'EP': 'Day 1 of an earnings reaction: the first session after the results were filed gapped up at least 2.5% (or one ADR) above the 10-day high, with no big run before it, in a stock trading at least Rs 20 Cr a day. Buy only if the close is strong (top 30% of the range) on 3x volume. Untested.',
    'dEP': 'Delayed earnings pivot: days 2-8 after an earnings gap, waiting for a quiet 2-4 day flag above the Day-1 average price (VWAP1) with shrinking volume, then a break of the flag high or a reclaim of VWAP1 / the rising 10-day average. Day 9+ it expires. Untested.',
    'EP_SPRING': 'Bad-news spring: results day gapped down 3-5% but buyers took it all the way up to a green close in the top quarter of the range on heavy volume. Watch for a break of that day\'s high. Untested.',
    'UR_PULLBACK': 'Undercut-and-reclaim pullback (Model 3): a stock above a rising 50-day average dips for 2+ sessions to its 21-day EMA or 50-day average on quiet volume, then closes back above it with a strong bar and at least 1.2R of room to the 20-day high. Untested.',
    'STRETCH_SNAPBACK': 'Snap-back bounce: a liquid stock closed 2.5+ ADR below its 21-day EMA while still above a rising 50- or 200-day average; the target is the EMA. Not allowed while the market is in a FLUSH. Untested.',
    'IPO': 'IPO lifecycle: days since listing decide the window (clean d15-75 and d95-150, anchor-unlock watch d25-35 and d85-95, blackout d160-195 before the pre-IPO investor lock-in ends), plus the listing-day anchored VWAP and a day 31-35 absorption-reclaim trigger. Lock-in dates are unverified. Untested.',
}


# ---------------------------------------------------------------- small helpers
def _f(x, nd=2):
    try:
        if x is None or not math.isfinite(float(x)): return None
        return round(float(x), nd)
    except (TypeError, ValueError):
        return None


def _fin(*xs):
    return all(x is not None and math.isfinite(x) for x in xs)


def jsonable(o):
    if isinstance(o, dict): return {str(k): jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [jsonable(v) for v in o]
    if isinstance(o, np.generic): return o.item()
    if isinstance(o, np.ndarray): return [jsonable(v) for v in o.tolist()]
    return o


def _ema(x: np.ndarray, n: int) -> np.ndarray:
    a = 2.0 / (n + 1); out = np.full(len(x), np.nan); prev = np.nan
    for i, v in enumerate(x):
        if math.isfinite(v): prev = v if not math.isfinite(prev) else prev + a * (v - prev)
        out[i] = prev
    return out


def _sma(x: np.ndarray, n: int, min_obs: int) -> np.ndarray:
    import pandas as pd
    return pd.Series(x).rolling(n, min_periods=min_obs).mean().to_numpy(dtype='float64')


class Bars:
    """One stock's daily bars, oldest first.  Every indicator array is causal (value at k uses bars <= k only).  `avg` = {date: exact day VWAP (AVG_PRICE)}."""
    def __init__(self, sym, dates, o, h, l, c, v, t=None, avg=None):
        a = lambda x: np.asarray(x, dtype='float64')
        self.sym = sym; self.dates = [str(d)[:10] for d in dates]; self.n = len(self.dates)
        self.o, self.h, self.l, self.c, self.v = a(o), a(h), a(l), a(c), a(v)
        self.t = a(t) if t is not None else self.v * self.c / 1e5      # turnover, Rs lakh
        self.avg = dict(avg or {})
        self.ema10, self.ema21 = _ema(self.c, 10), _ema(self.c, 21)
        self.sma50, self.sma200 = _sma(self.c, 50, 45), _sma(self.c, 200, 180)
        self._ix = {d: i for i, d in enumerate(self.dates)}

    def i(self, date): return self._ix.get(date)


def dcr(b: Bars, k: int):
    h, l, c = b.h[k], b.l[k], b.c[k]
    if not (_fin(h, l, c)) or h <= l: return None
    return float((c - l) / (h - l))


def rvol(b: Bars, k: int, n: int = 20):
    if k < n: return None
    w = b.v[k - n:k]; w = w[np.isfinite(w)]
    if len(w) < 15: return None
    m = float(w.mean())
    if not (m > 0 and math.isfinite(b.v[k])): return None
    return float(b.v[k] / m)


def adr_abs(b: Bars, k: int):
    """ADR20 in rupees at bar k = mean(H-L over the 20 PRIOR bars) (adr.py edge_v1, split-guarded); None when not computable."""
    lo = max(0, k - 59)
    p = ADR.adr20_pct(b.h[lo:k + 1], b.l[lo:k + 1], b.c[lo:k + 1], min_bars=15)
    return None if p is None else float(p / 100.0 * b.c[k])


def scale_break(b: Bars, lo: int, hi: int) -> bool:
    """True when a close or open in lo..hi sits outside [0.55, 1.80] x the previous close (an unadjusted split / bonus / consolidation)."""
    for j in range(max(1, lo), min(hi, b.n - 1) + 1):
        pc = b.c[j - 1]
        if not (_fin(pc) and pc > 0): continue
        for x in (b.c[j], b.o[j]):
            if _fin(x) and (x / pc <= SPLIT_LO or x / pc >= SPLIT_HI): return True
    return False


def circuit_lock(h, l, c, prev):
    """Reason when the bar looks locked at a circuit (high == low, or close == high within 0.3 points of a 5/10/20% move), else None (snipes.circuit_lock rule)."""
    if not _fin(h, l, c): return None
    if abs(h - l) <= 1e-9: return 'high equals low (no trading range)'
    if _fin(prev) and prev > 0 and abs(c - h) <= 1e-9:
        mv = abs(c / prev - 1.0)
        for band in BANDS:
            if abs(mv - band) <= BAND_TOL: return f'closed at the high, {mv * 100:.1f}% from the previous close (a {band * 100:.0f}% band)'
    return None


def first_supply(h, k: int, entry: float):
    """Nearest 5-bar swing high above entry (+0.25% buffer) in the last 250 bars up to k (build_setups.first_supply / snipes.first_supply rule)."""
    hh = np.nan_to_num(np.asarray(h[:k + 1], dtype='float64'), nan=0.0); K = SWING_K
    lo = max(K, len(hh) - ROOM_LOOK)
    peaks = [hh[j] for j in range(lo, len(hh) - K) if hh[j] > hh[j - K:j].max() and hh[j] > hh[j + 1:j + 1 + K].max()]
    up = [float(x) for x in peaks if x > entry * ROOM_BUFFER]
    return min(up) if up else None


def median_turn_cr(b: Bars, end_excl: int, look: int = TURN_LOOK):
    w = b.t[max(0, end_excl - look):end_excl]; w = w[np.isfinite(w)]
    return None if len(w) < 10 else float(np.median(w) / LAKH_PER_CR)


# ---------------------------------------------------------------- dual-mode ruler and rule-of-thirds exit plan
def _mode(entry, stop, supply):
    out = dict(entry=_f(entry), stop=_f(stop), risk=None, firstSupplyPrice=None, firstSupplyR=None, openSky=None)
    if not (_fin(entry, stop) and entry > stop): return out
    risk = entry - stop; out['risk'] = _f(risk)
    if supply is not None and supply > entry:
        out.update(firstSupplyPrice=_f(supply), firstSupplyR=_f((supply - entry) / risk), openSky=False)
    else:
        out['openSky'] = True
    return out


def _fmt_r(m):
    if m['risk'] is None: return 'n/a'
    return 'open sky' if m['openSky'] else f"{m['firstSupplyR']:+.1f}R"


def dual_mode(b: Bars, k: int, reclaim, breakout, reclaim_supply=None) -> dict:
    """reclaim / breakout = (entry, stop) or None.  First supply is the nearest swing high above each entry (`reclaim_supply(entry)` overrides it for the reclaim
    mode: UR_PULLBACK uses the prior 20-day high).  Verdict compares the room each mode leaves."""
    def mode(p, fn=None):
        if not p or not _fin(*p): return _mode(None, None, None)
        return _mode(p[0], p[1], fn(p[0]) if fn else first_supply(b.h, k, p[0]))
    rm, bm = mode(reclaim, reclaim_supply), mode(breakout)
    vr = math.inf if rm['openSky'] else (rm['firstSupplyR'] if rm['firstSupplyR'] is not None else None)
    vb = math.inf if bm['openSky'] else (bm['firstSupplyR'] if bm['firstSupplyR'] is not None else None)
    head = f'Reclaim {_fmt_r(rm)} vs breakout {_fmt_r(bm)}'
    if vr is None or vb is None: tail = 'one mode is not computable'
    elif vb < MIN_ROOM_R <= vr: tail = 'breakout chases into supply'
    elif vr < MIN_ROOM_R <= vb: tail = 'reclaim is cramped, breakout has the room'
    elif vr < MIN_ROOM_R and vb < MIN_ROOM_R: tail = f'neither mode has {MIN_ROOM_R:g}R of room before supply'
    else:
        tighter = rm['risk'] is not None and bm['risk'] is not None and rm['risk'] / rm['entry'] < bm['risk'] / bm['entry']
        tail = 'both modes have room' + ('; reclaim risk is tighter' if tighter else '')
    return dict(reclaimMode=rm, breakoutMode=bm, verdict=f'{head}: {tail}')


def exit_mode(breadth):
    """('CHOPPY'|'EXPANDING', basis).  Breadth % above SMA50 >= EXPAND_BREADTH_PCT -> EXPANDING.  Unknown breadth defaults to CHOPPY (hit-and-run) and says so."""
    if breadth is None: return 'CHOPPY', 'breadth unavailable: defaulted to the choppy (hit-and-run) mode'
    return ('EXPANDING' if breadth >= EXPAND_BREADTH_PCT else 'CHOPPY'), f'breadth {breadth:.1f}% above SMA50 vs the {EXPAND_BREADTH_PCT:g}% line'


def _legacy_exit_plan(b: Bars, k: int, entry, stop, supply, ctx) -> dict:
    """Regime-adaptive rule of thirds.  CHOPPY: T1 1/3 at +1R or first supply (whichever is nearer) then stop to breakeven; T2 1/3 at stretch >= 2 ADR above EMA21
    or at the stock's own stretch percentile (rs_quality.json); T3 trail under EMA10 on closes.  EXPANDING: T1 at +2R, then trail EMA21."""
    mode, basis = exit_mode(ctx.get('breadth'))
    risk = (entry - stop) if (_fin(entry, stop) and entry > stop) else None
    ema10, ema21, a = b.ema10[k], b.ema21[k], adr_abs(b, k)
    plan = dict(mode=mode, modeBasis=basis, breadthPct=_f(ctx.get('breadth'), 1), tested=False)
    if mode == 'EXPANDING':
        plan['rule'] = 'T1: 1/3 at +2R; then trail under the 21-day EMA on closes'
        plan['tranches'] = [dict(n=1, size='1/3', at=f'+{EXPAND_T1_R:g}R', level=_f(entry + EXPAND_T1_R * risk) if risk else None, then='keep the rest'),
                            dict(n=2, size='2/3', at='trail under EMA21 on closes', level=_f(ema21), then='exit on a close under it')]
        return plan
    t1 = None
    if risk:
        t1 = entry + CHOPPY_T1_R * risk
        if supply is not None and entry < supply < t1: t1 = supply
    own = (ctx.get('rsq') or {}).get(b.sym) or {}
    pct, sh = own.get('stretchPct'), ctx.get('stretch_high', STRETCH_HIGH_PCT)
    t2 = ema21 + CHOPPY_T2_ADR * a if _fin(ema21, a) else None
    plan['rule'] = 'T1: 1/3 at +1R or first supply, then stop to breakeven; T2: 1/3 at stretch >= 2 ADR above EMA21 or the stock\'s own stretch percentile; T3: trail under EMA10 on closes'
    plan['tranches'] = [
        dict(n=1, size='1/3', at='+1R or first supply, whichever is nearer', level=_f(t1), then='move the stop to breakeven'),
        dict(n=2, size='1/3', at=f'stretch >= {CHOPPY_T2_ADR:g} ADR above EMA21, or own stretch percentile >= {sh:g}', level=_f(t2), ownStretchPct=_f(pct, 1),
             ownStretchHit=None if pct is None else bool(pct >= sh), then='sell into strength'),
        dict(n=3, size='1/3', at='trail under EMA10 on closes', level=_f(ema10), then='exit on a close under it')]
    return plan


# ---------------------------------------------------------------- PE_EXITS: regime-polymorphic exit engine
# PROVISIONAL - untested. Nothing here may ACT. exit_plan() above is the live text and is unchanged; DEFAULT_EXIT_VERSION keeps the old behaviour.
# Sources: design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md sec 4 (state exit geometry), sec 6 Phase 3, sec 7.5 (R55 and R81 both
# tested head to head), sec 8.5 Sprints 1-2. Teacher ledgers (design/research/teachers/*.json) take precedence where they speak: partial at 2R
# (SK-077), 25% at 4R and the partial that recovers the original risk (CK-109, PB-133, SK-098), a trail chosen per stock by the average it respects
# (CK-121, PB-201), one close is not an exit by itself (MA-094, PB-172), and a gap through the stop exits at market (MA-091).
PE_CHOPPY_PARTIAL_R = 1.0          # CHOPPY partial at +1R ...
PE_HARVEST_PCT = 5.0               # ... or +5% from entry, whichever price level is reached first
PE_HARVEST_FRAC = 1 / 3            # doc: sell 33-50%. 1/3 is the default; 50% is a test dial
PE_EXPAND_PARTIAL_R = 2.0          # EXPANDING partial (the legacy T1 at +2R)
PE_EXPAND_BE_R = 2.5               # EXPANDING: the original stop holds until +2.5R (doc: 2.5 to 3.0R)
PE_ADR_STRETCH = 2.0               # close >= EMA21 + 2 x ADR20 -> trim
PE_ADR_FRAC = 1 / 3
PE_EXT5_PCT = 20.0                 # close >= 20% above the 5-EMA -> trim (doc: 10-20% of the position)
PE_EXT5_FRAC = 0.15
PE_BASE_EXT_PCT = 20.0             # base extension measured from entry as the base-pivot proxy (doc: 20-25%)
PE_BASE_EXT_FRAC = 0.20
PE_LOOK = 250                      # R11 lookback in sessions
PE_MIN_TESTS = 4                   # pullback tests needed before a per-stock trail choice is trusted
PE_TRAIL_CANDIDATES = ('EMA10', 'EMA21', 'SMA50', 'KALMAN')   # tie-break order: the earlier name wins
PE_LATE_PCT = 1.5                  # more than 1.5% above the pivot = LATE
PE_CHASE_PCT = 3.0                 # more than 3.0% above the pivot = CHASE
PE_STATES = ('CHOPPY', 'EXPANDING')
PE_CLOSE_RULES = ('ONE', 'R55', 'R81')
PE_PARTIALS = (None, 'R1_OR_SUPPLY', 'R1_OR_5PCT', 'R2')
PE_TRAILS = ('EMA10', 'EMA21', 'SMA50', 'KALMAN', 'SELECT')
PE_TRIMS = ('ADR_STRETCH', 'EXT5', 'BASE_EXT')


def _leg(partial=None, frac=PE_HARVEST_FRAC, be=None, trail='EMA21', trims=()):
    """One router state's rule set. be: None (original stop holds), 'AFTER_PARTIAL' (stop to entry from the bar after the partial) or an R-multiple."""
    return dict(partial=partial, frac=frac, be=be, trail=trail, trims=tuple(trims))


# Exit versions are data. The test kit and the teachers select by id. Each version differs from legacy_be1r by one variable where the sprints need it.
EXIT_VERSIONS = {
    'legacy_be1r': dict(
        label='Legacy (today): CHOPPY 1/3 at +1R or first supply, stop to entry, 1/3 at 2 ADR stretch, rest on EMA10 closes; EXPANDING 1/3 at +2R, rest on EMA21 closes',
        close_rule='ONE',
        CHOPPY=_leg('R1_OR_SUPPLY', be='AFTER_PARTIAL', trail='EMA10', trims=('ADR_STRETCH',)),
        EXPANDING=_leg('R2', be=None, trail='EMA21')),
    'poly_be': dict(
        label='Polymorphic breakeven, fixed trails: CHOPPY 1/3 at +1R or +5% (whichever first), stop to entry; EXPANDING 1/3 at +2R, original stop until +2.5R; EMA10 / EMA21 closes',
        close_rule='ONE',
        CHOPPY=_leg('R1_OR_5PCT', be='AFTER_PARTIAL', trail='EMA10'),
        EXPANDING=_leg('R2', be=PE_EXPAND_BE_R, trail='EMA21')),
    'poly_be_r55': dict(
        label='poly_be with EMA21 trail and the R55 close rule (two consecutive closes under EMA21)',
        close_rule='R55',
        CHOPPY=_leg('R1_OR_5PCT', be='AFTER_PARTIAL', trail='EMA21'),
        EXPANDING=_leg('R2', be=PE_EXPAND_BE_R, trail='EMA21')),
    'poly_be_r81': dict(
        label='poly_be with EMA21 trail and the R81 close rule (second close under EMA21 and under the prior low)',
        close_rule='R81',
        CHOPPY=_leg('R1_OR_5PCT', be='AFTER_PARTIAL', trail='EMA21'),
        EXPANDING=_leg('R2', be=PE_EXPAND_BE_R, trail='EMA21')),
    'poly_be_select_r55': dict(
        label='poly_be with the R11 per-stock trail (EMA10 / EMA21 / SMA50 / Kalman, by hold rate over 250 sessions) and the R55 close rule',
        close_rule='R55',
        CHOPPY=_leg('R1_OR_5PCT', be='AFTER_PARTIAL', trail='SELECT'),
        EXPANDING=_leg('R2', be=PE_EXPAND_BE_R, trail='SELECT')),
    'poly_be_select_r81': dict(
        label='poly_be with the R11 per-stock trail and the R81 close rule',
        close_rule='R81',
        CHOPPY=_leg('R1_OR_5PCT', be='AFTER_PARTIAL', trail='SELECT'),
        EXPANDING=_leg('R2', be=PE_EXPAND_BE_R, trail='SELECT')),
    'poly_be_kalman': dict(
        label='poly_be with the regime-adaptive Kalman trail L - k*sqrt(P_L) (kalman.py, gap re-init respected) and a single close',
        close_rule='ONE',
        CHOPPY=_leg('R1_OR_5PCT', be='AFTER_PARTIAL', trail='KALMAN'),
        EXPANDING=_leg('R2', be=PE_EXPAND_BE_R, trail='KALMAN')),
    'poly_be_trims': dict(
        label='poly_be with the extension trims: 2 ADR over EMA21, 20% over the 5-EMA, 20% base extension (each once per trade)',
        close_rule='ONE',
        CHOPPY=_leg('R1_OR_5PCT', be='AFTER_PARTIAL', trail='EMA10', trims=PE_TRIMS),
        EXPANDING=_leg('R2', be=PE_EXPAND_BE_R, trail='EMA21', trims=PE_TRIMS)),
    'poly_default': dict(
        label='Default for new plans: CHOPPY 1/3 at +1R or +5% then stop to entry; EXPANDING original stop until +2.5R; R11 per-stock trail on R81 closes; extension trims in both states',
        close_rule='R81',
        CHOPPY=_leg('R1_OR_5PCT', be='AFTER_PARTIAL', trail='SELECT', trims=PE_TRIMS),
        EXPANDING=_leg(None, be=PE_EXPAND_BE_R, trail='SELECT', trims=PE_TRIMS)),
    'poly_be_teacher_2r': dict(
        label='poly_be with the teacher-manual partial (Sakata SK-077 / SK-085): half at +2R, stop to entry after it, EMA10 closes',
        close_rule='ONE',
        CHOPPY=_leg('R2', frac=0.5, be='AFTER_PARTIAL', trail='EMA10'),
        EXPANDING=_leg('R2', be=PE_EXPAND_BE_R, trail='EMA21')),
}
NEW_PLAN_VERSION = 'poly_default'     # owner ruling 2026-11-01: the regime-polymorphic version is the default for NEW plans
DEFAULT_EXIT_VERSION = NEW_PLAN_VERSION
MARKET_STATE_PATH = os.path.join(WEB, 'public', 'data', 'market_state.json')

# Reward floor is a test dial. The live floor stays where the code has it (build_setups.py minRR = 1.5).
REWARD_FLOOR_VERSIONS = {'current_1p5R': 1.5, 'floor_2p5R': 2.5, 'floor_5p0R': 5.0}
DEFAULT_REWARD_FLOOR = 'current_1p5R'

for _vid, _spec in EXIT_VERSIONS.items():                       # fail at import on a malformed version, not mid-run
    assert _spec['close_rule'] in PE_CLOSE_RULES, _vid
    for _st in PE_STATES:
        _r = _spec[_st]
        assert _r['partial'] in PE_PARTIALS and _r['trail'] in PE_TRAILS and set(_r['trims']) <= set(PE_TRIMS), (_vid, _st)
        assert _r['be'] in (None, 'AFTER_PARTIAL') or isinstance(_r['be'], (int, float)), (_vid, _st)


def exit_version(vid):
    if vid not in EXIT_VERSIONS:
        raise KeyError(f'unknown exit version {vid!r}; known: {", ".join(sorted(EXIT_VERSIONS))}')
    return EXIT_VERSIONS[vid]


def state_rule(vid, state):
    if state not in PE_STATES:
        raise ValueError(f'router state must be CHOPPY or EXPANDING, got {state!r}')
    return exit_version(vid)[state]


def breakeven_rule(vid, state):
    """'AFTER_PARTIAL', an R-multiple, or None (the original stop holds) for this version and router state."""
    return state_rule(vid, state)['be']


def partial_level(partial, entry, risk, supply=None):
    """Price of the first partial, or None. R1_OR_SUPPLY: +1R, or the first supply when it sits nearer (legacy). R1_OR_5PCT: the lower of +1R and +5%.
    R2: +2R."""
    if partial is None:
        return None
    if partial == 'R1_OR_SUPPLY':
        t = entry + PE_CHOPPY_PARTIAL_R * risk
        return supply if (supply is not None and entry < supply < t) else t
    if partial == 'R1_OR_5PCT':
        return min(entry + PE_CHOPPY_PARTIAL_R * risk, entry * (1 + PE_HARVEST_PCT / 100.0))
    if partial == 'R2':
        return entry + PE_EXPAND_PARTIAL_R * risk
    raise ValueError(f'unknown partial rule {partial!r}')


def ma_respect_selector(b, k, kalman_level=None, look=PE_LOOK, min_tests=PE_MIN_TESTS):
    """R11 per-stock trail, causal at bar k. A pullback test is a session in the look-back whose low touches an average that the prior close sat
    above. The test is held when that session still closes at or above the average. The curve with the highest hold rate wins; ties go to the earlier
    name in PE_TRAIL_CANDIDATES. When no curve has min_tests tests, the choice is EMA21 with fallback=True."""
    curves = {'EMA10': b.ema10, 'EMA21': b.ema21, 'SMA50': b.sma50}
    if kalman_level is not None:
        curves['KALMAN'] = np.asarray(kalman_level, dtype='float64')
    lo = max(1, k - look + 1)
    stats = {}
    for name in PE_TRAIL_CANDIDATES:
        if name not in curves:
            continue
        m, held, tests = curves[name], 0, 0
        for j in range(lo, k + 1):
            if not _fin(m[j], m[j - 1], b.c[j - 1], b.l[j], b.c[j]):
                continue
            if b.c[j - 1] > m[j - 1] and b.l[j] <= m[j]:
                tests += 1
                held += int(b.c[j] >= m[j])
        stats[name] = dict(held=held, tests=tests)
    eligible = {n: s['held'] / s['tests'] for n, s in stats.items() if s['tests'] >= min_tests}
    if not eligible:
        return dict(choice='EMA21', fallback=True, rates={}, stats=stats)
    best = None
    for name in PE_TRAIL_CANDIDATES:
        if name in eligible and (best is None or eligible[name] > eligible[best]):
            best = name
    return dict(choice=best, fallback=False, rates={n: round(r, 3) for n, r in eligible.items()}, stats=stats)


def two_close_exit(b, k, line, rule='ONE'):
    """Trail exit on bar k's close. ONE: the close is under the line. R55: this and the prior close are both under it (two consecutive closes).
    R81: R55, and the second close is also under the prior day's low. line is aligned with b; NaN means no trail yet."""
    if rule not in PE_CLOSE_RULES:
        raise ValueError(f'unknown close rule {rule!r}')
    if k < 1 or not _fin(line[k], b.c[k]) or not b.c[k] < line[k]:
        return False
    if rule == 'ONE':
        return True
    if not _fin(line[k - 1], b.c[k - 1]) or not b.c[k - 1] < line[k - 1]:
        return False
    if rule == 'R55':
        return True
    return bool(b.c[k] < b.l[k - 1])


def extension_trims(close, ema21, ema5, adr, entry, trims):
    """Trims that fire on a close, as (name, fraction of the original position) in PE_TRIMS order."""
    out = []
    if 'ADR_STRETCH' in trims and _fin(close, ema21, adr) and close >= ema21 + PE_ADR_STRETCH * adr:
        out.append(('ADR_STRETCH', PE_ADR_FRAC))
    if 'EXT5' in trims and _fin(close, ema5) and close >= ema5 * (1 + PE_EXT5_PCT / 100.0):
        out.append(('EXT5', PE_EXT5_FRAC))
    if 'BASE_EXT' in trims and _fin(close, entry) and close >= entry * (1 + PE_BASE_EXT_PCT / 100.0):
        out.append(('BASE_EXT', PE_BASE_EXT_FRAC))
    return out


def kalman_arrays(b, reinit=None):
    """kalman.kalman_series over one stock's bars. Gap re-init comes from the open against the prior close (5% or more). reinit is an optional
    per-bar bool for results-day re-inits. Returns dict(L, trail, reinit): level in rupees, trail = L - k*sd in rupees, re-init flags per bar."""
    import kalman as KF  # lazy import keeps archetypes importable without the Kalman module
    prev = np.r_[np.nan, b.c[:-1]]
    avg = np.array([b.avg.get(d, np.nan) for d in b.dates], dtype='float64')
    res = KF.kalman_series(dict(close=b.c, open=b.o, prev=prev, avg=avg, reinit=reinit))
    return dict(L=res['L'], trail=res['trail'], reinit=res['reinit'])


def reward_floor_check(entry, stop, supply, floor=DEFAULT_REWARD_FLOOR):
    """Room to the first supply in R against a floor (a REWARD_FLOOR_VERSIONS id, or a number of R). No supply above entry = open sky (passes)."""
    f = REWARD_FLOOR_VERSIONS[floor] if isinstance(floor, str) else float(floor)
    risk = (entry - stop) if _fin(entry, stop) else None
    if risk is None or risk <= 0:
        return dict(ok=False, floor=f, roomR=None, openSky=False, why='no stop distance')
    if supply is None:
        return dict(ok=True, floor=f, roomR=None, openSky=True, why='open sky: no supply above entry')
    room = (supply - entry) / risk
    return dict(ok=bool(room >= f), floor=f, roomR=round(room, 2), openSky=False, why=f'room {room:.2f}R against a {f:g}R floor')


def pivot_distance_flag(entry, pivot):
    """Late-chase flag from the distance above the pivot: CHASE above 3%, LATE above 1.5%, OK at or below the pivot."""
    if not _fin(entry, pivot) or pivot <= 0:
        return dict(flag=None, pct=None)
    pct = (entry / pivot - 1.0) * 100.0
    flag = 'CHASE' if pct > PE_CHASE_PCT else ('LATE' if pct > PE_LATE_PCT else 'OK')
    return dict(flag=flag, pct=round(pct, 2))


def simulate_exit(b, k0, entry, stop, states, vid=DEFAULT_EXIT_VERSION, *, supply=None, kalman=None):
    """Walk one long from the close of bar k0 through the later daily bars under exit version vid.
    states is 'CHOPPY' or 'EXPANDING' for every bar, or a sequence indexed like b. Per bar, in this order (daily bars cannot order the intraday prints,
    so the stop is assumed hit first when a bar touches both a stop and a trigger):
      1. HARD STOP: the protective stop (original, or entry once breakeven is on) is hit when low <= stop. The rest exits at min(open, stop).
         Nothing after this step, including the trail, can override it.
      2. Intraday partial: when high reaches the partial level, sell the partial fraction at max(open, level). Breakeven from the next bar if the rule says so.
      3. Intraday R-breakeven: high >= entry + be_R x risk arms breakeven from the next bar.
      4. Close trims, each once per trade (ADR_STRETCH, EXT5, BASE_EXT).
      5. Trail on the close: once the trail line sits above the original stop, the close rule (ONE / R55 / R81) exits the rest.
    The trail is b's EMA10 / EMA21 / SMA50, or kalman['trail'] for KALMAN. SELECT is resolved once, at entry, by ma_respect_selector.
    Returns dict: events, exit (None when still open at the last bar), realised_R, open_fraction, mtm_R, partial_bar, breakeven_bar, trail_choice."""
    spec = exit_version(vid)
    if not 0 <= k0 < b.n - 1:
        raise ValueError('k0 must leave at least one bar after entry')
    risk = entry - stop
    if not risk > 0:
        raise ValueError('stop must sit below entry')
    state_of = (lambda k: states) if isinstance(states, str) else (lambda k: states[k])
    needs = {state_rule(vid, s)['trail'] for s in PE_STATES}
    if 'KALMAN' in needs and kalman is None:
        raise ValueError(f'exit version {vid} trails the Kalman level: pass kalman=kalman_arrays(b)')
    trail_choice = None
    if 'SELECT' in needs:
        trail_choice = ma_respect_selector(b, k0, kalman_level=None if kalman is None else kalman['L'])['choice']
    ema5 = _ema(b.c, 5)
    lines = {'EMA10': b.ema10, 'EMA21': b.ema21, 'SMA50': b.sma50}
    if kalman is not None:
        lines['KALMAN'] = kalman['trail']
    sold, pnl = 0.0, 0.0
    events, ex = [], None
    partial_bar = be_bar = None
    be_on = be_pending = False
    trims_done = set()
    last_close, last_k = None, None
    for k in range(k0 + 1, b.n):
        if be_pending and not be_on:
            be_on, be_bar, be_pending = True, k, False
        st = state_of(k)
        rule = state_rule(vid, st)
        o, h, l, c = b.o[k], b.h[k], b.l[k], b.c[k]
        if not _fin(o, h, l, c):
            continue
        last_close, last_k = c, k
        stop_now = max(stop, entry) if be_on else stop
        if l <= stop_now:
            px = min(o, stop_now)
            rem = 1.0 - sold
            pnl += rem * (px - entry)
            sold = 1.0
            kind = 'BE_STOP' if be_on else 'STOP'
            ex = dict(k=k, date=b.dates[k], kind=kind, price=px)
            events.append(dict(ex, frac=rem))
            break
        if partial_bar is None and rule['partial'] is not None:
            lvl = partial_level(rule['partial'], entry, risk, supply)
            if h >= lvl:
                frac = min(rule['frac'], 1.0 - sold)
                px = max(o, lvl)
                sold += frac
                pnl += frac * (px - entry)
                partial_bar = k
                events.append(dict(k=k, date=b.dates[k], kind='PARTIAL', price=px, frac=frac))
                if rule['be'] == 'AFTER_PARTIAL':
                    be_pending = True
        if isinstance(rule['be'], (int, float)) and not be_on and not be_pending and h >= entry + rule['be'] * risk:
            be_pending = True
        adr = adr_abs(b, k) if rule['trims'] else None
        for name, frac in extension_trims(c, b.ema21[k], ema5[k], adr, entry, rule['trims']):
            if name in trims_done or sold >= 1.0 - 1e-12:
                continue
            frac = min(frac, 1.0 - sold)
            sold += frac
            pnl += frac * (c - entry)
            trims_done.add(name)
            events.append(dict(k=k, date=b.dates[k], kind=f'TRIM_{name}', price=c, frac=frac))
        if sold >= 1.0 - 1e-12:
            ex = dict(k=k, date=b.dates[k], kind='TRIMMED_OUT', price=c)
            break
        tname = trail_choice if rule['trail'] == 'SELECT' else rule['trail']
        line = lines[tname]
        if _fin(line[k]) and line[k] > stop and two_close_exit(b, k, line, spec['close_rule']):
            rem = 1.0 - sold
            pnl += rem * (c - entry)
            sold = 1.0
            ex = dict(k=k, date=b.dates[k], kind='TRAIL_EXIT', price=c)
            events.append(dict(ex, frac=rem))
            break
    open_fraction = max(0.0, 1.0 - sold)
    mtm = pnl + (open_fraction * (last_close - entry) if (ex is None and last_close is not None) else 0.0)
    return dict(version=vid, state_at_entry=state_of(k0), trail_choice=trail_choice, events=events, exit=ex,
                realised_R=round(pnl / risk, 3), open_fraction=round(open_fraction, 3), mtm_R=round(mtm / risk, 3),
                partial_bar=partial_bar, breakeven_bar=be_bar)


def router_state(session=None, path=None):
    """(state, basis) from market_state.json's router. With a session, the file must be for that session. Missing, unreadable or other-session
    input gives CHOPPY, the conservative state, and the basis says why."""
    doc = _read_json(path or MARKET_STATE_PATH)
    if not isinstance(doc, dict):
        return 'CHOPPY', 'market_state.json unreadable: defaulted to CHOPPY'
    got = str(doc.get('session') or '')[:10]
    if session is not None and got != str(session)[:10]:
        return 'CHOPPY', f'market_state.json is for {got or "an unknown session"}, not {str(session)[:10]}: defaulted to CHOPPY'
    st = ((doc.get('router') or {}).get('state') or {}).get('value')
    if st not in PE_STATES:
        return 'CHOPPY', f'router state {st!r} not recognised: defaulted to CHOPPY'
    return st, f'router state {st} as of {got}'


_PARTIAL_TEXT = {'R1_OR_5PCT': '+1R or +5%, whichever comes first', 'R2': '+2R', 'R1_OR_SUPPLY': '+1R or the first supply, whichever is nearer'}
_TRAIL_TEXT = {'EMA10': '10-day average', 'EMA21': '21-day average', 'SMA50': '50-day average', 'KALMAN': 'Kalman trend line'}


def _poly_exit_plan(b: Bars, k: int, entry, stop, supply, ctx, version, pivot) -> dict:
    """Live-style plan for one candidate under a PE_EXITS version. The router state picks the branch (ctx['router_state'] when the build set it)."""
    state, basis = ctx.get('router_state'), ctx.get('router_basis')
    if state is None:
        state, basis = router_state(ctx.get('session'))
    rule = state_rule(version, state)
    risk = (entry - stop) if (_fin(entry, stop) and entry > stop) else None
    plan = dict(version=version, mode=state, modeBasis=basis, breadthPct=_f(ctx.get('breadth'), 1), tested=False, closeRule=exit_version(version)['close_rule'])
    tr, bits = [], []
    if rule['partial']:
        lvl = partial_level(rule['partial'], entry, risk, supply) if risk else None
        size = '1/3' if abs(rule['frac'] - 1 / 3) < 1e-9 else f"{rule['frac']:.0%}"
        then = 'stop to entry' if rule['be'] == 'AFTER_PARTIAL' else 'original stop holds'
        tr.append(dict(n=len(tr) + 1, size=size, at=_PARTIAL_TEXT[rule['partial']], level=_f(lvl), then=then))
        bits.append(f"sell {size} at {_PARTIAL_TEXT[rule['partial']]}, then {then}")
    if isinstance(rule['be'], (int, float)):
        tr.append(dict(n=len(tr) + 1, size='stop', at=f"+{rule['be']:g}R", level=_f(entry + rule['be'] * risk) if risk else None, then='stop to entry'))
        bits.append(f"original stop until +{rule['be']:g}R, then stop to entry")
    choice = ma_respect_selector(b, k)['choice'] if rule['trail'] == 'SELECT' else rule['trail']
    lvl = {'EMA10': b.ema10[k], 'EMA21': b.ema21[k], 'SMA50': b.sma50[k]}.get(choice)
    trail_name = _TRAIL_TEXT.get(choice, choice)
    how = 'R11 per-stock trail' if rule['trail'] == 'SELECT' else 'trail'
    tr.append(dict(n=len(tr) + 1, size='rest', at=f'{how}: {trail_name} on closes ({plan["closeRule"]} rule)', level=_f(lvl), then='exit on the close rule'))
    bits.append(f"rest on the {trail_name} ({choice}) with the {plan['closeRule']} close rule")
    ema5 = _ema(b.c, 5)[k]
    adr = adr_abs(b, k) if rule['trims'] else None
    for name in rule['trims']:
        if name == 'ADR_STRETCH':
            size, at, lv = '1/3', f'close {PE_ADR_STRETCH:g} ADR above the 21-day average', (b.ema21[k] + PE_ADR_STRETCH * adr) if _fin(b.ema21[k], adr) else None
        elif name == 'EXT5':
            size, at, lv = f'{PE_EXT5_FRAC:.0%}', f'close {PE_EXT5_PCT:g}% above the 5-day average', ema5 * (1 + PE_EXT5_PCT / 100.0) if _fin(ema5) else None
        else:
            size, at, lv = f'{PE_BASE_EXT_FRAC:.0%}', f'close {PE_BASE_EXT_PCT:g}% above entry (base extension)', entry * (1 + PE_BASE_EXT_PCT / 100.0) if _fin(entry) else None
        tr.append(dict(n=len(tr) + 1, size=size, at=at, level=_f(lv), then='once per trade'))
        bits.append(f'trim {size} when {at}')
    plan['rule'] = f'{state}: ' + '; '.join(bits) + '. Protective stop is a hard stop: a breach is an exit.'
    plan['tranches'] = tr
    return plan


def exit_plan(b: Bars, k: int, entry, stop, supply, ctx, pivot=None) -> dict:
    """Exit plan for a new candidate. Default is the regime-polymorphic NEW_PLAN_VERSION; ctx['exit_version'] = 'legacy_be1r' gives the old
    breadth-keyed plan. Both carry two information flags only: rewardFloor (room to the first supply against the live 1.5R floor, which is not changed)
    and pivotDistance (LATE above 1.5% over the pivot, CHASE above 3%)."""
    version = ctx.get('exit_version') or NEW_PLAN_VERSION
    if version == 'legacy_be1r':
        plan = _legacy_exit_plan(b, k, entry, stop, supply, ctx)
    else:
        plan = _poly_exit_plan(b, k, entry, stop, supply, ctx, version, pivot)
    plan['rewardFloor'] = reward_floor_check(entry, stop, supply, DEFAULT_REWARD_FLOOR)
    plan['pivotDistance'] = pivot_distance_flag(entry, pivot)
    return plan


# ---------------------------------------------------------------- state-machine helpers (a "track" is a plain dict)
def new_track(archetype, sym, anchor, first_seen):
    return dict(key=f'{archetype}|{sym}|{anchor}', archetype=archetype, s=sym, anchor=anchor, state='STALKING', firstSeen=first_seen, transitions=[])


def move(S, date, to, why):
    if S['state'] == to: return
    S['transitions'].append({'date': date, 'from': S['state'], 'to': to, 'why': why}); S['state'] = to


def _inv(rule, hit):
    return dict(rule=rule, hit=None if hit is None else bool(hit))


# ---------------------------------------------------------------- results events (EP / dEP / EP_SPRING)
_EA = []


def event_anchor(dates, filing_day, timing):
    """Session index that first traded on a results filing, or None.  Reuses footprint_build.event_anchor; the identical local copy is the fallback
    when that module cannot be imported (it pulls in the whole cluster-radar stack).  The import is attempted once per process."""
    if not _EA:
        try:
            import footprint_build as FB
            _EA.append(FB.event_anchor)
        except Exception:  # noqa: BLE001
            _EA.append(_event_anchor_local)
    return _EA[0](dates, filing_day, timing)


def _event_anchor_local(dates, filing_day, timing):
    if not filing_day or timing not in ('After', 'Holiday', 'During', 'Pre'): return None
    if filing_day < dates[0]: return None
    strict = timing in ('After', 'Holiday')
    for k, d in enumerate(dates):
        if (d > filing_day) if strict else (d >= filing_day): return k
    return None


def day1_anchors(b: Bars, d1: int):
    """(anchors, reason).  Reads bars <= d1 only."""
    if d1 < TURN_LOOK + 2 or d1 >= b.n: return None, 'short_history'
    o, h, l, c, v, prev = b.o[d1], b.h[d1], b.l[d1], b.c[d1], b.v[d1], b.c[d1 - 1]
    if not (_fin(o, h, l, c, v, prev) and min(o, h, l, c, prev) > 0 and h >= l): return None, 'bad_day1_bar'
    if scale_break(b, d1 - BREAK_LOOK, d1): return None, 'corporate_action_break'
    a1 = adr_abs(b, d1)
    if a1 is None or a1 <= 0: return None, 'no_adr'
    w10 = b.h[d1 - EP_H10_LOOK:d1]
    if not np.isfinite(w10).any(): return None, 'no_h10'
    pre = (b.c[d1 - 1] / b.c[d1 - 1 - EP_PRERUN_LOOK] - 1.0) * 100 if _fin(b.c[d1 - 1 - EP_PRERUN_LOOK]) and b.c[d1 - 1 - EP_PRERUN_LOOK] > 0 else None
    d1c = dcr(b, d1)
    A = dict(d1=d1, date=b.dates[d1], o1=float(o), h1=float(h), l1=float(l), c1=float(c), v1=float(v), prev=float(prev), adr1=float(a1),
             adrPct=float(a1 / prev * 100), gapPct=float((o / prev - 1) * 100), closeRetPct=float((c / prev - 1) * 100),
             h10=float(np.nanmax(w10)), preRun10d=None if pre is None else float(pre), medTurnCr=median_turn_cr(b, d1), dcr1=d1c, rvol1=rvol(b, d1),
             vwap1=b.avg.get(b.dates[d1]), rangePct=float((h - l) / h * 100), lock=circuit_lock(h, l, c, prev))
    return A, None


def classify_day1(A: dict):
    """(kind, reason).  kind in EP | EP_BURST | DEP_CAP | DEP_BURST | SPRING; a gate failure returns (None, reason) and no candidate is emitted."""
    g, ap = A['gapPct'], A['adrPct']
    liquid = A['medTurnCr'] is not None and A['medTurnCr'] >= MIN_TURN_CR
    if SPRING_GAP_MIN <= g <= SPRING_GAP_MAX and A['c1'] > A['o1'] and A['dcr1'] is not None and A['dcr1'] >= SPRING_DCR \
            and A['rvol1'] is not None and A['rvol1'] > SPRING_RVOL:
        return ('SPRING', None) if liquid else (None, 'illiquid')
    if g >= max(EP_GAP_MIN_PCT, EP_GAP_MIN_ADR * ap) and A['o1'] > A['h10']:
        if not liquid: return None, 'illiquid'
        if A['preRun10d'] is None: return None, 'no_prerun'
        if A['preRun10d'] > DEP_PRERUN_MAX_PCT: return None, 'prerun_gt_15pct'
        if A['preRun10d'] > EP_PRERUN_MAX_PCT: return 'DEP_LEAK', None          # fails the Day-1 EP leakage gate (12%), still a dEP (15% playbook veto)
        return ('DEP_CAP' if (g > EP_GAP_CAP_PCT or g > EP_GAP_CAP_ADR * ap) else 'EP'), None
    top = max(A['o1'], A['c1']) / A['prev'] - 1.0
    if top * 100 >= max(EP_GAP_MIN_PCT, EP_GAP_MIN_ADR * ap) and max(A['o1'], A['c1']) > A['h10']:
        if not liquid: return None, 'illiquid'
        if A['preRun10d'] is not None and A['preRun10d'] > DEP_PRERUN_MAX_PCT: return None, 'prerun_gt_15pct'
        move_adr = (A['c1'] - A['prev']) / A['adr1'] if A.get('adr1') and A['adr1'] > 0 else 0.0
        # §5.2 / DPC 6: Day-1 results burst with move >= 2.0 ADR and volume/DCR confirmation
        if move_adr >= 2.0 and eod_confirm(A):
            return 'EP_BURST', None
        return 'DEP_BURST', None
    return None, 'no_reaction'


def gap_crap(A: dict):
    """True when Day 1 is a gap-and-crap: DCR <= 0.35, or it closed more than 1 ADR under its open on heavy volume."""
    if A['dcr1'] is not None and A['dcr1'] <= GAP_CRAP_DCR: return True
    return bool((A['o1'] - A['c1']) > GAP_CRAP_DROP_ADR * A['adr1'] and A['rvol1'] is not None and A['rvol1'] >= GAP_CRAP_HEAVY_RVOL)


def eod_confirm(A: dict) -> bool:
    return bool(A['dcr1'] is not None and A['dcr1'] >= EOD_DCR and A['rvol1'] is not None and A['rvol1'] >= EOD_RVOL)


def eod_stop(A: dict):
    """L1 - 0.15% when the Day-1 range is at most 5.5%; otherwise VWAP1 - 0.30% (None when VWAP1 is missing)."""
    if A['rangePct'] <= STOP_NARROW_RANGE_PCT: return A['l1'] * (1 - STOP_L1_BUF), f'0.15% under the Day-1 low (range {A["rangePct"]:.1f}% <= {STOP_NARROW_RANGE_PCT:g}%)'
    if A['vwap1'] is None: return None, 'Day-1 range is wide and VWAP1 is not available'
    return A['vwap1'] * (1 - STOP_VWAP1_BUF), f'0.30% under VWAP1 (Day-1 range {A["rangePct"]:.1f}% is wide)'


def pause_health(b: Bars, d1: int, k: int, A: dict):
    """Digestion metrics over the pause sessions d1+1..k (bars <= k only).  Each value is True / False / None (not computable)."""
    if k <= d1: return None
    cl = b.c[d1 + 1:k + 1]
    hold = None if A['vwap1'] is None else bool(np.all(cl > A['vwap1']))
    pk = d1 + int(np.nanargmax(b.h[d1:k + 1]))
    depth = 0.0 if pk >= k else float((b.h[pk] - np.nanmin(b.l[pk + 1:k + 1])) / A['adr1'])
    vols = b.v[d1 + 1:k + 1]
    ratio = float(np.nanmean(vols) / A['v1']) if A['v1'] > 0 else None
    rv = [rvol(b, j) for j in range(d1 + 1, k + 1)]
    vol_ok = None if ratio is None else bool(ratio <= DEP_PAUSE_VOL_MAX or any(x is not None and x <= DEP_PAUSE_RVOL_MAX for x in rv))
    rng = b.h - b.l
    contraction = False
    for j in range(d1 + 1, k + 1):
        if b.h[j] < b.h[j - 1] and b.l[j] > b.l[j - 1]: contraction = True
        if j >= 3 and _fin(*rng[j - 3:j + 1]) and rng[j] < min(rng[j - 3:j]): contraction = True
    return dict(vwapHold=hold, depthAdr=_f(depth), depthOk=bool(depth <= DEP_DEPTH_MAX_ADR), pauseVolRatio=_f(ratio), volumeOk=vol_ok, rangeContraction=bool(contraction),
                peak=float(b.h[pk]))


def arm_dep(b: Bars, d1: int, k: int, A: dict):
    """What a buy-stop placed after the close of bar k would be.  A = flag high + tick (stop 0.15% under the flag low); B = undercut-and-reclaim of VWAP1 / rising
    EMA10 (stop 0.2% under the pullback low).  Each is dict(price, stop, ready) or None.  `ready` needs day count 2..7 at k (the trigger bar is then day 3..8)."""
    D = k - d1 + 1
    out = dict(health=pause_health(b, d1, k, A), A=None, B=None, day=D)
    if k <= d1: return out
    hl = out['health']; ok_window = DEP_FIRST_DAY <= D <= DEP_LAST_DAY - 1
    j0 = max(d1 + 1, k - DEP_FLAG_LEN + 1)
    fh, fl = float(np.nanmax(b.h[j0:k + 1])), float(np.nanmin(b.l[j0:k + 1]))
    a_ready = bool(ok_window and hl['vwapHold'] and hl['depthOk'] and hl['volumeOk'] and hl['rangeContraction'])
    out['A'] = dict(price=fh + TICK, stop=fl * (1 - DEP_A_STOP_BUF), flagHigh=fh, flagLow=fl, ready=a_ready)
    # B: pullback touch of VWAP1 or a rising EMA10 inside the last DEP_B_LOOK sessions, price back above the touched level on bar k
    e10 = b.ema10
    rising = k - EMA10_RISE_LAG >= 0 and _fin(e10[k], e10[k - EMA10_RISE_LAG]) and e10[k] > e10[k - EMA10_RISE_LAG]
    jb = max(d1 + 1, k - DEP_B_LOOK + 1); ref = None
    for j in range(jb, k + 1):
        if A['vwap1'] is not None and b.l[j] <= A['vwap1']: ref = ('VWAP1', A['vwap1']); break
        if rising and _fin(e10[j]) and b.l[j] <= e10[j]: ref = ('rising EMA10', float(e10[k])); break
    if ref is not None:
        pbl = float(np.nanmin(b.l[jb:k + 1]))
        back = bool(b.c[k] >= ref[1])
        b_ready = bool(ok_window and back and hl['volumeOk'] and hl['depthOk'])
        out['B'] = dict(price=float(b.h[k]) + TICK, stop=pbl * (1 - DEP_B_STOP_BUF), ref=ref[0], refLevel=float(ref[1]), ready=b_ready)
    return out


def invalidation_scan(b: Bars, d1: int, k: int, A: dict, S: dict):
    """Update S['inv'] counters for session k and return the rule name when a NEW invalidation fires on k (else None).  Bars <= k only."""
    inv = S['inv']; D = k - d1 + 1
    if D in DUMP_DAYS and not inv['dump']:
        d = dcr(b, k); v2 = b.v[k]
        if _fin(v2, b.c[k], b.c[k - 1]) and A['v1'] > 0 and d is not None and v2 >= DUMP_V_FRAC * A['v1'] and d <= DUMP_DCR \
                and (b.c[k - 1] - b.c[k]) > DUMP_ADR * A['adr1']:
            inv['dump'] = True; return 'day2_dump'
    if A['vwap1'] is not None and DEP_FIRST_DAY <= D <= DEP_LAST_DAY and not inv['vwap2']:
        if _fin(b.c[k]) and b.c[k] < A['vwap1'] - VWAP_BREACH_ADR * A['adr1']: inv['below'] += 1
        else: inv['below'] = 0
        if inv['below'] >= VWAP_BREACH_CLOSES:
            inv['vwap2'] = True; return 'two_closes_below_vwap1_minus_half_adr'
    if not inv['l1'] and _fin(b.l[k]) and b.l[k] < A['l1'] * (1 - L1_KILL_BUF):
        inv['l1'] = True; return 'l1_kill_switch'
    return None


def replay_event(b: Bars, d1: int, i: int, A: dict, kind: str, ctx: dict, S: Optional[dict] = None) -> dict:
    """Replay the event from Day 1 through bar i.  Returns the track S (state, transitions, entry/stop of a hypothetical trade, invalidation flags, armed levels)."""
    S = S or new_track('EP_SPRING' if kind == 'SPRING' else 'EV', b.sym, A['date'], A['date'])
    S.setdefault('inv', dict(crap=False, dump=False, vwap2=False, l1=False, below=0, springLow=False))
    S.update(entry=None, stop=None, trigIdx=None, trigType=None, pendingEod=False, unbuyable=False, kind=kind)
    fno = ctx.get('fno')
    if kind == 'SPRING':
        S['armed'] = dict(price=A['h1'] + TICK, stop=A['l1'] * (1 - SPRING_STOP_BUF))
    elif gap_crap(A):
        S['inv']['crap'] = True; move(S, A['date'], 'INVALIDATED', 'gap and crap: Day 1 closed weak (DCR %s)' % _f(A['dcr1']))
    elif kind in ('EP', 'EP_BURST'):
        if A['lock'] and fno is not None and b.sym.upper() not in fno: S['unbuyable'] = True
        elif kind == 'EP_BURST' or eod_confirm(A): S['pendingEod'] = True
    for k in range(d1 + 1, i + 1):
        if S['state'] in TERMINAL: break
        D = k - d1 + 1; date = b.dates[k]
        if kind == 'SPRING':
            _spring_step(b, d1, k, A, S, date); continue
        if S['pendingEod'] and S['state'] == 'STALKING':
            st, _w = eod_stop(A)
            is_burst = (S.get('kind') == 'EP_BURST')
            t_type = 'EP_BURST' if is_burst else 'EOD_CONFIRM'
            t_why = 'Results-day burst: bought at the Day-1 close' if is_burst else 'EOD confirmation: bought at the Day-1 close'
            move(S, date, 'TRIGGERED', t_why); S.update(entry=A['c1'], stop=st, trigIdx=d1, trigType=t_type, pendingEod=False)
        rule = invalidation_scan(b, d1, k, A, S)
        if rule: move(S, date, 'INVALIDATED', rule); break
        if S['state'] == 'TRIGGERED':
            if S['stop'] is not None and _fin(b.l[k]) and b.l[k] <= S['stop']: move(S, date, 'INVALIDATED', 'stop hit'); break
            if k - S['trigIdx'] >= MAX_TRADE_SESSIONS: move(S, date, 'EXPIRED', 'hypothetical trade window over'); break
            continue
        if D > DEP_LAST_DAY: move(S, date, 'EXPIRED', f'day {D}: past the dEP window (day {DEP_LAST_DAY}); route to base / IPO rules'); break
        prev_arm = arm_dep(b, d1, k - 1, A) if k - 1 > d1 else None
        if prev_arm and D >= DEP_PRIME_FROM:
            fired = None
            a = prev_arm['A']
            if a and a['ready'] and _fin(b.h[k]) and b.h[k] >= a['price'] and (A['vwap1'] is None or b.c[k] > A['vwap1']): fired = ('dEP-A', a)
            bb = prev_arm['B']
            if not fired and bb and bb['ready'] and _fin(b.h[k]) and b.h[k] >= bb['price'] and (dcr(b, k) or 0) >= DEP_B_DCR and b.c[k] >= bb['refLevel']: fired = ('dEP-B', bb)
            if fired:
                entry = max(float(b.o[k]), fired[1]['price'])
                move(S, date, 'TRIGGERED', f'{fired[0]} fired: high reached {fired[1]["price"]:.2f}'); S.update(entry=entry, stop=fired[1]['stop'], trigIdx=k, trigType=fired[0])
                if _fin(b.l[k]) and b.l[k] <= S['stop']: move(S, date, 'INVALIDATED', 'stop hit on the trigger session (assumed: order within a daily bar is unknown)'); break
    return S


def _spring_step(b: Bars, d1: int, k: int, A: dict, S: dict, date: str):
    arm = S['armed']
    if S['state'] == 'TRIGGERED':
        if _fin(b.l[k]) and b.l[k] <= S['stop']: move(S, date, 'INVALIDATED', 'stop hit')
        elif k - S['trigIdx'] >= MAX_TRADE_SESSIONS: move(S, date, 'EXPIRED', 'hypothetical trade window over')
        return
    if _fin(b.l[k]) and b.l[k] < arm['stop']:
        S['inv']['springLow'] = True; move(S, date, 'INVALIDATED', 'the spring low was undercut before the break'); return
    if _fin(b.h[k]) and b.h[k] >= arm['price']:
        move(S, date, 'TRIGGERED', f'spring bar high broken ({arm["price"]:.2f})'); S.update(entry=max(float(b.o[k]), arm['price']), stop=arm['stop'], trigIdx=k, trigType='SPRING_BREAK')
        if _fin(b.l[k]) and b.l[k] <= S['stop']: move(S, date, 'INVALIDATED', 'stop hit on the trigger session (assumed)')
        return
    if k - d1 >= SPRING_WINDOW: move(S, date, 'EXPIRED', f'no break of the spring high within {SPRING_WINDOW} sessions')


def _status_from_state(state):
    return {'INVALIDATED': 'INVALIDATED', 'EXPIRED': 'EXPIRED'}.get(state)


def build_event_candidate(b: Bars, d1: int, i: int, A: dict, kind: str, S: dict, ctx: dict, filing: Optional[dict] = None):
    """The candidate dict for one results event at bar i (None when the event has aged out of the visible window)."""
    D = i - d1 + 1
    c = float(b.c[i])
    notes = []
    med_turn = A.get('medTurnCr')
    cap_tier = 'INSTITUTIONAL' if (med_turn is not None and med_turn >= INSTITUTIONAL_TURN_CR) else 'THIN_LIQ'
    cap_label = 'INSTITUTIONAL_TIER' if cap_tier == 'INSTITUTIONAL' else 'SMALL_CAP_TIER'
    if kind == 'SPRING': arch = 'EP_SPRING'
    elif D == 1 and kind in ('EP', 'EP_BURST'): arch = 'EP'
    else: arch = 'dEP'
    if arch == 'dEP' and D > EVENT_VISIBLE_DAYS: return None
    if arch == 'EP_SPRING' and D > SPRING_WINDOW + EVENT_VISIBLE_DAYS: return None
    arm = arm_dep(b, d1, i, A) if (arch == 'dEP' and i > d1) else None
    inv = S['inv']
    # ---- anchors
    anchors = dict(day1=A['date'], H1=_f(A['h1']), L1=_f(A['l1']), VWAP1=_f(A['vwap1']), C1=_f(A['c1']), V1=_f(A['v1'], 0), adr1=_f(A['adr1']), adrPct=_f(A['adrPct']),
                   gapPct=_f(A['gapPct']), dcr1=_f(A['dcr1']), rvol1=_f(A['rvol1']), preRun10d=_f(A['preRun10d']), medTurnoverCr=_f(A['medTurnCr'], 1), capacityTier=cap_label, capacityTag=cap_tier, kind=kind,
                   filing=filing)
    if arm and arm['health']:
        hl = arm['health']; anchors['digestion'] = {k: hl[k] for k in ('vwapHold', 'depthAdr', 'depthOk', 'pauseVolRatio', 'volumeOk', 'rangeContraction')}
    # ---- entry / stop / trigger
    trig = stop = None; trigs = []
    if kind == 'SPRING':
        ar = S['armed']
        trig = dict(type='SPRING_BREAK', price=_f(ar['price']), why=f'buy a break of the spring bar high ({_f(A["h1"])}) + a tick, within {SPRING_WINDOW} sessions')
        stop = dict(price=_f(ar['stop']), why=f'{SPRING_STOP_BUF * 100:.1f}% under the spring bar low')
        entry_p, stop_p = ar['price'], ar['stop']
    elif arch == 'EP':
        st, st_why = eod_stop(A)
        is_burst = (kind == 'EP_BURST')
        t_type = 'EP_BURST' if is_burst else 'EOD_CONFIRM'
        t_why = ('Results-day burst: buy near the close with volume and DCR confirmation'
                 if is_burst
                 else f'3:20pm check: buy near the Day-1 close if DCR >= {EOD_DCR:g} and RVOL >= {EOD_RVOL:g} (today DCR {_f(A["dcr1"])}, RVOL {_f(A["rvol1"])})')
        trig = dict(type=t_type, price=_f(A['c1']), why=t_why)
        stop = dict(price=_f(st), why=st_why)
        entry_p, stop_p = A['c1'], st
    else:
        a = arm['A'] if arm else None; bb = arm['B'] if arm else None
        pick = None
        if a and a['ready']: pick = ('dEP-A', a)
        elif bb and bb['ready']: pick = ('dEP-B', bb)
        elif a: pick = ('dEP-A', a)
        if a: trigs.append(dict(type='dEP-A', price=_f(a['price']), stop=_f(a['stop']), ready=a['ready'], why=f'flag high {_f(a["flagHigh"])} + a tick; stop 0.15% under the flag low {_f(a["flagLow"])}'))
        if bb: trigs.append(dict(type='dEP-B', price=_f(bb['price']), stop=_f(bb['stop']), ready=bb['ready'], why=f'pullback touched {bb["ref"]} ({_f(bb["refLevel"])}) and closed back above it; buy a break of today\'s high, DCR >= {DEP_B_DCR:g}; stop 0.2% under the pullback low'))
        if pick:
            trig = dict(type=pick[0], price=_f(pick[1]['price']), why=next(t['why'] for t in trigs if t['type'] == pick[0]))
            stop = dict(price=_f(pick[1]['stop']), why='0.15% under the flag low' if pick[0] == 'dEP-A' else '0.2% under the pullback low')
            entry_p, stop_p = pick[1]['price'], pick[1]['stop']
        else:
            entry_p = stop_p = None
            trig = dict(type=None, price=None, why='Day 1 only: the flag has not started')
            stop = dict(price=None, why='no flag yet')
    # a track that already triggered reports the hypothetical trade
    if S['state'] == 'TRIGGERED' and S.get('entry') is not None:
        entry_p, stop_p = S['entry'], S['stop']
        trig = dict(type=S['trigType'], price=_f(S['entry']), why=f'triggered on {S["transitions"][-1]["date"]}')
        stop = dict(price=_f(S['stop']), why='stop of the triggered setup')
    risk = (entry_p - stop_p) if _fin(entry_p, stop_p) and entry_p > stop_p else None
    # ---- dual mode: reclaim = the support-reclaim entry (dEP-B / VWAP1 pullback), breakout = the flag / Day-1 high
    if kind == 'SPRING':
        recl, brk = (A['c1'], A['l1'] * (1 - SPRING_STOP_BUF)), (A['h1'] + TICK, A['l1'] * (1 - SPRING_STOP_BUF))
    elif arch == 'EP':
        s_ = eod_stop(A)[0]
        recl, brk = ((A['vwap1'], s_) if A['vwap1'] is not None and s_ is not None else None), ((A['h1'] + TICK, s_) if s_ is not None else None)
    else:
        a = arm['A'] if arm else None; bb = arm['B'] if arm else None
        ref = None
        if A['vwap1'] is not None or _fin(b.ema10[i]):
            cands = [x for x in (A['vwap1'], float(b.ema10[i]) if _fin(b.ema10[i]) else None) if x is not None and x <= c]
            ref = max(cands) if cands else (A['vwap1'] if A['vwap1'] is not None else None)
        pbl = float(np.nanmin(b.l[max(d1 + 1, i - DEP_B_LOOK + 1):i + 1])) if i > d1 else None
        recl = (ref, min(pbl, ref) * (1 - DEP_B_STOP_BUF)) if (ref is not None and pbl is not None) else None
        brk = (a['price'], a['stop']) if a else None
    dual = dual_mode(b, i, recl, brk)
    supply = first_supply(b.h, i, entry_p) if entry_p else None
    pre10 = float(np.nanmax(b.h[max(0, d1 - 10):d1])) if d1 > 0 else None         # pre-event 10-day high: the EP pivot
    plan = exit_plan(b, i, entry_p, stop_p, supply, ctx, pivot=pre10)
    # ---- invalidations (cumulative as of bar i)
    if kind == 'SPRING':
        invs = [_inv('spring_low_undercut_before_break', inv['springLow'])]
    else:
        invs = [_inv('gap_and_crap', inv['crap']), _inv('day2_dump', inv['dump']), _inv('two_closes_below_vwap1_minus_half_adr', inv['vwap2']),
                _inv('l1_kill_switch', inv['l1'])]
    # ---- status
    state = S['state']
    st = _status_from_state(state)
    why = ''
    if st is None:
        if S.get('unbuyable') and D == 1:
            st = 'UNBUYABLE'
            why = (f'Day-1 gap of {A["gapPct"]:.1f}% locked at a circuit ({A["lock"]}) in a non-F&O stock, so nobody could buy it. Day-2 note: do not chase the open '
                   '(the study had day-2 open entries at -0.12R); re-judge it as a dEP from the day-2 close.')
        elif state == 'TRIGGERED':
            st = 'WATCH'; why = f'Triggered ({S["trigType"]}) on {S["transitions"][-1]["date"]}; manage the exit plan, no fresh entry here.'
        elif arch == 'EP':
            if kind == 'EP_BURST':
                st = 'TRIGGER_READY'
                m_adr = (A['c1'] - A['prev']) / A['adr1'] if A.get('adr1') and A['adr1'] > 0 else 0.0
                why = f'Results-day burst: Day-1 intraday reaction of {A["closeRetPct"]:.1f}% ({m_adr:.1f} ADR) over the 10-day high on {A["rvol1"]:.1f}x volume (DCR {A["dcr1"]:.2f}).'
            elif eod_confirm(A):
                st = 'TRIGGER_READY'; why = (f'Day-1 earnings gap of {A["gapPct"]:.1f}% over the 10-day high, strong close (DCR {A["dcr1"]:.2f}) on {A["rvol1"]:.1f}x volume: '
                                             'the EOD confirmation passes. The 3:20pm entry has passed if this runs after the close.')
            else:
                st = 'WATCH'; why = (f'Day-1 earnings gap of {A["gapPct"]:.1f}% qualifies, but the EOD confirmation does not (DCR {_f(A["dcr1"])}, RVOL {_f(A["rvol1"])}). '
                                     'Hands off today; stalk it as a dEP from day 3.')
        elif arch == 'EP_SPRING':
            st = 'TRIGGER_READY'; why = (f'Results gapped {A["gapPct"]:.1f}% down but rallied to a green close (DCR {A["dcr1"]:.2f}) on {A["rvol1"]:.1f}x volume: a Wyckoff-style spring. '
                                         f'Buy only a break of its high within {SPRING_WINDOW} sessions.')
        else:
            hl = arm['health'] if arm else None
            if D == 1:
                why = {'DEP_CAP': f'Day-1 gap of {A["gapPct"]:.1f}% is over the cap (10% / 3.5 ADR), so no Day-1 buy: it is a dEP candidate.',
                       'DEP_BURST': 'Day-1 reaction without a qualifying gap (intraday burst): do not chase, stalk it as a dEP.',
                       'DEP_LEAK': f'Day-1 gap qualifies but the stock had already run {A["preRun10d"]:.1f}% in the 10 days before (over the 12% Day-1 limit): no Day-1 buy, stalk it as a dEP.',
                       'EP': 'Day 1.'}[kind]
                st = 'WATCH'
            else:
                a_r = bool(arm and arm['A'] and arm['A']['ready']); b_r = bool(arm and arm['B'] and arm['B']['ready'])
                if a_r or b_r:
                    st = 'TRIGGER_READY'
                    why = (f'dEP day {D}: healthy digestion above VWAP1 on light volume; trigger {trig["type"]} is armed at {trig["price"]} (stop {stop["price"]}). '
                           + ('Tomorrow is day %d.' % (D + 1)))
                elif hl and hl['vwapHold'] and hl['depthOk']:
                    st = 'STALK'
                    miss = [n for n, ok in (('volume has not dried up', hl['volumeOk']), ('no inside day / NR4 yet', hl['rangeContraction'])) if not ok]
                    why = f'dEP day {D}: price holds above VWAP1 and the pullback is shallow ({hl["depthAdr"]} ADR); waiting: ' + ('; '.join(miss) if miss else 'for the flag window') + '.'
                    if D > DEP_LAST_DAY - 1: why = f'dEP day {D}: last prime day, a trigger armed now would fire on day {D + 1}, after the window.'
                else:
                    st = 'WATCH'
                    bad = []
                    if hl is None or hl['vwapHold'] is None: bad.append('VWAP1 not available')
                    elif hl['vwapHold'] is False: bad.append('a close under VWAP1')
                    if hl is not None and hl['depthOk'] is False: bad.append('a pullback deeper than 1.8 ADR')
                    why = f'dEP day {D}: digestion is not clean yet (' + ', '.join(bad or ['no flag yet']) + ').'
    else:
        last = S['transitions'][-1] if S['transitions'] else None
        why = f'{st.title()} on {last["date"] if last else b.dates[i]}: {last["why"] if last else ""}.'
        if kind == 'EP' and st == 'EXPIRED': why = last['why']
    warns = []
    if A['lock'] and kind == 'EP' and ctx.get('fno') is None: warns.append(f'looks circuit-locked ({A["lock"]}) and the F&O list is missing: buyability unknown')
    if cap_tier == 'THIN_LIQ':
        warns.append(f'THIN_LIQ: median daily turnover Rs {_f(med_turn, 1)} Cr < Rs {INSTITUTIONAL_TURN_CR:g} Cr (small cap tier)')
    cand = dict(archetype=arch, s=b.sym, status=st, state=state, dayCount=D, anchors=anchors, trigger=trig, stop=stop, R=_f(risk), riskPct=_f(risk / entry_p * 100) if risk else None,
                firstSupplyR=None, capacityTier=cap_label, capacityTag=cap_tier,
                capacityNote=(f'thin: median daily turnover Rs {_f(med_turn, 1)} Cr < Rs {INSTITUTIONAL_TURN_CR:g} Cr' if cap_tier == 'THIN_LIQ' else None),
                invalidations=invs, exitPlan=plan, why=why, px=_f(c), dualMode=dual, triggers=trigs or None, transitions=S['transitions'], firstSeen=S['firstSeen'],
                key=f'{arch if arch == "EP_SPRING" else "EV"}|{b.sym}|{A["date"]}', untested=True, warnings=warns or None)
    # firstSupplyR must describe the primary entry: recompute directly
    if risk and supply is not None and supply > entry_p: cand['firstSupplyR'] = _f((supply - entry_p) / risk)
    elif risk: cand['firstSupplyR'] = None
    cand['openSky'] = bool(risk and supply is None)
    return cand


# ---------------------------------------------------------------- UR_PULLBACK (Model 3) and shakeout re-entry
def _touch(b: Bars, j: int):
    e, s, l = b.ema21[j], b.sma50[j], b.l[j]
    if not _fin(e, s, l): return None
    return (bool(l <= e), bool(l <= s))


def touch_run(b: Bars, end: int, cap: int = UR_RUN_CAP):
    """(length, touched EMA21, touched SMA50, first index) of the consecutive sessions ending at `end` whose low touched / undercut EMA21 or SMA50."""
    m = 0; t21 = t50 = False; j = end
    while j >= 0 and m < cap:
        t = _touch(b, j)
        if t is None or not (t[0] or t[1]): break
        t21 |= t[0]; t50 |= t[1]; m += 1; j -= 1
    return m, t21, t50, j + 1


def ur_trend(b: Bars, k: int) -> bool:
    s, sp = b.sma50[k], b.sma50[k - UR_SMA_LAG] if k >= UR_SMA_LAG else np.nan
    return bool(_fin(s, sp, b.c[k]) and b.c[k] > s and s > sp)


def ur_signal(b: Bars, k: int):
    """Model 3 reclaim bar at k (bars <= k).  Returns dict(ok, why[], ...) or None when the trend filter / history fails."""
    if k < 60 or not ur_trend(b, k): return None
    m, t21, t50, j0 = touch_run(b, k - 1)
    d = dcr(b, k); up = bool(_fin(b.c[k], b.c[k - 1]) and b.c[k] > b.c[k - 1])
    vdu = [rvol(b, j) for j in range(k - m, k)] if m else []
    has_vdu = any(x is not None and x <= UR_VDU_RVOL for x in vdu)
    ref = b.ema21[k] if t21 else b.sma50[k]
    reclaimed = bool(m and _fin(ref) and b.c[k] > ref)
    entry = float(b.c[k]); lo = float(np.nanmin(b.l[k - UR_STOP_LOOK + 1:k + 1]))
    stop = lo * (1 - UR_STOP_BUF); risk = entry - stop
    p20 = float(np.nanmax(b.h[k - UR_ROOM_LOOK:k]))
    room = (p20 - entry) / risk if (risk > 0 and p20 > entry) else None       # None: the close is already at / above the prior 20-day high (a breakout, not a reclaim)
    room_ok = bool(risk > 0 and room is not None and room >= UR_MIN_ROOM_R)
    fails = []
    if m < UR_MIN_RUN: fails.append(f'pullback only {m} session(s) at EMA21/SMA50 (need {UR_MIN_RUN})')
    if not has_vdu: fails.append(f'no volume dry-up day (RVOL <= {UR_VDU_RVOL:g}) in the pullback')
    if d is None or d < UR_RECLAIM_DCR: fails.append(f'reclaim bar DCR {_f(d)} < {UR_RECLAIM_DCR:g}')
    if not up: fails.append('not an up-bar')
    if not reclaimed: fails.append('close did not get back above the touched average')
    if not room_ok: fails.append('no stop distance' if risk <= 0 else 'the close is already at or above the prior 20-day high' if room is None else f'room to the 20-day high {_f(room)}R < {UR_MIN_ROOM_R:g}R')
    return dict(ok=not fails, fails=fails, run=m, t21=t21, t50=t50, vdu=has_vdu, dcr=d, entry=entry, stop=stop, risk=risk, p20=p20, roomR=room, ref=ref,
                refName='EMA21' if t21 else 'SMA50')


def ur_replay(b: Bars, k0: int, i: int, S: dict, sig: dict) -> dict:
    """Lifecycle of a UR signal that fired at k0 (entry = that close).  STALKING(TRIGGER_READY at k0) -> TRIGGERED -> stop hit -> SHAKEOUT_WATCH (one re-entry) ..."""
    S.update(entry=sig['entry'], stop=sig['stop'], sigIdx=k0, reentries=0, stopIdx=None, ranR=False, readyIdx=k0, trigType='RECLAIM_CLOSE')
    for k in range(k0 + 1, i + 1):
        if S['state'] in TERMINAL: break
        date = b.dates[k]
        if S['state'] == 'STALKING':
            move(S, date, 'TRIGGERED', f'the {sig["refName"]} reclaim bar of {b.dates[S["readyIdx"]]} taken at its close ({S["entry"]:.2f})'); S['trigIdx'] = S['readyIdx']
        if S['state'] == 'TRIGGERED':
            risk = S['entry'] - S['stop']
            if _fin(b.h[k]) and b.h[k] >= S['entry'] + risk: S['ranR'] = True
            if _fin(b.l[k]) and b.l[k] <= S['stop']:
                if S['ranR']: move(S, date, 'EXPIRED', 'stopped after having run +1R: profit protected, not a stop-hunt')
                elif S['reentries'] >= UR_REENTRY_MAX: move(S, date, 'INVALIDATED', 'second stop-out: setup abandoned')
                else: move(S, date, 'SHAKEOUT_WATCH', 'stop hit: watching for a stop-hunt reclaim'); S['stopIdx'] = k
                continue
            if k - S['trigIdx'] >= MAX_TRADE_SESSIONS: move(S, date, 'EXPIRED', 'hypothetical trade window over')
            continue
        if S['state'] == 'SHAKEOUT_WATCH':
            if k - S['stopIdx'] > UR_SHAKEOUT_WINDOW: move(S, date, 'EXPIRED', f'no re-entry reclaim within {UR_SHAKEOUT_WINDOW} sessions of the stop-out'); break
            if _fin(b.c[k], b.sma50[k]) and b.c[k] < b.sma50[k]: move(S, date, 'INVALIDATED', 'closed under the 50-day average: trend gone'); break
            if S.get('readyIdx') is not None and S['readyIdx'] > S['stopIdx'] and k == S['readyIdx'] + 1:
                S['reentries'] += 1; S['trigIdx'] = S['readyIdx']
                move(S, date, 'TRIGGERED', f're-entry on the reclaim bar of {b.dates[S["readyIdx"]]}'); S.update(entry=S['reEntry'], stop=S['reStop'], ranR=False); continue
            re = ur_reentry(b, k, S)
            if re: S.update(readyIdx=k, reEntry=re['entry'], reStop=re['stop'])
    return S


def ur_reentry(b: Bars, k: int, S: dict):
    """After a stop-out: a reclaim bar back above EMA21 with DCR >= 0.58, an up-bar, a dry-up day in the last 3 sessions, and the SMA50 trend intact."""
    if k <= S['stopIdx'] or not ur_trend(b, k): return None
    d = dcr(b, k)
    if d is None or d < UR_RECLAIM_DCR or not (b.c[k] > b.c[k - 1]) or not (_fin(b.ema21[k]) and b.c[k] > b.ema21[k]): return None
    if not any((rvol(b, j) or 9) <= UR_VDU_RVOL for j in range(k - 3, k)): return None
    lo = float(np.nanmin(b.l[k - UR_STOP_LOOK + 1:k + 1]))
    return dict(entry=float(b.c[k]), stop=lo * (1 - UR_STOP_BUF))


def ur_candidates(b: Bars, i: int, ctx: dict, persisted: Optional[dict] = None):
    """(candidate | None).  Signals inside the scan window (plus one the state file already holds) are walked oldest to newest: a signal that fires while an earlier
    one is still alive (TRIGGERED or SHAKEOUT_WATCH) is not a new entry, so the earlier track is kept and its own re-entry rule handles it.  With no signal in
    the window a stalker (trend intact, pulling back to EMA21 / SMA50) is reported instead."""
    ks = [k for k in range(max(59, i - UR_SCAN_BACK), i + 1) if (lambda s_: bool(s_ and s_['ok']))(ur_signal(b, k))]
    if persisted and persisted.get('archetype') == 'UR_PULLBACK' and persisted.get('state') not in TERMINAL and persisted.get('sigDate'):
        k0 = b.i(persisted['sigDate'])
        if k0 is not None and k0 not in ks and (ur_signal(b, k0) or {}).get('ok'): ks.insert(0, k0)
    cur = None
    for k in sorted(ks):
        if cur is not None:
            T = new_track('UR_PULLBACK', b.sym, b.dates[cur[0]], b.dates[cur[0]]); ur_replay(b, cur[0], k, T, cur[1])
            if T['state'] not in TERMINAL: continue
        cur = (k, ur_signal(b, k))
    if cur is not None:
        k, sig = cur
        S = new_track('UR_PULLBACK', b.sym, b.dates[k], b.dates[k]); S['sigDate'] = b.dates[k]
        ur_replay(b, k, i, S, sig)
        return _ur_cand(b, i, ctx, S, sig, k)
    # stalker
    if not ur_trend(b, i): return None
    m, t21, t50, j0 = touch_run(b, i)
    if m < 1: return None
    S = new_track('UR_PULLBACK', b.sym, b.dates[j0], b.dates[j0])
    return _ur_cand(b, i, ctx, S, None, None, stalk=(m, t21, t50, j0))


DIP_RULE = 'had at least one quiet day in the dip'      # Model 3 wording; the rule itself (any dip session with RVOL <= UR_VDU_RVOL) is unchanged


def vdu_text(f) -> dict:
    """features.json pullback-VDU verdict as plain words: the MEDIAN volume of the pullback's red days against the 50-session median. A different question
    from the Model 3 gate ("was any one dip day quiet"), so the two can both be true: overall selling can be heavy while one day was quiet."""
    if not isinstance(f, dict): return dict(available=False, ratio=None, dried=None, redDays=None, text='overall selling on red days: not available')
    r, ok, n = f.get('pullbackVdu'), f.get('vduOk'), f.get('pullbackRedDays')
    if r is None or ok is None: return dict(available=True, ratio=None, dried=None, redDays=n, text='overall selling on red days: no red day in this pullback to judge')
    return dict(available=True, ratio=_f(r, 2), dried=bool(ok), redDays=n, text=f"overall selling on red days: {round(r * 100):.0f}% of normal: {'dried up' if ok else 'not dried up'}")


def ur_gate_notes(b: Bars, i: int, ctx: dict, sig, sigk, stalk) -> dict:
    """Gate 2 (DIPPED TO SUPPORT) wording from the engine itself, plus the features pullback-VDU verdict next to it, so the panel can never print
    "quiet volume" beside "not dried up" without saying they measure different things."""
    days = range(sigk - sig['run'], sigk) if sig is not None else range(i - stalk[0] + 1, i + 1)
    rv = [x for x in (rvol(b, j) for j in days) if x is not None]
    lo = min(rv) if rv else None
    quiet = None if lo is None else bool(lo <= UR_VDU_RVOL)
    word = ('could not be judged (no volume baseline)' if quiet is None else
            f'{DIP_RULE}: yes, the quietest day traded {round(lo * 100):.0f}% of normal volume' if quiet else
            f'{DIP_RULE}: no, the quietest day traded {round(lo * 100):.0f}% of normal volume (quiet = {round(UR_VDU_RVOL * 100):.0f}% or less)')
    feats = (ctx.get('features') or {}).get(b.sym)
    vt = vdu_text(feats) if ctx.get('features') is not None else dict(available=False, ratio=None, dried=None, redDays=None, text=f"overall selling on red days: not available ({ctx.get('featuresNote') or 'no features'})")
    return dict(dip=dict(rule=DIP_RULE, quietDay=quiet, quietestRvol=_f(lo), sessions=len(rv), text=word), overallSelling=vt, text=f"{word}; {vt['text']}")


def _ur_cand(b: Bars, i: int, ctx: dict, S: dict, sig, sigk, stalk=None):
    c = float(b.c[i])
    state = S['state']
    if sig is not None:
        D = i - sigk + 1; entry_p, stop_p = S['entry'], S['stop']
        if state == 'STALKING': trig = dict(type='RECLAIM_CLOSE', price=_f(sig['entry']), why=f'the reclaim bar closed at {_f(sig["entry"])} back above the {sig["refName"]} (DCR {_f(sig["dcr"])}, {sig["run"]}-session pullback with a dry-up day)')
        else: trig = dict(type='RECLAIM_CLOSE', price=_f(S['entry']), why=f'taken at the close of {b.dates[S["trigIdx"]]}' if S.get('trigIdx') is not None else 'reclaim close')
        stop = dict(price=_f(stop_p), why=f'{UR_STOP_BUF * 100:.1f}% under the 3-day pullback low')
        anchors = dict(signalDay=b.dates[sigk], run=sig['run'], touched='EMA21' if sig['t21'] else 'SMA50', reclaimDcr=_f(sig['dcr']), prior20dHigh=_f(sig['p20']), roomR=_f(sig['roomR']),
                       ema21=_f(b.ema21[i]), sma50=_f(b.sma50[i]), medTurnoverCr=_f(median_turn_cr(b, i + 1), 1))
        if S.get('readyIdx') is not None and S['readyIdx'] != sigk and state in ('SHAKEOUT_WATCH', 'TRIGGERED'): anchors['reentryReadyDay'] = b.dates[S['readyIdx']]
    else:
        m, t21, t50, j0 = stalk; D = m
        ref = float(b.ema21[i]) if t21 else float(b.sma50[i])
        lo = float(np.nanmin(b.l[max(0, i - UR_STOP_LOOK + 1):i + 1])); stop_p = lo * (1 - UR_STOP_BUF); entry_p = max(ref, c) if _fin(ref) else c
        trig = dict(type='RECLAIM_CLOSE', price=_f(ref), why=f'needs a close back above the {"EMA21" if t21 else "SMA50"} ({_f(ref)}) with DCR >= {UR_RECLAIM_DCR:g}, an up-bar and >= {UR_MIN_ROOM_R:g}R of room')
        stop = dict(price=_f(stop_p), why=f'{UR_STOP_BUF * 100:.1f}% under the 3-day pullback low')
        entry_p = ref if _fin(ref) else c
        anchors = dict(pullbackStart=b.dates[j0], run=m, touched='EMA21' if t21 else 'SMA50', ema21=_f(b.ema21[i]), sma50=_f(b.sma50[i]),
                        medTurnoverCr=_f(median_turn_cr(b, i + 1), 1))   # m5: ADTV wired so sizing can check the floor
    risk = (entry_p - stop_p) if _fin(entry_p, stop_p) and entry_p > stop_p else None
    p20 = float(np.nanmax(b.h[i - UR_ROOM_LOOK:i])) if i >= UR_ROOM_LOOK else None          # prior 20 sessions, today excluded (as in ur_signal)
    bstop = float(np.nanmin(b.l[max(0, i - 4):i + 1])) * (1 - STOP_L1_BUF)
    p20_supply = (lambda e: p20 if (p20 is not None and p20 > e) else None)
    dual = dual_mode(b, i, (entry_p, stop_p) if risk else None, ((p20 + TICK, bstop) if p20 else None), p20_supply)
    supply = (p20_supply(entry_p) if risk else None)
    plan = exit_plan(b, i, entry_p if risk else None, stop_p, supply, ctx, pivot=p20)
    tw = ' | '.join(t['why'] for t in S['transitions'])
    invs = [_inv('stop_hit', 'stop hit' in tw or 'second stop-out' in tw), _inv('closed_under_sma50_during_shakeout_watch', 'closed under the 50-day' in tw),
            _inv('second_stop_out', 'second stop-out' in tw)]
    if state in TERMINAL:
        st = state; last = S['transitions'][-1]; why = f'{state.title()} on {last["date"]}: {last["why"]}.'
    elif state == 'SHAKEOUT_WATCH':
        ready = S.get('readyIdx') == i and S.get('stopIdx') is not None and i > S['stopIdx']
        st = 'TRIGGER_READY' if ready else 'WATCH'
        why = ('Stop-hunt re-entry: reclaim bar back above EMA21 with a dry-up day; entry at its close.' if ready else
               f'Stopped out {b.dates[S["stopIdx"]]}; watching up to {UR_SHAKEOUT_WINDOW} sessions for a reclaim back above EMA21 on dry-up volume (one re-entry allowed).')
        if ready: entry_p, stop_p = S['reEntry'], S['reStop']; trig = dict(type='SHAKEOUT_REENTRY', price=_f(entry_p), why='re-entry at the reclaim bar close'); stop = dict(price=_f(stop_p), why='under the 3-day low')
    elif state == 'TRIGGERED':
        st = 'WATCH'; why = f'Triggered: the reclaim bar of {b.dates[S["trigIdx"]]} was taken at {_f(S["entry"])}; stop {_f(S["stop"])}. Manage the exit plan; no fresh entry.'
    elif sig is not None:
        st = 'TRIGGER_READY'; why = (f'Model 3 reclaim: {sig["run"]}-session pullback to the {sig["refName"]} with a dry-up day, then an up-bar closing back above it (DCR {sig["dcr"]:.2f}); '
                                     f'{sig["roomR"]:.1f}R of room to the 20-day high. Entry at the close, stop under the 3-day low.')
    else:
        m = stalk[0]
        st = 'STALK' if m >= UR_MIN_RUN else 'WATCH'
        why = (f'Above a rising SMA50 and {m} session(s) into a pullback at the {"EMA21" if stalk[1] else "SMA50"}: waiting for a strong close back above it '
               f'(DCR >= {UR_RECLAIM_DCR:g}) after a dry-up day.')
    cand = dict(archetype='UR_PULLBACK', s=b.sym, status=st, state=state, dayCount=D, anchors=anchors, trigger=trig, stop=stop, R=_f(risk), riskPct=_f(risk / entry_p * 100) if risk else None,
                firstSupplyR=None, invalidations=invs, exitPlan=plan, why=why, px=_f(c), dualMode=dual, transitions=S['transitions'], firstSeen=S['firstSeen'], key=S['key'], untested=True,
                sigDate=S.get('sigDate'))
    if risk and supply is not None and supply > entry_p: cand['firstSupplyR'] = _f((supply - entry_p) / risk)
    cand['openSky'] = bool(risk and supply is None)
    try:
        cand['gateNotes'] = ur_gate_notes(b, i, ctx, sig, sigk, stalk)
    except Exception:  # noqa: BLE001  wording only: never lose the candidate over it
        cand['gateNotes'] = None
    return cand


# ---------------------------------------------------------------- STRETCH_SNAPBACK
def snap_signal(b: Bars, k: int):
    if k < 210: return None
    a = adr_abs(b, k)
    if a is None or a <= 0 or not _fin(b.ema21[k], b.c[k]): return None
    stretch = float((b.ema21[k] - b.c[k]) / a)
    s50, s50p, s200, s200p = b.sma50[k], b.sma50[k - UR_SMA_LAG], b.sma200[k], b.sma200[k - SNAP_SMA200_LAG]
    up50 = bool(_fin(s50, s50p) and b.c[k] > s50 and s50 > s50p)
    up200 = bool(_fin(s200, s200p) and b.c[k] > s200 and s200 > s200p)
    return dict(stretchAdr=stretch, hit=bool(stretch >= SNAP_STRETCH_ADR and (up50 or up200)), above=('SMA50' if up50 else None, 'SMA200' if up200 else None), adr=a,
                entry=float(b.c[k]), target=float(b.ema21[k]), stop=float(np.nanmin(b.l[k - SNAP_STOP_LOOK + 1:k + 1])) * (1 - SNAP_STOP_BUF))


def snap_replay(b: Bars, k0: int, i: int, S: dict, sig: dict) -> dict:
    S.update(entry=sig['entry'], stop=sig['stop'], target=sig['target'], sigIdx=k0, trigType='SNAPBACK_CLOSE')
    for k in range(k0 + 1, i + 1):
        if S['state'] in TERMINAL: break
        date = b.dates[k]
        if S['state'] == 'STALKING': move(S, date, 'TRIGGERED', f'capitulation close of {b.dates[k0]} taken at {S["entry"]:.2f}'); S['trigIdx'] = k0
        if _fin(b.l[k]) and b.l[k] <= S['stop']: move(S, date, 'INVALIDATED', 'stop hit'); break
        if _fin(b.h[k]) and b.h[k] >= S['target']: move(S, date, 'EXPIRED', 'target (EMA21 at signal) reached'); break
        if k - k0 >= SNAP_MAX_HOLD: move(S, date, 'EXPIRED', f'time stop after {SNAP_MAX_HOLD} sessions')
    return S


def snap_candidate(b: Bars, i: int, ctx: dict, regime_by_date: dict):
    sigk = sig = None
    for k in range(i, max(209, i - UR_SCAN_BACK) - 1, -1):
        s = snap_signal(b, k)
        if s and s['hit'] and regime_by_date.get(b.dates[k], 'UNKNOWN') != 'FLUSH': sigk, sig = k, s; break
    flush_today = regime_by_date.get(b.dates[i], 'UNKNOWN') == 'FLUSH'
    if sigk is None:
        s = snap_signal(b, i)
        if not (s and s['hit']): return None
        sigk, sig = i, s                    # stretched today but FLUSH blocks it (shown as WATCH below)
    S = new_track('STRETCH_SNAPBACK', b.sym, b.dates[sigk], b.dates[sigk])
    blocked = flush_today and sigk == i
    if not blocked: snap_replay(b, sigk, i, S, sig)
    D = i - sigk + 1; c = float(b.c[i])
    entry_p, stop_p, tgt = sig['entry'], sig['stop'], sig['target']
    risk = entry_p - stop_p if entry_p > stop_p else None
    rr = (tgt - entry_p) / risk if risk else None
    mode = dict(entry=_f(entry_p), stop=_f(stop_p), risk=_f(risk), firstSupplyPrice=_f(tgt), firstSupplyR=_f(rr), openSky=False)
    dual = dict(reclaimMode=mode, breakoutMode=dict(entry=None, stop=None, risk=None, firstSupplyPrice=None, firstSupplyR=None, openSky=None),
                verdict=f'Reclaim {("n/a" if rr is None else f"{rr:+.1f}R")} to the EMA21 target vs breakout n/a: a snap-back is a mean-reversion buy, there is no breakout mode')
    tgt_stop_ctx = exit_mode(ctx.get('breadth'))
    plan = dict(mode=tgt_stop_ctx[0], modeBasis=tgt_stop_ctx[1], breadthPct=_f(ctx.get('breadth'), 1), tested=False,
                rule='mean-reversion exit: all out at the EMA21 target (thirds are not applied to a snap-back)',
                tranches=[dict(n=1, size='all', at='EMA21 at the signal', level=_f(tgt), then='done')])
    state = S['state']
    invs = [_inv('stop_hit', state == 'INVALIDATED')]
    trig = dict(type='SNAPBACK_CLOSE', price=_f(entry_p), why=f'close {sig["stretchAdr"]:.1f} ADR under EMA21 while above a rising {"/".join(x for x in sig["above"] if x)}')
    stop = dict(price=_f(stop_p), why=f'{SNAP_STOP_BUF * 100:.1f}% under the {SNAP_STOP_LOOK}-session low')
    if blocked:
        st = 'WATCH'; state = 'STALKING'
        why = (f'Closed {sig["stretchAdr"]:.1f} ADR under EMA21 above a rising {"/".join(x for x in sig["above"] if x)}, but the market is in a FLUSH today: snap-backs are not allowed '
               'while the selling climax is on. Re-check once the flush day is over.')
    elif state in TERMINAL:
        st = state; last = S['transitions'][-1]; why = f'{state.title()} on {last["date"]}: {last["why"]}.'
    elif state == 'TRIGGERED':
        st = 'WATCH'; why = f'Triggered on {S["transitions"][-1]["date"]} at {_f(entry_p)}; target EMA21 {_f(tgt)}, stop {_f(stop_p)}; time stop after {SNAP_MAX_HOLD} sessions.'
    else:
        st = 'TRIGGER_READY'; why = (f'Capitulation close {sig["stretchAdr"]:.1f} ADR below EMA21 while above a rising {"/".join(x for x in sig["above"] if x)}; target the EMA21 ({_f(tgt)}), '
                                     f'{_f(rr, 1)}R away. Entry at the close, stop under the {SNAP_STOP_LOOK}-session low.')
    anchors = dict(signalDay=b.dates[sigk], stretchAdr=_f(sig['stretchAdr']), adr=_f(sig['adr']), ema21=_f(tgt), sma50=_f(b.sma50[i]), sma200=_f(b.sma200[i]),
                    medTurnoverCr=_f(median_turn_cr(b, i + 1), 1))   # m5: ADTV wired so sizing can check the floor
    return dict(archetype='STRETCH_SNAPBACK', s=b.sym, status=st, state=state, dayCount=D, anchors=anchors, trigger=trig, stop=stop, R=_f(risk), riskPct=_f(risk / entry_p * 100) if risk else None,
                firstSupplyR=_f(rr), invalidations=invs, exitPlan=plan, why=why, px=_f(c), dualMode=dual, transitions=S['transitions'], firstSeen=S['firstSeen'], key=S['key'], untested=True,
                openSky=False, blocked=(['regime is FLUSH: the snap-back is not allowed today'] if blocked else None))


# ---------------------------------------------------------------- IPO lifecycle
def ipo_windows(d: int) -> list:
    w = []
    if IPO_BLACKOUT[0] <= d <= IPO_BLACKOUT[1]: w.append('PRE_IPO_CLIFF_BLACKOUT')
    if any(lo <= d <= hi for lo, hi in IPO_ANCHOR): w.append('ANCHOR_UNLOCK_WATCH')
    if any(lo <= d <= hi for lo, hi in IPO_CLEAN): w.append('CLEAN')
    return w


def ipo_window(d: int) -> str:
    w = ipo_windows(d)
    if w: return w[0]
    if d < IPO_CLEAN[0][0]: return 'PRE_WINDOW'
    if d > IPO_BLACKOUT[1]: return 'PAST_LIFECYCLE'
    return 'BETWEEN_WINDOWS'


def lockin_state(d: int) -> dict:
    ev = [('anchor_30d', 30, IPO_ANCHOR[0]), ('anchor_90d', 90, IPO_ANCHOR[1]), ('pre_ipo_pe_vc_180d', 180, IPO_BLACKOUT)]
    out = []
    for name, day, (lo, hi) in ev:
        out.append(dict(name=name, day=day, watchFrom=lo, watchTo=hi, daysTo=day - d, state='passed' if d > hi else 'in_window' if d >= lo else 'upcoming'))
    nxt = next((e for e in out if e['state'] != 'passed'), None)
    return dict(daysSinceListing=d, events=out, next=nxt['name'] if nxt else None,
                basis='calendar days since listing; the feed has no allotment date and SEBI lock-in clocks run from allotment (about 2-3 days before listing)',
                provenance=LOCK_PROVENANCE)


def avwap_series(b: Bars, k0: int, i: int):
    """Exact anchored VWAP from bar k0: running sum(AVG_PRICE x qty) / sum(qty).  None when any session lacks AVG_PRICE or volume (fail closed)."""
    num = den = 0.0; out = {}
    for j in range(k0, i + 1):
        a, v = b.avg.get(b.dates[j]), b.v[j]
        if a is None or not _fin(a, v) or v <= 0: return None
        num += a * v; den += v; out[j] = num / den
    return out


def ipo_candidate(b: Bars, listed: str, i: int, ctx: dict, persisted: Optional[dict] = None):
    """The IPO lifecycle candidate at bar i, or None (before the first bar, or long past the lifecycle)."""
    asof = dt.date.fromisoformat(b.dates[i]); lst = dt.date.fromisoformat(listed)
    d = (asof - lst).days
    if d < 0: return None
    if d > IPO_BLACKOUT[1] + IPO_EXPIRED_VISIBLE_DAYS: return None
    k0 = next((j for j in range(b.n) if b.dates[j] >= listed and _fin(b.c[j])), None)
    if k0 is None or k0 > i: return None
    win, wins = ipo_window(d), ipo_windows(d)
    sess = i - k0
    av = avwap_series(b, k0, i)
    c = float(b.c[i]); ldh, ldl = float(b.h[k0]), float(b.l[k0])
    avp = av[i] if av else None
    above = None if avp is None else bool(c > avp)
    S = new_track('IPO', b.sym, listed, b.dates[k0])
    closes = b.c[k0:i + 1]
    broke_low = bool(np.nanmin(closes[1:]) < ldl) if len(closes) > 1 else False
    # absorption-reclaim signal: first bar inside day 31-35 meeting the rule, then a break of its high within IPO_FIRE_SESSIONS
    sig_k = fire_k = None
    if av:
        for j in range(max(k0 + IPO_ABSORB_LOOK + 1, k0 + 1), i + 1):
            dj = (dt.date.fromisoformat(b.dates[j]) - lst).days
            if not (IPO_ABSORB[0] <= dj <= IPO_ABSORB[1]): continue
            pl = float(np.nanmin(b.l[j - IPO_ABSORB_LOOK:j])); dj_dcr = dcr(b, j); rv = rvol(b, j)
            if b.l[j] < pl and b.c[j] > pl and b.c[j] > av[j] and dj_dcr is not None and dj_dcr >= IPO_ABSORB_DCR and rv is not None and rv >= IPO_ABSORB_RVOL:
                sig_k = j; break
        if sig_k is not None:
            for j in range(sig_k + 1, min(i, sig_k + IPO_FIRE_SESSIONS) + 1):
                if b.h[j] >= b.h[sig_k] + TICK: fire_k = j; break
    for j in range(k0 + 1, i + 1):          # transitions in date order
        if S['state'] in TERMINAL: break
        if not S['transitions'] and _fin(b.c[j]) and b.c[j] < ldl: move(S, b.dates[j], 'INVALIDATED', f'closed under the listing-day low ({ldl:.2f})'); break
        if sig_k is not None and fire_k == j and S['state'] == 'STALKING': move(S, b.dates[j], 'TRIGGERED', 'absorption-reclaim high broken'); S.update(entry=max(float(b.o[j]), float(b.h[sig_k] + TICK)), stop=float(b.l[sig_k]) * (1 - SPRING_STOP_BUF))
        if S['state'] == 'TRIGGERED' and _fin(b.l[j]) and b.l[j] <= S['stop'] and j >= fire_k: move(S, b.dates[j], 'INVALIDATED', 'stop hit'); break
    state = S['state']
    # trigger / stop for the headline
    hi20 = float(np.nanmax(b.h[max(k0, i - IPO_BREAKOUT_LOOK + 1):i + 1]))
    lo5 = float(np.nanmin(b.l[max(k0, i - IPO_STOP_LOOK + 1):i + 1])) * (1 - IPO_STOP_BUF)
    trig = stop = None; entry_p = stop_p = None
    armed_absorb = bool(sig_k == i)
    if armed_absorb:
        trig = dict(type='ABSORB_RECLAIM_BREAK', price=_f(b.h[i] + TICK), why='day 31-35 undercut of the prior 3-session low that closed back above it and above the listing-day AVWAP on dry-up-free volume: buy a break of today\'s high')
        stop = dict(price=_f(b.l[i] * (1 - SPRING_STOP_BUF)), why='0.2% under the absorption bar low'); entry_p, stop_p = float(b.h[i] + TICK), float(b.l[i]) * (1 - SPRING_STOP_BUF)
    elif avp is not None and not above:
        trig = dict(type='LISTING_AVWAP_RECLAIM', price=_f(avp + TICK), why=f'close back above the listing-day anchored VWAP ({_f(avp)})')
        stop = dict(price=_f(lo5), why=f'{IPO_STOP_BUF * 100:.2f}% under the {IPO_STOP_LOOK}-session low'); entry_p, stop_p = avp + TICK, lo5
    else:
        trig = dict(type='IPO_PIVOT_BREAK', price=_f(hi20 + TICK), why=f'break of the {IPO_BREAKOUT_LOOK}-session high while above the listing-day AVWAP')
        stop = dict(price=_f(lo5), why=f'{IPO_STOP_BUF * 100:.2f}% under the {IPO_STOP_LOOK}-session low'); entry_p, stop_p = hi20 + TICK, lo5
    if state == 'TRIGGERED': entry_p, stop_p = S['entry'], S['stop']
    risk = (entry_p - stop_p) if _fin(entry_p, stop_p) and entry_p > stop_p else None
    recl = (avp + TICK, min(lo5, avp * (1 - IPO_STOP_BUF))) if avp is not None else None
    dual = dual_mode(b, i, recl, (hi20 + TICK, lo5))
    supply = first_supply(b.h, i, entry_p) if risk else None
    plan = exit_plan(b, i, entry_p if risk else None, stop_p, supply, ctx, pivot=hi20)
    invs = [_inv('closed_under_listing_day_low', broke_low), _inv('absorption_trigger_stop_hit', any('stop hit' in t['why'] for t in S['transitions']))]
    if state == 'INVALIDATED' or (state == 'STALKING' and broke_low):
        st = 'INVALIDATED'; why = f'Closed under the listing-day low ({ldl:.2f}): the IPO base thesis is dead.'
    elif d > IPO_BLACKOUT[1]:
        st = 'EXPIRED'; state = 'EXPIRED'; why = f'Day {d}: past the 195-day blackout; the IPO lifecycle is over, judge it under normal base rules.'
    elif win == 'PRE_IPO_CLIFF_BLACKOUT':
        st = 'UNBUYABLE'; why = f'Day {d} is inside the d160-195 blackout before the 6-month pre-IPO investor lock-in ends: no new entries, do not hold into it. {LOCK_PROVENANCE}.'
    elif state == 'TRIGGERED':
        st = 'WATCH'; why = f'Absorption-reclaim triggered on {S["transitions"][-1]["date"]}: manage the exit plan, no fresh entry.'
    elif armed_absorb:
        st = 'TRIGGER_READY'; why = (f'Day {d}: the post-anchor absorption reclaim printed today (undercut, back above the prior 3-day low and the listing-day AVWAP {_f(avp)}, DCR {_f(dcr(b, i))}). '
                                     'Buy a break of today\'s high. Lock-in dates are unverified.')
    elif win == 'ANCHOR_UNLOCK_WATCH':
        st = 'WATCH'; why = f'Day {d}: anchor-unlock watch window; supply from the anchor lock-in expiry can hit here. {"Above" if above else "Below"} the listing-day AVWAP.'
    elif win == 'CLEAN' and above:
        st = 'STALK'; why = f'Day {d}: clean window and above the listing-day AVWAP ({_f(avp)}); waiting for a break of the {IPO_BREAKOUT_LOOK}-session high.'
    elif win == 'PRE_WINDOW':
        st = 'WATCH'; why = f'Day {d}: listing-weeks digestion; the clean window opens on day {IPO_CLEAN[0][0]}.'
    else:
        st = 'WATCH'; why = (f'Day {d} ({win.replace("_", " ").lower()}): ' + ('below the listing-day AVWAP' if above is False else 'AVWAP not computable') + '; wait for a reclaim.')
    anchors = dict(listed=listed, daysSinceListing=d, sessionsSinceListing=sess, window=win, windows=wins, listingDayHigh=_f(ldh), listingDayLow=_f(ldl), listingDayClose=_f(b.c[k0]),
                   listingAvwap=_f(avp), aboveListingAvwap=above, ema21=_f(b.ema21[i]))
    cand = dict(archetype='IPO', s=b.sym, status=st, state=state, dayCount=d, anchors=anchors, trigger=trig, stop=stop, R=_f(risk), riskPct=_f(risk / entry_p * 100) if risk else None,
                firstSupplyR=None, invalidations=invs, exitPlan=plan, why=why, px=_f(c), dualMode=dual, transitions=S['transitions'], firstSeen=S['firstSeen'], key=S['key'], untested=True,
                lockinState=lockin_state(d), window=win)
    if risk and supply is not None and supply > entry_p: cand['firstSupplyR'] = _f((supply - entry_p) / risk)
    cand['openSky'] = bool(risk and supply is None)
    return cand


# ---------------------------------------------------------------- state file
def load_state(path=STATE_PATH) -> dict:
    try:
        with open(path, encoding='utf-8') as fh: d = json.load(fh)
        if isinstance(d, dict) and isinstance(d.get('entries'), dict): return d
    except (OSError, ValueError):
        pass
    return dict(schema=SCHEMA, session=None, updated=None, entries={})


def merge_entry(old: Optional[dict], cand: dict, session: str) -> dict:
    """The state-file row after this run.  A terminal state already on file sticks (a data revision cannot resurrect a dead setup); transitions are the union."""
    trans = list((old or {}).get('transitions') or [])
    seen = {(t['to'], t['date']) for t in trans}
    for t in cand.get('transitions') or []:
        if (t['to'], t['date']) not in seen: trans.append(t); seen.add((t['to'], t['date']))
    trans.sort(key=lambda t: t['date'])
    state = cand['state']
    if old and old.get('state') in TERMINAL: state = old['state']
    ent = dict(archetype=cand['archetype'], s=cand['s'], anchor=(old or {}).get('anchor') or (cand.get('anchors') or {}).get('day1') or (cand.get('anchors') or {}).get('signalDay')
               or (cand.get('anchors') or {}).get('pullbackStart') or (cand.get('anchors') or {}).get('listed'),
               state=state, firstSeen=(old or {}).get('firstSeen') or cand.get('firstSeen') or session, lastSeen=session, dayCount=cand['dayCount'], status=cand['status'], transitions=trans)
    for k in ('day1', 'filing', 'kind', 'sigDate', 'listed'):
        if (old or {}).get(k) is not None: ent[k] = old[k]
    return ent


def save_state(state: dict, path=STATE_PATH):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8', newline='\n') as fh: json.dump(jsonable(state), fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def write_json(path, obj):
    write_json_atomic(path, jsonable(obj), newline='\n', ensure_ascii=False, separators=(',', ':'))


# ---------------------------------------------------------------- loading
WIDE_FIELDS = ('open', 'high', 'low', 'close', 'volume', 'turnover_lacs')


def load_frames(session=None, sessions: int = 700, refresh: bool = False):
    """Read-only tail of the bhav_store memmaps (open/high/low/close/volume/turnover_lacs).  refresh=True first appends missing bhav files via regime.load_frames."""
    import pandas as pd
    import bhav_store as BS
    import regime as RGM
    if refresh and session: RGM.load_frames(upto=session, sessions=2, refresh=True)
    meta = BS._read_meta()
    if not meta: raise RGM.RegimeInputError('bhav_store has no wide store')
    dates, syms = meta['dates'], meta['symbols']; n, m = len(dates), len(syms)
    i1 = n if session is None else bisect_right(dates, session)
    if i1 == 0 or (session is not None and dates[i1 - 1] != session): raise RGM.RegimeInputError(f'no bars for {session} (latest {dates[-1]})')
    i0 = max(0, i1 - sessions); out = {}
    for k in WIDE_FIELDS:
        mm = np.memmap(os.path.join(BS.WIDE_DIR, k + '.dat'), dtype='float64', mode='r', shape=(n, m))
        out[k] = pd.DataFrame(np.array(mm[i0:i1]), index=pd.Index(dates[i0:i1], name='date'), columns=pd.Index(syms, name='symbol')); del mm
    return out


class AvgSource:
    """Exact day VWAP (AVG_PRICE) from the raw bhavcopy via bhav_store.rows, one dict per session, cached for the run."""
    def __init__(self):
        import bhav_store as BS
        self.BS = BS; self.map = dict(BS.sessions()); self.cache = {}

    def day(self, date):
        if date not in self.cache:
            path = self.map.get(date); d = {}
            if path:
                for x in self.BS.rows(path):
                    if x['ser'] not in ('EQ', 'BE') or x['avg'] is None or (x['sym'] in d and x['ser'] != 'EQ'): continue
                    d[x['sym']] = x['avg']
            self.cache[date] = d
        return self.cache[date]

    def fill(self, b: Bars, lo: int, hi: int):
        for j in range(max(0, lo), min(hi, b.n - 1) + 1):
            a = self.day(b.dates[j]).get(b.sym)
            if a is not None: b.avg[b.dates[j]] = a


def make_bars(fr: dict, sym: str, lo: int = 0) -> Optional[Bars]:
    if sym not in fr['close'].columns: return None
    ix = fr['close'].index[lo:]
    g = lambda k: fr[k][sym].to_numpy(dtype='float64')[lo:]
    return Bars(sym, ix, g('open'), g('high'), g('low'), g('close'), g('volume'), g('turnover_lacs'))


def load_results(path=RESULTS_PATH, asof=None) -> dict:
    """{symbol: latest filed results row (filing_day <= asof, not an upcoming projection)}."""
    best = {}
    if not os.path.exists(path): return best
    with open(path, encoding='utf-8') as fh:
        for ln in fh:
            try: x = json.loads(ln)
            except ValueError: continue
            s, fd = x.get('symbol'), x.get('filing_day')
            if not s or not fd or x.get('isUpcoming') or (asof and fd > asof): continue
            k = (fd, x.get('event_ts') or 0)
            if s not in best or k > best[s][0]: best[s] = (k, x)
    return {s: v[1] for s, v in best.items()}


def _read_json(path):
    try:
        with open(path, encoding='utf-8') as fh: return json.load(fh)
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------- the build
def _regime_by_date(frames, session):
    import regime as RGM
    out = {}
    try:
        p = RGM.panel(frames, upto=session)
        if len(p.dates) >= RGM.MIN_ROWS:
            for r in RGM.series_from_panel(p, since=p.dates[max(0, len(p.dates) - 40)]): out[r['date']] = r['state']
    except RGM.RegimeInputError:
        pass
    return out


FEATURES_PATH = os.path.join(WEB, 'public', 'data', 'features.json')
THEME_PATH = os.path.join(WEB, 'public', 'data', 'theme_tells.json')
CONFLUENCE_BOOST_MIN = 3     # PROVISIONAL - untested: >= 3 support floors under the pullback low add a small rank boost (never a gate)
CONFLUENCE_LOOK = 400        # sessions handed to jlaw_edges.confluence (it needs ~250 for the 50-day, the weekly average and the swing pivots)


def _market(fr, dates):
    """jlaw_edges.Market over the last CONFLUENCE_LOOK sessions of the wide frames (close / high / low / turnover); None when a frame is missing."""
    import jlaw_edges as JL
    try:
        C = fr['close']; n = min(len(dates), CONFLUENCE_LOOK)
        g = lambda k: fr[k].reindex(index=C.index, columns=C.columns).to_numpy(dtype='float64')[-n:]
        return JL.Market(dates[-n:], [str(s) for s in C.columns], C.to_numpy(dtype='float64')[-n:], g('high'), g('low'), g('turnover_lacs') if 'turnover_lacs' in fr else None)
    except Exception:  # noqa: BLE001  display only
        return None


def _boost_rank(c: dict) -> tuple:
    """(theme penalty, -boost) sort keys after (archetype, status): ROLLING_OVER theme last (FADE_PRONE only for a breakout archetype), SILENT_SURGE / PRE_ROTATION theme and a
    >= 3 support stack first. All PROVISIONAL / UNTESTED, small, and never a gate."""
    import snipes as SN
    boost = int(c.get('themeStatus') in SN.BOOST_THEMES) + int((c.get('confluence') or {}).get('count') is not None and c['confluence']['count'] >= CONFLUENCE_BOOST_MIN)
    return int(SN.theme_penalised(c.get('themeStatus'), c.get('archetype'))), -boost


def _apply_theme_exit(c: dict):
    """Display only: when the stock's theme says FAST (ROLLING_OVER / FADE_PRONE) or LET_RUN (TRENDING + breadth thrust), the exit plan carries that style
    (exitPlan.themeMode, exitWhy, rule; FAST also pulls T1 to +1R and adds the day-3 time stop). exitPlan.mode stays the market mode (CHOPPY / EXPANDING)."""
    import snipes as SN
    ep, style = c.get('exitPlan'), c.get('themeExit')
    if not ep or not style or c['status'] in TERMINAL_STATUS: return
    ep['themeMode'] = style; ep['exitWhy'] = c.get('themeExitWhy'); ep['baseRule'] = ep.get('rule')
    if style == 'FAST':
        ep['rule'] = SN.FAST_RULE
        ts = ep.get('tranches') or []
        if ts and ts[0].get('at', '').startswith('+2R') and c.get('R') is not None and ts[0].get('level') is not None:
            ts[0]['level'] = _f(ts[0]['level'] - c['R']); ts[0]['at'] = '+1R'      # the expanding-market T1 is entry + 2R; FAST pulls it to entry + 1R
        ep['timeStop'] = dict(day=3, rule='exit at the day-3 close if it is below +0.5R', tested=False)
    else:
        ep['rule'] = f"{ep.get('rule') or ''}; {SN.LET_RUN_RULE}".lstrip('; ')


TERMINAL_STATUS = ('INVALIDATED', 'EXPIRED')


def add_edge_fields(cands: list, *, session: str, market, rsq_doc, theme_doc):
    """W3b display fields on every candidate: confluence {count, present, text}, rsQuality {class, rsFp} (null + reason when the file is for another session),
    the theme handshake (themeStatus / themeAsOf / themeLabel / themeExit / themeExitWhy, the "bought quietly" chip) and the theme exit style on exitPlan.
    Nothing here changes a status, a trigger, a stop or an invalidation."""
    import snipes as SN
    idx = SN.theme_index(theme_doc)
    t = None if market is None else len(market.dates) - 1
    for c in cands:
        s = c['s']
        c.update(SN.theme_handshake(s, None, session, theme_doc, idx))
        c['chips'] = [SN.QUIET_CHIP] if c['themeStatus'] in SN.BOOST_THEMES else []
        c['rsQuality'], c['rsQualityReason'] = SN.rs_quality_field(rsq_doc, s, session)
        c['confluence'] = SN.confluence_field(market, s, t) if (market is not None and market.index(s) is not None) else dict(count=None, present=[], text='support stack not computed: no price panel for this symbol')
        _apply_theme_exit(c)


def build(session: Optional[str] = None, out: Optional[str] = None, *, state_path: Optional[str] = None, write: bool = True, frames=None, results=None, ipo=None, rsq=None,
          fno=None, regime=None, avg_source=None, refresh: bool = False, regime_by_date=None, now: Optional[str] = None, themes=None, features=None) -> dict:
    """Compute archetypes.json for `session` (latest when None) and, when `write`, write it plus the state file.  Everything injectable for tests.
    A session older than the one in the state file is computed read-only (the state file is never rewound).
    `themes` = theme_tells.json document, `features` = features.json document (None reads the files; both are display inputs only)."""
    import regime as RGM
    out = out or OUT_PATH; state_path = state_path or STATE_PATH
    fr = frames if frames is not None else load_frames(session, refresh=refresh)
    dates = [str(x)[:10] for x in fr['close'].index]
    if session is None: session = dates[-1]
    if session not in dates: raise RGM.RegimeInputError(f'no bars for {session}')
    n = dates.index(session) + 1
    fr = {k: v.iloc[:n] for k, v in fr.items()}; dates = dates[:n]; i = n - 1
    regime = regime if regime is not None else RGM.compute_regime({k: fr[k] for k in ('close', 'high', 'low', 'turnover_lacs')}, upto=session)
    rctx = (regime or {}).get('context') or {}
    breadth = rctx.get('breadthAbove50Pct')
    rsq_doc = rsq if rsq is not None else _read_json(RSQ_PATH)
    stocks = (rsq_doc or {}).get('stocks') or {}
    feat_doc = features if features is not None else _read_json(FEATURES_PATH)
    feat_ok = isinstance(feat_doc, dict) and str(feat_doc.get('session') or '')[:10] == session
    ctx = dict(session=session, regime=regime, breadth=breadth, fno=fno if fno is not None else _load_fno(), rsq=stocks,
               stretch_high=float(((rsq_doc or {}).get('meta') or {}).get('constants', {}).get('stretchHighPct', STRETCH_HIGH_PCT)),
               features=(feat_doc.get('stocks') or {}) if feat_ok else None,
               featuresNote=None if feat_ok else (f"features.json is for {str((feat_doc or {}).get('session') or '')[:10] or 'an unknown session'}, not {session}" if feat_doc else 'features.json missing or unreadable'))
    rs, rs_basis = router_state(session)
    ctx.update(router_state=rs, router_basis=rs_basis)
    mode, basis = exit_mode(breadth)
    avg = avg_source if avg_source is not None else (AvgSource() if frames is None else None)
    state = load_state(state_path)
    old_entries = state.get('entries') or {}
    cands, skipped = [], {}

    def skip(reason): skipped[reason] = skipped.get(reason, 0) + 1

    # ---- EP / dEP / EP_SPRING from the results feed (+ persisted open events whose feed row has gone)
    res = results if results is not None else load_results(asof=session)
    events = {}
    for s, row in res.items():
        k1 = event_anchor(dates, row.get('filing_day'), row.get('timing'))
        if k1 is None: skip('event_day1_not_yet' if row.get('timing') in ('After', 'Holiday') and (row.get('filing_day') or '') >= dates[-1] else 'event_no_anchor'); continue
        if k1 > i: skip('event_in_future'); continue
        if i - k1 + 1 > EVENT_VISIBLE_DAYS + SPRING_WINDOW: continue
        events[s] = (k1, dict(day=row.get('filing_day'), timing=row.get('timing')))
    for key, ent in old_entries.items():
        if ent.get('archetype') in ('EP', 'dEP', 'EP_SPRING') and ent.get('state') not in TERMINAL and ent.get('day1') and ent['s'] not in events:
            k1 = dates.index(ent['day1']) if ent['day1'] in dates else None
            if k1 is not None and i - k1 + 1 <= EVENT_VISIBLE_DAYS + SPRING_WINDOW: events[ent['s']] = (k1, ent.get('filing'))
    for s, (k1, filing) in sorted(events.items()):
        b = make_bars(fr, s, max(0, k1 - 80))
        if b is None: skip('event_no_bars'); continue
        d1 = b.i(dates[k1]); ii = b.n - 1
        if not (_fin(b.c[ii]) and b.dates[ii] == session): skip('event_no_bar_on_session'); continue
        if avg is not None: avg.fill(b, d1, d1)
        if scale_break(b, d1 - BREAK_LOOK, ii): skip('event_corporate_action_break'); continue
        A, why = day1_anchors(b, d1)
        if A is None: skip('event_' + why); continue
        kind, why = classify_day1(A)
        key0 = ('EP_SPRING' if kind == 'SPRING' else 'EV') + f'|{s}|{A["date"]}'
        if kind is None: skip('event_' + why); continue
        S = replay_event(b, d1, ii, A, kind, ctx)
        S['key'] = key0
        cd = build_event_candidate(b, d1, ii, A, kind, S, ctx, filing)
        if cd is None: continue
        if _stale_terminal(cd, dates, i): skip('hidden_terminal_older_than_5_sessions'); continue
        cd['day1'] = A['date']; cd['kind'] = kind; cd['filing'] = filing
        cands.append(cd)

    # ---- universe engines: UR_PULLBACK + STRETCH_SNAPBACK on the liquid universe
    rbd = regime_by_date if regime_by_date is not None else _regime_by_date({k: fr[k] for k in ('close', 'high', 'low', 'turnover_lacs')}, session)
    if rbd == {} and regime and regime.get('state') in ('FLUSH', 'STRIKE', 'RECOVERY', 'NORMAL'): rbd = {session: regime['state']}
    try:
        p = RGM.panel({k: fr[k] for k in ('close', 'high', 'low', 'turnover_lacs')}, upto=session)
        liq = RGM.liquid_row(p, len(p.dates) - 1); liquid = [str(x) for x in p.syms[liq]]
    except RGM.RegimeInputError:
        liquid = []
    for s in liquid:
        b = make_bars(fr, s, max(0, i - 330))
        if b is None or not _fin(b.c[b.n - 1]) or b.dates[b.n - 1] != session: continue
        ii = b.n - 1
        if scale_break(b, ii - 260, ii): skip('universe_corporate_action_break'); continue
        cu = ur_candidates(b, ii, ctx, next((e for e in old_entries.values() if e.get('s') == s and e.get('archetype') == 'UR_PULLBACK' and e.get('state') not in TERMINAL), None))
        if cu and _stale_terminal(cu, dates, i): skip('hidden_terminal_older_than_5_sessions'); cu = None
        if cu: cands.append(cu)
        cs = snap_candidate(b, ii, ctx, rbd)
        if cs and _stale_terminal(cs, dates, i): skip('hidden_terminal_older_than_5_sessions'); cs = None
        if cs: cands.append(cs)

    # ---- IPO lifecycle
    ipo_doc = ipo if ipo is not None else _read_json(IPO_PATH)
    for it in (ipo_doc or {}).get('items') or []:
        if it.get('kind') != 'ipo' or it.get('sme') or not it.get('listed') or not it.get('s'): skip('ipo_not_mainboard_ipo'); continue
        try: dd = (dt.date.fromisoformat(session) - dt.date.fromisoformat(it['listed'])).days
        except ValueError: skip('ipo_bad_date'); continue
        if dd < 0 or dd > IPO_BLACKOUT[1] + IPO_EXPIRED_VISIBLE_DAYS: continue
        b = make_bars(fr, it['s'], 0)
        if b is None or not _fin(b.c[b.n - 1]) or b.dates[b.n - 1] != session: skip('ipo_no_bar_on_session'); continue
        lo = next((j for j in range(b.n) if b.dates[j] >= it['listed']), None)
        if lo is None: continue
        b = make_bars(fr, it['s'], max(0, lo - 30))
        k0 = next(j for j in range(b.n) if b.dates[j] >= it['listed'])
        if avg is not None: avg.fill(b, k0, b.n - 1)
        c = ipo_candidate(b, it['listed'], b.n - 1, ctx)
        if c and _stale_terminal(c, dates, i): skip('hidden_terminal_older_than_5_sessions'); c = None
        if c: cands.append(c)

    # ---- persistence, counts, output
    prio = {s: n_ for n_, s in enumerate(('TRIGGER_READY', 'STALK', 'WATCH', 'UNBUYABLE', 'INVALIDATED', 'EXPIRED'))}
    ar_ix = {a: n_ for n_, a in enumerate(ARCHETYPES)}
    theme_doc = themes if themes is not None else _read_json(THEME_PATH)
    add_edge_fields(cands, session=session, market=_market(fr, dates), rsq_doc=rsq_doc, theme_doc=theme_doc)
    cands.sort(key=lambda c: (ar_ix[c['archetype']], prio[c['status']], *_boost_rank(c), c['s']))
    counts = {a: {st: 0 for st in STATUSES} for a in ARCHETYPES}
    for c in cands: close_out(c); counts[c['archetype']][c['status']] += 1
    prior_session = state.get('session')
    persist = write and (prior_session is None or session >= prior_session)
    if persist:
        ent = dict(old_entries)
        for c in cands:
            e = merge_entry(old_entries.get(c['key']), c, session)
            for k_ in ('day1', 'filing', 'kind', 'sigDate'):
                if c.get(k_) is not None: e[k_] = c[k_]
            if c['archetype'] == 'IPO': e['listed'] = c['anchors']['listed']
            ent[c['key']] = e
        cutoff = (dt.date.fromisoformat(session) - dt.timedelta(days=45)).isoformat()
        ent = {k: v for k, v in ent.items() if v.get('lastSeen', session) >= cutoff}
        state = dict(schema=SCHEMA, session=session, updated=now or dt.datetime.now().astimezone().isoformat(timespec='seconds'), entries=ent)
        save_state(state, state_path)
    for c in cands:
        c.pop('key', None); c.pop('sigDate', None); c.pop('kind', None); c.pop('day1', None); c.pop('filing', None)
    reg_out = dict(state=(regime or {}).get('state'), daysSinceFlush=(regime or {}).get('daysSinceFlush'), label=(regime or {}).get('label'), asof=(regime or {}).get('asof'),
                   breadthAbove50Pct=breadth, breadthSlope10d=rctx.get('breadthSlope10d'), idxVs50dma=rctx.get('idxVs50dma'), exitMode=mode, exitModeBasis=basis)
    doc = dict(schema=SCHEMA, session=session, generated=now or dt.datetime.now().astimezone().isoformat(timespec='seconds'), status=STATUS_NOTE, regime=reg_out, counts=counts, defs=DEFS,
               skipped=dict(sorted(skipped.items())), statePersisted=bool(persist), candidates=cands)
    if write: write_json(out, doc)
    return jsonable(doc)


def close_out(c: dict) -> dict:
    """An INVALIDATED / EXPIRED candidate has nothing to act on: trigger, stop, R and the rulers are blanked (the anchors, invalidations and why stay)."""
    if c['status'] not in ('INVALIDATED', 'EXPIRED'): return c
    c['trigger'] = dict(type=None, price=None, why=f'closed: {c["status"].lower()}')
    c['stop'] = dict(price=None, why='closed')
    c.update(R=None, riskPct=None, firstSupplyR=None, openSky=None, triggers=None)
    none_mode = dict(entry=None, stop=None, risk=None, firstSupplyPrice=None, firstSupplyR=None, openSky=None)
    c['dualMode'] = dict(reclaimMode=dict(none_mode), breakoutMode=dict(none_mode), verdict=f'n/a: the setup is {c["status"].lower()}')
    ep = c.get('exitPlan') or {}
    for t in ep.get('tranches') or []: t['level'] = None
    return c


def _stale_terminal(c: dict, dates: list, i: int) -> bool:
    """True when the candidate is INVALIDATED / EXPIRED and its last transition is more than TERMINAL_VISIBLE_SESSIONS sessions before bar i."""
    if c['state'] not in TERMINAL or not c.get('transitions'): return False
    last = c['transitions'][-1]['date']
    return last in dates and i - dates.index(last) > TERMINAL_VISIBLE_SESSIONS


def _load_fno():
    xs = _read_json(FNO_PATH)
    return {str(s).strip().upper() for s in xs} if isinstance(xs, list) and xs else None


# ---------------------------------------------------------------- CLI
def diag(session, syms):
    """Day-1 / day-count diagnosis for named symbols whether or not they pass the gates."""
    import bhav_store as BS
    fr = load_frames(session)
    dates = [str(x)[:10] for x in fr['close'].index]; session = session or dates[-1]; i = dates.index(session)
    res = load_results(asof=session); avg = AvgSource(); rows = []
    for s in syms:
        row = res.get(s)
        if not row: rows.append(dict(s=s, error='no results row')); continue
        k1 = event_anchor(dates, row['filing_day'], row['timing'])
        r = dict(s=s, filing=row['filing_day'], timing=row['timing'], day1=None if k1 is None else dates[k1], dayCount=None if k1 is None else i - k1 + 1)
        if k1 is not None:
            b = make_bars(fr, s, max(0, k1 - 80))
            if b is not None:
                d1 = b.i(dates[k1]); avg.fill(b, d1, d1); A, why = day1_anchors(b, d1)
                if A: kind, why2 = classify_day1(A); r.update(kind=kind, gate=why2, gapPct=_f(A['gapPct']), dcr1=_f(A['dcr1']), rvol1=_f(A['rvol1']), vwap1=_f(A['vwap1']), preRun10d=_f(A['preRun10d']), medTurnCr=_f(A['medTurnCr'], 1))
                else: r['anchors'] = why
        rows.append(r)
    return rows


def export_exit_versions(path=None):
    """Publish the existing version definitions without changing their rules."""
    from atomic_io import write_text_atomic
    target = path or os.path.join(os.path.dirname(__file__), '..', 'public', 'data', 'exit_versions.json')
    write_text_atomic(target, json.dumps(EXIT_VERSIONS, ensure_ascii=False, indent=2) + '\n')
    return target


def main(argv=None):
    ap = argparse.ArgumentParser(description='SatMaps archetype engines (UNTESTED; nothing here may ACT).')
    ap.add_argument('--session'); ap.add_argument('--out'); ap.add_argument('--state'); ap.add_argument('--no-write', action='store_true')
    ap.add_argument('--refresh', action='store_true', help='append missing bhavcopy sessions to the wide store first'); ap.add_argument('--diag', nargs='+')
    ap.add_argument('--export-exit-versions', action='store_true')
    a = ap.parse_args(argv)
    if a.export_exit_versions:
        print(export_exit_versions(a.out))
        return 0
    if a.diag:
        for r in diag(a.session, a.diag): print(json.dumps(r, ensure_ascii=False))
        return 0
    doc = build(a.session, a.out, state_path=a.state, write=not a.no_write, refresh=a.refresh)
    print(json.dumps(dict(session=doc['session'], regime=doc['regime']['state'], exitMode=doc['regime']['exitMode'], counts={k: {s: n for s, n in v.items() if n} for k, v in doc['counts'].items()},
                          skipped=doc['skipped'], candidates=len(doc['candidates'])), ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())

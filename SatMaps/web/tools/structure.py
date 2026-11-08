"""Structure + microstructure detectors (build-graph node EGE_W3): classic bases, SMC events, micro-burst tells, per stock, as-of t.

  web/public/data/structure.json   {schema, session, generated, status, universe, defs, counts, fireRates, tooLoose, stocks: {SYM: {fired: {name: {...}}, flow: {...}}}}

Every detector is a pure function `*_at(H, t)` over an `SHist` (features.Hist plus the bhavcopy participation fields and the feed series). It reads bars
<= t only: appending future bars never changes the answer at t (test_structure.py checks that over random cuts). Pivots are used only once confirmed
(a pivot at bar p is knowable from p+k). Every detector is UNTESTED: nothing here is an edge claim, no cut-off was tuned, no backtest was run.

CONVENTIONS
  * Return None = cannot be evaluated (missing bars / inputs / a close that is an auction price). {'fired': False, ...} = evaluated, did not fire.
  * Prices are read on the corporate-action-adjusted chain (H.a): adjusted = raw x (a/c) per bar, so a split never fakes a gap. Key levels in the
    output are converted back to today's rupees.
  * Every output is in the stock's OWN normal (D1): distances in ADR units (ADR20 in rupees at that bar), volume / delivery / ticket reads as z against
    the stock's own prior 60 sessions (footprint.zscore, today excluded). No universe percentile is hidden inside a detector.
  * AUCTION CLOSE (RB_AUCTION_FIX, auction.py): for an F&O stock on or after 2026-08-03 the close is an auction price. Every close-vs-VWAP read (T1, T1b,
    T3, KYLE_INVERSE) is None on such a bar - never 0 - and T2 omits its Close > AVG_PRICE leg and says so (`vwapLegChecked: False`).
  * REUSED, NOT COPIED: features.Hist / compression / pullback_vdu / effort_result / connors_rsi2; footprint.footprint_at (dvz, tz, DCR, LS, auction);
    jlaw_edges._pivot_highs / _pivot_lows / weekly_bars; build_setups.swing_highs is the same "k bars either side" rule the pivot helper implements.

PE_FOOTPRINT (2026-11-01): family 'micro' (footprint.py: hv1 / hve / hvipo, volstep50, accdist with the 20-session delta, vdu_red, absorb with the
  auction_close key and the small-cap bulk / block check, spike_day / spike_confirm, inside-week Friday) and family 'classic' (stage.py: stage_stage2,
  stage_base, stage_ma50_touch, stage_beach_ball, stage_rs_high). Keys are documented in the footprint.py and stage.py module docstrings. Extra output:
  peDelta20 (per stock) and industryDelta20 (per industry, from tax 'ind'). Inputs: NIFTY 500 from feeds/index_history.jsonl, raw volume from the
  bhav store (volume.dat), listing dates from the IPO tracker CSV, shares from weights.shares().

Run (from SatMaps):  <python> web/tools/structure.py [--session YYYY-MM-DD] [--out PATH] [--no-write]
"""
from __future__ import annotations

import argparse
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import special_sessions as SS  # folder on sys.path first (nightly)
import datetime as dt
import json
import math
import os
import statistics
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
WEB = os.path.dirname(HERE)
SAT = os.path.dirname(WEB)
OUT = os.path.join(WEB, 'public', 'data', 'structure.json')
import builtins
if not hasattr(builtins, 'DATA'):
    builtins.DATA = os.path.join(WEB, 'public', 'data')

import features as FT  # noqa: E402
import footprint as F  # noqa: E402
import jlaw_edges as JE  # noqa: E402
import stage as ST  # noqa: E402
from features import Hist  # noqa: E402

SCHEMA = 1
NAN = float('nan')

# ---------------------------------------------------------------- PROVISIONAL constants - untested (plan s.C, QS s.6.6-6.9)
FLAG_POLE_ADR = 3.0          # pole >= 3 ADR ...
FLAG_POLE_MAX = 8            # ... in at most 8 sessions
FLAG_POLE_MIN = 2
FLAG_POLE_DVZ = 1.0          # mean delivery z over the pole >= 1
FLAG_LEN = (3, 12)           # flag sessions
FLAG_DEPTH = 0.5             # flag depth <= 0.5 x pole
FLAG_VOL = 0.7               # flag mean volume <= 0.7 x pole mean volume
FLAG_TOP_TOL_ADR = 0.1       # the flag may not print above the pole top by more than this
PEN_LEN = (5, 12)            # pennant sessions (slopes need a few bars)
PEN_SHRINK = 0.40            # span shrinks >= 40 %
CUP_LEN = (30, 150)          # cup sessions (peak to right rim)
CUP_DEPTH = (0.12, 0.35)     # cup depth as a fraction of the peak
HANDLE_LEN = (5, 15)         # handle sessions
CUP_RIM = 0.80               # right rim recovers >= 80 % of the cup depth
CUP_VDU = 0.65               # handle red-day volume / 50d median (features.VDU_OK)
INSIDE_NR = 7                # inside cluster needs an NR7 today
EMA50_SLOPE_ADR = 0.08       # (EMA50[t]-EMA50[t-10]) / (10 ADR) >= this = determination zone (QS 6.6.2)
EMA50_FLAT_ADR = 0.05        # |slope| below this = flat-EMA chop zone
EMA50_MAX_CROSS = 1          # crosses of close over EMA50 in 20 sessions <= 1 (>= 2 = chop)
PB_NEAR_ADR = 0.5            # ma50 pullback: close within 0.5 ADR of the EMA50 ...
PB_DRAWDOWN_ADR = 3.0        # ... from a 20-day high at least 3 ADR higher
PB_RS63 = 70.0               # RS63 percentile floor (only checked when the caller supplies it)
PB_DCR = 0.60                # reclaim candle DCR
TWT_PCT = 1.5                # three weekly closes within 1.5 %
GAP_ADR = 0.5                # gap-and-go: open >= prior high + 0.5 ADR
GAP_DCR = 0.70
GAP_VOLZ = 2.0
BO_LEVEL_N = 20             # breakout = close above the prior 20-session high
BO_IMPULSE_ADR = 3.0         # prior impulse >= 3 ADR within 63 sessions (the lab twin of "30 %")
BO_IMPULSE_N = 63
BO_DCR = 0.70
BO_VOLZ = 1.5                # lab default (dial 1.0 / 1.5 / 2.0)
BO_CONFIRM = (1, 3)          # confirmation bar 1..3 sessions after Bar 0
BO_HAMMER_DCR = 0.65
BO_HAMMER_WICK = 2.0         # lower wick >= 2 x body (lab default)
BO_STOP_CAP_ADR = 1.5        # ADR-scaled stop: confirmation low - 0.1 ADR, capped at 1.5 ADR
BO_STOP_PCT = 4.5            # the practitioner's fixed 4.5 % stop (head-to-head twin)
BOS_K = 3                    # pivot confirmation: k bars either side
OB_IMPULSE_ADR = 2.0         # order block: impulse >= 2 ADR in <= 3 bars that printed BOS
OB_IMPULSE_BARS = 3
OB_LOOK = 60
OB_MAX_RUN = 3               # the first return may span at most this many sessions
OB_DEPLETED = 3              # touched >= 3 times = DEPLETED_SUPPORT
OB_TOUCH_MIN_GAP = 1         # distinct visits separated by non-touch bars (z97PnFIPoFg First-Touch Law)


def count_zone_touches(inside_flags: list[bool], min_gap: int = OB_TOUCH_MIN_GAP) -> int:
    """Count distinct visits to a zone (z97PnFIPoFg First-Touch Law).
    A visit is a run of touch bars; distinct visits are separated by >= min_gap non-touch bars."""
    visits = 0
    in_visit = False
    gap = min_gap  # initial gap >= min_gap ensures the first touch is counted as visit 1
    for inside in inside_flags:
        if inside:
            if not in_visit:
                if gap >= min_gap:
                    visits += 1
                in_visit = True
                gap = 0
        else:
            in_visit = False
            gap += 1
    return visits
FVG_ADR = 0.3
FVG_LOOK = 40
BR_STEP1_DVZ = 1.0           # break-and-retest: displacement bar dvz >= 1
BR_BODY_FRAC = 0.75
BR_WINDOW = (2, 8)           # retest 2..8 sessions after the break
BR_NEAR_ADR = 0.40
BR_VDU = 0.65
BR_DCR = 0.60
CEIL_EXT_ADR = 3.5           # extension veto: close - EMA50 > 3.5 ADR
CEIL_RSI2 = 10.0             # washout context for the ceiling
CEIL_CONSEC = 3
CEIL_MAX_ADR = 8.0
CEIL_UNTAPPED = 5            # no high at or above the EMA50 in the last 5 sessions = 'untapped'
VP_N = 60                    # volume profile sessions
VP_BIN_ADR = 0.25
VP_AREA = 0.70
VP_INSIDE_DAYS = 10          # acceptance above VAH after >= 10 of the prior 15 closes inside the value area
VP_INSIDE_WIN = 15
T1_LS_ADR, T1_DVZ, T1_DCR = 1.0, 1.0, 0.70
T1B_NAV_ADR, T1B_SWEEP_ADR = 0.35, 0.15
T2_DVZ, T2_TZ = 1.5, 1.2
T3_COIL3, T3_TZ, T3_DVZ, T3_RET_ADR = 1.1, 1.5, 1.5, 0.5
KY_DVZ, KY_TZ, KY_RANGE_ADR = 1.5, 1.2, 0.45
T4_DCR = 0.60
T4_CLASSES = ('MF', 'INSURANCE', 'FPI')
T5_RET_ADR = 1.0
T5_OI_Z = 1.5
T5_BASIS_PCT = 0.15
T5_DVZ = 1.0
T5_DVZ_DAYS = 5
LOOSE_RATE = 0.20            # a detector firing on more than this share of the universe is flagged too loose
Z_WIN = 60

# ---------------------------------------------------------------- v1 / v2 parameter sets (recalibration 2026-11-01)
# v1 = the provisional values exactly as first coded. v2 = DEFAULT_VERSION. Every v2 number that differs from v1 is marked `# v2:` and was chosen to move
# the fire rate into the 0.1-0.5 % band of liquid stock-days over 120 sessions (never above 2 %); see design/DETECTOR_FIRE_RATES_2026-11-01.md,
# section "v2 recalibration". Still UNTESTED: not a validated edge.
DEFAULT_VERSION = 'v2'
CUP_PARAMS = {
    'v1': dict(len=CUP_LEN, depth=CUP_DEPTH, handle=HANDLE_LEN, handle_upper=2.0 / 3.0, vdu=CUP_VDU,
               filters=('u_shape', 'rim80', 'handle_high')),
    # v2: the U-shape, right-rim-80 % and handle-high-under-peak reads are not in plan s.C; they are output flags only (DETECTOR_FIRE_RATES
    # 'v2 recalibration', funnel: U-shape dropped 5,015 and rim-80 dropped 4,255 of the stock-days that reached them; target band 0.1-0.5 %).
    # v2: VDU 0.65 -> 1.00 (sweep: 0.0272 % -> 0.108 %, DETECTOR_FIRE_RATES 'v2 recalibration'; target band 0.1-0.5 % of liquid stock-days, never above 2 %).
    # Upper-third handle and the cup length / depth / handle-length spec gates are unchanged.
    'v2': dict(len=CUP_LEN, depth=CUP_DEPTH, handle=HANDLE_LEN, handle_upper=2.0 / 3.0, vdu=1.00, filters=()),
}
MA50_PARAMS = {
    'v1': dict(near_adr=PB_NEAR_ADR, dd_adr=PB_DRAWDOWN_ADR, vdu=0.65, dcr=PB_DCR, rs63=PB_RS63),
    # v2: close-to-EMA50 cap 0.5 -> 2.0 ADR (the 0.5 gate alone dropped 30,645 of 31,065 trend stock-days); pullback VDU 0.65 -> 0.90; reclaim DCR 0.60 -> 0.40
    # (sweep: 0.0006 % -> 0.106 %, DETECTOR_FIRE_RATES 'v2 recalibration'; target band 0.1-0.5 % of liquid stock-days, never above 2 %).
    'v2': dict(near_adr=2.0, dd_adr=PB_DRAWDOWN_ADR, vdu=0.90, dcr=0.40, rs63=PB_RS63),
}
BR_PARAMS = {
    'v1': dict(bend_min=0.0, dcr=BR_DCR, near_adr=BR_NEAR_ADR, vdu=BR_VDU, body_frac=BR_BODY_FRAC, dvz=BR_STEP1_DVZ, window=BR_WINDOW),
    # v2: EMA50 bend "flat/up" read as slope >= -EMA50_FLAT_ADR per day (the code's existing flat-EMA constant; the strict >= 0 dropped 84,700 of 176,600);
    # retest low 0.40 -> 0.80 ADR and retest DCR 0.60 -> 0.50 (sweep: 0.0079 % -> 0.108 %); pullback VDU 0.65 -> 0.80, displacement body 0.75 -> 0.50 and
    # delivery z 1.0 -> 0.5 (DETECTOR_FIRE_RATES 'v2 recalibration'; target band 0.1-0.5 % of liquid stock-days, never above 2 %).
    'v2': dict(bend_min=-EMA50_FLAT_ADR, dcr=0.50, near_adr=0.80, vdu=0.80, body_frac=0.50, dvz=0.5, window=BR_WINDOW),
}
T3_PARAMS = {
    'v1': dict(coil3=T3_COIL3, tz=T3_TZ, dvz=T3_DVZ, ret_adr=T3_RET_ADR),
    # v2: ticket z 1.5 -> 1.2, the threshold EGE_W3 plan s.C line 149 gives for "T3 / KYLE_INVERSE / COIL_TICKETS, one definition" and QS 6.7.3 uses;
    # 3-day span cap 1.1 -> 2.0 ADR (sweep: tz 1.2 alone 0.026 %, with coil 2.0 0.138 %; DETECTOR_FIRE_RATES 'v2 recalibration'; target band 0.1-0.5 %).
    # Delivery z stays 1.5 (spec gate).
    'v2': dict(coil3=2.0, tz=1.2, dvz=T3_DVZ, ret_adr=T3_RET_ADR),
}


NOTE_UNTESTED = ' UNTESTED: not a validated edge.'


# ---------------------------------------------------------------- small helpers
def _fin(x) -> bool:
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def _r(x, nd=3):
    return None if (x is None or (isinstance(x, float) and not math.isfinite(x))) else round(float(x), nd)


def _slope(ys):
    """Least-squares slope of ys against 0..n-1 (None for fewer than 3 points)."""
    n = len(ys)
    if n < 3: return None
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    den = sum((i - mx) ** 2 for i in range(n))
    return sum((i - mx) * (y - my) for i, y in enumerate(ys)) / den if den > 0 else None


class Adj:
    """Adjusted OHLC lists (NaN = no usable bar) and the per-bar factor f (adjusted = raw x f)."""
    __slots__ = ('o', 'h', 'l', 'c', 'f')


def default_dates(n, start=dt.date(2026, 1, 5)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5: out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


class SHist(Hist):
    """features.Hist + bhavcopy participation fields + feed series, aligned to the session list.
    avg/dq/trades/last/prev: bhavcopy fields per session (None = missing); dates: ISO per session; sym: symbol; auction: per-session bool list (or None:
    derived from sym + date by auction.auction_close); ext: scalars the caller knows as of the final session (rs63 ...);
    oi_chg_pct / basis_pct / banned: F&O feed series per session (None list = not an F&O stock / feed absent); deals: list of deal dicts for this symbol
    (already filtered to what was public) or None when the feed is absent."""
    __slots__ = ('avg', 'dq', 'trades', 'last', 'prev', 'dates', 'sym', 'auction', 'ext', 'oi_chg_pct', 'basis_pct', 'banned', 'deals',
                 'bars', '_prep', '_fp', '_fpfn', '_adj', '_cache')

    def __init__(self, o, h, l, c, v, ret, a=None, adr=None, turn=None, *, avg=None, dq=None, trades=None, last=None, prev=None, dates=None,
                 sym=None, auction=None, ext=None, oi_chg_pct=None, basis_pct=None, banned=None, deals=None, bars=None, fpfn=None, prep=None):
        super().__init__(o, h, l, c, v, ret, a=a, adr=adr, turn=turn)
        n = self.n
        self.avg, self.dq, self.trades, self.last = avg, dq, trades, last
        self.prev = prev
        self.dates = list(dates) if dates is not None else default_dates(n)
        self.sym, self.auction, self.ext = sym, auction, dict(ext or {})
        self.oi_chg_pct, self.basis_pct, self.banned, self.deals = oi_chg_pct, basis_pct, banned, deals
        self.bars, self._prep, self._fpfn = bars, prep, fpfn
        self._fp, self._adj, self._cache = {}, None, {}

    # -- footprint (dvz, tz, DCR, LS, auctionClose) through the one implementation
    def prep(self):
        if self._prep is None:
            if self.bars is None:
                bars = []
                for j in range(self.n):
                    if not self.present(j):
                        bars.append(None); continue
                    g = lambda x: (x[j] if (x is not None and j < len(x)) else None)
                    pv = g(self.prev)
                    if pv is None and j > 0 and self.c[j - 1] is not None: pv = self.c[j - 1]
                    bars.append(F.Bar(o=self.o[j], h=self.h[j], l=self.l[j], c=self.c[j], prev=pv, avg=g(self.avg), qty=self.v[j], turn=g(self.turn),
                                      trades=g(self.trades), dq=g(self.dq), sym=self.sym, d=self.dates[j],
                                      auction=(bool(self.auction[j]) if self.auction is not None else None)))
                self.bars = bars
            self._prep = F.Prep(self.bars)
        return self._prep

    def fp(self, j):
        if j < 0 or j >= self.n: return None
        if j not in self._fp:
            if self._fpfn is not None: self._fp[j] = self._fpfn(j)
            else:
                if not self.present(j): self._fp[j] = None
                else: self._fp[j] = F.footprint_at(self.prep(), j, self.adr_at(j))
        return self._fp[j]

    def dvz(self, j):
        f = self.fp(j)
        return None if f is None else f.get('dvz')

    def tz(self, j):
        f = self.fp(j)
        return None if f is None else f.get('tz')

    def is_auction(self, j):
        f = self.fp(j)
        return bool(f and f.get('auctionClose'))

    # -- adjusted prices
    def adj(self) -> Adj:
        if self._adj is None:
            n = self.n
            A = Adj()
            A.o, A.h, A.l, A.c, A.f = [NAN] * n, [NAN] * n, [NAN] * n, [NAN] * n, [NAN] * n
            for j in range(n):
                if not self.present(j) or self.a[j] is None or not (self.a[j] > 0): continue
                f = self.a[j] / self.c[j]
                A.f[j] = f
                A.h[j], A.l[j], A.c[j] = self.h[j] * f, self.l[j] * f, self.a[j]
                if self.o[j] is not None and self.o[j] > 0: A.o[j] = self.o[j] * f
            self._adj = A
        return self._adj

    def ok(self, j):
        return 0 <= j < self.n and math.isfinite(self.adj().c[j])

    def adr_rs(self, j):
        """ADR20 in (adjusted) rupees at session j; None when unknown."""
        a = self.adr_at(j) if 0 <= j < self.n else None
        c = self.adj().c[j] if 0 <= j < self.n else NAN
        return None if (a is None or not math.isfinite(c)) else a / 100.0 * c

    def raw(self, t, x):
        """An adjusted price level back in the rupees printed at session t."""
        f = self.adj().f[t]
        return None if (x is None or not math.isfinite(f) or f <= 0 or not math.isfinite(x)) else x / f

    def ema(self, n):
        key = ('ema', n)
        if key not in self._cache:
            A, k, e = self.adj(), 2.0 / (n + 1), None
            out = [NAN] * self.n
            for j in range(self.n):
                c = A.c[j]
                if math.isfinite(c): e = c if e is None else e + k * (c - e)
                if e is not None: out[j] = e
            self._cache[key] = out
        return self._cache[key]

    def lnv(self):
        if 'lnv' not in self._cache:
            self._cache['lnv'] = [math.log(v) if (v is not None and v > 0) else None for v in self.v]
        return self._cache['lnv']

    def _special(self):
        if '_sp' not in self._cache:
            self._cache['_sp'] = SS.special_flags(self.dates)
        return self._cache['_sp']

    def volz(self, j):
        return F.masked_zscore(self.lnv(), self._special(), j) if self.present(j) else None

    def pivots(self, upto, k=BOS_K):
        """(pivot-high idx, pivot-low idx) confirmed using bars <= upto (a pivot at p needs bars up to p+k)."""
        key = ('piv', upto, k)
        if key not in self._cache:
            A = self.adj()
            h, l = np.array(A.h[:upto + 1], dtype='float64'), np.array(A.l[:upto + 1], dtype='float64')
            self._cache[key] = (JE._pivot_highs(h, 0, upto, k), JE._pivot_lows(l, 0, upto, k))
        return self._cache[key]


def shist_from_stock(sd, dates, **extras) -> SHist:
    """SHist from a cluster_radar.StockData (its Prep / footprint cache is reused, so dvz / tz / LS are the radar's own)."""
    bars = sd.bars
    g = lambda f: [getattr(b, f) if b is not None else None for b in bars]
    return SHist(g('o'), g('h'), g('l'), g('c'), g('qty'), list(sd.ret), a=sd.chain()[0], adr=sd.adr, turn=g('turn'), avg=g('avg'), dq=g('dq'),
                 trades=g('trades'), prev=g('prev'), dates=dates, sym=sd.sym, bars=bars, fpfn=sd.fp, prep=sd.prep, **extras)


def _dcr(A, j):
    rg = A.h[j] - A.l[j]
    return (A.c[j] - A.l[j]) / rg if (math.isfinite(rg) and rg > 0) else None


def _res(fired, **kw):
    d = dict(fired=bool(fired))
    d.update({k: v for k, v in kw.items()})
    return d


def _window_ok(H, lo, hi, min_frac=1.0):
    n = hi - lo + 1
    if lo < 0 or n <= 0: return False
    return sum(1 for j in range(lo, hi + 1) if H.ok(j)) >= math.ceil(n * min_frac)


def _own_z(vals, t, win=Z_WIN, min_prior=20):
    """z of vals[t] against the prior `win` finite entries (today excluded) - the stock's own normal."""
    return F.zscore(vals, t, win, min_prior)


# ---------------------------------------------------------------- weekly bars (jlaw_edges.weekly_bars over the adjusted chain)
def _weekly(H, t, look=150):
    key = ('wk', t)
    if key not in H._cache:
        lo = max(0, t - look + 1)
        A = H.adj()
        idx = [j for j in range(lo, t + 1)]
        col = lambda x: np.array([x[j] for j in idx], dtype='float64').reshape(-1, 1)
        try:
            m = JE.Market([H.dates[j] for j in idx], [H.sym or 'X'], col(A.c), col(A.h), col(A.l))
            bars, partial = JE.weekly_bars(m, 0, len(idx) - 1, look=look)
        except ValueError:
            bars, partial = [], False
        H._cache[key] = (bars, partial)
    return H._cache[key]


# ================================================================= CLASSIC
def _poles_ending(H, e):
    """Candidate poles ending at session e: [(P, base, top, pole_adr, mean_dvz)] whose top is the pole's last bar."""
    A, out = H.adj(), []
    adr = H.adr_rs(e)
    if adr is None or adr <= 0: return out
    for P in range(FLAG_POLE_MIN, FLAG_POLE_MAX + 1):
        s = e - P + 1
        if s < 0 or not _window_ok(H, s, e): continue
        top, kt = max((A.h[j], j) for j in range(s, e + 1))
        if kt != e: continue                                 # the flag starts the session after the pole's top bar
        base = min(A.l[j] for j in range(s, kt + 1))
        padr = (top - base) / adr
        if padr < FLAG_POLE_ADR: continue
        zs = [H.dvz(j) for j in range(s, e + 1)]
        zs = [z for z in zs if z is not None]
        if len(zs) < math.ceil(P / 2.0): continue            # delivery z not evaluable on enough pole bars
        mz = sum(zs) / len(zs)
        if mz < FLAG_POLE_DVZ: continue
        out.append((P, base, top, padr, mz))
    return out


def flag_at(H, t):
    """Bull flag: a pole of >= 3 ADR in <= 8 sessions on mean delivery z >= 1, then a 3-12 session flag at most half the pole deep on <= 0.7x pole volume.
    Trigger = a buy-stop above the flag high; stop = flag low."""
    A = H.adj()
    if t < FLAG_LEN[0] + FLAG_POLE_MIN or not H.ok(t): return None
    ev = False
    for L in range(FLAG_LEN[0], FLAG_LEN[1] + 1):
        e = t - L
        if e - FLAG_POLE_MIN < 0 or not _window_ok(H, e + 1, t): continue
        poles = _poles_ending(H, e)
        if not poles: continue
        ev = True
        P, base, top, padr, mz = max(poles, key=lambda p: p[3])
        fh, fl = max(A.h[e + 1:t + 1]), min(A.l[e + 1:t + 1])
        adr_e = H.adr_rs(e)
        depth = (top - fl) / (top - base)
        if depth > FLAG_DEPTH or fh > top + FLAG_TOP_TOL_ADR * adr_e: continue
        pv = [H.v[j] for j in range(e - P + 1, e + 1) if H.v[j]]
        fv = [H.v[j] for j in range(e + 1, t + 1) if H.v[j]]
        if not pv or not fv: continue
        vr = (sum(fv) / len(fv)) / (sum(pv) / len(pv))
        if vr > FLAG_VOL: continue
        return _res(True, poleAdr=_r(padr), poleSessions=P, poleDvzMean=_r(mz), flagSessions=L, depthOfPole=_r(depth), volRatio=_r(vr),
                    flagRangeAdr=_r((fh - fl) / adr_e), trigger=_r(H.raw(t, fh), 2), stop=_r(H.raw(t, fl), 2), levels=dict(poleTop=_r(H.raw(t, top), 2), poleBase=_r(H.raw(t, base), 2)))
    return _res(False) if ev or t >= 30 else None


def pennant_at(H, t):
    """Pennant: the same pole, then 5-12 sessions whose highs slope down, lows slope up and whose span shrinks >= 40 %."""
    A = H.adj()
    if not H.ok(t): return None
    for L in range(PEN_LEN[0], PEN_LEN[1] + 1):
        e = t - L
        if e - FLAG_POLE_MIN < 0 or not _window_ok(H, e + 1, t): continue
        poles = _poles_ending(H, e)
        if not poles: continue
        P, base, top, padr, mz = max(poles, key=lambda p: p[3])
        hs, ls = A.h[e + 1:t + 1], A.l[e + 1:t + 1]
        sh, sl = _slope(hs), _slope(ls)
        adr_e = H.adr_rs(e)
        if sh is None or sl is None or not (sh < 0 < sl) or max(hs) > top + FLAG_TOP_TOL_ADR * adr_e: continue
        s0, s1 = max(hs[:3]) - min(ls[:3]), max(hs[-3:]) - min(ls[-3:])
        if s0 <= 0: continue
        shrink = 1.0 - s1 / s0
        if shrink < PEN_SHRINK: continue
        return _res(True, poleAdr=_r(padr), poleSessions=P, poleDvzMean=_r(mz), pennantSessions=L, highSlopeAdr=_r(sh / adr_e), lowSlopeAdr=_r(sl / adr_e),
                    spanShrink=_r(shrink), trigger=_r(H.raw(t, max(hs)), 2), stop=_r(H.raw(t, min(ls)), 2))
    return _res(False)


def cup_handle_at(H, t, ver=DEFAULT_VERSION):
    """Cup with handle: a 30-150 session cup 12-35 % deep, then a 5-15 session handle whose low sits in the upper third of the cup on dried-up volume
    (VDU <= P['vdu']). The U-shape, right-rim-80 % and handle-high-under-peak reads are always computed and returned in `flags`; they filter only when
    named in CUP_PARAMS[ver]['filters'] (v1). Trigger = buy-stop above the rim. Parameters: CUP_PARAMS[ver]."""
    P = CUP_PARAMS[ver]
    A = H.adj()
    wlo = max(0, t - (P['len'][1] + P['handle'][1]) + 1)
    if t < P['len'][0] + P['handle'][0] or not H.ok(t): return None
    cand = [(A.h[j], -j) for j in range(wlo, t + 1) if math.isfinite(A.h[j])]
    if not cand: return None
    peak, nj = max(cand)
    p = -nj
    if p > t - P['len'][0] - P['handle'][0] + 1: return _res(False, version=ver)
    mid = [(A.l[j], j) for j in range(p + 1, t + 1) if math.isfinite(A.l[j])]
    if not mid: return None
    cup_low, m = min(mid)
    rims = [(A.h[j], -j) for j in range(m + 1, t + 1) if math.isfinite(A.h[j])]
    if not rims: return _res(False, version=ver)
    rim, nr = max(rims)
    r = -nr
    hl = t - r
    cup_len = r - p + 1
    depth = (peak - cup_low) / peak
    if not (P['handle'][0] <= hl <= P['handle'][1] and P['len'][0] <= cup_len <= P['len'][1] and P['depth'][0] <= depth <= P['depth'][1]): return _res(False, version=ver)
    rng = peak - cup_low
    hl_vals = [A.l[j] for j in range(r + 1, t + 1) if math.isfinite(A.l[j])]
    hh_vals = [A.h[j] for j in range(r + 1, t + 1) if math.isfinite(A.h[j])]
    if not hl_vals or not hh_vals: return _res(False, version=ver)
    handle_low, handle_high = min(hl_vals), max(hh_vals)
    flags = dict(uShape=bool(p + 0.2 * (r - p) <= m <= p + 0.8 * (r - p)), rimRecovered80=bool(rim >= cup_low + CUP_RIM * rng), handleHighLePeak=bool(handle_high <= peak))
    if handle_low < cup_low + P['handle_upper'] * rng: return _res(False, version=ver, flags=flags)
    if ('u_shape' in P['filters'] and not flags['uShape']) or ('rim80' in P['filters'] and not flags['rimRecovered80']) or ('handle_high' in P['filters'] and not flags['handleHighLePeak']):
        return _res(False, version=ver, flags=flags)
    vr, vok, _, _ = FT.pullback_vdu(H, t, ok=P['vdu'])
    if vok is None:
        hv = [H.v[j] for j in range(r + 1, t + 1) if H.v[j]]
        base = [H.v[j] for j in range(t - 49, t + 1) if j >= 0 and H.v[j]]
        vok = bool(hv and len(base) >= FT.VDU_MIN_VOL_OBS and (sum(hv) / len(hv)) <= P['vdu'] * statistics.median(base))
    if not vok: return _res(False, version=ver, flags=flags)
    adr = H.adr_rs(t)
    return _res(True, version=ver, flags=flags, cupDepthPct=_r(depth * 100.0, 1), cupSessions=cup_len, handleSessions=hl, handleLowInUpperThird=True,
                handleDepthAdr=_r((rim - handle_low) / adr) if adr else None, pullbackVdu=_r(vr),
                trigger=_r(H.raw(t, rim), 2), stop=_r(H.raw(t, handle_low), 2), levels=dict(peak=_r(H.raw(t, peak), 2), cupLow=_r(H.raw(t, cup_low), 2)))


def _inside(A, j):
    return j >= 1 and math.isfinite(A.h[j]) and math.isfinite(A.h[j - 1]) and A.h[j] < A.h[j - 1] and A.l[j] > A.l[j - 1]


def inside_cluster_at(H, t):
    """>= 2 consecutive inside days ending today, or 3 inside days in the last 5, plus an NR7 today."""
    A = H.adj()
    if t < 8 or not H.ok(t) or not H.ok(t - 1): return None
    coil, nr4, nr7, _ = FT.compression(H, t)
    if nr7 is None: return None
    ins5 = sum(1 for j in range(t - 4, t + 1) if _inside(A, j))
    consec = _inside(A, t) and _inside(A, t - 1)
    fired = bool(nr7 and (consec or ins5 >= 3))
    adr = H.adr_rs(t)
    return _res(fired, insideDays5=ins5, consecutiveInside=bool(consec), nr7=bool(nr7), coil3Adr=_r(coil), rangeAdr=_r((A.h[t] - A.l[t]) / adr) if adr else None,
                trigger=_r(H.raw(t, A.h[t]), 2) if fired else None, stop=_r(H.raw(t, A.l[t]), 2) if fired else None)


def ema50_zone(H, t):
    """EMA50 determination zone (QS 6.6.2): slope = (EMA50[t]-EMA50[t-10]) / (10 ADR) and the number of closes across the EMA50 in 20 sessions.
    state TREND (slope >= 0.08 and <= 1 cross) | CHOP (|slope| < 0.05 or >= 2 crosses) | MIXED."""
    A = H.adj()
    if t < 30 or not H.ok(t) or not H.ok(t - 10): return None
    adr = H.adr_rs(t)
    e = H.ema(50)
    if adr is None or adr <= 0 or not math.isfinite(e[t]) or not math.isfinite(e[t - 10]): return None
    slope = (e[t] - e[t - 10]) / (10.0 * adr)
    sgn = [1 if A.c[j] > e[j] else -1 for j in range(t - 19, t + 1) if math.isfinite(A.c[j]) and math.isfinite(e[j])]
    if len(sgn) < 15: return None
    crosses = sum(1 for a, b in zip(sgn, sgn[1:]) if a != b)
    state = 'TREND' if (slope >= EMA50_SLOPE_ADR and crosses <= EMA50_MAX_CROSS) else 'CHOP' if (abs(slope) < EMA50_FLAT_ADR or crosses >= 2) else 'MIXED'
    return _res(state == 'TREND', state=state, slopeAdr=_r(slope), crosses20=crosses, ema50=_r(H.raw(t, e[t]), 2))


def ma50_pullback_at(H, t, ver=DEFAULT_VERSION):
    """Pullback to a rising 50 EMA inside the determination zone: slope >= 0.08 ADR/day, <= 1 cross in 20 sessions; weekly close above a rising weekly
    20 EMA; close within near_adr ADR of the EMA50 after a 20-day high >= dd_adr ADR higher; pullback volume dried up (VDU <= vdu); RS63 >= rs63 (only when
    supplied); reclaim DCR >= dcr closing above the EMA50. Parameters: MA50_PARAMS[ver]."""
    P = MA50_PARAMS[ver]
    A = H.adj()
    z = ema50_zone(H, t)
    if z is None: return None
    e = H.ema(50)
    adr = H.adr_rs(t)
    dist = (A.c[t] - e[t]) / adr
    hi20 = max(A.h[j] for j in range(t - 19, t + 1) if math.isfinite(A.h[j]))
    dd = (hi20 - A.c[t]) / adr
    dcr = _dcr(A, t)
    vr, vok, _, _ = FT.pullback_vdu(H, t, ok=P['vdu'])
    wb, wpart = _weekly(H, t)
    w_ok = None
    if len(wb) >= 22:
        k, we, seq = 2.0 / 21.0, None, []
        for b in wb:
            we = b['close'] if we is None else we + k * (b['close'] - we)
            seq.append(we)
        w_ok = bool(wb[-1]['close'] > seq[-1] and seq[-1] > seq[-2])
    rs = H.ext.get('rs63')
    checks = [z['state'] == 'TREND', 0 <= dist <= P['near_adr'], dd >= P['dd_adr'], bool(vok), dcr is not None and dcr >= P['dcr'], bool(w_ok), (rs is None or rs >= P['rs63'])]
    fired = all(checks) and A.c[t] > e[t]
    return _res(fired, version=ver, zone=z['state'], slopeAdr=z['slopeAdr'], crosses20=z['crosses20'], distToEma50Adr=_r(dist), drawdownFrom20dHighAdr=_r(dd),
                pullbackVdu=_r(vr), vduOk=vok, dcr=_r(dcr), weeklyAboveRising20=w_ok, weeklyPartial=wpart, rs63Checked=rs is not None,
                trigger=_r(H.raw(t, A.h[t]), 2) if fired else None, stop=_r(H.raw(t, min(A.l[t], e[t] - 0.25 * adr)), 2) if fired else None,
                levels=dict(ema50=_r(H.raw(t, e[t]), 2)))


def three_weeks_tight_at(H, t):
    """Three weekly closes within 1.5 % of each other (the last may be this week's close so far - `partial`)."""
    if not H.ok(t): return None
    wb, partial = _weekly(H, t, look=40)
    if len(wb) < 3: return None
    cl = [b['close'] for b in wb[-3:]]
    spread = (max(cl) / min(cl) - 1.0) * 100.0
    adr = H.adr_at(t)
    return _res(spread <= TWT_PCT, spreadPct=_r(spread), spreadAdr=_r(spread / adr) if adr else None, partialWeek=bool(partial),
                trigger=_r(H.raw(t, max(b['high'] for b in wb[-3:])), 2), stop=_r(H.raw(t, min(b['low'] for b in wb[-3:])), 2))


def gap_go_eod_at(H, t):
    """Gap-and-go (end of day read): open >= prior high + 0.5 ADR, low above the prior close (an unfilled gap), DCR >= 0.7, volume z >= 2."""
    A = H.adj()
    if t < 2 or not H.ok(t) or not H.ok(t - 1) or not math.isfinite(A.o[t]): return None
    adr = H.adr_rs(t)
    z = H.volz(t)
    dcr = _dcr(A, t)
    if adr is None or z is None or dcr is None: return None
    gap = (A.o[t] - A.h[t - 1]) / adr
    fired = gap >= GAP_ADR and A.l[t] > A.c[t - 1] and dcr >= GAP_DCR and z >= GAP_VOLZ
    return _res(fired, gapAdr=_r(gap), dcr=_r(dcr), volumeZ=_r(z), unfilledGap=bool(A.l[t] > A.c[t - 1]), levels=dict(gapFill=_r(H.raw(t, A.c[t - 1]), 2)))


def _bo_bar0(H, b):
    """A clean breakout bar: close above the prior 20-session high, DCR >= 0.7, volume z >= 1.5, after a >= 3 ADR impulse inside 63 sessions."""
    A = H.adj()
    if b < BO_LEVEL_N + 2 or not H.ok(b): return None
    win = [A.h[j] for j in range(b - BO_LEVEL_N, b) if math.isfinite(A.h[j])]
    if len(win) < int(0.8 * BO_LEVEL_N): return None
    level = max(win)
    d = _dcr(A, b)
    z = H.volz(b)
    adr = H.adr_rs(b)
    if not (A.c[b] > level) or d is None or d < BO_DCR or z is None or z < BO_VOLZ or adr is None or adr <= 0: return None
    lo = max(0, b - BO_IMPULSE_N)
    cand = [(A.h[j], -j) for j in range(lo, b) if math.isfinite(A.h[j])]
    if not cand: return None
    top, nk = max(cand)
    kt = -nk
    base = min(A.l[j] for j in range(lo, kt + 1) if math.isfinite(A.l[j]))
    iadr = (top - base) / adr
    if iadr < BO_IMPULSE_ADR: return None
    return dict(b=b, level=level, dcr=d, volz=z, impulseAdr=iadr, impulsePct=(top / base - 1.0) * 100.0)


def _conf_types(H, c, bar0):
    """Confirmation-bar types met at session c for a Bar 0 (BO100 A2-A5; A6 is its own detector)."""
    A, b, level = H.adj(), bar0['b'], bar0['level']
    o, h, l, cl = A.o[c], A.h[c], A.l[c], A.c[c]
    adr = H.adr_rs(c)
    if not all(math.isfinite(x) for x in (o, h, l, cl)) or adr is None or h <= l: return []
    out = []
    dcr = (cl - l) / (h - l)
    body, lw = abs(cl - o), min(o, cl) - l
    if cl > level and dcr >= BO_HAMMER_DCR and lw > 0 and lw >= BO_HAMMER_WICK * body: out.append('hammer_after_bo')
    if c >= b + 2 and all(math.isfinite(x) for x in (A.o[c - 1], A.h[c - 1], A.l[c - 1], A.c[c - 1])) and cl > o and cl > level:
        rg = [A.h[j] - A.l[j] for j in range(c - 4, c)]
        if all(math.isfinite(x) for x in rg) and rg[-1] < min(rg[:-1]) and o <= min(A.o[c - 1], A.c[c - 1]) and cl >= max(A.o[c - 1], A.c[c - 1]):
            out.append('engulf_after_nr')
    if o > A.h[b] and l > A.c[c - 1] and dcr >= BO_HAMMER_DCR: out.append('gap_up_hold')
    for n in (10, 20, 50):
        e = H.ema(n)
        if not (e[c] > e[c - 1]) or not (l <= e[c] + 0.1 * adr and cl > e[c] and cl > o): continue
        if all(A.l[j] > e[j] + 0.1 * (H.adr_rs(j) or 0.0) for j in range(b + 1, c) if math.isfinite(A.l[j])):
            out.append('ma_bounce_post_bo'); break
    return out


def breakout_confirmed_at(H, t):
    """BO100 (QS 6.9.1): skip Bar 0 (a clean breakout on volume after a >= 3 ADR impulse); fire on the FIRST confirmation bar 1-3 sessions later that holds the
    breakout level (hammer / engulf after an NR day / gap-up hold / first bounce off a rising 10-20-50 EMA). Carries both stop versions for the head-to-head."""
    A = H.adj()
    if t < BO_LEVEL_N + 4 or not H.ok(t): return None
    for k in range(BO_CONFIRM[0], BO_CONFIRM[1] + 1):
        b = t - k
        bar0 = _bo_bar0(H, b)
        if bar0 is None: continue
        level = bar0['level']
        if any(not (A.c[j] > level) for j in range(b + 1, t + 1) if math.isfinite(A.c[j])): continue
        if any(_conf_types(H, c, bar0) for c in range(b + 1, t)): continue          # an earlier bar already confirmed: not the first
        types = _conf_types(H, t, bar0)
        if not types: continue
        adr = H.adr_rs(t)
        entry = A.h[t]
        stop_adr = max(A.l[t] - 0.1 * adr, entry - BO_STOP_CAP_ADR * adr)
        return _res(True, confirmations=types, sessionsSinceBar0=k, level=_r(H.raw(t, level), 2), bar0Dcr=_r(bar0['dcr']), bar0VolumeZ=_r(bar0['volz']),
                    impulseAdr=_r(bar0['impulseAdr'], 2), impulsePct=_r(bar0['impulsePct'], 1), trigger=_r(H.raw(t, entry), 2),
                    stopAdrScaled=_r(H.raw(t, stop_adr), 2), stopFixed4p5=_r(H.raw(t, entry * (1.0 - BO_STOP_PCT / 100.0)), 2),
                    noProgressExit=f'no close above {_r(H.raw(t, entry), 2)} by day 3 after the confirmation bar (lab default)')
    return _res(False)


def ma_reclaim_after_failed_bo_at(H, t):
    """BO100 A6 (its OWN detector, not ema50_break_retest): Bar 0 broke out, then within 1-3 sessions closed back under the breakout level or the 20 EMA
    (a failure), and today is the FIRST close back above both."""
    A = H.adj()
    if t < BO_LEVEL_N + 4 or not H.ok(t): return None
    e = H.ema(20)
    for k in range(2, BO_CONFIRM[1] + 1):
        b = t - k
        bar0 = _bo_bar0(H, b)
        if bar0 is None: continue
        level = bar0['level']
        back = lambda j: A.c[j] > level and A.c[j] > e[j]
        fails = [j for j in range(b + 1, t) if math.isfinite(A.c[j]) and not back(j)]
        if not fails or not back(t): continue
        if any(back(j) for j in range(fails[0] + 1, t) if math.isfinite(A.c[j])): continue      # a reclaim already happened: today is not the first
        adr = H.adr_rs(t)
        return _res(True, sessionsSinceBar0=k, failureSession=H.dates[fails[0]], level=_r(H.raw(t, level), 2), ema20=_r(H.raw(t, e[t]), 2),
                    failedBelow='breakout level' if A.c[fails[0]] < level else '20 EMA', closeAboveEma20Adr=_r((A.c[t] - e[t]) / adr),
                    trigger=_r(H.raw(t, A.h[t]), 2), stop=_r(H.raw(t, min(A.l[fails[0]], A.l[t])), 2))
    return _res(False)


# ================================================================= SMC
def bos_choch_at(H, t):
    """Market-structure break from CONFIRMED pivots (a pivot is knowable k bars after it printed; the state is read as of t-1 so today cannot make its own
    level). BOS = first close above the last pivot high while highs and lows were both rising (a breakout). CHOCH = first close above the last LOWER high
    after lower highs and lower lows (the one new hypothesis). `bearish` = first close under the last pivot low while the trend was up (a long's structure exit).
    The liquidity sweep is U&R renamed and is deliberately not a detector here."""
    A = H.adj()
    if t < 12 or not H.ok(t) or not H.ok(t - 1): return None
    ph, pl = H.pivots(t - 1, BOS_K)
    if len(ph) < 2 or len(pl) < 2: return _res(False, kind=None)
    h0, h1, l0, l1 = A.h[ph[-1]], A.h[ph[-2]], A.l[pl[-1]], A.l[pl[-2]]
    up, down = (h0 > h1 and l0 > l1), (h0 < h1 and l0 < l1)
    adr = H.adr_rs(t)
    kind = bearish = None
    if A.c[t] > h0 and not any(A.c[j] > h0 for j in range(ph[-1] + 1, t) if math.isfinite(A.c[j])):
        kind = 'BOS' if up else 'CHOCH' if down else None
    if up and A.c[t] < l0 and not any(A.c[j] < l0 for j in range(pl[-1] + 1, t) if math.isfinite(A.c[j])): bearish = True
    fired = kind is not None or bool(bearish)
    return _res(fired, kind=kind, bearish=bool(bearish), level=_r(H.raw(t, h0), 2), lowLevel=_r(H.raw(t, l0), 2), pivotSession=H.dates[ph[-1]],
                pivotKnownFrom=H.dates[min(t, ph[-1] + BOS_K)], breakAdr=_r((A.c[t] - h0) / adr) if adr else None, dvz=_r(H.dvz(t)), dcr=_r(_dcr(A, t)),
                trend='UP' if up else 'DOWN' if down else 'MIXED')


def order_block_at(H, t):
    """Bullish order block: the last down bar before a >= 2 ADR impulse (<= 3 bars) that closed above the last confirmed pivot high (a BOS). Zone = the down
    bar's low to its open. Signal = the FIRST return into the zone (a run of <= 3 sessions) that closes at or above the zone low; a zone already touched
    >= 3 times is DEPLETED_SUPPORT and does not fire; a close under the zone low mitigates it for good (First-Touch-Only law)."""
    A = H.adj()
    if t < 15 or not H.ok(t): return None
    ph, _ = H.pivots(t - 1, BOS_K)
    for i in range(t - 2, max(BOS_K + 3, t - OB_LOOK) - 1, -1):
        if not math.isfinite(A.c[i]): continue
        for m in range(1, OB_IMPULSE_BARS + 1):
            s = i - m + 1
            if s - 1 < 0 or not math.isfinite(A.o[s]): continue
            adr = H.adr_rs(s - 1)
            if adr is None or adr <= 0 or (A.c[i] - A.o[s]) < OB_IMPULSE_ADR * adr: continue
            known = [p for p in ph if p <= s - 1 - BOS_K]
            if not known: continue
            lvl = A.h[known[-1]]
            if not (A.c[i] > lvl) or any(A.c[j] > lvl for j in range(known[-1] + 1, i) if math.isfinite(A.c[j])): continue      # not the BOS bar
            q = next((j for j in range(s - 1, max(-1, s - 4), -1) if math.isfinite(A.o[j]) and A.c[j] < A.o[j]), None)
            if q is None: continue
            zl, zh = A.l[q], A.o[q]
            if any(A.c[j] < zl for j in range(i + 1, t + 1) if math.isfinite(A.c[j])): continue                       # mitigated
            inside = [math.isfinite(A.l[j]) and A.l[j] <= zh for j in range(i + 1, t + 1)]
            if not inside or not inside[-1]: continue
            ztc = count_zone_touches(inside, min_gap=OB_TOUCH_MIN_GAP)
            run_len = 0
            for x in reversed(inside):
                if x: run_len += 1
                else: break
            fresh = bool(ztc == 1)
            depleted = bool(ztc >= OB_DEPLETED)
            if depleted:
                return _res(False, status='DEPLETED_SUPPORT', zone_touch_count=ztc, touchCount=ztc, fresh_first_touch=False, depleted_support=True, zoneLow=_r(H.raw(t, zl), 2), zoneHigh=_r(H.raw(t, zh), 2))
            if fresh and run_len <= OB_MAX_RUN and A.c[t] >= zl:
                return _res(True, status='FIRST_TOUCH', zone_touch_count=1, touchCount=1, fresh_first_touch=True, depleted_support=False, zoneLow=_r(H.raw(t, zl), 2), zoneHigh=_r(H.raw(t, zh), 2), blockSession=H.dates[q],
                            impulseAdr=_r((A.c[i] - A.o[s]) / adr), blockDvz=_r(H.dvz(q)), ageSessions=t - q,
                            closeInZoneAdr=_r((A.c[t] - zl) / H.adr_rs(t)), trigger=_r(H.raw(t, A.h[t]), 2), stop=_r(H.raw(t, zl), 2))
    return _res(False)


def fvg_at(H, t):
    """Bullish fair-value gap: bar[i-2].high < bar[i].low with the gap >= 0.3 ADR. Signal = the first return into the gap that closes at or above the gap
    bottom. The fill rate is a statistic (fvg_fill_stats), not a trade."""
    A = H.adj()
    if t < 5 or not H.ok(t): return None
    for i in range(t - 1, max(2, t - FVG_LOOK) - 1, -1):
        if not (math.isfinite(A.h[i - 2]) and math.isfinite(A.l[i])): continue
        adr = H.adr_rs(i)
        gap = A.l[i] - A.h[i - 2]
        if adr is None or adr <= 0 or gap < FVG_ADR * adr: continue
        top, bot = A.l[i], A.h[i - 2]
        if any(A.c[j] < bot for j in range(i + 1, t + 1) if math.isfinite(A.c[j])): continue  # mitigated
        inside = [math.isfinite(A.l[j]) and A.l[j] <= top for j in range(i + 1, t + 1)]
        if not inside or not inside[-1]: continue
        ztc = count_zone_touches(inside, min_gap=OB_TOUCH_MIN_GAP)
        fresh = bool(ztc == 1)
        depleted = bool(ztc >= OB_DEPLETED)
        if depleted:
            return _res(False, status='DEPLETED_SUPPORT', zone_touch_count=ztc, touchCount=ztc, fresh_first_touch=False, depleted_support=True, gapTop=_r(H.raw(t, top), 2), gapBottom=_r(H.raw(t, bot), 2))
        if fresh and A.c[t] >= bot:
            return _res(True, status='FIRST_TOUCH', zone_touch_count=1, touchCount=1, fresh_first_touch=True, depleted_support=False, gapAdr=_r(gap / adr), gapTop=_r(H.raw(t, top), 2), gapBottom=_r(H.raw(t, bot), 2), gapSession=H.dates[i], ageSessions=t - i,
                        fillDepthPct=_r((top - A.l[t]) / (top - bot) * 100.0, 0), trigger=_r(H.raw(t, A.h[t]), 2), stop=_r(H.raw(t, bot), 2))
    return _res(False)


def fvg_fill_stats(H, t, look=250, within=10):
    """(gaps, filled): bullish gaps >= 0.3 ADR formed in the last `look` sessions that are old enough to judge, and how many were entered (low <= gap top)
    within `within` sessions. The stock's own fill rate (a statistic, tested separately from any trade)."""
    A, n, f = H.adj(), 0, 0
    for i in range(max(2, t - look), t - within):
        if not (math.isfinite(A.h[i - 2]) and math.isfinite(A.l[i])): continue
        adr = H.adr_rs(i)
        if adr is None or adr <= 0 or A.l[i] - A.h[i - 2] < FVG_ADR * adr: continue
        n += 1
        if any(math.isfinite(A.l[j]) and A.l[j] <= A.l[i] for j in range(i + 1, i + 1 + within)): f += 1
    return n, f


def ema50_break_retest_at(H, t, ver=DEFAULT_VERSION):
    """Break-and-retest trend shift (QS 6.6.4, replaces the single-candle U&R reclaim): (1) a displacement bar that closes above the daily 50 EMA from below
    with body_frac of its body above it on delivery z >= dvz - never entered on that bar; (2) the 50 EMA bends flat/up: (EMA50[t]-EMA50[t-3]) / (3 ADR) >=
    bend_min; (3) 2-8 sessions later price tests the EMA50 FROM ABOVE (low within near_adr ADR, close above, pullback VDU <= vdu, DCR >= dcr), and that is the
    first visit. Parameters: BR_PARAMS[ver]."""
    P = BR_PARAMS[ver]
    A = H.adj()
    if t < 60 or not H.ok(t): return None
    e = H.ema(50)
    adr = H.adr_rs(t)
    if adr is None or adr <= 0 or not math.isfinite(e[t]) or (e[t] - e[t - 3]) / (3.0 * adr) < P['bend_min']: return _res(False, version=ver) if adr else None
    dcr = _dcr(A, t)
    vr, vok, _, _ = FT.pullback_vdu(H, t, ok=P['vdu'])
    if dcr is None or dcr < P['dcr'] or not (A.c[t] > e[t]) or not (A.l[t] <= e[t] + P['near_adr'] * adr) or vr is None or vr > P['vdu']: return _res(False, version=ver)
    for k in range(P['window'][0], P['window'][1] + 1):
        b = t - k
        if b < 2 or not (H.ok(b) and H.ok(b - 1) and math.isfinite(A.o[b])): continue
        body = abs(A.c[b] - A.o[b])
        above = max(0.0, A.c[b] - max(A.o[b], e[b])) if A.c[b] > A.o[b] else 0.0
        z = H.dvz(b)
        if not (A.c[b - 1] <= e[b - 1] and A.c[b] > e[b] and body > 0 and above / body >= P['body_frac'] and z is not None and z >= P['dvz']): continue
        if any(A.c[j] <= e[j] for j in range(b + 1, t + 1) if math.isfinite(A.c[j])): continue                    # it must hold above the EMA50 all the way
        inside = [math.isfinite(A.l[j]) and A.l[j] <= e[j] + P['near_adr'] * (H.adr_rs(j) or 0.0) for j in range(b + 1, t + 1)]
        ztc = count_zone_touches(inside, min_gap=OB_TOUCH_MIN_GAP)
        fresh = bool(ztc == 1)
        depleted = bool(ztc >= OB_DEPLETED)
        if depleted:
            return _res(False, version=ver, status='DEPLETED_SUPPORT', zone_touch_count=ztc, touchCount=ztc, fresh_first_touch=False, depleted_support=True, breakSession=H.dates[b], levels=dict(ema50=_r(H.raw(t, e[t]), 2)))
        if not fresh:
            continue
        return _res(True, version=ver, status='FIRST_TOUCH', zone_touch_count=1, touchCount=1, fresh_first_touch=True, depleted_support=False, breakSession=H.dates[b], sessionsSinceBreak=k, breakDvz=_r(z), breakBodyAboveEma=_r(above / body), ema50SlopeBendAdr=_r((e[t] - e[t - 3]) / (3 * adr)),
                    retestDistAdr=_r((A.l[t] - e[t]) / adr), pullbackVdu=_r(vr), dcr=_r(dcr), trigger=_r(H.raw(t, A.h[t]), 2),
                    stop=_r(H.raw(t, min(A.l[t], e[t] - 0.25 * adr)), 2), levels=dict(ema50=_r(H.raw(t, e[t]), 2)))
    return _res(False, version=ver)


def ema50_overhead_ceiling_at(H, t):
    """Two reads of the daily 50 EMA (QS 6.6.3). CEILING: after a washout (RSI2 < 10 or >= 3 down closes) the stock sits under a flat/falling EMA50 that price
    has not touched in the last 5 sessions; that EMA50 is the take-profit ceiling for the bounce. EXTENDED: close more than 3.5 ADR above the EMA50 vetoes a
    breakout chase."""
    A = H.adj()
    if t < 60 or not H.ok(t): return None
    e = H.ema(50)
    adr = H.adr_rs(t)
    if adr is None or adr <= 0 or not math.isfinite(e[t]) or not H.ok(t - 10): return None
    ext = (A.c[t] - e[t]) / adr
    slope = (e[t] - e[t - 10]) / (10.0 * adr)
    r2, consec, _ = FT.connors_rsi2(H, t)
    washout = bool((r2 is not None and r2 < CEIL_RSI2) or (consec is not None and consec >= CEIL_CONSEC))
    below = A.c[t] < e[t]
    untapped = bool(below and not any(math.isfinite(A.h[x]) and A.h[x] >= e[x] for x in range(t - CEIL_UNTAPPED + 1, t + 1)))      # price has stayed away from it
    gap = (e[t] - A.c[t]) / adr
    ceiling = bool(below and washout and slope <= EMA50_FLAT_ADR and untapped and 0.5 <= gap <= CEIL_MAX_ADR)
    extended = bool(ext > CEIL_EXT_ADR)
    return _res(ceiling or extended, ceiling=ceiling, extended=extended, ceilingLevel=_r(H.raw(t, e[t]), 2) if ceiling else None,
                ceilingDistanceAdr=_r(gap) if below else None, extensionAdr=_r(ext), ema50SlopeAdr=_r(slope), washout=washout, rsi2=_r(r2, 1), consecDown=consec)


def _tri_cdf(x, lo, hi, m):
    if x <= lo: return 0.0
    if x >= hi: return 1.0
    if x <= m: return (x - lo) ** 2 / ((hi - lo) * (m - lo))
    return 1.0 - (hi - x) ** 2 / ((hi - lo) * (hi - m))


def volume_profile_at(H, t):
    """ESTIMATED volume profile over the 60 sessions BEFORE t (an observed profile needs minute bars): each day's traded value is spread over [low, high]
    with a triangular density peaked at AVG_PRICE (the exact day VWAP), in 0.25-ADR bins. POC = fullest bin, value area = 70 % of the value around it
    (VAL, VAH), LVN = thin bins inside the value area. Signals: close ACCEPTED above VAH after >= 10 of the prior 15 closes inside the value area; or an
    uptrend pullback that tests the POC from above."""
    A = H.adj()
    if t < VP_N + 5 or not H.ok(t) or H.turn is None: return None
    adr = H.adr_rs(t)
    if adr is None or adr <= 0: return None
    days = []
    for j in range(t - VP_N, t):
        if not H.ok(j) or H.turn[j] is None or not (H.turn[j] > 0): continue
        lo, hi = A.l[j], A.h[j]
        av = H.avg[j] * A.f[j] if (H.avg is not None and H.avg[j] is not None and H.avg[j] > 0) else (A.h[j] + A.l[j] + A.c[j]) / 3.0
        days.append((lo, hi, min(max(av, lo), hi), H.turn[j]))
    if len(days) < VP_N * 0.8: return None
    lo_all, hi_all = min(d[0] for d in days), max(d[1] for d in days)
    bw = VP_BIN_ADR * adr
    nb = int(math.ceil((hi_all - lo_all) / bw)) + 1
    if nb > 600: bw, nb = (hi_all - lo_all) / 599.0, 600
    w = [0.0] * nb
    for lo, hi, m, tv in days:
        if hi <= lo:
            w[min(nb - 1, int((lo - lo_all) / bw))] += tv; continue
        b0, b1 = int((lo - lo_all) / bw), min(nb - 1, int((hi - lo_all) / bw))
        for b in range(b0, b1 + 1):
            e0, e1 = lo_all + b * bw, lo_all + (b + 1) * bw
            w[b] += tv * (_tri_cdf(e1, lo, hi, m) - _tri_cdf(e0, lo, hi, m))
    tot = sum(w)
    if tot <= 0: return None
    poc = max(range(nb), key=lambda b: w[b])
    a, bb, acc = poc, poc, w[poc]
    while acc < VP_AREA * tot and (a > 0 or bb < nb - 1):
        up = w[bb + 1] if bb < nb - 1 else -1.0
        dn = w[a - 1] if a > 0 else -1.0
        if up >= dn: bb += 1; acc += w[bb]
        else: a -= 1; acc += w[a]
    val, vah = lo_all + a * bw, lo_all + (bb + 1) * bw
    pocp = lo_all + (poc + 0.5) * bw
    med = statistics.median([x for x in w[a:bb + 1] if x > 0] or [0.0])
    lvn = [round(H.raw(t, lo_all + (b + 0.5) * bw), 2) for b in range(a, bb + 1) if w[b] <= 0.35 * med][:4]
    inside = sum(1 for j in range(t - VP_INSIDE_WIN, t) if H.ok(j) and val <= A.c[j] <= vah)
    accept = bool(A.c[t] > vah and inside >= VP_INSIDE_DAYS)
    e21, e50 = H.ema(21), H.ema(50)
    up_trend = bool(math.isfinite(e50[t]) and e21[t] > e50[t] and e50[t] > e50[t - 10])
    hi20 = max(A.h[j] for j in range(t - 19, t + 1) if math.isfinite(A.h[j]))
    pb = bool(up_trend and A.l[t] <= pocp + 0.25 * adr and A.c[t] > pocp and (hi20 - A.c[t]) >= 1.5 * adr)
    return _res(accept or pb, estimated=True, poc=_r(H.raw(t, pocp), 2), vah=_r(H.raw(t, vah), 2), val=_r(H.raw(t, val), 2), lvnLevels=lvn,
                valueAreaWidthAdr=_r((vah - val) / adr), pocFromCloseAdr=_r((A.c[t] - pocp) / adr), closesInsideValueArea15=inside, acceptedAboveVah=accept,
                pullbackToPoc=pb, trigger=_r(H.raw(t, A.h[t]), 2) if pb else None, stop=_r(H.raw(t, val), 2) if pb else None,
                note='ESTIMATED from daily turnover spread over each range, peaked at the exact day VWAP; not an observed profile')


# ================================================================= SMC ALIAS + MTF LADDER (EGE_W3 plan s.C)
# A documented alias, NOT a detector and NOT a separate vote: the sweep is the undercut-and-reclaim model the archetypes module already runs
# (archetypes.py UR_PULLBACK, Model 3). It is listed in the output's `aliases` so the name exists without double counting.
ALIASES = {'liquidity_sweep': 'ALIAS of archetypes.py UR_PULLBACK (undercut-and-reclaim, Model 3); not a separate vote'}

MTF_INTRADAY_ABSENT = 'intraday bars not loaded: the 75-minute and 15-minute legs are None until they exist (tf_read.py: 4H / 1H / 15m NOT VISIBLE)'


def mtf_ladder_at(H, t):
    """MTF 5x ladder (plan s.C): weekly close above a rising weekly 20 EMA -> daily close above a rising daily 50 EMA -> 75m 50 EMA -> 15m 50 EMA.
    Evaluated here: the weekly and daily legs. The 75m and 15m legs are None (no intraday bars in the store), so they never count as aligned.
    fired = the weekly and daily legs both hold. None when either leg cannot be computed (short history, bad bar)."""
    if t < 30 or not H.ok(t): return None
    A = H.adj()
    wb, wpart = _weekly(H, t)
    if len(wb) < 22: return None
    k, we, seq = 2.0 / 21.0, None, []
    for b in wb:
        we = b['close'] if we is None else we + k * (b['close'] - we)
        seq.append(we)
    w_above, w_rising = bool(wb[-1]['close'] > seq[-1]), bool(seq[-1] > seq[-2])
    e = H.ema(50)
    if not (math.isfinite(e[t]) and math.isfinite(e[t - 3])): return None
    d_above, d_rising = bool(A.c[t] > e[t]), bool(e[t] > e[t - 3])
    legs = dict(weekly20=dict(above=w_above, rising=w_rising, partial=wpart), daily50=dict(above=d_above, rising=d_rising), m75=None, m15=None)
    return _res(w_above and w_rising and d_above and d_rising, legs=legs, intraday=MTF_INTRADAY_ABSENT)


# ================================================================= MICRO-BURST TELLS
def _fp_t(H, t):
    f = H.fp(t)
    return f if (f is not None and H.ok(t)) else None


def _ls_series(H, t, n=Z_WIN):
    """LS history for the z (non-auction sessions only; an auction close never enters a pre-switch baseline)."""
    out = []
    for j in range(t - n, t + 1):
        f = H.fp(j) if j >= 0 else None
        out.append(f['LS'] if (f is not None and not f.get('auctionClose') and f.get('LS') is not None) else None)
    return out


def t1_late_lift_deliv_at(H, t):
    """T1 LATE_LIFT_DELIV: the close sits >= 1 ADR above the day VWAP (LS), delivery z >= 1 and DCR >= 0.7 - the last half hour lifted price on delivered
    volume. None on an auction-close row (the close is then one auction print, not the last-30-minute VWAP)."""
    f = _fp_t(H, t)
    if f is None: return None
    if f.get('auctionClose'): return None
    ls, dvz, dcr = f.get('LS'), f.get('dvz'), f.get('DCR')
    if ls is None or dvz is None or dcr is None: return None
    fired = ls >= T1_LS_ADR and dvz >= T1_DVZ and dcr >= T1_DCR
    z = None
    if fired:
        s = _ls_series(H, t)
        z = F.zscore(s, len(s) - 1, Z_WIN, 20)
    return _res(fired, lsAdr=_r(ls), lsZ=_r(z), deliveryZ=_r(dvz), dcr=_r(dcr), label='inferred: where the last half hour traded vs the day VWAP, not proof of buying')


def t1b_nav_fix_post_rms_sweep_at(H, t):
    """T1b NAV_FIX_POST_RMS_SWEEP (cash-only rows): (CLOSE-AVG)/ADR >= +0.35 (the 15:00-15:30 NAV window lifted the close above the day VWAP) AND
    (LAST-CLOSE)/ADR >= +0.15 (the final prints sweep above the close after the 15:15 MIS square-off). None on an auction-close row or without LAST_PRICE."""
    f = _fp_t(H, t)
    if f is None or f.get('auctionClose') or H.last is None or H.last[t] is None or H.avg is None or H.avg[t] is None: return None
    adr = H.adr_at(t)
    c, avg, last = H.c[t], H.avg[t], H.last[t]
    if adr is None or not (c > 0 and avg > 0): return None
    nav = ((c - avg) / avg * 100.0) / adr
    sweep = ((last - c) / c * 100.0) / adr
    return _res(nav >= T1B_NAV_ADR and sweep >= T1B_SWEEP_ADR, navWindowLiftAdr=_r(nav), postSweepAdr=_r(sweep), label='inferred from the close, VWAP and last print; not proof of buying')


def t2_washout_absorb_at(H, t):
    """T2 WASHOUT_ABSORB: a down day inside a washout (RSI2 < 10 or >= 3 down closes) with delivery z >= 1.5, ticket z >= 1.2 and a close ABOVE the day VWAP - the
    selling was absorbed. On an auction-close row the Close > AVG_PRICE leg is omitted and `vwapLegChecked` says so."""
    f = _fp_t(H, t)
    if f is None: return None
    dvz, tz, ret = f.get('dvz'), f.get('tz'), f.get('ret')
    if dvz is None or tz is None or ret is None or H.avg is None: return None
    r2, consec, _ = FT.connors_rsi2(H, t)
    washout = bool((r2 is not None and r2 < CEIL_RSI2) or (consec is not None and consec >= CEIL_CONSEC))
    auc = bool(f.get('auctionClose'))
    avg = H.avg[t]
    vwap_ok = True if auc else (avg is not None and H.c[t] > avg)
    if not auc and avg is None: return None
    return _res(ret < 0 and washout and dvz >= T2_DVZ and tz >= T2_TZ and vwap_ok, deliveryZ=_r(dvz), ticketZ=_r(tz), rsi2=_r(r2, 1), consecDown=consec,
                returnAdr=_r(f.get('ret_adr')), vwapLegChecked=not auc, closeVsVwapAdr=None if auc else _r(((H.c[t] - avg) / avg * 100.0) / H.adr_at(t)) if H.adr_at(t) else None)


def t3_coil_tickets_at(H, t, ver=DEFAULT_VERSION):
    """T3 COIL_TICKETS (plan s.C): an NR7 or inside day, 3-day span <= coil3 ADR, ticket z >= tz, delivery z >= dvz and |return| < ret_adr ADR - high
    institutional delivery absorbed inside a micro range. Scored at T+1..T+3. None on an auction-close row (the |return| leg reads the close).
    Parameters: T3_PARAMS[ver]."""
    P = T3_PARAMS[ver]
    f = _fp_t(H, t)
    if f is None or f.get('auctionClose'): return None
    coil, nr4, nr7, inside = FT.compression(H, t)
    dvz, tz, ra = f.get('dvz'), f.get('tz'), f.get('ret_adr')
    if None in (coil, nr7, dvz, tz, ra): return None
    return _res(bool((nr7 or inside) and coil <= P['coil3'] and tz >= P['tz'] and dvz >= P['dvz'] and abs(ra) < P['ret_adr']), version=ver,
                coil3Adr=_r(coil), nr7=bool(nr7), insideDay=bool(inside), ticketZ=_r(tz), deliveryZ=_r(dvz), returnAdr=_r(ra))


def t3_kyle_inverse_at(H, t):
    """T3 KYLE_INVERSE (QS 6.7.3, the same hypothesis with its own thresholds): delivery z >= 1.5 and ticket z >= 1.2 compressed inside a range <= 0.45 ADR
    at a rising 21 or 50 EMA (close above it). None on an auction-close row (the rising-MA leg is read from the close)."""
    A = H.adj()
    f = _fp_t(H, t)
    if f is None or f.get('auctionClose') or t < 55: return None
    dvz, tz = f.get('dvz'), f.get('tz')
    adr = H.adr_rs(t)
    if dvz is None or tz is None or adr is None or adr <= 0: return None
    rng = (A.h[t] - A.l[t]) / adr
    rising = None
    for n in (21, 50):
        e = H.ema(n)
        if e[t] > e[t - 3] and A.c[t] >= e[t]: rising = n; break
    return _res(dvz >= KY_DVZ and tz >= KY_TZ and rng <= KY_RANGE_ADR and rising is not None, deliveryZ=_r(dvz), ticketZ=_r(tz), rangeAdr=_r(rng),
                risingEma=rising, kyleInverse=_r(max(0.0, dvz) / max(0.25, rng)))


def t4_deal_day_at(H, t):
    """T4 DEAL_DAY: today's bulk/block deals net-buy by MF / insurers / FPIs (round-trip rows ignored) and the close is at or above the deal VWAP with DCR >= 0.6.
    Disclosed (the exchange deals file). None when the deals feed is absent."""
    A = H.adj()
    if H.deals is None or not H.ok(t): return None
    d = H.dates[t]
    rows = [x for x in H.deals if x.get('date') == d and x.get('client_class') in T4_CLASSES and not x.get('round_trip') and x.get('value_cr') is not None]
    net = sum((x['value_cr'] if x.get('side') == 'BUY' else -x['value_cr']) for x in rows)
    buys = [x for x in rows if x.get('side') == 'BUY' and x.get('price') and x.get('quantity')]
    q = sum(x['quantity'] for x in buys)
    dvwap = sum(x['price'] * x['quantity'] for x in buys) / q if q else None
    by = {}
    for x in rows: by[x['client_class']] = round(by.get(x['client_class'], 0.0) + (x['value_cr'] if x.get('side') == 'BUY' else -x['value_cr']), 3)
    dcr = _dcr(A, t)
    mdvt = None
    ts = [H.turn[j] for j in range(max(0, t - 20), t) if H.turn is not None and H.turn[j]]
    if len(ts) >= 10: mdvt = statistics.median(ts) / 100.0                    # Rs lakh -> Rs crore
    fired = bool(net > 0 and dvwap and H.c[t] >= dvwap and dcr is not None and dcr >= T4_DCR)
    return _res(fired, netBuyCr=_r(net, 2), netOverMdvt=_r(net / mdvt) if mdvt else None, byClass=by, dealVwap=_r(dvwap, 2), closeVsDealVwapAdr=_r(((H.c[t] - dvwap) / dvwap * 100.0) / H.adr_at(t)) if (dvwap and H.adr_at(t)) else None,
                dcr=_r(dcr), label='disclosed: exchange bulk/block deals')


def _oi_view(H, t):
    """(oi_z, basis_pct, banned) for an F&O stock at t, or None when the stock has no futures series."""
    if H.oi_chg_pct is None or t >= len(H.oi_chg_pct) or H.oi_chg_pct[t] is None: return None
    oz = F.zscore(H.oi_chg_pct, t, Z_WIN, 20)
    b = H.basis_pct[t] if (H.basis_pct is not None and t < len(H.basis_pct)) else None
    ban = H.banned[t] if (H.banned is not None and t < len(H.banned)) else None
    return oz, b, ban


def _prior_dvz_mean(H, t, n=T5_DVZ_DAYS):
    zs = [H.dvz(j) for j in range(t - n, t)]
    zs = [z for z in zs if z is not None]
    return (sum(zs) / len(zs)) if len(zs) >= 3 else None


def t5_short_cover_at(H, t):
    """T5b SHORT_COVER (F&O): return >= +1 ADR with futures OI change z <= -1.5 (shorts leaving), the futures basis compressed or in backwardation (<= +0.15 %),
    after cash delivery z averaged >= 1 over the prior 5 sessions; excluded when the stock is in the F&O ban list (the MWPL >= 95 % proxy; MWPL itself is not in
    any feed). None for a non-F&O stock or without the OI series."""
    v = _oi_view(H, t)
    f = _fp_t(H, t)
    if v is None or f is None or f.get('ret_adr') is None: return None
    oz, basis, ban = v
    pdz = _prior_dvz_mean(H, t)
    if oz is None or basis is None or pdz is None: return None
    fired = bool(f['ret_adr'] >= T5_RET_ADR and oz <= -T5_OI_Z and basis <= T5_BASIS_PCT and pdz >= T5_DVZ and not ban)
    return _res(fired, returnAdr=_r(f['ret_adr']), futOiChangeZ=_r(oz), basisPct=_r(basis), priorCashDvzMean=_r(pdz), banExcluded=bool(ban), banKnown=ban is not None,
                label='inferred from futures open interest and basis')


def t5a_short_build_at(H, t):
    """T5a SHORT_BUILD_INTO_DELIVERY (measure only): futures OI change z >= +1.5, the basis compressing against its own 20 sessions (z <= -0.5), cash delivery z >= 1."""
    v = _oi_view(H, t)
    f = _fp_t(H, t)
    if v is None or f is None or f.get('dvz') is None or H.basis_pct is None: return None
    oz, basis, ban = v
    bz = F.zscore(H.basis_pct, t, 20, 10)
    if oz is None or bz is None: return None
    return _res(bool(oz >= T5_OI_Z and bz <= -0.5 and f['dvz'] >= T5_DVZ and not ban), futOiChangeZ=_r(oz), basisZ=_r(bz), deliveryZ=_r(f['dvz']), banExcluded=bool(ban))


# ================================================================= registry of detectors
DETECTORS = [
    # name, family, base function, fired test (None = the base's own `fired`), plain-English definition
    ('flag', 'classic', flag_at, None, 'A strong pole (3+ ADR in at most 8 sessions on above-normal delivery) followed by a 3-12 session flag at most half as deep as the pole on quiet volume. Trigger: above the flag high.'),
    ('pennant', 'classic', pennant_at, None, 'The same pole followed by 5-12 sessions of lower highs and higher lows whose span shrinks by 40% or more.'),
    ('cup_handle', 'classic', cup_handle_at, None, 'A 30-150 session cup 12-35% deep, then a 5-15 session handle whose low sits in the upper third of the cup on handle volume no heavier than normal (v2). The U-shape and rim-recovery reads are flags, not filters. Trigger: above the rim.'),
    ('inside_cluster', 'classic', inside_cluster_at, None, 'Two inside days in a row (or three of the last five) with today the narrowest range of seven.'),
    ('ma50_pullback', 'classic', ma50_pullback_at, None, 'Pullback to a rising 50 EMA in its determination zone (slope 0.08 ADR/day or more, at most one cross in 20 sessions), weekly trend up, close within 2 ADR above the EMA50 after a 3 ADR pullback, pullback volume at most 0.9 of normal, reclaim candle closing in its top 60% (v2).'),
    ('three_weeks_tight', 'classic', three_weeks_tight_at, None, 'Three weekly closes within 1.5% of each other.'),
    ('gap_go_eod', 'classic', gap_go_eod_at, None, 'Opened half an ADR or more above the prior high, never filled the gap, closed in the top 30% of the range on volume 2 z-scores above normal.'),
    ('breakout_confirmed', 'classic', breakout_confirmed_at, None, 'BO100: skip the breakout bar; fire on the first confirmation bar 1-3 sessions later (hammer, engulfing after a narrow day, held gap-up, first bounce off a rising 10/20/50 EMA) that holds the breakout level.'),
    ('ma_reclaim_after_failed_bo', 'classic', ma_reclaim_after_failed_bo_at, None, 'BO100 A6: a breakout bar failed (closed back under the breakout level or the 20 EMA) and today is the first close back above both, inside 3 sessions of the breakout bar.'),
    ('bos', 'smc', bos_choch_at, lambda r: r.get('kind') == 'BOS', 'Break of structure: first close above the last confirmed swing high while highs and lows were both rising (a breakout; harmful in chop).'),
    ('choch', 'smc', bos_choch_at, lambda r: r.get('kind') == 'CHOCH', 'Change of character: first close above the last LOWER high after lower highs and lower lows - the trend may be turning (the one new hypothesis).'),
    ('choch_down', 'smc', bos_choch_at, lambda r: bool(r.get('bearish')), 'Bearish character change: first close under the last confirmed swing low during an uptrend - a long position structure exit.'),
    ('order_block', 'smc', order_block_at, None, 'Last down candle before a 2+ ADR impulse that broke structure; fires on the FIRST return into the candle zone (touched 3+ times = depleted support, no fire).'),
    ('fvg', 'smc', fvg_at, None, 'Bullish fair-value gap of 0.3+ ADR; fires on the first return into the gap that holds above its bottom.'),
    ('ema50_break_retest', 'smc', ema50_break_retest_at, None, 'Three-step trend shift: a displacement bar closing above the daily 50 EMA from below with at least half its body above it on delivery z 0.5+, the EMA stops falling (flat allowed), then the FIRST retest from above within 0.8 ADR of the EMA50 on volume at most 0.8 of normal, 2-8 sessions later (v2).'),
    ('ema50_overhead_ceiling', 'smc', ema50_overhead_ceiling_at, lambda r: bool(r.get('ceiling')), 'After a washout, the untapped flat/falling daily 50 EMA overhead is the take-profit ceiling for the bounce.'),
    ('ema50_extension_veto', 'smc', ema50_overhead_ceiling_at, lambda r: bool(r.get('extended')), 'Close more than 3.5 ADR above the daily 50 EMA: do not chase a breakout from here.'),
    ('mtf_ladder', 'smc', mtf_ladder_at, None, 'MTF 5x ladder: weekly close above a rising 20 EMA and daily close above a rising 50 EMA. The 75-minute and 15-minute legs are not evaluated (no intraday bars yet).'),
    ('volume_profile', 'smc', volume_profile_at, None,'ESTIMATED 60-session volume profile (point of control, value area): fires when price is accepted above the value area after sitting inside it, or pulls back to the point of control in an uptrend.'),
    ('t1_late_lift_deliv', 'micro', t1_late_lift_deliv_at, None, 'T1: close 1+ ADR above the day VWAP on delivery z 1+ and a close in the top 30% - the last half hour lifted price. Not available for F&O stocks after 3 Aug 2026.'),
    ('t1b_nav_fix_post_rms_sweep', 'micro', t1b_nav_fix_post_rms_sweep_at, None, 'T1b: close 0.35+ ADR over the day VWAP and the last print 0.15+ ADR over the close (NAV-fixing window lift, then a sweep after MIS square-off). Cash-only stocks.'),
    ('t2_washout_absorb', 'micro', t2_washout_absorb_at, None, 'T2: a down day in a washout on heavy delivery (z 1.5+) and big tickets (z 1.2+) that closed above the day VWAP - selling absorbed.'),
    ('t3_coil_tickets', 'micro', t3_coil_tickets_at, None, 'T3: narrow-range or inside day inside a 2.0 ADR three-day span with ticket z 1.2+ and delivery z 1.5+ (v2), and a move under half an ADR.'),
    ('t3_kyle_inverse', 'micro', t3_kyle_inverse_at, None, 'T3 (Kyle inverse): delivery z 1.5+, tickets z 1.2+, range 0.45 ADR or less, sitting on a rising 21 or 50 EMA - volume absorbed with almost no price impact.'),
    ('t4_deal_day', 'micro', t4_deal_day_at, None, 'T4: mutual funds, insurers or FPIs net bought in today\'s bulk/block deals and the close is at or above the deal VWAP in the top 40% of the range.'),
    ('t5_short_cover', 'micro', t5_short_cover_at, None, 'T5b (F&O): up 1+ ADR while futures open interest fell 1.5+ z, basis compressed, after a week of above-normal cash delivery; not banned.'),
    ('t5a_short_build', 'micro', t5a_short_build_at, None, 'T5a (F&O, measure only): futures open interest jumped 1.5+ z with the basis compressing against its own history and cash delivery z 1+.'),
    # PE_FOOTPRINT (2026-11-01): presence (footprint.py, family 'micro') and stage / freshness (stage.py, family 'classic'). All UNTESTED, cut-offs PROVISIONAL.
    ('pe_hv1', 'micro', F.hv1_at, None, "HV1: today's split-adjusted volume is above the highest volume of the prior 250 sessions."),
    ('pe_hve', 'micro', F.hve_at, None, "HVE: today's raw volume is above every raw bhav-store volume before today (all-time max). None when a corporate action sits in the loaded window."),
    ('pe_hvipo', 'micro', F.hvipo_at, None, "HVIPO: today's raw volume is above the listing week's max (first 5 sessions), once that week has closed. Not an IPO = not evaluated."),
    ('pe_volstep50', 'micro', F.volstep50_at, None, 'Average-volume step-up: SMA50 of volume today over SMA50 sixty sessions ago, at 1.5 or more (TraderLion R14).'),
    ('pe_accdist', 'micro', F.accdist_at, None, 'Today is an accumulation day (volume above its prior 30-session SMA, up close, delivery 50 % or more, DCR above 0.5). Output carries the 20-session net delta.'),
    ('pe_vdu_red', 'micro', F.vdu_red_at, None, 'DOC VARIANT (red-candle trigger, doc l.101 / l.757; the Chhirag manual contradicts it, DC-10 / DC-24). Down-day volume over 10 sessions under 0.75 x SMA20 inside a base, ATR10 / ATR50 at or under 0.65.'),
    ('pe_absorb', 'micro', F.absorb_at, None, 'Institutional absorption: delivery z 2+, delivery 50 % or more, ticket z 1.5+, DCR 0.70+, close above AVG_PRICE (F&O auction close keyed auction_close). Small caps need a clean bulk / block check.'),
    ('pe_absorb_doc', 'micro', F.absorb_doc_at, None, 'Doc-threshold absorption on the 20-session quantity z (Deliv_Z = DELIV_QTY vs its 20 prior sessions, Ticket_Z = TTL_TRD_QNTY / NO_OF_TRADES vs 20): Deliv_Z 2+, DELIV_PER 50+, Ticket_Z 1.5+, DCR 0.70+, close above AVG_PRICE.'),
    ('pe_vdu_chhirag', 'micro', F.vdu_chhirag_at, None, 'Chhirag VDU as the manual defines it (CK-055 / CK-083 / CK-085 / CK-087): 5 tight sessions, volume dried up against the stock\'s own 50-session median, closes in the upper half, no heavy poor-close bar in 10 sessions. Colour is not an input.'),
    ('pe_spike_day', 'micro', F.spike_state_at, lambda r: r.get('state') == 'SPIKE_DAY', 'Delivery spike day (delivery z 2+ and delivery 50 % or more). Never an entry.'),
    ('pe_spike_confirm', 'micro', F.spike_state_at, lambda r: r.get('state') == 'CONFIRMED', 'Day-2 confirmation: the session after a spike closes above the spike-day high.'),
    ('pe_iw_friday', 'micro', F.inside_week_friday_at, None, 'Inside-week Friday: a Friday close inside the prior week, on volume under 0.7 x the prior 5-session mean (doc s8.3 row 6).'),
] + ST.STAGE_DETECTORS
DETECTOR_NAMES = tuple(d[0] for d in DETECTORS)
FAMILY = {d[0]: d[1] for d in DETECTORS}
STATE_FEATURES = {'ema50_zone': ema50_zone}


def detect_all(H, t) -> dict:
    """{detector name: result dict or None} at session t. Base functions shared by several detectors run once."""
    cache, out = {}, {}
    for name, fam, fn, test, _ in DETECTORS:
        if fn not in cache:
            try:
                cache[fn] = fn(H, t)
            except Exception as e:  # noqa: BLE001  one bad series never stops the nightly step
                cache[fn] = None
                H._cache.setdefault('errors', []).append(f'{fn.__name__}: {type(e).__name__}: {e}')
        r = cache[fn]
        if r is None: out[name] = None
        elif test is None: out[name] = r
        else:
            v = dict(r); v['fired'] = bool(test(r)); out[name] = v
    return out


def _levels_text(name, r):
    return {k: v for k, v in r.items() if v is not None and k != 'fired'}


# ================================================================= nightly build
LOAD_SESSIONS = 330


def load_last_prices(session, n=3):
    """{session: {sym: LAST_PRICE}} for the last n sessions (the radar Bar does not carry LAST_PRICE; only T1b needs it)."""
    import bhav_store as B
    out = {}
    for d, p in B.sessions(upto=session)[-n:]:
        try: out[d] = {r['sym']: r['last'] for r in B.rows(p) if r.get('last') is not None and r.get('ser') in ('EQ', 'BE')}
        except OSError: continue
    return out


PE_INDEX = 'NIFTY 500'
PE_INDEX_FEED = os.path.join(SAT, 'design', 'data', 'feeds', 'index_history.jsonl')
PE_IPO_CSV = os.path.join(SAT, 'design', 'data', 'ipo_in_year_2026-09-23.csv')


def _jsonl(path):
    out = []
    if not os.path.exists(path):
        return out
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    return out


def _index_closes(dates, session):
    """NIFTY 500 close per session in `dates` (None where the feed has no row). Rows dated after `session` are ignored."""
    by = {}
    for r in _jsonl(PE_INDEX_FEED):
        if r.get('index') == PE_INDEX and r.get('date') and r['date'] <= session and r.get('close') is not None:
            by[r['date']] = float(r['close'])
    return [by.get(d) for d in dates]


def _load_volume_store():
    """Raw TTL_TRD_QNTY store (bhav_store WIDE_DIR volume.dat, dates x symbols) as a dict, or None when the store is absent."""
    import bhav_store as B
    mp, vp = os.path.join(B.WIDE_DIR, 'meta.json'), os.path.join(B.WIDE_DIR, 'volume.dat')
    if not (os.path.exists(mp) and os.path.exists(vp)):
        return None
    with open(mp, encoding='utf-8') as fh:
        meta = json.load(fh)
    n, m = len(meta['dates']), len(meta['symbols'])
    V = np.array(np.memmap(vp, dtype='float64', mode='r', shape=(n, m)))
    cp = os.path.join(B.WIDE_DIR, 'close.dat')
    C = np.array(np.memmap(cp, dtype='float64', mode='r', shape=(n, m))) if os.path.exists(cp) else None
    return dict(V=V, C=C, dates=meta['dates'], pos={d: k for k, d in enumerate(meta['dates'])}, col={s: j for j, s in enumerate(meta['symbols'])})


def _load_listings():
    """{symbol: listing date ISO} from the NSE IPO tracker (dd-mm-yyyy in 'Listed On')."""
    import csv
    out = {}
    if not os.path.exists(PE_IPO_CSV):
        return out
    with open(PE_IPO_CSV, encoding='utf-8', errors='ignore') as fh:
        for r in csv.DictReader(fh):
            sym = (r.get('Symbol') or '').strip().upper()
            try:
                out[sym] = dt.datetime.strptime((r.get('Listed On') or '').strip(), '%d-%m-%Y').date().isoformat()
            except ValueError:
                continue
    return out


def _load_shares():
    """{symbol: shares outstanding in crore} from weights.shares (dated market-cap snapshot). {} with a stderr note when unavailable."""
    try:
        import weights
        return dict(weights.shares())
    except Exception as e:  # noqa: BLE001
        print(f'structure: shares outstanding unavailable ({type(e).__name__}); the small-cap deal check reads MCAP_UNKNOWN', file=sys.stderr)
        return {}


def _store_extras(store, dates, sym, listed):
    """vol_prefix_before: the store's raw volume history restated for scale breaks (split / bonus, the adr.py band; the break ratio is the store's own
    close ratio) in the share count of the last loaded session, as the max before that session. Only the last date is filled; an earlier replay
    date gets None (fail closed). ipo_week: the listing week's raw max and the date it closes (HVIPO, raw)."""
    if store is None or sym not in store['col']:
        return dict(vol_prefix_before=None, ipo_week=None)
    j = store['col'][sym]
    col = store['V'][:, j]
    pref = [None] * len(dates)
    k_last = store['pos'].get(dates[-1]) if dates else None
    if k_last is not None and k_last >= 1 and store.get('C') is not None:
        pref[-1] = F.adjusted_prefix_max(col, F.scale_breaks(store['C'][:, j]), k_last)
    ipo = None
    k0 = store['pos'].get(listed) if listed else None
    if k0 is not None:
        end = k0 + F.PE_HV_WEEK - 1
        week = col[k0:end + 1]
        if end < len(col) and np.isfinite(week).any():
            ipo = dict(listed=listed, end=store['dates'][end], max=float(np.nanmax(week)))
    return dict(vol_prefix_before=pref, ipo_week=ipo)


def _industry_delta(delta, tax):
    """Net accumulation delta summed per industry (tax[sym]['ind']); mean per member included."""
    out = {}
    for s, d in delta.items():
        ind = ((tax or {}).get(s) or {}).get('ind')
        if not ind or ind == '(unmapped)':
            continue
        g = out.setdefault(ind, dict(sum=0, n=0))
        g['sum'] += d
        g['n'] += 1
    for g in out.values():
        g['mean'] = round(g['sum'] / g['n'], 2)
    return out


class Inputs:
    """Everything the detectors need besides the bars, indexed once per run: RS63, LAST_PRICE, and the feed rows public at the cut-off."""
    def __init__(self, ctx, rs=None, with_rs=True):
        import flow as FL
        self.ctx = ctx
        self.dates = ctx.dates
        self.rs = rs
        if self.rs is None:
            self.rs = {}
            if with_rs:
                try:
                    import rs_quality
                    self.rs = rs_quality.build(ctx)['stocks']
                except Exception as e:  # noqa: BLE001
                    print(f'structure: rs_quality unavailable ({e}); the RS63 leg of ma50_pullback is then not checked', file=sys.stderr)
        self.lastp = load_last_prices(ctx.session)
        self.nifty = _index_closes(self.dates, ctx.session)           # PE_FOOTPRINT: stage / RS inputs
        self.store = _load_volume_store()                              # PE_FOOTPRINT: all-time and listing-week volume (raw)
        self.listings = _load_listings()
        self.shares = _load_shares()                                   # crore shares; small-cap test = shares x close
        self.ts = FL.session_end_ts(ctx.session)
        self.feeds = FL.load_feeds(ctx.session, self.ts)
        pos = self.pos = {d: k for k, d in enumerate(ctx.dates)}
        self.fo, self.ban, self.deals_by = {}, {}, {}
        for r in self.feeds['fo_oi']:
            k = pos.get(r.get('date'))
            if k is not None: self.fo.setdefault(r['symbol'], {})[k] = r
        for r in self.feeds['fo_ban']:
            k = pos.get(r.get('trade_date'))
            if k is not None: self.ban.setdefault(r['symbol'], set()).add(k)
        self.ban_cov = {pos[r.get('trade_date')] for r in self.feeds['fo_ban'] if r.get('trade_date') in pos}
        for r in self.feeds['deals']: self.deals_by.setdefault(r['symbol'], []).append(r)

    def _pe_ext(self, s):
        """PE_FOOTPRINT inputs for one symbol (ext keys read by footprint.py / stage.py)."""
        out = dict(nifty500=self.nifty, shares_cr=self.shares.get(s))
        out.update(_store_extras(self.store, self.dates, s, self.listings.get(s)))
        return out

    def hist(self, s) -> SHist:
        N = len(self.dates)
        sd = self.ctx.S[s]
        extra = {}
        if s in self.fo:
            oi, bs = [None] * N, [None] * N
            for k, r in self.fo[s].items(): oi[k], bs[k] = r.get('oi_chg_pct'), r.get('basis_pct')
            extra.update(oi_chg_pct=oi, basis_pct=bs, banned=[(k in self.ban.get(s, ())) if k in self.ban_cov else None for k in range(N)])
        last = [None] * N
        for d, m in self.lastp.items():
            if d in self.pos and s in m: last[self.pos[d]] = m[s]
        q = self.rs.get(s) or {}
        return shist_from_stock(sd, self.dates, last=last, deals=self.deals_by.get(s, []) if self.feeds['deals_ok'] else None, ext=dict(rs63=q.get('rs63'), **self._pe_ext(s)), **extra)


def replay(session, symbols, ctx=None, inputs=None) -> dict:
    """{symbol: {detector: result}} for `symbols` as of `session`, using only what the nightly run of that session would have seen (bars <= session, feed rows
    public by the end of that day). Used for the coverage fixtures (ACUTAAS / HILINFRA / ONESOURCE on 2026-10-26)."""
    import w4c_common as W
    ctx = ctx or W.load_ctx(session, sessions=LOAD_SESSIONS)
    inp = inputs or Inputs(ctx)
    out = {}
    for s in symbols:
        if s not in ctx.S:
            out[s] = None; continue
        out[s] = detect_all(inp.hist(s), ctx.i)
    return out


def build(session=None, out=None, write=True, ctx=None) -> dict:
    """Run every detector on every liquid stock at `session` (latest when None). Returns dict(session, doc, counts, fireRates, ...)."""
    import w4c_common as W
    import flow as FL
    t0 = time.time()
    ctx = ctx or W.load_ctx(session, sessions=LOAD_SESSIONS)
    i = ctx.i
    inp = Inputs(ctx)
    fc = FL.FlowContext(inp.feeds, ctx.session, inp.ts)
    stocks, counts, evaluated, errors = {}, {n: 0 for n in DETECTOR_NAMES}, {n: 0 for n in DETECTOR_NAMES}, {}
    zone_counts = {'TREND': 0, 'CHOP': 0, 'MIXED': 0}
    peDelta = {}                                   # PE_FOOTPRINT: 20-session net accumulation delta per liquid stock
    volRatios = {}                                 # PE_FOOTPRINT r2: raw volume step-up per liquid stock (for the universe median)
    fvg_n = fvg_f = 0
    flow_in = {}
    for s in ctx.liquid:
        H = inp.hist(s)
        res = detect_all(H, i)
        if H._cache.get('errors'): errors[s] = H._cache['errors'][:3]
        vs = res.get('pe_volstep50')
        if vs and vs.get('ratio') is not None:
            volRatios[s] = vs['ratio']
        acc = res.get('pe_accdist')
        if acc and acc.get('delta20') is not None:
            peDelta[s] = acc['delta20']
        fired = {}
        for name, r in res.items():
            if r is None: continue
            evaluated[name] += 1
            if r.get('fired'):
                counts[name] += 1
                fired[name] = _levels_text(name, r)
        z = ema50_zone(H, i)
        if z: zone_counts[z['state']] += 1
        nn, ff = fvg_fill_stats(H, i)
        fvg_n += nn; fvg_f += ff
        flow_in[s] = (H, i, res.get('t5_short_cover'))
        stocks[s] = dict(fired=fired)
    flows = FL.scores_for(fc, flow_in)
    flow_counts = {k: 0 for k in FL.SCORE_NAMES}
    for s, fl in flows.items():
        hot = {k: v for k, v in fl.items() if v and v.get('fired')}
        for k in hot: flow_counts[k] += 1
        if hot: stocks[s]['flow'] = hot
    pct, pctFired = F.volstep_pct(volRatios)
    for s_ in pctFired:
        stocks[s_]['fired']['pe_volstep50_pct'] = dict(pct=round(pct[s_], 2), ratio=round(volRatios[s_], 3))
    counts['pe_volstep50_pct'] = len(pctFired)
    evaluated['pe_volstep50_pct'] = len(volRatios)
    n = len(ctx.liquid)
    rates = {k: round(v / n, 4) if n else None for k, v in {**counts, **{'flow:' + k: v for k, v in flow_counts.items()}}.items()}
    loose = sorted(k for k, v in rates.items() if v is not None and v > LOOSE_RATE)
    kept = {s: v for s, v in stocks.items() if v['fired'] or v.get('flow')}
    defs = {d[0]: d[4] + NOTE_UNTESTED for d in DETECTORS}
    defs.update({k: FL.DEFS[k] for k in FL.SCORE_NAMES})
    defs['liquidity_sweep'] = ALIASES['liquidity_sweep'] + NOTE_UNTESTED
    defs['pe_volstep50_pct'] = 'Raw step-up ratio of 1.5 or more AND in the top 10 % of the liquid universe that session (cross-sectional percentile >= 90, strict ranking; ties do not promote). Removes the market-wide volume step after a flush.' + NOTE_UNTESTED
    flow_absent = {k: FL.absent_reason(inp.feeds, k) for k in FL.FEED_SCORES}
    flow_absent = {k: v for k, v in flow_absent.items() if v}
    doc = dict(schema=SCHEMA, session=ctx.session, generated=W.now_iso(),
               status='UNTESTED - no backtest, no tuning; every cut-off is a PROVISIONAL constant in web/tools/structure.py and flow.py',
               universe=dict(n=n, rule='20d median turnover >= Rs 1 Cr, not an ETF or fund-like, a bar on the session (w4c_common liquid universe)'),
               units="distances in ADR units of the stock; volume / delivery / tickets as z against the stock's own prior 60 sessions; no universe rank inside a detector",
               feedsAsOf=inp.feeds['asof'], counts=counts, evaluated=evaluated, fireRates=rates, tooLoose=loose, flowCounts=flow_counts,
               states=dict(ema50Zone=zone_counts, fvgFill=dict(gaps=fvg_n, enteredWithin10=fvg_f, rate=round(fvg_f / fvg_n, 3) if fvg_n else None,
                                                                 note="the stock's own gaps of the last 250 sessions; a statistic, not a trade")),
               aliases=ALIASES, flowAbsent=flow_absent, mtfIntraday=MTF_INTRADAY_ABSENT, errors=errors, defs=defs,
               peDelta20=peDelta, industryDelta20=_industry_delta(peDelta, ctx.tax), stocks=kept)
    size = W.write_json(out or OUT, doc) if write else 0
    return dict(session=ctx.session, n=n, counts=counts, evaluated=evaluated, fireRates=rates, flowCounts=flow_counts, tooLoose=loose, bytes=size,
                seconds=round(time.time() - t0, 1), doc=doc, errors=errors)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Structure + microstructure detectors (UNTESTED)')
    ap.add_argument('--session', help='YYYY-MM-DD (default: latest)'); ap.add_argument('--upto', help='alias of --session (refresh_all convention)')
    ap.add_argument('--out', default=OUT); ap.add_argument('--no-write', action='store_true')
    a = ap.parse_args(argv)
    try:
        res = build(a.session or a.upto, a.out, write=not a.no_write)
    except RuntimeError as e:
        print(f'structure: {e}', file=sys.stderr); return 1
    n = res['n']
    print(f"session {res['session']}: {n} liquid stocks, {res['bytes'] / 1e3:.0f} KB, {res['seconds']}s")
    print('fires (fired / evaluated / universe):')
    for k, v in res['counts'].items():
        print(f"  {k:28s} {v:5d} / {res['evaluated'][k]:5d} / {n}  {100.0 * v / n if n else 0:5.1f}%")
    for k, v in res['flowCounts'].items():
        print(f"  flow:{k:23s} {v:5d} / {n}  {100.0 * v / n if n else 0:5.1f}%")
    if res['tooLoose']: print('TOO LOOSE (> 20% of the universe):', ', '.join(res['tooLoose']))
    if res['errors']: print('detector errors on', len(res['errors']), 'stocks, e.g.', next(iter(res['errors'].items())))
    return 0


if __name__ == '__main__':
    sys.exit(main())

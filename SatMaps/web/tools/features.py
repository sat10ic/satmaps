"""Per-stock behaviour features at the latest session (doc 1 gaps: DDR20, wick noise, IBOR, step asymmetry, compression, pullback VDU,
pocket pivot, burst days, RS acceleration, round-trip rate, effort vs result).

  web/public/data/features.json   {schema, session, generated, universe, defs, stocks: {SYM: {...}}}

Every feature is UNTESTED: nothing here is an edge claim, no cut-off was tuned, no backtest was run. Past data only: every value at
session i reads rows <= i (the breakout forward window of the round-trip rate is cut at i). None = not computable, never 0.

REUSED, NOT COPIED
  loader / universe / ADR / footprint  w4c_common.load_ctx (cluster_radar StockData over footprint.py + adr.py): ADR is adr.adr20_pct via StockData.adr
  market return (DDR20)                regime.py: the W3 IDX (daily median return of the liquid non-ETF universe, clipped +/-20%),
                                       taken from regime.panel + regime._core on the memmap frames. Falls back to the radar's market-median return
                                       (recorded in `marketSource`) only if the frames are not current to the session.
  RS5 / RS21 / RS63 percentiles        rs_quality.build(ctx) (one implementation; ranks inside the liquid universe)
  volume z-score                       footprint.zscore over ln(volume), footprint.ABS_Z as the cut-off

Run (from SatMaps):  <python> web/tools/features.py [--session YYYY-MM-DD] [--out PATH] [--no-write]
"""
from __future__ import annotations

import argparse
import math
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
WEB = os.path.dirname(HERE)
OUT = os.path.join(WEB, 'public', 'data', 'features.json')
import builtins
if not hasattr(builtins, 'DATA'):
    builtins.DATA = os.path.join(WEB, 'public', 'data')

import footprint as F  # noqa: E402  zscore + ABS_Z (the one implementation)

SCHEMA = 1

# ---------------------------------------------------------------- PROVISIONAL constants - untested
DDR_MKT_THRESHOLD = -0.5     # PROVISIONAL - untested: a "down market day" = market median return below this percent
DDR_DAYS = 20                # PROVISIONAL - untested: the most recent N such days are used
DDR_LOOKBACK = 250           # PROVISIONAL - untested: how far back (sessions) the down days are searched
DDR_MIN_DAYS = 5             # PROVISIONAL - untested: fewer down days than this -> None
BARS_20 = 20                 # PROVISIONAL - untested: the 20-bar window of wick noise, IBOR, step asymmetry
MIN_VALID_20 = 16            # PROVISIONAL - untested: valid bars needed inside a 20-bar window (80%)
WICK_PULLBACK_ONLY = 0.70    # PROVISIONAL - untested: doc 1 s3B
COIL_NR_SHORT, COIL_NR_LONG = 4, 7     # NR4 / NR7 windows
VDU_PULLBACK_MAX = 10        # PROVISIONAL - untested: pullback window cap in sessions
VDU_HIGH_LOOKBACK = 20       # PROVISIONAL - untested: "20-day high"
VDU_MEDIAN_WINDOW = 50       # PROVISIONAL - untested: 50-day median volume
VDU_MIN_VOL_OBS = 40         # PROVISIONAL - untested
VDU_OK = 0.65                # PROVISIONAL - untested: doc 1 s5B
PP_DCR = 0.65                # PROVISIONAL - untested: doc 1 s5A
PP_LOOKBACK = 10             # PROVISIONAL - untested
PP_COUNT_WINDOW = 20         # PROVISIONAL - untested
BURST_LOOKBACK = 250         # PROVISIONAL - untested
BURST_EMA = 10               # PROVISIONAL - untested
BURST_HIGH = 20              # PROVISIONAL - untested
BURST_MIN_RUNS = 3           # PROVISIONAL - untested: fewer qualifying impulses -> None
RT_LOOKBACK = 250            # PROVISIONAL - untested
RT_HIGH = 20                 # PROVISIONAL - untested: breakout = close above the prior 20-session high
RT_FWD = 5                   # PROVISIONAL - untested
RT_REACH_ADR = 0.7           # PROVISIONAL - untested
RT_MIN_BREAKOUTS = 3         # PROVISIONAL - untested: fewer breakouts -> rate None
ABS_VOL_Z = F.ABS_Z          # footprint.py's own volume/delivery z cut-off (1.5)
FLOAT_DAYS = 5               # wave 2d: window (sessions) of traded value behind float velocity
FLOAT_PROXY_FRAC = 0.35      # PROVISIONAL - untested: the brief's free-float proxy, 0.35 x market cap, used when no holding-pattern float exists
ABS_RET_ADR = 0.3            # PROVISIONAL - untested: |return| <= this many ADR (footprint's class uses 0.5; this feature uses the brief's 0.3)
# Wave 4 quant constants
CLENOW_N = 63                # PROVISIONAL - untested: lookback sessions for exponential regression
CLENOW_MIN_VALID = 50        # PROVISIONAL - untested: valid adjusted close bars required (spec 6.1)
FIP_N = 63                   # PROVISIONAL - untested: lookback sessions for frog-in-the-pan (spec 6.2)
FIP_MIN_VALID = 50           # PROVISIONAL - untested: valid daily return bars required
MAX20_N = 20                 # PROVISIONAL - untested: lookback sessions for MAX20 and IVOL20 (spec 6.3)
MAX20_MIN_VALID = 16         # PROVISIONAL - untested: valid paired sessions required (80%)
RSI2_PERIOD = 2              # PROVISIONAL - untested: 2-period Wilder RSI (spec 6.4)
CONSEC_DOWN_MAX = 10         # PROVISIONAL - untested: cap for consecutive down closes (spec 6.4)
BANDY_ADR_FRAC = 0.80        # PROVISIONAL - untested: Bandy ATR stretch multiplier (spec 6.4)
ER_STOCK_N = 15              # PROVISIONAL - untested: Kaufman 15-session efficiency ratio window (spec 3.1)
STRETCH_SPAN = 10            # PROVISIONAL - untested: EMA span of the Bandy stretch (EGE_W3, QS 6.4 / study_washout_w5a stretchEma10Adr)
STRETCH_MIN_BARS = 20        # PROVISIONAL - untested: valid adjusted closes needed for the EMA10


# ---------------------------------------------------------------- history container
class Hist:
    """Session-aligned lists for one symbol. None = no print that session. `ret` is the daily percent return from the bar's own previous
    close (None on a scale break / missing previous close); `a` the corporate-action-adjusted close chain (defaults to raw close);
    `adr` a callable j -> ADR20 percent at session j (reads bars <= j only), or None."""
    __slots__ = ('o', 'h', 'l', 'c', 'v', 'ret', 'a', 'adr', 'n', '_adr', 'turn')

    def __init__(self, o, h, l, c, v, ret, a=None, adr=None, turn=None):
        self.o, self.h, self.l, self.c, self.v, self.ret = o, h, l, c, v, ret
        self.turn = turn      # traded value per session in Rs lakh (bhavcopy TURNOVER_LACS); None = not carried
        self.a = a if a is not None else c
        self.n = len(c)
        self.adr = adr
        self._adr = {}

    def present(self, j):
        if j < 0 or j >= self.n: return False
        h, l, c = self.h[j], self.l[j], self.c[j]
        return h is not None and l is not None and c is not None and c > 0 and l > 0 and h >= l

    def adr_at(self, j):
        if self.adr is None: return None
        if j not in self._adr:
            x = self.adr(j)
            self._adr[j] = x if (x is not None and x > 0) else None
        return self._adr[j]

    def dcr(self, j):
        """Daily closing range (c-l)/(h-l); None when the bar is missing or has no range."""
        if not self.present(j): return None
        rg = self.h[j] - self.l[j]
        return (self.c[j] - self.l[j]) / rg if rg > 0 else None


def hist_from_stock(sd) -> Hist:
    """Hist from a cluster_radar.StockData."""
    bars = sd.bars
    g = lambda f: [getattr(b, f) if b is not None else None for b in bars]
    return Hist(g('o'), g('h'), g('l'), g('c'), g('qty'), list(sd.ret), a=sd.chain()[0], adr=sd.adr, turn=g('turn'))


def _med(xs):
    return statistics.median(xs) if xs else None


# ---------------------------------------------------------------- features (pure; each reads rows <= i only)
def ddr20(H, i, mkt, thr=DDR_MKT_THRESHOLD, n=DDR_DAYS, lookback=DDR_LOOKBACK, min_days=DDR_MIN_DAYS):
    """Down-day resilience over the most recent `n` sessions (searched back `lookback`) whose market return (percent) was below `thr`:
    (mean stock excess return = stock ret - market ret, mean DCR, days used). (None, None, days) with fewer than `min_days` usable days."""
    ex, dc = [], []
    for j in range(i, max(-1, i - lookback), -1):
        if len(ex) >= n: break
        m = mkt[j] if (mkt is not None and j < len(mkt)) else None
        if m is None or not (m < thr): continue
        x, d = H.ret[j], H.dcr(j)
        if x is None or d is None: continue
        ex.append(x - m); dc.append(d)
    if len(ex) < min_days: return None, None, len(ex)
    return sum(ex) / len(ex), sum(dc) / len(dc), len(ex)


def wick_noise(H, i, n=BARS_20, min_valid=MIN_VALID_20):
    """Median over the last n bars of (upper wick + lower wick) / range = ((h-l) - |c-o|) / (h-l). None with fewer than min_valid usable bars."""
    xs = []
    for j in range(i - n + 1, i + 1):
        if not H.present(j) or H.o[j] is None or H.h[j] <= H.l[j]: continue
        rg = H.h[j] - H.l[j]
        xs.append((rg - abs(H.c[j] - H.o[j])) / rg)
    return _med(xs) if len(xs) >= min_valid else None


def ibor(H, i, n=BARS_20, min_valid=MIN_VALID_20):
    """Mean bar-overlap ratio over the last n bars: overlap of today's and yesterday's high-low ranges / their union.
    A pair with a missing bar, a scale break (ret None) or a zero union is skipped. None with fewer than min_valid pairs."""
    xs = []
    for t in range(i - n + 1, i + 1):
        if t < 1 or not H.present(t) or not H.present(t - 1) or H.ret[t] is None: continue
        union = max(H.h[t], H.h[t - 1]) - min(H.l[t], H.l[t - 1])
        if union <= 0: continue
        xs.append(max(0.0, min(H.h[t], H.h[t - 1]) - max(H.l[t], H.l[t - 1])) / union)
    return sum(xs) / len(xs) if len(xs) >= min_valid else None


def step_asymmetry(H, i, n=BARS_20):
    """Mean up-day move / mean down-day move over the last n bars, in ADR units (daily % return / today's ADR%).
    (ratio, up move ADR, down move ADR (positive), up days, down days). Ratio None without at least one up and one down day or without ADR."""
    adr = H.adr_at(i)
    ups, dns = [], []
    for j in range(i - n + 1, i + 1):
        x = H.ret[j] if 0 <= j < H.n else None
        if x is None or not H.present(j): continue
        if x > 0: ups.append(x)
        elif x < 0: dns.append(-x)
    if adr is None or not ups or not dns: return None, None, None, len(ups), len(dns)
    mu, md = sum(ups) / len(ups) / adr, sum(dns) / len(dns) / adr
    return mu / md, mu, md, len(ups), len(dns)


def compression(H, i):
    """(coil3, nr4, nr7, inside): 3-day high-low span / (close x ADR) = span% in ADR units; NR4 / NR7 = today's range strictly the
    narrowest of the last 4 / 7 bars; inside = today's high below and low above yesterday's. Each None when its bars or ADR are missing."""
    adr = H.adr_at(i)
    coil = None
    if adr is not None and all(H.present(j) for j in (i, i - 1, i - 2)):
        span = max(H.h[j] for j in (i, i - 1, i - 2)) - min(H.l[j] for j in (i, i - 1, i - 2))
        coil = span / H.c[i] * 100.0 / adr

    def nr(k):
        if not all(H.present(j) for j in range(i - k + 1, i + 1)): return None
        rg = [H.h[j] - H.l[j] for j in range(i - k + 1, i + 1)]
        return all(rg[-1] < x for x in rg[:-1])
    inside = None
    if H.present(i) and H.present(i - 1) and H.ret[i] is not None:
        inside = bool(H.h[i] < H.h[i - 1] and H.l[i] > H.l[i - 1])
    return coil, nr(COIL_NR_SHORT), nr(COIL_NR_LONG), inside


def _is_high(H, t, look):
    """High of session t is the highest high of sessions t-look+1..t (all present)."""
    if t - look + 1 < 0 or not all(H.present(j) for j in range(t - look + 1, t + 1)): return False
    return H.h[t] >= max(H.h[j] for j in range(t - look + 1, t + 1))


def pullback_vdu(H, i, look=VDU_HIGH_LOOKBACK, cap=VDU_PULLBACK_MAX, win=VDU_MEDIAN_WINDOW, ok=VDU_OK):
    """Median volume on RED days (close below the previous close) of the current pullback / the 50-session median volume.
    Pullback = sessions after the latest 20-session high, at most `cap` sessions. (ratio, vduOk, red days, pullback days);
    ratio and vduOk are None when there are no red days (or no volume baseline)."""
    start = i - cap + 1
    for t in range(i, i - cap, -1):
        if _is_high(H, t, look):
            start = t + 1
            break
    start = max(start, 0)
    days = max(0, i - start + 1)
    reds = [H.v[j] for j in range(start, i + 1) if H.ret[j] is not None and H.ret[j] < 0 and H.v[j] is not None and H.v[j] > 0]
    base = [H.v[j] for j in range(i - win + 1, i + 1) if 0 <= j < H.n and H.v[j] is not None and H.v[j] > 0]
    if not reds or len(base) < VDU_MIN_VOL_OBS: return None, None, len(reds), days
    mb = _med(base)
    ratio = _med(reds) / mb
    return ratio, bool(ratio <= ok), len(reds), days


def pocket_pivot_at(H, t, dcr_min=PP_DCR, look=PP_LOOKBACK):
    """True / False / None. Up day, DCR >= dcr_min and volume above the largest down-day volume of the prior `look` sessions.
    A day that is not an up day or fails the DCR test is False; None when a pass-through day has no prior down-day volume to beat or lacks volume."""
    x, d = (H.ret[t] if 0 <= t < H.n else None), H.dcr(t)
    if x is None or d is None: return None
    if x <= 0 or d < dcr_min: return False
    if H.v[t] is None: return None
    dv = [H.v[j] for j in range(t - look, t) if j >= 0 and H.ret[j] is not None and H.ret[j] < 0 and H.v[j] is not None]
    if not dv: return None
    return bool(H.v[t] > max(dv))


def pocket_pivot_count(H, i, n=PP_COUNT_WINDOW):
    """Number of pocket-pivot sessions in the last n sessions; None when no session in the window could be evaluated."""
    res = [pocket_pivot_at(H, t) for t in range(i - n + 1, i + 1)]
    ev = [r for r in res if r is not None]
    return sum(ev) if ev else None


def burst_days(H, i, lookback=BURST_LOOKBACK, span=BURST_EMA, high=BURST_HIGH, min_runs=BURST_MIN_RUNS):
    """Median impulse length in sessions over the last `lookback` sessions. A run is consecutive closes above a rising EMA(span) of the
    adjusted close. A run is an impulse when its peak close (the highest close inside the run) is a `high`-session closing high; its
    length counts from the first session of the run to that peak, inclusive (the sessions the stock spent running before it topped).
    Excluded: a run still open at session i (its peak is not yet known), a run that began before the window, and the first `span`
    sessions of EMA warm-up. (median, impulses). Median None with fewer than `min_runs` impulses.
    (Reading the brief literally - the LAST day of the run must be the 20-day high - qualified only about 4% of runs on 2026-10-23.)"""
    a, k = H.a, 2.0 / (span + 1)
    first = next((j for j in range(0, i + 1) if H.present(j) and a[j]), None)
    if first is None: return None, 0
    ema = [None] * (i + 1)
    e = None
    for j in range(first, i + 1):
        if H.present(j) and a[j]:
            e = a[j] if e is None else e + k * (a[j] - e)
        ema[j] = e
    cond = [False] * (i + 1)
    for j in range(first + span, i + 1):
        cond[j] = bool(H.present(j) and ema[j - 1] is not None and a[j] > ema[j] and ema[j] > ema[j - 1])
    lo = max(0, i - lookback + 1)
    lens, j = [], lo
    if lo > 0 and cond[lo]:                            # a run that began before the window: skip it whole
        while j <= i and cond[j]: j += 1
    while j <= i:
        if not cond[j]:
            j += 1
            continue
        st = j
        while j <= i and cond[j]: j += 1
        if j > i: break                                # still open at session i
        pk = max(range(st, j), key=lambda x: a[x])     # first session of the run's highest close
        w = [a[x] for x in range(max(0, pk - high + 1), pk + 1) if H.present(x) and a[x]]
        if pk - high + 1 >= 0 and len(w) >= high - 5 and a[pk] >= max(w):
            lens.append(pk - st + 1)
    return (_med(lens) if len(lens) >= min_runs else None), len(lens)


def round_trip(H, i, lookback=RT_LOOKBACK, hi=RT_HIGH, fwd=RT_FWD, reach=RT_REACH_ADR, min_breakouts=RT_MIN_BREAKOUTS):
    """Share of 20-session-high breakouts (close above the prior `hi` sessions' highest high) over the last `lookback` sessions that,
    within the next `fwd` sessions, reached +`reach` ADR (a high at or above close x (1 + reach x ADR%)) and then, on a LATER session,
    closed below the breakout day's low. Only breakouts whose full forward window is already in the past count. A breakout whose
    window holds a missing bar or a scale break is skipped. (rate, breakouts, round trips); rate None with fewer than min_breakouts."""
    nb = nr = 0
    for j in range(max(hi, i - lookback + 1), i - fwd + 1):
        if not H.present(j - hi) or not all(H.present(x) and H.ret[x] is not None for x in range(j - hi + 1, j + fwd + 1)): continue
        ph = max(H.h[x] for x in range(j - hi, j))
        if not H.c[j] > ph: continue
        adr = H.adr_at(j)
        if adr is None: continue
        nb += 1
        target = H.c[j] * (1.0 + reach * adr / 100.0)
        k1 = next((x for x in range(j + 1, j + fwd + 1) if H.h[x] >= target), None)
        if k1 is not None and any(H.c[x] < H.l[j] for x in range(k1 + 1, j + fwd + 1)): nr += 1
    return (nr / nb if nb >= min_breakouts else None), nb, nr


def rs_flags(rs5, rs21, rs63):
    """(accelerating, decelerating): rs5 > rs21 > rs63 and the reverse (percentiles). Both None when any input is None."""
    if rs5 is None or rs21 is None or rs63 is None: return None, None
    return bool(rs5 > rs21 > rs63), bool(rs5 < rs21 < rs63)


def effort_result(H, i, lnv=None):
    """(volume z-score of today vs the prior 60 sessions via footprint.zscore on ln(volume), return in ADR, absorption flag).
    Absorption = z >= footprint.ABS_Z and |return| <= ABS_RET_ADR ADR. Flag None when the z-score or the ADR return is missing."""
    if lnv is None: lnv = [math.log(v) if (v is not None and v > 0) else None for v in H.v[:i + 1]]
    # the 60-session volume normal skips special-session bars (Muhurat etc.): masked_zscore, same as footprint
    _dates = list(getattr(H, 'dates', None) or [])[:i + 1]
    _special = [F.is_special_bar(d) for d in _dates] if len(_dates) == len(lnv[:i + 1]) else [False] * len(lnv[:i + 1])
    z = F.masked_zscore(lnv[:i + 1], _special, i) if H.present(i) else None
    adr = H.adr_at(i)
    ra = H.ret[i] / adr if (H.ret[i] is not None and adr is not None) else None
    flag = None if (z is None or ra is None) else bool(z >= ABS_VOL_Z and abs(ra) <= ABS_RET_ADR)
    return z, ra, flag


def float_velocity(H, i, shares_cr=None, float_frac=None, days=FLOAT_DAYS):
    """(market cap in Rs crore, float velocity, basis). Velocity = traded value of the last `days` sessions / estimated free-float value.
    Market cap = real shares outstanding (crore, from weights.shares: the dated market-cap snapshot / that day's close) x today's close; with no
    shares the cap, the velocity and the basis are UNAVAILABLE (never invented). Float value = float_frac x cap: a holding-pattern float
    (non-promoter share, design/data/float_cohort.json) -> basis HOLDING_DATA; otherwise the 0.35 x cap proxy -> basis PROXY_35PCT.
    None velocity also when any of the `days` sessions has no traded value."""
    c = H.c[i] if 0 <= i < H.n else None
    if not shares_cr or shares_cr <= 0 or c is None or c <= 0: return None, None, 'UNAVAILABLE'
    cap = shares_cr * c
    frac, basis = (float_frac, 'HOLDING_DATA') if (float_frac is not None and 0 < float_frac <= 1) else (FLOAT_PROXY_FRAC, 'PROXY_35PCT')
    t = H.turn
    if t is None or i - days + 1 < 0: return cap, None, basis
    win = t[i - days + 1:i + 1]
    if len(win) < days or any(x is None or x < 0 for x in win): return cap, None, basis
    return cap, (sum(win) / 100.0) / (frac * cap), basis


# ---------------------------------------------------------------- Wave 4 quant features (spec 2.2, 3.1, 6.1-6.4)
def clenow_trend(H, i, n=CLENOW_N, min_valid=CLENOW_MIN_VALID):
    """Andreas Clenow's volatility-adjusted exponential regression (spec 6.1):
    annualized OLS slope of ln(adjusted close) over n sessions * R^2.
    Slope is annualized by * 252 * 100. Returns clenowSlopeR2, or None if fewer than min_valid bars."""
    start = i - n + 1
    pts = []
    for t in range(max(0, start), i + 1):
        if H.present(t) and H.a[t] is not None and H.a[t] > 0:
            k = t - start
            pts.append((k, math.log(H.a[t])))
    if len(pts) < min_valid:
        return None
    N = len(pts)
    mk = sum(p[0] for p in pts) / N
    my = sum(p[1] for p in pts) / N
    cov_ky = sum((p[0] - mk) * (p[1] - my) for p in pts)
    var_k = sum((p[0] - mk) ** 2 for p in pts)
    var_y = sum((p[1] - my) ** 2 for p in pts)
    if var_k <= 1e-12:
        return None
    slope = cov_ky / var_k
    if var_y <= 1e-12:
        r2 = 0.0
    else:
        r2 = max(0.0, min(1.0, (cov_ky * cov_ky) / (var_k * var_y)))
    return (slope * 252.0 * 100.0) * r2


def fip(H, i, n=FIP_N, min_valid=FIP_MIN_VALID):
    """Wesley Gray & Jack Vogel Frog-in-the-Pan score (spec 6.2):
    returns (fip63, smoothUpShare, top3Concentration).
    fip63 = sign(ret63) * (neg_days - pos_days) / valid_days
    smoothUpShare = pos_days / valid_days
    top3Concentration = sum(top 3 positive daily returns) / ret63 if ret63 > 0 else None
    Returns (None, None, None) with fewer than min_valid bars."""
    rets = []
    for t in range(max(0, i - n + 1), i + 1):
        if H.present(t) and H.ret[t] is not None:
            rets.append(H.ret[t])
    if len(rets) < min_valid:
        return None, None, None
    valid_days = len(rets)
    pos_days = sum(1 for r in rets if r > 0)
    neg_days = sum(1 for r in rets if r < 0)
    p = 1.0
    for r in rets:
        p *= (1.0 + r / 100.0)
    ret63 = (p - 1.0) * 100.0
    if ret63 > 0:
        sign_ret = 1.0
    elif ret63 < 0:
        sign_ret = -1.0
    else:
        sign_ret = 0.0
    fip63 = sign_ret * (neg_days - pos_days) / valid_days
    smooth_up = pos_days / valid_days
    if ret63 > 0:
        pos_rets = [r for r in rets if r > 0]
        top3 = sorted(pos_rets, reverse=True)[:3]
        top3_conc = sum(top3) / ret63
    else:
        top3_conc = None
    return fip63, smooth_up, top3_conc


def max20_ivol(H, i, mkt, n=MAX20_N, min_valid=MAX20_MIN_VALID):
    """Prof. Valeed Ansari's MAX20 & IVOL20 (spec 6.3):
    max20Adr: max single-day return in the 20-bar window / ADR% (needs >= min_valid bars and ADR).
    ivol20: standard deviation of residuals r_stock - (alpha + beta * r_mkt) over 20 bars (needs >= min_valid paired bars).
    Returns (max20Adr, ivol20)."""
    rets = []
    pairs = []
    start = max(0, i - n + 1)
    for t in range(start, i + 1):
        if H.present(t) and H.ret[t] is not None:
            rets.append(H.ret[t])
            if mkt is not None and 0 <= t < len(mkt) and mkt[t] is not None and math.isfinite(mkt[t]):
                pairs.append((H.ret[t], mkt[t]))
    adr = H.adr_at(i)
    max20_adr = (max(rets) / adr) if (len(rets) >= min_valid and adr is not None and adr > 0) else None
    ivol = None
    if len(pairs) >= min_valid:
        N = len(pairs)
        s_vals = [p[0] for p in pairs]
        m_vals = [p[1] for p in pairs]
        ms = sum(s_vals) / N
        mm = sum(m_vals) / N
        vm = sum((m - mm) ** 2 for m in m_vals)
        if vm <= 1e-12:
            resids = [s - ms for s in s_vals]
        else:
            beta = sum((s - ms) * (m - mm) for s, m in pairs) / vm
            alpha = ms - beta * mm
            resids = [s - (alpha + beta * m) for s, m in pairs]
        ivol = statistics.stdev(resids)
    return max20_adr, ivol


def connors_rsi2(H, i, period=RSI2_PERIOD, max_consec=CONSEC_DOWN_MAX, bandy_frac=BANDY_ADR_FRAC):
    """Larry Connors 2-period Wilder RSI & Bandy stretch (spec 6.4):
    returns (rsi2, consecDown, bandyLimitPrice).
    rsi2: 2-period Wilder RSI on adjusted closes H.a[:i+1] (0..100).
    consecDown: count of consecutive down closes ending at i (0..10; None if bar missing).
    bandyLimitPrice: round(H.c[i] * (1.0 - 0.80 * adr / 100.0), 2)."""
    prices = [H.a[t] for t in range(0, i + 1) if H.present(t) and H.a[t] is not None and H.a[t] > 0]
    rsi2 = None
    if len(prices) >= period + 1:
        u_init = max(prices[1] - prices[0], 0.0)
        d_init = max(prices[0] - prices[1], 0.0)
        u_init2 = max(prices[2] - prices[1], 0.0)
        d_init2 = max(prices[1] - prices[2], 0.0)
        avg_gain = (u_init + u_init2) / float(period)
        avg_loss = (d_init + d_init2) / float(period)
        for t in range(3, len(prices)):
            diff = prices[t] - prices[t - 1]
            u = max(diff, 0.0)
            d = max(-diff, 0.0)
            avg_gain = (avg_gain * (period - 1) + u) / float(period)
            avg_loss = (avg_loss * (period - 1) + d) / float(period)
        if avg_loss <= 1e-12:
            rsi2 = 100.0 if avg_gain > 1e-12 else 50.0
        elif avg_gain <= 1e-12:
            rsi2 = 0.0
        else:
            rs = avg_gain / avg_loss
            rsi2 = 100.0 - (100.0 / (1.0 + rs))

    consec = None
    if H.present(i) and H.c[i] is not None:
        count = 0
        for t in range(i, 0, -1):
            if not H.present(t) or not H.present(t - 1) or H.c[t] is None or H.c[t - 1] is None:
                break
            if H.c[t] < H.c[t - 1]:
                count += 1
                if count >= max_consec:
                    break
            else:
                break
        consec = count

    adr = H.adr_at(i)
    bandy = None
    if H.present(i) and H.c[i] is not None and adr is not None and adr > 0:
        bandy = round(H.c[i] * (1.0 - bandy_frac * adr / 100.0), 2)

    return rsi2, consec, bandy


def stretch_ema10_adr(H, i, span=STRETCH_SPAN, min_bars=STRETCH_MIN_BARS):
    """stretchEma10Adr = (adjusted close - EMA10 of the adjusted close) / ADR20 in rupees (QS 6.4, the definition study_washout_w5a documents).
    Negative = the close sits below its 10-day average, in ADR units (own-normal). The EMA starts at the first valid bar of the last 120 sessions.
    Reads bars <= i only. None when the bar, the ADR or `min_bars` valid closes are missing."""
    adr = H.adr_at(i)
    if i < 0 or i >= H.n or not H.present(i) or H.a[i] is None or H.a[i] <= 0 or adr is None: return None
    k, e, n = 2.0 / (span + 1), None, 0
    for t in range(max(0, i - 119), i + 1):
        if H.present(t) and H.a[t] is not None and H.a[t] > 0:
            e = H.a[t] if e is None else e + k * (H.a[t] - e)
            n += 1
    if e is None or n < min_bars: return None
    return (H.a[i] - e) / (adr / 100.0 * H.a[i])


def stock_er15(H, i, n=ER_STOCK_N):
    """Perry Kaufman 15-session Efficiency Ratio (spec 3.1):
    |A[i] - A[i-15]| / sum(|A[t] - A[t-1]| for t in i-14..i) in [0, 1].
    None if any close in the window is missing or non-positive, or path is zero."""
    if i - n < 0:
        return None
    w = []
    for t in range(i - n, i + 1):
        if not H.present(t) or H.a[t] is None or H.a[t] <= 0:
            return None
        w.append(H.a[t])
    net = abs(w[-1] - w[0])
    tot = sum(abs(w[k] - w[k - 1]) for k in range(1, len(w)))
    if tot <= 1e-12:
        return None
    return net / tot


def sas10_metric(p, i, H, close=None, adr=None, pocket20=None, vdu=None):
    """10-session Silent Accumulation Score from footprint.sas10_gates (spec 2.2):
    returns (sas10, sas10Gates).
    sas10: count of 4 gates met (0..4).
    sas10Gates: dict(ticketBox=..., deliverySpread=..., closingLift=..., pocketVdu=...).
    Returns (None, None) when prep is None or evaluable == 0."""
    if p is None or i < F.SAS_N - 1:
        return None, None
    close_val = close if close is not None else (H.c[i] if 0 <= i < H.n else None)
    adr_val = adr if adr is not None else H.adr_at(i)
    pp20 = pocket20 if pocket20 is not None else pocket_pivot_count(H, i)
    vdu_ratio = vdu if vdu is not None else pullback_vdu(H, i)[0]

    fps = [F.footprint_at(p, t) for t in range(i - F.SAS_N + 1, i + 1)]
    hs = [p.bars[t].h if (0 <= t < len(p.bars) and p.bars[t]) else None for t in range(i - F.SAS_N + 1, i + 1)]
    ls = [p.bars[t].l if (0 <= t < len(p.bars) and p.bars[t]) else None for t in range(i - F.SAS_N + 1, i + 1)]

    res = F.sas10_gates(fps, hs, ls, close_val, adr_val, pp20, vdu_ratio)
    if res.get('evaluable', 0) == 0:
        return None, None
    gates = res.get('gates', [None, None, None, None])
    gates_dict = {
        'ticketBox': gates[0],
        'deliverySpread': gates[1],
        'closingLift': gates[2],
        'pocketVdu': gates[3],
    }
    return res.get('count'), gates_dict


def stock_features(H, i, mkt=None, rs=None, shares_cr=None, float_frac=None, prep=None, bars=None) -> dict:
    """All features for one stock at session i. `mkt` = market daily return percent per session (None where unknown); `rs` = (rs5, rs21, rs63);
    `shares_cr` / `float_frac` feed float velocity (see float_velocity); `prep` / `bars` feed sas10 (see sas10_metric)."""
    r4 = lambda x: None if x is None or (isinstance(x, float) and not math.isfinite(x)) else round(float(x), 4)
    dx, dd, dn = ddr20(H, i, mkt)
    wn = wick_noise(H, i)
    sa, up, dw, nu, nd = step_asymmetry(H, i)
    coil, nr4, nr7, inside = compression(H, i)
    vdu, vdu_ok, vred, vdays = pullback_vdu(H, i)
    pp = pocket_pivot_at(H, i)
    pp20 = pocket_pivot_count(H, i)
    bd, bn = burst_days(H, i)
    rt, rtn, rtc = round_trip(H, i)
    z, ra, ab = effort_result(H, i)
    r5, r21, r63 = rs if rs else (None, None, None)
    acc, dec = rs_flags(r5, r21, r63)
    mcap, fvel, fbasis = float_velocity(H, i, shares_cr, float_frac)

    # Wave 4 quant features
    clenow = clenow_trend(H, i)
    fip63_val, smooth_up, top3_conc = fip(H, i)
    m20_adr, ivol = max20_ivol(H, i, mkt)
    r2_val, consec, bandy = connors_rsi2(H, i)
    er15 = stock_er15(H, i)
    stretch = stretch_ema10_adr(H, i)

    if prep is None and bars is not None:
        prep = F.Prep(bars)
    sas10_cnt, sas10_g = sas10_metric(prep, i, H, close=H.c[i] if 0 <= i < H.n else None, adr=H.adr_at(i), pocket20=pp20, vdu=vdu)

    return dict(
        adrPct=r4(H.adr_at(i)),
        ddr20Excess=r4(dx), ddr20Dcr=r4(dd), ddr20Days=dn,
        wickNoise=r4(wn), pullbackOnly=None if wn is None else bool(wn >= WICK_PULLBACK_ONLY),
        ibor=r4(ibor(H, i)),
        stepAsymmetry=r4(sa), upStepAdr=r4(up), downStepAdr=r4(dw),
        coil3Adr=r4(coil), nr4=nr4, nr7=nr7, insideDay=inside,
        pullbackVdu=r4(vdu), vduOk=vdu_ok, pullbackRedDays=vred,
        pocketPivot=pp, pocketPivot20=pp20,
        medianBurstDays=r4(bd), burstRuns=bn,
        rs5=r4(r5), rs21=r4(r21), rs63=r4(r63), rsAccelerating=acc, rsDecelerating=dec,
        roundTripRate=r4(rt), roundTripBreakouts=rtn, roundTrips=rtc,
        volumeZ=r4(z), returnAdr=r4(ra), absorption=ab,
        marketCapCr=None if mcap is None else round(mcap, 1), floatVelocity=r4(fvel), floatBasis=fbasis,
        # Wave 4 additions
        clenowSlopeR2=r4(clenow),
        fip63=r4(fip63_val), smoothUpShare=r4(smooth_up), top3Concentration=r4(top3_conc),
        max20Adr=r4(m20_adr), ivol20=r4(ivol),
        rsi2=r4(r2_val), consecDown=consec, bandyLimitPrice=None if bandy is None else round(float(bandy), 2),
        stockEr15=r4(er15), stretchEma10Adr=r4(stretch),
        sas10=sas10_cnt, sas10Gates=sas10_g,
        # RB_AUCTION_FIX: True when today's close is an auction price (F&O stock, session >= auction.AUCTION_SWITCH_DATE); the closingLift gate is then None for the whole 10-session window
        auctionClose=bool(prep.bars[i].auction) if (prep is not None and 0 <= i < len(prep.bars) and prep.bars[i] is not None) else False,
    )


# ---------------------------------------------------------------- definitions (plain English, one per output field)
_U = ' UNTESTED: not a validated edge.'
DEFS = {
    'adrPct': 'Average daily range over the prior 20 sessions as a percent of today\'s close (the canonical adr.py figure).' + _U,
    'ddr20Excess': 'On the most recent 20 sessions (searched back 250) when the market median return was below -0.5%, the stock\'s average return minus the market\'s, in percent points. Positive = it beat the market on red days. Needs 5 such days.' + _U,
    'ddr20Dcr': 'On those same market-down sessions, the stock\'s average daily closing range (0 = closed on the low, 1 = closed on the high).' + _U,
    'ddr20Days': 'Count: how many market-down sessions fed the two DDR20 fields (0 = none found).',
    'wickNoise': 'Median over 20 bars of (upper wick + lower wick) / full range. Near 1 = tiny bodies and long shadows (hair-trigger); near 0 = full-bodied candles.' + _U,
    'pullbackOnly': 'True when wick noise is 0.70 or more: the stock is too noisy to buy on a breakout stop and only suits pullback entries.' + _U,
    'ibor': 'Intra-bar overlap ratio: average over 20 bars of how much each day\'s high-low range overlaps the prior day\'s (0 = no overlap, trending; 1 = fully inside, choppy).' + _U,
    'stepAsymmetry': 'Average up-day move divided by average down-day move over 20 bars, measured in ADR units. Above 1 = up days are bigger than down days.' + _U,
    'upStepAdr': 'Average up-day move over 20 bars in ADR units (today\'s ADR).' + _U,
    'downStepAdr': 'Average down-day move over 20 bars in ADR units, shown as a positive number.' + _U,
    'coil3Adr': 'The 3-day high-to-low span as a percent of the close, divided by ADR%: how many typical days wide the last 3 days are. Small = coiled.' + _U,
    'nr4': 'True when today\'s range is the narrowest of the last 4 sessions.' + _U,
    'nr7': 'True when today\'s range is the narrowest of the last 7 sessions.' + _U,
    'insideDay': 'True when today\'s high is below and today\'s low is above yesterday\'s.' + _U,
    'pullbackVdu': 'Median volume on down-close days of the current pullback (after the last 20-day high, at most 10 sessions) divided by the 50-day median volume. Null when the pullback has no down day.' + _U,
    'vduOk': 'True when pullback volume is 0.65x of normal or less (volume dried up on the way down). Null when there is no pullback red day.' + _U,
    'pullbackRedDays': 'Count: down-close days inside the pullback window used for pullback VDU (0 = none).',
    'pocketPivot': 'True when today closed up, closed in the top 35% of its range or better (DCR 0.65+), and traded more volume than the biggest down-day volume of the prior 10 sessions. Null when there was no down day in the prior 10 to compare.' + _U,
    'pocketPivot20': 'Number of pocket-pivot sessions in the last 20. Null when none of the 20 could be evaluated.' + _U,
    'medianBurstDays': 'Median length in sessions of this stock\'s past impulses over 250 days: runs of closes above a rising 10-day EMA that finish on a 20-day closing high. Null with fewer than 3 such impulses.' + _U,
    'burstRuns': 'Count: finished impulses found over 250 sessions (the sample behind medianBurstDays).',
    'rs5': 'Relative-strength percentile of the 5-session return among liquid stocks (from rs_quality).' + _U,
    'rs21': 'Relative-strength percentile of the 21-session return among liquid stocks (from rs_quality).' + _U,
    'rs63': 'Relative-strength percentile of the 63-session return among liquid stocks (from rs_quality).' + _U,
    'rsAccelerating': 'True when the 5-day RS percentile is above the 21-day, which is above the 63-day: strength is arriving now.' + _U,
    'rsDecelerating': 'True when the 5-day RS percentile is below the 21-day, which is below the 63-day: strength is fading.' + _U,
    'roundTripRate': 'Over 250 sessions, the share of 20-day-high breakouts that ran +0.7 ADR within 5 sessions and then closed below the breakout day\'s low within those 5 sessions. Null with fewer than 3 breakouts.' + _U,
    'roundTripBreakouts': 'Count: completed 20-day-high breakouts behind the round-trip rate.',
    'roundTrips': 'Count: how many of those breakouts round-tripped.',
    'volumeZ': 'Today\'s volume against the prior 60 sessions, as a z-score of ln(volume).' + _U,
    'returnAdr': 'Today\'s return in ADR units.' + _U,
    'floatVelocity': 'How fast the tradable shares changed hands this week: high = a crowd is rotating through it. (Traded value of the last 5 sessions divided by the estimated free-float value; 1.0 = the whole float traded once.)' + _U,
    'marketCapCr': 'Market value in Rs crore: real shares outstanding (from the dated market-cap snapshot) times today\'s close. Null = no share count, so float velocity is UNAVAILABLE.' + _U,
    'floatBasis': 'Where the float figure behind floatVelocity came from: HOLDING_DATA = non-promoter share from the shareholding pattern (31-name screener snapshot); PROXY_35PCT = 35% of market cap (the brief\'s proxy); UNAVAILABLE = no share count, nothing invented.',
    'absorption': 'True when volume is 1.5 z-scores or more above normal yet the price moved 0.3 ADR or less: heavy effort, little result. Direction is not implied.' + _U,
    # Wave 4 definitions
    'clenowSlopeR2': 'Andreas Clenow exponential regression momentum: annualized OLS slope of ln(adjusted close) over 63 sessions multiplied by R-squared. Rewards smooth continuous compounders.' + _U,
    'fip63': 'Wesley Gray & Jack Vogel Frog-in-the-Pan score over 63 sessions: sign(ret63) * (down days - up days) / valid days. Negative in smooth uptrends.' + _U,
    'smoothUpShare': 'Share of positive-return days over the last 63 sessions (up days / valid days). High values indicate steady accumulation.' + _U,
    'top3Concentration': 'Sum of top 3 daily returns divided by 63-session cumulative return when ret63 is positive. Low values indicate gains did not come from 1-2 lottery spikes.' + _U,
    'max20Adr': 'Maximum single-day return over the prior 20 sessions divided by ADR percent. Extreme values flag lottery-like retail spikes.' + _U,
    'ivol20': 'Idiosyncratic volatility: standard deviation of residuals from OLS regression of daily stock return on market return over 20 sessions.' + _U,
    'rsi2': 'Larry Connors 2-period Wilder smoothed RSI on adjusted close (0 to 100). Extreme low (< 10) flags rubber-band stretch.' + _U,
    'consecDown': 'Count of consecutive down closes ending today (capped at 10).' + _U,
    'bandyLimitPrice': 'Bandy mean-reversion absorption limit price: today\'s close minus 0.80 times ADR20 in rupees.' + _U,
    'stockEr15': 'Perry Kaufman 15-session Efficiency Ratio: net price change divided by sum of absolute daily changes (0 = pure noise/chop, 1 = perfectly straight trend).' + _U,
    'stretchEma10Adr': 'Bandy stretch: (adjusted close - its 10-day EMA) divided by ADR in rupees. Negative = below the 10-day average, in typical-day units of this stock.' + _U,
    'sas10': '10-session Silent Accumulation Score: count of 4 institutional footprint gates met (tickets, delivery spread, closing lift, pocket/VDU).' + _U,
    'sas10Gates': 'Per-gate booleans for the 4 SAS10 institutional footprint gates (ticketBox, deliverySpread, closingLift, pocketVdu). closingLift is null whenever the 10-session window includes an auction close.' + _U,
    'auctionClose': 'True when the day\'s close is a closing-auction price (an F&O stock on or after 3 Aug 2026), so the late-session read is unavailable; the SAS10 closing-lift gate is then null.' + _U,
}
STATUS_FIELDS = ('floatBasis', 'auctionClose')   # text status, never null (carries UNAVAILABLE instead)
COUNT_FIELDS = ('ddr20Days', 'pullbackRedDays', 'burstRuns', 'roundTripBreakouts', 'roundTrips')   # observation counts: 0 is a real count, not a missing value
VALUE_FIELDS = tuple(k for k in DEFS if k not in COUNT_FIELDS and k not in STATUS_FIELDS)


# ---------------------------------------------------------------- market return
def market_series(ctx, session):
    """(market daily return percent aligned to ctx.dates, source). The regime.py W3 IDX when the memmap frames are current to `session`;
    otherwise the radar's market-median return (and the source says so)."""
    try:
        import regime as RG
        frames = RG.load_frames(upto=session, refresh=False)
        p = RG.panel(frames, upto=session)
        if p.dates[-1] != ctx.dates[ctx.i]: raise RG.RegimeInputError(f'frames end {p.dates[-1]}, session {ctx.dates[ctx.i]}')
        core = RG._core(p)
        by = {d: float(core['idx'][t]) * 100.0 for t, d in enumerate(p.dates) if math.isfinite(core['idx'][t])}
        return [by.get(d) for d in ctx.dates], 'regime.py W3 IDX (liquid non-ETF universe median return, clipped +/-20%)'
    except Exception as e:   # noqa: BLE001  fall back, say so
        print(f'features: regime IDX unavailable ({e}); using the radar market-median return', file=sys.stderr)
        ctx.radar.fill_mkt(max(0, ctx.N - 250), ctx.N - 1)
        return list(ctx.mkt), 'cluster_radar market median return (regime.py frames unavailable)'


# ---------------------------------------------------------------- run
FLOAT_COHORT = os.path.join(os.path.dirname(WEB), 'design', 'data', 'float_cohort.json')


def load_float_inputs():
    """({symbol: shares outstanding in crore}, {symbol: non-promoter float fraction}). Shares come from weights.shares() (real, dated market-cap
    snapshot / close); an unreadable source gives {} and every velocity then reads UNAVAILABLE. The float fractions come from the 31-name
    screener cohort only (a holding-pattern proxy, not a free-float-vendor figure)."""
    import json
    try:
        import weights
        shares = dict(weights.shares())
    except Exception as e:   # noqa: BLE001
        print(f'features: shares outstanding unavailable ({type(e).__name__}); float velocity UNAVAILABLE', file=sys.stderr)
        shares = {}
    ffrac = {}
    try:
        with open(FLOAT_COHORT, encoding='utf-8') as fh:
            for sym, row in (json.load(fh).get('symbols') or {}).items():
                fp = row.get('float_pct')
                if isinstance(fp, (int, float)) and 0 < fp <= 100: ffrac[sym] = fp / 100.0
    except (OSError, ValueError):
        pass
    return shares, ffrac


LOAD_SESSIONS = 330     # 250 (round-trip / burst window) + 20 (breakout high) + 45 (ADR) + EMA warm-up margin


def build(session=None, out=None, write=True) -> dict:
    """Features for every liquid stock at `session` (latest when None). Writes `out` (default web/public/data/features.json) unless write=False.
    Returns dict(session, stocks, bytes, seconds, loadSeconds, coverage, doc)."""
    import w4c_common as W
    import rs_quality
    t0 = time.time()
    ctx = W.load_ctx(session, sessions=LOAD_SESSIONS)
    mkt, msrc = market_series(ctx, session)
    rsq = rs_quality.build(ctx)['stocks']
    shares, ffrac = load_float_inputs()
    i = ctx.i
    stocks = {}
    for s in ctx.liquid:
        sd = ctx.S[s]
        H = hist_from_stock(sd)
        prep = F.Prep(sd.bars)
        q = rsq.get(s) or {}
        stocks[s] = stock_features(H, i, mkt, (q.get('rs5'), q.get('rs21'), q.get('rs63')), shares.get(s), ffrac.get(s), prep=prep)
    cov = {k: sum(1 for v in stocks.values() if v[k] is not None) for k in VALUE_FIELDS}
    for basis in ('HOLDING_DATA', 'PROXY_35PCT', 'UNAVAILABLE'):
        cov['floatBasis:' + basis] = sum(1 for v in stocks.values() if v['floatBasis'] == basis)
    doc = dict(schema=SCHEMA, session=ctx.session, generated=W.now_iso(),
               universe=dict(n=len(stocks), rule='20d median turnover >= Rs 1 Cr, not an ETF or fund-like, a bar on the session (w4c_common liquid universe)'),
               status='UNTESTED - no backtest, no tuning; every cut-off is a PROVISIONAL constant in web/tools/features.py',
               marketSource=msrc, defs=DEFS, stocks=stocks)
    size = W.write_json(out or OUT, doc) if write else 0
    return dict(session=ctx.session, stocks=len(stocks), bytes=size, seconds=round(time.time() - t0, 1), loadSeconds=ctx.load_seconds,
                coverage=cov, marketSource=msrc, doc=doc)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Per-stock behaviour features (UNTESTED)')
    ap.add_argument('--session', help='YYYY-MM-DD (default: latest)'); ap.add_argument('--out', default=OUT); ap.add_argument('--no-write', action='store_true')
    a = ap.parse_args(argv)
    try:
        res = build(a.session, a.out, write=not a.no_write)
    except RuntimeError as e:
        print(f'features: {e}', file=sys.stderr); return 1
    n = res['stocks']
    print(f"session {res['session']}: {n} stocks, {res['bytes'] / 1e3:.0f} KB, {res['seconds']}s (load {res['loadSeconds']}s), market: {res['marketSource']}")
    print('coverage (non-null / %d):' % n)
    for k, v in res['coverage'].items(): print(f'  {k:16s} {v:5d}  {100.0 * v / n if n else 0:5.1f}%')
    return 0


if __name__ == '__main__':
    sys.exit(main())

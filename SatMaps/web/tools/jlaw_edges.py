"""J Law "multiple edge" helpers: support confluence, weekly support, momentum-first, sympathy, zero-cost point.

Design (design/agent_briefs/jlaw_edges_task.md, Part A). Every function is pure over a price panel with an
as-of index: the value at row `t` reads rows <= t only, so the same call works at any historical date and a
study can replay it without lookahead.

    m = Market.from_panel(regime.panel(frames))      # or Market(dates, syms, close, high, low, turn)
    confluence(m, "SKYGOLD", t)                      # -> dict(count=3, present=[...], text="...")

`Market` is the panel; `sym` names one column; `t` is the as-of row. ADR is adr.adr20_pct (edge_v1, the one
definition, split-guarded). "Pullback low" defaults to the lowest low of the last 5 sessions - the same
5-session low LEADER_PULLBACK uses as its stop - and callers may pass their own `low`.

Nothing here is an edge claim: every cut-off below is PROVISIONAL and untested. The study that tests them is
tools/testlab/study_jlaw.py; this module only computes the features.

Layman labels for every output field live in DEFS.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
from typing import Optional

import numpy as np

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
if H_ not in sys.path: sys.path.insert(0, H_)
import adr  # noqa: E402
from atomic_io import write_json_atomic  # noqa: E402

VERSION = 1
SCHEMA = 1

# ---------------------------------------------------------------- PROVISIONAL - untested
BAND_ADR = 0.5              # a level counts as support when the pullback low is within this many ADR of it
SWING_K = 5                 # pivot confirmation: k bars either side
SWING_NEAR = (20, 120)      # prior swing highs searched this far back
TREND_LOOK = 60             # trendline pivot lows searched inside the last 60 sessions
PULLBACK_LOOK = 5           # default pullback low = lowest low of the last 5 sessions
BURST_LOOK = 40             # momentum-first burst window, sessions before the pullback
BURST_ADR, BURST_RVOL = 2.5, 2.5        # a single-day burst: >= 2.5 ADR up on >= 2.5x normal volume
RUN_DAYS, RUN_ADR, RUN_RVOL = 3, 4.0, 1.5   # or this many consecutive up days totalling >= 4 ADR on >= 1.5x
CATALYST_GAP = 2            # a results filing within this many sessions of the burst
SYMPATHY_ADR = 1.5          # the laggard moved at least this many ADR on the day
SYMPATHY_LOOK = 5           # leader catalyst on the move day or this many sessions before it (1 = prior session)
WEEKLY_MA = 20
WEEKLY_MIN = 15
WEEK_LOOK = 120             # daily sessions resampled for the weekly chart


# ---------------------------------------------------------------- panel view
class Market:
    """Read-only price panel view: dates (ascending ISO), syms, close/high/low and optional turnover (Rs lakh)."""

    __slots__ = ("dates", "syms", "close", "high", "low", "turn", "_ix", "_ix_upper", "_adr")

    def __init__(self, dates, syms, close, high, low, turn=None):
        self.dates = [str(d)[:10] for d in dates]
        self.syms = [str(s) for s in syms]
        self.close = np.asarray(close, dtype="float64")
        self.high = np.asarray(high, dtype="float64")
        self.low = np.asarray(low, dtype="float64")
        self.turn = None if turn is None else np.asarray(turn, dtype="float64")
        shapes = {self.close.shape, self.high.shape, self.low.shape} | ({self.turn.shape} if self.turn is not None else set())
        if len(shapes) != 1 or self.close.ndim != 2:
            raise ValueError("close/high/low/turn must be 2-D arrays of one shape")
        if self.close.shape[0] != len(self.dates) or self.close.shape[1] != len(self.syms):
            raise ValueError("panel shape must be (sessions, symbols)")
        if any(b <= a for a, b in zip(self.dates, self.dates[1:])):
            raise ValueError("session dates must be strictly ascending")
        self._ix = {s: i for i, s in enumerate(self.syms)}
        upper = {}
        for i, s in enumerate(self.syms):
            upper.setdefault(s.upper(), i)
        self._ix_upper = upper
        self._adr = {}

    @classmethod
    def from_panel(cls, p):
        """From a regime.Panel (dates, syms, close, high, low, turn)."""
        return cls(p.dates, p.syms, p.close, p.high, p.low, p.turn)

    def index(self, sym) -> Optional[int]:
        j = self._ix.get(str(sym))
        return j if j is not None else self._ix_upper.get(str(sym).upper())

    def adr_abs(self, j: int, t: int, look: int = 60) -> Optional[float]:
        """ADR20 in rupees at row t (mean H-L of the 20 PRIOR bars, split-guarded); None when not computable."""
        key = (j, t)
        if key in self._adr:
            return self._adr[key]
        lo = max(0, t - look + 1)
        p = adr.adr20_pct(self.high[lo:t + 1, j], self.low[lo:t + 1, j], self.close[lo:t + 1, j], min_bars=15)
        out = None if p is None or not (self.close[t, j] > 0) else float(p / 100.0 * self.close[t, j])
        self._adr[key] = out
        return out


def _col(m: Market, sym):
    j = m.index(sym)
    return None if j is None else j


def _vol(m: Market, j: int) -> Optional[np.ndarray]:
    """Share volume approximation from turnover (Rs lakh) / close; exact enough for a volume ratio."""
    if m.turn is None:
        return None
    with np.errstate(all="ignore"):
        v = m.turn[:, j] * 1e5 / m.close[:, j]
    v[~np.isfinite(v)] = np.nan
    return v


def _ema(x: np.ndarray, n: int) -> np.ndarray:
    a = 2.0 / (n + 1.0); out = np.full(len(x), np.nan); prev = np.nan
    for i, v in enumerate(x):
        if math.isfinite(v):
            prev = v if not math.isfinite(prev) else prev + a * (v - prev)
        out[i] = prev
    return out


def _sma(x: np.ndarray, n: int, min_obs: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    for i in range(n - 1, len(x)):
        w = x[i - n + 1:i + 1]
        w = w[np.isfinite(w)]
        if len(w) >= min_obs:
            out[i] = float(w.mean())
    return out


def _pivot_highs(h: np.ndarray, lo: int, hi: int, k: int = SWING_K):
    """Indices in [lo, hi] strictly above the k bars either side. Requires hi + k <= last index (confirmation)."""
    out = []
    last = len(h) - 1
    for i in range(max(k, lo), min(hi, last - k) + 1):
        v = h[i]
        if not math.isfinite(v):
            continue
        left, right = h[i - k:i], h[i + 1:i + 1 + k]
        if not (np.isfinite(left).all() and np.isfinite(right).all()):
            continue
        if v > left.max() and v > right.max():
            out.append(i)
    return out


def _pivot_lows(l: np.ndarray, lo: int, hi: int, k: int = SWING_K):
    out = []
    last = len(l) - 1
    for i in range(max(k, lo), min(hi, last - k) + 1):
        v = l[i]
        if not math.isfinite(v):
            continue
        left, right = l[i - k:i], l[i + 1:i + 1 + k]
        if not (np.isfinite(left).all() and np.isfinite(right).all()):
            continue
        if v < left.min() and v < right.min():
            out.append(i)
    return out


def _pullback_low(m: Market, j: int, t: int, low: Optional[float] = None) -> Optional[float]:
    if low is not None:
        return float(low) if math.isfinite(low) else None
    w = m.low[max(0, t - PULLBACK_LOOK + 1):t + 1, j]
    return float(np.nanmin(w)) if np.isfinite(w).any() else None


# ---------------------------------------------------------------- weekly bars
def weekly_bars(m: Market, j: int, t: int, look: int = WEEK_LOOK):
    """Weekly bars (W-FRI) from daily rows <= t. A partial current week uses the data so far.

    Returns (bars, partial) where bars = [dict(friday, close, high, low, sessions)] oldest first and `partial`
    is True when the last bar's week has not yet reached its Friday (i.e. its close is provisional)."""
    import datetime as dt
    lo = max(0, t - look + 1)
    groups, order = {}, []
    for i in range(lo, t + 1):
        d = m.dates[i]
        try:
            day = dt.date.fromisoformat(d)
        except ValueError:
            continue
        y, w, _ = day.isocalendar()
        key = (y, w)
        if key not in groups:
            groups[key] = dict(monday=(day - dt.timedelta(days=day.weekday())), dates=[], high=[], low=[], close=[])
            order.append(key)
        g = groups[key]
        g["dates"].append(d)
        if math.isfinite(m.high[i, j]): g["high"].append(float(m.high[i, j]))
        if math.isfinite(m.low[i, j]): g["low"].append(float(m.low[i, j]))
        if math.isfinite(m.close[i, j]): g["close"].append(float(m.close[i, j]))
    bars = []
    for key in order:
        g = groups[key]
        if not g["close"] or not g["low"]:
            continue
        friday = g["monday"] + dt.timedelta(days=4)
        bars.append(dict(friday=friday.isoformat(), close=g["close"][-1], high=max(g["high"]) if g["high"] else None,
                         low=min(g["low"]), sessions=len(g["dates"])))
    partial = False
    if bars:
        partial = bars[-1]["friday"] > m.dates[t]
    return bars, partial


# ---------------------------------------------------------------- 1. confluence
def confluence(m: Market, sym, t: int, low: Optional[float] = None) -> dict:
    """Support stack under the pullback low, within a +/- BAND_ADR band.

    Counts six independent supports: the EMA20/SMA20 zone (a band, not a line), the SMA50, an old swing high
    that price broke above and now sits on ("old ceiling, now floor"), a rising trendline through the two most
    recent pivot lows of the last 60 sessions, the weekly 20-MA, and a prior weekly pivot low. The last two are
    different floors: the average is where the week's average price sits, the pivot is a price the chart already
    turned up from (LEMONTREE 2026-10-26 sat on a weekly pivot with the stack otherwise at 1)."""
    j = _col(m, sym)
    if j is None:
        return _absent("confluence", reason=f"{sym} is not in the panel")
    bar_low = _pullback_low(m, j, t, low)
    a = m.adr_abs(j, t)
    if bar_low is None or a is None or a <= 0:
        return _absent("confluence", reason="pullback low or ADR20 not computable", low=bar_low)
    band = BAND_ADR * a
    c = m.close[:t + 1, j]; h = m.high[:t + 1, j]; l = m.low[:t + 1, j]
    present, levels = [], {}

    ema20, sma20 = _ema(c, 20)[t], _sma(c, 20, 15)[t]
    if math.isfinite(ema20) and math.isfinite(sma20):
        lo_, hi_ = min(ema20, sma20), max(ema20, sma20)
        levels["maZone"] = [round(float(ema20), 2), round(float(sma20), 2)]
        if lo_ - band <= bar_low <= hi_ + band:
            present.append("ma_zone")

    sma50 = _sma(c, 50, 45)[t]
    if math.isfinite(sma50):
        levels["sma50"] = round(float(sma50), 2)
        if abs(bar_low - float(sma50)) <= band:
            present.append("sma50")

    near, far = SWING_NEAR
    piv = [i for i in _pivot_highs(h, max(0, t - far), t - near) if h[i] > 0]
    swept = [i for i in piv if np.isfinite(c[i + 1:t + 1]).any() and np.nanmax(c[i + 1:t + 1]) > h[i]]
    if swept:
        best = min(swept, key=lambda i: abs(bar_low - float(h[i])))
        levels["oldCeiling"] = round(float(h[best]), 2)
        if abs(bar_low - float(h[best])) <= band:
            present.append("old_ceiling")

    lows = [i for i in _pivot_lows(l, max(0, t - TREND_LOOK), t - SWING_K)]
    if len(lows) >= 2:
        i1, i2 = lows[-2], lows[-1]
        y1, y2 = float(l[i1]), float(l[i2])
        if i2 > i1 and y2 > y1:
            line = y2 + (y2 - y1) / (i2 - i1) * (t - i2)
            levels["trendline"] = round(float(line), 2)
            if abs(bar_low - float(line)) <= band:
                present.append("trendline")

    wk = weekly_support(m, sym, t)
    if wk.get("weeklyMa20") is not None:
        levels["weeklyMa20"] = wk["weeklyMa20"]
        if wk.get("maHit"):
            present.append("weekly_ma20")
    if wk.get("pivotHit"):
        levels["weeklyPivot"] = wk.get("pivotLevel")
        present.append("weekly_pivot")

    count = len(present)
    return dict(available=True, count=count, present=present, levels=levels, low=round(float(bar_low), 2),
                adr=round(float(a), 2), band=round(float(band), 2), reason=None,
                text=_stack_text(present))


def _stack_text(present) -> str:
    names = {"ma_zone": "21-day average", "sma50": "50-day average", "old_ceiling": "old ceiling now floor",
             "trendline": "rising trendline", "weekly_ma20": "weekly average", "weekly_pivot": "prior weekly low"}
    if not present:
        return "Support stack: no floor within half an ADR under the pullback low"
    parts = ", ".join(names[p] for p in present)
    verb = "meets" if len(present) == 1 else "meet"
    return f"Support stack: {len(present)} floor{'s' if len(present) != 1 else ''} {verb} here ({parts})"


def confluence_band(count) -> str:
    """The study's three-way cut: >= 3 floors = 'ge3', 2 = 'mid', <= 1 = 'le1', not computable = 'na'.

    'na' is deliberately NOT folded into 'mid': a reading that could not be made is not evidence of two floors."""
    if count is None:
        return "na"
    return "ge3" if count >= 3 else ("le1" if count <= 1 else "mid")


# ---------------------------------------------------------------- 2. weekly support
def weekly_support(m: Market, sym, t: int) -> dict:
    """Weekly chart support: the daily low within BAND_ADR of the weekly 20-MA or a weekly pivot level."""
    j = _col(m, sym)
    if j is None:
        return _absent("weekly", reason=f"{sym} is not in the panel")
    a = m.adr_abs(j, t)
    bars, partial = weekly_bars(m, j, t)
    if a is None or not bars:
        return _absent("weekly", reason="ADR20 or weekly bars not computable", partial=partial)
    band = BAND_ADR * a
    low = _pullback_low(m, j, t)
    closes = np.array([b["close"] for b in bars], dtype="float64")
    ma = None
    if len(closes) >= WEEKLY_MIN:
        w20 = closes[-WEEKLY_MA:]
        w20 = w20[np.isfinite(w20)]
        if len(w20) >= WEEKLY_MIN:
            ma = round(float(w20.mean()), 2)
    ma_hit = bool(ma is not None and low is not None and abs(low - ma) <= band)
    piv = []
    lows = np.array([b["low"] for b in bars], dtype="float64")
    for k in range(2, len(bars) - 2):
        if not math.isfinite(lows[k]):
            continue
        left, right = lows[k - 2:k], lows[k + 1:k + 3]
        if np.isfinite(left).all() and np.isfinite(right).all() and lows[k] < left.min() and lows[k] < right.min():
            piv.append(dict(level=round(float(lows[k]), 2), friday=bars[k]["friday"]))
    near = [p for p in piv if low is not None and abs(low - p["level"]) <= band]
    level = min(near, key=lambda p: abs(low - p["level"])) if near else None
    return dict(available=True, present=bool(ma_hit or level), maHit=ma_hit, pivotHit=level is not None,
                weeklyMa20=ma, pivotLevel=level and level["level"], low=None if low is None else round(float(low), 2),
                adr=round(float(a), 2), weeks=len(bars), partialWeek=bool(partial), reason=None,
                text=(_weekly_text(ma_hit, level)))


def _weekly_text(ma_hit, level) -> str:
    if ma_hit and level:
        return f"Weekly chart says support: sitting on its 20-week average and a prior weekly low ({level['level']})"
    if ma_hit:
        return "Weekly chart says support: sitting on its 20-week average"
    if level:
        return f"Weekly chart says support: sitting on a prior weekly low ({level['level']})"
    return "Weekly chart says no support: not near its 20-week average or a prior weekly low"


# ---------------------------------------------------------------- 3. momentum first
def momentum_first(m: Market, sym, t: int, low: Optional[float] = None, results=None,
                   coverage: Optional[tuple] = None) -> dict:
    """Was there a real burst BEFORE the pullback, and did results cause it?

    Burst = a single day >= BURST_ADR up on >= BURST_RVOL normal volume, or RUN_DAYS+ consecutive up days
    totalling >= RUN_ADR with every one of them on >= RUN_RVOL normal volume. The window is the BURST_LOOK
    sessions ending at the pullback low (the lowest low of the last 5 sessions, or `low`). `results` =
    {date: set(symbols)}; when `coverage` (first, last) does not reach the burst date, the catalyst field is
    None (unknown), never False.
    """
    j = _col(m, sym)
    if j is None:
        return _absent("momentum", reason=f"{sym} is not in the panel")
    p_low = _pullback_low(m, j, t, low)
    if p_low is None:
        return _absent("momentum", reason="pullback low not computable")
    idx = [i for i in range(max(0, t - PULLBACK_LOOK + 1), t + 1) if m.low[i, j] == p_low]
    p0 = idx[0] if idx else t
    lo = max(1, p0 - BURST_LOOK)
    hi = p0
    c = m.close[:, j]; h = m.high[:, j]; l = m.low[:, j]
    v = _vol(m, j)
    if v is None:
        return _absent("momentum", reason="no turnover column for a volume ratio")
    best = None
    for k in range(lo, hi + 1):
        a = m.adr_abs(j, k)
        if a is None or a <= 0 or not math.isfinite(c[k]) or not math.isfinite(c[k - 1]) or c[k - 1] <= 0:
            continue
        rv = _rvol(v, k)
        if rv is None:
            continue
        move = (c[k] / c[k - 1] - 1.0) / (a / c[k])
        hit = None
        if move >= BURST_ADR and rv >= BURST_RVOL:
            hit = dict(kind="single_day", adrSum=round(float(move), 2), rvol=round(float(rv), 2), start=k, end=k)
        if hit is None:
            start = _run_start(c, k)
            if start is not None and k - start + 1 >= RUN_DAYS:
                total, rvs = 0.0, []
                for kk in range(start, k + 1):
                    a_k = m.adr_abs(j, kk)
                    rv_k = _rvol(v, kk)
                    if a_k is None or a_k <= 0 or rv_k is None or not (c[kk - 1] > 0):
                        total = None
                        break
                    total += (c[kk] / c[kk - 1] - 1.0) / (a_k / c[kk])
                    rvs.append(rv_k)
                if total is not None and total >= RUN_ADR and rvs and min(rvs) >= RUN_RVOL:
                    hit = dict(kind="run", adrSum=round(float(total), 2), rvol=round(float(min(rvs)), 2), start=start, end=k)
        if hit is not None and (best is None or hit["adrSum"] > best["adrSum"]):
            best = hit
    if best is None:
        return dict(available=True, present=False, kind=None, date=None, adrSum=None, rvol=None,
                    catalyst=None, catalystDate=None, reason="no burst in the 40 sessions before the pullback",
                    text="No burst first: it never jumped hard on volume before this pullback")
    burst = m.dates[best["end"]]
    cat, cat_date = _catalyst_for(m, sym, burst, results, coverage)
    label = "jumped" if best["kind"] == "single_day" else "ran"
    text = (f"Had a real burst first: {label} {best['adrSum']:.1f} ADR on {best['rvol']:.1f}x normal volume "
            f"on {burst}" + (f" after results ({cat_date})" if cat else ""))
    return dict(available=True, present=True, kind=best["kind"], date=burst, adrSum=best["adrSum"],
                rvol=best["rvol"], catalyst=cat, catalystDate=cat_date, reason=None, text=text)


def _run_start(c: np.ndarray, k: int) -> Optional[int]:
    """Index where the unbroken run of up days ending at k starts, or None when k is not an up day."""
    if k < 1 or not (math.isfinite(c[k]) and math.isfinite(c[k - 1]) and c[k] > c[k - 1]):
        return None
    start = k
    while start - 1 >= 1 and math.isfinite(c[start - 1]) and c[start] > c[start - 1]:
        start -= 1
    return start


def _rvol(v: np.ndarray, k: int, n: int = 20) -> Optional[float]:
    if k < n:
        return None
    w = v[k - n:k]
    w = w[np.isfinite(w)]
    if len(w) < 15:
        return None
    m = float(w.mean())
    if not (m > 0 and math.isfinite(v[k])):
        return None
    return float(v[k] / m)


def _session_gap(m: Market, a: str, b: str) -> Optional[int]:
    try:
        i, j = m.dates.index(a), m.dates.index(b)
    except ValueError:
        return None
    return abs(j - i)


def _catalyst_for(m: Market, sym, burst: str, results, coverage) -> tuple:
    """(catalyst True/False/None, filing date). None when the results feed does not cover the burst date."""
    if results is None or coverage is None or m.dates.count(burst) != 1:
        return None, None
    i = m.dates.index(burst)
    first, last = coverage
    if not (first <= burst <= last):
        return None, None
    nm = str(sym).upper()
    for step in range(-CATALYST_GAP, CATALYST_GAP + 1):
        k = i + step
        if k < 0 or k >= len(m.dates):
            continue
        d = m.dates[k]
        if nm in {str(x).upper() for x in (results.get(d) or ())}:
            return True, d
    return False, None


# ---------------------------------------------------------------- 4. sympathy
def sympathy(m: Market, sym, t: int, *, peers=(), leaders=(), catalysts=None, low: Optional[float] = None,
             look: int = SYMPATHY_LOOK) -> dict:
    """Moving with its leader: a >= SYMPATHY_ADR up day while a same-theme leader had a results/catalyst day.

    `peers` = same-theme member symbols, `leaders` = the theme's leader(s) as of t (ALPHA_LEADER names, or the
    top-RS names); when `leaders` is empty the top RS63 name among `peers` is used. `catalysts` = {date: set(syms)}
    of results/catalyst days. Returns the peer and the catalyst date."""
    j = _col(m, sym)
    if j is None:
        return _absent("sympathy", reason=f"{sym} is not in the panel")
    nm = str(m.syms[j]).upper()
    peer_syms = [str(p) for p in peers if str(p).upper() != nm and m.index(p) is not None]
    if not peer_syms:
        return _absent("sympathy", reason="no same-theme peers in the panel")
    lead = [str(x) for x in leaders if str(x).upper() != nm and m.index(x) is not None]
    if not lead:
        rs = {}
        for p in peer_syms:
            jp = m.index(p)
            if t >= 63 and math.isfinite(m.close[t, jp]) and m.close[t - 63, jp] > 0:
                rs[p] = m.close[t, jp] / m.close[t - 63, jp] - 1.0
        if not rs:
            return _absent("sympathy", reason="no leader has an RS63 history")
        lead = [max(rs, key=rs.get)]
    if catalysts is None:
        return _absent("sympathy", reason="no catalyst calendar supplied")
    a = m.adr_abs(j, t)
    if a is None or a <= 0:
        return _absent("sympathy", reason="ADR20 not computable", low=low)
    best = None
    for k in range(max(1, t - look + 1), t + 1):
        if not (math.isfinite(m.close[k, j]) and math.isfinite(m.close[k - 1, j]) and m.close[k - 1, j] > 0):
            continue
        move = (m.close[k, j] / m.close[k - 1, j] - 1.0) / (a / m.close[t, j])
        if move < SYMPATHY_ADR:
            continue
        for step in (0, -1):
            kk = k + step
            if kk < 0:
                continue
            day = m.dates[kk]
            hits = {str(x).upper() for x in (catalysts.get(day) or ())} & {p.upper() for p in lead}
            if hits:
                peer = sorted(hits)[0]
                cand = dict(day=m.dates[k], catalystDate=day, peer=m.syms[m.index(peer)], moveAdr=round(float(move), 2))
                if best is None or cand["day"] > best["day"]:
                    best = cand
    if best is None:
        return dict(available=True, present=False, peer=None, catalystDate=None, day=None, moveAdr=None, reason=None,
                    text="Not moving with a catalyst leader: no leader reported near a big up day")
    return dict(available=True, present=True, peer=best["peer"], catalystDate=best["catalystDate"], day=best["day"],
                moveAdr=best["moveAdr"], reason=None,
                text=f"Moving with its leader: {best['peer']} had a results/catalyst day on {best['catalystDate']}")


# ---------------------------------------------------------------- 5. zero-cost point
def zero_cost_point(entry, price) -> dict:
    """Fraction of the position to sell so the cash taken out equals the original stake: 1/(1+g).

    At a 70% gain, sell 58.82% of the shares and the rest is free. Display only: there is no edge test."""
    try:
        e, p = float(entry), float(price)
    except (TypeError, ValueError):
        return dict(valid=False, reason="entry and price must be numbers")
    if not (math.isfinite(e) and math.isfinite(p)) or e <= 0 or p <= 0:
        return dict(valid=False, reason="entry and price must be finite and positive")
    g = p / e - 1.0
    if g <= -1.0:
        return dict(valid=False, reason="price would have to be positive to compute a gain")
    frac = 1.0 / (1.0 + g)
    return dict(valid=True, gainPct=round(g * 100.0, 2), fraction=round(frac, 4), pct=round(frac * 100.0, 2),
                sharesPer100=round(frac * 100.0, 2), price=round(p, 2), entry=round(e, 2),
                freeAbove=round(e * (1.0 + g), 2), reason=None,
                text=(f"Sell {round(frac * 100)} of 100 shares at Rs {p:,.2f} and the rest is free: "
                      f"you cannot lose money on this trade any more" if g > 0 else
                      "No free shares yet: the trade is not in profit"))


# ---------------------------------------------------------------- shared
def _absent(kind: str, **kw) -> dict:
    base = dict(available=False, present=False, reason=kw.pop("reason", "not computable"))
    base.update(kw)
    if kind == "confluence":
        base.update(count=None, present=[], levels={}, low=kw.get("low"), adr=None, band=None,
                    text="Support stack: not enough data to count the floors")
    elif kind == "weekly":
        base.update(present=False, maHit=False, pivotHit=False, weeklyMa20=None, pivotLevel=None, low=None,
                    adr=None, weeks=0, partialWeek=None, text="Weekly chart: not enough data")
    elif kind == "momentum":
        base.update(kind=None, date=None, adrSum=None, rvol=None, catalyst=None, catalystDate=None,
                    text="Burst check: not enough data")
    elif kind == "sympathy":
        base.update(peer=None, catalystDate=None, day=None, moveAdr=None, text="Sympathy check: not enough data")
    return base


# ---------------------------------------------------------------- layman labels
DEFS = {
    "available": "Whether the check could be computed at all (blank = not enough data, see reason)",
    "reason": "Why a check could not be computed",
    "confluence.count": "Support stack: how many floors meet under the pullback low",
    "confluence.present": "Which floors meet here: 21-day average, 50-day average, old ceiling now floor, rising trendline, weekly average, prior weekly low",
    "confluence.text": "Support stack: 3 floors meet here (21-day average, old ceiling now floor, weekly average)",
    "confluence.low": "The pullback low the floors are measured against",
    "confluence.adr": "Average daily range in rupees: how far 'half a floor' is",
    "confluence.band": "The +/- band around a level that still counts as support",
    "weekly.present": "Weekly chart says support or not",
    "weekly.maHit": "Sitting on its 20-week average",
    "weekly.pivotHit": "Sitting on a prior weekly pivot low",
    "weekly.weeklyMa20": "The weekly 20-period average price",
    "weekly.partialWeek": "This week is not finished yet, so its close can still move",
    "weekly.weeks": "How many weekly bars the reading used",
    "weekly.pivotLevel": "The prior weekly low price it is sitting on, when it is",
    "weekly.text": "Weekly chart says support: sitting on its 20-week average",
    "momentum.present": "Had a real burst first, before the pullback",
    "momentum.kind": "What the burst looked like: one big day, or several up days in a row",
    "momentum.date": "The day of the burst",
    "momentum.adrSum": "How big the burst was, measured in average daily ranges",
    "momentum.rvol": "How many times its normal volume it traded on the burst",
    "momentum.catalyst": "Whether results were filed within 2 sessions of the burst (blank = no results data for that date)",
    "momentum.catalystDate": "The results date that explains the burst",
    "momentum.text": "Had a real burst first: jumped 9% on 4x normal volume on 12-Oct after results",
    "sympathy.present": "Moving with a leader that reported results",
    "sympathy.peer": "The leader it moved with",
    "sympathy.catalystDate": "The day the leader reported",
    "sympathy.day": "The day this stock made its big move",
    "sympathy.moveAdr": "The size of the move, in average daily ranges",
    "sympathy.text": "Moving with its leader: KAYNES reported results yesterday",
    "zero_cost.valid": "Whether a zero-cost point can be computed",
    "zero_cost.gainPct": "Profit so far, in percent",
    "zero_cost.fraction": "Fraction of the position to sell so the cash taken out equals the original stake",
    "zero_cost.pct": "The same fraction, in percent",
    "zero_cost.sharesPer100": "How many of every 100 shares to sell",
    "zero_cost.price": "The price used for the calculation",
    "zero_cost.entry": "What you paid per share",
    "zero_cost.freeAbove": "The price at which the remaining shares are free",
    "zero_cost.reason": "Why a zero-cost point cannot be computed",
    "zero_cost.text": "Sell 59 of 100 shares at Rs X and the rest is free: you cannot lose money on this trade any more",
}


# ---------------------------------------------------------------- latest-session payload
def _read_json(path):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


_RESULT_TXT = re.compile(r"financial results|results for the|\bresults\b.{0,60}(quarter|period|half|year|months)", re.I)


def _results_index(paths, asof=None):
    """({date: set(symbols)}, (first, last)) from the results feeds; an empty calendar when none exist."""
    out, days = {}, []
    for p in paths:
        if not p or not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                kind = d.get("kind")
                if kind == "BOARD_MEETING":
                    # announcements.jsonl: the day a results MEETING is held, not the day it was announced
                    day = d.get("meeting_date") if d.get("is_results") else None
                elif kind == "ANNOUNCEMENT":
                    # announcements.jsonl: only a filing that itself names results (every other announcement is no catalyst)
                    day = d.get("date") if _RESULT_TXT.search(str(d.get("subject") or "")) else None
                else:
                    day = d.get("filing_day") or d.get("date")
                sym = d.get("symbol") or d.get("sym")
                if not day or not sym:
                    continue
                if d.get("is_results") is False:
                    continue
                day = str(day)[:10]
                if asof is not None and day > asof:
                    continue
                out.setdefault(day, set()).add(str(sym).upper())
                days.append(day)
    return out, ((min(days), max(days)) if days else None)


def _theme_members(session: str):
    """({sym: theme name}, {sym: [peer syms]}) from theme_tells/CR membership; ({}, {}) when it cannot be built."""
    try:
        import cluster_radar as CR
        import theme_tells as TT
        tax = CR.load_taxonomy()
        themes = CR.load_themes()
        import regime as RGM
        frames = RGM.load_frames(upto=session, sessions=10, refresh=False)
        syms = [str(s) for s in frames["close"].columns]
        groups, _warn = TT.groups(tax, themes, syms, set(RGM.etf_symbols() or ()))
    except Exception:  # noqa: BLE001  display-only context: a missing taxonomy must not take the payload down
        return {}, {}
    name, peers = {}, {}
    for lens in ("sub", "super"):
        for gid, g in groups.items():
            if g["lens"] != lens:
                continue
            for s in g["members"]:
                name.setdefault(s, g["name"])
                peers.setdefault(s, set()).update(x for x in g["members"] if x != s)
    return name, {k: sorted(v) for k, v in peers.items()}


def build_payload(session: Optional[str] = None, *, setups_path: Optional[str] = None,
                  archetypes_path: Optional[str] = None, write: bool = True, out: Optional[str] = None) -> dict:
    """Edge readings for the current snipe and archetype candidates, at the latest session."""
    import regime as RGM
    setups_path = setups_path or os.path.join(WEB, "public", "data", "setups.json")
    archetypes_path = archetypes_path or os.path.join(WEB, "public", "data", "archetypes.json")
    out = out or os.path.join(WEB, "public", "data", "jlaw_edges.json")
    sn = (_read_json(setups_path) or {}).get("snipes") or {}
    session = session or sn.get("session") or (_read_json(archetypes_path) or {}).get("session")
    if not session:
        raise ValueError("no session in setups.json or archetypes.json")
    frames = RGM.load_frames(upto=session, sessions=400, refresh=False)
    m = Market.from_panel(RGM.panel(frames, upto=session, etf=RGM.etf_symbols(), max_rows=None))
    if m.dates[-1] != session:
        raise ValueError(f"no bars for {session} (latest {m.dates[-1]})")
    t = len(m.dates) - 1
    theme_name, theme_peers = _theme_members(session)
    results, coverage = _results_index([os.path.join(SAT, "design", "data", "feeds", "ep_earnings_merged.jsonl"),
                                        os.path.join(SAT, "design", "data", "feeds", "announcements.jsonl")], asof=session)
    rows = []
    for c in sn.get("candidates") or []:
        if not c.get("plan"):
            continue
        rows.append(dict(s=c["s"], source="snipes", tag=c.get("tag"), status=c.get("status"), px=c.get("px"),
                         plan=c["plan"], theme=c.get("theme")))
    for c in (_read_json(archetypes_path) or {}).get("candidates") or []:
        if c.get("archetype") not in ("UR_PULLBACK", "dEP", "EP", "EP_SPRING", "STRETCH_SNAPBACK"):
            continue
        rows.append(dict(s=c["s"], source="archetypes", tag=c.get("archetype"), status=c.get("status"), px=c.get("px"),
                         plan=None, theme=None))
    seen, uniq = set(), []
    for r in rows:
        if r["s"] in seen:
            continue
        seen.add(r["s"]); uniq.append(r)
    out_rows = []
    for r in uniq:
        s = r["s"]
        confl = confluence(m, s, t)          # the rule's own 5-session pullback low stays authoritative
        wk = weekly_support(m, s, t)
        mom = momentum_first(m, s, t, results=results, coverage=coverage)
        symp = sympathy(m, s, t, peers=theme_peers.get(s, ()), catalysts=results)
        zc = None
        px = r.get("px")
        if r.get("plan") and px and r["plan"].get("entry"):
            zc = zero_cost_point(r["plan"]["entry"], px)
        out_rows.append(dict(s=s, source=r["source"], tag=r.get("tag"), status=r.get("status"), px=px,
                             theme=r.get("theme") or theme_name.get(s),
                             confluence=confl, weekly=wk, momentum=mom, sympathy=symp, zeroCost=zc))
    got = [x for x in out_rows if x["confluence"].get("available")]
    doc = dict(schema=SCHEMA, version=VERSION, session=session, generated=_now(),
               status="PROVISIONAL - untested. A reading, not an edge claim; the study is tools/testlab/study_jlaw.py",
               defs=DEFS, coverage=dict(panelSessions=len(m.dates), symbols=len(m.syms),
                                        resultsFrom=coverage[0] if coverage else None,
                                        resultsTo=coverage[1] if coverage else None,
                                        catalystNote=("results feeds start 2026-07-01 (earnings) / 2025-12-01 (announcements): "
                                                      "catalyst is blank, not false, before that")),
               counts=dict(candidates=len(out_rows), withConfluence=len(got),
                           stack3=sum(1 for x in got if x["confluence"]["count"] >= 3),
                           weeklySupport=sum(1 for x in out_rows if x["weekly"].get("present")),
                           momentumFirst=sum(1 for x in out_rows if x["momentum"].get("present")),
                           sympathy=sum(1 for x in out_rows if x["sympathy"].get("present"))),
               rows=out_rows)
    if write:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        write_json_atomic(out, doc, ensure_ascii=False, separators=(",", ":"))
    return doc


def _now():
    import datetime as dt
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="J Law edge readings for the latest session")
    ap.add_argument("--session")
    ap.add_argument("--setups")
    ap.add_argument("--archetypes")
    ap.add_argument("--out")
    ap.add_argument("--no-write", action="store_true")
    a = ap.parse_args(argv)
    doc = build_payload(a.session, setups_path=a.setups, archetypes_path=a.archetypes,
                        write=not a.no_write, out=a.out)
    print(json.dumps(dict(session=doc["session"], counts=doc["counts"], written=not a.no_write)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

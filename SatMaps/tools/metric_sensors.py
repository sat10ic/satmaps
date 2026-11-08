# tools/metric_sensors.py - pure-OHLCV sensors for the RTS cohort (metrics-integration plan T2.2).
# Attribution-ID: attr-satmaps-metric-sensors-20260920-158
#
#   adrmax      -> imported VERBATIM from tools/v10_range_eval.py
#                  (THRUST_ADRMAX_V1, ledger EXP-THRUST-ADRMAX-V1, EXPERIMENTAL).
#                  Never a second implementation (directive F14 / one-source-of-truth).
#   everything else -> UNCALIBRATED reconstructions of closed-source descriptions.
#                  No sensor here is a trigger; composites stay display-only and H2
#                  remains the only APPROVED edge.
#
# Every function returns None (never 0, never a placeholder) when its inputs are
# missing or below warmup: a null says "unknown" and is never smoothed.
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from v10_range_eval import adrmax_thrust, range_gauge  # noqa: E402  (reuse, never rewrite)

__all__ = [
    "adrmax_thrust", "range_gauge", "range_vs_adrmax",
    "atr_wilder", "sma", "atr_mult_from_50ma", "chop_score", "vscr",
    "trend_intensity", "prior_up_move", "lod_dist",
]

TREND_SPREAD_DEADBAND = 0.005  # |ema5/ema65 - 1| below this reads as flat -> yellow
TREND_FULL_SCALE_SPREAD = 0.50  # spread at which the intensity scalar reads 100


def _clean(seq):
    return [None if v is None else float(v) for v in seq]


def sma(vals, n):
    v = _clean(vals)[-n:]
    if len(v) != n or any(x is None for x in v):
        return None
    return sum(v) / n


def atr_wilder(highs, lows, closes, n=14):
    """Mean of the last n true ranges. Per the plan: a simple mean, NOT Wilder's
    recursive smoothing - labelled UNCALIBRATED and deliberately not cross-compared
    against v1's ATR (which uses its own definition)."""
    h, l, c = _clean(highs), _clean(lows), _clean(closes)
    if len(c) < n + 1:
        return None
    trs = []
    for i in range(1, len(c)):
        if h[i] is None or l[i] is None or c[i - 1] is None:
            trs.append(None)
            continue
        trs.append(max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1])))
    trs = trs[-n:]
    if any(x is None for x in trs):
        return None
    return sum(trs) / n


def atr_mult_from_50ma(highs, lows, closes):
    """How many 14-session ATRs the close sits above its own 50-session SMA."""
    c = _clean(closes)
    atr, s50 = atr_wilder(highs, lows, closes), sma(closes, 50)
    if atr is None or s50 in (None, 0) or not c or c[-1] in (None, 0):
        return None
    b_pct = (c[-1] / s50 - 1) * 100.0
    a_pct = atr / c[-1] * 100.0
    return None if a_pct == 0 else round(b_pct / a_pct, 2)


def chop_score(opens, highs, lows, closes, n=14):
    """0-100; 100 = every bar closed dead-centre inside its range (pure chop).
    Bars with no range (high == low) carry no information and are skipped;
    if none is usable the answer is None, never 0 by fiat."""
    o, h, l, c = _clean(opens), _clean(highs), _clean(lows), _clean(closes)
    vals = []
    for i in range(max(0, len(c) - n), len(c)):
        if None in (o[i], h[i], l[i], c[i]) or h[i] == l[i]:
            continue
        vals.append(1.0 - abs(c[i] - o[i]) / (h[i] - l[i]))
    return None if not vals else round(100.0 * sum(vals) / len(vals), 1)


def vscr(volumes, closes, n=90, avg_n=50):
    """Volume-scaled close ratio (reconstruction): sum over the last n sessions of
    (up-day volume / 50-session average volume) / 100. Up-day = close > prior close.
    Sessions without a full average-volume window are skipped; None if none qualifies."""
    v, c = _clean(volumes), _clean(closes)
    total, used = 0.0, 0
    for i in range(max(1, len(c) - n), len(c)):
        if v[i] is None or c[i] is None or c[i - 1] is None:
            continue
        win = [x for x in v[max(0, i - avg_n):i] if x is not None]
        if len(win) < avg_n:
            continue
        if c[i] > c[i - 1]:
            total += (v[i] / (sum(win) / len(win))) / 100.0
            used += 1
    return round(total, 3) if used else None


def _ema_series(vals, n):
    k = 2 / (n + 1)
    e = None
    out = []
    for v in vals:
        e = v if e is None else v * k + e * (1 - k)
        out.append(e)
    return out


def trend_intensity(closes, fast=5, slow=65, lookback=500):
    """UNCALIBRATED reconstruction. ratio = EMA5 / EMA65 today;
    scalar = |ratio - 1| as a percentage of a 10% full-scale spread, capped at 100
    (monotone in the very quantity the name implies, unlike a position-in-its-own-
    history reading, which collapses toward 0 as a ramp matures);
    regime = direction of the spread with a 0.5% dead-band (flat -> yellow), so a
    monotone uptrend reads green and a monotone downtrend reads red."""
    c = [x for x in _clean(closes)[-lookback:] if x is not None]
    if len(c) < slow + 10:
        return None
    e5, e65 = _ema_series(c, fast), _ema_series(c, slow)
    ratios = [e5[i] / e65[i] for i in range(slow, len(c)) if e65[i]]
    if not ratios:
        return None
    r = ratios[-1]
    spread = r - 1.0
    scalar = 100.0 * min(1.0, abs(spread) / TREND_FULL_SCALE_SPREAD)
    if abs(spread) <= TREND_SPREAD_DEADBAND:
        regime = 'yellow'
    else:
        regime = 'green' if spread > 0 else 'red'
    return {'ratio': round(r, 4), 'scalar': round(scalar, 1), 'regime': regime}


def prior_up_move(opens, highs, lows, closes, lookback=120):
    """Prior up-move inside the lookback window: from the lowest close (before the
    highest close) to the highest close, plus the pullback since. Honest-unavailable
    below 30 sessions or when the high is the first bar (no leg to measure)."""
    o, h, l, c = _clean(opens), _clean(highs), _clean(lows), _clean(closes)
    n = min(len(c), lookback)
    o, h, l, c = o[-n:], h[-n:], l[-n:], c[-n:]
    if len(c) < 30:
        return None
    hi_i = max(range(len(c)), key=lambda i: c[i] if c[i] is not None else -1e18)
    if hi_i == 0:
        return None
    lo_i = min(range(hi_i), key=lambda i: c[i] if c[i] is not None else 1e18)
    if c[lo_i] in (None, 0) or c[hi_i] is None:
        return None
    prior_up = (c[hi_i] / c[lo_i] - 1) * 100.0
    greens = sum(1 for i in range(lo_i + 1, hi_i + 1)
                 if o[i] is not None and c[i] is not None and c[i] > o[i])
    lows_after = [l[i] for i in range(hi_i + 1, len(l)) if l[i] is not None]
    pb = (c[hi_i] - min(lows_after)) / c[hi_i] * 100.0 if lows_after else 0.0
    return {'priorUpPct': round(prior_up, 1), 'greenCount': greens, 'pullbackPct': round(pb, 1)}


def lod_dist(highs, lows, closes):
    """Low-of-day distance from the close, in 14-session ATR units."""
    l, c = _clean(lows), _clean(closes)
    atr = atr_wilder(highs, lows, closes)
    if atr in (None, 0) or not c or not l or c[-1] is None or l[-1] is None:
        return None
    return round((c[-1] - l[-1]) / atr, 2)


def range_vs_adrmax(today_range, adrmax):
    """Today's range as a multiple of ADRMAX. None when either input is missing or
    ADRMAX is degenerate; never 0 or 1 by fiat."""
    if today_range is None or adrmax in (None, 0):
        return None
    return round(float(today_range) / float(adrmax), 3)

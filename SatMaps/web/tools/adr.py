"""The one ADR20 definition for SatMaps ("edge_v1").

    ADR% = mean(High - Low over the PRIOR 20 bars, today excluded) / today's close * 100

Same as the frozen unidesk definition (unidesk/momentum/features/adr_atr.py: adr(), exclusive prior window) divided by
today's close, which is what web/tools/build_edge.py and build_theme_matrix.py already do. Two things are added on top:

  1. Corporate-action guard. Bhavcopy prices are NOT adjusted for splits / bonuses / consolidations. A bar whose close or
     open sits outside [0.55, 1.80] x the previous close is a scale break (NSE circuit bands cap real moves at 20%; the
     same band is used by corporate_action_suspect() in build_theme_matrix.py). The break's price ratio is snapped to the
     nearest standard corporate-action ratio (1/2, 1/3, 1/4, 1/5, 1/10, 2/3, 3/4, 4/5 and their inverses) when it is
     within 6%; every bar BEFORE the break is then rescaled by that ratio (H, L, C), so the window stays whole and a split
     does not blank the name for weeks (reason "ok_split_rescaled"). If the ratio does not snap, the window is cut to the
     bars from the break forward (reason "ok_split_truncated"); too few bars left -> None.
  2. No magic defaults. Missing / short / broken input returns None, never 0, 2.5 or 99.

Arrays are oldest -> newest and END AT "TODAY". Callers pass plain lists, tuples, numpy arrays or pandas Series
(anything float() can read element-wise). NaN / non-positive / H<L bars among the PRIOR bars are skipped (a suspended
day is not a zero-range day); today's bar must be valid or the answer is None.

min_bars: fewest prior bars accepted (default 15). Young IPOs pass 5. Up to 20 prior bars are always used when they exist.

stdlib only. Import it as `from adr import adr20_pct` (web/tools is on sys.path for every web producer; see the
location note in the Phase-A report for build_theme_matrix.py).
"""
from __future__ import annotations

import math
from typing import NamedTuple, Optional, Sequence

ADR_DEFINITION = "edge_v1: mean(H-L, prior 20 bars) / close_today * 100; split-guarded; None if < min_bars"
WINDOW = 20            # prior bars averaged (today excluded)
MIN_BARS_DEFAULT = 15
SPLIT_LO = 0.55        # close/prev_close or open/prev_close at or below -> scale break
SPLIT_HI = 1.80        # ... at or above -> scale break (reverse split / consolidation)
SNAP_TOL = 0.06        # a break ratio snaps to a standard ratio when within 6% (relative)
_STD = (1/2, 1/3, 1/4, 1/5, 1/10, 2/3, 3/4, 4/5)
STD_RATIOS = tuple(sorted(set(_STD) | {1 / x for x in _STD}))   # splits/bonuses (<1) and consolidations (>1)

# detail reasons (also used by the diff report)
OK = "ok"
OK_TRUNCATED = "ok_split_truncated"
OK_RESCALED = "ok_split_rescaled"
NO_DATA = "no_data"
BAD_TODAY = "bad_today_bar"
SHORT_HISTORY = "short_history"
SPLIT_SHORT = "split_leaves_too_few_bars"


class AdrDetail(NamedTuple):
    value: Optional[float]      # ADR % of today's close, unrounded; None when not computable
    reason: str                 # one of the constants above
    n_bars: int                 # prior bars actually averaged (0 when value is None for lack of bars)
    break_back: Optional[int]   # sessions back from today where the latest scale break sits (None = none in window)
    break_ratio: Optional[float]   # raw price ratio (new/old) at the latest break
    snapped_ratio: Optional[float] = None   # the standard ratio the pre-break bars were rescaled by (None = truncated / no break)


def _num(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return math.nan
    return v


def _snap(candidates):
    """Nearest standard ratio over the out-of-band candidate ratios; None when none is within SNAP_TOL."""
    best = None
    for r in candidates:
        for s in STD_RATIOS:
            e = abs(r / s - 1.0)
            if e <= SNAP_TOL and (best is None or e < best[0]):
                best = (e, s)
    return None if best is None else best[1]


def adr20_detail(highs: Sequence, lows: Sequence, closes: Sequence, opens: Optional[Sequence] = None, *,
                 min_bars: int = MIN_BARS_DEFAULT) -> AdrDetail:
    if not 1 <= int(min_bars) <= WINDOW:
        raise ValueError(f"min_bars must be in 1..{WINDOW}, got {min_bars!r}")
    n = len(highs)
    if len(lows) != n or len(closes) != n or (opens is not None and len(opens) != n):
        raise ValueError("highs, lows, closes (and opens) must have equal length")
    if n == 0:
        return AdrDetail(None, NO_DATA, 0, None, None)

    # today's bar must be a real print
    th, tl, tc = _num(highs[-1]), _num(lows[-1]), _num(closes[-1])
    to = _num(opens[-1]) if opens is not None else math.nan
    if not (math.isfinite(th) and math.isfinite(tl) and math.isfinite(tc)) or tc <= 0 or tl <= 0 or th < tl:
        return AdrDetail(None, BAD_TODAY, 0, None, None)

    # walk back from today collecting valid bars until WINDOW prior bars (+ today) are held
    bars = [(th, tl, tc, to)]                      # newest first: (h, l, c, o)
    i = n - 2
    while i >= 0 and len(bars) < WINDOW + 1:
        h, l, c = _num(highs[i]), _num(lows[i]), _num(closes[i])
        if math.isfinite(h) and math.isfinite(l) and math.isfinite(c) and c > 0 and l > 0 and h >= l:
            bars.append((h, l, c, _num(opens[i]) if opens is not None else math.nan))
        i -= 1
    bars.reverse()                                 # oldest first; bars[-1] is today
    m = len(bars)

    # scale breaks, newest first. A snappable break rescales every older bar; an un-snappable one cuts the window there.
    scale = [1.0] * m                              # multiplier taking bar i onto today's price scale
    f = 1.0
    first = 0                                      # first usable bar
    latest_back = latest_ratio = latest_snap = None
    rescaled = truncated = False
    for j in range(m - 1, 0, -1):
        pc = bars[j - 1][2]
        rc = bars[j][2] / pc
        ro = bars[j][3] / pc if math.isfinite(bars[j][3]) else None
        out_c = rc <= SPLIT_LO or rc >= SPLIT_HI
        out_o = ro is not None and (ro <= SPLIT_LO or ro >= SPLIT_HI)
        if out_c or out_o:
            cands = ([rc] if out_c else []) + ([ro] if out_o else [])
            snap = _snap(cands)
            if latest_back is None:
                latest_back, latest_ratio, latest_snap = m - 1 - j, (rc if out_c else ro), snap
            if snap is None:
                first = j; truncated = True
                break
            f *= snap; rescaled = True
        scale[j - 1] = f
    prior = [(b[0] * sc, b[1] * sc) for b, sc in zip(bars[first:m - 1], scale[first:m - 1])]
    if len(prior) < int(min_bars):
        reason = SPLIT_SHORT if truncated else SHORT_HISTORY
        return AdrDetail(None, reason, len(prior), latest_back, latest_ratio, latest_snap)
    adr = sum(h - l for h, l in prior) / len(prior) / tc * 100.0
    reason = OK_TRUNCATED if truncated else OK_RESCALED if rescaled else OK
    return AdrDetail(adr, reason, len(prior), latest_back, latest_ratio, latest_snap)


def adr20_pct(highs: Sequence, lows: Sequence, closes: Sequence, opens: Optional[Sequence] = None, *,
              min_bars: int = MIN_BARS_DEFAULT) -> Optional[float]:
    """ADR20 as % of today's close (unrounded float), or None. See the module docstring for the full contract."""
    return adr20_detail(highs, lows, closes, opens, min_bars=min_bars).value

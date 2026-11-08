"""Tightness and breadth helpers for the FLOW coil ladder and the group heat strip (VISUAL_REDESIGN_SPEC_2026-11-01 sections 0.1, 3.1, 3.2).

Two different numbers were being called "range" or "tightness":
  * adr20Pct: the 20-session average daily range in % of close (the old flowCohort.rmv). It is a volatility level, not tightness.
  * rmvTrue: the RMV that build_theme_matrix.py writes to today_slice.json rows[].rmv (RMV_TIGHT_LEVEL 15). Low = tight.
Only rmvTrue may drive the coil rule.

Pure functions, no I/O except load_slice_rmv (a path argument; tests pass tmp_path)."""
import json
import math
import os

RMV_ULTRA = 10.0      # spec 3.1: ULTRA <= 10
RMV_TIGHT = 15.0      # TIGHT <= 15 (build_theme_matrix RMV_TIGHT_LEVEL)
RMV_NEAR = 25.0       # NEAR 15-25, LOOSE > 25; the prime coil zone is RMV <= 25
PRIME_RS_MIN = 85     # the classic FLOW zone: RS >= 85 (flowCohort.rsPct)
UP20_SESSIONS = 20    # heat strip window (spec 3.2)


def _finite(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def adr20_pct(highs, lows, closes, n=20):
    """Average daily range in % of close over the last n bars: mean((h - l) / c * 100). None when fewer than n bars or a close is not positive."""
    if n <= 0 or len(closes) < n or len(highs) < n or len(lows) < n:
        return None
    tot = 0.0
    for i in range(len(closes) - n, len(closes)):
        c = closes[i]
        if not _finite(c) or c <= 0:
            return None
        tot += (highs[i] - lows[i]) / c * 100.0
    return tot / n


def tight_state(rmv):
    """ULTRA / TIGHT / NEAR / LOOSE from the true RMV (spec 3.1). None when the RMV is missing."""
    if not _finite(rmv):
        return None
    if rmv <= RMV_ULTRA:
        return 'ULTRA'
    if rmv <= RMV_TIGHT:
        return 'TIGHT'
    if rmv <= RMV_NEAR:
        return 'NEAR'
    return 'LOOSE'


def prime_coil(rs, rmv_true):
    """True when the stock is strong (RS >= 85) and coiling on the true RMV (<= 25). Missing either input is False, never True."""
    return _finite(rs) and _finite(rmv_true) and rs >= PRIME_RS_MIN and rmv_true <= RMV_NEAR


def rmv_by_symbol(slice_rows):
    """{symbol: true RMV} from today_slice rows. Rows without a finite rmv are left out."""
    out = {}
    for r in slice_rows or []:
        s = r.get('s')
        if s and _finite(r.get('rmv')):
            out[s] = float(r['rmv'])
    return out


def load_slice_rmv(path):
    """(rmv_by_symbol, note). An unreadable slice gives ({}, reason): the caller then writes rmvTrue = None, never a guessed value."""
    if not os.path.exists(path):
        return {}, f'today_slice missing: {path}'
    try:
        with open(path, encoding='utf-8') as f:
            doc = json.load(f)
    except (OSError, ValueError) as e:
        return {}, f'today_slice unreadable: {e}'
    return rmv_by_symbol(doc.get('rows')), 'ok'


def window_dates(index_dates, session, k=UP20_SESSIONS):
    """The last k market sessions on or before `session`, oldest first. Dates after the session are dropped here (no look-ahead)."""
    ds = sorted({str(d)[:10] for d in index_dates if str(d)[:10] <= session})
    return ds[-k:]


def member_daily_returns(candles, session, dates, bad=()):
    """{date: daily return in %} for one stock from candle rows [.., close at 3, date at 5].

    Only dates in `dates` (already capped at the session) are used. A day listed in `bad` (bad-price days) is left out, as are days
    whose previous row is missing. Candle rows after the session never contribute a return, even if present on disk."""
    wanted = set(dates)
    skip = {str(b)[:10] for b in bad}
    out = {}
    for i in range(1, len(candles)):
        d = str(candles[i][5])[:10]
        if d > session or d not in wanted or d in skip:
            continue
        prev, cur = candles[i - 1][3], candles[i][3]
        if _finite(prev) and prev and _finite(cur):
            out[d] = (cur / prev - 1.0) * 100.0
    return out


def up20_series(member_returns, dates):
    """[date, upPct, n] per date. upPct = % of members whose return that session is above zero, rounded; n = members with a return that day.
    upPct and n are None / 0 on a day with no member data. Always one entry per date (length 20 for a full window)."""
    out = []
    for d in dates:
        vals = [m[d] for m in member_returns if d in m and _finite(m[d])]
        n = len(vals)
        up = sum(1 for v in vals if v > 0)
        out.append([d, round(100.0 * up / n) if n else None, n])
    return out

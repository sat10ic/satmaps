"""Stockbee / mericourt / PrimeTrading feature reimplementations for SatMaps (NSE EOD).

Standalone module. Every public function takes numpy/pandas arrays of ONE
stock's daily OHLCV bars, oldest -> newest, and returns either:
  - the value for the LAST bar (scalar functions), or
  - a `*_series` vectorised variant (same length as input, NaN where
    insufficient history) where that is cheap to produce.

Fail-closed policy: every feature returns NaN (or "N/A" for string-status
fields) when there is not enough history to compute it honestly. A pattern
must never read as "passed" just because its inputs were missing — this
mirrors the fail-closed guards in the source Pine scripts (e.g.
`stockbee_screener_mb_ep.txt:293-295`, `:455-457`).

Sources (read-only study, no Pine code copied — every formula below is a
from-scratch reimplementation from the rule text / reviewed Pine source):
  - design/MERICOURT_SCRIPTS_REVIEW_2026-09-27.md (rows 54-74)
  - design/knowledge/PRIMETRADING_DIGEST_2026-09-27.md
  - design/knowledge/PRIMETRADING_GAP_ANALYSIS_2026-09-27.md (rows 75-82)
  - indicators/15_stockbee_mericourt/stockbee_screener_mb_ep.txt
  - indicators/15_stockbee_mericourt/clean_volume_suv.txt
  - indicators/16_primetrading/21dma_structure_v7.3.pine.txt
  - indicators/16_primetrading/21dma_structure_cycle_counter_v1.1.pine.txt

NSE re-derivation notice: every USD/US-liquidity floor in the source
scripts (9M-share volume flag, $10 price floors, $25M sales floor, etc.)
is explicitly OUT of scope here. Liquidity-gated features below expose a
`liquidity floor` as a caller-supplied parameter defaulting to None
(gate disabled) — never a hardcoded USD or flat-share number. Re-derive
the NSE floor (₹ turnover or ADR-relative) before using these in
production; see MERICOURT_SCRIPTS_REVIEW_2026-09-27.md §1.1/§1.3.

Author-claimed calibrations (ATR-extension "51% retracement at >=7 ATR",
NAF percentile bands, IFS weights, etc.) are explicitly NOT reused here —
this module only reimplements the mechanical formulas, never the
unverified author thresholds beyond the ones the ask itself specified
(extMa70/extMa50 bands are the author's own stated bands, marked
uncalibrated below per the task instruction).
"""

from __future__ import annotations

import math
from typing import Optional

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Generic numeric helpers (not part of the public feature API)
# ---------------------------------------------------------------------------

def _arr(x) -> np.ndarray:
    return np.asarray(x, dtype=float)


def _sma_series(x, n: int) -> np.ndarray:
    """Simple moving average, NaN for the first n-1 bars."""
    s = pd.Series(_arr(x))
    return s.rolling(n, min_periods=n).mean().to_numpy()


def _ema_series(x, n: int) -> np.ndarray:
    """EMA seeded with the SMA of the first n bars (TradingView ta.ema
    convention), NaN before that seed. Recursive after the seed with
    alpha = 2/(n+1)."""
    x = _arr(x)
    out = np.full(x.shape, np.nan)
    if len(x) < n:
        return out
    alpha = 2.0 / (n + 1.0)
    out[n - 1] = np.mean(x[:n])
    for i in range(n, len(x)):
        out[i] = alpha * x[i] + (1.0 - alpha) * out[i - 1]
    return out


def _wilder_rma(x, n: int) -> np.ndarray:
    """Wilder's running moving average (used for ATR): seeded with the
    SMA of the first n values, then out[i] = (out[i-1]*(n-1) + x[i]) / n."""
    x = _arr(x)
    out = np.full(x.shape, np.nan)
    if len(x) < n:
        return out
    out[n - 1] = np.mean(x[:n])
    for i in range(n, len(x)):
        out[i] = (out[i - 1] * (n - 1) + x[i]) / n
    return out


def _true_range(high, low, close) -> np.ndarray:
    high, low, close = _arr(high), _arr(low), _arr(close)
    n = len(close)
    tr = np.full(n, np.nan)
    if n == 0:
        return tr
    tr[0] = high[0] - low[0]
    for i in range(1, n):
        tr[i] = max(
            high[i] - low[i],
            abs(high[i] - close[i - 1]),
            abs(low[i] - close[i - 1]),
        )
    return tr


def atr_series(high, low, close, n: int = 14) -> np.ndarray:
    """Wilder ATR(n). NaN until n+1 bars of history exist."""
    tr = _true_range(high, low, close)
    return _wilder_rma(tr, n)


def _percentrank_series(x, length: int) -> np.ndarray:
    """Percent rank of the current value within the trailing window of
    `length` PRIOR bars plus itself (length+1 total): the percentage of
    those prior `length` values strictly less than the current one.
    Matches the common ta.percentrank(source, length) convention.
    Requires i >= length (i.e. `length` prior bars must exist) else NaN.
    """
    x = _arr(x)
    n = len(x)
    out = np.full(n, np.nan)
    for i in range(n):
        if i < length or np.isnan(x[i]):
            continue
        window = x[i - length:i]
        if np.any(np.isnan(window)):
            continue
        out[i] = 100.0 * np.sum(window < x[i]) / length
    return out


def _pop_std_series(x, n: int) -> np.ndarray:
    """Population (ddof=0) rolling standard deviation, matching Pine's
    ta.stdev default."""
    s = pd.Series(_arr(x))
    return s.rolling(n, min_periods=n).std(ddof=0).to_numpy()


def _pct_change_today(close) -> np.ndarray:
    close = _arr(close)
    out = np.full(close.shape, np.nan)
    out[1:] = np.where(close[:-1] != 0, (close[1:] - close[:-1]) / close[:-1] * 100.0, np.nan)
    return out


def _last(x) -> float:
    x = _arr(x)
    if len(x) == 0 or np.isnan(x[-1]):
        return float("nan")
    return float(x[-1])


def _last_bool(x) -> Optional[bool]:
    """Last element of a boolean/NaN-capable object array -> Python bool or None."""
    if len(x) == 0:
        return None
    v = x[-1]
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return None
    return bool(v)


# ---------------------------------------------------------------------------
# TI65 — Trend Intensity (mericourt §1.1 / §1.3; stockbee_screener_mb_ep.txt:388-389)
# ---------------------------------------------------------------------------

def ti65_series(close) -> np.ndarray:
    """SMA7(close) / SMA65(close). NaN until 65 bars exist."""
    avg7 = _sma_series(close, 7)
    avg65 = _sma_series(close, 65)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(avg65 > 0, avg7 / avg65, np.nan)
    return out


def ti65(close) -> float:
    return _last(ti65_series(close))


# ---------------------------------------------------------------------------
# ATRP and percentile-rank tightness (stockbee_screener_mb_ep.txt:401-448)
# ---------------------------------------------------------------------------

def atrp_series(high, low, close, n: int = 14) -> np.ndarray:
    """ATR(n) / close * 100."""
    atr = atr_series(high, low, close, n)
    close = _arr(close)
    with np.errstate(divide="ignore", invalid="ignore"):
        return atr / close * 100.0


def atrp(high, low, close, n: int = 14) -> float:
    return _last(atrp_series(high, low, close, n))


def atrp_pctile_126(high, low, close, n: int = 14) -> float:
    return _last(_percentrank_series(atrp_series(high, low, close, n), 126))


def atrp_pctile_20(high, low, close, n: int = 14) -> float:
    return _last(_percentrank_series(atrp_series(high, low, close, n), 20))


# ---------------------------------------------------------------------------
# Bollinger Band Width tightness (stockbee_screener_mb_ep.txt:422-434)
# ---------------------------------------------------------------------------

def bbw_series(close, n: int = 20, mult: float = 2.0) -> np.ndarray:
    """(2*mult*stdev(close,n)) / SMA(close,n) * 100 — i.e. band width as a
    percentage of the middle band. mult=2.0 (2-sigma bands) reproduces the
    source's `4*stdev/middle*100`."""
    mid = _sma_series(close, n)
    std = _pop_std_series(close, n)
    with np.errstate(divide="ignore", invalid="ignore"):
        return (2.0 * mult * std / mid) * 100.0


def bbw(close, n: int = 20, mult: float = 2.0) -> float:
    return _last(bbw_series(close, n, mult))


def bbw_pctile_126(close, n: int = 20, mult: float = 2.0) -> float:
    return _last(_percentrank_series(bbw_series(close, n, mult), 126))


def bbw_pctile_20(close, n: int = 20, mult: float = 2.0) -> float:
    return _last(_percentrank_series(bbw_series(close, n, mult), 20))


# ---------------------------------------------------------------------------
# Reliability score + 4-state actionability (stockbee_screener_mb_ep.txt:413-458)
# ---------------------------------------------------------------------------

def reliability_series(high, low, close) -> np.ndarray:
    """reliability = clamp((ti65-0.95)*5, 0, 1) * (1 - atrp_pctile_126/100).
    NaN before 126 bars of ATRP-percentile history exist."""
    ti = ti65_series(close)
    ti_norm = np.clip((ti - 0.95) * 5.0, 0.0, 1.0)
    pctl126 = _percentrank_series(atrp_series(high, low, close), 126)
    return ti_norm * (1.0 - pctl126 / 100.0)


def reliability(high, low, close) -> float:
    return _last(reliability_series(high, low, close))


def reliability_status_series(high, low, close) -> np.ndarray:
    """CONFIRMED / CAUTION / EMERGING / AVOID / N/A (object dtype array).
    N/A when reliability or the 20-day tightness confirmation is NaN
    (i.e. < 126 bars of history) — fail-closed per
    stockbee_screener_mb_ep.txt:455-457."""
    rel = reliability_series(high, low, close)
    atrp_s = atrp_series(high, low, close)
    pctl20 = _percentrank_series(atrp_s, 20)
    tightness_20 = (100.0 - pctl20) / 100.0
    n = len(rel)
    out = np.empty(n, dtype=object)
    for i in range(n):
        if np.isnan(rel[i]) or np.isnan(tightness_20[i]):
            out[i] = "N/A"
        elif rel[i] >= 0.12:
            out[i] = "CONFIRMED" if tightness_20[i] >= 0.50 else "CAUTION"
        else:
            out[i] = "EMERGING" if tightness_20[i] >= 0.50 else "AVOID"
    return out


def reliability_status(high, low, close) -> str:
    s = reliability_status_series(high, low, close)
    return s[-1] if len(s) else "N/A"


# ---------------------------------------------------------------------------
# ATR-multiple extension-risk banding (stockbee_screener_mb_ep.txt:359-386)
# Author thresholds — UNCALIBRATED for NSE. Do not treat the band cut-points
# as validated; see MERICOURT_SCRIPTS_REVIEW_2026-09-27.md row 68 Risks.
# ---------------------------------------------------------------------------

def ext_atr_ma70_series(high, low, close) -> np.ndarray:
    """(close - SMA70) / ATR14."""
    ma70 = _sma_series(close, 70)
    atr14 = atr_series(high, low, close, 14)
    close = _arr(close)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(atr14 > 0, (close - ma70) / atr14, np.nan)


def ext_atr_ma70(high, low, close) -> float:
    return _last(ext_atr_ma70_series(high, low, close))


def ext_band_ma70(high, low, close) -> str:
    """Safe <6, Elevated 6-7, Extended 7-8, Danger >8, Below MA <0.
    Author-claimed bands (uncalibrated for NSE) — reuse only as a
    directional prior, see module docstring."""
    v = ext_atr_ma70(high, low, close)
    if math.isnan(v):
        return "N/A"
    if v < 0:
        return "Below MA"
    if v < 6:
        return "Safe"
    if v < 7:
        return "Elevated"
    if v < 8:
        return "Extended"
    return "Danger"


def ext_atr_ma50_series(high, low, close) -> np.ndarray:
    """(close - SMA50) / ATR14."""
    ma50 = _sma_series(close, 50)
    atr14 = atr_series(high, low, close, 14)
    close = _arr(close)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(atr14 > 0, (close - ma50) / atr14, np.nan)


def ext_atr_ma50(high, low, close) -> float:
    return _last(ext_atr_ma50_series(high, low, close))


def ext_band_ma50(high, low, close) -> str:
    """Below MA <0, Normal 0-7, Elevated 7-10, Severe >10 (author bands,
    uncalibrated for NSE — stockbee_screener_mb_ep.txt:359-370)."""
    v = ext_atr_ma50(high, low, close)
    if math.isnan(v):
        return "N/A"
    if v < 0:
        return "Below MA"
    if v < 7:
        return "Normal"
    if v < 10:
        return "Elevated"
    return "Severe"


# ---------------------------------------------------------------------------
# EMA21 structure (state + buyable zone)
# Sources: PRIMETRADING_DIGEST_2026-09-27.md §1/§5 ("21dma-structure",
# buyable zone "within 1x ATR of 21dma-structure; avoid buying more than
# 1xATR above it") and indicators/16_primetrading/21dma_structure_v7.3.pine.txt
# (triple EMA21 of high/close/low, "isRising"/"isFalling" = all 3 MAs moved
# the same direction vs the prior bar).
#
# Assumption: buyable_zone = ema21_low <= close <= ema21_high + 1*ATR14 —
# i.e. not below the structure's low band, and not more than 1xATR above
# its high band. The digest's "0 to 1xATR from the 21-EMA" (§4, Liquid
# Leaders pullback scan) is the single-EMA version of the same rule; the
# triple-band version anchors the +1xATR allowance off ema21_high (the top
# of the neutral cloud) since that is the structure's own upper edge in
# the reviewed Pine source. Tell me if a different anchor was intended.
# ---------------------------------------------------------------------------

def ema21_high_series(high) -> np.ndarray:
    return _ema_series(high, 21)


def ema21_low_series(low) -> np.ndarray:
    return _ema_series(low, 21)


def ema21_close_series(close) -> np.ndarray:
    return _ema_series(close, 21)


def ema21_state_series(high, low, close) -> np.ndarray:
    """RISING if all three EMA21 bands (high/close/low) rose vs the prior
    bar, FALLING if all three fell, else FLAT."""
    eh = ema21_high_series(high)
    ec = ema21_close_series(close)
    el = ema21_low_series(low)
    n = len(ec)
    out = np.empty(n, dtype=object)
    for i in range(n):
        if i == 0 or np.isnan(eh[i]) or np.isnan(ec[i]) or np.isnan(el[i]) \
                or np.isnan(eh[i - 1]) or np.isnan(ec[i - 1]) or np.isnan(el[i - 1]):
            out[i] = "N/A"
            continue
        rising = eh[i] > eh[i - 1] and ec[i] > ec[i - 1] and el[i] > el[i - 1]
        falling = eh[i] < eh[i - 1] and ec[i] < ec[i - 1] and el[i] < el[i - 1]
        out[i] = "RISING" if rising else ("FALLING" if falling else "FLAT")
    return out


def ema21_state(high, low, close) -> str:
    s = ema21_state_series(high, low, close)
    return s[-1] if len(s) else "N/A"


def buyable_zone_series(high, low, close) -> np.ndarray:
    """close <= ema21_high + 1*ATR14 and close >= ema21_low. Object array
    of True/False/None (None = insufficient history)."""
    eh = ema21_high_series(high)
    el = ema21_low_series(low)
    atr14 = atr_series(high, low, close, 14)
    close = _arr(close)
    n = len(close)
    out = np.empty(n, dtype=object)
    for i in range(n):
        if np.isnan(eh[i]) or np.isnan(el[i]) or np.isnan(atr14[i]):
            out[i] = None
            continue
        out[i] = bool(close[i] <= eh[i] + atr14[i] and close[i] >= el[i])
    return out


def buyable_zone(high, low, close) -> Optional[bool]:
    return _last_bool(buyable_zone_series(high, low, close))


# ---------------------------------------------------------------------------
# 21dma-structure Cycle Counter (PrimeTrading, per-stock)
# Source: indicators/16_primetrading/21dma_structure_cycle_counter_v1.1.pine.txt
#
# Ambiguity flagged: the script's `reset_days` input ("Days Below Structure
# to Reset", default 4) is DECLARED but never referenced by the reset logic
# (`switchTrigger` is a single-bar `high < maLow` check, not an N-day
# counter — v1.1.pine.txt:70,90-95). Reimplemented here as the single-bar
# trigger actually wired up in the source, NOT an N-day reset — tell me if
# the multi-day reset was the intended behaviour and only the visible
# source is stale.
# ---------------------------------------------------------------------------

def cycle_counter_series(high, low, close, ma_len: int = 21) -> dict:
    """Returns a dict of per-bar arrays:
      'count'       - current streak of bars since the streak-start bar
                       where close was fully above (>) all three EMA(ma_len)
                       bands (high/close/low), reset on the first bar
                       whose HIGH falls below the EMA-low band.
      'z'           - z-score of the current (possibly still-open) streak
                       length against the population mean/std of all
                       COMPLETED streaks so far in this series (NaN until
                       at least one streak has completed).
    """
    mah = _ema_series(high, ma_len)
    mac = _ema_series(close, ma_len)
    mal = _ema_series(low, ma_len)
    close_a, high_a = _arr(close), _arr(high)
    n = len(close_a)
    count = np.zeros(n, dtype=float)
    zscore = np.full(n, np.nan)
    completed: list = []
    in_streak = False
    cur = 0
    for i in range(n):
        if np.isnan(mah[i]) or np.isnan(mac[i]) or np.isnan(mal[i]):
            count[i] = np.nan
            continue
        fully_above = close_a[i] > mah[i] and close_a[i] > mac[i] and close_a[i] > mal[i]
        high_below = high_a[i] < mal[i]
        if fully_above and not in_streak:
            cur = 1
            in_streak = True
        elif in_streak:
            if high_below:
                completed.append(cur)
                cur = 0
                in_streak = False
            else:
                cur += 1
        count[i] = cur
        if completed:
            zscore[i] = _zscore(cur, completed)
    return {"count": count, "z": zscore}


def _zscore(value: float, population: list) -> float:
    arr = np.asarray(population, dtype=float)
    mean = arr.mean()
    std = arr.std(ddof=0)
    if std == 0:
        return float("nan")
    return float((value - mean) / std)


def cycle_day(high, low, close, ma_len: int = 21) -> float:
    c = cycle_counter_series(high, low, close, ma_len)["count"]
    return _last(c)


def cycle_z(high, low, close, ma_len: int = 21) -> float:
    z = cycle_counter_series(high, low, close, ma_len)["z"]
    return _last(z)


# ---------------------------------------------------------------------------
# Gap-bar detection shared by Ants TTT / Ants MWG
# (stockbee_screener_mb_ep.txt:285-286: close > 1.2*close[1] and
#  (high-low) < 0.04*close)
# ---------------------------------------------------------------------------

def _gap_bar_series(high, low, close) -> np.ndarray:
    high, low, close = _arr(high), _arr(low), _arr(close)
    n = len(close)
    out = np.zeros(n, dtype=bool)
    for i in range(1, n):
        if close[i - 1] == 0:
            continue
        out[i] = (close[i] > 1.2 * close[i - 1]) and ((high[i] - low[i]) < 0.04 * close[i])
    return out


def _no_gaps_in_window(gap_bar: np.ndarray, i: int, lookback: int) -> Optional[bool]:
    """True if none of the trailing `lookback` bars (i-lookback+1..i,
    i.e. `lookback` bars including the current one) is a gap bar.
    None (fail-closed) if fewer than `lookback` bars exist yet — mirrors
    stockbee_screener_mb_ep.txt:291-295's `bar_index >= lookback` guard."""
    if i < lookback - 1:
        return None
    window = gap_bar[i - lookback + 1:i + 1]
    return bool(np.sum(window) == 0)


# ---------------------------------------------------------------------------
# Ants TTT — tight 3-bar consolidation, no gaps
# (stockbee_screener_mb_ep.txt:269-299)
# ---------------------------------------------------------------------------

def ants_ttt(close, high, low, volume, liquidity_floor: Optional[float] = None,
             gap_lookback: int = 100) -> Optional[bool]:
    """liquidity_floor: minimum of the 3 prior days' volume, in whatever
    units `volume` is supplied (shares/lakhs/₹ turnover — caller's choice).
    Default None disables the volume gate — re-derive an NSE ₹-turnover
    floor before relying on this in production
    (MERICOURT_SCRIPTS_REVIEW_2026-09-27.md §1.3 NSE-transferability note).

    Requires >= gap_lookback (default 100) bars of history; returns None
    (fail-closed, never a silent pass) below that."""
    close, high, low, volume = _arr(close), _arr(high), _arr(low), _arr(volume)
    n = len(close)
    i = n - 1
    if i < 3 or i < gap_lookback - 1:
        return None
    pct_3bar = (close[i] - close[i - 3]) / close[i - 3] * 100.0 if close[i - 3] != 0 else np.nan
    if np.isnan(pct_3bar) or abs(pct_3bar) > 1.5:
        return False
    pct_today = (close[i] - close[i - 1]) / close[i - 1] * 100.0 if close[i - 1] != 0 else np.nan
    if np.isnan(pct_today) or abs(pct_today) > 0.3:
        return False
    gap_bar = _gap_bar_series(high, low, close)
    no_gaps = _no_gaps_in_window(gap_bar, i, gap_lookback)
    if no_gaps is None or not no_gaps:
        return False if no_gaps is False else None
    if liquidity_floor is not None:
        min_vol_3d = min(volume[i - 1], volume[i - 2], volume[i - 3])
        if min_vol_3d < liquidity_floor:
            return False
    return True


# ---------------------------------------------------------------------------
# Ants Bullish (MWG) — momentum without gaps
# (stockbee_screener_mb_ep.txt:301-331)
# ---------------------------------------------------------------------------

def ants_mwg(close, high, low, volume, liquidity_floor: Optional[float] = None,
             vol_days: int = 3, gap_lookback: int = 100) -> Optional[bool]:
    """liquidity_floor: minimum volume over the trailing `vol_days` prior
    bars. Default None disables the gate — same NSE re-derivation note as
    ants_ttt."""
    close, high, low, volume = _arr(close), _arr(high), _arr(low), _arr(volume)
    n = len(close)
    i = n - 1
    if i < 30 or i < gap_lookback - 1 or i < vol_days:
        return None
    min30 = np.min(close[i - 29:i + 1])
    ti = ti65_series(close)[i]
    mom1 = (close[i] / min30) >= 1.20 if min30 != 0 else False
    mom2 = (not np.isnan(ti)) and ti >= 1.05
    if not (mom1 or mom2):
        return False
    gap_bar = _gap_bar_series(high, low, close)
    no_gaps = _no_gaps_in_window(gap_bar, i, gap_lookback)
    if no_gaps is None or not no_gaps:
        return False if no_gaps is False else None
    pct_today = (close[i] - close[i - 1]) / close[i - 1] * 100.0 if close[i - 1] != 0 else np.nan
    if np.isnan(pct_today) or abs(pct_today) > 0.4:
        return False
    if liquidity_floor is not None:
        min_vol_nd = min(volume[i - vol_days:i])
        if min_vol_nd < liquidity_floor:
            return False
    return True


# ---------------------------------------------------------------------------
# Bullish Combo (BMS)
# (stockbee_screener_mb_ep.txt:333-357)
# ---------------------------------------------------------------------------

def bullish_combo(open_, high, low, close, volume,
                   min_vol_cond1: Optional[float] = None,
                   min_vol_cond2: Optional[float] = None) -> Optional[bool]:
    """condition1: body >=2% AND continuation (|yesterday's candle body| <=
    today's body) AND prior-2-day stability (<=2%), gated on min_vol_cond1
    if given. condition2: close/prev close >=1.04 AND volume surge (today's
    volume > yesterday's) AND stability, gated on min_vol_cond2 if given.
    Either condition, plus close strength (close-low)/(high-low) >= 0.70.
    Both volume floors default None (disabled) — re-derive NSE ₹-turnover
    floors before production use."""
    open_, high, low, close, volume = (_arr(open_), _arr(high), _arr(low),
                                        _arr(close), _arr(volume))
    n = len(close)
    i = n - 1
    if i < 2 or open_[i] == 0:
        return None
    body_today = (close[i] - open_[i]) / open_[i]
    body_yday = abs(close[i - 1] - open_[i - 1])
    stability = close[i - 2] != 0 and abs(close[i - 1] / close[i - 2] - 1.0) <= 0.02

    cond1 = (body_today >= 0.02
             and (min_vol_cond1 is None or volume[i] > min_vol_cond1)
             and body_yday <= (close[i] - open_[i])
             and stability)

    cond2_breakout = close[i - 1] != 0 and (close[i] / close[i - 1]) >= 1.04
    cond2 = (cond2_breakout
             and volume[i] > volume[i - 1]
             and (min_vol_cond2 is None or volume[i] >= min_vol_cond2)
             and stability)

    day_range = high[i] - low[i]
    close_strength = (close[i] - low[i]) / day_range if day_range > 0 else np.nan
    if np.isnan(close_strength) or close_strength < 0.70:
        return False
    return bool(cond1 or cond2)


# ---------------------------------------------------------------------------
# MB4 up/down — volume-confirmed 4% move (stockbee_chart_indicator.txt:59-65,
# reimplemented per stockbee_screener_mb_ep.txt:394-399)
# ---------------------------------------------------------------------------

def mb4_up(close, volume) -> Optional[bool]:
    close, volume = _arr(close), _arr(volume)
    i = len(close) - 1
    if i < 1 or close[i - 1] == 0:
        return None
    pct = (close[i] - close[i - 1]) / close[i - 1] * 100.0
    return bool(pct >= 4.0 and volume[i] > volume[i - 1])


def mb4_down(close, volume) -> Optional[bool]:
    close, volume = _arr(close), _arr(volume)
    i = len(close) - 1
    if i < 1 or close[i - 1] == 0:
        return None
    pct = (close[i] - close[i - 1]) / close[i - 1] * 100.0
    return bool(pct <= -4.0 and volume[i] > volume[i - 1])


# ---------------------------------------------------------------------------
# Below-10SMA streak / 3-close exit
# (stockbee_screener_mb_ep.txt:472-484)
# ---------------------------------------------------------------------------

def below_10sma_streak_series(close) -> np.ndarray:
    ma10 = _sma_series(close, 10)
    close = _arr(close)
    n = len(close)
    out = np.full(n, np.nan)
    streak = 0
    for i in range(n):
        if np.isnan(ma10[i]):
            out[i] = np.nan
            continue
        if close[i] < ma10[i]:
            streak += 1
        else:
            streak = 0
        out[i] = streak
    return out


def below_10sma_streak(close) -> float:
    return _last(below_10sma_streak_series(close))


def exit_3close(close) -> Optional[bool]:
    s = below_10sma_streak(close)
    if math.isnan(s):
        return None
    return s >= 3


# ---------------------------------------------------------------------------
# SUV — Standardized Unexpected Volume (mericourt row 54)
# clean_volume_suv.txt:293-344: z-score of today's volume vs the trailing
# `lookback`-bar mean/stdev computed on volume SHIFTED by 1 bar (anti-leak:
# excludes today's own volume from its own baseline).
# ---------------------------------------------------------------------------

def suv_series(volume, lookback: int = 30) -> np.ndarray:
    volume = _arr(volume)
    shifted = np.concatenate(([np.nan], volume[:-1]))
    avg = _sma_series(shifted, lookback)
    std = _pop_std_series(shifted, lookback)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(std > 0, (volume - avg) / std, np.nan)


def suv(volume, lookback: int = 30) -> float:
    return _last(suv_series(volume, lookback))


# ---------------------------------------------------------------------------
# CumSUV — sustained-accumulation tracker (mericourt row 59)
# clean_volume_suv.txt:480-625, "Simple % Gap" reset mode ONLY.
#
# Definable from OHLCV alone: YES for Simple-Gap mode (gap % + SUV, both
# OHLCV-only). The BGU and Power-(Earnings)-Gap reset modes in the source
# additionally gate on ATR(40)-relative gap sizing (still OHLCV-only) and,
# for "Power Earnings Gap" specifically, an earnings-event marker (NOT
# OHLCV-only) — out of scope here; only Simple-% mode is reimplemented.
# Defaults below are the author's own visible input defaults
# (clean_volume_suv.txt:180-198): gap_threshold=2.5%, noise_floor=0.5,
# breakdown_trigger=1.0, breakdown_penalty_mult=0.5, max_days=40.
# ---------------------------------------------------------------------------

def cum_suv_series(open_, high, low, close, volume, *,
                    gap_threshold: float = 2.5, noise_floor: float = 0.5,
                    breakdown_trigger: float = 1.0, breakdown_penalty_mult: float = 0.5,
                    max_days: int = 40, suv_lookback: int = 30) -> dict:
    open_, high, low, close = _arr(open_), _arr(high), _arr(low), _arr(close)
    suv_s = suv_series(volume, suv_lookback)
    ma20 = _sma_series(close, 20)
    n = len(close)
    cum = np.zeros(n)
    days_since_reset = np.zeros(n, dtype=int)
    active = np.zeros(n, dtype=bool)
    anchor_low = np.nan
    has_cycle = False
    cur_cum = 0.0
    cur_days = 0
    for i in range(n):
        if i == 0 or close[i - 1] == 0:
            cum[i], days_since_reset[i], active[i] = cur_cum, cur_days, has_cycle
            continue
        gap_pct = (open_[i] - close[i - 1]) / close[i - 1] * 100.0
        is_gap_up = gap_pct >= gap_threshold and close[i] > high[i - 1]
        suv_i = suv_s[i] if not np.isnan(suv_s[i]) else 0.0

        if has_cycle and cur_days > max_days:
            cur_cum, cur_days, anchor_low, has_cycle = 0.0, 0, np.nan, False

        is_primary_gap = is_gap_up and (not has_cycle or close[i] < anchor_low)
        trend_broken = has_cycle and not np.isnan(ma20[i]) and close[i] < ma20[i]

        if is_primary_gap:
            cur_cum = max(0.0, suv_i)
            cur_days = 1
            anchor_low = low[i]
            has_cycle = True
        elif trend_broken:
            cur_cum, cur_days, anchor_low, has_cycle = 0.0, 0, np.nan, False
        elif is_gap_up and has_cycle:
            cur_cum = cur_cum + max(0.0, suv_i)
            cur_days += 1
            if low[i] > anchor_low:
                anchor_low = low[i]
        elif has_cycle:
            cur_days += 1
            if cur_days <= max_days:
                clean_contribution = max(0.0, suv_i - noise_floor)
                is_breakdown = close[i] < low[i - 1] and suv_i > breakdown_trigger
                breakdown_penalty = suv_i * breakdown_penalty_mult if is_breakdown else 0.0
                cur_cum = max(0.0, cur_cum + clean_contribution - breakdown_penalty)

        cum[i] = cur_cum
        days_since_reset[i] = cur_days
        active[i] = has_cycle

    expired = ~active | (days_since_reset > max_days)
    return {"cum_suv": cum, "days_since_reset": days_since_reset, "expired": expired}


def cum_suv(open_, high, low, close, volume, **kwargs) -> float:
    return _last(cum_suv_series(open_, high, low, close, volume, **kwargs)["cum_suv"])


def cum_suv_days_since_reset(open_, high, low, close, volume, **kwargs) -> float:
    d = cum_suv_series(open_, high, low, close, volume, **kwargs)["days_since_reset"]
    return _last(d.astype(float))


# ---------------------------------------------------------------------------
# compute_all — convenience wrapper, camelCase payload keys
# ---------------------------------------------------------------------------

def compute_all(df, *, liquidity_floor: Optional[float] = None) -> dict:
    """df: pandas DataFrame with columns open/high/low/close/volume,
    oldest -> newest. `liquidity_floor` is passed through to ants_ttt /
    ants_mwg (single caller-supplied NSE floor for both — pass None to
    disable, the documented default)."""
    o, h, l, c, v = (df["open"], df["high"], df["low"], df["close"], df["volume"])

    ext70 = ext_atr_ma70(h, l, c)
    ext50 = ext_atr_ma50(h, l, c)
    bc = bullish_combo(o, h, l, c, v)
    cum = cum_suv_series(o, h, l, c, v)

    return {
        "ti65": ti65(c),
        "atrp": atrp(h, l, c),
        "atrpPctile126": atrp_pctile_126(h, l, c),
        "atrpPctile20": atrp_pctile_20(h, l, c),
        "bbw": bbw(c),
        "bbwPctile126": bbw_pctile_126(c),
        "bbwPctile20": bbw_pctile_20(c),
        "reliability": reliability(h, l, c),
        "relStatus": reliability_status(h, l, c),
        "extMa70Atr": None if math.isnan(ext70) else round(ext70, 3),
        "extBand70": ext_band_ma70(h, l, c),
        "extMa50Atr": None if math.isnan(ext50) else round(ext50, 3),
        "extBand50": ext_band_ma50(h, l, c),
        "ema21State": ema21_state(h, l, c),
        "buyableZone": buyable_zone(h, l, c),
        "cycleDay": cycle_day(h, l, c),
        "cycleZ": cycle_z(h, l, c),
        "antsTtt": ants_ttt(c, h, l, v, liquidity_floor=liquidity_floor),
        "antsMwg": ants_mwg(c, h, l, v, liquidity_floor=liquidity_floor),
        "bullishCombo": bc,
        "mb4Up": mb4_up(c, v),
        "mb4Down": mb4_down(c, v),
        "below10Streak": below_10sma_streak(c),
        "exit3Close": exit_3close(c),
        "suv": suv(v),
        "cumSuv": None if len(cum["cum_suv"]) == 0 else round(float(cum["cum_suv"][-1]), 3),
        "cumSuvDaysSinceReset": (None if len(cum["days_since_reset"]) == 0
                                  else int(cum["days_since_reset"][-1])),
    }

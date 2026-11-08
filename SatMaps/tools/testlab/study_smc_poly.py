"""SMC / Wyckoff / Fib-book polymorphic NSE study (spec: design/SMC_POLY_STUDY_SPEC_2026-11-01.md, with the orchestrator rulings).

BUILT (spec s3): F1_SWEEP_RECLAIM, F2_FVG_RETRACE, F3_UNICORN, F4_ORDER_BLOCK_RETEST, F5_SOS_BAR, F6_SECTOR_DIVERGENCE_LEADER.
Rulings applied: Q-F3 most recent sweep + most recent overlapping FVG, fire at the first MSS close; Q-F4 window reading
(impulse bar m in k+1..k+3, up-close run, close above high[k]+1.5 ATR and the last confirmed swing high); Q-F6 chained
equal-weight peer-return index (base 100), also used by sector_state; Q-F2 bullish displacement bar only.

OWNER RULE: tests run last. The dry run is outcome-free: it never calls LEDGER.resolve_trade.

CLI:
    --dry-run       events per family and axis level, declared cells, delivery coverage, fill voids.
    --preregister   freeze cells + pass bars + primary exits (design/data/smc_poly/smc_poly_prereg.json).
    --final         resolve trades, paired same-date baseline twins, GRID.run_grid on paired primary and exploratory exits,
                    edge_map.json (with summary block) and REPORT.md.
    --upto          YYYY-MM-DD end (default latest bhav session).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))

import numpy as np

import adr
import jlaw_edges as JE
import regime as RGM
import snipe_ledger as LEDGER
import snipes as SN
from tools.testlab import grid as GRID
from tools.testlab import prereg as PREREG
from tools.testlab import study_jlaw as JLAW

STUDY_DIR = ROOT / "design" / "data" / "smc_poly"
REGISTRATION_PATH = STUDY_DIR / "smc_poly_prereg.json"
DRYRUN_PATH = STUDY_DIR / "dryrun.json"
EDGE_MAP_PATH = STUDY_DIR / "edge_map.json"
REPORT_PATH = STUDY_DIR / "REPORT.md"

WINDOW_START = "2024-10-28"
SESSIONS = 800
COOLDOWN = 5
MIN_N = 30
BOOTS = 1000
SEED = 0
TICK = 0.05
ATR_N = 14
TIME_DAYS = 10            # tp1_be time exit: close of session 10, fill session = day 1 (ledger convention)
MAX_BARS = 10             # bars handed to resolve_trade after the fill day
TWIN_TRIES = 20
DP_COVERAGE_MIN = 0.80    # spec stop point A
DP_SPIKE_MULT = 1.2
DP_MIN_OBS = 10
MIN_PEERS = 4
SMA_LEN = 50
SMA_MIN_OBS = 45

FAM_F1 = "F1_SWEEP_RECLAIM"
FAM_F2 = "F2_FVG_RETRACE"
FAM_F3 = "F3_UNICORN"
FAM_F4 = "F4_ORDER_BLOCK_RETEST"
FAM_F5 = "F5_SOS_BAR"
FAM_F6 = "F6_SECTOR_DIVERGENCE_LEADER"
IMPLEMENTED = (FAM_F1, FAM_F2, FAM_F3, FAM_F4, FAM_F5, FAM_F6)
BLOCKED = {}              # all families built; kept so the dry run states it explicitly
PRIMARY_EXIT = {FAM_F1: "hold5", FAM_F2: "tp1_be", FAM_F3: "tp1_be", FAM_F4: "tp1_be", FAM_F5: "hold5", FAM_F6: "hold5"}
EXPLORATORY_EXIT = {FAM_F1: ("time3", "half_1r_trail"), FAM_F2: ("time3", "hold5", "half_1r_trail"),
                    FAM_F3: ("time3", "hold5", "half_1r_trail"), FAM_F4: ("time3", "hold5", "half_1r_trail"),
                    FAM_F5: ("time3", "half_1r_trail"), FAM_F6: ("time3", "half_1r_trail")}
ENTRY_MODE = {FAM_F1: "buy_stop", FAM_F2: "zone_limit", FAM_F3: "zone_limit", FAM_F4: "zone_limit",
              FAM_F5: "buy_stop", FAM_F6: "buy_stop"}
VALID_SESSIONS = {FAM_F1: 1, FAM_F2: 10, FAM_F3: 10, FAM_F4: 10, FAM_F5: 1, FAM_F6: 1}
RANK_TIER_CONSTANT = "clean_top_tier"   # no scan ranks these families; same value the Phase D per-symbol setups carried
CHOP_LEVELS = ("CHOP", "MIXED", "TRENDING")
REGIME_LEVELS = ("FLUSH", "STRIKE", "RECOVERY", "NORMAL")
SECTOR_LEVELS = ("leading", "neutral", "lagging")
STATUS_KEYS = ("filled", "not_filled", "invalidated", "pending")


class SpecAmbiguity(Exception):
    """Raised by a family whose spec rule admits two readings that give different events (none open after the rulings)."""


# ================================================================ pure axes (module-level, no closure/default state)
def ax_family(row): return str(row.get("family"))
def ax_regime(row): return str(row.get("regime"))
def ax_chop_er15(row): return str(row.get("chop_er15"))
def ax_fno(row): return str(row.get("fno"))
def ax_liquidity(row): return str(row.get("liquidity"))
def ax_footprint_cls(row): return str(row.get("footprint_cls"))
def ax_confluence(row): return str(row.get("confluence"))
def ax_quant_trend(row): return str(row.get("quant_trend"))
def ax_ddr20(row): return str(row.get("ddr20"))
def ax_rsi2_band(row): return str(row.get("rsi2_band"))
def ax_rank_tier(row): return str(row.get("rank_tier"))
def ax_sector_state(row): return str(row.get("sector_state"))
def ax_deliv_spike(row): return str(row.get("deliv_spike"))


AXES = {
    "family": ax_family, "regime": ax_regime, "chop_er15": ax_chop_er15, "fno": ax_fno,
    "liquidity": ax_liquidity, "footprint_cls": ax_footprint_cls, "confluence": ax_confluence,
    "quant_trend": ax_quant_trend, "ddr20": ax_ddr20, "rsi2_band": ax_rsi2_band, "rank_tier": ax_rank_tier,
    "sector_state": ax_sector_state, "deliv_spike": ax_deliv_spike,
}
SECONDARY_AXES = ("regime", "chop_er15", "sector_state", "liquidity", "footprint_cls", "confluence",
                  "quant_trend", "ddr20", "rsi2_band", "rank_tier", "fno", "deliv_spike")
THREE_A = ("regime", "chop_er15", "sector_state", "liquidity")
THREE_B = ("chop_er15", "sector_state", "footprint_cls", "confluence", "rsi2_band", "deliv_spike")
UNTESTED_LEVELS = ("na", "None")   # 'na' means not measured, not a condition: never a cell


# ================================================================ small helpers
def _fresh_gate():
    last = {}

    def check(i, key):
        prev = last.get(key)
        if prev is None or i - prev >= COOLDOWN:
            last[key] = i
            return True
        return False
    return check


def _seed(*parts) -> int:
    return int(hashlib.md5("|".join(map(str, parts)).encode("utf-8")).hexdigest()[:8], 16) % (2 ** 32)


def _jsonable(x):
    if isinstance(x, dict):
        return {str(k): _jsonable(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_jsonable(v) for v in x]
    if isinstance(x, (np.bool_,)):
        return bool(x)
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (np.floating, float)):
        return float(x) if math.isfinite(float(x)) else None
    return x


# ================================================================ per-symbol bars
class Sym:
    """One symbol's arrays. Every detector reads index <= t only (tests: look-ahead)."""
    __slots__ = ("o", "h", "l", "c", "v", "dp", "atr", "sh", "sl")

    def __init__(self, o, h, l, c, v, dp):
        self.o, self.h, self.l, self.c, self.v, self.dp = (np.asarray(x, dtype="float64") for x in (o, h, l, c, v, dp))
        self.atr = wilder_atr(self.h, self.l, self.c)
        self.sh, self.sl = fractals(self.h, self.l)


class Basket:
    """Chained equal-weight peer-return index of one stock (base 100 at row 0), its confirmed-swing-low flags and peer count per row."""
    __slots__ = ("idx", "sl", "nat")

    def __init__(self, close, P):
        self.idx = basket_index(close, P)
        self.sl = fractals(self.idx, self.idx)[1]
        self.nat = np.isfinite(close[:, P]).sum(axis=1) if len(P) else np.zeros(close.shape[0], dtype=int)


def basket_index(close, P):
    """Equal-weight index of peers P: day return = mean of the peer returns that exist on both t-1 and t (a missing peer is left
    out of that day's mean); chained from 100 at row 0. No peers -> all NaN."""
    T = close.shape[0]
    out = np.full(T, np.nan)
    if len(P) == 0:
        return out
    out[0] = 100.0
    sub = close[:, P]
    with np.errstate(all="ignore"):
        r = sub[1:] / sub[:-1] - 1.0
    ok = np.isfinite(r)
    cnt = ok.sum(axis=1)
    tot = np.where(ok, r, 0.0).sum(axis=1)
    day = np.where(cnt > 0, tot / np.maximum(cnt, 1), 0.0)
    out[1:] = 100.0 * np.cumprod(1.0 + day)
    return out


def wilder_atr(h, l, c, n=ATR_N):
    """Wilder ATR over bars <= i at each index i. A missing bar restarts the seed (NaN until 14 valid true ranges again)."""
    N = len(c)
    out = np.full(N, np.nan)
    if N == 0:
        return out
    prev = np.r_[np.nan, c[:-1]]
    with np.errstate(invalid="ignore"):
        tr = np.fmax(h - l, np.fmax(np.abs(h - prev), np.abs(l - prev)))
    tr = np.where(np.isfinite(h) & np.isfinite(l), tr, np.nan)
    buf, a = [], None
    for i in range(N):
        x = tr[i]
        if a is None:
            if np.isfinite(x):
                buf.append(float(x))
            if len(buf) == n:
                a = float(np.mean(buf))
                out[i] = a
        else:
            if np.isfinite(x):
                a = (a * (n - 1) + float(x)) / n
                out[i] = a
            else:
                a, buf = None, []
    return out


def fractals(h, l):
    """5-bar fractals: sh[k] iff h[k] is above h[k-2], h[k-1], h[k+1], h[k+2]. Confirmed only at t >= k+2 (callers gate k <= t-2)."""
    n = len(h)
    sh, sl = np.zeros(n, dtype=bool), np.zeros(n, dtype=bool)
    if n < 5:
        return sh, sl
    H, L = h, l
    with np.errstate(invalid="ignore"):
        sh[2:n - 2] = ((H[2:n - 2] > H[1:n - 3]) & (H[2:n - 2] > H[3:n - 1]) & (H[2:n - 2] > H[0:n - 4]) & (H[2:n - 2] > H[4:n]))
        sl[2:n - 2] = ((L[2:n - 2] < L[1:n - 3]) & (L[2:n - 2] < L[3:n - 1]) & (L[2:n - 2] < L[0:n - 4]) & (L[2:n - 2] < L[4:n]))
    return sh, sl


def swing_above(flags, price, t, level, lookback, mode):
    """Confirmed swing high (k in [t-lookback, t-2]) with price > level. mode 'recent': nearest in time. mode 'nearest': lowest price above level."""
    best = None
    for k in range(t - 2, max(2, t - lookback) - 1, -1):
        if k < 2 or not flags[k] or not np.isfinite(price[k]) or price[k] <= level:
            continue
        if mode == "recent":
            return float(price[k])
        if best is None or price[k] < best:
            best = float(price[k])
    return best


def _last_swing_high(b: Sym, m: int):
    """High of the last swing high confirmed as of m (k <= m-2), or None."""
    ks = np.flatnonzero(b.sh[:max(0, m - 1)])
    return float(b.h[ks[-1]]) if ks.size else None


def _event(family, entry, stop, tp1, tp2, atr, **extra):
    d = dict(family=family, entry=float(entry), stop=float(stop), entry_mode=ENTRY_MODE[family],
             valid_sessions=VALID_SESSIONS[family], tp1=None if tp1 is None else float(tp1),
             tp2=None if tp2 is None else float(tp2), atr14=float(atr))
    d.update(extra)
    return d


# ================================================================ detectors (spec s3 + rulings). Index t is the signal bar.
def _sweep(b: Sym, s: int):
    """F1-style sweep at bar s: ref = min(low[s-20:s]) held by a bar with index <= s-4; low[s] < ref and close[s] > ref.
    Returns (ref, ref_idx, n_bars_holding_ref) or None. Ties: the most recent bar holding the minimum is the ref bar."""
    if s < 20 or s >= len(b.c):
        return None
    win = b.l[s - 20:s]
    if not np.isfinite(win).all() or not (np.isfinite(b.l[s]) and np.isfinite(b.c[s])):
        return None
    ref = float(win.min())
    ties = np.flatnonzero(win == ref)
    ref_idx = s - 20 + int(ties[-1])
    if ref_idx > s - 4:
        return None
    if not (b.l[s] < ref and b.c[s] > ref):
        return None
    return ref, ref_idx, int(len(ties))


def detect_f1(b: Sym, t: int, bask=None):
    """F1 SWEEP_RECLAIM: buy stop above the signal high, stop below the signal low, skip if risk > 1.5 ATR."""
    if t >= len(b.c):
        return None
    sw = _sweep(b, t)
    if sw is None:
        return None
    _, ref_idx, nties = sw
    atr = b.atr[t]
    if not np.isfinite(atr):
        return None
    entry = round(float(b.h[t]) + TICK, 2)
    stop = round(float(b.l[t]) - TICK, 2)
    if not entry > stop or entry - stop > 1.5 * atr:
        return None
    tp1 = float(np.max(b.h[t - 5:t + 1]))
    tp2 = swing_above(b.sh, b.h, t, entry, 60, "recent")
    return _event(FAM_F1, entry, stop, tp1, tp2, atr, ref_tie=bool(nties > 1), ref_idx=ref_idx)


def _fvg_at(b: Sym, u: int):
    """Bullish FVG with third candle u: low[u] > high[u-2], gap >= 0.5 ATR(u); displacement bar u-1 is bullish (close > open),
    body >= 60% of its range, range >= 1.2 ATR(u). Returns the gap zone (high[u-2], low[u]) or None."""
    if u < 3 or u >= len(b.c):
        return None
    vals = np.array([b.h[u - 2], b.l[u], b.h[u - 1], b.l[u - 1], b.o[u - 1], b.c[u - 1], b.atr[u]], dtype="float64")
    if not np.isfinite(vals).all():
        return None
    atr = float(b.atr[u])
    gap = float(b.l[u]) - float(b.h[u - 2])
    if gap <= 0 or gap < 0.5 * atr:
        return None
    rng = float(b.h[u - 1]) - float(b.l[u - 1])
    body = float(b.c[u - 1]) - float(b.o[u - 1])
    if rng <= 0 or body <= 0 or body < 0.6 * rng or rng < 1.2 * atr:
        return None
    return float(b.h[u - 2]), float(b.l[u])


def detect_f2(b: Sym, t: int, bask=None):
    """F2 FVG_RETRACE: zone_limit at the gap midpoint, stop below the zone bottom, TP1 = high[t]."""
    zone = _fvg_at(b, t)
    if zone is None:
        return None
    zl, zh = zone
    atr = float(b.atr[t])
    entry = round((zl + zh) / 2.0, 2)
    stop = round(zl - TICK, 2)
    if not entry > stop:
        return None
    tp1 = float(b.h[t])
    tp2 = swing_above(b.sh, b.h, t, tp1, 60, "nearest")
    return _event(FAM_F2, entry, stop, tp1, tp2, atr)


def detect_f3(b: Sym, t: int, bask=None):
    """F3 UNICORN (Q-F3): anchor = most recent F1-style sweep ts in t-10..t-1. H = last confirmed swing high before ts;
    breaker = last up-close candle at or before H's bar; fire at the FIRST close above H (MSS) with that ts, provided the most
    recent bullish FVG in ts+1..t overlaps the breaker body. Entry = top of the overlap, stop = low[ts] - tick, valid 10."""
    if t < 21 or t >= len(b.c):
        return None
    ts = None
    for s in range(t - 1, t - 11, -1):
        if _sweep(b, s) is not None:
            ts = s
            break
    if ts is None:
        return None
    ks = np.flatnonzero(b.sh[:ts])          # k <= ts-1: confirmed by t since k+2 <= ts+1 <= t
    if ks.size == 0:
        return None
    kH = int(ks[-1])
    H = float(b.h[kH])
    brk = None
    for i in range(kH, -1, -1):
        if np.isfinite(b.o[i]) and np.isfinite(b.c[i]) and b.c[i] > b.o[i]:
            brk = (float(b.o[i]), float(b.c[i]))
            break
    if brk is None:
        return None
    bo, bc = brk
    if not (np.isfinite(b.c[t]) and b.c[t] > H):
        return None
    if any(b.c[i] > H for i in range(ts + 1, t) if np.isfinite(b.c[i])):
        return None                          # MSS already closed above H earlier: the event belongs to that bar, not t
    fvg = None
    for u in range(t, ts, -1):
        zone = _fvg_at(b, u)
        if zone is None:
            continue
        zl, zh = zone
        ov_lo, ov_hi = max(zl, bo), min(zh, bc)
        if ov_hi > ov_lo:
            fvg = (u, ov_hi)
            break
    if fvg is None:
        return None
    u, ov_hi = fvg
    entry = round(ov_hi, 2)
    stop = round(float(b.l[ts]) - TICK, 2)
    if not entry > stop:
        return None
    tp1 = float(np.max(b.h[ts:t + 1]))
    tp2 = swing_above(b.sh, b.h, t, tp1, 120, "nearest")
    return _event(FAM_F3, entry, stop, tp1, tp2, float(b.atr[t]), ts=ts, fvg_u=u, swing_k=kH, swing_high=H)


def _impulse_ok(b: Sym, m: int, thr: float):
    if not np.isfinite(b.c[m]) or not b.c[m] > thr:
        return False
    last = _last_swing_high(b, m)
    return last is not None and bool(b.c[m] > last)


def detect_f4(b: Sym, t: int, bask=None):
    """F4 ORDER_BLOCK_RETEST (Q-F4): down-close bar k, impulse bar m in k+1..k+3 with bars k+1..m all up-close,
    close[m] > high[k] + 1.5 ATR(k) and > last confirmed swing high as of m. Event at t = m, first such m per k.
    zone_limit at the body midpoint of bar k, stop below low[k], valid 10, TP1 = highest high k+1..t."""
    if t < 4 or t >= len(b.c):
        return None
    for k in (t - 1, t - 2, t - 3):
        if k < 0:
            continue
        pre = np.array([b.o[k], b.c[k], b.h[k], b.l[k], b.atr[k]], dtype="float64")
        if not np.isfinite(pre).all() or not b.c[k] < b.o[k]:
            continue
        run_ok = all(np.isfinite(b.o[i]) and np.isfinite(b.c[i]) and b.c[i] > b.o[i] for i in range(k + 1, t + 1))
        if not run_ok:
            continue
        thr = float(b.h[k]) + 1.5 * float(b.atr[k])
        if not _impulse_ok(b, t, thr):
            continue
        if any(_impulse_ok(b, m, thr) for m in range(k + 1, t)):
            continue                          # an earlier impulse bar already fired for this k
        entry = round((float(b.o[k]) + float(b.c[k])) / 2.0, 2)
        stop = round(float(b.l[k]) - TICK, 2)
        if not entry > stop:
            continue
        tp1 = float(np.max(b.h[k + 1:t + 1]))
        return _event(FAM_F4, entry, stop, tp1, None, float(b.atr[t]), k=k)
    return None


def detect_f5(b: Sym, t: int, bask=None):
    """F5 SOS_BAR: range >= 1.5 ATR, DCR >= 0.667, volume >= 1.5 x median volume of t-20..t-1. Buy stop above the high."""
    if t < 20 or t >= len(b.c):
        return None
    atr = b.atr[t]
    hi, lo, cl = b.h[t], b.l[t], b.c[t]
    if not np.isfinite(atr) or not np.isfinite(np.array([hi, lo, cl], dtype="float64")).all():
        return None
    rng = float(hi - lo)
    if rng <= 0 or rng < 1.5 * atr or (cl - lo) / rng < 0.667:
        return None
    win = b.v[t - 20:t]
    if np.isfinite(win).sum() < DP_MIN_OBS or not np.isfinite(b.v[t]):
        return None
    med = float(np.nanmedian(win))
    if not med > 0 or b.v[t] < 1.5 * med:
        return None
    entry = round(float(hi) + TICK, 2)
    stop = round(float(lo) - TICK, 2)
    if not entry > stop:
        return None
    risk = entry - stop
    tp2 = swing_above(b.sh, b.h, t, entry, 120, "recent")
    return _event(FAM_F5, entry, stop, entry + risk, tp2, atr)


def detect_f6(b: Sym, t: int, bask=None):
    """F6 SECTOR_DIVERGENCE_LEADER: stock higher low (two confirmed swing lows in t-15..t), peer index lower low (two
    confirmed swing lows of the index in t-15..t), close[t] above the stock's latest swing low. Buy stop above high[t],
    stop below the stock's latest swing low, TP1 = entry + 1R. Needs >= 4 peers with data on t."""
    if bask is None or t < 17 or t >= len(b.c):
        return None
    if bask.nat[t] < MIN_PEERS:
        return None
    lo = t - 15
    ks = [k for k in range(t - 2, lo - 1, -1) if b.sl[k]]
    if len(ks) < 2:
        return None
    k1, k2 = ks[0], ks[1]
    if not b.l[k1] > b.l[k2]:
        return None
    ms = [m for m in range(t - 2, lo - 1, -1) if bask.sl[m]]
    if len(ms) < 2:
        return None
    m1, m2 = ms[0], ms[1]
    if not bask.idx[m1] < bask.idx[m2]:
        return None
    if not b.c[t] > b.l[k1]:
        return None
    entry = round(float(b.h[t]) + TICK, 2)
    stop = round(float(b.l[k1]) - TICK, 2)
    if not entry > stop:
        return None
    tp1 = entry + (entry - stop)
    return _event(FAM_F6, entry, stop, tp1, None, float(b.atr[t]), swing_lo=k1, prev_lo=k2, basket_lo=m1, basket_prev=m2)


DETECTORS = {FAM_F1: detect_f1, FAM_F2: detect_f2, FAM_F3: detect_f3, FAM_F4: detect_f4, FAM_F5: detect_f5, FAM_F6: detect_f6}


# ================================================================ fills (price mechanics only, no R)
def fill_scan(ev, b: Sym, t: int):
    """Return (status, fill_day, fill_px). status: filled | not_filled | invalidated | pending.
    buy_stop: valid one session, filled when high[t+1] >= entry, at max(entry, open[t+1]) (ledger E1).
    zone_limit: days 1..valid, fill on the first trade-through day (open < entry or low <= entry - tick, and high != low),
    at min(entry, open). A day that closes below stop without a fill invalidates the setup. Missing bars = pending."""
    entry, stop, valid, n = ev["entry"], ev["stop"], ev["valid_sessions"], len(b.c)
    if ev["entry_mode"] == "buy_stop":
        i = t + 1
        if i >= n:
            return "pending", None, None
        h1 = b.h[i]
        if not np.isfinite(h1):
            return "pending", None, None
        if h1 < entry:
            return "not_filled", None, None
        o1 = b.o[i]
        return "filled", 1, float(max(entry, o1 if np.isfinite(o1) else entry))
    for k in range(1, valid + 1):
        i = t + k
        if i >= n:
            return "pending", None, None
        o1, h1, l1, c1 = b.o[i], b.h[i], b.l[i], b.c[i]
        if not (np.isfinite(h1) and np.isfinite(l1)):
            return "pending", None, None
        o_ok = o1 if np.isfinite(o1) else entry
        through = (o_ok < entry) or (l1 <= entry - TICK + 1e-9)
        if through and h1 != l1:
            return "filled", k, float(min(entry, o_ok))
        if np.isfinite(c1) and c1 < stop:
            return "invalidated", k, None
    return "not_filled", None, None


def tp1_be_exit(entry, risk, stop, tp1, tp2, o, h, l, c, liquidity_tier=None):
    """tp1_be (spec s5). Arrays start at the fill session (index 0 = day 1). `entry` is the fill price, `risk` the planned R unit.
    Pre-TP1: stop hit exits 100% at the stop (gap through fills at the open). At TP1 (open if above TP1): 50% out.
    After the TP1 fill: rest stops at entry, exits at TP2 if set, else at the day-10 close. A position still open at day 10
    with no TP1 exits 100% at the day-10 close (spec silent; chosen, reported)."""
    if not risk > 0:
        return dict(void="no risk distance")
    if tp1 is None:
        return dict(void="no tp1")
    if tp1 <= entry:
        tp1 = entry + risk
    tranches, tp1_day = [], None
    for k in range(1, TIME_DAYS + 1):
        i = k - 1
        if i >= len(c):
            return None
        hi, lo, cl = float(h[i]), float(l[i]), float(c[i])
        op = float(o[i]) if np.isfinite(o[i]) else None
        if not (np.isfinite(hi) and np.isfinite(lo)):
            return dict(void=f"no day-{k} bar", day=k)
        if tp1_day is None:
            if lo <= stop:
                px = LEDGER._stop_fill(stop, k, lo, cl, o)
                tranches.append(dict(tranche=1, exit="stop", day=k, price=px, weight=1.0))
                return LEDGER._tranche_exit(tranches, entry, risk, liquidity_tier=liquidity_tier)
            if hi >= tp1:
                px = op if (op is not None and op > tp1) else tp1
                tranches.append(dict(tranche=1, exit="tp1", day=k, price=px, weight=0.5))
                tp1_day = k
        else:
            if lo <= entry:
                px = LEDGER._stop_fill(entry, k, lo, cl, o)
                tranches.append(dict(tranche=2, exit="be", day=k, price=px, weight=0.5))
                return LEDGER._tranche_exit(tranches, entry, risk, liquidity_tier=liquidity_tier)
            if tp2 is not None and hi >= tp2:
                px = op if (op is not None and op > tp2) else tp2
                tranches.append(dict(tranche=2, exit="tp2", day=k, price=px, weight=0.5))
                return LEDGER._tranche_exit(tranches, entry, risk, liquidity_tier=liquidity_tier)
        if k == TIME_DAYS:
            if tp1_day is None:
                tranches.append(dict(tranche=1, exit="day10", day=k, price=cl, weight=1.0))
            else:
                tranches.append(dict(tranche=2, exit="day10", day=k, price=cl, weight=0.5))
            return LEDGER._tranche_exit(tranches, entry, risk, liquidity_tier=liquidity_tier)
    return None


def simulate(rule, ev, b: Sym, t: int, liquidity_tier=None, entry=None, stop=None, tp1=None, tp2=None, mode=None, valid=None):
    """Score one trade under one exit rule. Geometry defaults to the event; the twin passes its own.
    Returns dict(net_r, resolved_idx, fill, exit) | dict(void=...) | dict(pending=True)."""
    entry = ev["entry"] if entry is None else entry
    stop = ev["stop"] if stop is None else stop
    tp1 = ev.get("tp1") if tp1 is None else tp1
    tp2 = ev.get("tp2") if tp2 is None else tp2
    mode = ev["entry_mode"] if mode is None else mode
    valid = ev["valid_sessions"] if valid is None else valid
    n = len(b.c)
    shadow = dict(ev, entry=entry, stop=stop, entry_mode=mode, valid_sessions=valid)
    status, k_fill, fill_px = fill_scan(shadow, b, t)
    if status == "pending":
        return dict(pending=True)
    if status != "filled":
        return dict(void=status)
    start = t + k_fill
    sl = slice(start, min(n, start + MAX_BARS))
    if rule == "tp1_be":
        res = tp1_be_exit(fill_px, entry - stop, stop, tp1, tp2, b.o[sl], b.h[sl], b.l[sl], b.c[sl], ev.get("liquidity"))
    elif mode == "buy_stop":
        res = LEDGER.resolve_trade(entry, stop, b.h[sl], b.l[sl], b.c[sl], rule=rule, fill_mode="buy_stop",
                                   op=b.o[sl], liquidity_tier=ev.get("liquidity"))
    else:
        res = LEDGER.resolve_trade(entry, stop, b.h[sl], b.l[sl], b.c[sl], rule=rule, fill_mode="limit",
                                   op=b.o[sl], liquidity_tier=ev.get("liquidity"))
    if res is None:
        return dict(pending=True)
    if "void" in res:
        return dict(void=res["void"], fill=status)
    return dict(net_r=float(res["netR"]), resolved_idx=start + int(res["day"]) - 1, fill=status, exit=res["exit"])


# ================================================================ context (per panel)
def _pct_rank(x):
    """Percentile rank in (0, 1]; ties share the average rank."""
    x = np.asarray(x, dtype="float64")
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(len(x), dtype="float64")
    ranks[order] = np.arange(1, len(x) + 1, dtype="float64")
    for v in np.unique(x):
        m = x == v
        if m.sum() > 1:
            ranks[m] = ranks[m].mean()
    return ranks / len(x)


class SectorState:
    """sector_state: peer basket = chained equal-weight peer-return index (Q-F6). Score = mean of two percentile ranks across
    stocks: (a) 20-session index return minus market 20-session return; (b) share of peers with close > SMA50. Leading = top
    tercile, lagging = bottom tercile, na when fewer than 4 peers have data on t."""

    def __init__(self, close, lvl, peers_idx, bidx=None):
        N = close.shape[1]
        self.c, self.lvl = close, lvl
        self.peers = [np.asarray(peers_idx.get(j, []) if isinstance(peers_idx, dict) else peers_idx[j], dtype=int) for j in range(N)]
        if bidx is None:
            bidx = [basket_index(close, P) if len(P) else np.full(close.shape[0], np.nan) for P in self.peers]
        self.bidx = list(bidx)
        self.cache = {}

    def at(self, t):
        if t in self.cache:
            return self.cache[t]
        N = self.c.shape[1]
        out = np.array(["na"] * N, dtype=object)
        if t < SMA_LEN - 1 or t < 20:
            self.cache[t] = out
            return out
        c = self.c
        with np.errstate(all="ignore"):
            mkt20 = self.lvl[t] / self.lvl[t - 20] - 1.0
        win = c[t - SMA_LEN + 1:t + 1]
        cnt = np.isfinite(win).sum(axis=0)
        with np.errstate(all="ignore"):
            sma = np.where(cnt >= SMA_MIN_OBS, np.nanmean(win, axis=0), np.nan)
        above = np.where(np.isfinite(sma) & np.isfinite(c[t]), c[t] > sma, False)
        a = np.full(N, np.nan)
        bsc = np.full(N, np.nan)
        for j in range(N):
            P = self.peers[j]
            if len(P) == 0 or np.isfinite(c[t, P]).sum() < MIN_PEERS:
                continue
            bi = self.bidx[j]
            with np.errstate(all="ignore"):
                ret = bi[t] / bi[t - 20] - 1.0
            if not np.isfinite(ret):
                continue
            ok = P[np.isfinite(c[t, P]) & np.isfinite(sma[P])]
            if len(ok) < MIN_PEERS:
                continue
            a[j] = float(ret) - float(mkt20)
            bsc[j] = float(np.mean(above[ok]))
        both = np.isfinite(a) & np.isfinite(bsc)
        if both.sum() >= 3:
            idx = np.flatnonzero(both)
            score = (_pct_rank(a[idx]) + _pct_rank(bsc[idx])) / 2.0
            q33, q67 = np.quantile(score, [1.0 / 3.0, 2.0 / 3.0])
            for jj, s in zip(idx, score):
                out[jj] = "leading" if s >= q67 else ("lagging" if s <= q33 else "neutral")
        self.cache[t] = out
        return out


class Ctx:
    """Everything an event needs, precomputed from the panel. Built once; read-only afterwards."""

    def __init__(self, p, rows, m, opens, volume, dp, fno, peers):
        self.p, self.rows, self.m, self.fno = p, rows or {}, m, fno
        T, N = p.close.shape
        self.T, self.N = T, N
        self.syms = [str(s) for s in p.syms]
        self.ix = {s: j for j, s in enumerate(self.syms)}
        if opens is None:
            raise SpecAmbiguity("opens missing: spec needs bar opens for gap and displacement tests; no close fallback is used")
        self.bars = []
        for j in range(N):
            c = p.close[:, j]
            if not np.isfinite(c).any():
                self.bars.append(None)
                continue
            vv = volume[:, j] if volume is not None else np.full(T, np.nan)
            dd = dp[:, j] if dp is not None else np.full(T, np.nan)
            self.bars.append(Sym(opens[:, j], p.high[:, j], p.low[:, j], c, vv, dd))
        self.liq = np.zeros((T, N), dtype=bool)
        for t in range(T):
            self.liq[t] = RGM.liquid_row(p, t)
        core = RGM._core(p)
        idx = core["idx"]
        self.lvl = np.cumprod(1.0 + np.where(np.isnan(idx), 0.0, idx))
        self.mkt_ret = np.where(np.isnan(idx), 0.0, idx) * 100.0
        self.chop = []
        for t in range(T):
            er = RGM.market_er15(idx, self.lvl, t)
            self.chop.append("MIXED" if er is None else ("TRENDING" if er >= 0.35 else ("CHOP" if er < 0.22 else "MIXED")))
        self.reg = [(self.rows.get(d) or {}).get("state") or "NORMAL" for d in p.dates]
        pk = {}
        for j, s in enumerate(self.syms):
            pk[j] = np.array([self.ix[x] for x in (peers or {}).get(s, []) if x in self.ix and self.ix[x] != j], dtype=int)
        self.peers_idx = pk
        self.basks = [Basket(p.close, pk[j]) for j in range(N)]
        self.sector = SectorState(p.close, self.lvl, pk, [bk.idx for bk in self.basks])
        self.dp_ok = dp is not None and bool(np.isfinite(dp).any())
        self._tier = {}

    def tier(self, t, j):
        key = (t, j)
        if key not in self._tier:
            lo = max(0, t - 19)
            with np.errstate(all="ignore"):
                med = float(np.nanmedian(self.p.turn[lo:t + 1, j])) if np.isfinite(self.p.turn[lo:t + 1, j]).any() else None
            self._tier[key] = JLAW.liquidity_tier(med)
        return self._tier[key]


def build_context(p, rows, m, opens, volume=None, dp=None, fno=None, peers=None):
    return Ctx(p, rows, m, opens, volume, dp, fno, peers)


# ================================================================ axis annotation (causal, t and earlier only)
def _footprint_cls(p, j, t):
    sl_v = slice(max(0, t - 4), t + 1)
    med_vol = float(np.nanmedian(p.turn[max(0, t - 20):t + 1, j]))
    tot_vol5 = float(np.nansum(p.turn[sl_v, j]))
    is_quiet = tot_vol5 < med_vol * 3.5
    c_bar, l_bar, h_bar = float(p.close[t, j]), float(p.low[t, j]), float(p.high[t, j])
    dcr = (c_bar - l_bar) / (h_bar - l_bar) if (h_bar > l_bar) else 0.5
    if dcr >= 0.70 and not is_quiet:
        return "ACCUM_ABSORB"
    if is_quiet:
        return "QUIET"
    return "CHURN_DIST"


def _quant_trend(p, j, t):
    c_sub = p.close[:t + 1, j]
    if len(c_sub) >= 63 and np.isfinite(c_sub[-63:]).all():
        r1 = c_sub[1:] / c_sub[:-1] - 1.0
        neg_d = np.sum(r1[-63:] < 0)
        pos_d = np.sum(r1[-63:] > 0)
        ret63 = (c_sub[-1] / c_sub[-63] - 1.0) * 100.0
        sign_r = 1.0 if ret63 > 0 else (-1.0 if ret63 < 0 else 0.0)
        fip63 = sign_r * (neg_d - pos_d) / 63.0
        y = np.log(c_sub[-63:])
        x = np.arange(63)
        cov = np.cov(x, y)[0, 1]
        var_x, var_y = np.var(x), np.var(y)
        slope = cov / var_x if var_x > 0 else 0.0
        r2 = (cov * cov) / (var_x * var_y) if (var_x > 0 and var_y > 0) else 0.0
        slope_r2 = (slope * 252.0 * 100.0) * r2
        return "smooth_fip_clenow" if (fip63 < 0 and slope_r2 >= 80) else "other"
    return "other"


def _ddr20(ctx, j, t):
    c_sub = ctx.p.close[:t + 1, j]
    if t < 20 or len(ctx.mkt_ret) <= t:
        return "weak"
    stock_rets = np.zeros(21)
    valid_p = c_sub[-21:]
    if len(valid_p) == 21 and np.isfinite(valid_p).all() and (valid_p[:-1] > 0).all():
        stock_rets[1:] = (valid_p[1:] / valid_p[:-1] - 1.0) * 100.0
        down_mkt = ctx.mkt_ret[t - 20:t + 1] < -0.5
        if down_mkt.any():
            excess = np.mean(stock_rets[down_mkt] - ctx.mkt_ret[t - 20:t + 1][down_mkt])
            return "resilient" if excess > 0.25 else "weak"
        return "weak"
    return "weak"


def _rsi2_band(p, j, t):
    c_sub = p.close[:t + 1, j]
    if len(c_sub) >= 5 and np.isfinite(c_sub[-5:]).all():
        diff = np.diff(c_sub[-5:])
        gain, loss = np.maximum(diff, 0.0), np.maximum(-diff, 0.0)
        avg_g = (gain[0] + gain[1]) / 2.0
        avg_l = (loss[0] + loss[1]) / 2.0
        for k in range(2, len(diff)):
            avg_g = (avg_g + gain[k]) / 2.0
            avg_l = (avg_l + loss[k]) / 2.0
        if avg_l <= 1e-9:
            rsi2 = 100.0
        elif avg_g <= 1e-9:
            rsi2 = 0.0
        else:
            rsi2 = 100.0 - (100.0 / (1.0 + avg_g / avg_l))
        return "washout_lt10" if rsi2 < 10.0 else "normal"
    return "normal"


def _deliv_spike(ctx, b, j, t, family):
    if family != FAM_F1 or not ctx.dp_ok:
        return "na"
    dp_t = b.dp[t]
    prior = b.dp[max(0, t - 20):t]
    if not np.isfinite(dp_t) or np.isfinite(prior).sum() < DP_MIN_OBS:
        return "na"
    med = float(np.nanmedian(prior))
    if not med > 0:
        return "na"
    return "yes" if dp_t >= DP_SPIKE_MULT * med else "no"


def annotate(ctx, j, t, ev, confluence_fn=None):
    p = ctx.p
    sym = ctx.syms[j]
    b = ctx.bars[j]
    ev["date"] = p.dates[t]
    ev["symbol"] = sym
    ev["row"] = t
    ev["col"] = j
    ev["regime"] = ctx.reg[t]
    ev["chop_er15"] = ctx.chop[t]
    ev["fno"] = "fno" if (ctx.fno and sym.upper() in ctx.fno) else "cash"
    ev["liquidity"] = ctx.tier(t, j)
    ev["footprint_cls"] = _footprint_cls(p, j, t)
    if confluence_fn is not None:
        cnt = confluence_fn(sym, t).get("count")
        ev["confluence"] = "ge3" if (cnt is not None and cnt >= 3) else ("eq2" if cnt == 2 else "le1")
    else:
        ev["confluence"] = "na"
    ev["quant_trend"] = _quant_trend(p, j, t)
    ev["ddr20"] = _ddr20(ctx, j, t)
    ev["rsi2_band"] = _rsi2_band(p, j, t)
    ev["sector_state"] = str(ctx.sector.at(t)[j])
    ev["rank_tier"] = RANK_TIER_CONSTANT
    ev["deliv_spike"] = _deliv_spike(ctx, b, j, t, ev["family"])
    lo = max(0, t - 39)
    a = adr.adr20_pct(b.h[lo:t + 1], b.l[lo:t + 1], b.c[lo:t + 1])
    ev["adrPct"] = None if a is None else float(a)
    return ev


# ================================================================ extraction
def extract_events(ctx, since=WINDOW_START, upto=None, confluence_fn=None):
    """Every signal of every IMPLEMENTED family, with the per-(family, symbol) cooldown flag. Returns (events, scale_gate_skips)."""
    p = ctx.p
    dates = p.dates
    first_idx = next((i for i, d in enumerate(dates) if d >= since), len(dates))
    last_idx = len(dates) - 1 if upto is None else max(i for i, d in enumerate(dates) if d <= upto)
    fresh = _fresh_gate()
    events, scale_skips = [], 0
    for j in range(ctx.N):
        b = ctx.bars[j]
        if b is None:
            continue
        brk = np.concatenate([[0], JLAW._scale_breaks(b.c, b.o)])
        cum = np.concatenate([[0], np.cumsum(brk)])
        for t in range(first_idx, last_idx + 1):
            if t < 60 or not ctx.liq[t, j]:
                continue
            if ctx.reg[t] not in ("FLUSH", "STRIKE", "RECOVERY", "NORMAL"):
                continue
            lo_win = max(1, t - 260)
            if cum[t + 1] - cum[lo_win] > 0:
                scale_skips += 1
                continue
            for fam in IMPLEMENTED:
                ev = DETECTORS[fam](b, t, ctx.basks[j])
                if ev is None:
                    continue
                ev["fresh"] = fresh(t, (fam, ctx.syms[j]))
                annotate(ctx, j, t, ev, confluence_fn)
                events.append(ev)
    return events, scale_skips


def declare_cells(events):
    """Fresh events only. 2-way: (family, axis=level). 3-way: (family, A, B), A in THREE_A, B in THREE_B, A != B, unordered pairs deduped."""
    live = [e for e in events if e.get("fresh")]
    two, three = {}, {}
    for e in live:
        fam = e["family"]
        for ax in SECONDARY_AXES:
            lv = str(e.get(ax))
            if lv in UNTESTED_LEVELS:
                continue
            key = (("family", fam), (ax, lv))
            two[key] = two.get(key, 0) + 1
        for A in THREE_A:
            for B in THREE_B:
                if A == B:
                    continue
                la, lb = str(e.get(A)), str(e.get(B))
                if la in UNTESTED_LEVELS or lb in UNTESTED_LEVELS:
                    continue
                pair = sorted([(A, la), (B, lb)])
                key = (("family", fam), pair[0], pair[1])
                three[key] = three.get(key, 0) + 1
    cells = [k for k, n in sorted(two.items(), key=lambda kv: -kv[1]) if n >= MIN_N]
    cells += [k for k, n in sorted(three.items(), key=lambda kv: -kv[1]) if n >= MIN_N]
    return cells, two, three


def load_delivery(p, first_date):
    """dates x symbols delivery % (bhav `dp`, EQ preferred over BE). NaN where the file carries none."""
    import bhav_store as BS
    dp = np.full(p.close.shape, np.nan)
    di = {d: i for i, d in enumerate(p.dates)}
    ci = {str(s): j for j, s in enumerate(p.syms)}
    for d, path in BS.sessions(upto=p.dates[-1], since=first_date):
        i = di.get(d)
        if i is None:
            continue
        best = {}
        for r in BS.rows(path):
            if r["ser"] not in ("EQ", "BE") or r["dp"] is None:
                continue
            j = ci.get(r["sym"])
            if j is None:
                continue
            pr = 0 if r["ser"] == "EQ" else 1
            if j not in best or pr < best[j][0]:
                best[j] = (pr, r["dp"])
        for j, (_, v) in best.items():
            dp[i, j] = v
    return dp


def delivery_coverage(p, dp, since=WINDOW_START):
    """Share of panel (symbol, session) cells in the window with a finite close that also have a finite delivery %."""
    cols = [i for i, d in enumerate(p.dates) if d >= since]
    if not cols or dp is None:
        return dict(finite=0, total=0, pct=0.0)
    C = p.close[cols]
    D = dp[cols]
    tot = int(np.isfinite(C).sum())
    fin = int((np.isfinite(C) & np.isfinite(D)).sum())
    return dict(finite=fin, total=tot, pct=round(fin / tot, 4) if tot else 0.0)


def load_field(p, name):
    """Wide-store field aligned to panel p (dates x symbols). Missing store rows are NaN, never guessed."""
    import bhav_store as BS
    import os
    meta = BS._read_meta()
    path = os.path.join(BS.WIDE_DIR, name + ".dat")
    if not meta or not os.path.exists(path):
        raise SystemExit(f"bhav wide store field {name} missing")
    n, m = len(meta["dates"]), len(meta["symbols"])
    mm = np.memmap(path, dtype="float64", mode="r", shape=(n, m))
    di = {d: i for i, d in enumerate(meta["dates"])}
    si = {s: j for j, s in enumerate(meta["symbols"])}
    rws = np.array([di.get(d, -1) for d in p.dates])
    cls = np.array([si.get(str(s), -1) for s in p.syms])
    out = np.full((len(rws), len(cls)), np.nan)
    ro, co = rws >= 0, cls >= 0
    if ro.any() and co.any():
        out[np.ix_(ro, co)] = np.asarray(mm[np.ix_(rws[ro], cls[co])], dtype="float64")
    del mm
    return out


def _load_panel_inputs(end):
    p, rows, m = JLAW.load_panel(end)
    fno = SN.load_fno()
    names, peers = JLAW._theme_map(p)
    opens = JLAW.load_opens(p)
    if opens is None:
        raise SystemExit("bhav wide store has no open.dat: spec requires opens")
    volume = load_field(p, "volume")
    first = next((d for d in p.dates if d >= WINDOW_START), p.dates[-1])
    i0 = p.dates.index(first)
    dp = load_delivery(p, p.dates[max(0, i0 - 25)])
    return p, rows, m, fno, peers, opens, volume, dp


# ================================================================ master commands
def dry_run(upto=None):
    end = upto or JLAW.latest_session()
    p, rows, m, fno, peers, opens, volume, dp = _load_panel_inputs(end)
    cov = delivery_coverage(p, dp)
    use_dp = cov["pct"] >= DP_COVERAGE_MIN
    ctx = build_context(p, rows, m, opens, volume, dp if use_dp else None, fno, peers)
    confl = (lambda sym, t: JE.confluence(m, sym, t)) if m is not None else None
    events, scale_skips = extract_events(ctx, since=WINDOW_START, upto=end, confluence_fn=confl)

    raw, fresh_n = Counter(), Counter()
    for e in events:
        raw[e["family"]] += 1
        if e["fresh"]:
            fresh_n[e["family"]] += 1
    live = [e for e in events if e["fresh"]]
    fills = {}
    for e in live:
        b = ctx.bars[e["col"]]
        st, k, px = fill_scan(e, b, e["row"])
        e["fill_status"], e["fill_day"], e["fill_px"] = st, k, px
        fills.setdefault(e["family"], {s: 0 for s in STATUS_KEYS})[st] += 1
    axis_counts = {}
    for e in live:
        for ax in SECONDARY_AXES:
            lv = str(e.get(ax))
            axis_counts.setdefault(e["family"], {}).setdefault(ax, {}).setdefault(lv, 0)
            axis_counts[e["family"]][ax][lv] += 1
    cells, two_c, three_c = declare_cells(events)
    ties = sum(1 for e in live if e["family"] == FAM_F1 and e.get("ref_tie"))
    doc = dict(
        study="smc_poly",
        window=dict(start=WINDOW_START, end=end, holdoutStart=GRID.holdout_start(end)),
        panel_sessions=len(p.dates),
        implemented=list(IMPLEMENTED),
        blocked=dict(BLOCKED),
        raw_signals=dict(raw), fresh_events=dict(fresh_n), scale_gate_skips=scale_skips,
        axis_counts_fresh=axis_counts,
        fill_status_fresh=fills,
        declared_cells_count=len(cells),
        cells=[[list(pair) for pair in c] for c in cells],
        two_way_declared=sum(1 for k in two_c if two_c[k] >= MIN_N),
        three_way_declared=sum(1 for k in three_c if three_c[k] >= MIN_N),
        delivery_coverage=dict(cov, threshold=DP_COVERAGE_MIN, used_for_deliv_spike=use_dp,
                               note="stop point A: below threshold sets deliv_spike to na everywhere" if not use_dp else "ok"),
        f1_ref_ties=ties,
        outcome_free=True,
        notes=[
            "rank_tier is constant clean_top_tier (no scan ranks these families); its 2-way cells duplicate family-only membership.",
            "na levels (not measured) are never declared as cells.",
            "sector_state and F6 basket = chained equal-weight peer-return index (base 100), ruling Q-F6.",
            "Volume = bhav wide store volume (TTL_TRD_QNTY). Delivery = bhav dp, EQ preferred over BE.",
            "F2/F3/F4 displacement and impulse bars are bullish (ruling Q-F2, Q-F4 up-close run).",
        ],
    )
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    DRYRUN_PATH.write_text(json.dumps(_jsonable(doc), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return doc


def build_config(window_end, cells, boots=BOOTS):
    return GRID.GridConfig(
        window_start=WINDOW_START, window_end=window_end, cells=tuple(cells),
        bars=GRID.PassBars(min_n=100, thin_n=MIN_N, fdr=.10, cvar_floor_r=None),
        min_train_dates=40, test_dates=15, boots=boots, seed=SEED)


def preregister(force=False):
    if not DRYRUN_PATH.exists():
        raise SystemExit("Run --dry-run first")
    doc = json.loads(DRYRUN_PATH.read_text(encoding="utf-8"))
    cells = [tuple(tuple(pair) for pair in c) for c in doc["cells"]]
    cfg = build_config(doc["window"]["end"], cells)
    rec = GRID.registration_record(AXES, cfg)
    if REGISTRATION_PATH.exists():
        if not force:
            raise SystemExit(f"{REGISTRATION_PATH} exists")
        REGISTRATION_PATH.unlink()
    wrote = PREREG.write_registration(rec, "smc_poly_prereg", directory=STUDY_DIR)
    return dict(path=str(wrote), hash=rec["hash"], cells=len(cells), primary_exit=PRIMARY_EXIT)


def _twin(ctx, ev, excluded, rule, mode, valid):
    """Paired same-date baseline (spec s6). Liquidity-tier match, no event of any family that day, seeded, geometry in ATR units.
    Returns (baseline_net_r or None, tries, twin symbol or None)."""
    t, j = ev["row"], ev["col"]
    atr_e = ev["atr14"]
    if not np.isfinite(atr_e) or atr_e <= 0:
        return None, 0, None
    off = (ev["entry"] - float(ctx.p.close[t, j])) / atr_e
    sd = (ev["entry"] - ev["stop"]) / atr_e
    t1 = None if ev.get("tp1") is None else (ev["tp1"] - ev["entry"]) / atr_e
    t2 = None if ev.get("tp2") is None else (ev["tp2"] - ev["entry"]) / atr_e
    cands = [k for k in range(ctx.N) if k != j and ctx.bars[k] is not None and ctx.syms[k] not in excluded
             and ctx.liq[t, k] and ctx.tier(t, k) == ev.get("liquidity") and np.isfinite(ctx.bars[k].atr[t])
             and np.isfinite(ctx.p.close[t, k])]
    if not cands:
        return None, 0, None
    rng = np.random.default_rng(_seed(ev["family"], ev["symbol"], ev["date"]) ^ SEED)
    for tries in range(1, TWIN_TRIES + 1):
        k = cands[int(rng.integers(len(cands)))]
        bk = ctx.bars[k]
        a = bk.atr[t]
        cl = float(ctx.p.close[t, k])
        entry = cl + off * a
        stop = entry - sd * a
        tp1 = None if t1 is None else entry + t1 * a
        tp2 = None if t2 is None else entry + t2 * a
        if not stop < entry:
            continue
        res = simulate(rule, dict(ev, symbol=ctx.syms[k]), bk, t, liquidity_tier=ev.get("liquidity"), entry=entry, stop=stop,
                       tp1=tp1, tp2=tp2, mode=mode, valid=valid)
        if "net_r" in res:
            return res["net_r"], tries, ctx.syms[k]
    return None, TWIN_TRIES, None


def _score_rule(ctx, ev, rule, by_day):
    """('scored', row) | ('void', reason) | ('pending', None) for one event under one exit rule."""
    b = ctx.bars[ev["col"]]
    sim = simulate(rule, ev, b, ev["row"], liquidity_tier=ev.get("liquidity"))
    if "net_r" not in sim:
        if sim.get("pending"):
            return "pending", None
        return "void", str(sim.get("void"))
    base, tries, tsym = _twin(ctx, ev, by_day.get(ev["row"], set()), rule, ev["entry_mode"], ev["valid_sessions"])
    row = dict(trade_id=f"{ev['family']}|{ev['symbol']}|{ev['date']}|{rule}", date=ev["date"], symbol=ev["symbol"],
               family=ev["family"], rule=rule, net_r=float(sim["net_r"]),
               baseline_r=None if base is None else float(base),
               resolved_date=ctx.p.dates[min(sim["resolved_idx"], len(ctx.p.dates) - 1)],
               twin_tries=tries, twin_symbol=tsym)
    for ax in AXES:
        if ax != "family":
            row[ax] = str(ev.get(ax))
    return "scored", row


def _ci95(values, dates):
    if not values:
        return None
    ci = GRID.bootstrap_ci(values, dates, boots=BOOTS, seed=SEED)
    return None if ci is None else [float(ci[0]), float(ci[1])]


def _heat(rows, row_key, row_levels):
    """mean net R and N, row_key x chop_er15 (rows are the scored primary rows, dev + holdout pooled)."""
    mean_m, n_m = [], []
    for lv in row_levels:
        mrow, nrow = [], []
        for cv in CHOP_LEVELS:
            vals = [r["net_r"] for r in rows if r[row_key] == lv and r["chop_er15"] == cv]
            nrow.append(len(vals))
            mrow.append(float(np.mean(vals)) if vals else None)
        mean_m.append(mrow)
        n_m.append(nrow)
    return dict(rows=list(row_levels), cols=list(CHOP_LEVELS), mean_net_r=mean_m, n=n_m)


def _monthly(rows):
    buckets = {}
    for r in rows:
        buckets.setdefault(r["date"][:7], []).append(r["net_r"])
    return [dict(month=k, n=len(v), mean_net_r=float(np.mean(v))) for k, v in sorted(buckets.items())]


def _summary(end, cutoff, scored, paired, raw, fresh_n, fill_counts, voids, pending, missing, cov):
    fams = {}
    heat, monthly = {}, {}
    for fam in IMPLEMENTED:
        srows = scored.get(fam, [])
        prows = paired.get(fam, [])
        deltas = [r["net_r"] - r["baseline_r"] for r in prows]
        hold = [r for r in srows if r["date"] >= cutoff]
        fams[fam] = dict(
            primary_exit=PRIMARY_EXIT[fam],
            raw_signals=int(raw.get(fam, 0)),
            fresh=int(fresh_n.get(fam, 0)),
            fill_status={k: int(fill_counts.get(fam, {}).get(k, 0)) for k in STATUS_KEYS},
            scored_n=len(srows),
            pooled_mean_net_r=float(np.mean([r["net_r"] for r in srows])) if srows else None,
            paired_n=len(prows),
            pooled_mean_baseline_r=float(np.mean([r["baseline_r"] for r in prows])) if prows else None,
            mean_paired_delta=float(np.mean(deltas)) if deltas else None,
            paired_delta_ci95=_ci95(deltas, [r["date"] for r in prows]),
            win_rate=float(np.mean([r["net_r"] > 0 for r in srows])) if srows else None,
            holdout_n=len(hold),
            holdout_pooled_mean_net_r=float(np.mean([r["net_r"] for r in hold])) if hold else None,
            missing_twins=int(missing.get(fam, 0)),
            voids={k: int(v) for k, v in voids.get(fam, {}).items()},
            pending_primary=int(pending.get(fam, 0)),
        )
        heat[fam] = dict(label="primary exit, development and holdout pooled",
                         sector_state_x_chop_er15=_heat(srows, "sector_state", SECTOR_LEVELS),
                         regime_x_chop_er15=_heat(srows, "regime", REGIME_LEVELS))
        monthly[fam] = _monthly(srows)
    return dict(window=dict(start=WINDOW_START, end=end, holdoutStart=cutoff), families=fams, heat=heat,
                monthly=monthly, delivery_coverage=cov, missing_twins_by_family={f: int(missing.get(f, 0)) for f in IMPLEMENTED},
                void_counts={f: {k: int(v) for k, v in voids.get(f, {}).items()} for f in IMPLEMENTED},
                note="monthly series and heat tables use the primary exit; N and means pool development and holdout")


def final_run(upto=None):
    if not REGISTRATION_PATH.exists():
        raise SystemExit("No registration: run --preregister first")
    dry = json.loads(DRYRUN_PATH.read_text(encoding="utf-8"))
    end = dry["window"]["end"]
    cells = [tuple(tuple(pair) for pair in c) for c in dry["cells"]]
    cutoff = GRID.holdout_start(end)
    p, rows, m, fno, peers, opens, volume, dp = _load_panel_inputs(end)
    cov = delivery_coverage(p, dp)
    use_dp = cov["pct"] >= DP_COVERAGE_MIN
    ctx = build_context(p, rows, m, opens, volume, dp if use_dp else None, fno, peers)
    confl = (lambda sym, t: JE.confluence(m, sym, t)) if m is not None else None
    events, _ = extract_events(ctx, since=WINDOW_START, upto=end, confluence_fn=confl)
    by_day = {}
    for e in events:
        by_day.setdefault(e["row"], set()).add(e["symbol"])
    raw, fresh_n = Counter(), Counter()
    for e in events:
        raw[e["family"]] += 1
        if e["fresh"]:
            fresh_n[e["family"]] += 1

    fill_counts, voids, pending = {}, {}, Counter()
    scored, paired = {}, {}
    missing, missing_exp = Counter(), {}
    explore_paired = {rule: [] for fam in EXPLORATORY_EXIT for rule in EXPLORATORY_EXIT[fam]}
    for ev in (e for e in events if e["fresh"]):
        fam = ev["family"]
        b = ctx.bars[ev["col"]]
        st, _, _ = fill_scan(ev, b, ev["row"])
        fill_counts.setdefault(fam, {s: 0 for s in STATUS_KEYS})[st] += 1
        if st in ("not_filled", "invalidated"):
            voids.setdefault(fam, Counter())[st] += 1
        if st == "pending":
            continue
        kind, data = _score_rule(ctx, ev, PRIMARY_EXIT[fam], by_day)
        if kind == "pending":
            pending[fam] += 1
        elif kind == "void":
            voids.setdefault(fam, Counter())[data] += 1
        else:
            scored.setdefault(fam, []).append(data)
            if data["baseline_r"] is None:
                missing[fam] += 1           # unpaired: kept in the descriptive N, never passed to the grid
            else:
                paired.setdefault(fam, []).append(data)
        for rule in EXPLORATORY_EXIT[fam]:
            kind_e, data_e = _score_rule(ctx, ev, rule, by_day)
            if kind_e == "scored":
                if data_e["baseline_r"] is None:
                    missing_exp.setdefault(rule, Counter())[fam] += 1
                else:
                    explore_paired[rule].append(data_e)

    cfg = build_config(end, cells)
    prim_rows = [r for fam in IMPLEMENTED for r in paired.get(fam, [])]
    prim = GRID.run_grid(prim_rows, AXES, cfg, prereg_path=REGISTRATION_PATH, final=True)
    exp = {}
    for rule, rs in explore_paired.items():
        exp[rule] = dict(note="exploratory, not corrected for the exit family", rows=GRID.run_grid(rs, AXES, cfg, prereg_path=REGISTRATION_PATH, final=True)["rows"])
    summary = _summary(end, cutoff, scored, paired, raw, fresh_n, fill_counts, voids, pending, missing, cov)
    out = dict(final=True, window=dict(start=WINDOW_START, end=end, holdoutStart=cutoff), primary=prim,
               exploratory=exp, missing_twins=int(sum(missing.values())),
               missing_twins_by_family={f: int(missing.get(f, 0)) for f in IMPLEMENTED},
               missing_twins_exploratory={r: {f: int(n) for f, n in c.items()} for r, c in missing_exp.items()},
               use_delivery=use_dp, summary=summary)
    STUDY_DIR.mkdir(parents=True, exist_ok=True)
    EDGE_MAP_PATH.write_text(json.dumps(_jsonable(out), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    REPORT_PATH.write_text(_report(out), encoding="utf-8")
    return out


def _fmt(x, nd=4):
    return "n/a" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def _report(out):
    s = out["summary"]
    lines = ["# SMC / Wyckoff / Fib polymorphic study: REPORT", "",
             f"Window {out['window']['start']} to {out['window']['end']}; holdout from {out['window']['holdoutStart']}.",
             f"Delivery coverage: {s['delivery_coverage']}. Delivery used for deliv_spike: {out['use_delivery']}.", "",
             "## Per family (primary exit)", "",
             "| family | exit | raw | fresh | filled | not_filled | invalidated | pending | scored N | mean net R | paired N | mean baseline R | mean delta | delta 95% CI | win rate | holdout N | holdout mean R | missing twins |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for fam, f in s["families"].items():
        fs = f["fill_status"]
        lines.append(f"| {fam} | {f['primary_exit']} | {f['raw_signals']} | {f['fresh']} | {fs['filled']} | {fs['not_filled']} | "
                     f"{fs['invalidated']} | {fs['pending']} | {f['scored_n']} | {_fmt(f['pooled_mean_net_r'])} | {f['paired_n']} | "
                     f"{_fmt(f['pooled_mean_baseline_r'])} | {_fmt(f['mean_paired_delta'])} | {f['paired_delta_ci95']} | "
                     f"{_fmt(f['win_rate'], 3)} | {f['holdout_n']} | {_fmt(f['holdout_pooled_mean_net_r'])} | {f['missing_twins']} |")
    lines += ["", "## Primary-exit FDR grid", "", "| family | cell | N | mean R | CI | q | holdout R | status |", "|---|---|---|---|---|---|---|---|"]
    for r in out["primary"]["rows"]:
        cell = " / ".join(f"{a}={v}" for a, v in r["cell"])
        ho = r["holdout"]["mean"] if r.get("holdout") else None
        lines.append(f"| {r['cell'][0][1]} | {cell} | {r['N']} | {_fmt(r['raw_mean_r'])} | {r['ci']} | {_fmt(r['q_value'], 3)} | {_fmt(ho)} | {r['status']} |")
    lines += ["", "## Heat tables (primary exit, development + holdout pooled): mean net R and N", ""]
    for fam, h in s["heat"].items():
        for key in ("sector_state_x_chop_er15", "regime_x_chop_er15"):
            t = h[key]
            lines.append(f"### {fam}: {key}")
            lines.append("| row \\ chop | " + " | ".join(t["cols"]) + " |")
            lines.append("|---|" + "---|" * len(t["cols"]))
            for rl, mrow, nrow in zip(t["rows"], t["mean_net_r"], t["n"]):
                lines.append(f"| {rl} | " + " | ".join(f"{_fmt(mv)} (N={nv})" for mv, nv in zip(mrow, nrow)) + " |")
            lines.append("")
    lines += ["## Monthly primary net R (YYYY-MM)", ""]
    for fam, series in s["monthly"].items():
        lines.append(f"- {fam}: " + "; ".join(f"{x['month']} N={x['n']} R={_fmt(x['mean_net_r'])}" for x in series))
    lines += ["", f"Missing twins by family (excluded from the grid): {s['missing_twins_by_family']}",
              f"Void counts by reason: {s['void_counts']}", "",
              "Exploratory exits (not corrected) are in edge_map.json under 'exploratory'.", ""]
    return "\n".join(lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="SMC / Wyckoff / Fib polymorphic study (six families)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--preregister", action="store_true")
    ap.add_argument("--force-prereg", action="store_true")
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--upto", help="YYYY-MM-DD end date (default latest bhav session)")
    a = ap.parse_args(argv)
    if a.dry_run:
        d = dry_run(a.upto)
        print(json.dumps(dict(dryRun=True, window=d["window"], fresh=d["fresh_events"], declared_cells=d["declared_cells_count"],
                              delivery=d["delivery_coverage"]), indent=2))
        return 0
    if a.preregister:
        print(json.dumps(preregister(force=a.force_prereg), indent=2))
        return 0
    if a.final:
        o = final_run(a.upto)
        print(json.dumps(dict(final=True, primary_rows=len(o["primary"]["rows"]), missing_twins=o["missing_twins"]), indent=2))
        return 0
    ap.error("Pass --dry-run, --preregister or --final")
    return 1


if __name__ == "__main__":
    from tools.testlab import study_smc_poly as _self
    sys.exit(_self.main())

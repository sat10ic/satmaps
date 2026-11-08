# SUPERSEDED (audit m11, 2026-11-01): the liquidity score here is computed WITHOUT the auction-close mask; LS is unmasked after 2026-08-03. Kept only so Phase 1 reproduces; do not use for new evidence.
"""Candidate-setup discovery study (design/agent_briefs/candidate_setups_study.md).

EXPLORATORY and UNPROVEN BY CONSTRUCTION. Reads bhavcopy + feeds, writes ONLY design/data/candidate_setups/results.json.
Touches no registry, snipe, presence or production file. No network. No git.

Method in one paragraph
  Signals (bars <= t only) for 12 families -> entries at t+1 or later (E1 buy-stop above the signal-day high, E2 next open,
  E3 limit k x ADR below the signal close) -> exits after the entry day (snipe_ledger.resolve_trade X1/X2/X3/X4/X6 plus two small
  fixed-close customs) -> net R after snipe_ledger.tier_costs. Base rate = every other liquid stock-day of the same session and
  liquidity tier scored with the same entry, stop and exit (the expectation of "random entries matched by session and tier",
  computed exactly instead of sampled). lift = event net R - matched control mean, paired per event; CI95 and p by a
  date-clustered bootstrap; BH-FDR over every declared (family, entry, exit) cell.

Generic stop (all families, all controls): min(5-session low x 0.998, signal close x (1 - 1.5 ADR%)). One rule everywhere so R is
comparable between a family and its control; family-specific structural stops are NOT tested (DEP alone adds the day-1 low).
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import json
import math
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))

import snipe_ledger as LEDGER  # noqa: E402  resolve_trade / tier_costs (the one fill + exit model)

OUT_DIR = ROOT / "design" / "data" / "candidate_setups"
RESULTS_PATH = OUT_DIR / "results.json"
FEEDS = ROOT / "design" / "data" / "feeds"
IPO_CSV = ROOT / "design" / "data" / "ipo_in_year_2026-09-23.csv"
UPTO = "2026-10-27"
WINDOW = 250                    # signal sessions
WARMUP = 140                    # sessions loaded before the window (SMA50, RS63, z60, 130-session corporate-action guard)
HOLD = 5                        # snipe_ledger.MAX_HOLD
COOLDOWN = 5
MIN_N, MIN_SESSIONS = 30, 15
BOOT = 2000
SEED = 20261028
TURN_MIN_LAKH = 500.0           # Rs 5 Cr median 20-session turnover (frame unit Rs lakh)
MIN_CLOSE = 20.0
STOP_ADR, STOP_L5 = 1.5, 0.998
E3_ADR, E3B_PCT = 0.75, 0.03
ADJ_THRESH = 0.05               # |PREV_CLOSE / previous close - 1| above this = corporate-action adjustment (split / bonus / rights)
ADJ_GUARD = 130                 # sessions an adjustment poisons the chain indicators
BM_COVER_FROM = "2025-12-31"    # first signal session whose next 3 sessions can only hold meeting dates present in the BM feed
LAST_N = 10
TIERS = ("ge50cr", "10to50cr", "lt10cr")
SER_RANK = {"EQ": 0, "BE": 1, "BZ": 2}
STATES = ("FLUSH", "STRIKE", "RECOVERY", "NORMAL")
ENTRY_MODE = {"E1": "buy_stop", "E2": "next_open", "E3": "limit", "E3b": "limit"}
EXIT_RULE = {"X1": "time3", "X2": "hold5", "X3": "thirds", "X4": "connors", "X6": "triple_barrier"}
# pool combos = every (entry, exit) any family needs
COMBOS = ([("E1", x) for x in ("X1", "X2", "X3", "X6")]
          + [("E2", x) for x in ("X1", "X2", "X3", "X4", "X6", "FC1", "FC2", "DCRR")]
          + [("E3", x) for x in ("X1", "X4", "X6")]
          + [("E3b", x) for x in ("X1", "X4")])


# ====================================================================== small numeric helpers
def _df(a):
    return pd.DataFrame(a)


def rmed(a, w, minp):
    return _df(a).rolling(w, min_periods=minp).median().to_numpy()


def rmean(a, w, minp):
    return _df(a).rolling(w, min_periods=minp).mean().to_numpy()


def rmax(a, w, minp):
    return _df(a).rolling(w, min_periods=minp).max().to_numpy()


def rmin(a, w, minp):
    return _df(a).rolling(w, min_periods=minp).min().to_numpy()


def shift(a, k=1):
    out = np.full(a.shape, np.nan, dtype=a.dtype if a.dtype.kind == "f" else float)
    if k < a.shape[0]:
        out[k:] = a[:-k] if k else a
    return out


def zprior(x, lb=60, minp=20):
    """z of x[t] against the PRIOR lb entries (today excluded, NaN skipped); NaN when < minp priors or variance ~ 0. footprint.zscore, vectorised."""
    ok = np.isfinite(x)
    x0 = np.where(ok, x, 0.0)
    n = shift(_df(ok.astype(float)).rolling(lb, min_periods=1).sum().to_numpy(), 1)
    s1 = shift(_df(x0).rolling(lb, min_periods=1).sum().to_numpy(), 1)
    s2 = shift(_df(x0 * x0).rolling(lb, min_periods=1).sum().to_numpy(), 1)
    with np.errstate(all="ignore"):
        m = s1 / n
        var = s2 / n - m * m
        z = (x - m) / np.sqrt(var)
    z[~ok | ~(n >= minp) | ~(var > 1e-12)] = np.nan
    return z


def ema_cols(c, span=21):
    k = 2.0 / (span + 1)
    e = np.full(c.shape, np.nan)
    for t in range(c.shape[0]):
        prev = e[t - 1] if t else np.full(c.shape[1], np.nan)
        cur = c[t]
        new = np.where(np.isfinite(prev), prev + k * (cur - prev), cur)
        e[t] = np.where(np.isfinite(cur), new, prev)
    return e


def rsi2_cols(c):
    """2-period Wilder RSI (features.connors_rsi2): avg = (avg_prev + x) / 2, seeded at the first move; masked for the first 10 sessions."""
    T, N = c.shape
    out = np.full((T, N), np.nan)
    au = np.full(N, np.nan)
    ad = np.full(N, np.nan)
    for t in range(1, T):
        d = c[t] - c[t - 1]
        u, dn = np.maximum(d, 0.0), np.maximum(-d, 0.0)
        have = np.isfinite(d)
        au = np.where(have, np.where(np.isfinite(au), (au + u) / 2.0, u), au)
        ad = np.where(have, np.where(np.isfinite(ad), (ad + dn) / 2.0, dn), ad)
        with np.errstate(all="ignore"):
            r = 100.0 - 100.0 / (1.0 + au / ad)
        r = np.where(ad <= 1e-12, np.where(au > 1e-12, 100.0, 50.0), r)
        r = np.where(au <= 1e-12, np.where(ad > 1e-12, 0.0, r), r)
        out[t] = np.where(have, r, np.nan)
    out[:10] = np.nan
    return out


def pct_rank_rows(x, base):
    """Per row: percentile (0..100) of x[t, j] within the sorted x[t][base[t]] distribution (NaN when < 20 base names)."""
    T, N = x.shape
    out = np.full((T, N), np.nan)
    for t in range(T):
        b = x[t][base[t] & np.isfinite(x[t])]
        if b.size < 20:
            continue
        b = np.sort(b)
        v = x[t]
        ok = np.isfinite(v)
        out[t, ok] = np.searchsorted(b, v[ok], side="right") / b.size * 100.0
    return out


def tick_up(h):
    """buy-stop: study_phase_d / UR convention round(max(h * 1.001, h + 0.05), 2)."""
    return np.round(np.maximum(h * 1.001, h + 0.05), 2)


# ====================================================================== features (every value at row t uses rows <= t only)
def compute_features(D: dict, ext: dict) -> dict:
    """D: dates + (T, N) arrays o h l c prev v turn avg trades dq, ser (0 none, 1 EQ, 2 other), notetf (N,).
    ext: regime (T,), chop (T,), idx_below200 (T,), react (T,N bool), bm_ahead (T,N int), listing_ord (N,) float (NaN = none), date_ord (T,)."""
    c, h, l, o = D["c"], D["h"], D["l"], D["o"]
    prev, v, turn, avg, trades, dq = D["prev"], D["v"], D["turn"], D["avg"], D["trades"], D["dq"]
    T, N = c.shape
    F = {}
    with np.errstate(all="ignore"):
        c1, c2, c3 = shift(c, 1), shift(c, 2), shift(c, 3)
        ratio = c / prev
        ret = np.where((prev > 0) & (ratio > 0.55) & (ratio < 1.80), (ratio - 1.0) * 100.0, np.nan)
        adjflag = np.isfinite(c1) & np.isfinite(prev) & (np.abs(prev / c1 - 1.0) > ADJ_THRESH)
        brkflag = np.isfinite(c1) & ((c / c1 <= 0.55) | (c / c1 >= 1.80))
        bad = (adjflag | brkflag).astype(float)
        F["adj_recent"] = rmax(bad, ADJ_GUARD + 1, 1) > 0
        fwd = np.zeros((T, N), dtype=bool)                       # an adjustment inside the next HOLD bars voids the trade (raw bars cannot score it)
        for k in range(1, HOLD + 1):
            fwd[:-k] |= bad[k:] > 0
        F["fwd_adj"] = fwd
        rng_ = h - l
        adr = shift(rmean(rng_, 20, 5), 1) / c * 100.0
        adr[~(c > 0)] = np.nan
        dcr = np.where(h > l, (c - l) / (h - l), np.nan)
        ls = ((c - avg) / avg * 100.0) / adr
        ret_adr = ret / adr
        sma5 = rmean(c, 5, 5)
        sma50 = rmean(c, 50, 45)
        ema21 = ema_cols(c, 21)
        rsi2 = rsi2_cols(c)
        lndv = np.log(np.where((dq > 0) & (avg > 0), dq * avg, np.nan))
        lnsv = np.log(np.where((v - dq > 0) & (avg > 0), (v - dq) * avg, np.nan))
        lnt = np.log(np.where((turn > 0) & (trades > 0), turn * 1e5 / trades, np.nan))
        lnv = np.log(np.where(v > 0, v, np.nan))
        dvz, tz, volz = zprior(lndv), zprior(lnt), zprior(lnv)
        vmed = shift(rmed(v, 20, 15), 1)                         # prior-20-session median volume (today excluded)
        eq = D["ser"] == 1
        noneq = (D["ser"] == 2).astype(float)
        bad20 = rmax(noneq, 20, 1) > 0
        turn_med = rmed(turn, 20, 20)
        turn_med_y = rmed(turn, 20, 8)                           # young listings: >= 8 prints
        notetf = np.broadcast_to(D["notetf"][None, :], (T, N))
        base_ok = eq & ~bad20 & (c >= MIN_CLOSE) & notetf & ~F["adj_recent"]
        liq = base_ok & (turn_med >= TURN_MIN_LAKH)
        # circuit lock: zero-range day, or a close at the band limit (5/10/20 %) on the high / low
        lock0 = np.isfinite(h) & (h == l)
        near = (np.abs(np.abs(ret) - 5) <= 0.15) | (np.abs(np.abs(ret) - 10) <= 0.15) | (np.abs(np.abs(ret) - 20) <= 0.15)
        locked = lock0 | (near & (((ret > 0) & (c == h)) | ((ret < 0) & (c == l))))
        up50 = (c > sma50) & (sma50 > shift(sma50, 5))
        ret21 = c / shift(c, 21) - 1.0
        ret63 = c / shift(c, 63) - 1.0
        rs21 = pct_rank_rows(ret21, liq)
        rs63 = pct_rank_rows(ret63, liq)
        up = ret > 0
        down1 = c < c1
        consec3 = (c < c1) & (c1 < c2) & (c2 < c3)
        # compression + pocket pivot (features.py definitions)
        rg7 = rmin(rng_, 6, 6)
        nr7 = rng_ < shift(rg7, 1)
        inside = (h < shift(h, 1)) & (l > shift(l, 1))
        nr4 = rng_ < shift(rmin(rng_, 3, 3), 1)
        coil3 = (rmax(h, 3, 3) - rmin(l, 3, 3)) / c * 100.0 / adr
        downvol = np.where(ret < 0, v, np.nan)
        pp = up & (dcr >= 0.65) & (v > shift(rmax(downvol, 10, 1), 1))
        # footprint classes that matter here (footprint._classify, first two branches)
        have = np.isfinite(ret) & np.isfinite(dcr) & np.isfinite(ls) & np.isfinite(dvz) & np.isfinite(tz)
        cls_acc = have & (ret > 0) & (dvz >= 1.0) & (ls >= 0) & (dcr >= 0.55)
        cls_hdu = have & ~cls_acc & (ret > 0) & (ret_adr >= 0.5) & (o > 0) & (c >= o) & (dvz >= 2.0) & (dcr >= 0.55)
        F.update(ret=ret, adr=adr, dcr=dcr, ls=ls, ret_adr=ret_adr, sma5=sma5, sma50=sma50, ema21=ema21, rsi2=rsi2, dvz=dvz, tz=tz,
                 volz=volz, vmed=vmed, eq=eq, liq=liq, turn_med=turn_med, turn_med_y=turn_med_y, base_ok=base_ok, locked=locked, up50=up50,
                 rs21=rs21, rs63=rs63, consec3=consec3, nr7=nr7, nr4=nr4, inside=inside, coil3=coil3, pp=pp, cls_acc=cls_acc, cls_hdu=cls_hdu,
                 down1=down1, c1=c1)
        F["L5"] = rmin(l, 5, 5)
        F["H20"] = rmax(h, 20, 20)
        F["prev20h"] = shift(rmax(h, 20, 20), 1)
        F["run10"] = (c1 / shift(c, 11) - 1.0) * 100.0
        F["gap_pct"] = (o / prev - 1.0) * 100.0
        # young-listing machinery
        dord = np.asarray(ext["date_ord"], dtype=float)[:, None]
        lord = np.asarray(ext["listing_ord"], dtype=float)[None, :]
        F["days_listed"] = dord - lord                           # calendar days since listing (NaN = no listing record)
        k0 = ext.get("listing_idx")
        av = np.full((T, N), np.nan)
        if k0 is not None:
            pv = np.where(np.isfinite(avg) & np.isfinite(v), avg * v, 0.0)
            vv = np.where(np.isfinite(avg) & np.isfinite(v), v, 0.0)
            for j in range(N):
                k = int(k0[j])
                if k < 0:
                    continue
                cs, cq = np.cumsum(pv[k:, j]), np.cumsum(vv[k:, j])
                av[k:, j] = np.where(cq > 0, cs / cq, np.nan)
        F["avwap"] = av
        F["vmed_y"] = shift(rmed(v, 20, 8), 1)
    return F


def generic_refs(D, F):
    """(stop, eb1, eb3, eb3b) per stock-day from bars <= t."""
    c, h = D["c"], D["h"]
    with np.errstate(all="ignore"):
        stop = np.round(np.minimum(F["L5"] * STOP_L5, c * (1.0 - STOP_ADR * F["adr"] / 100.0)), 2)
        eb1 = tick_up(h)
        eb3 = np.round(c * (1.0 - E3_ADR * F["adr"] / 100.0), 2)
        eb3b = np.round(c * (1.0 - E3B_PCT), 2)
    return stop, eb1, eb3, eb3b


# ====================================================================== family signals (raw hits; filters and cooldown applied later)
def family_hits(D, F, ext, groups=None) -> dict:
    """{name: dict(mask=(T,N) bool | None, tj=(t, j) | None, extra arrays aligned to tj)}. Raw: no universe filter, no cooldown."""
    c, h, l, v = D["c"], D["h"], D["l"], D["v"]
    T, N = c.shape
    out = {}
    with np.errstate(all="ignore"):
        adr, dcr, ret, ra = F["adr"], F["dcr"], F["ret"], F["ret_adr"]
        stop, eb1, _, _ = generic_refs(D, F)
        regime = np.asarray(ext["regime"])[:, None]
        chop = np.asarray(ext["chop"])[:, None]
        # 1 WASHOUT_RSI2
        trend = F["up50"] | (F["rs63"] >= 70)
        wash = (F["rsi2"] < 10) | F["consec3"]
        near21 = np.abs(c / F["ema21"] - 1.0) * 100.0 <= adr
        out["WASHOUT_RSI2"] = dict(mask=trend & wash & near21)
        # 2 CAPITULATION_BEAR
        mkt_bear = (np.asarray(ext["idx_below200"])[:, None]) | (regime == "FLUSH")
        out["CAPITULATION_BEAR"] = dict(mask=(F["rsi2"] < 2) & mkt_bear)
        # 3 UR_RECLAIM_21_50 (+ 10 breakout control)
        vdu = v <= 0.85 * F["vmed"]
        cd = np.zeros((T, N))
        dn = F["down1"]
        cd[0] = 0
        for t in range(1, T):
            cd[t] = np.where(dn[t], cd[t - 1] + 1, 0)
        cd1 = shift(cd, 1)
        ema_p, sma_p = shift(F["ema21"], 1), shift(F["sma50"], 1)
        ur = np.zeros((T, N), dtype=bool)
        for p in (2, 3, 4, 5):
            sel = (cd1 == p) if p < 5 else (cd1 >= 5)
            minl = shift(rmin(l, p, p), 1)
            anyvdu = shift(rmax(vdu.astype(float), p, p), 1) > 0
            t21, t50 = minl <= ema_p, minl <= sma_p
            lvl = np.maximum(np.where(t21, ema_p, -np.inf), np.where(t50, sma_p, -np.inf))
            ur |= sel & (t21 | t50) & anyvdu & (c > lvl)
        ur &= (dcr >= 0.58) & (ret > 0) & F["up50"]
        room = (F["H20"] - eb1) / (eb1 - stop)
        ur &= room >= 1.2
        out["UR_RECLAIM_21_50"] = dict(mask=ur)
        brk = (c > F["prev20h"]) & F["up50"]
        out["BREAKOUT20_CONTROL"] = dict(mask=brk)
        # 5 EP_DAY1_EOD (+ 4 DEP built from the same day-1 gate)
        react = np.asarray(ext["react"])
        ep_gate = react & (ra >= 2.0) & (dcr >= 0.70) & (v >= 3.0 * F["vmed"]) & ~F["locked"]
        ep = ep_gate & (F["run10"] <= 12.0)
        out["EP_DAY1_EOD"] = dict(mask=ep, gap=F["gap_pct"] >= 2.5)
        out["DEP_FLAG_D3_D8"] = _dep_hits(D, F, ep_gate)
        # 6 PRESENCE_T1
        flags = [F["dvz"] >= 2.0, F["tz"] >= 1.5, F["ls"] >= 0.5, dcr >= 0.85, F["volz"] >= 2.0, F["pp"], ra >= 1.5,
                 F["rs21"] >= 90.0, F["nr7"] | F["inside"], F["coil3"] <= 1.1]
        cnt = np.zeros((T, N), dtype=np.int16)
        for fl in flags:
            cnt += fl.astype(np.int16)
        out["PRESENCE_T1"] = dict(mask=cnt >= 5, count=cnt)
        # 7 PRE_RESULTS_PRESENCE
        bm = np.asarray(ext["bm_ahead"])
        out["PRE_RESULTS_PRESENCE"] = dict(mask=(bm > 0) & (F["dvz"] >= 2.0) & (dcr >= 0.7), m=bm)
        # 8 SHORT_MOMENTUM_BURST_2D
        flat5 = shift((rmax(h, 5, 5) - rmin(l, 5, 5)), 1) / F["c1"] * 100.0 / adr <= 1.5
        out["SHORT_MOMENTUM_BURST_2D"] = dict(mask=(ra >= 2.0) & (v >= 2.0 * F["vmed"]) & (dcr >= 0.8) & flat5)
        # 9 HEAVY_DELIVERY_UP_T1
        out["HEAVY_DELIVERY_UP_T1"] = dict(mask=(F["cls_acc"] | F["cls_hdu"]) & (ra >= 1.5))
        # 11 IPO windows
        dl = F["days_listed"]
        ipo_core = (c > F["avwap"]) & (dcr >= 0.7) & (v >= 2.0 * F["vmed_y"])
        out["IPO_WINDOW_D15_75"] = dict(mask=ipo_core & (dl >= 15) & (dl <= 75))
        out["IPO_WINDOW_D95_150"] = dict(mask=ipo_core & (dl >= 95) & (dl <= 150))
        # 12 THEME_LS_BREADTH_IGNITION
        out["THEME_LS_BREADTH_IGNITION"] = _theme_hits(D, F, groups or [])
    return out


def _dep_hits(D, F, ep_gate):
    """dEP-A (hold above day-1 VWAP, quiet volume, inside/NR4 day) and dEP-B (undercut-reclaim of VWAP1); entry E1 above the flag / signal-day high."""
    c, h, l, v, avg = D["c"], D["h"], D["l"], D["v"], D["avg"]
    T, N = c.shape
    ts, js, ebs, stops, var = [], [], [], [], []
    t1s, j1s = np.nonzero(ep_gate)
    seen = set()
    for t1, j in zip(t1s, j1s):
        vw1, L1, V1 = avg[t1, j], l[t1, j], v[t1, j]
        if not (np.isfinite(vw1) and np.isfinite(L1) and V1 > 0):
            continue
        for n in range(2, 6):
            t = t1 + n
            if t >= T:
                break
            cs = c[t1 + 1:t + 1, j]
            if not np.isfinite(cs).all() or (cs < L1).any():
                break                                           # close under the day-1 low: setup dead
            vols = v[t1 + 1:t + 1, j]
            if not np.isfinite(vols).all() or vols.mean() > 0.45 * V1:
                continue
            comp = bool(F["inside"][t, j] or F["nr4"][t, j])
            hold_above = bool((cs > vw1).all())
            reclaim = bool(l[t, j] < vw1 and c[t, j] > vw1 and (c[t1 + 1:t, j] > vw1).all())
            if reclaim:
                kind, eb = "B", float(tick_up(np.array(h[t, j])))
            elif hold_above and comp:
                kind, eb = "A", float(tick_up(np.array(np.nanmax(h[t1 + 1:t + 1, j]))))
            else:
                continue
            if (t, j) in seen:
                continue
            seen.add((t, j))
            ts.append(t)
            js.append(j)
            ebs.append(eb)
            stops.append(L1 * 0.998)
            var.append(kind)
    return dict(mask=None, tj=(np.array(ts, dtype=int), np.array(js, dtype=int)), eb=np.array(ebs), stop_floor=np.array(stops), kind=np.array(var))


def _theme_hits(D, F, groups):
    """Sub-industry ignition: >= 50% of the group's liquid members (>= 5) with LS >= 0.5 and DCR >= 0.7 -> the highest-RS63 liquid member."""
    liq, ls, dcr, rs63 = F["liq"], F["ls"], F["dcr"], F["rs63"]
    T, N = liq.shape
    ts, js, gn = [], [], []
    for name, mem in groups:
        mem = np.asarray(mem, dtype=int)
        if mem.size < 5:
            continue
        L = liq[:, mem] & np.isfinite(ls[:, mem]) & np.isfinite(dcr[:, mem])
        nL = L.sum(axis=1)
        flag = L & (ls[:, mem] >= 0.5) & (dcr[:, mem] >= 0.7)
        with np.errstate(all="ignore"):
            share = flag.sum(axis=1) / nL
        for t in np.nonzero((nL >= 5) & (share >= 0.5))[0]:
            r = np.where(L[t], rs63[t, mem], -np.inf)
            if not np.isfinite(r).any() or np.max(r) == -np.inf:
                continue
            ts.append(t)
            js.append(int(mem[int(np.argmax(r))]))
            gn.append(name)
    return dict(mask=None, tj=(np.array(ts, dtype=int), np.array(js, dtype=int)), group=np.array(gn, dtype=object))


# ====================================================================== cooldown and event assembly
def apply_cooldown(t_arr, j_arr, cooldown=COOLDOWN):
    """Keep an event only when the same stock's last KEPT event is >= cooldown sessions earlier (snipe_ledger._Fresh). Returns kept index array."""
    order = np.lexsort((t_arr, j_arr))
    last, keep = {}, []
    for i in order:
        j, t = int(j_arr[i]), int(t_arr[i])
        p = last.get(j)
        if p is None or t - p >= cooldown:
            last[j] = t
            keep.append(i)
    return np.array(sorted(keep), dtype=int)


# ====================================================================== custom exits (fixed-close family)
def _finite(x):
    return x is not None and np.isfinite(x)


def resolve_fixed_close(entry, stop, hi, lo, cl, op, K, tier, mode="E2"):
    """E2 only: stop (checked every bar up to K, filled at the stop) else exit at the close of day K. Fill/costs from snipe_ledger.
    None while undecided (fewer than K bars)."""
    if len(cl) < K or len(hi) < K or len(lo) < K or op is None or len(op) < 1:
        return None
    r = LEDGER.resolve_trade(entry, stop, hi[:K], lo[:K], cl[:K], rule="hold5", fill_mode="next_open", op=op[:K], liquidity_tier=tier)
    if r is not None:
        return r                                                # a stop (or void) inside K bars
    o1 = float(op[0])
    orig = entry - stop
    risk = max(o1 - stop, orig)
    px = float(cl[K - 1])
    if not np.isfinite(px):
        return dict(void="no exit close", day=K)
    return LEDGER._exit("fixed_close", K, px, o1, risk, liquidity_tier=tier)


def resolve_dcr_rule(entry, stop, hi, lo, cl, op, tier, thresh=0.4):
    """E2 + time3, except: when day-1's DCR < thresh the trade exits at day-2's close (stop first)."""
    if len(cl) < 2 or len(hi) < 1 or len(lo) < 1:
        return None
    rng = float(hi[0]) - float(lo[0])
    dcr1 = (float(cl[0]) - float(lo[0])) / rng if rng > 0 else np.nan
    if np.isfinite(dcr1) and dcr1 < thresh:
        return resolve_fixed_close(entry, stop, hi, lo, cl, op, 2, tier)
    return LEDGER.resolve_trade(entry, stop, hi, lo, cl, rule="time3", fill_mode="next_open", op=op, liquidity_tier=tier)


def tier_index(turn_med):
    cr = turn_med / 100.0
    return np.where(cr >= 50.0, 0, np.where(cr >= 10.0, 1, 2)).astype(np.int8)


def _code(r):
    """(status, netR): 1 filled+scored, 2 not filled, 3 other void, 4 pending."""
    if r is None:
        return 4, np.nan
    if "void" in r:
        return (2 if r["void"] == "not filled" else 3), np.nan
    return 1, float(r["netR"])


def score_stock_day(entry_ref, stop, hi, lo, cl, op, tier, adr_rs, sma5f, mode_key, exit_key):
    """One (entry, exit) outcome. entry_ref is the reference price handed to snipe_ledger (E1 buy-stop, E2 close, E3 limit)."""
    if exit_key == "FC1":
        return resolve_fixed_close(entry_ref, stop, hi, lo, cl, op, 1, tier)
    if exit_key == "FC2":
        return resolve_fixed_close(entry_ref, stop, hi, lo, cl, op, 2, tier)
    if exit_key == "DCRR":
        return resolve_dcr_rule(entry_ref, stop, hi, lo, cl, op, tier)
    return LEDGER.resolve_trade(entry_ref, stop, hi, lo, cl, rule=EXIT_RULE[exit_key], fill_mode=ENTRY_MODE[mode_key], op=op,
                                liquidity_tier=tier, sma5=sma5f if exit_key == "X4" else None, adr_rs=adr_rs)


def fill_risk(mode_key, ref, stop, op):
    """Risk per share the ledger divides by (entry actually paid - stop), mirroring snipe_ledger.resolve_trade's fill block."""
    o1 = float(op[0]) if (op is not None and len(op) > 0 and np.isfinite(op[0])) else None
    if mode_key == "E1":
        return max(ref, o1 if o1 is not None else ref) - stop
    if mode_key == "E2":
        return np.nan if o1 is None else max(o1 - stop, ref - stop)
    return min(ref, o1 if o1 is not None else ref) - stop


def resolve_pool(D, F, pool_mask, t_hi, progress=True):
    """Score every pool stock-day under every combo. Returns (R, RA, ST): R net R, RA the same P&L in ADR units (net R x risk / ADR price),
    both {combo: (T,N) float32}; ST {entry: (T,N) int8}."""
    c, h, l, o = D["c"], D["h"], D["l"], D["o"]
    T, N = c.shape
    stop, eb1, eb3, eb3b = generic_refs(D, F)
    tier_ix = tier_index(F["turn_med_y"])
    R = {cb: np.full((T, N), np.nan, dtype=np.float32) for cb in COMBOS}
    RA = {cb: np.full((T, N), np.nan, dtype=np.float32) for cb in COMBOS}
    ST = {e: np.zeros((T, N), dtype=np.int8) for e in ("E1", "E2", "E3", "E3b")}
    ref = {"E1": eb1, "E2": c, "E3": eb3, "E3b": eb3b}
    by_entry = {}
    for e, x in COMBOS:
        by_entry.setdefault(e, []).append(x)
    tt, jj = np.nonzero(pool_mask)
    n = len(tt)
    t0 = time.time()
    for i in range(n):
        t, j = int(tt[i]), int(jj[i])
        if t > t_hi:
            continue
        sl = slice(t + 1, t + 1 + HOLD)
        hi, lo, cl, op = h[sl, j], l[sl, j], c[sl, j], o[sl, j]
        if len(cl) < HOLD:
            continue
        if np.isfinite(hi[0]) and hi[0] == lo[0]:                # next day locked: unfillable
            for e in ST:
                ST[e][t, j] = 2
            continue
        if F["fwd_adj"][t, j]:
            for e in ST:
                ST[e][t, j] = 3
            continue
        tier = TIERS[tier_ix[t, j]]
        adr_rs = float(c[t, j] * F["adr"][t, j] / 100.0)
        sm5 = F["sma5"][sl, j]
        s = float(stop[t, j])
        for e, xs in by_entry.items():
            er = float(ref[e][t, j])
            st = None
            for x in xs:
                if st in (2, 3, 4):
                    continue
                code, val = _code(score_stock_day(er, s, hi, lo, cl, op, tier, adr_rs, sm5, e, x))
                if st is None:
                    st = code
                    ST[e][t, j] = code
                if code == 1:
                    R[(e, x)][t, j] = val
                    RA[(e, x)][t, j] = val * fill_risk(e, er, s, op) / adr_rs
        if progress and (i + 1) % 25000 == 0:
            print(f"  pool {i + 1}/{n}  {time.time() - t0:.0f}s", flush=True)
    return R, RA, ST


# ====================================================================== statistics
def cluster_boot(x, g, B=BOOT, seed=SEED):
    """(mean, lo, hi, p_two_sided) of x with sessions (g = integer date ids) resampled with replacement."""
    x = np.asarray(x, dtype=float)
    g = np.asarray(g)
    if x.size == 0:
        return None
    u, gi = np.unique(g, return_inverse=True)
    nd = len(u)
    S = np.bincount(gi, weights=x, minlength=nd)
    C = np.bincount(gi, minlength=nd).astype(float)
    mean = float(x.mean())
    if nd < 3:
        return mean, None, None, None
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, nd, size=(B, nd))
    m = S[pick].sum(axis=1) / C[pick].sum(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    le, ge = int((m <= 0).sum()), int((m >= 0).sum())
    p = min(1.0, 2.0 * (min(le, ge) + 1) / (B + 1))
    return mean, float(lo), float(hi), float(p)


def bh_qvalues(p):
    """Benjamini-Hochberg adjusted q-values (monotone) for a list of p (None -> 1.0)."""
    p = np.array([1.0 if x is None else x for x in p], dtype=float)
    m = len(p)
    order = np.argsort(p)
    q = np.empty(m)
    run = 1.0
    for rank, i in enumerate(order[::-1]):
        k = m - rank
        run = min(run, p[i] * m / k)
        q[i] = run
    return q.tolist()


def control_means(Rarr, ctrl_mask, tier_ix, own_hits, win_lo, t_hi):
    """Per (session, tier) sum / count of Rarr over ctrl_mask stock-days, MINUS the family's own raw hits. -> (S, C, S_all, C_all) arrays."""
    T, N = Rarr.shape
    valid = ctrl_mask & np.isfinite(Rarr)
    valid[:win_lo] = False
    valid[t_hi + 1:] = False
    if own_hits is not None:
        valid = valid & ~own_hits
    tt, jj = np.nonzero(valid)
    S = np.zeros((T, 3))
    C = np.zeros((T, 3))
    np.add.at(S, (tt, tier_ix[tt, jj]), Rarr[tt, jj].astype(float))
    np.add.at(C, (tt, tier_ix[tt, jj]), 1.0)
    return S, C


def paired_control(ev_t, ev_tier, S, C, min_c=20):
    """Matched control mean per event: same session and tier, else same session (all tiers); NaN when < min_c names."""
    out = np.full(len(ev_t), np.nan)
    cs, cc = S[ev_t, ev_tier], C[ev_t, ev_tier]
    ok = cc >= min_c
    out[ok] = cs[ok] / cc[ok]
    if (~ok).any():
        ss, cn = S.sum(axis=1)[ev_t], C.sum(axis=1)[ev_t]
        ok2 = (~ok) & (cn >= min_c)
        out[ok2] = ss[ok2] / cn[ok2]
    return out


def verdict_for(n, sessions, lift_lo, lift_hi, half_lifts, adr_lift_lo=None):
    """PROMISING = R-lift CI95 above 0, both halves' lift above 0, AND the ADR-unit lift CI95 above 0 (denominator check).
    UNSTABLE = R-lift CI above 0 but a half or the ADR-unit check fails. Negative CI = NO EDGE SEEN (negative lift)."""
    if n < MIN_N or sessions < MIN_SESSIONS or lift_lo is None:
        return "UNDERPOWERED"
    if lift_lo > 0:
        hl = [x for x in half_lifts if x is not None]
        halves_ok = len(hl) == 2 and all(x > 0 for x in hl)
        adr_ok = adr_lift_lo is not None and adr_lift_lo > 0
        if halves_ok and adr_ok:
            return "PROMISING"
        return "UNSTABLE"
    if lift_hi < 0:
        return "NO EDGE SEEN (negative lift)"
    return "NO EDGE SEEN"


def _f(x, nd=4):
    if x is None:
        return None
    try:
        if not np.isfinite(x):
            return None
    except TypeError:
        return None
    return round(float(x), nd)


def cell_stats(ev, Rarr, ctrl, date_id, tier_ix, regime, half, seed, RAarr=None, ctrlA=None):
    """ev: dict(t, j) of resolved events. ctrl: (S, C). RAarr / ctrlA: the same trades in ADR units (denominator check).
    Returns the stat block for one (family, entry, exit) cell."""
    t, j = ev["t"], ev["j"]
    r = Rarr[t, j].astype(float)
    ok = np.isfinite(r)
    t, j, r = t[ok], j[ok], r[ok]
    out = dict(n=int(ok.sum()), sessions=int(len(np.unique(t))))
    if out["n"] == 0:
        return out
    cm = paired_control(t, tier_ix[t, j], *ctrl)
    gid = date_id[t]
    out.update(mean=_f(r.mean()), median=_f(np.median(r)), p_win=_f((r > 0).mean()), p_ge1r=_f((r >= 1.0).mean()))
    b = cluster_boot(r, gid, seed=seed)
    out["mean_ci95"] = [_f(b[1]), _f(b[2])] if b and b[1] is not None else None
    have = np.isfinite(cm)
    out["n_paired"] = int(have.sum())
    if have.sum() >= 3:
        d = r[have] - cm[have]
        bl = cluster_boot(d, gid[have], seed=seed + 1)
        out.update(control_mean=_f(cm[have].mean()), lift=_f(bl[0]), lift_ci95=[_f(bl[1]), _f(bl[2])] if bl[1] is not None else None, p=_f(bl[3], 5))
        hl = []
        for hv in (0, 1):
            m = have & (half[t] == hv)
            hl.append(_f((r[m] - cm[m]).mean()) if m.sum() >= 5 else None)
        out["lift_by_half"] = hl
        if RAarr is not None and ctrlA is not None:
            ra = RAarr[t, j].astype(float)
            cma = paired_control(t, tier_ix[t, j], *ctrlA)
            ha = np.isfinite(cma) & np.isfinite(ra)
            if ha.sum() >= 3:
                ba = cluster_boot(ra[ha] - cma[ha], gid[ha], seed=seed + 2)
                out.update(mean_adr_units=_f(ra[ha].mean()), lift_adr_units=_f(ba[0]),
                           lift_adr_units_ci95=[_f(ba[1]), _f(ba[2])] if ba[1] is not None else None)
        reg = {}
        for st in STATES:
            m = (regime[t] == st)
            mm = m & have
            reg[st] = dict(n=int(m.sum()), mean=_f(r[m].mean()) if m.sum() else None, lift=_f((r[mm] - cm[mm]).mean()) if mm.sum() >= 5 else None)
        out["by_regime"] = reg
    out["mean_by_half"] = [_f(r[half[t] == hv].mean()) if (half[t] == hv).sum() else None for hv in (0, 1)]
    out["n_by_half"] = [int((half[t] == hv).sum()) for hv in (0, 1)]
    return out


# ====================================================================== loading
def load_bars(upto, n_sessions, progress=True):
    import bhav_store as BS
    ss = BS.sessions(upto=upto)[-n_sessions:]
    dates = [d for d, _ in ss]
    per = []
    symset = set()
    t0 = time.time()
    for i, (d, p) in enumerate(ss):
        best = {}
        for r in BS.rows(p):
            k = SER_RANK.get(r["ser"])
            if k is None or r["c"] is None or r["h"] is None or r["l"] is None:
                continue
            b = best.get(r["sym"])
            if b is None or k < SER_RANK[b["ser"]]:
                best[r["sym"]] = r
        per.append(best)
        symset.update(s for s, r in best.items() if r["ser"] == "EQ")
        if progress and (i + 1) % 100 == 0:
            print(f"  bhav {i + 1}/{len(ss)}  {time.time() - t0:.0f}s", flush=True)
    syms = sorted(symset)
    sx = {s: k for k, s in enumerate(syms)}
    T, N = len(dates), len(syms)
    D = {k: np.full((T, N), np.nan) for k in ("o", "h", "l", "c", "prev", "v", "turn", "avg", "trades", "dq")}
    ser = np.zeros((T, N), dtype=np.int8)
    for t, best in enumerate(per):
        for s, r in best.items():
            j = sx.get(s)
            if j is None:
                continue
            for k, key in (("o", "o"), ("h", "h"), ("l", "l"), ("c", "c"), ("prev", "prev"), ("v", "v"), ("turn", "turn"), ("avg", "avg"),
                           ("trades", "trades"), ("dq", "dq")):
                x = r.get(key)
                if x is not None:
                    D[k][t, j] = x
            ser[t, j] = 1 if r["ser"] == "EQ" else 2
    D.update(dates=dates, syms=np.array(syms, dtype=object), ser=ser)
    return D


def load_regime(upto, dates, syms):
    """Canonical regime per bar date + chop state + index-below-SMA200 + the ETF/range flag per symbol."""
    import regime as RGM
    frames = RGM.load_frames(upto=upto, sessions=800, refresh=False)
    p = RGM.panel(frames, upto=upto, etf=RGM.etf_symbols(), max_rows=None)
    rows = {r["date"]: r["state"] for r in RGM.series_from_panel(p)}
    core = RGM._core(p)
    idx = np.where(np.isnan(core["idx"]), 0.0, core["idx"])
    lvl = np.cumprod(1.0 + idx)
    n = len(p.dates)
    below = np.zeros(n, dtype=bool)
    for t in range(199, n):
        below[t] = lvl[t] < lvl[t - 199:t + 1].mean()
    chop = {}
    for t in range(n):
        er = RGM.market_er15(core["idx"], lvl, t)
        chop[p.dates[t]] = RGM.chop_state(er) or "MIXED"
    pd_ix = {d: i for i, d in enumerate(p.dates)}
    reg = np.array([rows.get(d, "UNKNOWN") for d in dates], dtype=object)
    chp = np.array([chop.get(d, "MIXED") for d in dates], dtype=object)
    bl = np.array([bool(below[pd_ix[d]]) if d in pd_ix else False for d in dates])
    nt = {str(s): bool(x) for s, x in zip(p.syms, p.notetf)}
    notetf = np.array([nt.get(str(s), False) for s in syms], dtype=bool)
    return reg, chp, bl, notetf


def _session_lookup(dates, cal_future):
    cal = list(dates) + list(cal_future)
    return cal, {d: i for i, d in enumerate(cal)}


def future_sessions(last, k=6):
    import stamps
    out = []
    d = dt.date.fromisoformat(last)
    while len(out) < k:
        d += dt.timedelta(days=1)
        try:
            ok = stamps.is_trading_day(d)
        except RuntimeError:
            ok = d.weekday() < 5
        if ok:
            out.append(d.isoformat())
    return out


def load_calendars(dates, syms):
    """results reaction days (feed), board-meeting 'results in 1-3 sessions' (PIT) and their coverage facts."""
    T, N = len(dates), len(syms)
    sx = {str(s): k for k, s in enumerate(syms)}
    cal, cix = _session_lookup(dates, future_sessions(dates[-1]))
    react = np.zeros((T, N), dtype=bool)
    feed_months = {}
    n_feed = 0
    with open(FEEDS / "ep_earnings_merged.jsonl", encoding="utf-8") as fh:
        for line in fh:
            try:
                d = json.loads(line)
            except ValueError:
                continue
            fd, tm, s = d.get("filing_day"), d.get("timing"), d.get("symbol")
            if not fd or fd < dates[0] or fd > dates[-1] or not s or d.get("isUpcoming") or d.get("quarter_label") is None:
                continue
            feed_months[fd[:7]] = feed_months.get(fd[:7], 0) + 1
            j = sx.get(str(s))
            if j is None:
                continue
            if tm in ("During", "Pre") and fd in cix and cix[fd] < T:
                t = cix[fd]
            elif tm in ("After", "Holiday"):
                t = bisect.bisect_right(dates, fd)               # first session strictly after the filing day
            else:
                continue
            if t < T:
                react[t, j] = True
                n_feed += 1
    # board-meeting intimations: latest per symbol with ts before the next session's open; meeting within the next 1..3 sessions
    rows_by_sym = {}
    ts_min = None
    with open(FEEDS / "announcements.jsonl", encoding="utf-8") as fh:
        for line in fh:
            if '"BOARD_MEETING"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("kind") != "BOARD_MEETING" or not d.get("is_results") or not d.get("meeting_date") or not d.get("ts"):
                continue
            rows_by_sym.setdefault(d["symbol"], []).append((d["ts"], d["meeting_date"]))
            ts_min = d["ts"][:10] if ts_min is None or d["ts"][:10] < ts_min else ts_min
    bm = np.zeros((T, N), dtype=np.int8)
    cutoffs = [f"{cal[t + 1]}T09:15:00" for t in range(T)]
    for s, lst in rows_by_sym.items():
        j = sx.get(str(s))
        if j is None:
            continue
        lst.sort()
        tss = [x[0] for x in lst]
        for t in range(T):
            if dates[t] < BM_COVER_FROM:
                continue
            k = bisect.bisect_left(tss, cutoffs[t]) - 1           # latest intimation strictly before the cutoff
            if k < 0:
                continue
            md = lst[k][1]
            m = cix.get(md)
            if m is not None and 1 <= m - t <= 3:
                bm[t, j] = m - t
    return react, bm, dict(feed_rows_by_month=feed_months, feed_reaction_days=int(n_feed), bm_first_intimation=ts_min,
                           bm_symbols=len(rows_by_sym), bm_cover_from=BM_COVER_FROM)


def load_ipo(dates, syms):
    """listing date ordinal + first-bar index per symbol from the NSE IPO list (SME lists are not EQ and drop out)."""
    sx = {str(s): k for k, s in enumerate(syms)}
    N = len(syms)
    lord = np.full(N, np.nan)
    lidx = np.full(N, -1, dtype=int)
    rows = n_hit = 0
    with open(IPO_CSV, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            rows += 1
            s, lo = (r.get("Symbol") or "").strip(), (r.get("Listed On") or "").strip()
            try:
                ld = dt.datetime.strptime(lo, "%d-%m-%Y").date()
            except ValueError:
                continue
            j = sx.get(s)
            if j is None:
                continue
            k = bisect.bisect_left(dates, ld.isoformat())
            if k >= len(dates):
                continue
            lord[j] = ld.toordinal()
            lidx[j] = k
            n_hit += 1
    return lord, lidx, dict(ipo_csv_rows=rows, ipo_in_eq_panel=n_hit)


def load_groups(syms):
    """Static sub-industry membership (theme_tells.groups, lens 'sub'); today's taxonomy, so membership is not point-in-time."""
    try:
        import cluster_radar as CR
        import regime as RGM
        import theme_tells as TT
        gs, _warn = TT.groups(CR.load_taxonomy(), CR.load_themes(), [str(s) for s in syms], set(RGM.etf_symbols() or ()))
    except Exception as e:  # noqa: BLE001  context only: a missing taxonomy must not stop the study
        return [], f"unavailable: {type(e).__name__}"
    sx = {str(s): k for k, s in enumerate(syms)}
    out = []
    for gid, g in gs.items():
        if g["lens"] != "sub":
            continue
        mem = [sx[m] for m in g["members"] if m in sx]
        if len(mem) >= 5:
            out.append((g["name"], mem))
    return out, "ok"


# ====================================================================== family table
DOCS = {
    "WASHOUT_RSI2": "Quant.txt 1A (Connors / Alvarez RSI2, Bandy 0.75 ADR limit)",
    "CAPITULATION_BEAR": "Quant.txt 1A.2 (Connors bear variant)",
    "UR_RECLAIM_21_50": "critique s12/s14, ytd backtest Model 3",
    "DEP_FLAG_D3_D8": "EP playbook s3, blueprint Part III",
    "EP_DAY1_EOD": "EP playbook s2 Method 2",
    "PRESENCE_T1": "PES s9.1 (>= 5 of 10 exception flags)",
    "PRE_RESULTS_PRESENCE": "owner thesis (D11 inverted)",
    "SHORT_MOMENTUM_BURST_2D": "owner: short momentum bursts",
    "HEAVY_DELIVERY_UP_T1": "footprint HEAVY_DELIVERY_UP / ACCUMULATION (HILINFRA shape)",
    "UR_RECLAIM_21_50|CHOP": "Kaufman ER switch, Quant.txt s3 (family 3 when market ER15 < 0.22)",
    "BREAKOUT20_CONTROL|TREND": "Kaufman ER switch (20-day-high breakout when market ER15 >= 0.35)",
    "IPO_WINDOW_D15_75": "critique s12, archetypes IPO clean d15-75",
    "IPO_WINDOW_D95_150": "critique s12, archetypes IPO clean d95-150",
    "THEME_LS_BREADTH_IGNITION": "QUANT spec 5.1",
}
# family -> list of (entry, exit); the exit key must exist in the pool combos
FAM_CELLS = {
    "WASHOUT_RSI2": [("E3", "X1"), ("E3", "X4"), ("E3", "X6"), ("E2", "X1"), ("E2", "X4"), ("E2", "X6")],
    "CAPITULATION_BEAR": [("E3b", "X1"), ("E3b", "X4")],
    "UR_RECLAIM_21_50": [("E1", "X3"), ("E1", "X1"), ("E1", "X6"), ("E2", "X3"), ("E2", "X1"), ("E2", "X6")],
    "DEP_FLAG_D3_D8": [("E1", "X3"), ("E1", "X6"), ("E1", "X1")],
    "EP_DAY1_EOD": [("E1", "X1"), ("E1", "X2"), ("E1", "X6"), ("E2", "X1"), ("E2", "X2"), ("E2", "X6")],
    "PRESENCE_T1": [("E1", "X1"), ("E1", "X2"), ("E1", "X6"), ("E2", "X1"), ("E2", "X2"), ("E2", "X6")],
    "PRE_RESULTS_PRESENCE": [("E2", "X2"), ("E2", "FCm")],
    "SHORT_MOMENTUM_BURST_2D": [("E2", "X1"), ("E2", "DCRR")],
    "HEAVY_DELIVERY_UP_T1": [("E1", "X1"), ("E1", "X6"), ("E2", "X1"), ("E2", "X6")],
    "UR_RECLAIM_21_50|CHOP": [("E1", "X1"), ("E1", "X3"), ("E2", "X1"), ("E2", "X3")],
    "BREAKOUT20_CONTROL|TREND": [("E1", "X1"), ("E1", "X3"), ("E2", "X1"), ("E2", "X3")],
    "IPO_WINDOW_D15_75": [("E1", "X3"), ("E1", "X6")],
    "IPO_WINDOW_D95_150": [("E1", "X3"), ("E1", "X6")],
    "THEME_LS_BREADTH_IGNITION": [("E2", "X1"), ("E2", "X2")],
}
DESCRIPTIVE_ONLY = {"UR_RECLAIM_21_50|TREND", "BREAKOUT20_CONTROL|CHOP"}   # counter-regime cells: reported, not in the BH family
DESC_CELLS = [("E1", "X1"), ("E1", "X3"), ("E2", "X1"), ("E2", "X3")]


def fcm_array(R, bm):
    """Pre-results exit: close of day max(1, m-1) (day 1 = entry day), composed per stock-day from the K=1 / K=2 pools."""
    a = np.where(bm == 3, R[("E2", "FC2")], R[("E2", "FC1")])
    return np.where(bm > 0, a, np.nan).astype(np.float32)


# ====================================================================== run
def _pool_cached(path, key, build):
    """Optional on-disk cache of the (slow) pool resolve so a crash later in the run does not cost it again. Scratch only."""
    if path:
        pth = Path(path)
        if pth.exists():
            z = np.load(pth, allow_pickle=True)
            if json.loads(str(z["__key__"])) == list(key):
                R = {tuple(k.split("|")[1:]): z[k] for k in z.files if k.startswith("R|")}
                RA = {tuple(k.split("|")[1:]): z[k] for k in z.files if k.startswith("RA|")}
                ST = {k.split("|")[1]: z[k] for k in z.files if k.startswith("ST|")}
                return R, RA, ST
    R, RA, ST = build()
    if path:
        blob = {"__key__": np.array(json.dumps(list(key)))}
        blob.update({"R|%s|%s" % k: v for k, v in R.items()})
        blob.update({"RA|%s|%s" % k: v for k, v in RA.items()})
        blob.update({"ST|%s" % k: v for k, v in ST.items()})
        np.savez(pth, **blob)
    return R, RA, ST


def run(upto=UPTO, window=WINDOW, out_path=RESULTS_PATH, progress=True, pool_cache=None):
    t_start = time.time()
    timings = {}

    def lap(name, t0):
        timings[name] = round(time.time() - t0, 1)
        if progress:
            print(f"[{name}] {timings[name]}s", flush=True)

    t0 = time.time()
    D = load_bars(upto, window + WARMUP, progress)
    dates = D["dates"]
    T, N = len(dates), len(D["syms"])
    lap("load_bars", t0)
    t0 = time.time()
    regime, chop, below200, notetf = load_regime(upto, dates, D["syms"])
    D["notetf"] = notetf
    react, bm, cal_meta = load_calendars(dates, D["syms"])
    lord, lidx, ipo_meta = load_ipo(dates, D["syms"])
    groups, group_status = load_groups(D["syms"])
    lap("regime_calendars", t0)
    ext = dict(regime=regime, chop=chop, idx_below200=below200, react=react, bm_ahead=bm, listing_ord=lord, listing_idx=lidx,
               date_ord=[dt.date.fromisoformat(d).toordinal() for d in dates])
    t0 = time.time()
    F = compute_features(D, ext)
    lap("features", t0)
    validation = validate_against_repo(D, F, dates)         # needs the raw participation arrays, so it runs before they are freed
    for k in ("dq", "trades", "turn", "prev"):
        D.pop(k, None)
    import gc
    gc.collect()
    w0 = T - window
    t_hi = T - 1 - HOLD
    date_id = np.arange(T)
    half = np.where(np.arange(T) < w0 + window // 2, 0, 1).astype(np.int8)
    win_rows = np.arange(T) >= w0
    reg_share = {s: int(((regime == s) & win_rows).sum()) for s in STATES}
    reg_share["UNKNOWN"] = int(((regime == "UNKNOWN") & win_rows).sum())
    chop_share = {s: int(((chop == s) & win_rows).sum()) for s in ("CHOP", "MIXED", "TRENDING")}

    # ---- eligibility / pool
    stop, eb1, eb3, eb3b = generic_refs(D, F)
    young = np.isfinite(F["days_listed"]) & (F["days_listed"] >= 15) & (F["days_listed"] <= 150)
    young_liq = young & F["eq"] & (F["turn_med_y"] >= TURN_MIN_LAKH) & (D["c"] >= MIN_CLOSE) & ~F["adj_recent"] & np.broadcast_to(notetf[None, :], (T, N))
    sig_ok = np.isfinite(F["adr"]) & np.isfinite(stop) & (stop > 0) & ~F["locked"] & win_rows[:, None]
    liq_ok = sig_ok & F["liq"]
    ipo_ok = sig_ok & young_liq
    pool_mask = (liq_ok | ipo_ok)
    pool_mask_res = pool_mask.copy()
    pool_mask_res[t_hi + 1:] = False
    universe = dict(liquid_stock_days_window=int(liq_ok.sum()), liquid_names_median_per_session=int(np.median(liq_ok[win_rows].sum(axis=1))),
                    liquid_names_last_session=int(liq_ok[-1].sum()), pool_stock_days_resolved=int(pool_mask_res.sum()),
                    young_ipo_stock_days=int(ipo_ok.sum()), symbols_in_panel=int(N))
    tier_ix = tier_index(F["turn_med_y"])
    if progress:
        print(f"pool stock-days to resolve: {int(pool_mask_res.sum())} x {len(COMBOS)} combos", flush=True)
    t0 = time.time()
    R, RA, ST = _pool_cached(pool_cache, (T, N, dates[0], dates[-1], int(pool_mask_res.sum())),
                             lambda: resolve_pool(D, F, pool_mask_res, t_hi, progress))
    R[("E2", "FCm")] = fcm_array(R, bm)
    RA[("E2", "FCm")] = fcm_array(RA, bm)
    lap("pool_resolve", t0)

    # ---- raw hits -> events
    t0 = time.time()
    hits = family_hits(D, F, ext, groups)

    def hit_arrays(name):
        h = hits[name]
        if h["mask"] is not None:
            tt, jj = np.nonzero(h["mask"] & win_rows[:, None])
            return tt, jj, None
        return h["tj"][0], h["tj"][1], h

    def own_mask(name):
        h = hits[name]
        if h["mask"] is not None:
            return h["mask"] & win_rows[:, None]
        m = np.zeros((T, N), dtype=bool)
        tt, jj = h["tj"]
        keep = tt >= w0
        m[tt[keep], jj[keep]] = True
        return m

    fams_out = {}
    for base in ("WASHOUT_RSI2", "CAPITULATION_BEAR", "UR_RECLAIM_21_50", "DEP_FLAG_D3_D8", "EP_DAY1_EOD", "PRESENCE_T1", "PRE_RESULTS_PRESENCE",
                 "SHORT_MOMENTUM_BURST_2D", "HEAVY_DELIVERY_UP_T1", "IPO_WINDOW_D15_75", "IPO_WINDOW_D95_150", "THEME_LS_BREADTH_IGNITION",
                 "BREAKOUT20_CONTROL"):
        tt, jj, aux = hit_arrays(base)
        is_ipo = base.startswith("IPO_")
        uni = ipo_ok if is_ipo else liq_ok
        if base == "PRE_RESULTS_PRESENCE":
            uni = uni & (np.arange(T) >= bisect.bisect_left(dates, BM_COVER_FROM))[:, None]
        idxs = np.nonzero(uni[tt, jj] & (tt >= w0))[0]
        tt, jj = tt[idxs], jj[idxs]
        extra = {k: aux[k][idxs] for k in ("eb", "stop_floor", "kind", "group") if aux is not None and k in aux}
        k_ = apply_cooldown(tt, jj)
        tt, jj = tt[k_], jj[k_]
        extra = {k: v[k_] for k, v in extra.items()}
        # sort chronologically
        o = np.lexsort((jj, tt))
        tt, jj = tt[o], jj[o]
        extra = {k: v[o] for k, v in extra.items()}
        fams_out[base] = dict(t=tt, j=jj, extra=extra, hits=own_mask(base), uni=uni, gap=None)
        if base == "EP_DAY1_EOD":
            fams_out[base]["gap"] = hits[base]["gap"][tt, jj]
        if base == "PRESENCE_T1":
            fams_out[base]["count"] = hits[base]["count"][tt, jj]
        if base == "PRE_RESULTS_PRESENCE":
            fams_out[base]["m"] = bm[tt, jj]
    lap("signals", t0)

    # ---- cell evaluation
    t0 = time.time()
    results = {}
    ctrl_cache = {}

    def get_ctrl(key, Rarr, ctrl_mask, own):
        ck = (key, id(Rarr))
        if ck not in ctrl_cache:
            ctrl_cache[ck] = control_means(Rarr, ctrl_mask, tier_ix, own, w0, t_hi)
        return ctrl_cache[ck]

    seed_i = [0]

    def eval_family(name, ev_t, ev_j, cells, ctrl_mask, own, extra=None, subset_tag=None):
        res_t = ev_t <= t_hi
        out = dict(raw_hits=int(own.sum()) if own is not None else None, events_after_cooldown=int(len(ev_t)),
                   events_resolved_window=int(res_t.sum()), censored_last_sessions=int((~res_t).sum()),
                   n_sessions_with_events=int(len(np.unique(ev_t))), cells={})
        for e, x in cells:
            Rarr = R[(e, x)]
            fill = ST[e]
            tt, jj = ev_t[res_t], ev_j[res_t]
            stt = fill[tt, jj]
            n_f, n_nf = int((stt == 1).sum()), int((stt == 2).sum())
            seed_i[0] += 1
            if extra and extra.get("eb") is not None and e == "E1" and x in ("X1", "X3", "X6"):
                evr = _custom_resolve(D, F, ev_t[res_t], ev_j[res_t], extra, res_t, x)
                Rcell = np.full((T, N), np.nan, dtype=np.float32)
                Rcell[tt, jj] = evr["R"]
                RAcell = np.full((T, N), np.nan, dtype=np.float32)
                RAcell[tt, jj] = evr["RA"]
                stt = evr["st"]
                n_f, n_nf = int((stt == 1).sum()), int((stt == 2).sum())
                Rarr_use, RAarr_use = Rcell, RAcell
                Rpool = R[(e, x)]
            else:
                Rarr_use, RAarr_use = Rarr, RA[(e, x)]
                Rpool = Rarr
            ck_ = (name.split("|")[0] if subset_tag is None else name, e, x, subset_tag)
            ctrl = get_ctrl(ck_, Rpool, ctrl_mask, own)
            ctrlA = get_ctrl(ck_ + ("adr",), RA[(e, x)], ctrl_mask, own)
            ev = dict(t=tt, j=jj)
            st = cell_stats(ev, Rarr_use, ctrl, date_id, tier_ix, regime, half, seed=SEED + 97 * seed_i[0], RAarr=RAarr_use, ctrlA=ctrlA)
            st.update(fill_rate=_f(n_f / (n_f + n_nf)) if (n_f + n_nf) else None, n_filled=n_f, n_not_filled=n_nf)
            lift = st.get("lift_ci95")
            la = st.get("lift_adr_units_ci95")
            st["verdict"] = verdict_for(st["n"], st["sessions"], lift[0] if lift else None, lift[1] if lift else None, st.get("lift_by_half", [None, None]),
                                        la[0] if la else None)
            out["cells"][f"{e}|{x}"] = st
        return out

    base_ctrl = liq_ok
    for base, fo in fams_out.items():
        if base == "BREAKOUT20_CONTROL":
            continue
        cells = FAM_CELLS[base]
        ctrl_mask = ipo_ok if base.startswith("IPO_") else base_ctrl
        if base == "PRE_RESULTS_PRESENCE":
            ctrl_mask = base_ctrl
        fo_res = eval_family(base, fo["t"], fo["j"], cells, ctrl_mask, fo["hits"], extra=fo["extra"] if fo["extra"] else None)
        fo_res["doc"] = DOCS[base]
        results[base] = fo_res
    # same-window control (results in 1-3 sessions without the presence signal) for family 7
    fo = fams_out["PRE_RESULTS_PRESENCE"]
    results["PRE_RESULTS_PRESENCE"]["vs_same_window_control"] = eval_family(
        "PRE_RESULTS_PRESENCE#win", fo["t"], fo["j"], FAM_CELLS["PRE_RESULTS_PRESENCE"], base_ctrl & (bm > 0), fo["hits"], subset_tag="win")["cells"]
    # splits on the best cell (computed after best is known)
    # ---- ER chop switch: family 3 by chop state, breakout control by chop state
    switch = {}
    for base, tag, want in (("UR_RECLAIM_21_50", "CHOP", "CHOP"), ("UR_RECLAIM_21_50", "TREND", "TRENDING"),
                            ("BREAKOUT20_CONTROL", "TREND", "TRENDING"), ("BREAKOUT20_CONTROL", "CHOP", "CHOP")):
        fo = fams_out[base]
        sel = np.array([chop[t] == want for t in fo["t"]], dtype=bool)
        nm = f"{base}|{tag}"
        own = fo["hits"] & (np.asarray(chop)[:, None] == want)
        cells = FAM_CELLS.get(nm) or DESC_CELLS
        r_ = eval_family(nm, fo["t"][sel], fo["j"][sel], cells, base_ctrl & (np.asarray(chop)[:, None] == want), own, subset_tag=f"chop-{base}-{want}")
        r_["doc"] = DOCS.get(nm, "Kaufman ER switch counter-regime cell (descriptive, not in the BH family)")
        results[nm] = r_
    lap("cells", t0)

    # ---- BH over declared cells
    declared = []
    for fam, fr in results.items():
        if fam in DESCRIPTIVE_ONLY:
            continue
        for ck, st in fr["cells"].items():
            declared.append((fam, ck, st.get("p") if st.get("verdict") != "UNDERPOWERED" else None))
    qs = bh_qvalues([p for _, _, p in declared])
    for (fam, ck, _), q in zip(declared, qs):
        results[fam]["cells"][ck]["q_bh"] = _f(q, 4)
    surv = [(fam, ck) for (fam, ck, _), q in zip(declared, qs) if q <= 0.10]
    n_testable = sum(1 for (fam, ck, p) in declared if p is not None)
    bh = dict(cells_declared=len(declared), cells_testable=n_testable, cells_underpowered=len(declared) - n_testable, fdr=0.10,
              survivors=[f"{a} {b}" for a, b in surv], n_survivors=len(surv), families_with_survivor=sorted({a for a, _ in surv}),
              note="BH over all declared (family, entry, exit) cells; underpowered cells enter with p=1 (conservative); p = date-clustered bootstrap, two-sided")

    # ---- best cell per family, splits
    for fam, fr in results.items():
        best, best_lift = None, -1e9
        for ck, st in fr["cells"].items():
            if st.get("verdict") == "UNDERPOWERED" or st.get("lift") is None:
                continue
            if st["lift"] > best_lift:
                best, best_lift = ck, st["lift"]
        fr["best_cell"] = best
        fr["family_verdict"] = fr["cells"][best]["verdict"] if best else "UNDERPOWERED"
        fr["cells_ci_positive"] = sum(1 for st in fr["cells"].values() if st.get("lift_ci95") and st["lift_ci95"][0] is not None and st["lift_ci95"][0] > 0)
        fr["cells_total"] = len(fr["cells"])
    splits = compute_splits(results, fams_out, R, D, F, regime, half, date_id, tier_ix, w0, t_hi, base_ctrl, bm)
    for fam, sp in splits.items():
        results[fam]["splits"] = sp

    last10 = descriptive_last_sessions(D, F, fams_out, dates, T, bm)
    timings["total"] = round(time.time() - t_start, 1)
    out = dict(
        meta=dict(study="candidate_setups", asof=upto, status="EXPLORATORY - UNPROVEN BY CONSTRUCTION; nothing here is a registry input", script="tools/testlab/study_candidates.py",
                  window_sessions=window, signal_sessions=[dates[w0], dates[-1]], resolved_signal_sessions=[dates[w0], dates[t_hi]],
                  warmup_sessions=WARMUP, hold_bars=HOLD, bootstrap=dict(resamples=BOOT, seed=SEED, unit="session date"), costs="snipe_ledger.tier_costs",
                  stop_rule="min(5-session low x 0.998, signal close x (1 - 1.5 ADR%)); DEP adds max(., 0.998 x day-1 low)",
                  entries=dict(E1="buy-stop above signal-day high (round(max(h*1.001,h+0.05),2)), fills only if next high >= it",
                               E2="next open", E3=f"limit at close x (1 - {E3_ADR} ADR%)", E3b=f"limit at close x (1 - {E3B_PCT})"),
                  exits=dict(X1="time3", X2="hold5", X3="thirds", X4="close > SMA5 else day 5", X6="triple barrier 1.8 ADR / stop / day 5",
                             FCm="close of day max(1, m-1), m = sessions to the results meeting (day 1 = entry day)",
                             DCRR="X1, but exit at day-2 close when day-1 DCR < 0.4"),
                  universe_rule=f"EQ series on the signal day and on every one of the prior 20 prints (no BE/BZ), 20-session median turnover >= Rs {TURN_MIN_LAKH / 100:.0f} Cr, close >= Rs {MIN_CLOSE:.0f}, not an ETF, no corporate-action adjustment in the prior {ADJ_GUARD} sessions, signal day not circuit-locked (zero range or a 5/10/20 % close on the high/low)"),
        regime_share=dict(sessions=window, states=reg_share, market_er15_chop_state=chop_share),
        universe=universe,
        data_coverage=dict(**cal_meta, **ipo_meta, theme_groups=len(groups), theme_status=group_status,
                           bhav_sessions_loaded=T, first_session=dates[0], last_session=dates[-1]),
        validation=validation,
        multiple_testing=bh,
        families=results,
        last_sessions=last10,
        timings_sec=timings,
        intraday=intraday_block(),
    )
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = Path(out_path)
    out_path.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=_json_default) + "\n", encoding="utf-8")
    return out


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(type(o))


def _custom_resolve(D, F, ev_t, ev_j, extra, res_t, x):
    """DEP: E1 above the flag / signal high, stop = max(generic, 0.998 x day-1 low); same exits."""
    c, h, l, o = D["c"], D["h"], D["l"], D["o"]
    stop, _, _, _ = generic_refs(D, F)
    tier_ix = tier_index(F["turn_med_y"])
    eb = extra["eb"][res_t]
    sf = extra["stop_floor"][res_t]
    Rv = np.full(len(ev_t), np.nan)
    RAv = np.full(len(ev_t), np.nan)
    st = np.zeros(len(ev_t), dtype=np.int8)
    for i, (t, j) in enumerate(zip(ev_t, ev_j)):
        sl = slice(t + 1, t + 1 + HOLD)
        hi, lo, cl, op = h[sl, j], l[sl, j], c[sl, j], o[sl, j]
        if len(cl) < HOLD:
            st[i] = 4
            continue
        if np.isfinite(hi[0]) and hi[0] == lo[0]:
            st[i] = 2
            continue
        if F["fwd_adj"][t, j]:
            st[i] = 3
            continue
        s = float(max(stop[t, j], sf[i]))
        adr_rs = float(c[t, j] * F["adr"][t, j] / 100.0)
        r = score_stock_day(float(eb[i]), s, hi, lo, cl, op, TIERS[tier_ix[t, j]], adr_rs, None, "E1", x)
        code, val = _code(r)
        st[i], Rv[i] = code, val
        if code == 1:
            RAv[i] = val * fill_risk("E1", float(eb[i]), s, op) / adr_rs
    return dict(R=Rv, RA=RAv, st=st)


def compute_splits(results, fams_out, R, D, F, regime, half, date_id, tier_ix, w0, t_hi, base_ctrl, bm):
    """Descriptive splits on each family's best cell (not part of the BH family)."""
    out = {}
    cover0 = bisect.bisect_left(D["dates"], BM_COVER_FROM)
    for fam in ("EP_DAY1_EOD", "SHORT_MOMENTUM_BURST_2D", "PRESENCE_T1"):
        fr, fo = results.get(fam), fams_out.get(fam)
        if not fr or not fr.get("best_cell") or fo is None:
            continue
        e, x = fr["best_cell"].split("|")
        res_t = fo["t"] <= t_hi
        t, j = fo["t"][res_t], fo["j"][res_t]
        if fam == "EP_DAY1_EOD":
            nm, labels = "gap_vs_burst", np.where(fo["gap"][res_t], "gap_ep(open>=2.5%)", "burst_ep")
        elif fam == "SHORT_MOMENTUM_BURST_2D":
            dv = F["dvz"][t, j]
            nm, labels = "delivery_z", np.where(dv >= 2.0, "dvz>=2", np.where(dv < 0.0, "dvz<0", "dvz_0_to_2"))
        else:
            nm = "catalyst_window"
            labels = np.where(t < cover0, "unknown_before_bm_coverage", np.where(bm[t, j] > 0, "results_in_1_3_sessions", "no_results_window"))
        Rarr = R[(e, x)]
        S, C = control_means(Rarr, base_ctrl, tier_ix, fo["hits"], w0, t_hi)
        blk = {}
        for lab in sorted(set(labels.tolist())):
            m = labels == lab
            if m.sum() == 0:
                continue
            blk[lab] = cell_stats(dict(t=t[m], j=j[m]), Rarr, (S, C), date_id, tier_ix, regime, half, seed=SEED + 7)
            blk[lab].pop("by_regime", None)
        out[fam] = dict(split=nm, cell=fr["best_cell"], groups=blk)
    return out


def descriptive_last_sessions(D, F, fams_out, dates, T, bm):
    """Names that fired in the last 10 sessions per family, with forward 1 / 3 session close-to-close returns from the signal close."""
    t_lo = T - LAST_N
    c = D["c"]
    out = dict(window=[dates[t_lo], dates[-1]], note="descriptive only; fwd returns are close(t+k)/close(t)-1 from the signal close; blank = not yet printed; cooldown applied over the full window")
    fams = {}
    for fam, fo in fams_out.items():
        rows = []
        for t, j in zip(fo["t"], fo["j"]):
            if t < t_lo:
                continue
            f1 = c[t + 1, j] / c[t, j] - 1.0 if t + 1 < T else np.nan
            f3 = c[t + 3, j] / c[t, j] - 1.0 if t + 3 < T else np.nan
            rows.append(dict(date=dates[t], symbol=str(D["syms"][j]), fwd1_pct=_f(f1 * 100, 2), fwd3_pct=_f(f3 * 100, 2),
                             ret_adr=_f(F["ret_adr"][t, j], 2), dcr=_f(F["dcr"][t, j], 2)))
        f1s = [r["fwd1_pct"] for r in rows if r["fwd1_pct"] is not None]
        f3s = [r["fwd3_pct"] for r in rows if r["fwd3_pct"] is not None]
        fams[fam] = dict(n=len(rows), n_fwd1=len(f1s), n_fwd3=len(f3s), mean_fwd1_pct=_f(np.mean(f1s), 2) if f1s else None,
                         mean_fwd3_pct=_f(np.mean(f3s), 2) if f3s else None, names=rows)
    out["families"] = fams
    return out


def validate_against_repo(D, F, dates, n=60, seed=1):
    """Spot-check the vectorised features against the repo's scalar implementations on random liquid stock-days."""
    import adr as ADR
    import footprint as FP
    out = {}
    rng = np.random.default_rng(seed)
    T, N = D["c"].shape
    cand = np.argwhere(F["liq"] & (np.arange(T)[:, None] > T - 100))
    if len(cand) == 0:
        return dict(error="no liquid stock-days")
    pick = cand[rng.choice(len(cand), size=min(n, len(cand)), replace=False)]
    errs = dict(adr=[], dvz=[], tz=[], ls=[], dcr=[], cls_agree=[], rsi2=[])
    for t, j in pick:
        lo = max(0, t - 120)
        bars = []
        for k in range(lo, t + 1):
            if not np.isfinite(D["c"][k, j]):
                bars.append(None)
                continue
            g = lambda a: None if not np.isfinite(D[a][k, j]) else float(D[a][k, j])
            bars.append(FP.Bar(o=g("o"), h=g("h"), l=g("l"), c=g("c"), prev=g("prev"), avg=g("avg"), qty=g("v"), turn=g("turn"), trades=g("trades"), dq=g("dq")))
        fp = FP.stock_footprint(bars, len(bars) - 1)
        a_ref = ADR.adr20_pct(D["h"][lo:t + 1, j], D["l"][lo:t + 1, j], D["c"][lo:t + 1, j], D["o"][lo:t + 1, j])
        pairs = [("adr", a_ref, F["adr"][t, j]), ("dvz", fp["dvz"], F["dvz"][t, j]), ("tz", fp["tz"], F["tz"][t, j]), ("ls", fp["LS"], F["ls"][t, j]),
                 ("dcr", fp["DCR"], F["dcr"][t, j])]
        for k, ref, mine in pairs:
            if ref is not None and np.isfinite(mine):
                errs[k].append(abs(float(ref) - float(mine)))
        if fp["class"] is not None:
            mine_cls = "ACCUMULATION" if F["cls_acc"][t, j] else ("HEAVY_DELIVERY_UP" if F["cls_hdu"][t, j] else "other")
            ref_cls = fp["class"] if fp["class"] in ("ACCUMULATION", "HEAVY_DELIVERY_UP") else "other"
            errs["cls_agree"].append(1.0 if mine_cls == ref_cls else 0.0)
    for k, v in errs.items():
        out[k] = dict(n=len(v), max_abs_err=_f(max(v), 6) if v and k != "cls_agree" else None, agree=_f(float(np.mean(v)), 4) if v and k == "cls_agree" else None)
    try:
        import features as FT
        r_err = []
        for t, j in pick[:30]:
            seq = D["c"][max(0, t - 120):t + 1, j]
            seq = seq[np.isfinite(seq)]
            if len(seq) < 20 or not np.isfinite(F["rsi2"][t, j]):
                continue
            H = FT.Hist([None] * len(seq), [None] * len(seq), [None] * len(seq), list(seq), [None] * len(seq), [None] * len(seq))
            H.h, H.l = list(seq), list(seq)
            r2, _, _ = FT.connors_rsi2(H, len(seq) - 1)
            if r2 is not None and np.isfinite(D["c"][max(0, t - 120):t + 1, j]).all():
                r_err.append(abs(r2 - F["rsi2"][t, j]))
        out["rsi2"] = dict(n=len(r_err), max_abs_err=_f(max(r_err), 4) if r_err else None, note="features.connors_rsi2 seeds from the first 3 prints; ours seeds at the first move (decays by half each session)")
    except Exception as e:  # noqa: BLE001
        out["rsi2"] = dict(error=type(e).__name__)
    return out


def intraday_block():
    return dict(
        testable=False,
        reason="no minute bars: the Dhan access token is expired (tools/dhan_token.py: EXPIRED_MESSAGE) and bhavcopy is daily only",
        untested_families=["ORB (opening-range breakout)", "15-minute reclaim / VWAP-hold entries", "scalping / intraday earnings-burst reaction (the 27-Oct ONESOURCE 10:07 / ACUTAAS 12:50 / BBL 14:01 filings)"],
        needed_from_dhan=dict(
            source="the two Dhan docs pages named in design/missed_signals_2026-10-28/REVIEW.md (historical data, live market feed); names below are from those page titles and NOT confirmed offline",
            auth="tools/dhan_token.py: API base https://api.dhan.co/v2, GET /profile, GET /RenewToken (the only two endpoints the repo calls); header access-token",
            historical=["intraday minute candles endpoint (Dhan 'charts/intraday', 1/5/15/25/60 minute)", "daily candles endpoint ('charts/historical')"],
            candle_fields=["timestamp", "open", "high", "low", "close", "volume"],
            request_fields=["securityId (from the Dhan scrip master csv)", "exchangeSegment (NSE_EQ)", "instrument (EQUITY)", "interval", "fromDate", "toDate"],
            live=["live market feed websocket (ticks) for first-alert timestamps"],
            limits="Unverified: how many months of minute history Dhan serves per request and the per-day rate limit - read the historical-data page before building a backfill"),
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--upto", default=UPTO)
    ap.add_argument("--sessions", type=int, default=WINDOW)
    ap.add_argument("--out", default=str(RESULTS_PATH))
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--pool-cache", default=None, help="scratch .npz so a crash after the pool resolve can resume")
    a = ap.parse_args(argv)
    out = run(a.upto, a.sessions, a.out, progress=not a.quiet, pool_cache=a.pool_cache)
    print(json.dumps(dict(timings=out["timings_sec"], bh=out["multiple_testing"], regime=out["regime_share"]), indent=1, default=_json_default))
    return 0


if __name__ == "__main__":
    sys.exit(main())

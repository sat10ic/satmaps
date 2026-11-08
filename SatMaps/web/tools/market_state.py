# -*- coding: utf-8 -*-
"""PE_STATE: daily market-state vector and the 2-state polymorphic router (polymorphic engine, node PE_STATE).

Writes web/public/data/market_state.json (the session's vector) and design/data/market_state/<session>.json (history).
Every value at session t uses data dated <= t only (compute_series(upto=t) gives identical values up to t).
Each field is {"value": ..., "label": "plain words"}; a field that cannot be measured is value None with a reason.

ROUTER `state` in {EXPANDING, CHOPPY} (default variant R81; R55 is stored beside it):
  EXPANDING when (a) a post-FLUSH reclaim bridge is active, or (b) Nifty 500 close > its 200-session SMA AND the 21-EMA
  cycle switch is ON. Otherwise CHOPPY. UNKNOWN when the inputs are too short, with the reason.
  Cycle switch: ON at a close above the 21-EMA; OFF on two consecutive closes below it. R55 = the second close below the
    21-EMA. R81 = additionally the second close below the prior session's low.
  Post-FLUSH reclaim (Pryzby 4 steps; FLUSH = regime.py flush day): (1) close above the 20-EMA within 10 sessions after a
    FLUSH; (2) 10-EMA above the 20-EMA after step 1; (3) retest hold: a low within 0.5% of the 20-EMA that closes at or above
    it; the four steps must finish within 20 sessions of the flush. Completion opens a bridge lasting 20 sessions. The
    bridge is revoked by a failed R83 stress test (below) or by a new FLUSH.
  R83 stress test (traders_handbook.md): on each new cycle (21-EMA switch ON, day 0), flag a down day at index day 4-6;
    pass if the index reclaims the prior low (k open in the handbook: assumed by day 6). A FAIL blocks cycle expansion.
  Hurst never gates the router. Hurst and ADF are reported as secondary sensors only (source doc 8.2).

PHASE in {FLUSH, BOUNCE, FAILED_RALLY, ROTATION, TREND} (first matching rule wins):
  FLUSH        regime flush day (days since flush = 0).
  BOUNCE       1-20 sessions after a flush and the index closes above its 20-EMA.
  FAILED_RALLY 1-20 sessions after a flush and the index is below its 20-EMA; or (no flush in the window) CHOPPY with the
               index below its 200-SMA (a down leg with no bounce; ASSUMPTION: the spec has no separate DOWNTREND phase).
  TREND        EXPANDING with no post-flush window.
  ROTATION     CHOPPY with the index still above its 200-SMA (the short cycle is broken inside an intact trend).

BREADTH (liquid non-ETF universe, regime.py definition): % above 20/50/200-session averages; advancers share; breadth thrust
  (Zweig-style: 10-session average advancers share from <= 40% to >= 61.5%; PROVISIONAL); washout (PROVISIONAL thresholds:
  % above 20-session average <= 20, advancers share <= 35%, median 1-day return <= -1%); dispersion = cross-sectional sd of
  1-day returns (clipped +/-20%), with its trailing-252 percentile.

GROUPS (industry map = today's classification from web/public/data/today_slice.json, applied to history: disclosed
  look-ahead-light assumption): top/bottom 5 industries by share of liquid members up over 5 and 20 sessions; a
  "first rotation day" flag when an industry enters the 5-session top 5 after 10 sessions outside it.

VIX: India VIX close, trailing-252 percentile, gates at 18 / 20 / 25. Term structure: null (no free source in the repo).
FII/DII: cash net (INR crore) from fiidii_cash.jsonl (accrues forward), streak sign and length, +/-1,500 Cr noise band.
CALENDAR: F&O expiry = last Tuesday of the month (NSE 2026 rule, confirmed against fo_oi.jsonl near_expiry dates 2026-08-25,
  09-29, 10-27 and 11-23); a Tuesday holiday moves expiry to the previous trading day. Expiry-week flag = the Mon-Fri week
  holding an expiry. Results season: distinct symbols with a results filing in the trailing 21 calendar days, flagged at or
  above the 75th percentile of prior sessions (needs 250 prior sessions).
CORRELATION: mean pairwise correlation of the 20-session log returns of the 200 most liquid liquid-universe names (secondary).
TREND TESTS (secondary): Hurst H from log-price variance-of-lag (lags 2-20, trailing 252 sessions); ADF on the Nifty 500
  log level with constant+trend, AIC lag selection (max 5), MacKinnon asymptotic 5% critical value -3.41 (approximate at n=252).
  H below 0.45 while the ADF rejects a unit root = drift artifact flag (the source doc 8.2 linear-drift paradox).

Fail-closed: missing frames, ETF list, index or calendar -> state UNKNOWN with a reason; a missing feed -> that field null.
"""
from __future__ import annotations

import bisect
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import special_sessions as SS  # folder on sys.path first (nightly)
import datetime as dt
import json
import math
import os
import sys
import warnings
from dataclasses import dataclass, field
from typing import Optional

import numpy as np

H = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.dirname(H)
ROOT = os.path.dirname(WEB)
if H not in sys.path:
    sys.path.insert(0, H)
import regime as RG  # noqa: E402  (read-only use: panel, liquid_row, sma_at, series_from_panel, load_frames, etf_symbols)
import atomic_io  # noqa: E402  (shared replace-with-retry: Windows file locks must not fail the nightly)

SCHEMA = "market_state.v1"
PATH_INDEX = os.path.join(ROOT, "design", "data", "feeds", "index_history.jsonl")
PATH_VIX = os.path.join(ROOT, "design", "data", "feeds", "india_vix.jsonl")
PATH_FII = os.path.join(ROOT, "design", "data", "feeds", "fiidii_cash.jsonl")
PATH_RESULTS = [os.path.join(ROOT, "design", "data", "feeds", "results_backfill.jsonl"),
                os.path.join(ROOT, "design", "data", "feeds", "ep_earnings_merged.jsonl")]
PATH_SLICE = os.path.join(WEB, "public", "data", "today_slice.json")
PATH_HOLIDAYS = os.path.join(H, "nse_holidays.json")
PATH_OUT = os.path.join(WEB, "public", "data", "market_state.json")
DIR_HIST = os.path.join(ROOT, "design", "data", "market_state")
NIFTY500 = "NIFTY 500"

# ---- parameters (PROVISIONAL where marked; untested thresholds are labelled in the output)
TREND_SMA = 200
CYCLE_EMA = 21
FAST_EMA, MID_EMA = 10, 20
RECLAIM_WINDOW = 10          # step 1 within this many sessions after a flush
RECLAIM_MAX = 20             # all steps finish within this many sessions after a flush
RETEST_BAND = 0.005          # PROVISIONAL: retest = low within 0.5% of the 20-EMA
RECLAIM_HOLD = 20            # bridge length after completion (sessions)
STRESS_DAYS = (4, 5, 6)      # R83: days 4-6 after the cycle switch turns ON (day 0 = the ON day)
STRESS_RECLAIM_BY = 6        # ASSUMPTION: R83 says "pass if index reclaims prior low within k days"; k is not given, so k = by day 6
THRUST_LO, THRUST_HI = 0.40, 0.615     # PROVISIONAL Zweig-style thrust
WASH_PCT20, WASH_ADV, WASH_MED = 20.0, 0.35, -1.0   # PROVISIONAL washout
DISP_WINDOW = 252
TOP_N_CORR, CORR_WINDOW = 200, 20
HURST_LAGS = range(2, 21)
HURST_WINDOW = 252
ADF_MAXLAG = 5
ADF_CRIT_CT_5 = -3.41        # MacKinnon asymptotic 5% (constant + trend)
VIX_GATES = (18.0, 20.0, 25.0)
VIX_PCT_WINDOW = 252
FII_NOISE_CR = 1500.0
GROUP_MIN_MEMBERS, GROUP_TOP, ROT_LOOKBACK = 5, 5, 10
RES_WINDOW_DAYS, RES_PCT, RES_MIN_HIST = 21, 75, 250


# ---------------------------------------------------------------- field helpers
def F(value, label: str, reason: Optional[str] = None, **extra) -> dict:
    d = {"value": value, "label": label}
    if reason is not None:
        d["reason"] = reason
    d.update(extra)
    return d


def _r(x, nd=4):
    return None if x is None or not math.isfinite(x) else round(float(x), nd)


# ---------------------------------------------------------------- pure rule functions (unit-tested)
def ema_series(vals, n: int) -> list:
    """EMA seeded by the mean of the first n valid values; None until seeded; a None input gives a None output and is skipped."""
    out = [None] * len(vals)
    a = 2.0 / (n + 1.0)
    buf, e = [], None
    for i, v in enumerate(vals):
        if v is None or not math.isfinite(v):
            continue
        if e is None:
            buf.append(v)
            if len(buf) == n:
                e = sum(buf) / n
                out[i] = e
        else:
            e = a * v + (1.0 - a) * e
            out[i] = e
    return out


def sma_series(vals, n: int) -> list:
    out = [None] * len(vals)
    for i in range(len(vals)):
        w = vals[max(0, i - n + 1): i + 1]
        if len(w) == n and all(x is not None for x in w):
            out[i] = sum(w) / n
    return out


def cycle_states(closes, lows, ema, variant: str = "R81") -> list:
    """21-EMA cycle switch per session: 'ON' / 'OFF' / None (before the first close with an EMA)."""
    out = [None] * len(closes)
    state = None
    for i in range(len(closes)):
        c, e = closes[i], ema[i]
        if c is None or e is None:
            continue
        if state is None:
            state = "ON" if c > e else "OFF"
        elif state == "ON":
            if i > 0 and closes[i - 1] is not None and ema[i - 1] is not None and closes[i - 1] < ema[i - 1] and c < e:
                if variant == "R55" or (lows[i - 1] is not None and c < lows[i - 1]):
                    state = "OFF"
        elif c > e:
            state = "ON"
        out[i] = state
    return out


def cycle_stress_states(cycle, closes, lows) -> list:
    """R83 stress test on each NEW cycle (21-EMA cycle switch turns ON), per session. Day 0 = the ON day.
    Days 4-6: flag the first negative day (close below the prior close). Pass = a later close in days 4-6 above the
    flagged day's prior low ("index reclaims prior low"). Still unresolved at STRESS_RECLAIM_BY = FAIL. No flag = PASS.
    result: NONE (cycle OFF) | NOT_YET (day 0-3) | UNDER_TEST (day 4-6, unresolved) | PASS | FAIL (sticky until cycle OFF)."""
    out = []
    d0, flagged, pending_low, final = None, False, None, None
    for i in range(len(closes)):
        if cycle[i] != "ON":
            d0, flagged, pending_low, final = None, False, None, None
            out.append({"result": "NONE", "flagged": False, "on_index": None})
            continue
        if i == 0 or cycle[i - 1] != "ON":
            d0, flagged, pending_low, final = i, False, None, None
        k = i - d0
        c = closes[i]
        cp = closes[i - 1] if i > 0 else None
        if k < STRESS_DAYS[0]:
            res = "NOT_YET"
        else:
            if final is None:
                if not flagged and None not in (c, cp) and i > 0 and lows[i - 1] is not None and c < cp:
                    flagged, pending_low = True, lows[i - 1]
                elif flagged and c is not None and c > pending_low:
                    final = "PASS"
                if final is None and k >= STRESS_RECLAIM_BY:
                    final = "FAIL" if flagged else "PASS"
            res = final if final is not None else "UNDER_TEST"
        out.append({"result": res, "flagged": flagged, "on_index": d0})
    return out


def reclaim_states(dsf, closes, lows, ema10, ema20, stress) -> list:
    """Post-FLUSH 4-step reclaim (dsf = days since FLUSH, -1 when none). The bridge opened at completion lasts RECLAIM_HOLD
    sessions and is revoked by a cycle stress FAIL (R83, `stress` = cycle_stress_states output) or by a new FLUSH."""
    n = len(closes)
    out = []
    stage, comp, on, expired, end = 0, None, False, False, None
    for i in range(n):
        d = dsf[i] if dsf[i] is not None else -1
        c, lo, e10, e20 = closes[i], lows[i], ema10[i], ema20[i]
        if d == 0:                                   # a new FLUSH day resets every episode and revokes any bridge
            stage, comp, on, expired, end = 0, None, False, False, None
        if d >= 1 and stage < 3 and not expired:
            if d > RECLAIM_MAX:
                expired = True
            elif stage == 0 and d > RECLAIM_WINDOW:
                expired = True
            elif None not in (c, lo, e10, e20):
                if stage == 0 and d <= RECLAIM_WINDOW and c > e20:
                    stage = 1
                elif stage == 1 and e10 > e20:
                    stage = 2
                elif stage == 2 and lo <= e20 * (1.0 + RETEST_BAND) and c >= e20:
                    stage, comp, on = 3, i, True
        if on and comp is not None and i > comp:
            if stress[i]["result"] == "FAIL":
                on, end = False, "REVOKED_CYCLE_STRESS_FAIL"
            elif i - comp > RECLAIM_HOLD:
                on, end = False, "HELD_TO_LIMIT"
        out.append({"stage": stage, "complete_index": comp, "bridge_on": on, "expired": expired, "end": end})
    return out


def router_state(trend_ok, cycle: Optional[str], bridge_on: bool, stress: str = "PASS") -> str:
    if bridge_on:
        return "EXPANDING"
    if trend_ok is None or cycle is None:
        return "UNKNOWN"
    if stress == "FAIL":                             # a failed R83 stress test on this cycle blocks cycle expansion
        return "CHOPPY"
    return "EXPANDING" if (trend_ok and cycle == "ON") else "CHOPPY"


def phase_at(dsf: int, state: str, close, ema20, trend_ok) -> str:
    if dsf == 0:
        return "FLUSH"
    if 1 <= dsf <= RECLAIM_MAX:
        # Bounce versus failed rally needs both the index close and its 20-EMA.
        if close is None or ema20 is None or not math.isfinite(close) or not math.isfinite(ema20):
            return "UNKNOWN"
        return "BOUNCE" if close > ema20 else "FAILED_RALLY"
    # Outside the post-flush window, TREND and ROTATION require a known router;
    # the R81 cycle feeding that router can itself require the prior index low.
    if state not in ("EXPANDING", "CHOPPY"):
        return "UNKNOWN"
    if state == "EXPANDING":
        return "TREND"
    if trend_ok is None:
        return "UNKNOWN"
    return "ROTATION" if trend_ok else "FAILED_RALLY"


def thrust_flag(adv_avg10: list, i: int) -> bool:
    """Zweig-style thrust: the 10-session advancers average is >= THRUST_HI today and was <= THRUST_LO in the prior 10 sessions."""
    a = adv_avg10[i]
    if a is None or a < THRUST_HI:
        return False
    prior = adv_avg10[max(0, i - 10): i]
    vals = [x for x in prior if x is not None]
    return bool(vals) and min(vals) <= THRUST_LO


def washout_flag(pct20, adv, med_ret) -> bool:
    return None not in (pct20, adv, med_ret) and pct20 <= WASH_PCT20 and adv <= WASH_ADV and med_ret <= WASH_MED


def hurst_h(y) -> Optional[float]:
    y = np.asarray(y, dtype=float)
    xs, vs = [], []
    for tau in HURST_LAGS:
        if len(y) <= tau + 1:
            return None
        d = y[tau:] - y[:-tau]
        v = float(np.mean(d * d))
        if v > 0:
            xs.append(math.log(tau))
            vs.append(math.log(v))
    if len(xs) < 3:
        return None
    return float(np.polyfit(xs, vs, 1)[0] / 2.0)


def adf_ct(y, maxlag: int = ADF_MAXLAG) -> Optional[float]:
    """ADF t-stat on gamma with constant + trend; lag chosen by AIC on a common sample. Reject (stationary around trend) if < -3.41."""
    y = np.asarray(y, dtype=float)
    if len(y) < maxlag + 30:
        return None
    dy = np.diff(y)
    rows = np.arange(maxlag, len(dy))
    best = None
    for k in range(0, maxlag + 1):
        cols = [np.ones(len(rows)), rows + 1.0, y[rows]]
        for L in range(1, k + 1):
            cols.append(dy[rows - L])
        X = np.column_stack(cols)
        target = dy[rows]
        beta, *_ = np.linalg.lstsq(X, target, rcond=None)
        resid = target - X @ beta
        ssr = float(resid @ resid)
        nobs = len(target)
        if ssr <= 0:
            continue
        aic = nobs * math.log(ssr / nobs) + 2 * X.shape[1]
        if best is None or aic < best[0]:
            XtX_inv = np.linalg.pinv(X.T @ X)
            s2 = ssr / (nobs - X.shape[1])
            se = math.sqrt(max(s2 * XtX_inv[2, 2], 0.0))
            best = (aic, beta[2] / se if se > 0 else None)
    return None if best is None or best[1] is None else float(best[1])


def expiry_for(year: int, month: int, holidays: set) -> dt.date:
    """Last Tuesday of the month; a holiday (or weekend) moves it back to the previous trading day."""
    last = dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)
    e = last - dt.timedelta(days=(last.weekday() - 1) % 7)
    while e.isoformat() in holidays or e.weekday() >= 5:
        e -= dt.timedelta(days=1)
    return e


def expiry_info(session: dt.date, holidays: set) -> dict:
    months = []
    for k in (-1, 0, 1, 2):
        y, m = session.year, session.month + k
        while m < 1:
            m += 12; y -= 1
        while m > 12:
            m -= 12; y += 1
        months.append(expiry_for(y, m, holidays))
    mon = session - dt.timedelta(days=session.weekday())
    in_week = [e for e in months if mon <= e <= mon + dt.timedelta(days=4)]
    nxt = min(e for e in months if e >= session)
    moved = bool(in_week) and in_week[0].weekday() != 1
    return {"week": bool(in_week), "expiry": in_week[0].isoformat() if in_week else None,
            "next": nxt.isoformat(), "days_to_next": (nxt - session).days, "moved_by_holiday": moved}


def streak(feed_sorted: list, feed: dict, d: str, sign_of) -> tuple:
    """(sign, length) of consecutive same-sign feed sessions ending at d (feed = date -> value)."""
    j = bisect.bisect_right(feed_sorted, d) - 1
    if j < 0:
        return None, 0
    s0 = sign_of(feed[feed_sorted[j]])
    length = 0
    while j >= 0 and sign_of(feed[feed_sorted[j]]) == s0:
        length += 1
        j -= 1
    return s0, length


# ---------------------------------------------------------------- inputs
@dataclass
class Inputs:
    frames: dict
    etf: set
    index: dict = field(default_factory=dict)      # date -> (close, low) for NIFTY 500
    vix: dict = field(default_factory=dict)        # date -> close
    fii: dict = field(default_factory=dict)        # date -> (fii_net_cr, dii_net_cr)
    results: list = field(default_factory=list)    # sorted unique (date, symbol)
    industry: dict = field(default_factory=dict)   # symbol -> industry
    holidays: set = field(default_factory=set)
    sources: dict = field(default_factory=dict)


def _jsonl(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def load_inputs(session: str, *, index_path=PATH_INDEX, vix_path=PATH_VIX, fii_path=PATH_FII, results_paths=PATH_RESULTS,
                slice_path=PATH_SLICE, holidays_path=PATH_HOLIDAYS) -> Inputs:
    frames = RG.load_frames(session, sessions=RG.LOAD_SESSIONS, refresh=False)
    etf = RG.etf_symbols()
    if etf is None:
        raise RG.RegimeInputError("NSE_ETF_list.csv missing or empty")
    index = {}
    for r in _jsonl(index_path):
        if r.get("index") == NIFTY500 and r.get("close") is not None and r.get("low") is not None:
            index[str(r["date"])[:10]] = (float(r["close"]), float(r["low"]))
    vix = {}
    for r in _jsonl(vix_path):
        if r.get("close") is not None:
            vix[str(r["date"])[:10]] = float(r["close"])
    fii = {}
    for r in _jsonl(fii_path):
        d = str(r["date"])[:10]
        cur = list(fii.get(d, (None, None)))
        if r.get("category") == "FII":
            cur[0] = float(r["net_cr"])
        elif r.get("category") == "DII":
            cur[1] = float(r["net_cr"])
        fii[d] = tuple(cur)
    pairs = set()
    for path in results_paths:
        for r in _jsonl(path):
            if r.get("filing_day") and r.get("symbol"):
                pairs.add((str(r["filing_day"])[:10], str(r["symbol"]).upper()))
    industry = {}
    if os.path.exists(slice_path):
        with open(slice_path, encoding="utf-8") as fh:
            for r in json.load(fh).get("rows", []):
                if r.get("s") and r.get("ind"):
                    industry[str(r["s"]).upper()] = r["ind"]
    holidays = set()
    if os.path.exists(holidays_path):
        with open(holidays_path, encoding="utf-8") as fh:
            obj = json.load(fh)
        for k, v in obj.items():
            if isinstance(v, list):
                holidays.update(str(x)[:10] for x in v)
    sources = {"bhav_store_last_session": frames["close"].index[-1] if len(frames["close"].index) else None,
               "index_history_last": max(index) if index else None,
               "india_vix_last": max(vix) if vix else None,
               "fiidii_cash_last": max(fii) if fii else None,
               "results_last_filing": max((d for d, _ in pairs), default=None),
               "industry_map": "today_slice.json (current classification applied to history)"}
    return Inputs(frames=frames, etf=etf, index=index, vix=vix, fii=fii, results=sorted(pairs), industry=industry,
                  holidays=holidays, sources=sources)


# ---------------------------------------------------------------- per-session computations
def _breadth(p, t: int) -> dict:
    liq = RG.liquid_row(p, t)
    cols = np.nonzero(liq)[0]
    C = p.close[:, cols]                       # the liquid universe only (same members as liq)
    out = {"universe": int(liq.sum())}
    for k, mn in ((20, 18), (50, 45), (200, 180)):
        s = RG.sma_at(C, t, k, mn)
        ok = np.isfinite(s) & np.isfinite(C[t])
        out[f"pct_above_{k}d"] = float(100.0 * (C[t][ok] > s[ok]).mean()) if ok.any() else None
    out["adv_share"] = out["med_ret_pct"] = out["disp_pct"] = None
    if t >= 1:
        with np.errstate(all="ignore"), warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r = np.clip(C[t] / C[t - 1] - 1.0, -RG.CLIP, RG.CLIP)
        rl = r                                 # already restricted to the liquid columns
        ok = np.isfinite(rl)
        if ok.sum() >= 20:
            out["adv_share"] = float((rl[ok] > 0).mean())
            out["med_ret_pct"] = float(100.0 * np.median(rl[ok]))
            out["disp_pct"] = float(100.0 * np.std(rl[ok]))
    out["liq"] = liq
    return out


def _industry_codes(p, industry: dict):
    """(names, codes): codes[j] = index into names for symbol j, -1 when unmapped. Computed once per series."""
    names, index, codes = [], {}, np.full(len(p.syms), -1, dtype=int)
    for j, s in enumerate(p.syms):
        name = industry.get(s)
        if name is None:
            continue
        if name not in index:
            index[name] = len(names)
            names.append(name)
        codes[j] = index[name]
    return names, codes


def _groups(p, t: int, liq, icodes) -> Optional[dict]:
    if t < 20:
        return None
    names, codes = icodes
    C = p.close
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r5 = C[t] / C[t - 5] - 1.0
        r20 = C[t] / C[t - 20] - 1.0
    res = {}
    for lbl, r in (("5d", r5), ("20d", r20)):
        ok = liq & (codes >= 0) & np.isfinite(r)
        cnt = np.bincount(codes[ok], minlength=len(names))
        up = np.bincount(codes[ok], weights=(r[ok] > 0).astype(float), minlength=len(names))
        share = {names[g]: (up[g] / cnt[g], int(cnt[g])) for g in range(len(names)) if cnt[g] >= GROUP_MIN_MEMBERS}
        ranked = sorted(share.items(), key=lambda kv: (-kv[1][0], kv[0]))
        worst = sorted(share.items(), key=lambda kv: (kv[1][0], kv[0]))
        res[lbl] = {
            "top": [{"name": g, "share_up_pct": _r(100 * s, 1), "members": m} for g, (s, m) in ranked[:GROUP_TOP]],
            "bottom": [{"name": g, "share_up_pct": _r(100 * s, 1), "members": m} for g, (s, m) in worst[:GROUP_TOP]],
            "_top_names": [g for g, _ in ranked[:GROUP_TOP]],
        }
    return res


def _correlation(p, t: int, liq) -> Optional[tuple]:
    if t < CORR_WINDOW:
        return None
    cand = np.nonzero(liq)[0]
    if cand.size < 30:
        return None
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        med = np.nanmedian(p.turn[t - CORR_WINDOW + 1: t + 1][:, cand], axis=0)
        order = cand[np.argsort(-med, kind="stable")][:TOP_N_CORR]
        seg = p.close[t - CORR_WINDOW: t + 1][:, order]
        lr = np.diff(np.log(seg), axis=0)
    lr = lr[:, np.all(np.isfinite(lr), axis=0)]
    if lr.shape[1] < 30:
        return None
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        c = np.corrcoef(lr.T)
    iu = np.triu_indices(c.shape[0], 1)
    vals = c[iu]
    vals = vals[np.isfinite(vals)]
    return (float(vals.mean()), int(lr.shape[1])) if vals.size else None


def _trend_tests(idx_close: list, i: int) -> Optional[dict]:
    vals = []
    j = i
    while j >= 0 and len(vals) < HURST_WINDOW:
        if idx_close[j] is not None and idx_close[j] > 0:
            vals.append(math.log(idx_close[j]))
        j -= 1
    if len(vals) < 200:
        return None
    y = np.array(vals[::-1])
    h = hurst_h(y)
    t_adf = adf_ct(y)
    stationary = t_adf is not None and t_adf < ADF_CRIT_CT_5
    return {"H": h, "adf_t": t_adf, "adf_stationary_around_trend": stationary,
            "drift_artifact": bool(h is not None and h < 0.45 and stationary), "n": len(y)}


def compute_series(inp: Inputs, upto: Optional[str] = None) -> list:
    """One dict per session (<= upto) with every field. Values at session t use sessions <= t only."""
    p = RG.panel(inp.frames, upto=upto, etf=inp.etf, max_rows=None)
    reg_rows = RG.series_from_panel(p)
    dates = list(p.dates)
    n = len(dates)
    idx_c = [inp.index[d][0] if d in inp.index else None for d in dates]
    idx_l = [inp.index[d][1] if d in inp.index else None for d in dates]
    ema21 = ema_series(idx_c, CYCLE_EMA)
    ema20 = ema_series(idx_c, MID_EMA)
    ema10 = ema_series(idx_c, FAST_EMA)
    sma200 = sma_series(idx_c, TREND_SMA)
    cyc81 = cycle_states(idx_c, idx_l, ema21, "R81")
    cyc55 = cycle_states(idx_c, idx_l, ema21, "R55")
    st81 = cycle_stress_states(cyc81, idx_c, idx_l)
    st55 = cycle_stress_states(cyc55, idx_c, idx_l)
    dsf = [r["daysSinceFlush"] if r["daysSinceFlush"] is not None else -1 for r in reg_rows]
    rec = reclaim_states(dsf, idx_c, idx_l, ema10, ema20, st81)
    rec55 = reclaim_states(dsf, idx_c, idx_l, ema10, ema20, st55)
    vix_c = [inp.vix.get(d) for d in dates]
    fii_sorted = sorted(inp.fii)
    res_keys = [x[0] for x in inp.results]
    adv_hist, avg10_hist, disp_hist, dens_hist, top5_hist = [], [], [], [], []
    icodes = _industry_codes(p, inp.industry)
    rows = []
    for i in range(n):
        d = dates[i]
        reg = reg_rows[i]
        known = reg["state"] != "UNKNOWN"
        c = idx_c[i]
        trend_ok = None if (c is None or sma200[i] is None) else bool(c > sma200[i])
        b = _breadth(p, i)
        liq = b.pop("liq")
        adv_hist.append(b["adv_share"])
        valid_adv = [x for x in adv_hist[-10:] if x is not None]
        avg10 = (sum(valid_adv) / len(valid_adv)) if len(valid_adv) == 10 else None
        avg10_hist.append(avg10)
        thrust = thrust_flag(avg10_hist, i)
        washout = washout_flag(b["pct_above_20d"], b["adv_share"], b["med_ret_pct"])
        disp = b["disp_pct"]
        disp_hist.append(disp)
        window = [x for x in disp_hist[-DISP_WINDOW:] if x is not None]
        disp_pct = (100.0 * sum(1 for x in window if x <= disp) / len(window)) if (disp is not None and len(window) >= 60) else None
        grp = _groups(p, i, liq, icodes)
        if grp is not None:
            top5_hist.append(grp["5d"]["_top_names"])
            prev_top = set()
            for s in top5_hist[-(ROT_LOOKBACK + 1):-1]:
                prev_top.update(s)
            first_rot = [g for g in grp["5d"]["_top_names"] if g not in prev_top] if len(top5_hist) > ROT_LOOKBACK else []
        else:
            top5_hist.append([])
            first_rot = []
        corr = _correlation(p, i, liq)
        trend = _trend_tests(idx_c, i)
        cycle81, cycle55 = cyc81[i], cyc55[i]
        bridge = rec[i]["bridge_on"]
        state81 = router_state(trend_ok, cycle81, bridge, st81[i]["result"]) if known else "UNKNOWN"
        state55 = router_state(trend_ok, cycle55, rec55[i]["bridge_on"], st55[i]["result"]) if known else "UNKNOWN"
        ph = phase_at(dsf[i], state81, c, ema20[i], trend_ok) if known else "UNKNOWN"
        # VIX
        v = vix_c[i]
        win = [x for x in vix_c[max(0, i - VIX_PCT_WINDOW + 1): i + 1] if x is not None]
        vix_pct = (100.0 * sum(1 for x in win if x <= v) / len(win)) if (v is not None and len(win) >= 120) else None
        # FII / DII
        fii_row = inp.fii.get(d)
        if fii_row is None or fii_row[0] is None:
            fii_block = None
        else:
            s_sign, s_len = streak(fii_sorted, inp.fii, d,
                                   lambda val: (None if val[0] is None else (1 if val[0] > 0 else (-1 if val[0] < 0 else 0))))
            fii_block = {"fii": fii_row[0], "dii": fii_row[1], "sign": s_sign, "len": s_len}
        # calendar
        exp = expiry_info(dt.date.fromisoformat(d), inp.holidays)
        dens = None
        if res_keys:
            start = (dt.date.fromisoformat(d) - dt.timedelta(days=RES_WINDOW_DAYS)).isoformat()
            lo_k = bisect.bisect_right(res_keys, start)
            hi_k = bisect.bisect_right(res_keys, d)
            dens = len({s for _, s in inp.results[lo_k:hi_k]}) if hi_k > lo_k else 0
        dens_hist.append(dens)
        prior = [x for x in dens_hist[:-1] if x is not None]
        season = None
        if dens is not None and len(prior) >= RES_MIN_HIST:
            thr = float(np.percentile(prior, RES_PCT))
            season = {"on": bool(dens >= thr), "density": dens, "threshold": _r(thr, 1)}
        rows.append({
            "date": d, "known": known, "state": state81, "state_r55": state55, "phase": ph,
            "trend_ok": trend_ok, "sma200": _r(sma200[i], 2), "ema21": _r(ema21[i], 2), "ema20": _r(ema20[i], 2),
            "ema10": _r(ema10[i], 2), "close": _r(c, 2), "cycle_r81": cycle81, "cycle_r55": cycle55,
            "bridge": {"on": bridge, "stage": rec[i]["stage"], "end": rec[i]["end"], "complete_index": rec[i]["complete_index"]},
            "stress81": st81[i], "stress55": st55[i],
            "dsf": dsf[i], "breadth": b, "avg10_adv": avg10, "thrust": thrust, "washout": washout,
            "disp_pct_rank": _r(disp_pct, 1), "groups": grp, "first_rotation_5d": first_rot, "corr": corr, "trend": trend,
            "vix": {"close": v, "pct1y": _r(vix_pct, 1)}, "fii": fii_block, "exp": exp, "results": season,
        })
    return rows


def _public(r: dict, inp: Inputs, session: str) -> dict:
    b = r["breadth"]
    st = r["state"]
    cy = r["cycle_r81"]
    last_index = (inp.sources or {}).get("index_history_last")
    unknown_label = ("UNKNOWN: inputs too short or missing (no index history rows)" if not last_index else
                     f"UNKNOWN: inputs too short or missing (index history last {last_index})")
    router = {
        "state": F(st, {"EXPANDING": "EXPANDING: index above its 200-session average with the 21-session cycle ON, or a post-flush reclaim bridge is active",
                        "CHOPPY": "CHOPPY: the index trend or the 21-session cycle does not support full exposure",
                        "UNKNOWN": unknown_label}.get(st, "UNKNOWN")),
        "variants": {"R81": F(r["state"], "default variant: second close below the prior day's low"),
                     "R55": F(r["state_r55"], "variant: any two closes below the 21-session average")},
        "rule": "EXPANDING if reclaim bridge on, or (close > 200-SMA and 21-EMA cycle ON and the R83 stress test has not failed); else CHOPPY",
        "trend_200sma": F(r["trend_ok"], "index close above its 200-session average" if r["trend_ok"] else
                          ("index close below its 200-session average" if r["trend_ok"] is False else "not measurable yet")),
        "index_close": F(r["close"], "Nifty 500 close"),
        "sma200": F(r["sma200"], "Nifty 500 200-session average"),
        "cycle_21ema_r81": F(cy, "21-session cycle switch is ON" if cy == "ON" else ("21-session cycle switch is OFF" if cy == "OFF" else "not measurable yet")),
        "cycle_21ema_r55": F(r["cycle_r55"], "21-session cycle switch (R55 variant)"),
        "post_flush_reclaim": F(r["bridge"]["on"], "post-flush reclaim bridge active" if r["bridge"]["on"] else "no reclaim bridge"),
        "reclaim_stage": F(r["bridge"]["stage"], f"reclaim step {r['bridge']['stage']} of 3 (0 = none)"),
        "reclaim_bridge_end": F(r["bridge"]["end"], "why the reclaim bridge ended" if r["bridge"]["end"] else "bridge has not ended"),
        "stress_test_r83": F(r["stress81"]["result"], {
            "NONE": "no cycle ON now: R83 stress test not running",
            "NOT_YET": "cycle day 0-3: R83 stress test starts on day 4",
            "UNDER_TEST": "R83 stress test running (days 4-6): a down day is waiting for a reclaim of its prior low",
            "PASS": "R83 stress test passed (no down day in days 4-6, or the prior low was reclaimed)",
            "FAIL": "R83 stress test FAILED: a down day in days 4-6 never reclaimed its prior low; cycle expansion blocked"}.get(r["stress81"]["result"], "")),
        "stress_flagged_down_day": F(r["stress81"]["flagged"], "a down day was flagged in days 4-6 of this cycle"),
        "hurst_gate": F(False, "Hurst is never a gate (secondary only)"),
    }
    phase = F(r["phase"], {"FLUSH": "FLUSH: selling-climax day", "BOUNCE": "BOUNCE: 1-20 sessions after a flush, index holding the 20-session average",
                           "FAILED_RALLY": "FAILED RALLY: bounce not holding or down leg without a bounce",
                           "ROTATION": "ROTATION: index trend intact but short cycle broken; leadership shifting",
                           "TREND": "TREND: expanding with no recent flush", "UNKNOWN": "UNKNOWN"}.get(r["phase"], "UNKNOWN"),
              rule="FLUSH = flush day; BOUNCE/FAILED_RALLY = 1-20 sessions after a flush by the 20-EMA; TREND = EXPANDING; ROTATION = CHOPPY above 200-SMA; else FAILED_RALLY")
    dsfv = r["dsf"]
    breadth = {
        "universe": F(b["universe"], "liquid stocks counted"),
        "pct_above_20d": F(_r(b["pct_above_20d"], 1), "share of liquid stocks above their 20-session average"),
        "pct_above_50d": F(_r(b["pct_above_50d"], 1), "share of liquid stocks above their 50-session average"),
        "pct_above_200d": F(_r(b["pct_above_200d"], 1), "share of liquid stocks above their 200-session average"),
        "advancers_share_1d": F(_r(b["adv_share"], 3), "share of liquid stocks up today"),
        "advancers_avg10": F(_r(r["avg10_adv"], 3), "10-session average of the share up"),
        "breadth_thrust": F(r["thrust"], "breadth thrust today (PROVISIONAL rule)" if r["thrust"] else "no breadth thrust today (PROVISIONAL rule)"),
        "washout": F(r["washout"], "washout day (PROVISIONAL thresholds)" if r["washout"] else "no washout today (PROVISIONAL thresholds)"),
        "median_return_1d_pct": F(_r(b["med_ret_pct"], 2), "median stock move today, percent"),
        "dispersion_sd_pct": F(_r(b["disp_pct"], 2), "spread of stock moves today (sd, percent)"),
        "dispersion_pctile_1y": F(r["disp_pct_rank"], "spread versus the last year, 0-100"),
    }
    g = r["groups"]
    groups = {"5d": {"top": F(g["5d"]["top"] if g else None, "industries with the most stocks up over 5 sessions"),
                     "bottom": F(g["5d"]["bottom"] if g else None, "industries with the fewest stocks up over 5 sessions")} if g else None,
              "20d": {"top": F(g["20d"]["top"] if g else None, "industries with the most stocks up over 20 sessions"),
                      "bottom": F(g["20d"]["bottom"] if g else None, "industries with the fewest stocks up over 20 sessions")} if g else None,
              "first_rotation_5d": F(r["first_rotation_5d"], "industries entering the 5-session top 5 after 10 sessions outside it")}
    vx = r["vix"]
    vix_gate = {str(int(gg)): (vx["close"] is not None and vx["close"] >= gg) for gg in VIX_GATES}
    vix = {
        "close": F(vx["close"], "India VIX close" if vx["close"] is not None else "India VIX close not in the feed",
                   reason=None if vx["close"] is not None else "no row for this session in design/data/feeds/india_vix.jsonl"),
        "pctile_1y": F(vx["pct1y"], "India VIX versus the last year, 0-100"),
        "gates": F(vix_gate, "VIX at or above 18 / 20 / 25 (gate flags)"),
        "gate_label": F(None if vx["close"] is None else
                        ("calm: below 18" if vx["close"] < 18 else "watch: 18-20" if vx["close"] < 20 else
                         "elevated: 20-25" if vx["close"] < 25 else "stressed: 25 and above"),
                        "VIX band in plain words"),
        "term_structure": F(None, "VIX futures term structure", reason="no free daily VIX-futures source in the repo feeds "
                                                                   "(fo_oi.jsonl carries no INDIAVIX rows)"),
    }
    fb = r["fii"]
    fii = (F(fb["fii"], "FII cash net, INR crore") if fb else F(None, "FII cash net, INR crore",
                                                                reason="no fiidii_cash row for this session (history accrues forward)"))
    fii_out = {
        "fii_net_cr": fii,
        "dii_net_cr": F(fb["dii"] if fb else None, "DII cash net, INR crore"),
        "fii_streak": F({"sign": fb["sign"], "sessions": fb["len"]} if fb else None,
                        "FII streak: sign and sessions in a row (1 = first session of a run)"),
        "fii_noise_band": F(None if not fb else (abs(fb["fii"]) <= FII_NOISE_CR),
                            "FII net inside the +/-1,500 Cr noise band" if fb else "no FII value"),
    }
    ex = r["exp"]
    cal = {
        "fo_expiry_week": F(ex["week"], "this week holds the monthly F&O expiry" if ex["week"] else "no F&O expiry this week"),
        "expiry_date": F(ex["expiry"], "monthly F&O expiry date this week"),
        "next_expiry": F(ex["next"], "next monthly F&O expiry"),
        "days_to_next_expiry": F(ex["days_to_next"], "calendar days to next expiry"),
        "expiry_moved_by_holiday": F(ex["moved_by_holiday"], "expiry moved from Tuesday by a holiday (weekday rule outside the 2026 list)"),
        "results_season": F(r["results"]["on"] if r["results"] else None,
                            "results season: many filings in the last 21 days" if (r["results"] and r["results"]["on"]) else
                            ("not results season" if r["results"] else "not measurable: fewer than 250 prior sessions")),
        "results_filings_21d": F(r["results"]["density"] if r["results"] else None, "distinct companies filing results in the last 21 days"),
    }
    cr = r["corr"]
    corr = {"mean_pairwise_20d": F(_r(cr[0], 3) if cr else None, "average correlation of the largest 200 liquid stocks over 20 sessions "
                                   "(secondary sensor)", reason=None if cr else "fewer than 30 liquid stocks with complete 20-session returns"),
            "names_used": F(cr[1] if cr else None, "stocks in the correlation sample")}
    tt = r["trend"]
    trend = {"hurst_H": F(_r(tt["H"], 3) if tt else None, "Hurst exponent of the index (secondary sensor only)"),
             "adf_t": F(_r(tt["adf_t"], 2) if tt else None, "ADF test on the Nifty 500 (secondary)"),
             "adf_stationary_around_trend": F(tt["adf_stationary_around_trend"] if tt else None,
                                              "index looks stationary around a trend (ADF rejects a unit root at 5%)"),
             "drift_artifact_flag": F(tt["drift_artifact"] if tt else None,
                                      "low Hurst is probably a drift artifact (ignore H here)")}
    return {
        "schema": SCHEMA, "session": session, "asof": r["date"], "sources": inp.sources,
        "router": router, "phase": phase,
        "days_since_flush": F(dsfv if dsfv >= 0 else None, "sessions since the last FLUSH day"),
        "breadth": breadth, "groups": groups, "vix": vix, "fii_dii": fii_out, "calendar": cal,
        "correlation": corr, "trend_tests": trend,
        "notes": [
            "R83 per design/research/books/traders_handbook.md: flag a down day at index day 4-6 after the cycle switch ON; pass if the index reclaims the prior low.",
            "Assumption: the handbook leaves k open ('within k days'); the reclaim must come by day 6.",
            "Assumption: industry map is today's classification applied to history.",
            "PROVISIONAL: breadth thrust and washout thresholds are untested.",
            "Term structure of India VIX is null: no free source in the repo.",
        ],
    }


def state_at(session: str, inp: Optional[Inputs] = None) -> dict:
    """Test harness entry: the state vector (public shape) for one session, using sessions <= session only."""
    inp = inp or load_inputs(session)
    rows = compute_series(inp, upto=session)
    if not rows or rows[-1]["date"] != session:
        raise RG.RegimeInputError(f"no bars for {session}")
    return _public(rows[-1], inp, session)


def _fail_closed(session: str, reason: str) -> dict:
    return {"schema": SCHEMA, "session": session, "asof": None, "state_unknown": True,
            "router": {"state": F("UNKNOWN", "UNKNOWN: " + reason)}, "reason": reason, "notes": []}


CONTEXT_WINDOW_DAYS = 430        # PROVISIONAL - untested: calendar days read for the context axes (EMA warm-up of 50 + the 20-bar median)
CONTEXT_NOTE = "conditioning axis, not a gate"


def market_context(session: str) -> dict:
    """Context lines on MARKET (2026-11-08, brief P3 item 5): MBI_20_ratio, MBI_50_ratio, burst_4_5R_ratio, landry_pct and tandem_low_range_share,
    computed by the study's own functions (tools/research/alpha/r3c.market_axes / stock_axes) over the trailing ~14 months only, on the study's
    universe (EQ/BE, non-ETF, 20-bar median turnover >= Rs 5 Cr). Every value is a conditioning axis: no gate anywhere reads it.
    A failure returns status NOT-COVERED with the reason and no numbers (never a default)."""
    out = dict(session=session, status="OK", note=CONTEXT_NOTE, axes={})
    try:
        import pandas as pd   # noqa: E402
        research = os.path.join(ROOT, "tools", "research")   # package `alpha` (its modules use relative imports)
        if research not in sys.path:
            sys.path.insert(0, research)
        from alpha import data as ADATA   # noqa: E402  research loaders (tools/research/alpha/data.py)
        from alpha import r3c as R3C      # noqa: E402  the study's axis functions
        start = (dt.date.fromisoformat(session) - dt.timedelta(days=CONTEXT_WINDOW_DAYS)).isoformat()
        df = ADATA.adjust_frame(ADATA.read_range(start, session))
        if df.empty:
            raise ValueError("no bhavcopy rows in the context window")
        md = ADATA.MarketData.from_frame(df)
        if session not in md.day:
            raise ValueError(f"session {session} is not in the bhavcopy store")
        excluded = ADATA.load_etf_symbols()
        mk = R3C.market_axes(md, excluded=excluded)
        last = mk.loc[session]

        def num(name):
            v = last.get(name)
            try:
                f = float(v)
            except (TypeError, ValueError):
                return None
            return round(f, 4) if f == f else None

        out["axes"] = {"MBI_20_ratio": num("MBI_20_ratio"), "MBI_50_ratio": num("MBI_50_ratio"),
                       "burst_4_5R_ratio": num("burst_4_5R_ratio"), "landry_pct": num("landry_pct")}
        day = md.day[session]
        liq_n = tandem_n = 0
        _dl = sorted(md.day, key=md.day.get)
        for sym, rec in md.S.items():
            if sym in excluded or not len(rec["i"]) or int(rec["i"][-1]) != day:
                continue
            turn = pd.Series(SS.roll_stat(rec["turnover_cr"], SS.special_flags([_dl[j] for j in rec["i"]]), 20, 20, "median")).ffill().iloc[-1]
            if not (turn >= 5) or str(rec["series"][-1]) not in ("EQ", "BE"):
                continue
            ax = R3C.stock_axes(rec)
            tl = ax["tandem_low_range"].iloc[-1]
            if tl is True or tl == True:   # noqa: E712 - object column holds True / False / NOT-COVERED
                tandem_n += 1
                liq_n += 1
            elif tl == False:              # noqa: E712
                liq_n += 1
        out["axes"]["tandem_low_range_share"] = round(tandem_n / liq_n, 4) if liq_n else None
        out["liquid_names"] = liq_n
        if liq_n == 0:
            out["status"] = "NOT-COVERED"; out["reason"] = "no liquid names with a complete 20-bar turnover window on the session"
        for k, v in out["axes"].items():
            if v is None:
                out.setdefault("not_covered", []).append(k)
    except Exception as e:  # noqa: BLE001 - the context lines are optional; the rest of MARKET still builds
        out["status"] = "NOT-COVERED"
        out["reason"] = f"{type(e).__name__}: {e}"
        out["axes"] = {k: None for k in ("MBI_20_ratio", "MBI_50_ratio", "burst_4_5R_ratio", "landry_pct", "tandem_low_range_share")}
    return out


def mood_blocks(session: str) -> dict:
    """DATA_POLY_LAYER_2 (2026-11-08): transitions (mood duration), absorption (herd), vol and stop_trust, all as-of `session`.
    The regime_dynamics functions are imported here (not at module top): regime_dynamics imports this module.
    A block that cannot be computed is null with a reason; nothing is defaulted."""
    out = {}
    try:
        import regime_dynamics as RD   # noqa: E402  (lazy: regime_dynamics imports market_state)
    except Exception as e:  # noqa: BLE001
        why = f"regime_dynamics import failed: {type(e).__name__}: {e}"
        return {"transitions": dict(state=None, asof=session, not_covered=why),
                "absorption": dict(asof=session, not_covered=why),
                "vol": dict(asof=session, not_covered=why), "stop_trust": dict(asof=session, not_covered=why)}
    try:
        out["transitions"] = RD.transitions_at(session)
    except Exception as e:  # noqa: BLE001
        out["transitions"] = dict(state=None, asof=session, not_covered=f"{type(e).__name__}: {e}")
    try:
        out["absorption"] = RD.absorption_at(session)
    except Exception as e:  # noqa: BLE001
        out["absorption"] = dict(asof=session, not_covered=f"{type(e).__name__}: {e}")
    # GARCH axis: web/tools/garch_vol_axis.py does not exist; the reconciliation (section 4) defers it until the study shows lift.
    # Stamping a value here would be look-ahead, so the block is null by design until the module is built as-of.
    if os.path.exists(os.path.join(H, "garch_vol_axis.py")):
        out["vol"] = dict(garch_qml_vol_pct_rank=None, garch_dryup_ratio=None, stop_buffer_mult=None, asof=session,
                          not_covered="garch_vol_axis.py present but its as-of refit is not wired into this block yet")
    else:
        out["vol"] = dict(garch_qml_vol_pct_rank=None, garch_dryup_ratio=None, stop_buffer_mult=None, asof=session,
                          not_covered="GARCH axis not built as-of (web/tools/garch_vol_axis.py absent; reconciliation section 4: DEFER)")
    # stop-trust: no definition exists in tools, web/tools or design/data (grep 2026-11-08; the only mention is a registry note)
    out["stop_trust"] = dict(band_active=None, asof=session,
                             not_covered="no stop-trust research defined (grep of tools, web/tools, design/data: registry note only)")
    return out


def build(session: str, *, inp: Optional[Inputs] = None, out_json: str = PATH_OUT, hist_dir: str = DIR_HIST,
          write: bool = True) -> dict:
    try:
        payload = state_at(session, inp)
    except (RG.RegimeInputError, KeyError, ValueError, OSError) as e:
        payload = _fail_closed(session, f"{type(e).__name__}: {e}")
    payload["market_context"] = market_context(session)
    payload.update(mood_blocks(session))
    payload["built_at"] = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).isoformat()
    if write:
        for path in ([out_json] + [os.path.join(hist_dir, f"{session}.json")]):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, indent=1, ensure_ascii=False)
            atomic_io.replace_with_retry(tmp, path)
    return payload


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="PE_STATE: market-state vector + 2-state router for one session.")
    ap.add_argument("--session", required=True, help="YYYY-MM-DD")
    ap.add_argument("--out", default=PATH_OUT)
    ap.add_argument("--hist-dir", default=DIR_HIST)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    payload = build(a.session, out_json=a.out, hist_dir=a.hist_dir, write=not a.dry_run)
    print(f"[market_state] session={a.session} state={payload.get('router', {}).get('state', {}).get('value')} "
          f"phase={payload.get('phase', {}).get('value')}")
    return 0 if not payload.get("state_unknown") else 1


if __name__ == "__main__":
    sys.exit(main())

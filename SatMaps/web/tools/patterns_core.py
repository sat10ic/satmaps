#!/usr/bin/env python3
"""Daily patterns (19 Nov 2026): seven fixed patterns in the daily file, one definition used by the study and by the nightly list.
Registration: design/DAILY_PATTERNS_PREREG_2026-11-19.md. A noticing layer, close to close, no cost: not a trade rule.
  universe(P, t, fund)  the stocks looked at on evening t (edge hunt F's liquid definition)
  flags(P, t)           {code: (is the pattern there tonight, the measure that triggered it)} for every stock
  forward(P, t)         what prices did from the next open: return to the close 5 / 10 / 20 sessions on, any close 10% up, any 10% down
"""
import numpy as np

PATTERNS = {"A1": "Quiet accumulation", "A2": "More volume on up days", "A3": "Bigger tickets", "L1": "Liquidity building", "T1": "Trend forming",
            "T2": "New three-month high on heavy delivery", "S1": "Dry, then a surge"}
PLAIN = {"A1": "far more shares taken into delivery than usual over 10 sessions, while the price barely moved",
         "A2": "over 20 sessions, much more volume on up days than on down days, before any big rise",
         "A3": "the typical trade has become much bigger than it was",
         "L1": "the money traded in it has doubled against the months before",
         "T1": "closed above its 50-session average for the first time in 30+ sessions, on more volume",
         "T2": "a new three-month closing high with twice the usual delivery",
         "S1": "volume dried up, then a day of heavy volume closing strongly"}
MEASURE = {"A1": "10-session delivery against usual", "A2": "up-day volume against down-day volume", "A3": "trade size against usual", "L1": "turnover against the months before",
           "T1": "today's volume against usual", "T2": "today's delivery against usual", "S1": "today's volume against usual"}
NEEDS = {"A1": "DQ", "A3": "NT", "T2": "DQ"}          # patterns that need delivery or trade-count data
LEAD = 252                                            # sessions of history a stock needs before it is looked at
GAP = 20                                              # a stock counts again for a pattern only after this many sessions without it
LIQ_FLOOR, PRICE_FLOOR = 500.0, 20.0                  # Rs lakh a day (Rs 5 crore), Rs


def universe(P, t, fund):
    with np.errstate(all="ignore"):
        med = np.nanmedian(P.TO[t - 19:t + 1], axis=0); hist = np.isfinite(P.AC[t - 251:t + 1]).sum(axis=0) >= 240; flat = np.nanmedian(P.rng[t - 249:t + 1], axis=0) < 0.4
        return (med >= LIQ_FLOOR) & (P.C[t] >= PRICE_FLOOR) & hist & np.isfinite(P.AC[t]) & ~fund & ~flat


def _ma(x, t, n): return np.nanmean(x[t - n + 1:t + 1], axis=0)


def flags(P, t):
    AC, V, TO, DQ, NT = P.AC, P.V, P.TO, P.DQ, P.NT; out = {}
    with np.errstate(all="ignore"):
        ma50 = _ma(AC, t, 50); above50 = AC[t] > ma50; ch10 = AC[t] / AC[t - 10] - 1; ch20 = AC[t] / AC[t - 20] - 1; v50 = np.nanmean(V[t - 50:t], axis=0)
        # A1 quiet accumulation
        d10 = np.nansum(DQ[t - 9:t + 1], axis=0); base = np.nansum(DQ[t - 59:t - 9], axis=0) / 5.0; ok = (np.isfinite(DQ[t - 9:t + 1]).sum(axis=0) >= 8) & (np.isfinite(DQ[t - 59:t - 9]).sum(axis=0) >= 40) & (base > 0)
        r = np.where(ok, d10 / base, np.nan); out["A1"] = ((r >= 1.5) & (ch10 >= -0.03) & (ch10 <= 0.08) & above50, r)
        # A2 more volume on up days
        ret = AC[t - 19:t + 1] / AC[t - 20:t] - 1; vv = V[t - 19:t + 1]; upv = np.nansum(np.where(ret > 0, vv, 0.0), axis=0); dnv = np.nansum(np.where(ret < 0, vv, 0.0), axis=0); nd = (ret < 0).sum(axis=0)
        r = np.where(dnv > 0, upv / dnv, np.nan); out["A2"] = ((r >= 1.8) & (nd >= 6) & (ch20 <= 0.15) & above50, r)
        # A3 bigger tickets
        tk = TO / NT; m10 = np.nanmedian(tk[t - 9:t + 1], axis=0); m50 = np.nanmedian(tk[t - 59:t - 9], axis=0); ok = (np.isfinite(tk[t - 9:t + 1]).sum(axis=0) >= 8) & (np.isfinite(tk[t - 59:t - 9]).sum(axis=0) >= 40)
        r = np.where(ok & (m50 > 0), m10 / m50, np.nan); out["A3"] = ((r >= 1.4) & (ch10 >= -0.03), r)
        # L1 liquidity building
        m20 = np.nanmedian(TO[t - 19:t + 1], axis=0); m100 = np.nanmedian(TO[t - 119:t - 19], axis=0); r = np.where(m100 > 0, m20 / m100, np.nan); out["L1"] = ((r >= 2.0) & above50, r)
        # T1 trend forming
        below = np.ones(AC.shape[1], bool)
        for s in range(t - 30, t): below &= AC[s] <= _ma(AC, s, 50)
        r = V[t] / v50; out["T1"] = (above50 & below & (_ma(AC, t, 20) > _ma(AC, t - 5, 20)) & (r >= 1.5), r)
        # T2 new three-month high on heavy delivery
        hi63 = AC[t] >= np.nanmax(AC[t - 62:t + 1], axis=0); d20 = np.nanmean(DQ[t - 20:t], axis=0); r = np.where(d20 > 0, DQ[t] / d20, np.nan); out["T2"] = (hi63 & (r >= 2.0), r)
        # S1 dry, then a surge
        v10 = np.nanmean(V[t - 10:t], axis=0); r = V[t] / v50; span = P.AH[t] - P.AL[t]; top = np.where(span > 0, (AC[t] - P.AL[t]) / span, np.nan)
        out["S1"] = ((v10 <= 0.6 * v50) & (r >= 2.5) & (AC[t] / AC[t - 1] - 1 >= 0.03) & (top >= 2 / 3), r)
    return {k: (np.nan_to_num(f.astype(float), nan=0.0).astype(bool) & np.isfinite(m), m) for k, (f, m) in out.items()}


def forward(P, t, h=20):
    """from the open of t+1; None when the store ends before t+h"""
    e = t + 1
    if e + h > P.T: return None
    with np.errstate(all="ignore"):
        o = P.AO[e]; path = P.AC[e:e + h] / o - 1
        r5, r10, r20 = path[4], path[9], path[h - 1]; ok = np.isfinite(o) & np.isfinite(r20) & (P.AH[e] != P.AL[e])
        up10 = np.nanmax(np.where(np.isfinite(path), path, -np.inf), axis=0) >= 0.10; dn10 = np.nanmin(np.where(np.isfinite(path), path, np.inf), axis=0) <= -0.10
    return {"ok": ok, "r5": r5, "r10": r10, "r20": r20, "up10": up10, "dn10": dn10}

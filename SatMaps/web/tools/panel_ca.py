#!/usr/bin/env python3
"""Price loader that estimates the share ratio on bonus and split days (18 Nov 2026; design/EDGE_HUNT_D_PREREG_2026-11-18.md, part 0).

stalk_core.load_panel treats a day more than 25% away from NSE's unadjusted previous close as a corporate action and carries the adjusted
price across it unchanged, i.e. it assumes the stock did not move that day (found 17 Nov 2026: CUPID, 4:1 bonus on 2026-03-09, raw
402.2 -> 91.6; the chain used 4.391 where the share ratio is 5, and a trade was closed by the false gap). This loader estimates the ratio:

    q = previous printed raw close / the day's raw open
    r = the member of RATIOS nearest q in log terms, accepted when the open is within TOL of (previous close / r)
    the day's return = close / (previous close / r) - 1, and the chain uses it

A stock on the futures-and-options list has no daily price limit, so a real fall beyond 25% can happen there (IEX 2025-07-24,
POLICYBZR 2026-09-24): for those stocks an accepted ratio of 1.5 or less on a day that traded 5x or more of its 20-session median value is read
as a real fall and the day keeps its raw return (the old rule wiped such a crash to a flat day; a bonus day trades about its usual
value: MOTHERSON 2025-07-18 0.9x, against 15x to 17x on the three crashes). The list is the 8 Nov 2026 snapshot (design/data/feeds/fno_symbols.jsonl): a
whole-store label, stated as such. Days with a rise beyond 25% (consolidations, relisting prints) and days where no ratio is accepted
stay as before (flat).
Everything else is panel_fixed's (the chain carried across missing sessions). The originals of panel_fixed stay on the panel as
AC_pf, AO_pf, AH_pf, AL_pf; P.ca_days lists every corporate-action day with what was done. No look-ahead of its own: a day's ratio uses
that day's open and the previous printed close only.
Frozen paper ledgers keep the loader they were frozen with; this one is for new studies.
Test: python3 web/tools/test_panel_ca.py
"""
import numpy as np
import panel_fixed

import json
from pathlib import Path
RATIOS = (1.1, 1.2, 1.25, 4 / 3, 1.5, 5 / 3, 2, 2.5, 3, 4, 5, 6, 8, 10, 20)
TOL = 0.12
FNO_REAL_MAX = 1.5
FNO_REAL_TURNOVER = 5.0
FNO_FILE = Path(__file__).resolve().parents[2] / "design" / "data" / "feeds" / "fno_symbols.jsonl"


def fno_symbols():
    try: return {json.loads(l)["symbol"] for l in FNO_FILE.read_text(encoding="utf-8").splitlines() if l.strip()}
    except FileNotFoundError: return set()


def infer_ratio(prev_close, open_):
    """(ratio, accepted) for one corporate-action day with a fall beyond 25%"""
    if not (np.isfinite(prev_close) and np.isfinite(open_)) or prev_close <= 0 or open_ <= 0: return None, False
    q = prev_close / open_; r = min(RATIOS, key=lambda x: abs(np.log(q / x)))
    return r, bool(abs(open_ / (prev_close / r) - 1) <= TOL)


def rechain(C, RET, CA):
    """panel_fixed.fix_chain's backward chain (carried across missing sessions) for given returns and corporate-action flags"""
    T, N = C.shape; AC = np.full((T, N), np.nan); nAC, nRET, nCA = C[-1].copy(), RET[-1].copy(), CA[-1].copy(); AC[-1] = C[-1]
    with np.errstate(invalid="ignore", divide="ignore"):
        for t in range(T - 2, -1, -1):
            fin = np.isfinite(C[t]); nxt = np.where(nCA, nAC, nAC / (1 + nRET))
            AC[t] = np.where(fin, np.where(np.isfinite(nxt), nxt, C[t]), np.nan)
            nAC = np.where(fin, AC[t], nAC); nRET = np.where(fin, RET[t], nRET); nCA = np.where(fin, CA[t], nCA)
    return AC


def apply_ratios(P, resolve=True):
    C, O = P.C, P.O; T, N = C.shape; RET = P.RET.copy(); CA = P.CA.copy(); days = []; fno = fno_symbols()
    for t, j in zip(*np.nonzero(P.CA)):
        k = t - 1
        while k >= 0 and not np.isfinite(C[k, j]): k -= 1
        prev = C[k, j] if k >= 0 else np.nan; row = {"date": str(P.dates[t]), "sym": P.syms[j], "prev_close": None if not np.isfinite(prev) else float(prev), "open": float(O[t, j]), "close": float(C[t, j])}
        if np.isfinite(prev) and C[t, j] / prev - 1 < -0.25:
            r, ok = infer_ratio(prev, O[t, j]); row.update(ratio=None if r is None else round(float(r), 4), accepted=ok)
            med = np.nanmedian(P.TO[max(0, t - 20):t, j]) if t > 0 else np.nan; busy = bool(np.isfinite(med) and med > 0 and P.TO[t, j] >= FNO_REAL_TURNOVER * med)
            if ok and resolve and r <= FNO_REAL_MAX + 1e-9 and P.syms[j] in fno and busy:
                RET[t, j] = C[t, j] / prev - 1; CA[t, j] = False; row.update(ratio=None, accepted=False, real_fall=True, day_return_pct=round(float(100 * RET[t, j]), 2))
            elif ok and resolve:
                RET[t, j] = C[t, j] / (prev / r) - 1; CA[t, j] = False; row["day_return_pct"] = round(float(100 * RET[t, j]), 2)
        else: row.update(ratio=None, accepted=False, why="a rise beyond 25% or no previous print")
        days.append(row)
    AC = rechain(C, RET, CA)
    with np.errstate(invalid="ignore", divide="ignore"):
        F = AC / C
        P.AC_pf, P.AO_pf, P.AH_pf, P.AL_pf = P.AC, P.AO, P.AH, P.AL
        P.AC, P.AO, P.AH, P.AL = AC, P.O * F, P.Hh * F, P.L * F; P.lnc = np.log(AC)
    P.RET_pf, P.CA_pf = P.RET, P.CA; P.RET, P.CA = RET, CA; P.ca_days = days; P.ca_resolved = True
    return P


def load_panel():
    """panel_fixed.load_panel with bonus / split days resolved (same environment knobs: BHAV, STALK_SINCE, STALK_UNTIL)"""
    return apply_ratios(panel_fixed.load_panel())

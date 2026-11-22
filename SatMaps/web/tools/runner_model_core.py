#!/usr/bin/env python3
"""Shared core of the combination runner model (22 Nov 2026): edge hunt O / O2's 38 measures for one evening, and the own-unit runner outcome.
A copy of tools/research/edge_hunt_o.py's feature block (that file is frozen and is not imported, so the core cannot drift if it is ever edited);
test_runner_model_core.py checks the matrix equals edge_hunt_o.py's block, copied verbatim into the test, on evenings of 2025-2026.
Used by web/tools/freeze_runner_model.py (trains the frozen model once) and web/tools/paper_combo_lane.py (the nightly COMBO_FORWARD_LANE step).
Registration: design/COMBO_FORWARD_LANE_PREREG_2026-11-22.md. Changing this file changes its md5, and the nightly step then refuses to run."""
import numpy as np
from pathlib import Path
import sys
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))

LONG, STEP, SEED = 60, 3, 20261122                     # edge hunt O: 60-session outcome, every third evening, seed
UP_USUAL, DN_USUAL = 6.0, -3.0                         # O2: +6 usual daily moves before -3
MODEL_PARAMS = dict(max_depth=4, learning_rate=0.05, max_iter=300, min_samples_leaf=200, l2_regularization=1.0, random_state=SEED)
NAMES = {"liq": "money traded a day (20-session middle, log)", "liq_chg": "money traded against the 100 sessions before", "price": "price (log)",
         "gap": "today's opening gap, in usual moves", "gap_max20": "largest opening gap in 20 sessions (%)", "gap_n20": "opening gaps over 3% in 20 sessions", "closed_up": "closed above its open today",
         "move": "today's move, in usual moves", "clv": "where it closed in today's range", "vol_x": "volume against its 50-session mean", "c_vs_avg": "close against the day's average traded price (%)",
         "deliv10": "delivery over 10 sessions against the 50 before", "updown": "volume on up days against down days (20 sessions)", "ticket": "trade size over 10 sessions against the 50 before", "deliv_today": "today's delivery against 20 sessions",
         "deliv_share": "delivered share of volume", "above_avg10": "share of last 10 sessions closing above the day's average price",
         "rk21": "21-session rise, rank", "rk63": "63-session rise, rank", "rk126": "126-session rise, rank", "rkyear": "rise over the year to a month ago, rank", "under_high": "distance under its 250-session high (%)",
         "vs20": "distance from its 20-session average (%)", "vs50": "distance from its 50-session average (%)", "vs200": "distance from its 200-session average (%)",
         "usual": "usual daily move (%)", "contract": "last 5 sessions' range against the last 60", "span3": "last 3 sessions' span, in usual moves",
         "g_rank": "its group's 63-session rise, rank among groups", "g_breadth": "share of its group above the 50-session average", "g_high": "its group's ratio to the market at a 63-session high",
         "m_breadth": "market: share of stocks above their 50-session average", "m_b5": "market: that share's change over 5 sessions", "m_b20": "market: that share's change over 20 sessions", "m_since": "market: sessions since a washout (capped at 60)",
         "m_ret20": "market: 20-session move (%)", "m_highs": "market: share of stocks at a 250-session high", "m_spread": "market: how spread out stocks' 20-session moves are"}
FEATS = list(NAMES)


def pct_rank(v, m):
    out = np.full(v.shape, np.nan); ok = m & np.isfinite(v)
    if ok.sum() > 1: order = np.argsort(np.argsort(v[ok])); out[ok] = 100.0 * order / (ok.sum() - 1)
    return out


def fund_mask(P):
    """edge_hunt_o.py's fund mask: asym_core.fund_symbol_mask, or edge hunt F's cached fund flags if that fails. Returns (mask, which path)"""
    import asym_core as A
    try: return A.fund_symbol_mask(P), "asym_core.fund_symbol_mask"
    except Exception:
        sys.path.insert(0, str(H.parents[1] / "tools" / "research")); import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        return np.array([str(s) in fs for s in P.syms]), "edge_hunt_f cached fund flags"


def context(P):
    """the panel-wide series edge_hunt_o.py builds before its evening loop (market and group lines, breadth, universe); cached on P"""
    if getattr(P, "_RMC_CTX", None) is not None: return P._RMC_CTX
    import patterns_core as PC
    T, N = P.T, P.N; AC, AO, C, TO, AV, NT = P.AC, P.AO, P.C, P.TO, P.AV, P.NT; th = np.asarray(P.th); fund, fund_src = fund_mask(P)
    groups = sorted(set(th.tolist())); gi = {g: k for k, g in enumerate(groups)}; gcol = np.array([gi[g] for g in th.tolist()]); G = len(groups); mkt = np.ones(T); grp = np.ones((T, G)); grp_ok = np.zeros((T, G), bool)
    with np.errstate(all="ignore"):
        GAPM = np.full((T, N), np.nan); GAPM[1:] = AO[1:] / AC[:-1] - 1; ABOVE = (C > AV).astype(float); ABOVE[~(np.isfinite(C) & np.isfinite(AV))] = np.nan; TK = TO / NT
        for t in range(21, T):
            med = np.nanmedian(TO[t - 20:t], axis=0); r = AC[t] / AC[t - 1] - 1; m = np.isfinite(r) & (med >= PC.LIQ_FLOOR) & (C[t - 1] >= PC.PRICE_FLOOR) & ~fund
            mkt[t] = mkt[t - 1] * (1 + (float(np.mean(r[m])) if m.any() else 0.0)); sums = np.bincount(gcol[m], weights=r[m], minlength=G); cnts = np.bincount(gcol[m], minlength=G); has = cnts >= 5
            grp[t] = grp[t - 1] * (1 + np.where(has, sums / np.maximum(1, cnts), 0.0)); grp_ok[t] = has
    gratio = grp / mkt[:, None]; breadth = np.full(T, np.nan); U = {}
    for t in range(PC.LEAD, T):
        u = PC.universe(P, t, fund); U[t] = u
        with np.errstate(all="ignore"): breadth[t] = 100 * float(np.mean((AC[t] > np.nanmean(AC[t - 49:t + 1], axis=0))[u])) if u.any() else np.nan
    P._RMC_CTX = {"fund": fund, "fund_source": fund_src, "gcol": gcol, "G": G, "mkt": mkt, "grp_ok": grp_ok, "gratio": gratio, "breadth": breadth, "U": U, "GAPM": GAPM, "ABOVE": ABOVE, "TK": TK, "first_evening": PC.LEAD + 5 + 61}
    return P._RMC_CTX


def measures(P, t):
    """THE function: the 38 measures (FEATS order) of every stock on evening t, exactly as edge_hunt_o.py computes them.
    Returns (M, u): M is N x 38 float32 with NaN where a measure is not finite; u is the evening's universe mask (patterns_core.universe)."""
    X_ = context(P); N = P.N; AC, AO, AH, AL, C, V, TO, DQ, AV, RG = P.AC, P.AO, P.AH, P.AL, P.C, P.V, P.TO, P.DQ, P.AV, P.rng
    gcol, G, mkt, grp_ok, gratio, breadth, GAPM, ABOVE, TK = (X_[k] for k in ("gcol", "G", "mkt", "grp_ok", "gratio", "breadth", "GAPM", "ABOVE", "TK")); u = X_["U"][t]
    with np.errstate(all="ignore"):
        usual = np.nanmean(RG[t - 19:t + 1], axis=0); to20 = np.nanmedian(TO[t - 19:t + 1], axis=0); to100 = np.nanmedian(TO[t - 119:t - 19], axis=0)
        g20 = GAPM[t - 19:t + 1]; span = AH[t] - AL[t]; ret1 = AC[t] / AC[t - 1] - 1
        d10 = np.nansum(DQ[t - 9:t + 1], axis=0); d50 = np.nansum(DQ[t - 59:t - 9], axis=0) / 5.0
        rr = AC[t - 19:t + 1] / AC[t - 20:t] - 1; vv = V[t - 19:t + 1]; upv = np.nansum(np.where(rr > 0, vv, 0.0), axis=0); dnv = np.nansum(np.where(rr < 0, vv, 0.0), axis=0)
        ma20 = np.nanmean(AC[t - 19:t + 1], axis=0); ma50 = np.nanmean(AC[t - 49:t + 1], axis=0); ma200 = np.nanmean(AC[t - 199:t + 1], axis=0); hi250 = np.nanmax(AC[t - 249:t + 1], axis=0)
        r21, r63, r126, ryear = AC[t] / AC[t - 21] - 1, AC[t] / AC[t - 63] - 1, AC[t] / AC[t - 126] - 1, AC[t - 21] / AC[t - 252] - 1
        gm = u & np.isfinite(r63); gs = np.bincount(gcol[gm], weights=r63[gm], minlength=G); gc = np.bincount(gcol[gm], minlength=G); gmean = np.where(gc >= 5, gs / np.maximum(1, gc), np.nan)
        grank = pct_rank(gmean, np.isfinite(gmean)); ab = (AC[t] > ma50) & u; gb = np.bincount(gcol[u], weights=ab[u].astype(float), minlength=G) / np.maximum(1, np.bincount(gcol[u], minlength=G))
        ghigh = grp_ok[t] & (gratio[t] >= np.max(gratio[t - 62:t + 1], axis=0))
        w = breadth[t - 59:t + 1]; since = float(len(w) - 1 - np.max(np.nonzero(w < 20)[0])) if (w < 20).any() else 60.0
        f = {"liq": np.log10(to20), "liq_chg": to20 / to100, "price": np.log10(C[t]),
             "gap": 100 * GAPM[t] / usual, "gap_max20": 100 * np.nanmax(g20, axis=0), "gap_n20": np.nansum(g20 > 0.03, axis=0).astype(float), "closed_up": (AC[t] > AO[t]).astype(float),
             "move": 100 * ret1 / usual, "clv": np.where(span > 0, (AC[t] - AL[t]) / span, np.nan), "vol_x": V[t] / np.nanmean(V[t - 50:t], axis=0), "c_vs_avg": 100 * (C[t] / AV[t] - 1),
             "deliv10": np.where(d50 > 0, d10 / d50, np.nan), "updown": np.where(dnv > 0, upv / dnv, np.nan), "ticket": np.nanmedian(TK[t - 9:t + 1], axis=0) / np.nanmedian(TK[t - 59:t - 9], axis=0),
             "deliv_today": DQ[t] / np.nanmean(DQ[t - 20:t], axis=0), "deliv_share": DQ[t] / V[t], "above_avg10": np.nanmean(ABOVE[t - 9:t + 1], axis=0),
             "rk21": pct_rank(r21, u), "rk63": pct_rank(r63, u), "rk126": pct_rank(r126, u), "rkyear": pct_rank(ryear, u), "under_high": 100 * (AC[t] / hi250 - 1),
             "vs20": 100 * (AC[t] / ma20 - 1), "vs50": 100 * (AC[t] / ma50 - 1), "vs200": 100 * (AC[t] / ma200 - 1),
             "usual": usual, "contract": np.nanmean(RG[t - 4:t + 1], axis=0) / np.nanmean(RG[t - 59:t + 1], axis=0), "span3": 100 * (np.nanmax(AH[t - 2:t + 1], axis=0) - np.nanmin(AL[t - 2:t + 1], axis=0)) / AC[t] / usual,
             "g_rank": grank[gcol], "g_breadth": gb[gcol], "g_high": ghigh[gcol].astype(float),
             "m_breadth": np.full(N, breadth[t]), "m_b5": np.full(N, breadth[t] - breadth[t - 5]), "m_b20": np.full(N, breadth[t] - breadth[t - 20]), "m_since": np.full(N, since),
             "m_ret20": np.full(N, 100 * (mkt[t] / mkt[t - 20] - 1)), "m_highs": np.full(N, 100 * float(np.mean((AC[t] >= hi250)[u]))), "m_spread": np.full(N, 100 * float(np.nanstd(r21[u])))}
        M = np.column_stack([np.where(np.isfinite(f[k]), f[k], np.nan) for k in FEATS]).astype(np.float32)
    return M, u


def own_outcome(ratios, usual):
    """the own-unit runner outcome along one path. ratios: close / entry open for the sessions from the entry day on (the entry day's close first; NaN = no close
    that session), at most LONG of them; usual: the usual daily move (%) on the pick evening.
    Returns ("runner" | "fell first", index of the deciding session) on the first close that reaches a level, ("neither", LONG - 1) when LONG sessions
    passed without one, or (None, None) while the path is shorter than LONG and undecided. A close that reaches both levels (only possible when
    usual is 0) counts as "fell first": the loss is taken first. edge_hunt_o.py's runner flag is (outcome == "runner") on a complete path."""
    r = np.asarray(ratios, float)[:LONG]; up = UP_USUAL * usual / 100; dn = DN_USUAL * usual / 100
    for k, x in enumerate(r - 1):
        if not np.isfinite(x): continue
        if x <= dn: return "fell first", k
        if x >= up: return "runner", k
    return ("neither", LONG - 1) if r.size >= LONG else (None, None)


def own_flags(path, usual0):
    """edge_hunt_o.py's vectorised runner / fell flags (own=True) for an evening: path is LONG x N of close / entry open - 1"""
    upt = UP_USUAL * usual0 / 100; dnt = DN_USUAL * usual0 / 100
    pu = np.where(np.isfinite(path), path, -np.inf) >= upt; pd_ = np.where(np.isfinite(path), path, np.inf) <= dnt
    iu = np.where(pu.any(axis=0), pu.argmax(axis=0), 10 ** 6); idn = np.where(pd_.any(axis=0), pd_.argmax(axis=0), 10 ** 6)
    return iu < idn, idn < iu


def training_rows(P):
    """edge hunt O2's rows on panel P: its evening grid (every STEP-th evening from context's first evening while a LONG-session outcome is
    complete), its row filter (universe, a next open, the next bar not locked, a LONG-th close), the measures and own-unit flags.
    Returns X (float32), Y (runner, int), FELL (bool), TT (evening index)"""
    X_ = context(P); T = P.T; AO, AC, AH, AL, RG = P.AO, P.AC, P.AH, P.AL, P.rng; X, Y, FELL, TT = [], [], [], []
    for t in range(X_["first_evening"], T - 1 - LONG, STEP):
        u = X_["U"][t]; e = t + 1
        with np.errstate(all="ignore"):
            o = AO[e]; path = AC[e:e + LONG] / o - 1; good = u & np.isfinite(o) & (AH[e] != AL[e]) & np.isfinite(path[LONG - 1])
            if good.sum() < 200: continue
            runner, fell = own_flags(path, np.nanmean(RG[t - 19:t + 1], axis=0))
        M, _ = measures(P, t); idx = np.nonzero(good)[0]
        X.append(M[idx]); Y.append(runner[idx]); FELL.append(fell[idx]); TT.append(np.full(idx.size, t))
    return np.vstack(X), np.concatenate(Y).astype(int), np.concatenate(FELL), np.concatenate(TT)

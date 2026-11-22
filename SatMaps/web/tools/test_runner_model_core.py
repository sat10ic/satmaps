#!/usr/bin/env python3
"""Proof that web/tools/runner_model_core.py computes edge hunt O2's rows exactly (22 Nov 2026).
The reference below is tools/research/edge_hunt_o.py's feature block COPIED VERBATIM (its NAMES / FEATS, pct_rank and lines 45-94; edge_hunt_o.py is frozen and is not
imported or edited). Two lines differ from the original, both marked: line 44's array unpacking takes the panel passed in instead of loading it,
and the evening loop is filtered to the years asked for. The test then checks, on every O2-grid evening of those years in the store:
the core's 38-measure matrix equals the reference (bit for bit, NaN in the same cells), the runner / fell flags and evenings are the same,
and own_outcome (the lane's per-row rule) agrees with the vectorised flags on every row. Plus hand-made paths for own_outcome.
Usage, from SatMaps/: BHAV=<store> [STALK_SINCE=2024-01-01 STALK_UNTIL=2026-11-20] python3 web/tools/test_runner_model_core.py [--years 2025,2026]
(the store must reach the years asked for with 318 sessions before them and 61 after; without BHAV only the hand-made paths run)"""
import os, sys, warnings
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H)); sys.path.insert(0, str(H.parents[1] / "tools" / "research")); warnings.simplefilter("ignore")
import runner_model_core as R
ok = bad = 0
def check(c, msg, got=None):
    global ok, bad
    if c: ok += 1
    else: bad += 1; print("FAIL", msg, "" if got is None else got)

# ---- hand-made paths (usual move 2%: runner at +12%, fell at -6%)
o = R.own_outcome
check(o([1.01, 1.05, 1.121, 0.90], 2.0) == ("runner", 2), "a close at +12.1% is a runner on that session")
check(o([1.01, 0.94, 1.20], 2.0) == ("fell first", 1), "a close at -6% comes first: fell first")
check(o([0.80, 1.20], 2.0) == ("fell first", 0), "a gap through the lower level: fell first on that day's close")
check(o([1.0, 1.0], 0.0) == ("fell first", 0), "a close that reaches both levels (usual 0) counts as fell first")
check(o([np.nan, 1.13], 2.0) == ("runner", 1), "a session with no close is skipped")
check(o([1.0] * 59, 2.0) == (None, None), "59 sessions undecided: still open")
check(o([1.0] * 60, 2.0) == ("neither", 59), "60 sessions undecided: neither")
check(o([1.0] * 60 + [1.5], 2.0) == ("neither", 59), "a close after the 60th session does not count")
check(o([1.11999] * 60, 2.0)[0] == "neither" and o([1.12] * 60, 2.0)[0] == "runner", "the runner level is reached at exactly +6 usual moves")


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
FEATS = list(NAMES)   # NAMES and FEATS copied verbatim from edge_hunt_o.py (lines 14-25)


def pct_rank(v, m):
    out = np.full(v.shape, np.nan); ok = m & np.isfinite(v)
    if ok.sum() > 1: order = np.argsort(np.argsort(v[ok])); out[ok] = 100.0 * order / (ok.sum() - 1)
    return out   # copied verbatim from edge_hunt_o.py


def reference(P, LONG, STEP, own, UP, DN, WANT):
    import panel_ca, patterns_core as PC, asym_core as A
    dates = [str(d) for d in P.dates]; T, N = P.T, P.N; AC, AO, AH, AL, C, V, TO, DQ, NT, AV, RG = P.AC, P.AO, P.AH, P.AL, P.C, P.V, P.TO, P.DQ, P.NT, P.AV, P.rng; th = np.asarray(P.th)  # line 44 without the load
    try: fund = A.fund_symbol_mask(P)
    except Exception:
        import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        fund = np.array([str(s) in fs for s in P.syms])
    groups = sorted(set(th.tolist())); gi = {g: k for k, g in enumerate(groups)}; gcol = np.array([gi[g] for g in th.tolist()]); G = len(groups); mkt = np.ones(T); grp = np.ones((T, G)); grp_ok = np.zeros((T, G), bool)
    with np.errstate(all="ignore"):
        GAPM = np.full((T, N), np.nan); GAPM[1:] = AO[1:] / AC[:-1] - 1; ABOVE = (C > AV).astype(float); ABOVE[~(np.isfinite(C) & np.isfinite(AV))] = np.nan; TK = TO / NT
        for t in range(21, T):
            med = np.nanmedian(TO[t - 20:t], axis=0); r = AC[t] / AC[t - 1] - 1; m = np.isfinite(r) & (med >= PC.LIQ_FLOOR) & (C[t - 1] >= PC.PRICE_FLOOR) & ~fund
            mkt[t] = mkt[t - 1] * (1 + (float(np.mean(r[m])) if m.any() else 0.0)); sums = np.bincount(gcol[m], weights=r[m], minlength=G); cnts = np.bincount(gcol[m], minlength=G); has = cnts >= 5
            grp[t] = grp[t - 1] * (1 + np.where(has, sums / np.maximum(1, cnts), 0.0)); grp_ok[t] = has
    gratio = grp / mkt[:, None]; lo = PC.LEAD + 5; breadth = np.full(T, np.nan); U = {}
    for t in range(PC.LEAD, T):
        u = PC.universe(P, t, fund); U[t] = u
        with np.errstate(all="ignore"): breadth[t] = 100 * float(np.mean((AC[t] > np.nanmean(AC[t - 49:t + 1], axis=0))[u])) if u.any() else np.nan
    X, Y, FELL, X60, TT, ENTRY = [], [], [], [], [], []
    for t in [t for t in range(lo + 61, T - 1 - LONG, STEP) if WANT is None or dates[t][:4] in WANT]:  # the one changed line: evening filter
        u = U[t]; e = t + 1
        with np.errstate(all="ignore"):
            o = AO[e]; path = AC[e:e + LONG] / o - 1; good = u & np.isfinite(o) & (AH[e] != AL[e]) & np.isfinite(path[LONG - 1])
            if good.sum() < 200: continue
            usual0 = np.nanmean(RG[t - 19:t + 1], axis=0); upt = 6.0 * usual0 / 100 if own else UP; dnt = -3.0 * usual0 / 100 if own else DN
            pu = np.where(np.isfinite(path), path, -np.inf) >= upt; pd_ = np.where(np.isfinite(path), path, np.inf) <= dnt
            iu = np.where(pu.any(axis=0), pu.argmax(axis=0), 10 ** 6); idn = np.where(pd_.any(axis=0), pd_.argmax(axis=0), 10 ** 6); runner = iu < idn; fell = idn < iu
            x60 = 100 * (path[LONG - 1] - float(np.nanmean(path[LONG - 1][good])))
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
        idx = np.nonzero(good)[0]; M = np.column_stack([np.where(np.isfinite(f[k][idx]), f[k][idx], np.nan) for k in FEATS]).astype(np.float32)
        X.append(M); Y.append(runner[idx]); FELL.append(fell[idx]); X60.append(x60[idx]); TT.append(np.full(idx.size, t)); ENTRY.append(np.full(idx.size, int(dates[e][:4])))
    return X, Y, FELL, TT


if os.environ.get("BHAV"):
    import panel_ca
    years = tuple(sys.argv[sys.argv.index("--years") + 1].split(",")) if "--years" in sys.argv else ("2025", "2026")
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; print(f"store {dates[0]}..{dates[-1]} ({P.T} sessions), years {years}")
    X, Y, FELL, TT = reference(P, R.LONG, R.STEP, True, 0.30, -0.15, years)
    Xc, Yc, Fc, Tc = R.training_rows(P); keep = np.isin(Tc, [t for t in set(Tc.tolist()) if dates[t][:4] in years])
    Xc, Yc, Fc, Tc = Xc[keep], Yc[keep], Fc[keep], Tc[keep]
    ev = sorted({int(t[0]) for t in TT}); print("reference evenings:", len(ev), [dates[t] for t in ev[:3]], "...", [dates[t] for t in ev[-2:]])
    check(len(ev) >= 3 and {dates[t][:4] for t in ev} == set(years), "at least three evenings, in every year asked for", len(ev))
    check(sorted(set(Tc.tolist())) == ev, "the core's grid has the same evenings")
    for t, Mr in zip(ev, X):
        M, u = R.measures(P, t); e = t + 1
        with np.errstate(all="ignore"): good = u & np.isfinite(P.AO[e]) & (P.AH[e] != P.AL[e]) & np.isfinite(P.AC[e + R.LONG - 1] / P.AO[e])
        Mc = M[np.nonzero(good)[0]]
        check(Mc.shape == Mr.shape and Mc.dtype == Mr.dtype and np.array_equal(Mc, Mr, equal_nan=True), f"{dates[t]}: measures() equals edge_hunt_o.py's matrix bit for bit", (Mc.shape, Mr.shape))
    Xr = np.vstack(X); Yr = np.concatenate(Y).astype(int); Fr = np.concatenate(FELL)
    check(np.array_equal(Xr, Xc, equal_nan=True) and np.array_equal(Yr, Yc) and np.array_equal(Fr, Fc), "training_rows() equals the reference rows, runner and fell flags", (Xr.shape, Xc.shape))
    agree = n = 0
    for t in ev:
        e = t + 1; usual = np.nanmean(P.rng[t - 19:t + 1], axis=0); u = R.context(P)["U"][t]
        with np.errstate(all="ignore"): good = u & np.isfinite(P.AO[e]) & (P.AH[e] != P.AL[e]) & np.isfinite(P.AC[e + R.LONG - 1] / P.AO[e]); path = P.AC[e:e + R.LONG] / P.AO[e] - 1
        run, fell = R.own_flags(path, usual)
        for j in np.nonzero(good)[0]:
            w, _ = R.own_outcome(path[:, j] + 1, usual[j]); n += 1; agree += (w == "runner") == run[j] and (w == "fell first") == fell[j]
    check(agree == n, f"own_outcome agrees with the vectorised flags on every row ({agree} of {n})")
    print(f"rows compared: {len(Yr)} on {len(ev)} evenings; 38 measures each; runners {Yr.sum()}, fell first {int(Fr.sum())}")
else:
    print("BHAV not set: only the hand-made paths ran")
print(f"{ok} passed, {bad} failed"); sys.exit(1 if bad else 0)

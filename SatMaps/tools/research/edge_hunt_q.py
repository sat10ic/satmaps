#!/usr/bin/env python3
"""Edge hunt Q (22 Nov 2026): the tells before a short burst. A tree model given edge hunt O's 38 measures and 28 short-horizon ones together
(the last 1-3 sessions' shape, pivots, volume dry-up and expansion, weekday, the stock's own 10% days, results filings with exact times),
asked which stocks burst (a close 3 usual daily moves above the next open before a close 1.5 below, within 2, 3 or 5 sessions; and a 10% day
within 3 sessions), scored on years it has not seen against any stock, today's 20 biggest gainers and the 20 strongest over 63 sessions.
Registration: design/EDGE_HUNT_Q_PREREG_2026-11-22.md (md5 checked before anything runs). Edge hunt O's measures are copied unchanged.
Usage, from SatMaps/: BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_q.py [--dry]
Output: design/data/edge_hunt_q.json (and design/EDGE_HUNT_Q_2026-11-22.md with --render, from the saved numbers only)"""
import hashlib, json, os, sys, warnings
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
REG = ROOT / "design" / "EDGE_HUNT_Q_PREREG_2026-11-22.md"; REG_MD5 = "11dffe817eaf8983937d86b4d5f7faad"; OUT = ROOT / "design" / "data" / "edge_hunt_q.json"; MD = ROOT / "design" / "EDGE_HUNT_Q_2026-11-22.md"
FEEDS = ROOT / "design" / "data" / "feeds"; jl = lambda f: [json.loads(x) for x in open(FEEDS / f, encoding="utf-8") if x.strip()]
import edge_hunt_o as O
HMAX = 5; UPK, DNK = 3.0, 1.5; TOPN = 20; SEED = 20261122; YEARS = ("2023", "2024", "2025", "2026"); COST = 0.40; DRAWS = 2000; BLOCK = 10
INST = {"FPI", "MF", "INSURANCE"}
NEW = {"inside1": "today is an inside day", "inside3": "inside days in the last 3 sessions", "nr7": "today's range the smallest of 7 sessions",
       "rng_today": "today's range, in usual moves", "rng_3v10": "last 3 sessions' range against the 10 before", "clv3": "close position in the range, last 3 sessions",
       "move_1": "yesterday's move, in usual moves", "move_2": "the day before yesterday's move, in usual moves", "rng_ratio_1": "yesterday's range against today's",
       "oc_today": "today's close against its open, in usual moves", "gap_held": "today's low held at or above yesterday's close", "c_vs_hi1": "close against yesterday's high, in usual moves",
       "piv5": "close against the 5-session high before today, in usual moves", "piv10": "close against the 10-session high before today, in usual moves", "piv20": "close against the 20-session high before today, in usual moves",
       "up5": "of the last 5 sessions, how many closed higher", "ret5u": "5-session move, in usual moves", "vol_dry5": "volume of the 5 sessions before today against the 50 before (drying up)",
       "vol_3": "volume of the last 3 sessions against the 50 before (expanding)", "dow": "weekday of the next session (0 Monday)", "since10": "sessions since its own last 10% up day (capped 250)",
       "n10_60": "10% up days in the last 60 sessions", "res_new": "results public since today's open (2 after the close, 1 during the session)", "res_3": "results public in the 3 sessions before today",
       "res_since": "sessions since results were last public (capped 130)", "m_ret1": "market: today's move (%)", "m_ret5": "market: 5-session move (%)", "g_rk5": "its group's 5-session move, rank among groups"}
NAMES = {**O.NAMES, **NEW}; FEATS = list(NAMES); OUTS = {"b3": "burst within 3 sessions", "b2": "burst within 2 sessions", "b5": "burst within 5 sessions", "ten": "a 10% day within 3 sessions"}
HOLD = {"b3": 3, "b2": 3, "b5": 5, "ten": 3}
pct_rank = O.pct_rank


def bblock(a, b=None, rng=None):
    """mean (of a-b) with a 90% range, block bootstrap over consecutive test evenings"""
    a = np.asarray(a, float); d = a - (np.asarray(b, float) if b is not None else 0.0); n = len(d); nb = int(np.ceil(n / BLOCK))
    starts = rng.integers(0, max(1, n - BLOCK + 1), (DRAWS, nb)); idx = (starts[:, :, None] + np.arange(BLOCK)[None, None, :]).reshape(DRAWS, -1)[:, :n]; m = d[np.minimum(idx, n - 1)].mean(1)
    return [round(float(d.mean()), 3), round(float(np.percentile(m, 5)), 3), round(float(np.percentile(m, 95)), 3)]


def main(dry=False):
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, patterns_core as PC, asym_core as A
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.inspection import permutation_importance
    from sklearn.tree import DecisionTreeRegressor
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; di = {d: i for i, d in enumerate(dates)}; col = {str(s): j for j, s in enumerate(P.syms)}
    T, N = P.T, P.N; AC, AO, AH, AL, C, V, TO, DQ, NT, AV, RG, CIR = P.AC, P.AO, P.AH, P.AL, P.C, P.V, P.TO, P.DQ, P.NT, P.AV, P.rng, P.cir; th = np.asarray(P.th)
    try: fund = A.fund_symbol_mask(P); fund_from = "asym_core.fund_symbol_mask"
    except Exception:
        import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        fund = np.array([str(s) in fs for s in P.syms]); fund_from = "edge hunt F's fund list (the frozen screen failed)"
    # ---- market line, groups, breadth: edge hunt O's code unchanged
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
    # ---- results filings, timed as edge hunt J: (signal evening, evening before it was public)
    arr = np.array(dates); last_before = lambda day: int(np.searchsorted(arr, day)) - 1
    def when(day, hhmm):
        if day in di:
            i = di[day]
            return (i - 1, i - 1) if hhmm < "09:15" else (i, i - 1) if hhmm < "15:30" else (i, i)
        i = last_before(day); return (i, i)
    RESNEW = np.zeros((T, N), np.int8); n_res = 0
    for r in jl("ep_earnings_merged.jsonl"):
        ts = r.get("nse_filed_at"); j = col.get(str(r.get("symbol")))
        if r.get("source") != "nse_announcements" or not ts or j is None: continue
        t, tp = when(ts[:10], ts[11:16])
        if 0 <= t < T: RESNEW[t, j] = max(RESNEW[t, j], 2 if tp == t else 1); n_res += 1
    RESANY = RESNEW > 0; LASTRES = np.full((T, N), -10 ** 6); LAST10 = np.full((T, N), -10 ** 6)
    with np.errstate(all="ignore"): TEN = np.zeros((T, N), bool); TEN[1:] = (AC[1:] / AC[:-1] - 1) >= 0.10
    for t in range(T):
        prev_r = LASTRES[t - 1] if t else LASTRES[0]; prev_10 = LAST10[t - 1] if t else LAST10[0]
        LASTRES[t] = np.where(RESANY[t], t, prev_r); LAST10[t] = np.where(TEN[t], t, prev_10)
    # ---- rows
    X, YS, FS, AUX = [], {k: [] for k in OUTS}, {k: [] for k in OUTS}, defaultdict(list)
    t_end = T - HMAX - 1 if not dry else lo + 61 + 25
    for t in range(lo + 61, t_end + 1):
        u = U[t]; e = t + 1
        with np.errstate(all="ignore"):
            o = AO[e]; usual = np.nanmean(RG[t - 19:t + 1], axis=0)
            good = u & np.isfinite(o) & (AH[e] != AL[e]) & np.isfinite(AC[e + HMAX - 1]) & np.isfinite(usual) & (usual > 0)
            if good.sum() < 200: continue
            # edge hunt O's 38 measures, unchanged
            to20 = np.nanmedian(TO[t - 19:t + 1], axis=0); to100 = np.nanmedian(TO[t - 119:t - 19], axis=0)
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
            # the 28 short-horizon measures
            ins = lambda k: ((AH[k] <= AH[k - 1]) & (AL[k] >= AL[k - 1])).astype(float)
            g5 = np.where(grp_ok[t], grp[t] / grp[t - 5] - 1, np.nan); g5r = pct_rank(g5, np.isfinite(g5))
            f.update({"inside1": ins(t), "inside3": ins(t) + ins(t - 1) + ins(t - 2), "nr7": np.where(np.isfinite(RG[t]), (RG[t] <= np.nanmin(RG[t - 6:t], axis=0)).astype(float), np.nan),
                      "rng_today": RG[t] / usual, "rng_3v10": np.nanmean(RG[t - 2:t + 1], axis=0) / np.nanmean(RG[t - 12:t - 2], axis=0), "clv3": np.nanmean(CIR[t - 2:t + 1], axis=0),
                      "move_1": 100 * (AC[t - 1] / AC[t - 2] - 1) / usual, "move_2": 100 * (AC[t - 2] / AC[t - 3] - 1) / usual, "rng_ratio_1": RG[t - 1] / RG[t],
                      "oc_today": 100 * (AC[t] / AO[t] - 1) / usual, "gap_held": (AL[t] >= AC[t - 1]).astype(float), "c_vs_hi1": 100 * (AC[t] / AH[t - 1] - 1) / usual,
                      "piv5": 100 * (AC[t] / np.nanmax(AH[t - 5:t], axis=0) - 1) / usual, "piv10": 100 * (AC[t] / np.nanmax(AH[t - 10:t], axis=0) - 1) / usual, "piv20": 100 * (AC[t] / np.nanmax(AH[t - 20:t], axis=0) - 1) / usual,
                      "up5": np.nansum(AC[t - 4:t + 1] > AC[t - 5:t], axis=0).astype(float), "ret5u": 100 * (AC[t] / AC[t - 5] - 1) / usual,
                      "vol_dry5": np.nanmean(V[t - 5:t], axis=0) / np.nanmean(V[t - 55:t - 5], axis=0), "vol_3": np.nanmean(V[t - 2:t + 1], axis=0) / np.nanmean(V[t - 52:t - 2], axis=0),
                      "dow": np.full(N, float(date.fromisoformat(dates[e]).weekday())), "since10": np.minimum(250, t - LAST10[t]).astype(float), "n10_60": TEN[t - 59:t + 1].sum(axis=0).astype(float),
                      "res_new": RESNEW[t].astype(float), "res_3": RESANY[t - 3:t].any(axis=0).astype(float), "res_since": np.minimum(130, t - LASTRES[t]).astype(float),
                      "m_ret1": np.full(N, 100 * (mkt[t] / mkt[t - 1] - 1)), "m_ret5": np.full(N, 100 * (mkt[t] / mkt[t - 5] - 1)), "g_rk5": g5r[gcol]})
            idx = np.nonzero(good)[0]
            M = np.column_stack([np.where(np.isfinite(f[k][idx]), f[k][idx], np.nan) for k in FEATS]).astype(np.float32); X.append(M)
            AUX["t"].append(np.full(idx.size, t)); AUX["j"].append(idx); AUX["year"].append(np.full(idx.size, int(dates[e][:4]))); AUX["ret1"].append(ret1[idx])
            if dry: continue
            # outcomes, from the entry open; closes only
            path = AC[e:e + HMAX] / o - 1; up = UPK * usual / 100; dn = -DNK * usual / 100
            for k, h in (("b2", 2), ("b3", 3), ("b5", 5)):
                pu = np.where(np.isfinite(path[:h]), path[:h], -np.inf) >= up; pd_ = np.where(np.isfinite(path[:h]), path[:h], np.inf) <= dn
                iu = np.where(pu.any(axis=0), pu.argmax(axis=0), 10 ** 6); idn = np.where(pd_.any(axis=0), pd_.argmax(axis=0), 10 ** 6)
                YS[k].append((iu < idn)[idx]); FS[k].append((idn < iu)[idx])
                if k == "b3": fell3 = (idn < iu)[idx]
            ten = (AC[e] / AO[e] - 1 >= 0.10) | (AC[e + 1] / AC[e] - 1 >= 0.10) | (AC[e + 2] / AC[e + 1] - 1 >= 0.10)
            YS["ten"].append(np.nan_to_num(ten[idx].astype(float), nan=0.0).astype(bool)); FS["ten"].append(fell3)
            AUX["r3"].append(100 * path[2][idx]); AUX["r5"].append(100 * path[4][idx]); AUX["gap_pct"].append(100 * GAPM[e][idx]); AUX["mv3c"].append(100 * (AC[e + 2] / AC[t] - 1)[idx])
            AUX["usual"].append(usual[idx])
    X = np.vstack(X); A_ = {k: np.concatenate(v) for k, v in AUX.items()}; TT, JJ, YR = A_["t"], A_["j"], A_["year"]; fi = {k: i for i, k in enumerate(FEATS)}
    if dry:
        print("rows", X.shape, "evenings", len(set(TT.tolist())), "results filings placed", n_res, "fund", fund_from)
        for k in FEATS:
            c = X[:, fi[k]]; ok = np.isfinite(c); print(f"{k:12s} finite {ok.mean():.3f}  p10 {np.nanpercentile(c,10):9.3f}  p50 {np.nanpercentile(c,50):9.3f}  p90 {np.nanpercentile(c,90):9.3f}")
        return
    Y = {k: np.concatenate(YS[k]).astype(int) for k in OUTS}; FELL = {k: np.concatenate(FS[k]).astype(bool) for k in OUTS}
    R3, R5, GAPP, MV3C = A_["r3"], A_["r5"], A_["gap_pct"], A_["mv3c"]; RET1 = A_["ret1"]
    # per-evening averages of the plain results (the average row that evening)
    ev_ids = np.unique(TT); pos = np.searchsorted(ev_ids, TT); cnt = np.bincount(pos)
    ev_mean = lambda v: (np.bincount(pos, weights=np.nan_to_num(v)) / np.maximum(1, np.bincount(pos, weights=np.isfinite(v).astype(float))))
    B3, B5 = ev_mean(R3)[pos], ev_mean(R5)[pos]; X3, X5 = R3 - B3, R5 - B5
    state_of = lambda t: "helping" if breadth[t] >= 60 else "hurting" if breadth[t] <= 40 else "mixed"
    mret = {int(t): 100 * (mkt[t] / mkt[t - 20] - 1) for t in ev_ids}
    rng = np.random.default_rng(SEED)
    out = {"_meta": {"built_by": "tools/research/edge_hunt_q.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "fund_list": fund_from,
                     "rows": int(len(TT)), "evenings": int(len(ev_ids)), "first_evening": dates[int(ev_ids[0])], "last_evening": dates[int(ev_ids[-1])], "measures": len(FEATS), "results_filings_placed": n_res, "cost_pct": COST,
                     "block_bootstrap": f"blocks of {BLOCK} consecutive test evenings, {DRAWS} draws, 90%",
                     "rates_per_100_all_rows": {k: round(100 * float(Y[k].mean()), 2) for k in OUTS}, "early_fall_per_100_all_rows": {k: round(100 * float(FELL[k].mean()), 2) for k in OUTS}}, "outcomes": {}}
    SCORE = {}; MODELS = {}; TESTMASK = {}; EV = {}
    for k in OUTS:
        y, fl = Y[k], FELL[k]; h = HOLD[k]; xh, rh = (X3, R3) if h == 3 else (X5, R5); res = {"name": OUTS[k], "hold_sessions_for_cost_reading": h, "years": {}}; per = []; score_all = np.full(len(y), np.nan); MODELS[k] = {}
        for yr in YEARS:
            first = next(i for i, d in enumerate(dates) if d[:4] == yr); te = YR == int(yr); tr = TT + HMAX + 1 < first
            model = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300, min_samples_leaf=200, l2_regularization=1.0, random_state=SEED).fit(X[tr], y[tr])
            sc = model.predict_proba(X[te])[:, 1]; score_all[te] = sc; MODELS[k][yr] = (model, te); ti = np.nonzero(te)[0]; tt = TT[ti]; rows = []
            for t in np.unique(tt):
                m = ti[tt == t]; pick = lambda v: m[np.argsort(-np.nan_to_num(v[m], nan=-1e9), kind="stable")[:TOPN]]
                sel = {"model": pick(score_all), "gainers": pick(RET1), "strong63": pick(X[:, fi["rk63"]])}
                row = {"t": int(t), "year": yr, "state": state_of(t), "mret_up": bool(mret[int(t)] > 2.76), "n": int(m.size), "any_y": float(y[m].mean()), "any_fell": float(fl[m].mean()),
                       "any_r3": float(np.nanmean(R3[m])), "any_r5": float(np.nanmean(R5[m])), "any_gap": float(np.nanmean(GAPP[m]))}
                for s, ix in sel.items():
                    b = ix[y[ix] == 1]
                    row.update({s + "_y": float(y[ix].mean()), s + "_fell": float(fl[ix].mean()), s + "_x3": float(np.nanmean(X3[ix])), s + "_x5": float(np.nanmean(X5[ix])), s + "_r3": float(np.nanmean(R3[ix])), s + "_r5": float(np.nanmean(R5[ix])),
                                s + "_gap": float(np.nanmean(GAPP[ix])), s + "_gap3": float(np.mean(GAPP[ix] > 3)), s + "_nb": int(b.size), s + "_nb_gap3": int(np.sum(GAPP[b] > 3)), s + "_gap_b": float(np.nansum(GAPP[b])), s + "_mv_b": float(np.nansum(MV3C[b]))})
                    if s == "model": row["model_ix"] = ix.tolist()
                rows.append(row)
            per += rows; mn = lambda key: round(100 * float(np.mean([r[key] for r in rows])), 1); mx = lambda key: round(float(np.mean([r[key] for r in rows])), 3)
            res["years"][yr] = {"train_rows": int(tr.sum()), "test_rows": int(te.sum()), "test_evenings": len(rows), "rounds_used": int(model.n_iter_), "any_stock": {"per_100": mn("any_y"), "early_fall_per_100": mn("any_fell"), "r3_pct": mx("any_r3"), "r5_pct": mx("any_r5")},
                                **{s: {"per_100": mn(s + "_y"), "early_fall_per_100": mn(s + "_fell"), "x3_pct": mx(s + "_x3"), "x5_pct": mx(s + "_x5"), "net_x3_pct": round(mx(s + "_x3") - COST, 3), "net_x5_pct": round(mx(s + "_x5") - COST, 3),
                                       "own_net_r3_pct": round(mx(s + "_r3") - COST, 3), "own_net_r5_pct": round(mx(s + "_r5") - COST, 3)} for s in ("model", "gainers", "strong63")}}
        SCORE[k] = score_all; EV[k] = per; arrv = lambda key: np.array([r[key] for r in per])
        pooled = {"test_evenings": len(per), "any_stock_per_100": round(100 * float(arrv("any_y").mean()), 2), "any_stock_early_fall_per_100": round(100 * float(arrv("any_fell").mean()), 2),
                  **{s: {"per_100": round(100 * float(arrv(s + "_y").mean()), 2), "early_fall_per_100": round(100 * float(arrv(s + "_fell").mean()), 2),
                         "net_x3_pct": bblock(arrv(s + "_x3") - COST, rng=rng), "net_x5_pct": bblock(arrv(s + "_x5") - COST, rng=rng), "own_net_r3_pct": bblock(arrv(s + "_r3") - COST, rng=rng), "own_net_r5_pct": bblock(arrv(s + "_r5") - COST, rng=rng),
                         "x3_before_cost_pct": round(float(arrv(s + "_x3").mean()), 3), "x5_before_cost_pct": round(float(arrv(s + "_x5").mean()), 3)} for s in ("model", "gainers", "strong63")},
                  "model_minus_gainers_per_100": [round(100 * v, 2) for v in bblock(arrv("model_y"), arrv("gainers_y"), rng)], "model_minus_strong63_per_100": [round(100 * v, 2) for v in bblock(arrv("model_y"), arrv("strong63_y"), rng)],
                  "model_minus_any_per_100": [round(100 * v, 2) for v in bblock(arrv("model_y"), arrv("any_y"), rng)],
                  "model_minus_gainers_early_fall_per_100": [round(100 * v, 2) for v in bblock(arrv("model_fell"), arrv("gainers_fell"), rng)], "model_minus_any_early_fall_per_100": [round(100 * v, 2) for v in bblock(arrv("model_fell"), arrv("any_fell"), rng)]}
        wins = sum(1 for yr in YEARS if res["years"][yr]["model"]["per_100"] > max(res["years"][yr]["gainers"]["per_100"], res["years"][yr]["strong63"]["per_100"]))
        r1 = wins >= 3 and pooled["model_minus_gainers_per_100"][1] > 0 and pooled["model_minus_strong63_per_100"][1] > 0
        nk = "net_x3_pct" if h == 3 else "net_x5_pct"; ok_ = "own_net_r3_pct" if h == 3 else "own_net_r5_pct"; yrs_pos = sum(1 for yr in YEARS if res["years"][yr]["model"][nk] > 0)
        r2 = pooled["model"][nk][1] > 0 and yrs_pos >= 3 and pooled["model"][ok_][0] > 0
        res["pooled"] = pooled
        res["reading_1"] = {"years_ahead_of_both_lists": wins, "of": 4, "beats_any_stock_range_clear": pooled["model_minus_any_per_100"][1] > 0, "word": "the model finds bursts" if r1 else "not shown that the model finds bursts better than the simple lists"}
        res["reading_2"] = {"hold_sessions": h, "pooled_net_vs_average_pct": pooled["model"][nk], "years_net_above_zero": yrs_pos, "pooled_own_net_pct": pooled["model"][ok_][0], "word": "worth trading after cost (a lead for a forward lane)" if r2 else "not shown to pay after cost"}
        # the gap, for each list
        gp = {}
        for s in ("model", "gainers", "strong63"):
            nb = arrv(s + "_nb").sum(); gp[s] = {"mean_next_open_gap_pct": round(float(arrv(s + "_gap").mean()), 3), "opened_over_3pct_per_100": round(100 * float(arrv(s + "_gap3").mean()), 1), "bursts": int(nb),
                                                 "bursts_that_opened_over_3pct_per_100": round(100 * float(arrv(s + "_nb_gap3").sum() / max(1, nb)), 1),
                                                 "share_of_close_to_3_session_move_in_the_gap_for_bursts_pct": round(100 * float(arrv(s + "_gap_b").sum() / max(1e-9, arrv(s + "_mv_b").sum())), 1)}
        gp["any_stock_mean_next_open_gap_pct"] = round(float(arrv("any_gap").mean()), 3); res["gap"] = gp
        # by market state
        st = {}
        for lab, sel in (("helping", lambda r: r["state"] == "helping"), ("mixed", lambda r: r["state"] == "mixed"), ("hurting", lambda r: r["state"] == "hurting"),
                         ("market 20-session move over 2.76%", lambda r: r["mret_up"]), ("market 20-session move at or under 2.76%", lambda r: not r["mret_up"])):
            rs = [r for r in per if sel(r)]
            if len(rs) < 20: st[lab] = {"test_evenings": len(rs), "note": "too few evenings"}; continue
            av = lambda key: np.array([r[key] for r in rs])
            st[lab] = {"test_evenings": len(rs), "any_stock_per_100": round(100 * float(av("any_y").mean()), 1), "any_stock_early_fall_per_100": round(100 * float(av("any_fell").mean()), 1),
                       **{s: {"per_100": round(100 * float(av(s + "_y").mean()), 1), "early_fall_per_100": round(100 * float(av(s + "_fell").mean()), 1), "net_x3_pct": bblock(av(s + "_x3") - COST, rng=rng)} for s in ("model", "gainers", "strong63")},
                       "model_minus_gainers_per_100": [round(100 * v, 2) for v in bblock(av("model_y"), av("gainers_y"), rng)], "model_minus_strong63_per_100": [round(100 * v, 2) for v in bblock(av("model_y"), av("strong63_y"), rng)]}
        res["by_market_state_lead"] = st
        # leaned on: permutation importance of each year's model on its own test year
        imp = np.zeros((4, len(FEATS)))
        for yi, yr in enumerate(YEARS):
            model, te = MODELS[k][yr]; sub = np.nonzero(te)[0]; sub = sub[rng.permutation(sub.size)[:40000]]
            imp[yi] = permutation_importance(model, X[sub], y[sub], scoring="average_precision", n_repeats=3, random_state=SEED).importances_mean
        order = np.argsort(-imp.mean(0)); res["leans_on_lead"] = [{"measure": NAMES[FEATS[i]], "code": FEATS[i], "weight_mean": round(float(imp[:, i].mean()), 4), "by_year": [round(float(v), 4) for v in imp[:, i]]} for i in order[:15]]
        res["_imp_order"] = [FEATS[i] for i in order]
        out["outcomes"][k] = res; print(k, json.dumps({"years": res["years"], "reading_1": res["reading_1"], "reading_2": res["reading_2"], "gap": gp}, indent=0)[:3000], flush=True)
    # ---- the tells, read on the main outcome (b3), all leads
    k = "b3"; y, fl = Y[k], FELL[k]; sc = SCORE[k]; te_all = np.isfinite(sc); Xs = np.nan_to_num(X[te_all], nan=-999.0); yt, ft, ttt, yrt = y[te_all], fl[te_all], TT[te_all], YR[te_all]
    def cond_text(fn, thr, side):
        nm = NAMES[FEATS[fn]]
        if thr < -900: return f"{nm} is missing" if side == "le" else f"{nm} is known"
        return f"{nm} at or under {thr:.2f}" if side == "le" else f"{nm} over {thr:.2f}"
    def leaves_of(mask, depth, minleaf):
        Xm = Xs[mask]; tree = DecisionTreeRegressor(max_depth=depth, min_samples_leaf=minleaf, random_state=SEED).fit(Xm, sc[te_all][mask]); lf = tree.apply(Xm); tr_ = tree.tree_; leaves = []
        ym, fm, tm, ym_ = yt[mask], ft[mask], ttt[mask], yrt[mask]
        def walk(node, conds):
            if tr_.children_left[node] == -1:
                m = lf == node
                leaves.append({"situation": " and ".join(conds) or "all", "rows": int(m.sum()), "evenings": int(len(np.unique(tm[m]))), "bursts_per_100": round(100 * float(ym[m].mean()), 1), "early_fall_per_100": round(100 * float(fm[m].mean()), 1),
                               "model_score": round(float(sc[te_all][mask][m].mean()), 4), "bursts_per_100_by_year": {yr: (round(100 * float(ym[m & (ym_ == int(yr))].mean()), 1) if (m & (ym_ == int(yr))).sum() else None) for yr in YEARS},
                               "rows_by_year": {yr: int((m & (ym_ == int(yr))).sum()) for yr in YEARS}}); return
            fn = tr_.feature[node]; thr = float(tr_.threshold[node]); walk(tr_.children_left[node], conds + [cond_text(fn, thr, "le")]); walk(tr_.children_right[node], conds + [cond_text(fn, thr, "gt")])
        walk(0, []); return {"rows": int(mask.sum()), "bursts_per_100": round(100 * float(ym.mean()), 1), "early_fall_per_100": round(100 * float(fm.mean()), 1), "leaves": sorted(leaves, key=lambda z: -z["model_score"])}
    tells = {"note": "all found by looking at the test years: leads, not results"}
    tells["favourite_situations"] = leaves_of(np.ones(te_all.sum(), bool), 3, 6000)
    stt = np.array([state_of(t) for t in ttt]); mup = np.array([mret[int(t)] > 2.76 for t in ttt])
    tells["situations_by_market_state"] = {lab: leaves_of(m, 2, 3000) for lab, m in (("helping", stt == "helping"), ("mixed", stt == "mixed"), ("hurting", stt == "hurting"),
                                                                                    ("market 20-session move over 2.76%", mup), ("market 20-session move at or under 2.76%", ~mup)) if m.sum() >= 6000}
    # what the picked stocks look like
    picks = np.array(sorted({i for r in EV[k] for i in r["model_ix"]})); allte = np.nonzero(te_all)[0]; top = out["outcomes"][k]["_imp_order"][:15]
    tells["picked_profile"] = [{"measure": NAMES[c], "picked_middle": round(float(np.nanmedian(X[picks, fi[c]])), 3), "all_rows_middle": round(float(np.nanmedian(X[allte, fi[c]])), 3)} for c in top]
    tells["picked_rows"] = int(picks.size); tells["picked_distinct_stocks"] = int(len(np.unique(JJ[picks])))
    # interaction pairs: Friedman's H on log-odds, top 8 leaned-on measures
    top8 = [fi[c] for c in out["outcomes"][k]["_imp_order"][:8]]; Hs = defaultdict(list)
    for yr in YEARS:
        model, te = MODELS[k][yr]; sub = np.nonzero(te)[0]; sub = sub[rng.permutation(sub.size)[:1000]]; S = X[sub].copy()
        grid = {}
        for a in top8:
            v = S[:, a]; v = v[np.isfinite(v)]; g = np.unique(np.nanquantile(v, np.linspace(0.05, 0.95, 8))) if v.size else np.array([np.nan]); grid[a] = g
        pd1 = {}
        for a in top8:
            Z = np.repeat(S[None], len(grid[a]), 0); Z[:, :, a] = grid[a][:, None]; pd1[a] = model.decision_function(Z.reshape(-1, S.shape[1])).reshape(len(grid[a]), -1).mean(1)
        for ii, a in enumerate(top8):
            for b in top8[ii + 1:]:
                ga, gb_ = grid[a], grid[b]; Z = np.repeat(S[None], len(ga) * len(gb_), 0); aa, bb = np.meshgrid(ga, gb_, indexing="ij"); Z[:, :, a] = aa.reshape(-1)[:, None]; Z[:, :, b] = bb.reshape(-1)[:, None]
                pd2 = model.decision_function(Z.reshape(-1, S.shape[1])).reshape(len(ga), len(gb_), -1).mean(2); pd2c = pd2 - pd2.mean(); p1 = pd1[a] - pd1[a].mean(); p2 = pd1[b] - pd1[b].mean()
                num = ((pd2c - p1[:, None] - p2[None, :]) ** 2).sum(); den = (pd2c ** 2).sum(); Hs[(a, b)].append(float(np.sqrt(num / den)) if den > 0 else 0.0)
    pairs = sorted(Hs, key=lambda p: -np.mean(Hs[p]))[:5]; pair_out = []
    for a, b in pairs:
        def cuts(c):
            v = X[allte, c]; u_ = np.unique(v[np.isfinite(v)])
            if u_.size <= 3: return [("= " + f"{x:g}", lambda z, x=x: z == x) for x in u_]
            q1, q2 = np.nanquantile(v, [1 / 3, 2 / 3]); return [(f"at or under {q1:.2f}", lambda z: z <= q1), (f"{q1:.2f} to {q2:.2f}", lambda z: (z > q1) & (z <= q2)), (f"over {q2:.2f}", lambda z: z > q2)]
        va, vb = X[allte, a], X[allte, b]; tab = []
        for la, fa in cuts(a):
            for lb, fb in cuts(b):
                m = fa(va) & fb(vb)
                tab.append({"first": la, "second": lb, "rows": int(m.sum()), "bursts_per_100": round(100 * float(y[allte][m].mean()), 1) if m.sum() else None, "early_fall_per_100": round(100 * float(fl[allte][m].mean()), 1) if m.sum() else None})
        pair_out.append({"first": NAMES[FEATS[a]], "second": NAMES[FEATS[b]], "H_mean": round(float(np.mean(Hs[(a, b)])), 3), "H_by_year": [round(v, 3) for v in Hs[(a, b)]], "table": tab})
    tells["interaction_pairs"] = pair_out; tells["any_row_bursts_per_100_test"] = round(100 * float(y[allte].mean()), 2)
    # catalyst read (leads): results flags among test rows
    cat = {}
    for lab, m in (("results public after today's close, before the next open", X[allte, fi["res_new"]] == 2), ("results public during today's session", X[allte, fi["res_new"]] == 1), ("results public in the 3 sessions before today", X[allte, fi["res_3"]] == 1)):
        cat[lab] = {"rows": int(m.sum()), "bursts_per_100": round(100 * float(y[allte][m].mean()), 1), "early_fall_per_100": round(100 * float(fl[allte][m].mean()), 1), "ten_per_100": round(100 * float(Y["ten"][allte][m].mean()), 1),
                    "mean_next_open_gap_pct": round(float(np.nanmean(GAPP[allte][m])), 2), "opened_over_3pct_per_100": round(100 * float(np.mean(GAPP[allte][m] > 3)), 1), "net_x3_pct": round(float(np.nanmean(X3[allte][m])) - COST, 3),
                    "share_in_model_top20_per_100": round(100 * float(np.isin(allte[m], picks).mean()), 1)}
    tells["results_flags_test_years"] = cat
    # ---- named buyers, 2026 only, described not modelled
    rowkey = {(int(t), int(j)): i for i, (t, j) in enumerate(zip(TT, JJ)) if YR[i] == 2026}
    ev_n = defaultdict(set)
    for r in jl("insider.jsonl"):
        j = col.get(str(r.get("symbol")))
        if not (r.get("is_promoter") and r.get("acq_disp") == "ACQ" and r.get("mode") == "Market Purchase") or j is None or not r.get("filed_at"): continue
        fa = r["filed_at"].strip(); dt = datetime.strptime(fa, "%d-%b-%Y %H:%M:%S" if fa.count(":") == 2 else "%d-%b-%Y %H:%M"); t, tp = when(dt.strftime("%Y-%m-%d"), dt.strftime("%H:%M")); ev_n["promoter market purchase public"].add((t, j))
    net = defaultdict(float)
    for r in jl("deals.jsonl"):
        if r.get("round_trip") is True or r.get("client_class") not in INST: continue
        net[(r["date"], r["symbol"])] += (r.get("value_cr") or 0.0) * (1 if r["side"] == "BUY" else -1)
    for (d, s), v in net.items():
        j = col.get(s)
        if v > 0 and j is not None and d in di: ev_n["institution net bulk/block buyer that day"].add((di[d], j))
    base_by_t = {r["t"]: r["any_y"] for r in EV[k] if r["year"] == "2026"}; named = {}
    for lab, S_ in ev_n.items():
        ii = [rowkey[x] for x in S_ if x in rowkey]
        if not ii: named[lab] = {"rows": 0}; continue
        ii = np.array(ii); scp = []
        for i in ii:
            m = (TT == TT[i]) & np.isfinite(sc); scp.append(float(np.mean(sc[m] <= sc[i])))
        named[lab] = {"rows": int(ii.size), "bursts_per_100": round(100 * float(y[ii].mean()), 1), "any_row_same_evenings_per_100": round(100 * float(np.mean([base_by_t.get(int(TT[i]), np.nan) for i in ii])), 1),
                      "early_fall_per_100": round(100 * float(fl[ii].mean()), 1), "net_x3_pct": round(float(np.nanmean(X3[ii])) - COST, 3), "model_score_percentile_middle": round(100 * float(np.median(scp)), 1)}
    tells["named_buyers_2026_described"] = named
    out["tells_b3"] = tells
    # ---- second route: the burst label recomputed by a plain loop for 400 random rows
    chk = rng.choice(len(TT), 400, replace=False); bad = 0
    for i in chk:
        t, j = int(TT[i]), int(JJ[i]); e = t + 1; us = float(np.nanmean(RG[t - 19:t + 1, j])); o = float(AO[e, j]); lab = 0
        for s in range(3):
            c = float(AC[e + s, j])
            if not np.isfinite(c): continue
            if c <= o * (1 - DNK * us / 100): break
            if c >= o * (1 + UPK * us / 100): lab = 1; break
        bad += int(lab != Y["b3"][i])
    out["_meta"]["second_route_burst3_label_mismatches_of_400"] = bad
    out["_meta"]["any_row_rates_test_years_row_weighted"] = {kk: round(100 * float(Y[kk][te_all].mean()), 2) for kk in OUTS}
    for kk in OUTS: out["outcomes"][kk].pop("_imp_order", None)
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8"); print("wrote", OUT); print(json.dumps(out["_meta"], indent=1))


def render():
    """tables for the report, written from the saved numbers only: python3 tools/research/edge_hunt_q.py --render (prints markdown tables to stdout)"""
    d = json.loads(OUT.read_text(encoding="utf-8")); L = []; rg = lambda v: f"{v[0]:+.2f} ({v[1]:+.2f} to {v[2]:+.2f})"
    for k, res in d["outcomes"].items():
        h = res["hold_sessions_for_cost_reading"]; L += [f"### {res['name']}", "", f"| Year | Any stock: per 100 (falls) | Model's 20 | Today's 20 gainers | 20 strongest over 63 | Model {h}-session net of cost vs average | Model own {h}-session net |", "|---|---|---|---|---|---|---|"]
        for yr, y in res["years"].items():
            nk = f"net_x{h}_pct"; ok = f"own_net_r{h}_pct"
            L.append(f"| {yr} | {y['any_stock']['per_100']} ({y['any_stock']['early_fall_per_100']}) | {y['model']['per_100']} ({y['model']['early_fall_per_100']}) | {y['gainers']['per_100']} ({y['gainers']['early_fall_per_100']}) | {y['strong63']['per_100']} ({y['strong63']['early_fall_per_100']}) | {y['model'][nk]:+.2f}% | {y['model'][ok]:+.2f}% |")
        p = res["pooled"]; nk = f"net_x{h}_pct"; ok = f"own_net_r{h}_pct"
        L.append(f"| **all four** | {p['any_stock_per_100']} ({p['any_stock_early_fall_per_100']}) | {p['model']['per_100']} ({p['model']['early_fall_per_100']}) | {p['gainers']['per_100']} ({p['gainers']['early_fall_per_100']}) | {p['strong63']['per_100']} ({p['strong63']['early_fall_per_100']}) | {rg(p['model'][nk])} | {rg(p['model'][ok])} |")
        L += ["", f"Model minus gainers: {rg(p['model_minus_gainers_per_100'])} per 100; minus strongest-63: {rg(p['model_minus_strong63_per_100'])}; minus any stock: {rg(p['model_minus_any_per_100'])}. Reading 1: **{res['reading_1']['word']}** ({res['reading_1']['years_ahead_of_both_lists']} of 4 years ahead of both). Reading 2: **{res['reading_2']['word']}**.", ""]
        L += [f"Net of cost against the average, 3 / 5 sessions: model {rg(p['model']['net_x3_pct'])} / {rg(p['model']['net_x5_pct'])}; gainers {rg(p['gainers']['net_x3_pct'])} / {rg(p['gainers']['net_x5_pct'])}; strongest-63 {rg(p['strong63']['net_x3_pct'])} / {rg(p['strong63']['net_x5_pct'])}.", ""]
    print("\n".join(L))


if __name__ == "__main__":
    if "--render" in sys.argv: render()
    else: main(dry="--dry" in sys.argv)

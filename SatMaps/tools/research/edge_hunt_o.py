#!/usr/bin/env python3
"""Edge hunt O (22 Nov 2026): combinations. A tree model given liquidity, gaps, today's bar, footprints, strength, character, group and market situation together,
asked which stocks become runners (+30% before -15% within 60 sessions of the next open), scored on years it has not seen against plain strength.
Registration: design/EDGE_HUNT_O_PREREG_2026-11-22.md (md5 checked before anything runs). patterns_core.py is used as frozen.
Usage, from SatMaps/: BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_o.py
Output: design/data/edge_hunt_o.json"""
import hashlib, json, os, sys, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
REG = ROOT / "design" / "EDGE_HUNT_O_PREREG_2026-11-22.md"; REG_MD5 = "987a98909708c9831fb07b377d22fe8f"; OUT = ROOT / "design" / "data" / "edge_hunt_o.json"
LONG = 60; STEP = 3; UP, DN = 0.30, -0.15; TOPN = 20; SEED = 20261122; YEARS = ("2023", "2024", "2025", "2026")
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


def main(own=False):
    """own=True is edge hunt O2 (design/EDGE_HUNT_O2_PREREG_2026-11-22.md): the runner measured in the stock's own usual daily moves (+6 before -3); nothing else differs"""
    global REG, REG_MD5, OUT
    if own: REG = ROOT / "design" / "EDGE_HUNT_O2_PREREG_2026-11-22.md"; REG_MD5 = "6be9238f4dca78f0614883cc5e87892c"; OUT = ROOT / "design" / "data" / "edge_hunt_o2.json"
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, patterns_core as PC, asym_core as A
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.inspection import permutation_importance
    from sklearn.tree import DecisionTreeRegressor
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T, N = P.T, P.N; AC, AO, AH, AL, C, V, TO, DQ, NT, AV, RG = P.AC, P.AO, P.AH, P.AL, P.C, P.V, P.TO, P.DQ, P.NT, P.AV, P.rng; th = np.asarray(P.th)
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
    for t in range(lo + 61, T - 1 - LONG, STEP):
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
    X = np.vstack(X); Y = np.concatenate(Y).astype(int); FELL = np.concatenate(FELL); X60 = np.concatenate(X60); TT = np.concatenate(TT); YR = np.concatenate(ENTRY)
    fi = {k: i for i, k in enumerate(FEATS)}; rng = np.random.default_rng(SEED); out = {"_meta": {"built_by": "tools/research/edge_hunt_o.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "store": f"{dates[0]} .. {dates[-1]}", "runner": "+6 usual daily moves before -3" if own else "+30% before -15%",
           "rows": int(len(Y)), "evenings": int(len(set(TT.tolist()))), "measures": len(FEATS), "runners_per_100_all_rows": round(100 * float(Y.mean()), 2), "fell_first_per_100_all_rows": round(100 * float(FELL.mean()), 2)}, "years": {}}
    per_evening = []; score_all = np.full(len(Y), np.nan); last_model = None; last_test = None
    for yr in YEARS:
        first = next((i for i, d in enumerate(dates) if d[:4] == yr), None); te = YR == int(yr); tr = TT + LONG + 1 < first
        if te.sum() == 0 or tr.sum() < 50000: out["years"][yr] = {"note": "not enough rows"}; continue
        model = HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300, min_samples_leaf=200, l2_regularization=1.0, random_state=SEED).fit(X[tr], Y[tr])
        sc = model.predict_proba(X[te])[:, 1]; score_all[te] = sc; last_model, last_test = model, te; tt = TT[te]; yy, ff, xx = Y[te], FELL[te], X60[te]; r63, ryr = X[te][:, fi["rk63"]], X[te][:, fi["rkyear"]]; rows = []
        for t in sorted(set(tt.tolist())):
            m = np.nonzero(tt == t)[0]; pick = lambda v: m[np.argsort(-np.nan_to_num(v[m], nan=-1e9))[:TOPN]]
            sel = {"model": pick(sc), "strong63": pick(r63), "strongyear": pick(ryr)}
            row = {"t": int(t), "year": yr, "n": int(m.size), "base_run": float(yy[m].mean()), "base_fell": float(ff[m].mean())}
            for k, ix in sel.items(): row[k + "_run"] = float(yy[ix].mean()); row[k + "_fell"] = float(ff[ix].mean()); row[k + "_x60"] = float(np.nanmean(xx[ix]))
            rows.append(row)
        per_evening += rows; mean = lambda k: round(100 * float(np.mean([r[k] for r in rows])), 1); mx = lambda k: round(float(np.mean([r[k] for r in rows])), 2)
        out["years"][yr] = {"train_rows": int(tr.sum()), "test_evenings": len(rows), "any_stock_runners_per_100": mean("base_run"), "any_stock_fell_first_per_100": mean("base_fell"),
                            **{k: {"runners_per_100": mean(k + "_run"), "fell_first_per_100": mean(k + "_fell"), "after_60_vs_average_pct": mx(k + "_x60")} for k in ("model", "strong63", "strongyear")}}
    def boot(key_a, key_b):
        a = np.array([r[key_a] for r in per_evening]); b = np.array([r[key_b] for r in per_evening]); n = len(a); idx = rng.integers(0, n, (2000, n)); d = (a[idx].mean(1) - b[idx].mean(1)) * 100
        return {"difference_per_100": round(100 * float(a.mean() - b.mean()), 2), "range90": [round(float(np.percentile(d, 5)), 2), round(float(np.percentile(d, 95)), 2)]}
    pooled = {"test_evenings": len(per_evening), **{k: round(100 * float(np.mean([r[k + "_run"] for r in per_evening])), 1) for k in ("model", "strong63", "strongyear")}, "any_stock": round(100 * float(np.mean([r["base_run"] for r in per_evening])), 1),
              "model_minus_strong63": boot("model_run", "strong63_run"), "model_minus_strongyear": boot("model_run", "strongyear_run"), "model_minus_any_stock": boot("model_run", "base_run"),
              "after_60_vs_average_pct": {k: round(float(np.mean([r[k + "_x60"] for r in per_evening])), 2) for k in ("model", "strong63", "strongyear")},
              "fell_first_per_100": {**{k: round(100 * float(np.mean([r[k + "_fell"] for r in per_evening])), 1) for k in ("model", "strong63", "strongyear")}, "any_stock": round(100 * float(np.mean([r["base_fell"] for r in per_evening])), 1)}}
    yrs_ok = [y for y in YEARS if "model" in out["years"].get(y, {})]; wins = sum(1 for y in yrs_ok if out["years"][y]["model"]["runners_per_100"] > max(out["years"][y]["strong63"]["runners_per_100"], out["years"][y]["strongyear"]["runners_per_100"]))
    passed = wins >= 3 and pooled["model_minus_strong63"]["range90"][0] > 0 and pooled["model_minus_strongyear"]["range90"][0] > 0
    out["pooled"] = pooled; out["reading"] = {"years_ahead_of_both": wins, "of": len(yrs_ok), "word": "the combination adds something" if passed else "not shown that combining adds to plain strength"}
    # where the model looks: importance on the last test year, and its favourite situations as a three-level tree fitted to its out-of-year scores
    sub = np.nonzero(last_test)[0]; sub = sub[rng.permutation(sub.size)[:60000]]; imp = permutation_importance(last_model, X[sub], Y[sub], scoring="average_precision", n_repeats=3, random_state=SEED)
    out["leans_on"] = [{"measure": NAMES[FEATS[i]], "weight": round(float(imp.importances_mean[i]), 4)} for i in np.argsort(-imp.importances_mean)[:12]]
    te_all = np.isfinite(score_all); Xs = np.nan_to_num(X[te_all], nan=-999.0); tree = DecisionTreeRegressor(max_depth=3, min_samples_leaf=3000, random_state=SEED).fit(Xs, score_all[te_all]); leaf = tree.apply(Xs); tr_ = tree.tree_; leaves = []
    def walk(node, conds):
        if tr_.children_left[node] == -1:
            m = leaf == node; leaves.append({"situation": " and ".join(conds) or "all", "rows": int(m.sum()), "runners_per_100": round(100 * float(Y[te_all][m].mean()), 1), "fell_first_per_100": round(100 * float(FELL[te_all][m].mean()), 1), "after_60_vs_average_pct": round(float(np.nanmean(X60[te_all][m])), 2), "model_score": round(float(score_all[te_all][m].mean()), 3)}); return
        nm = NAMES[FEATS[tr_.feature[node]]]; th_ = float(tr_.threshold[node]); walk(tr_.children_left[node], conds + [f"{nm} at or under {th_:.2f}"]); walk(tr_.children_right[node], conds + [f"{nm} over {th_:.2f}"])
    walk(0, []); out["favourite_situations"] = sorted(leaves, key=lambda z: -z["model_score"]); out["_meta"]["any_stock_runners_per_100_test_rows"] = round(100 * float(Y[te_all].mean()), 1)
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main(own="--own" in sys.argv)

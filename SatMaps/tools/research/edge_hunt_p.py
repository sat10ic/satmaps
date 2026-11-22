#!/usr/bin/env python3
"""Edge hunt P (22 Nov 2026): edge hunt O2's market-state lead (market line up more than 2.76% over 20 sessions) and its combination model, on 2011-2020.
Registration: design/EDGE_HUNT_P_PREREG_2026-11-22.md (md5 checked before anything runs). edge_hunt_o.py is imported, not edited; its feature block is copied
unchanged into build() and checked against edge hunt O's own source text (--check).
Usage, from SatMaps/, one heavy step at a time (the machine allows about 6 years of sessions per process):
  BHAV=<joined store> EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_p.py --slice A    (then B, then C: feature rows to the scratch folder)
  ... python3 tools/research/edge_hunt_p.py --check     (copied features against edge hunt O's code on a 2021 evening)
  ... python3 tools/research/edge_hunt_p.py --eval      (stitch, Part 1, Part 2 -> design/data/edge_hunt_p.json; no price load)
Scratch rows go to $EDGE_LONG_CACHE/edge_p (never committed)."""
import hashlib, inspect, json, os, sys, textwrap, warnings
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
import edge_hunt_o as O
from edge_hunt_o import FEATS, NAMES, pct_rank, LONG, STEP, TOPN, SEED
REG = ROOT / "design" / "EDGE_HUNT_P_PREREG_2026-11-22.md"; REG_MD5 = "d686c211ebd9fdfa8aa8a936b70fc549"; OUT = ROOT / "design" / "data" / "edge_hunt_p.json"
SCR = Path(os.environ.get("EDGE_LONG_CACHE", "/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/edge_long")) / "edge_p"
SLICES = {"A": ("2010-01-01", "2015-12-31"), "B": ("2014-06-01", "2020-05-31"), "C": ("2018-11-01", "2021-04-30")}
YEARS = tuple(str(y) for y in range(2014, 2021)); P1_YEARS = tuple(str(y) for y in range(2011, 2021)); THR = 2.76; DRAWS = 2000
LOW_FLOOR = 100   # added after slice A showed most 2011-13 evenings under O's 200 usable stocks: slices keep 100+, the registered analysis keeps 200+, the 100+ look is labelled after-the-run
MKT = [k for k in FEATS if k.startswith("m_")]; DELIV = ["deliv10", "deliv_today", "deliv_share"]; fi = {k: i for i, k in enumerate(FEATS)}


def guard():
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")


def load(since, until):
    os.environ["STALK_SINCE"] = since; os.environ["STALK_UNTIL"] = until
    import panel_ca, asym_core as A
    P = panel_ca.load_panel()
    try: fund = A.fund_symbol_mask(P); fund_from = "asym_core.fund_symbol_mask on this slice"
    except Exception:                                    # as edge_hunt_o.py: the frozen screen can fail on a long slice
        import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        fund = np.array([str(s) in fs for s in P.syms]); fund_from = "edge hunt F's fund list (the frozen screen failed on this slice)"
    return P, fund, fund_from


def build(P, fund, ts=None, own=True, floor=200):
    """edge_hunt_o.main lines 44 and 51-95, copied unchanged except: the evenings are `ts` when given (else O's own grid), and each row also carries its
    symbol and whether it sits in the 'unknown' group; skipped evenings (fewer than `floor` usable stocks; O's is 200) are listed, and each row carries its evening's usable-stock count"""
    import patterns_core as PC
    dates = [str(d) for d in P.dates]; T, N = P.T, P.N; AC, AO, AH, AL, C, V, TO, DQ, NT, AV, RG = P.AC, P.AO, P.AH, P.AL, P.C, P.V, P.TO, P.DQ, P.NT, P.AV, P.rng; th = np.asarray(P.th)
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
    X, Y, FELL, X60, TT, ENTRY = [], [], [], [], [], []; SYM, UNK, NG, skipped = [], [], [], []; q_id = getattr(P, "q_id", -1)
    for t in (range(lo + 61, T - 1 - LONG, STEP) if ts is None else ts):
        u = U[t]; e = t + 1
        with np.errstate(all="ignore"):
            o = AO[e]; path = AC[e:e + LONG] / o - 1; good = u & np.isfinite(o) & (AH[e] != AL[e]) & np.isfinite(path[LONG - 1])
            if good.sum() < floor: skipped.append(dates[t]); continue
            usual0 = np.nanmean(RG[t - 19:t + 1], axis=0); upt = 6.0 * usual0 / 100 if own else O.UP; dnt = -3.0 * usual0 / 100 if own else O.DN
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
        SYM.append(np.array([str(P.syms[j]) for j in idx])); UNK.append(th[idx] == q_id); NG.append(np.full(idx.size, idx.size))
    return {"X": np.vstack(X), "Y": np.concatenate(Y).astype(int), "FELL": np.concatenate(FELL), "X60": np.concatenate(X60), "TT": np.concatenate(TT), "YR": np.concatenate(ENTRY),
            "SYM": np.concatenate(SYM), "UNK": np.concatenate(UNK), "NG": np.concatenate(NG), "skipped": np.array(skipped), "dates": np.array(dates)}


def run_slice(name):
    guard(); since, until = SLICES[name]; import bhav_store as B
    gdates = [str(d) for d, _ in B.sessions()]; P, fund, fund_from = load(since, until); dates = [str(d) for d in P.dates]; g0 = gdates.index(dates[0])
    assert gdates[g0:g0 + len(dates)] == dates, "slice sessions are not a run of the store's sessions"
    import patterns_core as PC
    lo = PC.LEAD + 5; ts = [t for t in range(lo + 61, P.T - 1 - LONG) if (g0 + t) % STEP == 0]     # one grid of every third session, counted from the store's first session
    R = build(P, fund, ts, floor=LOW_FLOOR); R["gTT"] = R["TT"] + g0; R["gdates"] = np.array(gdates); SCR.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(SCR / f"slice_{name}.npz", **R, fund_from=np.array(fund_from), symbols=np.array(len(P.syms)), sessions=np.array(P.T))
    print(name, dates[0], dates[-1], "rows", len(R["Y"]), "evenings", len(set(R["TT"].tolist())), "skipped", len(R["skipped"]), fund_from)


def check():
    """the copied block against edge hunt O's own source text, on the same panel and a 2021 evening (O2's start date, a shorter end)"""
    guard(); P, fund, fund_from = load("2020-04-01", "2021-12-31"); import patterns_core as PC
    src = inspect.getsource(O.main); a = src[src.index("P = panel_ca.load_panel(); ") + len("P = panel_ca.load_panel(); "):src.index("    try: fund")]
    b = src[src.index("    groups = sorted"):src.index("    X = np.vstack")]; hdr = "for t in range(lo + 61, T - 1 - LONG, STEP):"; assert hdr in b; b = b.replace(hdr, "for t in [T_CHECK]:")
    lo = PC.LEAD + 5; t0 = next(t for t in range(lo + 61, P.T - 1 - LONG, STEP) if str(P.dates[t])[:4] == "2021")
    ns = {"np": np, "P": P, "fund": fund, "PC": PC, "LONG": LONG, "STEP": STEP, "own": True, "FEATS": FEATS, "pct_rank": pct_rank, "UP": O.UP, "DN": O.DN, "T_CHECK": t0}
    exec(textwrap.dedent(a.strip() + "\n") + textwrap.dedent(b), ns)
    mine = build(P, fund, [t0]); Xo = ns["X"][0]; Xm = mine["X"]
    same = Xo.shape == Xm.shape and bool(np.array_equal(Xo, Xm, equal_nan=True)) and bool(np.array_equal(ns["Y"][0].astype(int), mine["Y"])) and bool(np.array_equal(ns["FELL"][0], mine["FELL"]))
    res = {"evening": str(P.dates[t0]), "panel": f"{P.dates[0]} .. {P.dates[-1]}", "rows": int(Xm.shape[0]), "measures": int(Xm.shape[1]), "identical_features_runner_fall": same, "fund_list": fund_from}
    SCR.mkdir(parents=True, exist_ok=True); (SCR / "check.json").write_text(json.dumps(res, indent=1)); print(res)
    if not same: raise SystemExit("the copied feature code does not match edge hunt O")


# ---------------- evaluation (no price load) ----------------
def stitch(floor=200):
    """rows of every slice, each evening from the earliest slice that built it; then only evenings with at least `floor` usable stocks (registered: 200, O's rule)"""
    S = {k: dict(np.load(SCR / f"slice_{k}.npz", allow_pickle=False)) for k in SLICES}; gdates = S["A"]["gdates"].tolist(); parts = []; last = -1; overlap = {}
    for k in SLICES:
        R = S[k]; keep = R["gTT"] > last; parts.append({q: R[q][keep] for q in ("X", "Y", "FELL", "X60", "gTT", "YR", "SYM", "UNK", "NG")}); last = int(R["gTT"].max())
    # the evenings two slices both cover: features from each slice, rows matched by symbol
    for a, b in (("A", "B"), ("B", "C")):
        Ra, Rb = S[a], S[b]; common = sorted(set(Ra["gTT"].tolist()) & set(Rb["gTT"].tolist())); diffs = np.zeros(len(FEATS)); n = 0; only_a = only_b = 0; lab = 0
        for g in common:
            ia = np.nonzero(Ra["gTT"] == g)[0]; ib = np.nonzero(Rb["gTT"] == g)[0]; ma = {s: i for s, i in zip(Ra["SYM"][ia].tolist(), ia)}; mb = {s: i for s, i in zip(Rb["SYM"][ib].tolist(), ib)}
            both = sorted(set(ma) & set(mb)); only_a += len(set(ma) - set(mb)); only_b += len(set(mb) - set(ma))
            xa = Ra["X"][[ma[s] for s in both]].astype(float); xb = Rb["X"][[mb[s] for s in both]].astype(float); n += len(both)
            close = np.isclose(xa, xb, rtol=1e-4, atol=1e-5) | (np.isnan(xa) & np.isnan(xb)); diffs += (~close).sum(0)
            lab += int((Ra["Y"][[ma[s] for s in both]] != Rb["Y"][[mb[s] for s in both]]).sum() + (Ra["FELL"][[ma[s] for s in both]] != Rb["FELL"][[mb[s] for s in both]]).sum())
        overlap[f"{a}-{b}"] = {"evenings": len(common), "dates": [gdates[g] for g in common], "rows_matched": n, "rows_only_in_" + a: only_a, "rows_only_in_" + b: only_b, "runner_or_fall_labels_differing": lab,
                               "values_differing_by_measure": {NAMES[FEATS[i]]: int(diffs[i]) for i in range(len(FEATS)) if diffs[i] > 0}}
    D = {q: np.concatenate([p[q] for p in parts]) for q in parts[0]}; m = (D["YR"] >= 2011) & (D["YR"] <= 2020) & (D["NG"] >= floor); D = {q: v[m] for q, v in D.items()}
    meta = {k: {"sessions": f"{SLICES[k][0]} .. {SLICES[k][1]}", "rows_built": int(len(S[k]["Y"])), "evenings_built": int(len(set(S[k]["gTT"].tolist()))), "evenings_built_with_100_or_more_usable_stocks": int(len(set(S[k]["gTT"].tolist()))), "of_them_under_200": int(len(set(S[k]["gTT"][S[k]["NG"] < 200].tolist()))), "evenings_under_100_not_built": S[k]["skipped"].tolist(),
                "fund_list": str(S[k]["fund_from"]), "symbols": int(S[k]["symbols"]), "sessions_loaded": int(S[k]["sessions"])} for k in SLICES}
    return D, gdates, overlap, meta


def boot_ci(v, rng):
    v = np.asarray(v, float); idx = rng.integers(0, len(v), (DRAWS, len(v))); m = v[idx].mean(1) * 100
    return [round(100 * float(v.mean()), 1), round(float(np.percentile(m, 5)), 1), round(float(np.percentile(m, 95)), 1)]


def boot_gap(a, b, rng):
    """difference of means (a - b) in per-100, resampling the evenings of each group; None if a group is empty"""
    a = np.asarray(a, float); b = np.asarray(b, float)
    if not len(a) or not len(b): return None
    d = (a[rng.integers(0, len(a), (DRAWS, len(a)))].mean(1) - b[rng.integers(0, len(b), (DRAWS, len(b)))].mean(1)) * 100
    return [round(100 * float(a.mean() - b.mean()), 2), round(float(np.percentile(d, 5)), 2), round(float(np.percentile(d, 95)), 2)]


def evenings(D):
    """one record per evening: market state, and runners / early falls for any stock and for the slow strength list"""
    out = []
    for g in np.unique(D["gTT"]):
        m = np.nonzero(D["gTT"] == g)[0]; x = D["X"][m]; ry = x[:, fi["rkyear"]]; top = m[np.argsort(-np.nan_to_num(ry, nan=-1e9))[:TOPN]]
        out.append({"g": int(g), "year": int(D["YR"][m[0]]), "ret20": float(x[0, fi["m_ret20"]]), "breadth": float(x[0, fi["m_breadth"]]), "spread": float(x[0, fi["m_spread"]]),
                    "any_run": float(D["Y"][m].mean()), "any_fell": float(D["FELL"][m].mean()), "slow_run": float(D["Y"][top].mean()), "slow_fell": float(D["FELL"][top].mean()), "n": int(m.size)})
    return out


def part1(E, rng):
    res = {"threshold_pct": THR, "evenings": len(E), "by_population": {}}
    def split(rows, pop):
        hi = [r for r in rows if r["ret20"] > THR]; lo_ = [r for r in rows if not r["ret20"] > THR]
        blk = {"evenings_above": len(hi), "evenings_other": len(lo_)}
        for k in ("run", "fell"):
            blk[f"{k}_above"] = boot_ci([r[f"{pop}_{k}"] for r in hi], rng) if hi else None; blk[f"{k}_other"] = boot_ci([r[f"{pop}_{k}"] for r in lo_], rng) if lo_ else None
            blk[f"{k}_difference"] = boot_gap([r[f"{pop}_{k}"] for r in hi], [r[f"{pop}_{k}"] for r in lo_], rng)
        return blk
    for pop in ("any", "slow"):
        P = split(E, pop); yrs = {y: split([r for r in E if r["year"] == int(y)], pop) for y in P1_YEARS}
        run_yes = sum(1 for y in P1_YEARS if yrs[y]["run_difference"] is not None and yrs[y]["run_difference"][0] > 0); fell_yes = sum(1 for y in P1_YEARS if yrs[y]["fell_difference"] is not None and yrs[y]["fell_difference"][0] < 0)
        ok = P["run_difference"][1] > 0 and P["fell_difference"][2] < 0 and run_yes >= 7 and fell_yes >= 7
        brd = {}
        for nm, cond in (("60 or more", lambda b: b >= 60), ("40 or less", lambda b: b <= 40), ("between", lambda b: 40 < b < 60)):
            rr = [r for r in E if np.isfinite(r["breadth"]) and cond(r["breadth"])]
            brd[nm] = {"evenings": len(rr), "runners_per_100": boot_ci([r[f"{pop}_run"] for r in rr], rng) if rr else None, "early_falls_per_100": boot_ci([r[f"{pop}_fell"] for r in rr], rng) if rr else None,
                       "by_year": {y: {"evenings": len(z), "runners_per_100": round(100 * float(np.mean([r[f"{pop}_run"] for r in z])), 1), "early_falls_per_100": round(100 * float(np.mean([r[f"{pop}_fell"] for r in z])), 1)} if z else None
                                   for y in P1_YEARS for z in [[r for r in rr if r["year"] == int(y)]]}}
        branch = split([r for r in E if 10.72 < r["spread"] <= 12.30], pop)
        res["by_population"][pop] = {"pooled": P, "by_year": yrs, "years_runner_difference_above_zero": run_yes, "years_fall_difference_below_zero": fell_yes,
                                     "reading": "holds on unseen years" if ok else "not shown here", "by_breadth": brd, "secondary_inside_O2_branch_spread_10.72_to_12.30": branch}
    return res


class _Cols:
    """a fitted model that sees only the columns `use` (permutation importance still shuffles every column; a left-out one scores 0)"""
    _estimator_type = "classifier"
    def __init__(self, m, use): self.m, self.use = m, use
    def fit(self, X, y): self.m.fit(X[:, self.use], y); self.classes_ = self.m.classes_; return self
    def predict_proba(self, X): return self.m.predict_proba(X[:, self.use])
    def predict(self, X): return self.m.predict(X[:, self.use])
    def decision_function(self, X): return self.m.decision_function(X[:, self.use])
    def get_params(self, deep=False): return {"m": self.m, "use": self.use}
    def __sklearn_tags__(self): return self.m.__sklearn_tags__()


def walk(X, Y, FELL, X60, TT, YR, dates, years, rng, importance_every_fold=False, min_train=50000):
    """edge_hunt_o.main lines 98-131 (folds, scoring, bootstrap, importance, favourite situations), unchanged except: test years and the reading's year count are
    parameters, TT/dates may be the store's global session index, and the weights can be reported for every fold"""
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.inspection import permutation_importance
    from sklearn.tree import DecisionTreeRegressor
    out = {"years": {}}; per_evening = []; score_all = np.full(len(Y), np.nan); last_model = None; last_test = None; fold_weights = {}; left_out = {}
    for yr in years:
        first = next((i for i, d in enumerate(dates) if d[:4] == yr), None); te = YR == int(yr); tr = TT + LONG + 1 < first
        if te.sum() == 0 or tr.sum() < min_train: out["years"][yr] = {"note": "not enough rows", "train_rows": int(tr.sum()), "test_rows": int(te.sum())}; print("fold", yr, "not scored", int(tr.sum()), flush=True); continue
        # sklearn's binning raises on a column with fewer than two distinct values in training (the delivery measures before late 2019); such a column
        # can never be split on, so it is left out of that fold's fit and given weight 0; with every column usable this is O's fit exactly
        use = [i for i in range(X.shape[1]) if np.unique(X[tr][:, i][np.isfinite(X[tr][:, i])]).size >= 2]; left_out[yr] = [FEATS[i] for i in range(X.shape[1]) if i not in use]
        print("fold", yr, "train", int(tr.sum()), "test", int(te.sum()), flush=True); model = _Cols(HistGradientBoostingClassifier(max_depth=4, learning_rate=0.05, max_iter=300, min_samples_leaf=200, l2_regularization=1.0, random_state=SEED), use).fit(X[tr], Y[tr])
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
        if importance_every_fold and yr != years[-1]:
            fr = np.random.default_rng(SEED); sub = np.nonzero(te)[0]; sub = sub[fr.permutation(sub.size)[:60000]]; imp = permutation_importance(model, X[sub], Y[sub], scoring="average_precision", n_repeats=3, random_state=SEED)
            fold_weights[yr] = [{"measure": NAMES[FEATS[i]], "weight": round(float(imp.importances_mean[i]), 4)} for i in np.argsort(-imp.importances_mean)[:5]]
    def boot(key_a, key_b):
        a = np.array([r[key_a] for r in per_evening]); b = np.array([r[key_b] for r in per_evening]); n = len(a); idx = rng.integers(0, n, (2000, n)); d = (a[idx].mean(1) - b[idx].mean(1)) * 100
        return {"difference_per_100": round(100 * float(a.mean() - b.mean()), 2), "range90": [round(float(np.percentile(d, 5)), 2), round(float(np.percentile(d, 95)), 2)]}
    pooled = {"test_evenings": len(per_evening), **{k: round(100 * float(np.mean([r[k + "_run"] for r in per_evening])), 1) for k in ("model", "strong63", "strongyear")}, "any_stock": round(100 * float(np.mean([r["base_run"] for r in per_evening])), 1),
              "model_minus_strong63": boot("model_run", "strong63_run"), "model_minus_strongyear": boot("model_run", "strongyear_run"), "model_minus_any_stock": boot("model_run", "base_run"),
              "after_60_vs_average_pct": {k: round(float(np.mean([r[k + "_x60"] for r in per_evening])), 2) for k in ("model", "strong63", "strongyear")},
              "fell_first_per_100": {**{k: round(100 * float(np.mean([r[k + "_fell"] for r in per_evening])), 1) for k in ("model", "strong63", "strongyear")}, "any_stock": round(100 * float(np.mean([r["base_fell"] for r in per_evening])), 1)}}
    yrs_ok = [y for y in years if "model" in out["years"].get(y, {})]; wins = sum(1 for y in yrs_ok if out["years"][y]["model"]["runners_per_100"] > max(out["years"][y]["strong63"]["runners_per_100"], out["years"][y]["strongyear"]["runners_per_100"]))
    out["pooled"] = pooled; out["years_ahead_of_both"] = wins; out["years_scored"] = len(yrs_ok)
    sub = np.nonzero(last_test)[0]; sub = sub[rng.permutation(sub.size)[:60000]]; imp = permutation_importance(last_model, X[sub], Y[sub], scoring="average_precision", n_repeats=3, random_state=SEED)
    order = np.argsort(-imp.importances_mean); out["leans_on"] = [{"measure": NAMES[FEATS[i]], "key": FEATS[i], "weight": round(float(imp.importances_mean[i]), 4)} for i in order[:12]]
    out["first_market_measure_rank"] = int(next(r for r, i in enumerate(order) if FEATS[i] in MKT) + 1); out["weights_other_folds_top5"] = fold_weights; out["measures_left_out_of_fit_by_fold"] = left_out
    te_all = np.isfinite(score_all); Xs = np.nan_to_num(X[te_all], nan=-999.0); tree = DecisionTreeRegressor(max_depth=3, min_samples_leaf=3000, random_state=SEED).fit(Xs, score_all[te_all]); leaf = tree.apply(Xs); tr_ = tree.tree_; leaves = []
    def walk_(node, conds):
        if tr_.children_left[node] == -1:
            m = leaf == node; leaves.append({"situation": " and ".join(conds) or "all", "rows": int(m.sum()), "runners_per_100": round(100 * float(Y[te_all][m].mean()), 1), "fell_first_per_100": round(100 * float(FELL[te_all][m].mean()), 1), "after_60_vs_average_pct": round(float(np.nanmean(X60[te_all][m])), 2), "model_score": round(float(score_all[te_all][m].mean()), 3)}); return
        nm = NAMES[FEATS[tr_.feature[node]]]; th_ = float(tr_.threshold[node]); walk_(tr_.children_left[node], conds + [f"{nm} at or under {th_:.2f}"]); walk_(tr_.children_right[node], conds + [f"{nm} over {th_:.2f}"])
    walk_(0, []); out["favourite_situations"] = sorted(leaves, key=lambda z: -z["model_score"]); out["any_stock_runners_per_100_test_rows"] = round(100 * float(Y[te_all].mean()), 1)
    return out


def evaluate():
    guard(); D, gdates, overlap, meta = stitch(); rng = np.random.default_rng(SEED)
    out = {"_meta": {"built_by": "tools/research/edge_hunt_p.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "runner": "+6 usual daily moves before -3 (own units), within 60 sessions of the next open",
                     "rows": int(len(D["Y"])), "evenings": int(len(set(D["gTT"].tolist()))), "measures": len(FEATS), "slices": meta, "slice_overlap_check": overlap,
                     "runners_per_100_all_rows": round(100 * float(D["Y"].mean()), 2), "fell_first_per_100_all_rows": round(100 * float(D["FELL"].mean()), 2)}}
    if (SCR / "check.json").exists(): out["_meta"]["feature_copy_check"] = json.loads((SCR / "check.json").read_text())
    cov = {}
    for y in P1_YEARS:
        m = D["YR"] == int(y); cov[y] = {"rows": int(m.sum()), "evenings": int(len(set(D["gTT"][m].tolist()))), "unknown_group_share_pct": round(100 * float(D["UNK"][m].mean()), 1),
                                         "measures_present_pct": {k: round(100 * float(np.isfinite(D["X"][m][:, fi[k]]).mean()), 1) for k in FEATS}}
    out["coverage_by_entry_year"] = cov
    E = evenings(D); out["part1"] = part1(E, np.random.default_rng(SEED + 1))
    out["part1"]["evenings_by_year"] = {y: {"evenings": sum(1 for r in E if r["year"] == int(y)), "above_threshold": sum(1 for r in E if r["year"] == int(y) and r["ret20"] > THR)} for y in P1_YEARS}
    W = walk(D["X"], D["Y"], D["FELL"], D["X60"], D["gTT"], D["YR"], gdates, YEARS, rng, importance_every_fold=True); p = W["pooled"]
    passed = W["years_ahead_of_both"] >= 5 and p["model_minus_strong63"]["range90"][0] > 0 and p["model_minus_strongyear"]["range90"][0] > 0
    W["reading"] = {"years_ahead_of_both": W["years_ahead_of_both"], "of": W["years_scored"], "word": "the combination adds something" if passed else "not shown here",
                    "leans_on_market_first": "yes" if W["leans_on"][0]["key"] in MKT else "no"}
    out["part2"] = W; OUT.write_text(json.dumps(out, indent=1), encoding="utf-8"); print("part2 written", flush=True)
    Xn = D["X"].copy(); Xn[:, [fi[k] for k in DELIV]] = np.nan          # reported only: delivery measures blanked on every row
    S = walk(Xn, D["Y"], D["FELL"], D["X60"], D["gTT"], D["YR"], gdates, YEARS, np.random.default_rng(SEED)); out["part2_no_delivery_reported_only"] = {k: S[k] for k in ("years", "pooled", "years_ahead_of_both", "leans_on", "first_market_measure_rank")}
    print("no-delivery look done", flush=True)
    # after the run, not registered (added once the pause ended): the registered rows, folds with under 50,000 training rows scored anyway down to 10,000
    W2 = walk(D["X"], D["Y"], D["FELL"], D["X60"], D["gTT"], D["YR"], gdates, YEARS, np.random.default_rng(SEED), min_train=10000)
    out["after_the_run_not_registered_small_training"] = {"why": "the registered rule leaves a fold unscored under 50,000 training rows; this look scores folds down to 10,000", **{k: W2[k] for k in ("years", "pooled", "years_ahead_of_both", "years_scored", "leans_on", "first_market_measure_rank")}}
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8"); print("small-training look done", flush=True)
    # after the run, not registered: O's 200-usable-stocks floor removes most 2011-13 evenings, so the same two parts on evenings with 100 or more
    D1, _, _, _ = stitch(100); E1 = evenings(D1); W1 = walk(D1["X"], D1["Y"], D1["FELL"], D1["X60"], D1["gTT"], D1["YR"], gdates, YEARS, np.random.default_rng(SEED))
    out["after_the_run_not_registered_floor_100"] = {"why": "edge hunt O's rule skips an evening with fewer than 200 usable stocks; in 2011-13 most evenings have fewer, so this look keeps evenings with 100 or more (the top 20 is then up to a fifth of the universe)",
        "rows": int(len(D1["Y"])), "evenings": int(len(set(D1["gTT"].tolist()))), "evenings_by_year": {y: sum(1 for r in E1 if r["year"] == int(y)) for y in P1_YEARS},
        "part1": part1(E1, np.random.default_rng(SEED + 1)), "part2": {k: W1[k] for k in ("years", "pooled", "years_ahead_of_both", "years_scored", "leans_on", "first_market_measure_rank", "favourite_situations")}}
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8"); print(json.dumps({"part1": {k: {q: v[q] for q in ("pooled", "years_runner_difference_above_zero", "years_fall_difference_below_zero", "reading")} for k, v in out["part1"]["by_population"].items()},
                                                                                "part2": {"years": W["years"], "pooled": p, "reading": W["reading"], "leans_on": W["leans_on"]}}, indent=1))


def reproduce_o2():
    """second route, if the machine allows the 2020-2026 load: this script's build + walk in edge hunt O2's setting, against design/data/edge_hunt_o2.json"""
    guard(); P, fund, fund_from = load("2020-04-01", "2026-11-20"); R = build(P, fund); dates = [str(d) for d in P.dates]
    W = walk(R["X"], R["Y"], R["FELL"], R["X60"], R["TT"], R["YR"], dates, ("2023", "2024", "2025", "2026"), np.random.default_rng(SEED)); o2 = json.loads((ROOT / "design" / "data" / "edge_hunt_o2.json").read_text())
    cmp = {"rows": [int(len(R["Y"])), o2["_meta"]["rows"]], "pooled": [W["pooled"], o2["pooled"]], "years": {y: [W["years"][y], o2["years"][y]] for y in W["years"]}, "leans_on_top3": [[z["measure"] for z in W["leans_on"][:3]], [z["measure"] for z in o2["leans_on"][:3]]]}
    cmp["identical_pooled_and_years"] = W["pooled"] == o2["pooled"] and all(W["years"][y] == o2["years"][y] for y in W["years"]) and int(len(R["Y"])) == o2["_meta"]["rows"]
    (SCR / "reproduce_o2.json").write_text(json.dumps(cmp, indent=1)); print(json.dumps(cmp, indent=1)[:3000])


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--slice" in a: run_slice(a[a.index("--slice") + 1])
    elif "--check" in a: check()
    elif "--reproduce-o2" in a: reproduce_o2()
    elif "--eval" in a: evaluate()
    else: print(__doc__)

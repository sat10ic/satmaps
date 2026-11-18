#!/usr/bin/env python3
"""Edge hunt F (18 Nov 2026): a slow momentum portfolio, no stop-losses, 2011 to 2026. EXPLORATORY until read.

Registration: design/EDGE_HUNT_F_PREREG_2026-11-18.md (committed before any run; md5-guarded).
  --block I   load block I of the joined store with panel_ca and save its arrays (own process: the loader reads BHAV / STALK_* at import)
  --run       stitch the blocks into one adjusted series, run the portfolios and benchmarks, write the JSON, the report and a picture
Usage, from SatMaps/: BHAV=<joined store> python3 tools/research/edge_hunt_f.py --block I | --run
"""
import argparse, hashlib, json, os, sys, warnings
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
REG = ROOT / "design" / "EDGE_HUNT_F_PREREG_2026-11-18.md"; REG_MD5 = "a30fcf3f9f5f72e5b33b14c24471c958"
OUT = ROOT / "design" / "data" / "edge_hunt_f.json"; MD = ROOT / "design" / "EDGE_HUNT_F_2026-11-18.md"
CACHE = Path(os.environ.get("EDGE_LONG_CACHE", "/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/edge_long")) / "f_blocks"
BLOCK, OVER = 800, 40
EQ0 = 150000.0; N_RANDOM = 200
SPECS = {"MOM12_1": dict(look=252, k=15, buf=30, trend=False), "MOM6_1": dict(look=126, k=15, buf=30, trend=False), "MOM12_1_TREND": dict(look=252, k=15, buf=30, trend=True), "MOM12_1_TOP8": dict(look=252, k=8, buf=16, trend=False)}
WORDS = {"MOM12_1": "Top 15 by 12-month strength", "MOM6_1": "Top 15 by 6-month strength", "MOM12_1_TREND": "Top 15 by 12-month strength, in cash when the market is weak", "MOM12_1_TOP8": "Top 8 by 12-month strength",
         "ALL": "Every liquid stock, equal weight", "RANDOM": "15 random liquid stocks (median of 200)"}


def check_registration():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration changed (md5 {h} != {REG_MD5}); refusing to run")


def block_bounds():
    import bhav_store as B
    ds = [d for d, _ in B.sessions()]; out = []; lo = 0
    while lo < len(ds) - OVER:
        hi = min(lo + BLOCK - 1, len(ds) - 1); out.append((ds[lo], ds[hi])); lo = hi - OVER + 1
        if hi == len(ds) - 1: break
    return out


def do_block(i):
    since, until = block_bounds()[i]; os.environ["STALK_SINCE"] = since; os.environ["STALK_UNTIL"] = until
    import panel_ca, asym_core as A
    P = panel_ca.load_panel(); CACHE.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(CACHE / f"b{i}.npz", dates=np.array([str(d) for d in P.dates]), syms=np.array(P.syms), AC=P.AC.astype(np.float64), AO=P.AO.astype(np.float64), C=P.C.astype(np.float32), TO=P.TO.astype(np.float32),
                        rng=P.rng.astype(np.float32), fund=A.fund_symbol_mask(P))
    print("block", i, since, until, P.T, P.N, flush=True)


def stitch():
    files = sorted(CACHE.glob("b*.npz"), key=lambda p: int(p.stem[1:])); blocks = [np.load(f, allow_pickle=False) for f in files]
    dates = sorted({d for b in blocks for d in b["dates"].tolist()}); syms = sorted({s for b in blocks for s in b["syms"].tolist()}); di = {d: i for i, d in enumerate(dates)}; si = {s: i for i, s in enumerate(syms)}
    T, N = len(dates), len(syms); AC = np.full((T, N), np.nan); AO = np.full((T, N), np.nan); C = np.full((T, N), np.nan, np.float32); TO = np.full((T, N), np.nan, np.float32); RG = np.full((T, N), np.nan, np.float32); fund = np.zeros(N, bool)
    for b in blocks[::-1]:                     # newest block first: its adjusted scale is the reference; older blocks are scaled to match on the overlap
        rows = np.array([di[d] for d in b["dates"].tolist()]); cols = np.array([si[s] for s in b["syms"].tolist()]); ac = b["AC"]; ao = b["AO"]; scale = np.ones(cols.size)
        have = np.isfinite(AC[np.ix_(rows, cols)]) & np.isfinite(ac)        # sessions already filled by the newer block
        for k in range(cols.size):
            idx = np.nonzero(have[:, k])[0]
            if idx.size: u = idx[-1]; scale[k] = AC[rows[u], cols[k]] / ac[u, k]
        new = ~np.isfinite(AC[np.ix_(rows, cols)])
        sub = AC[np.ix_(rows, cols)]; sub[new] = (ac * scale)[new]; AC[np.ix_(rows, cols)] = sub
        sub = AO[np.ix_(rows, cols)]; sub[new] = (ao * scale)[new]; AO[np.ix_(rows, cols)] = sub
        for arr, key in ((C, "C"), (TO, "TO"), (RG, "rng")):
            sub = arr[np.ix_(rows, cols)]; m = ~np.isfinite(sub); sub[m] = b[key][m]; arr[np.ix_(rows, cols)] = sub
        fund[cols] |= b["fund"]
    return dates, syms, AC, AO, C, TO, RG, fund


class Book:
    """whole shares bought at the open; accounting in adjusted-price units so bonus and split days need no share bookkeeping"""
    def __init__(self, cost): self.cash = EQ0; self.pos = {}; self.cost = cost; self.cost_paid = 0.0; self.trades = 0; self.closed = []; self.buy_day = {}; self.buy_val = {}
    def value(self, px): return self.cash + sum(n * px[j] for j, n in self.pos.items())
    def sell(self, j, px, u):
        n = self.pos.pop(j); v = n * px; self.cash += v * (1 - self.cost); self.cost_paid += v * self.cost; self.trades += 1
        self.closed.append((j, self.buy_day.pop(j), u, v * (1 - self.cost) - self.buy_val.pop(j)))
    def buy(self, j, budget, px_adj, px_raw, u):
        n_raw = int(np.floor(min(budget, self.cash / (1 + self.cost)) / px_raw))
        if n_raw <= 0: return False
        v = n_raw * px_raw; self.cash -= v * (1 + self.cost); self.cost_paid += v * self.cost; self.trades += 1; self.pos[j] = v / px_adj; self.buy_day[j] = u; self.buy_val[j] = v * (1 + self.cost); return True


def run_portfolio(D, spec, cost=0.002, exclude=(), replace_plan=None, seed=None, lock=False):
    """one continuous run. replace_plan (random benchmark): {rebalance index: number of holdings to replace}"""
    dates, AC, AO, C, liq, score, reb, b200 = D["dates"], D["AC"], D["AO"], D["C"], D["liq"], D["score"][spec["look"]], D["reb"], D["b200"]
    T = len(dates); B = Book(cost); last = np.full(AC.shape[1], np.nan); curve = np.full(T, np.nan); rng = np.random.default_rng(seed) if seed is not None else None
    ex = np.zeros(AC.shape[1], bool); ex[list(exclude)] = True; in_cash = False; replaced = {}; r_set = {r: i for i, r in enumerate(reb)}; RG = D["RG"]
    # lock rule (added after the first run): a bar with no range is locked at its limit: no buying on it, and no selling on it when it is under the last price
    can_buy = lambda u, j: not (lock and RG[u, j] == 0)
    can_sell = lambda u, j, last_: not (lock and RG[u, j] == 0 and np.isfinite(last_[j]) and AO[u, j] < last_[j])
    for u in range(reb[0], T):
        r = u - 1
        if r in r_set and u < T:                               # trade at the open of u on the ranking made at the close of r
            px_o = np.where(np.isfinite(AO[u]), AO[u], last); ok = liq[r] & ~ex & np.isfinite(score[r]) & np.isfinite(AO[u])
            order = np.argsort(-np.where(ok, score[r], -np.inf)); order = order[:int(ok.sum())]; rank = {int(j): i for i, j in enumerate(order)}; n_rep = 0
            if spec["trend"]:
                if b200[r] <= 40: in_cash = True
                elif b200[r] > 50: in_cash = False
            if spec["trend"] and in_cash:
                for j in list(B.pos):
                    if np.isfinite(px_o[j]) and can_sell(u, j, last): B.sell(j, px_o[j], u)
            else:
                eq = B.value(np.where(np.isfinite(px_o), px_o, 0.0))
                if rng is None:
                    for j in list(B.pos):
                        if rank.get(j, 10 ** 9) >= spec["buf"] and np.isfinite(px_o[j]) and can_sell(u, j, last): B.sell(j, px_o[j], u); n_rep += 1
                    cands = [int(j) for j in order if int(j) not in B.pos]
                else:
                    want = replace_plan.get(r, 0); held = [j for j in B.pos if np.isfinite(px_o[j])]; gone = [j for j in held if not ok[j]]
                    drop = gone + list(rng.permutation([j for j in held if ok[j]]))[:max(0, want - len(gone))]
                    for j in drop:
                        if can_sell(u, j, last): B.sell(j, px_o[j], u)
                    cands = [int(j) for j in rng.permutation(np.nonzero(ok)[0]) if int(j) not in B.pos]
                for j in cands:
                    if len(B.pos) >= spec["k"]: break
                    if not can_buy(u, j): continue
                    B.buy(j, eq / spec["k"], AO[u, j], AO[u, j] * C[u, j] / AC[u, j] if np.isfinite(C[u, j]) and np.isfinite(AC[u, j]) else np.nan, u)
            replaced[r] = n_rep
        last = np.where(np.isfinite(AC[u]), AC[u], last); curve[u] = B.cash + sum(n * (last[j] if np.isfinite(last[j]) else 0.0) for j, n in B.pos.items())
    open_pnl = [(j, B.buy_day[j], None, n * last[j] - B.buy_val[j]) for j, n in B.pos.items()]
    return {"curve": curve, "book": B, "replaced": replaced, "closed": B.closed + open_pnl}


def run_all_liquid(D, cost=0.002):
    """every liquid stock, equal weight, rebalanced monthly at the next open (fractional shares), cost on the value traded"""
    dates, AC, AO, liq, reb = D["dates"], D["AC"], D["AO"], D["liq"], D["reb"]; T, N = AC.shape; hold = np.zeros(N); cash = EQ0; last = np.full(N, np.nan); curve = np.full(T, np.nan); rs = set(reb)
    for u in range(reb[0], T):
        r = u - 1
        if r in rs:
            px = np.where(np.isfinite(AO[u]), AO[u], last); pxz = np.where(np.isfinite(px), px, 0.0); eq = cash + float(hold @ pxz); m = liq[r] & np.isfinite(AO[u])
            if m.any():
                tgt = np.zeros(N); tgt[m] = eq / m.sum() / px[m]; frozen = (hold > 0) & ~np.isfinite(AO[u]); tgt[frozen] = hold[frozen]
                traded = float(np.abs(tgt - hold) @ pxz); hold = tgt; cash = eq - float(hold @ pxz) - traded * cost
        last = np.where(np.isfinite(AC[u]), AC[u], last); curve[u] = cash + float(hold @ np.where(np.isfinite(last), last, 0.0))
    return curve


def summary(curve, dates, start):
    v = curve[start:]; d = dates[start:]; ok = np.isfinite(v); v = v[ok]; d = [x for x, o in zip(d, ok) if o]
    years = (np.datetime64(d[-1]) - np.datetime64(d[0])).astype(int) / 365.25; cagr = (v[-1] / EQ0) ** (1 / years) - 1
    pk = np.maximum.accumulate(v); dd = v / pk - 1; i = int(np.argmin(dd)); j = int(np.argmax(v[:i + 1])); rec = next((k for k in range(i, len(v)) if v[k] >= pk[i]), None)
    by = {}; prev = EQ0
    for y in sorted({x[:4] for x in d}):
        idx = [k for k, x in enumerate(d) if x[:4] == y]; by[y] = round(100 * (v[idx[-1]] / prev - 1), 1); prev = v[idx[-1]]
    return {"end_value_rs": round(float(v[-1])), "yearly_return_pct": round(100 * float(cagr), 1), "years": round(float(years), 1), "worst_drawdown_pct": round(100 * float(dd.min()), 1), "drawdown_from": d[j], "drawdown_low": d[i],
            "drawdown_recovered": d[rec] if rec is not None else None, "by_year_pct": by, "worst_year_pct": min(by.values())}


def month_ends(dates, first=253):
    months = [d[:7] for d in dates]; return [t for t in range(len(dates) - 1) if months[t] != months[t + 1] and t >= first]


def build_inputs(dates, AC, AO, C, TO, RG, fund, reb=None, looks=((252, 21), (126, 21)), liq_floor=500.0, price_floor=20.0, extra_days=()):
    """liquid mask, strength scores and the share of liquid stocks above their 200-session average on each rebalance day (and extra_days).
    score keys: the window (252, 126, ...) when the last 21 sessions are skipped, else '<window>_<skip>'."""
    T, N = AC.shape; reb = month_ends(dates) if reb is None else list(reb); liq = np.zeros((T, N), bool); score = {(a if b == 21 else f"{a}_{b}"): np.full((T, N), np.nan) for a, b in looks}; b200 = np.full(T, np.nan)
    with np.errstate(all="ignore"):
        cx = np.vstack([np.zeros((1, N)), np.cumsum(np.nan_to_num(AC), 0)]); cn = np.vstack([np.zeros((1, N)), np.cumsum(np.isfinite(AC), 0)])
        for r in sorted(set(reb) | set(extra_days)):
            med = np.nanmedian(TO[r - 19:r + 1], axis=0); hist = np.isfinite(AC[r - 251:r + 1]).sum(axis=0) >= 240; fl = np.nanmedian(RG[r - 249:r + 1], axis=0) < 0.4
            liq[r] = (med >= liq_floor) & (C[r] >= price_floor) & hist & np.isfinite(AC[r]) & ~fund & ~fl
            for a, b in looks: score[a if b == 21 else f"{a}_{b}"][r] = np.where(liq[r], AC[r - b] / AC[r - a] - 1, np.nan)
            ma200 = (cx[r + 1] - cx[r - 199]) / np.maximum(1, cn[r + 1] - cn[r - 199]); b200[r] = 100 * np.mean((AC[r] > ma200)[liq[r]]) if liq[r].any() else np.nan
    return {"dates": dates, "AC": AC, "AO": AO, "C": C, "liq": liq, "score": score, "reb": reb, "b200": b200, "RG": RG}


def study():
    import asym_core  # noqa: F401  (fund screens were applied per block)
    dates, syms, AC, AO, C, TO, RG, fund = stitch(); T, N = AC.shape
    D = build_inputs(dates, AC, AO, C, TO, RG, fund); liq, score, reb, b200 = D["liq"], D["score"], D["reb"], D["b200"]; start = reb[0] + 1
    out = {"_meta": {"built_by": "tools/research/edge_hunt_f.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions, {N} symbols)", "first_trade": dates[start],
                     "rebalances": len(reb), "liquid_stocks_first_last": [int(liq[reb[0]].sum()), int(liq[reb[-1]].sum())], "liquid_stocks_median": int(np.median([liq[r].sum() for r in reb])),
                     "notes": ["new buys are sized at a fifteenth (or an eighth) of the account; holdings are not trimmed back, so winners grow", "random portfolios replace as many holdings each month as the primary did, chosen at random",
                               "a holding that stops printing is carried at its last price"]}}
    allc = run_all_liquid(D); all5 = run_all_liquid(D, 0.005); A_ = summary(allc, dates, start); A5 = summary(all5, dates, start); out["ALL"] = dict(A_, yearly_return_pct_cost050=A5["yearly_return_pct"])
    prim = run_portfolio(D, SPECS["MOM12_1"]); ends = []
    for seed in range(1, N_RANDOM + 1): ends.append(run_portfolio(D, SPECS["MOM12_1"], replace_plan=prim["replaced"], seed=seed)["curve"][-1])
    ends = np.array(ends); yrs = A_["years"]; out["RANDOM"] = {"runs": N_RANDOM, "median_end_value_rs": round(float(np.median(ends))), "median_yearly_return_pct": round(100 * ((float(np.median(ends)) / EQ0) ** (1 / yrs) - 1), 1),
                                                                 "p95_yearly_return_pct": round(100 * ((float(np.percentile(ends, 95)) / EQ0) ** (1 / yrs) - 1), 1), "best_yearly_return_pct": round(100 * ((float(ends.max()) / EQ0) ** (1 / yrs) - 1), 1)}
    full_years = [y for y in A_["by_year_pct"] if "2011" <= y <= "2025"]
    for name, spec in SPECS.items():
        res = prim if name == "MOM12_1" else run_portfolio(D, spec); s = summary(res["curve"], dates, start); B = res["book"]
        by = {}
        for j, bd, sd, pnl in res["closed"]: by[j] = by.get(j, 0.0) + pnl
        top = sorted(by.items(), key=lambda kv: -kv[1])[:5]; total = res["curve"][-1] - EQ0
        wo = summary(run_portfolio(D, spec, exclude=[j for j, _ in top])["curve"], dates, start); c5 = summary(run_portfolio(D, spec, cost=0.005)["curve"], dates, start)
        held = [(sd if sd is not None else T - 1) - bd for j, bd, sd, pnl in res["closed"]]
        s.update(trades_a_year=round(B.trades / s["years"], 1), cost_a_year_rs=round(B.cost_paid / s["years"]), median_sessions_held=float(np.median(held)) if held else None, positions_opened=len(res["closed"]),
                 winners_per_100=round(100 * float(np.mean([p > 0 for _, _, _, p in res["closed"]])), 1), top5=[[syms[j], round(v)] for j, v in top], top5_share_of_result_pct=round(100 * sum(v for _, v in top) / total, 1) if total > 0 else None,
                 yearly_return_without_top5_pct=wo["yearly_return_pct"], yearly_return_pct_cost050=c5["yearly_return_pct"], worst_drawdown_pct_cost050=c5["worst_drawdown_pct"],
                 position_vs_random_pct=round(100 * float(np.mean(ends < res["curve"][-1])), 1) if name == "MOM12_1" else None,
                 years_beating_all=sum(s["by_year_pct"][y] > A_["by_year_pct"][y] for y in full_years), full_years=len(full_years),
                 months_in_cash=int(sum(1 for r in reb if b200[r] <= 40)) if spec["trend"] else None)
        need = 10 if len(full_years) >= 15 else int(np.ceil(2 * len(full_years) / 3))
        cond = {"yearly return 5+ points above every liquid stock": s["yearly_return_pct"] - A_["yearly_return_pct"] >= 5, f"beats it in {need} of {len(full_years)} full years": s["years_beating_all"] >= need,
                "above 95% of random portfolios": float(np.mean(ends < res["curve"][-1])) > 0.95, "still above it at 0.50% a side": c5["yearly_return_pct"] > A5["yearly_return_pct"],
                "still above it without its five best stocks": wo["yearly_return_pct"] > A_["yearly_return_pct"]}
        s["holds"] = all(cond.values()); s["failed"] = [k for k, v in cond.items() if not v]; out[name] = s
        if name == "MOM12_1":
            out["_curves"] = {"dates": (dates[start:][::5] + [dates[-1]]), "MOM12_1": [round(float(x)) for x in list(res["curve"][start:][::5]) + [res["curve"][-1]]], "ALL": [round(float(x)) for x in list(allc[start:][::5]) + [allc[-1]]]}
            j_now = sorted(res["book"].pos, key=lambda j: -res["book"].pos[j] * (AC[-1, j] if np.isfinite(AC[-1, j]) else 0)); out["holdings_now"] = [syms[j] for j in j_now]
            r = reb[-1]; ok = liq[r] & np.isfinite(score[252][r]); order = np.argsort(-np.where(ok, score[252][r], -np.inf))[:15]; out["top15_at_last_month_end"] = {"date": dates[r], "stocks": [[syms[j], round(100 * float(score[252][r][j]))] for j in order]}
    # ---- checks added after the first run (not registered; each is stricter than the registered run or a second route)
    chk = {}
    for name, spec in SPECS.items():
        r = run_portfolio(D, spec, lock=True); sm = summary(r["curve"], dates, start); r5 = summary(run_portfolio(D, spec, cost=0.005, lock=True)["curve"], dates, start)
        chk[name] = {"yearly_return_pct": sm["yearly_return_pct"], "worst_drawdown_pct": sm["worst_drawdown_pct"], "end_value_rs": sm["end_value_rs"], "worst_year_pct": sm["worst_year_pct"], "by_year_pct": sm["by_year_pct"],
                     "yearly_return_pct_cost050": r5["yearly_return_pct"], "years_beating_all": sum(sm["by_year_pct"][y] > A_["by_year_pct"][y] for y in full_years)}
        if name == "MOM12_1":
            ends_l = np.array([run_portfolio(D, spec, replace_plan=r["replaced"], seed=sd, lock=True)["curve"][-1] for sd in range(1, 101)]); chk[name]["position_vs_100_random_pct"] = round(100 * float(np.mean(ends_l < r["curve"][-1])), 1)
            by = {}
            for j, bd, sd_, pnl in r["closed"]: by[j] = by.get(j, 0.0) + pnl
            top = sorted(by.items(), key=lambda kv: -kv[1])[:5]; chk[name]["top5"] = [[syms[j], round(v)] for j, v in top]
            chk[name]["yearly_return_without_top5_pct"] = summary(run_portfolio(D, spec, exclude=[j for j, _ in top], lock=True)["curve"], dates, start)["yearly_return_pct"]
            out["_curves"]["MOM12_1_LOCK"] = [round(float(x)) for x in list(r["curve"][start:][::5]) + [r["curve"][-1]]]; out["holdings_now_lock_rule"] = [syms[j] for j in r["book"].pos]
    out["lock_rule"] = chk
    with np.errstate(all="ignore"):
        ret = np.vstack([np.zeros((1, N)), np.nan_to_num(AC[1:] / AC[:-1] - 1, nan=0.0)]); rr = np.where(ret > 0.205, 0.0, ret); AC3 = np.where(np.isfinite(AC), np.exp(np.cumsum(np.log1p(np.maximum(rr, -0.99)), 0)), np.nan)
        D3 = dict(D, AC=AC3, AO=AC3 * (AO / AC), score={k: np.full((T, N), np.nan) for k in (252, 126)})
        for r in reb:
            for look in (252, 126): D3["score"][look][r] = np.where(liq[r], AC3[r - 21] / AC3[r - look] - 1, np.nan)
        s3 = summary(run_portfolio(D3, SPECS["MOM12_1"], lock=True)["curve"], dates, start); a3 = summary(run_all_liquid(D3), dates, start)
        eq = 1.0; allm = 1.0; prev = set()
        for i in range(len(reb) - 1):
            r0, r1 = reb[i], reb[i + 1]; sc = score[252][r0]; ok = np.isfinite(sc) & np.isfinite(AC[r0 + 1]); top = np.argsort(-np.where(ok, sc, -np.inf))[:15]; e1 = min(r1 + 1, T - 1)
            g = AC[e1, top] / AC[r0 + 1, top] - 1; g = np.where(np.isfinite(g), g, 0.0); eq *= (1 + g.mean()) * (1 - 0.004 * len(set(top.tolist()) - prev) / 15); prev = set(top.tolist())
            m = liq[r0] & np.isfinite(AC[r0 + 1]); ga = AC[e1, m] / AC[r0 + 1, m] - 1; allm *= 1 + float(np.mean(np.where(np.isfinite(ga), ga, 0.0)))
        yrs2 = (np.datetime64(dates[reb[-1]]) - np.datetime64(dates[reb[0]])).astype(int) / 365.25
    out["checks"] = {"every_one_day_rise_beyond_20_5pct_removed": {"MOM12_1_yearly_return_pct": s3["yearly_return_pct"], "every_liquid_stock_yearly_return_pct": a3["yearly_return_pct"], "one_day_moves_beyond_21pct_in_store": int((np.abs(ret) > 0.21).sum())},
                     "second_route_full_monthly_rebalance_close_to_close": {"MOM12_1_yearly_return_pct": round(100 * (eq ** (1 / yrs2) - 1), 1), "every_liquid_stock_yearly_return_pct": round(100 * (allm ** (1 / yrs2) - 1), 1)}}
    return out


def _p(x): return "n/a" if x is None else f"{x:+.1f}%"


def picture(doc):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    PAGE, INK, BLUE, GREY = "#f4f1ea", "#121212", "#1f3bff", "#8a877f"; c = doc["_curves"]
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "figure.facecolor": PAGE, "axes.facecolor": PAGE, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(figsize=(12, 5.2)); x = np.arange(len(c["dates"])); ax.plot(x, np.array(c["ALL"]) / 1e5, color=GREY, lw=1.8); ax.plot(x, np.array(c.get("MOM12_1_LOCK", c["MOM12_1"])) / 1e5, color=BLUE, lw=2.2); ax.set_yscale("log")
    v_ = c.get("MOM12_1_LOCK", c["MOM12_1"]); ax.text(x[-1] + 3, v_[-1] / 1e5, f"strongest 15, monthly\nRs {v_[-1] / 1e5:,.1f} lakh", color=BLUE, va="center", fontsize=10); ax.text(x[-1] + 3, c["ALL"][-1] / 1e5, f"every liquid stock\nRs {c['ALL'][-1] / 1e5:,.1f} lakh", color=GREY, va="center", fontsize=10)
    tk = [i for i, d in enumerate(c["dates"]) if d[5:7] == "01" and (i == 0 or c["dates"][i - 1][:4] != d[:4])]; ax.set_xticks(tk); ax.set_xticklabels([c["dates"][i][:4] for i in tk]); ax.set_xlim(0, len(x) * 1.14)
    ax.set_ylabel("Rs lakh (log scale), from Rs 1.5 lakh"); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}")); ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    fig.suptitle("Rs 1.5 lakh since 2011: the strongest 15 stocks, replaced monthly, no stop-losses", x=0.012, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.94)); (ROOT / "design" / "screens" / "edge_report").mkdir(parents=True, exist_ok=True); fig.savefig(ROOT / "design" / "screens" / "edge_report" / "momentum_portfolio.png", dpi=170); plt.close(fig)


def render(doc):
    m = doc["_meta"]; A_ = doc["ALL"]; R = doc["RANDOM"]; P_ = doc["MOM12_1"]; L = []
    L += ["# Edge hunt F: a slow momentum portfolio, no stop-losses (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-edge-hunt-f-20261118-128", "",
          f"Rules committed before any run (`design/EDGE_HUNT_F_PREREG_2026-11-18.md`). One continuous run from {m['first_trade']} to {doc['_curves']['dates'][-1]}, {m['rebalances']} monthly rebalances, Rs 1,50,000, 0.20% a side, whole shares. "
          f"Liquid stocks: {m['liquid_stocks_first_last'][0]} at the start, {m['liquid_stocks_first_last'][1]} now. Generated from `design/data/edge_hunt_f.json`.", "",
          "![Momentum portfolio](screens/edge_report/momentum_portfolio.png)", "", "## Reading", "",
          f"1. **{WORDS['MOM12_1']}: {'HOLDS by all five pre-set conditions' if P_['holds'] else 'does not hold: ' + '; '.join(P_['failed'])}.** Rs 1,50,000 became Rs {P_['end_value_rs']:,} ({_p(P_['yearly_return_pct'])} a year over {P_['years']} years). "
          f"Every liquid stock, equal weight: Rs {A_['end_value_rs']:,} ({_p(A_['yearly_return_pct'])} a year). 15 random stocks traded as often: {_p(R['median_yearly_return_pct'])} a year (the best of 200: {_p(R['best_yearly_return_pct'])}).",
          f"2. **The price of it: {_p(P_['worst_drawdown_pct'])} at the worst** ({P_['drawdown_from']} to {P_['drawdown_low']}" + (f", back by {P_['drawdown_recovered']}" if P_["drawdown_recovered"] else ", not yet recovered") + f"); worst calendar year {_p(P_['worst_year_pct'])}. "
          f"Every liquid stock fell {_p(A_['worst_drawdown_pct'])} at its worst. There is no stop-loss: it falls with the market.",
          f"3. **Beat every-liquid-stock in {P_['years_beating_all']} of {P_['full_years']} full years.** About {P_['trades_a_year']:.0f} trades a year, Rs {P_['cost_a_year_rs']:,} a year in costs; a holding is kept a median {P_['median_sessions_held']:.0f} sessions; {P_['winners_per_100']} of 100 positions made money.",
          f"4. **Not one stock:** the five best ({', '.join(s for s, _ in P_['top5'])}) made {P_['top5_share_of_result_pct']}% of the result; without them {_p(P_['yearly_return_without_top5_pct'])} a year. At 0.50% a side: {_p(P_['yearly_return_pct_cost050'])} a year.", ""]
    lk = doc["lock_rule"]; ck = doc["checks"]; l1 = lk["MOM12_1"]
    L += ["## Checks added after the first run (each stricter than the registered run, or a second route)", "",
          f"- **No trading on locked days** (a stock pinned at its daily limit cannot be bought, and cannot be sold when pinned down): {WORDS['MOM12_1']} {_p(l1['yearly_return_pct'])} a year (Rs {l1['end_value_rs']:,}), worst fall {_p(l1['worst_drawdown_pct'])}, "
          f"{l1['years_beating_all']} of {P_['full_years']} years ahead, above {l1['position_vs_100_random_pct']}% of 100 random portfolios, {_p(l1['yearly_return_without_top5_pct'])} without its five best, {_p(l1['yearly_return_pct_cost050'])} at 0.50% a side. "
          "**This is the figure to use.** The registered run had bought one stock on days it was locked at its upper limit.",
          f"- Every one-day rise beyond 20.5% removed from the data (to rule out bad bonus / split adjustments; {ck['every_one_day_rise_beyond_20_5pct_removed']['one_day_moves_beyond_21pct_in_store']:,} such days in 16 years across all stocks): {_p(ck['every_one_day_rise_beyond_20_5pct_removed']['MOM12_1_yearly_return_pct'])} a year against {_p(ck['every_one_day_rise_beyond_20_5pct_removed']['every_liquid_stock_yearly_return_pct'])}.",
          f"- A second, separate calculation (full monthly rebalance, month-end to month-end): {_p(ck['second_route_full_monthly_rebalance_close_to_close']['MOM12_1_yearly_return_pct'])} a year against {_p(ck['second_route_full_monthly_rebalance_close_to_close']['every_liquid_stock_yearly_return_pct'])}.", "",
          "| With the lock rule | A year | Worst fall | Worst year | Years ahead | At 0.50% a side |", "|---|---|---|---|---|---|"]
    L += [f"| {WORDS[k]} | {_p(lk[k]['yearly_return_pct'])} | {_p(lk[k]['worst_drawdown_pct'])} | {_p(lk[k]['worst_year_pct'])} | {lk[k]['years_beating_all']} of {P_['full_years']} | {_p(lk[k]['yearly_return_pct_cost050'])} |" for k in SPECS] + [""]
    L += ["## All four portfolios (as registered)", "", "| Portfolio | Rs 1,50,000 became | A year | Worst fall | Worst year | Years ahead of every liquid stock | Without its five best | At 0.50% a side | Trades a year | Holds |", "|---|---|---|---|---|---|---|---|---|---|"]
    for k in SPECS:
        s = doc[k]; L.append(f"| {WORDS[k]} | Rs {s['end_value_rs']:,} | {_p(s['yearly_return_pct'])} | {_p(s['worst_drawdown_pct'])} | {_p(s['worst_year_pct'])} | {s['years_beating_all']} of {s['full_years']} | {_p(s['yearly_return_without_top5_pct'])} | {_p(s['yearly_return_pct_cost050'])} | {s['trades_a_year']:.0f} | {'YES' if s['holds'] else 'no'} |")
    L.append(f"| {WORDS['ALL']} | Rs {A_['end_value_rs']:,} | {_p(A_['yearly_return_pct'])} | {_p(A_['worst_drawdown_pct'])} | {_p(A_['worst_year_pct'])} | | | {_p(A_['yearly_return_pct_cost050'])} | | benchmark |")
    L.append(f"| {WORDS['RANDOM']} | Rs {R['median_end_value_rs']:,} | {_p(R['median_yearly_return_pct'])} | | | | | | | benchmark |")
    L += ["", "## Year by year (with the lock rule)", "", "| Year | " + " | ".join(WORDS[k] for k in SPECS) + " | Every liquid stock |", "|---|---|---|---|---|---|"]
    for y in A_["by_year_pct"]: L.append(f"| {y} | " + " | ".join(_p(lk[k]["by_year_pct"].get(y)) for k in SPECS) + f" | {_p(A_['by_year_pct'][y])} |")
    t = doc["top15_at_last_month_end"]
    L += ["", f"## What it holds, and what ranks top now", "", f"Holding today (lock rule): {', '.join(doc.get('holdings_now_lock_rule', doc['holdings_now']))}.", "", f"Top 15 at the {t['date']} month-end (12-month strength): " + ", ".join(f"{s} {v:+d}%" for s, v in t["stocks"]) + ".", "",
          "## Limits", "", "- Daily prices; bonus and split ratios are estimated; a renamed stock is two symbols; a stock that stops trading is carried at its last price (delistings are not modelled as losses or gains).",
          "- The liquidity line (Rs 5 crore a day) is not inflation-adjusted: the early years draw from far fewer stocks.", "- Costs are 0.20% a side in every year; taxes are not included (short-term capital gains tax applies to holdings sold inside a year).",
          "- One history. No independent auditor.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--block", type=int); ap.add_argument("--blocks", action="store_true"); ap.add_argument("--run", action="store_true"); ap.add_argument("--md-only", action="store_true"); a = ap.parse_args(argv)
    check_registration()
    if a.blocks: print(len(block_bounds())); return
    if a.block is not None: do_block(a.block); return
    if a.run: OUT.write_text(json.dumps(study(), indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8")
    doc = json.loads(OUT.read_text(encoding="utf-8")); MD.write_text(render(doc), encoding="utf-8"); picture(doc)
    print({k: (doc[k]["yearly_return_pct"], doc[k]["worst_drawdown_pct"], doc[k].get("holds")) for k in list(SPECS) + ["ALL"]}, doc["RANDOM"])


if __name__ == "__main__":
    main()

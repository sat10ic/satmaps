#!/usr/bin/env python3
"""Can the leader rows be traded by one person with Rs 1.5 lakh? (round 2, 13 Nov 2026). Event-driven daily simulation on the same store.

LANES (labels on the signal evening t, universe = asym_core.universe: liquid, fund-like ranges and fund symbols removed)
  EDGE_UNION   the union of the map's EDGE rows (v2)            MOTION_20    IN_MOTION and a 5-session move of 20%+
  LEADER_95    strength 95+ (all stocks)                        NEARHIGH_95  NEAR_HIGH and strength 95+
RULES (fixed in the brief before any run)
  Each evening rank the lane's names by 63-session strength (ties: 20-session median turnover). Next morning walk down that list and
  enter at the open: at most 2 new entries a day, at most 8 open positions, no second position in a name already held; skip a name
  whose entry bar is locked (high == low), has no print, or whose LOW3 stop is too wide (risk over 2.5 normal days at the open; under
  0.5 normal days is widened to 0.5), and keep walking.
  Size: risk 1.0% of equity (also 0.5% and 2.0%), equity = cash + open positions at the previous close; value capped at 25% of equity;
  total open risk capped at 12% of equity (open risk of a position = remaining shares x max(0, entry - current stop), so a trailed stop
  above the entry carries none); whole shares rounded down at the raw entry price; no leverage (cash must cover the buy and its cost).
  When the 25% cap or the heat cap binds the trade risks less than intended (counted). A name whose single share costs more than
  25% of equity is skipped (counted). Exit HALF3_TRAIL (asym_core.HalfTrail): half the shares (rounded down) at +3R, the rest trailed;
  40-session limit; gap fills as in asym_core. Cost 0.20% of traded value on every buy and every sale (0.40% round trip). Cash earns 0.
  Signals t = 126 .. T-42 (the map's window); the simulation runs to the last session in the store and marks anything still open there.
  New entries are sized on the previous close's equity; the cash from a sale is usable from the next morning.
CONTROL: the same engine, the same slots, stops, exit and sizing, but each evening's list is every universe name in a random order
  (200 runs per risk level, seeds 1..200). BENCHMARK: an equal-weight basket of every universe name on the first signal evening, bought
  at the next open, never rebalanced, marked at each close (names that stop printing keep their last price); no costs.
Writes design/data/asym_portfolio.json. Usage: BHAV=<folder> python3 tools/research/asym_portfolio.py
"""
import json, sys, time, warnings
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
import asym_core as A
warnings.simplefilter("ignore", RuntimeWarning)

EQ0, MAX_NEW, MAX_OPEN, CAP, HEAT, COST_SIDE = 150000.0, 2, 8, 0.25, 0.12, 0.002
RISKS = (0.005, 0.01, 0.02); N_CONTROL = 200


class Pos:
    def __init__(self, P, j, e, entry, stop, f, shares):
        self.ht = A.HalfTrail(P, j, e, entry, stop); self.j, self.e, self.f, self.shares, self.left = j, e, f, shares, shares
        self.entry_raw = entry * f; self.r_raw = (entry - stop) * f; self.spent = shares * self.entry_raw * (1 + COST_SIDE); self.got = 0.0
    def value(self): return self.left * self.ht.lastc * self.f
    def open_risk(self): return self.left * max(0.0, self.entry_raw - self.ht.cur * self.f)


def run_portfolio(P, cands, u_first, u_last, risk, eq0=EQ0, max_new=MAX_NEW, max_open=MAX_OPEN, cap=CAP, heat=HEAT):
    """cands: {signal session t: ordered list of (j, entry_adj, stop_adj, f, status)}; status 'ok' or the skip reason.
    Entries for signal t happen at the open of t+1. Returns dict with trades, curve and counters."""
    cash = eq0; pos = []; trades = []; curve = []; cnt = {"entries": 0, "skip_held": 0, "skip_locked": 0, "skip_too_wide": 0, "skip_no_data": 0, "skip_too_expensive": 0,
                                                         "skip_heat": 0, "skip_cash": 0, "skip_risk_under_one_share": 0, "cap25_binds": 0, "heat_binds": 0, "cash_binds": 0, "full_sessions": 0, "entry_sessions": 0}
    for u in range(u_first, u_last + 1):
        t = u - 1
        if t in cands:
            cnt["entry_sessions"] += 1
            eq = cash + sum(p.value() for p in pos); new = 0; held = {p.j for p in pos}
            for j, entry, stop, f, status in cands[t]:
                if new >= max_new or len(pos) >= max_open: break
                if j in held: cnt["skip_held"] += 1; continue
                if status != "ok": cnt[f"skip_{status}"] += 1; continue
                e_raw, r_raw = entry * f, (entry - stop) * f
                want = int(np.floor(risk * eq / r_raw)); c25 = int(np.floor(cap * eq / e_raw))
                room = heat * eq - sum(p.open_risk() for p in pos); hh = int(np.floor(max(0.0, room) / r_raw)); cc = int(np.floor(cash / (e_raw * (1 + COST_SIDE))))
                n = min(want, c25, hh, cc)
                if c25 == 0: cnt["skip_too_expensive"] += 1; continue
                if n <= 0:
                    cnt["skip_risk_under_one_share" if want == 0 else "skip_heat" if hh == 0 else "skip_cash"] += 1; continue
                if n < want:
                    if c25 == n: cnt["cap25_binds"] += 1
                    elif hh == n: cnt["heat_binds"] += 1
                    else: cnt["cash_binds"] += 1
                p = Pos(P, j, u, entry, stop, f, n); cash -= p.spent; pos.append(p); held.add(j); new += 1; cnt["entries"] += 1
        keep = []
        for p in pos:
            ev = p.ht.step(u)
            for i, (frac, px) in enumerate(ev):
                k = p.left if (p.ht.done and i == len(ev) - 1) else p.shares // 2
                if k <= 0: continue
                pr = k * px * p.f * (1 - COST_SIDE); cash += pr; p.got += pr; p.left -= k
            if p.ht.done or p.left == 0:
                if p.left > 0:                                            # e.g. one share: the half sale had nothing to sell
                    pr = p.left * p.ht.lastc * p.f * (1 - COST_SIDE); cash += pr; p.got += pr; p.left = 0
                pnl = p.got - p.spent
                trades.append({"sym_j": int(p.j), "entry_session": int(p.e), "exit_session": int(u), "shares": int(p.shares), "pnl": round(pnl, 2), "r_net": round(pnl / (p.shares * p.r_raw), 4),
                               "r_gross": round(p.ht.exit_r, 4) if p.ht.exit_r is not None else None, "reason": p.ht.reason, "open": False})
            else: keep.append(p)
        pos = keep
        if t in cands and len(pos) >= max_open: cnt["full_sessions"] += 1
        curve.append(cash + sum(p.value() for p in pos))
    for p in pos:                                                         # still open at the end: marked at the last close, not sold
        pnl = p.got + p.value() - p.spent
        trades.append({"sym_j": int(p.j), "entry_session": int(p.e), "exit_session": None, "shares": int(p.shares), "pnl": round(pnl, 2), "r_net": round(pnl / (p.shares * p.r_raw), 4), "r_gross": round(p.ht.mark_r(), 4), "reason": "open at end", "open": True})
    return {"trades": trades, "curve": curve, "counts": cnt, "end_equity": curve[-1] if curve else eq0}


def summarise(res, eq0=EQ0):
    cv = np.array(res["curve"]); tr = res["trades"]; r = np.array([x["r_net"] for x in tr]); pnl = np.array([x["pnl"] for x in tr])
    peak = np.maximum.accumulate(cv); dd = float(((cv - peak) / peak).min()) if cv.size else 0.0
    order = sorted([x for x in tr if not x["open"]], key=lambda x: x["exit_session"]); run = best = 0
    for x in order:
        run = run + 1 if x["pnl"] < 0 else 0; best = max(best, run)
    c = res["counts"]
    return {"end_equity": round(float(res["end_equity"]), 0), "total_return_pct": round(100 * (res["end_equity"] / eq0 - 1), 2), "max_drawdown_pct": round(100 * dd, 2),
            "trades": len(tr), "open_at_end": sum(x["open"] for x in tr), "win_rate_pct": round(100 * float((pnl > 0).mean()), 1) if tr else None,
            "avg_win_r": round(float(r[pnl > 0].mean()), 3) if (pnl > 0).any() else None, "avg_loss_r": round(float(r[pnl <= 0].mean()), 3) if (pnl <= 0).any() else None,
            "avg_win_rs": round(float(pnl[pnl > 0].mean()), 0) if (pnl > 0).any() else None, "avg_loss_rs": round(float(pnl[pnl <= 0].mean()), 0) if (pnl <= 0).any() else None,
            "expectancy_r_net": round(float(r.mean()), 4) if tr else None, "longest_losing_run": best,
            "share_of_entry_sessions_fully_invested_pct": round(100 * c["full_sessions"] / max(1, c["entry_sessions"]), 1), "counts": c,
            "closed_by_40_session_limit_pct": round(100 * float(np.mean([x["reason"] == "horizon" for x in tr])), 1) if tr else None,
            "closed_by_40_session_limit_mean_r_net": round(float(np.mean([x["r_net"] for x in tr if x["reason"] == "horizon"])), 3) if any(x["reason"] == "horizon" for x in tr) else None}


def build_inputs(P):
    """per signal evening: the universe's entry data and labels"""
    from stalk_core import score_day
    import engine_rules as ER
    T = P.T; first = ER.prep(P)["first"]; out = {}
    for t in range(126, T - 41):
        S = score_day(P, t)
        if S is None: continue
        uni = A.universe(P, t, S); js = np.where(uni)[0]; e = t + 1; adr = S["adr"][js]
        o = P.AO[e, js]; st = A.stop_raw(P, "LOW3", t, js, o, adr); st, wid, tw, _ = A.apply_bounds(o, st, adr)
        nod = ~np.isfinite(o) | ~np.isfinite(P.AC[e, js]) | ~np.isfinite(adr); locked = P.AH[e, js] == P.AL[e, js]
        status = np.where(nod, "no_data", np.where(locked, "locked", np.where(tw | ~(o - st > 0), "too_wide", "ok")))
        f = P.C[e, js] / P.AC[e, js]
        ty = A.stock_types(P, t, S, first)[js]; rs = S["rs"][js]; r5 = (P.AC[t, js] / P.AC[t - 5, js] - 1)
        out[t] = {"js": js, "entry": o, "stop": st, "f": f, "status": status, "ty": ty, "rs": rs, "ret5": r5, "order": A.rank_order(P, t, S, js), "state": S["state"]}
    return out


def lane_mask(name, d, edge_rows):
    ty, rs, r5 = d["ty"], d["rs"], d["ret5"]
    if name == "MOTION_20": return (ty == 2) & (r5 >= 0.20)
    if name == "LEADER_95": return rs >= 95
    if name == "NEARHIGH_95": return (ty == 3) & (rs >= 95)
    if name == "EDGE_UNION":
        m = np.zeros(ty.size, bool)
        for r in edge_rows:
            s = r["select"]
            if s["kind"] == "cell":
                m |= (ty == A.TYPES.index(s["type"])) & (d["state"] == s["state"])
            elif s["kind"] == "trait" and s["trait"] in ("ret5_pct", "rs63"):
                x = d["ret5"] * 100 if s["trait"] == "ret5_pct" else rs
                um = np.ones(ty.size, bool) if s["universe"] == "ALL" else (ty == A.TYPES.index(s["universe"]))
                m |= um & (True if s["first"] else x >= s["lo"]) & (True if s["last"] else x < s["hi"])
            else: raise NotImplementedError(f"EDGE_UNION selector {s} not supported by the portfolio lane builder")
        return m
    raise ValueError(name)


def cands_for(inputs, mask_fn=None, rng=None):
    out = {}
    for t, d in inputs.items():
        pos = {j: i for i, j in enumerate(d["js"])}
        if rng is None:
            m = mask_fn(d); keep = set(d["js"][m].tolist()); order = [j for j in d["order"] if j in keep]
        else: order = list(rng.permutation(d["js"]))
        out[t] = [(int(j), float(d["entry"][pos[j]]), float(d["stop"][pos[j]]), float(d["f"][pos[j]]), str(d["status"][pos[j]])) for j in order]
    return out


def main():
    from stalk_core import load_panel, DATA
    t0 = time.time(); P = load_panel(); T = P.T; amap = json.loads((DATA / "asym_map.json").read_text(encoding="utf-8")); rows = {r["id"]: r for r in amap["rows"]}
    edge_rows = [rows[i] for i in amap["_meta"]["edge_rows"]]
    inputs = build_inputs(P); u_first, u_last = min(inputs) + 1, T - 1
    named = {"MOTION_20": "D|IN_MOTION|ret5_pct|20..999|LOW3", "LEADER_95": "D|ALL|rs63|95..101|LOW3", "NEARHIGH_95": "D|NEAR_HIGH|rs63|95..101|LOW3"}
    lanes = {}
    for k, rid in named.items(): lanes[k] = {"rows": [rid], "tiers": {rid: rows[rid]["tier"]}}
    same = [k for k, v in lanes.items() if sorted(v["rows"]) == sorted(amap["_meta"]["edge_rows"])]
    if not edge_rows: dup_note = "no EDGE rows: EDGE_UNION is empty and not run"
    elif same: dup_note = f"EDGE_UNION is the same row set as {same[0]} ({', '.join(amap['_meta']['edge_rows'])}); reported once, as {same[0]}"
    else: lanes = {"EDGE_UNION": {"rows": amap["_meta"]["edge_rows"], "tiers": {i: rows[i]["tier"] for i in amap["_meta"]["edge_rows"]}}, **lanes}; dup_note = None
    out = {"lanes": {}, "control": {}}
    qual = {}
    for name in lanes:
        if name == "EDGE_UNION" and not edge_rows: lanes[name]["note"] = "no EDGE rows: lane empty"; continue
        cd = cands_for(inputs, lambda d, n=name: lane_mask(n, d, edge_rows)); qual[name] = cd
        lanes[name]["qualifying_names_per_evening"] = {"median": float(np.median([sum(1 for c in v) for v in cd.values()])), "mean": round(float(np.mean([len(v) for v in cd.values()])), 1),
                                                         "evenings_with_none": sum(1 for v in cd.values() if not v)}
        lanes[name]["by_risk"] = {}
        for rk in RISKS:
            res = run_portfolio(P, cd, u_first, u_last, rk); sm = summarise(res)
            if rk == 0.01: sm["equity_curve"] = [{"session": str(P.dates[u]), "equity": round(v, 0)} for u, v in zip(range(u_first, u_last + 1), res["curve"])]
            sm["top_trades"] = sorted(({"sym": P.syms[x["sym_j"]], "entry": str(P.dates[x["entry_session"]]), "pnl": x["pnl"], "r_net": x["r_net"]} for x in res["trades"]), key=lambda x: -x["pnl"])[:5]
            lanes[name]["by_risk"][f"{rk * 100:.1f}%"] = sm
        print(f"{name}: " + "; ".join(f"{k} end {v['end_equity']:,.0f} ({v['total_return_pct']:+.1f}%) dd {v['max_drawdown_pct']}% trades {v['trades']} E[R] {v['expectancy_r_net']}" for k, v in lanes[name]["by_risk"].items()))
    # fixed stress tests at 1% risk (round 3): ten start dates over the first 150 signal days; the lane without its three most profitable stocks
    days_sorted = sorted(inputs); starts = [days_sorted[i] for i in range(0, 150, 15)]
    def basket(t0_):
        js_ = inputs[t0_]["js"]; e_ = t0_ + 1; p0 = P.AO[e_, js_]; ok_ = np.isfinite(p0); last_ = p0.copy(); v_ = []
        for u in range(e_, u_last + 1):
            c_ = P.AC[u, js_]; last_ = np.where(np.isfinite(c_), c_, last_); v_.append(float(np.mean((last_ / p0)[ok_])))
        v_ = np.array(v_); pk_ = np.maximum.accumulate(v_); return round(100 * (v_[-1] - 1), 2), round(100 * float(((v_ - pk_) / pk_).min()), 2)
    bh_starts = {str(P.dates[t0_]): basket(t0_) for t0_ in starts}
    for name, cd in qual.items():
        runs = []
        for t0_ in starts:
            sub = {t: v for t, v in cd.items() if t >= t0_}; sm = summarise(run_portfolio(P, sub, t0_ + 1, u_last, 0.01))
            runs.append({"start_signal": str(P.dates[t0_]), "return_pct": sm["total_return_pct"], "max_drawdown_pct": sm["max_drawdown_pct"], "trades": sm["trades"], "buy_and_hold_same_start_pct": bh_starts[str(P.dates[t0_])][0]})
        rr = [x["return_pct"] for x in runs]; dd_ = [x["max_drawdown_pct"] for x in runs]
        lanes[name]["start_dates"] = {"rule": "ten starts, every 15th signal day over the first 150 (1% risk); each run ends at the store's last session", "runs": runs,
                                      "return_min_pct": min(rr), "return_median_pct": float(np.median(rr)), "return_max_pct": max(rr), "drawdown_worst_pct": min(dd_), "drawdown_median_pct": float(np.median(dd_)), "drawdown_best_pct": max(dd_),
                                      "starts_beating_buy_and_hold": sum(1 for x in runs if x["return_pct"] > x["buy_and_hold_same_start_pct"])}
        base_res = run_portfolio(P, cd, u_first, u_last, 0.01); by = {}
        for x in base_res["trades"]: by[x["sym_j"]] = by.get(x["sym_j"], 0.0) + x["pnl"]
        ranked = sorted(by, key=by.get, reverse=True)
        for k_ in (3, 5, 10):
            topk = ranked[:k_]; sub = {t: [c for c in v if c[0] not in topk] for t, v in cd.items()}; sm = summarise(run_portfolio(P, sub, u_first, u_last, 0.01))
            lanes[name][f"without_top{k_}_stocks"] = {"removed": [P.syms[j] for j in topk], "their_pnl_in_the_1pct_run": [round(by[j], 0) for j in topk], "end_equity": sm["end_equity"], "return_pct": sm["total_return_pct"],
                                                     "max_drawdown_pct": sm["max_drawdown_pct"], "trades": sm["trades"], "expectancy_r_net": sm["expectancy_r_net"]}
        print(f"{name}: starts {min(rr):+.1f}..{max(rr):+.1f} (median {np.median(rr):+.1f}); without top 3 / 5 / 10: " + " / ".join(f"{lanes[name][f'without_top{k_}_stocks']['return_pct']:+.1f}%" for k_ in (3, 5, 10)))
    for rk in RISKS:
        ends, dds, exps = [], [], []
        for seed in range(1, N_CONTROL + 1):
            sm = summarise(run_portfolio(P, cands_for(inputs, rng=np.random.default_rng(seed)), u_first, u_last, rk)); ends.append(sm["end_equity"]); dds.append(sm["max_drawdown_pct"]); exps.append(sm["expectancy_r_net"])
        ends2 = [summarise(run_portfolio(P, cands_for(inputs, rng=np.random.default_rng(seed)), u_first, u_last, rk))["end_equity"] for seed in range(1001, 1001 + N_CONTROL)]
        ends, dds, ends2 = np.array(ends), np.array(dds), np.array(ends2)
        out["control"][f"{rk * 100:.1f}%"] = {"second_seed_set": {"seeds": "1001..1200", "share_of_runs_that_grew_pct": round(100 * float((ends2 > EQ0).mean()), 1), "end_equity_median": round(float(np.median(ends2)), 0)},"runs": N_CONTROL, "end_equity_pct": {q: round(float(np.percentile(ends, q)), 0) for q in (5, 25, 50, 75, 95)}, "max_drawdown_pct": {q: round(float(np.percentile(dds, q)), 2) for q in (5, 25, 50, 75, 95)},
                                              "share_of_runs_that_grew_pct": round(100 * float((ends > EQ0).mean()), 1), "mean_expectancy_r_net": round(float(np.mean(exps)), 4)}
        for name in lanes:
            if "by_risk" not in lanes[name]: continue
            sm = lanes[name]["by_risk"][f"{rk * 100:.1f}%"]
            sm["vs_control"] = {"end_equity_percentile": round(100 * float((ends < sm["end_equity"]).mean() + 0.5 * (ends == sm["end_equity"]).mean()), 1),
                                "drawdown_percentile_shallower_than": round(100 * float((dds < sm["max_drawdown_pct"]).mean()), 1),
                                "note": "end_equity_percentile = share of the 200 random-pick runs that ended lower; drawdown_percentile_shallower_than = share of random runs whose drawdown was deeper (more negative)"}
        print(f"control {rk:.3f}: end equity 5/50/95 {out['control'][f'{rk * 100:.1f}%']['end_equity_pct']}; dd {out['control'][f'{rk * 100:.1f}%']['max_drawdown_pct']}")
    # benchmark: equal-weight basket bought at the first entry open, never rebalanced
    t_first = min(inputs); js = inputs[t_first]["js"]; e = t_first + 1; px0 = P.AO[e, js]; ok = np.isfinite(px0)
    last = px0.copy(); vals = []
    for u in range(e, u_last + 1):
        c = P.AC[u, js]; last = np.where(np.isfinite(c), c, last); vals.append(float(np.mean((last / px0)[ok])))
    vals = np.array(vals) * EQ0; pk = np.maximum.accumulate(vals)
    out["benchmark"] = {"names": int(ok.sum()), "bought": str(P.dates[e]), "marked_to": str(P.dates[u_last]), "end_equity": round(float(vals[-1]), 0), "total_return_pct": round(100 * (vals[-1] / EQ0 - 1), 2),
                        "max_drawdown_pct": round(100 * float(((vals - pk) / pk).min()), 2)}
    for name, L in lanes.items(): out["lanes"][name] = L
    out["_meta"] = {"built_by": "tools/research/asym_portfolio.py", "map_built_on": amap["_meta"]["generated_on_session"], "start_equity": EQ0, "signals": f"{P.dates[min(inputs)]} .. {P.dates[max(inputs)]}",
                    "simulated_sessions": f"{P.dates[u_first]} .. {P.dates[u_last]}", "rules": __doc__.split("RULES")[1].split("CONTROL")[0].strip(), "control": "200 random-order runs per risk level over the universe, seeds 1..200, same engine; a second independent set (seeds 1001..1200) gives the share that grew as a range",
                    "edge_rows_v2": amap["_meta"]["edge_rows"], "lane_rows": {k: v["rows"] for k, v in lanes.items()}, "runtime_seconds": round(time.time() - t0, 1),
                    "duplicate_lanes": dup_note, "buy_and_hold_by_start": bh_starts,
                    "judgments": ["signals end at T-42, so every trade reaches its exit or its 40-session limit inside the store and nothing is open at the end; the 40-session limit itself DOES bind: a trade still open at its 40th session is sold at that close (share and mean R per lane: closed_by_40_session_limit_*)",
                                  "open risk counts only the part of a stop below the entry", "cash from a sale is usable the next morning", "a skipped name does not use a slot: the walk continues down the list",
                                  "fully invested = 8 positions held at the close of an entry session", "cost is charged per side on traded value (0.20% + 0.20%), not 0.40% of the entry value as in the map",
                                  "a 1-share position cannot sell half at +3R and is held whole to the exit"]}
    (DATA / "asym_portfolio.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print("benchmark", out["benchmark"]); print(f"runtime {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()

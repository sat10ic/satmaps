#!/usr/bin/env python3
"""Edge hunt D (18 Nov 2026): hold the core, enter without chasing. EXPLORATORY.

Registration: design/EDGE_HUNT_D_PREREG_2026-11-18.md (written before any run; this script refuses to run if its md5 changes).
  Part 0  web/tools/panel_ca.py: bonus / split days resolved; edge hunt A's baseline on both loaders.
  Part 1  exits: SWING (edge hunt A's), CORE10W, CORE_E20 (half sold at 3x risk, the rest held on a slow exit, no time limit).
  Part 2  entries: LEADER, DIP, GAP, LIMIT2, at the next open or on a resting limit at the signal close.
The account engine (run_account_d) is edge_hunt_c.run_account_c with a risk function and limit-order slots added;
test_edge_hunt_d.py asserts it reproduces edge_hunt_a.run_account on the baseline.
Writes design/data/edge_hunt_d.json and design/EDGE_HUNT_D_2026-11-18.md (generated).
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/edge_hunt_d.py [--md-only]
"""
import argparse, hashlib, json, os, sys, time, warnings
from datetime import date
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE))
warnings.simplefilter("ignore")
import edge_hunt_c as C
E = C.E
DATA = ROOT / "design" / "data"; OUT = DATA / "edge_hunt_d.json"; MD = ROOT / "design" / "EDGE_HUNT_D_2026-11-18.md"
REG = ROOT / "design" / "EDGE_HUNT_D_PREREG_2026-11-18.md"
REG_MD5 = "62d2ce1480d0e42c3e21205bad1525d9"
WINDOW_UNTIL, UNSEEN_FROM = "2026-11-13", "2026-09-16"
EQ0, CAP, HEAT = E.EQ0, E.CAP, E.HEAT
DIP_CUT = 1.637
ENTRIES = ("LEADER", "DIP_OPEN", "DIP_LIMIT", "GAP_OPEN", "GAP_LIMIT", "LIMIT2_OPEN", "LIMIT2_LIMIT")
EXITS = ("SWING", "CORE10W", "CORE_E20")
COSTS = (0.002, 0.00125, 0.0025)
CFG = {"max_new": 2, "max_open": 8, "risk": 0.01}
N_LUCK = 200
r2 = E.r2


def check_registration():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration {REG.name} changed (md5 {h} != {REG_MD5}); refusing to run")
    return h


# ================================================================ loader and per-evening inputs
def load(until):
    import panel_ca, liquid_age as LA
    if until: os.environ["STALK_UNTIL"] = until
    else: os.environ.pop("STALK_UNTIL", None)
    P = panel_ca.load_panel(); P._key = f"panel_ca_{until or 'full'}_{P.T}_{P.dates[-1]}"
    E.SCRATCH.mkdir(parents=True, exist_ok=True); fa = E.SCRATCH / f"age_{P._key}.npy"
    if fa.exists(): AGE = np.load(fa)
    else: AGE = LA.liquid_age(LA.liquid_list(P)); np.save(fa, AGE)
    return P, AGE


def slow_lines(P):
    """week-end flags, the 10-week average of weekly closes (at week-end sessions) and the 20-session exponential average"""
    T, N = P.T, P.N; wk = [date.fromisoformat(str(d)).isocalendar()[:2] for d in P.dates]
    wk_end = np.array([(u < T - 1 and wk[u + 1] != wk[u]) or (u == T - 1 and date.fromisoformat(str(P.dates[u])).weekday() == 4) for u in range(T)])
    ends = np.nonzero(wk_end)[0]; W10 = np.full((T, N), np.nan)
    with np.errstate(all="ignore"):
        for k, u in enumerate(ends):
            if k >= 4:
                blk = P.AC[ends[max(0, k - 9):k + 1]]; n = np.isfinite(blk).sum(axis=0); W10[u] = np.where(n >= 5, np.nanmean(blk, axis=0), np.nan)
        a = 2 / 21; E20 = np.full((T, N), np.nan); e = np.full(N, np.nan)
        for t in range(T):
            c = P.AC[t]; e = np.where(np.isfinite(c), np.where(np.isfinite(e), a * c + (1 - a) * e, c), e); E20[t] = e
    return wk_end, W10, E20


def core_class(A, wk_end, W10, E20):
    class Core(A.HalfTrail):
        """HalfTrail until half is sold at 3x risk; from then the rest has no time limit and no 5-session trail: it is sold at the open
        after the slow exit signals (kind '10W' or 'E20'); the original stop stays as a floor."""
        def __init__(self, P, j, e, entry, stop, kind):
            super().__init__(P, j, e, entry, stop); self.kind = kind; self.core = False; self.pend = False
        def step(self, u):
            if self.done or u < self.start: return []
            if not self.core:
                sold = super().step(u)
                if self.half and not self.done: self.core = True; self.trail = False; self.cur = self.stop0; self.last = 10 ** 9
                return sold
            P, j = self.P, self.j; o, l, c = P.AO[u, j], P.AL[u, j], P.AC[u, j]
            if np.isfinite(c):
                if self.pend:
                    px = o if np.isfinite(o) else c; self._finish(px, "core exit"); return [(0.5, px)]
                if np.isfinite(o) and o <= self.cur: self._finish(o, "gap under stop"); return [(0.5, o)]
                if l <= self.cur: self._finish(self.cur, "stop"); return [(0.5, self.cur)]
                if self.kind == "10W":
                    if wk_end[u] and np.isfinite(W10[u, j]) and c < W10[u, j]: self.pend = True
                elif np.isfinite(E20[u, j]) and c < E20[u, j] and np.isfinite(E20[u - 1, j]) and P.AC[u - 1, j] < E20[u - 1, j]: self.pend = True
                self.lastc = c
            return []
    return Core


def signs_d(P, t, d):
    js = d["js"]
    with np.errstate(all="ignore"):
        gap = (P.AO[t, js] / P.AC[t - 1, js] - 1 >= 0.05) & (P.AC[t, js] >= P.AO[t, js])
        lim = (P.AC[t - 4:t + 1, js] / P.AC[t - 5:t, js] - 1 >= 0.048) & (P.C[t - 4:t + 1, js] >= P.Hh[t - 4:t + 1, js] * 0.9995)
    return {"GAP": gap, "LIMIT2": lim.sum(axis=0) >= 2}


def make_days(P, days, stop_kind, fill):
    """evening arrays for a stop kind (LOW3 / DAYLOW) and a fill (OPEN / LIMIT). status: 0 ok, 1 no print, 2 locked bar, 3 stop too wide, 4 limit not filled"""
    import asym_core as A
    out = {}
    for t, d in days.items():
        js = d["js"]; e = t + 1; adr = d["adr"]; o = P.AO[e, js]
        with np.errstate(all="ignore"):
            nod = ~np.isfinite(o) | ~np.isfinite(P.AC[e, js]) | ~np.isfinite(adr); locked = P.AH[e, js] == P.AL[e, js]
            if fill == "LIMIT":
                lim = P.AC[t, js]; filled = P.AL[e, js] <= lim; entry = np.minimum(o, lim)
            else: filled = np.ones(js.size, bool); entry = o
            st, _, tw, _ = A.apply_bounds(entry, A.stop_raw(P, stop_kind, t, js, entry, adr), adr)
            status = np.where(nod, 1, np.where(locked, 2, np.where(~filled, 4, np.where(tw | ~(entry - st > 0), 3, 0)))).astype(np.int8)
        out[t] = dict(d, entry=entry, stop=st, status=status)
    return out


# ================================================================ the account engine (edge_hunt_c.run_account_c + risk function + limit slots)
def run_account_d(P, days, cfg, t_start, order_fn, u_last, make_exit, cost=E.COST_SIDE, risk_fn=None, limit_mode=False, eq0=EQ0):
    max_new, max_open = cfg["max_new"], cfg["max_open"]
    cash = eq0; pos = []; trades = []; curve = []; cnt = {"entries": 0, "unfilled": 0, "skip_too_wide": 0}
    for u in range(t_start + 1, u_last + 1):
        t = u - 1; d = days.get(t) if t >= t_start else None
        if d is not None:
            idx = order_fn(t, d); risk = risk_fn(t) if risk_fn else cfg["risk"]
            if idx is not None and len(idx):
                eq = cash + sum(p.value() for p in pos); new = 0; placed = 0; held = {p.j for p in pos}; stp, stv = d["stop"], d["status"]
                for i in idx:
                    if new + placed >= max_new or len(pos) + placed >= max_open: break
                    j = int(d["js"][i])
                    if j in held: continue
                    if stv[i] != 0:
                        if stv[i] == 3: cnt["skip_too_wide"] += 1
                        elif limit_mode: placed += 1; cnt["unfilled"] += 1          # a resting order that did not fill (or could not: no print, locked) used its slot
                        continue
                    entry, stop, f = float(d["entry"][i]), float(stp[i]), float(d["f"][i])
                    e_raw, r_raw = entry * f, (entry - stop) * f
                    want = int(np.floor(risk * eq / r_raw)); c25 = int(np.floor(CAP * eq / e_raw))
                    room = HEAT * eq - sum(p.open_risk() for p in pos); hh = int(np.floor(max(0.0, room) / r_raw)); cc = int(np.floor(cash / (e_raw * (1 + cost))))
                    n = min(want, c25, hh, cc)
                    if c25 == 0 or n <= 0: continue
                    p = C.PosC(make_exit(j, u, entry, stop), j, u, entry, stop, f, n, t, int(i), cost); cash -= p.spent; pos.append(p); held.add(j); new += 1; cnt["entries"] += 1
        keep = []
        for p in pos:
            ev = p.ht.step(u)
            for k_, (frac, px) in enumerate(ev):
                k = p.left if (p.ht.done and k_ == len(ev) - 1) else p.shares // 2
                if k <= 0: continue
                pr = k * px * p.f * (1 - cost); cash += pr; p.got += pr; p.left -= k; p.cost += k * px * p.f * cost; p.sold_value += k * px * p.f
            if p.ht.done or p.left == 0:
                if p.left > 0:
                    pr = p.left * p.ht.lastc * p.f * (1 - cost); cash += pr; p.got += pr; p.cost += p.left * p.ht.lastc * p.f * cost; p.sold_value += p.left * p.ht.lastc * p.f; p.left = 0
                trades.append(E._trade(p, u, p.got - p.spent, False))
            else: keep.append(p)
        pos = keep
        curve.append(cash + sum(p.value() for p in pos))
    for p in pos: trades.append(E._trade(p, None, p.got + p.value() - p.spent, True))
    return {"trades": trades, "curve": curve, "counts": cnt, "end_equity": curve[-1] if curve else eq0, "u_first": t_start + 1, "u_last": u_last, "pos": pos, "cash": cash}


def extra(res):
    tr = res["trades"]; cl = [x for x in tr if not x["open"]]; op = [x for x in tr if x["open"]]; tot = sum(x["pnl"] for x in tr); rn = np.array([x["r_net"] for x in tr]) if tr else np.array([])
    return {"plus5r": int((rn >= 5).sum()), "plus10r": int((rn >= 10).sum()), "cost_paid_rs": r2(sum(x["cost"] for x in tr), 0),
            "mean_sessions_held_closed": r2(np.mean([x["exit_session"] - x["entry_session"] + 1 for x in cl]), 1) if cl else None,
            "open_at_end": len(op), "open_share_of_result_pct": r2(100 * sum(x["pnl"] for x in op) / tot, 1) if tot else None,
            "longest_held_sessions": int(max([x["exit_session"] - x["entry_session"] + 1 for x in cl] or [0])), "unfilled_orders": res["counts"]["unfilled"], "entries": res["counts"]["entries"]}


def ten(P, days, orders, u_last, make_exit, cost, hold=None, risk_fn=None, limit_mode=False, cfg=CFG, keep=False):
    runs = []; res_all = []
    for t0 in E.ten_starts(days):
        res = run_account_d(P, days, cfg, t0, lambda t, d: orders.get(t), u_last, make_exit, cost, risk_fn, limit_mode); sm = E.summarise(res, P.dates); res_all.append(res)
        runs.append({"start_signal": str(P.dates[t0]), "return_pct": sm["return_pct"], "max_drawdown_pct": sm["max_drawdown_pct"], "trades": sm["trades"]})
    rr = [x["return_pct"] for x in runs]; fs = E.summarise(res_all[0], P.dates)
    out = {"runs": runs, "worst_pct": min(rr), "median_pct": r2(np.median(rr)), "best_pct": max(rr), "positive": sum(x > 0 for x in rr), "worst_drawdown_pct": min(x["max_drawdown_pct"] for x in runs),
           "first_start": {k: fs[k] for k in ("return_pct", "max_drawdown_pct", "trades", "win_rate_pct", "avg_win_pct", "avg_loss_pct", "longest_losing_run", "months_positive_pct")}, "first_start_extra": extra(res_all[0])}
    if hold: out["hold_every_stock_median_pct"] = r2(np.median(list(hold.values()))); out["beat_holding_every_stock"] = sum(x["return_pct"] > hold[t0] for x, t0 in zip(runs, E.ten_starts(days)))
    return (out, res_all) if keep else out


def breadth_series(P):
    from stalk_core import score_day
    f = E.SCRATCH / f"breadth_{P._key}.npy"
    if f.exists(): return np.load(f)
    b = np.full(P.T, np.nan)
    for t in range(70, P.T):
        S = score_day(P, t)
        if S is not None: b[t] = float(S["breadth"])
    np.save(f, b); return b


def build_orders(P, days):
    cfgA = dict(E.BASE, seasoned=True); lead = E.leader_orders(days, cfgA); o = {"LEADER": lead, "DIP": {}, "GAP": {}, "LIMIT2": {}}
    for t, d in days.items():
        o["DIP"][t] = np.array([i for i in lead[t] if d["dist20h"][i] >= DIP_CUT], int)
        S = signs_d(P, t, d); seas = d["age"] >= E.SEASONED_AT; rk = E.rank_order_idx(d, "rs63")
        for k in ("GAP", "LIMIT2"): m = S[k] & seas; o[k][t] = rk[m[rk]]
    return o


def study():
    import asym_core as A
    t_all = time.time(); out = {"_meta": {"built_by": "tools/research/edge_hunt_d.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "exploratory": True, "start_equity": EQ0}}
    # ---------------- part 0: the loader
    Pf, AGEf = E.load("panel_fixed", WINDOW_UNTIL); daysf = E.prepare(Pf, AGEf); cfgA = dict(E.BASE, seasoned=True); of = E.leader_orders(daysf, cfgA)
    base_old = [r2(100 * (E.run_account(Pf, daysf, cfgA, t0, lambda t, d: of.get(t), Pf.T - 1)["end_equity"] / EQ0 - 1)) for t0 in E.ten_starts(daysf)]; del Pf
    P, AGE = load(WINDOW_UNTIL); days = E.prepare(P, AGE); u_last = P.T - 1; evenings = sorted(days); cad = P.ca_days
    out["_meta"]["window"] = {"signals": f"{P.dates[evenings[0]]} .. {P.dates[evenings[-1]]}", "simulated_to": str(P.dates[-1]), "evenings": len(evenings), "store": f"{P.dates[0]} .. {P.dates[-1]} ({P.T} sessions)"}
    wk_end, W10, E20 = slow_lines(P); Core = core_class(A, wk_end, W10, E20)
    mk = {"SWING": lambda j, u, entry, stop: A.HalfTrail(P, j, u, entry, stop), "CORE10W": lambda j, u, entry, stop: Core(P, j, u, entry, stop, "10W"), "CORE_E20": lambda j, u, entry, stop: Core(P, j, u, entry, stop, "E20")}
    O = build_orders(P, days)
    D = {("LOW3", "OPEN"): make_days(P, days, "LOW3", "OPEN"), ("LOW3", "LIMIT"): make_days(P, days, "LOW3", "LIMIT"), ("DAYLOW", "OPEN"): make_days(P, days, "DAYLOW", "OPEN"), ("DAYLOW", "LIMIT"): make_days(P, days, "DAYLOW", "LIMIT")}
    def spec(entry):
        fam = entry.split("_")[0]; fill = "LIMIT" if entry.endswith("LIMIT") else "OPEN"
        return O[fam], D[("LOW3" if fam in ("LEADER", "DIP") else "DAYLOW", fill)], fill == "LIMIT"
    hold = {t0: r2(100 * (E.basket_curve(P, days, t0, u_last)[-1] / EQ0 - 1)) for t0 in E.ten_starts(days)}
    base_new, _ = ten(P, D[("LOW3", "OPEN")], O["LEADER"], u_last, mk["SWING"], E.COST_SIDE, hold, keep=True)
    out["part0"] = {"corporate_action_days": len(cad), "resolved_with_a_ratio": sum(1 for x in cad if x.get("accepted")), "kept_as_real_falls": [[x["sym"], x["date"], x["day_return_pct"]] for x in cad if x.get("real_fall")],
                    "left_flat": sum(1 for x in cad if not x.get("accepted") and not x.get("real_fall")), "cupid_2026_03_09": next((x for x in cad if x["sym"] == "CUPID" and x["date"] == "2026-03-09"), None),
                    "baseline_ten_starts_old_loader": {"runs": base_old, "worst_pct": min(base_old), "median_pct": r2(np.median(base_old)), "best_pct": max(base_old)},
                    "baseline_ten_starts_new_loader": {"runs": [x["return_pct"] for x in base_new["runs"]], "worst_pct": base_new["worst_pct"], "median_pct": base_new["median_pct"], "best_pct": base_new["best_pct"], "worst_drawdown_pct": base_new["worst_drawdown_pct"]}}
    # ---------------- parts 1 and 2: the grid
    grid = {}; keepres = {}
    for en in ENTRIES:
        orders, dd, lim = spec(en)
        for ex in EXITS:
            key = f"{en}|{ex}"; a, res_all = ten(P, dd, orders, u_last, mk[ex], COSTS[0], hold, limit_mode=lim, keep=True); keepres[key] = res_all
            a["cost_0125"] = {k: v for k, v in ten(P, dd, orders, u_last, mk[ex], COSTS[1], limit_mode=lim).items() if k in ("worst_pct", "median_pct", "best_pct", "worst_drawdown_pct")}
            a["cost_025"] = {k: v for k, v in ten(P, dd, orders, u_last, mk[ex], COSTS[2], limit_mode=lim).items() if k in ("worst_pct", "median_pct", "best_pct", "worst_drawdown_pct")}
            a["signals_per_evening_median"] = float(np.median([len(orders[t]) for t in evenings]))
            if ex != "SWING":
                jc = P.syms.index("CUPID"); o2 = {t: np.array([i for i in v if int(dd[t]["js"][i]) != jc], int) for t, v in orders.items()}
                a["without_cupid"] = {k: v for k, v in ten(P, dd, o2, u_last, mk[ex], COSTS[0], limit_mode=lim).items() if k in ("worst_pct", "median_pct", "best_pct", "worst_drawdown_pct")}
            grid[key] = a
        print("grid", en, round(time.time() - t_all), "s", flush=True)
    base = grid["LEADER|SWING"]; jc = P.syms.index("CUPID")
    o_nc = {t: np.array([i for i in v if int(days[t]["js"][i]) != jc], int) for t, v in O["LEADER"].items()}
    base_nc = ten(P, D[("LOW3", "OPEN")], o_nc, u_last, mk["SWING"], COSTS[0])
    out["baseline_without_cupid"] = {k: base_nc[k] for k in ("worst_pct", "median_pct", "best_pct", "worst_drawdown_pct")}
    # ---------------- extra rows (LEADER entries)
    b = breadth_series(P)
    def press(t): return 0.015 if (np.nanmin(b[t - 19:t + 1]) <= 20 and b[t] > b[t - 5]) else 0.0075
    dd = D[("LOW3", "OPEN")]; pick = lambda a: {k: a[k] for k in ("worst_pct", "median_pct", "best_pct", "worst_drawdown_pct")}
    out["extra"] = {"CORE10W_12_open": pick(ten(P, dd, O["LEADER"], u_last, mk["CORE10W"], COSTS[0], cfg=dict(CFG, max_open=12))),
                    "WASHOUT_SWING": pick(ten(P, dd, O["LEADER"], u_last, mk["SWING"], COSTS[0], risk_fn=press)), "WASHOUT_CORE10W": pick(ten(P, dd, O["LEADER"], u_last, mk["CORE10W"], COSTS[0], risk_fn=press)),
                    "press_evenings": int(sum(press(t) > 0.01 for t in evenings)), "evenings": len(evenings)}
    # ---------------- luck check
    best_key = max((k for k in grid if k != "LEADER|SWING"), key=lambda k: grid[k]["median_pct"]); luck = {}
    for key in dict.fromkeys(["LEADER|CORE10W", best_key]):
        en, ex = key.split("|"); orders, dd, lim = spec(en); rr = [x["return_pct"] for x in grid[key]["runs"]]; mi = int(np.argsort(rr, kind="stable")[4]); t_med = E.ten_starts(days)[mi]
        pools = {t: np.nonzero(d["age"] >= E.SEASONED_AT)[0] for t, d in dd.items()}; ends = []
        for seed in range(1, N_LUCK + 1):
            rng = np.random.default_rng(seed); ends.append(run_account_d(P, dd, CFG, t_med, lambda t, d: rng.permutation(pools[t]), u_last, mk[ex], COSTS[0], None, lim)["end_equity"])
        ends = np.array(ends); real = keepres[key][mi]["end_equity"]
        luck[key] = {"start_signal": str(P.dates[t_med]), "real_pct": r2(100 * (real / EQ0 - 1)), "median_random_pct": r2(100 * (np.median(ends) / EQ0 - 1)), "p95_random_pct": r2(100 * (np.percentile(ends, 95) / EQ0 - 1)),
                     "best_random_pct": r2(100 * (ends.max() / EQ0 - 1)), "position_pct": r2(100 * (np.mean(ends < real) + 0.5 * np.mean(ends == real)), 1)}
        print("luck", key, round(time.time() - t_all), "s", flush=True)
    out["luck"] = luck; out["best_median_account"] = best_key
    # ---------------- support rule
    for key, a in grid.items():
        if key == "LEADER|SWING": a["support"] = {"baseline": True}; continue
        cond = {"D1 median above the baseline": a["median_pct"] > base["median_pct"], "D2 worst start above zero": a["worst_pct"] > 0, "D3 drawdown no deeper than -35%": a["worst_drawdown_pct"] >= -35,
                "D5 median above zero at 0.25% a side": a["cost_025"]["median_pct"] > 0}
        if key in luck: cond["D4 above 95% of random accounts"] = luck[key]["position_pct"] > 95
        if "without_cupid" in a: cond["D6 median above the baseline without CUPID"] = a["without_cupid"]["median_pct"] > base_nc["median_pct"]
        a["support"] = {"passes": all(cond.values()), "failed": [k for k, v in cond.items() if not v], "luck_check_run": key in luck}
    out["grid"] = grid
    added = {}
    for key in [k for k, a in grid.items() if a["support"].get("passes") and k not in luck]:
        en, ex = key.split("|"); orders, dd, lim = spec(en); rr = [x["return_pct"] for x in grid[key]["runs"]]; mi = int(np.argsort(rr, kind="stable")[4]); t_med = E.ten_starts(days)[mi]
        pools = {t: np.nonzero(d["age"] >= E.SEASONED_AT)[0] for t, d in dd.items()}; ends = []
        for seed in range(1, N_LUCK + 1):
            rng = np.random.default_rng(seed); ends.append(run_account_d(P, dd, CFG, t_med, lambda t, d: rng.permutation(pools[t]), u_last, mk[ex], COSTS[0], None, lim)["end_equity"])
        ends = np.array(ends); real = keepres[key][mi]["end_equity"]
        added[key] = {"start_signal": str(P.dates[t_med]), "real_pct": r2(100 * (real / EQ0 - 1)), "median_random_pct": r2(100 * (np.median(ends) / EQ0 - 1)), "p95_random_pct": r2(100 * (np.percentile(ends, 95) / EQ0 - 1)),
                      "best_random_pct": r2(100 * (ends.max() / EQ0 - 1)), "position_pct": r2(100 * (np.mean(ends < real) + 0.5 * np.mean(ends == real)), 1)}
    out["luck_added_after_the_run"] = added
    # the biggest winners of LEADER|CORE10W, first start
    tr = sorted(keepres["LEADER|CORE10W"][0]["trades"], key=lambda x: -x["pnl"])[:8]
    out["core_top_trades_first_start"] = [{"sym": P.syms[x["sym_j"]], "buy": str(P.dates[x["entry_session"]]), "sell": None if x["exit_session"] is None else str(P.dates[x["exit_session"]]), "result_rs": r2(x["pnl"], 0), "times_risk": r2(x["r_net"], 1), "why": x["reason"]} for x in tr]
    cup = [x for x in keepres["LEADER|CORE10W"][0]["trades"] if x["sym_j"] == jc]
    out["cupid_core10w_first_start"] = {"trades": len(cup), "total_rs": r2(sum(x["pnl"] for x in cup), 0), "best_times_risk": r2(max([x["r_net"] for x in cup] or [0]), 1)}
    del P
    # ---------------- unseen stretch on the full store
    P, AGE = load(""); lo = next(t for t in range(P.T) if str(P.dates[t]) >= UNSEEN_FROM); ud = E.prepare(P, AGE, lo, P.T - 2); u_last = P.T - 1
    wk_end, W10, E20 = slow_lines(P); Core = core_class(A, wk_end, W10, E20)
    mk = {"SWING": lambda j, u, entry, stop: A.HalfTrail(P, j, u, entry, stop), "CORE10W": lambda j, u, entry, stop: Core(P, j, u, entry, stop, "10W"), "CORE_E20": lambda j, u, entry, stop: Core(P, j, u, entry, stop, "E20")}
    O = build_orders(P, ud); D = {(a, f): make_days(P, ud, a, f) for a in ("LOW3", "DAYLOW") for f in ("OPEN", "LIMIT")}; un = {}
    for en in ENTRIES:
        fam = en.split("_")[0]; fill = "LIMIT" if en.endswith("LIMIT") else "OPEN"; dd = D[("LOW3" if fam in ("LEADER", "DIP") else "DAYLOW", fill)]
        for ex in EXITS:
            res = run_account_d(P, dd, CFG, lo, lambda t, d: O[fam].get(t), u_last, mk[ex], COSTS[0], None, fill == "LIMIT"); sm = E.summarise(res, P.dates)
            un[f"{en}|{ex}"] = {"return_pct": sm["return_pct"], "trades": sm["trades"], "open_at_end": sm["open_at_end"], "max_drawdown_pct": sm["max_drawdown_pct"]}
    out["unseen"] = {"signals": f"{P.dates[lo]} .. {P.dates[P.T - 2]}", "marked_to": str(P.dates[-1]), "hold_every_stock_pct": r2(100 * (E.basket_curve(P, ud, lo, u_last)[-1] / EQ0 - 1)), "accounts": un}
    out["_meta"]["runtime_seconds"] = round(time.time() - t_all)
    return out


# ================================================================ report
def _p(x): return "n/a" if x is None else f"{x:+.1f}%"
EN = {"LEADER": "Leaders, bought at the next open (the baseline entry)", "DIP_OPEN": "Leaders on a dip, next open", "DIP_LIMIT": "Leaders on a dip, resting limit at the close",
      "GAP_OPEN": "Gap up 5%+ that held, next open", "GAP_LIMIT": "Gap up 5%+ that held, resting limit at the close", "LIMIT2_OPEN": "Two limit-style closes, next open", "LIMIT2_LIMIT": "Two limit-style closes, resting limit at the close"}
EX = {"SWING": "Swing exit (as now)", "CORE10W": "Core held to a weekly close under the 10-week average", "CORE_E20": "Core held to two closes under the 20-session average"}


def render(doc):
    m = doc["_meta"]; g = doc["grid"]; p0 = doc["part0"]; base = g["LEADER|SWING"]; L = []
    L += ["# Edge hunt D: hold the core, enter without chasing (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-edge-hunt-d-20261118-122", "",
          f"**EXPLORATORY, on a used window.** Signals {m['window']['signals']}, prices to {m['window']['simulated_to']}. The leader rule, the dip and the gap and limit signs were all first seen on this same stretch, so every number here flatters. "
          "Rules written down first (`design/EDGE_HUNT_D_PREREG_2026-11-18.md`). The 2010 re-run and the paper accounts decide. Generated from `design/data/edge_hunt_d.json`.", ""]
    passing = [k for k, a in g.items() if a["support"].get("passes")]
    c10 = g["LEADER|CORE10W"]; ce = g["LEADER|CORE_E20"]
    po, pn = p0["baseline_ten_starts_old_loader"], p0["baseline_ten_starts_new_loader"]; nc = doc["baseline_without_cupid"]
    de, dl_, go, gl = g["DIP_OPEN|CORE_E20"], g["DIP_LIMIT|CORE_E20"], g["GAP_OPEN|CORE_E20"], g["GAP_LIMIT|CORE_E20"]; l2 = g["LIMIT2_OPEN|SWING"]; u = doc["unseen"]["accounts"]
    swing_moves = [round(b - a, 1) for a, b in zip(po["runs"], pn["runs"])]
    L += ["## Reading", "",
          f"1. **Fixing the prices shook the baseline.** Same leader rule, corrected bonus and split days: the worst of ten starts fell from {_p(po['worst_pct'])} to {_p(pn['worst_pct'])}; the median stayed ({_p(po['median_pct'])} to {_p(pn['median_pct'])}). "
          f"Single starts moved by as much as {max(abs(x) for x in swing_moves):.0f} points. **Treat any gap under about 15 points between two rows below as noise.**",
          f"2. **Cupid is a large part of the baseline.** Without it the swing account's median is {_p(nc['median_pct'])}, not {_p(base['median_pct'])}.",
          f"3. **Holding the core helps only with the faster of the two slow exits.** On the same leaders: swing exit median {_p(base['median_pct'])} (worst {_p(base['worst_pct'])}, drawdown {_p(base['worst_drawdown_pct'])}); "
          f"core to the 10-week average {_p(c10['median_pct'])} (worst {_p(c10['worst_pct'])}): no better; core to two closes under the 20-session average {_p(ce['median_pct'])} (worst {_p(ce['worst_pct'])}, drawdown {_p(ce['worst_drawdown_pct'])}), "
          f"and {_p(ce['without_cupid']['median_pct'])} without Cupid against the swing account's {_p(nc['median_pct'])}.",
          f"4. **Best row: leaders bought on a dip at the next open, core held on the 20-session exit:** worst {_p(de['worst_pct'])}, median {_p(de['median_pct'])}, best {_p(de['best_pct'])}, drawdown {_p(de['worst_drawdown_pct'])}; {_p(de['cost_025']['median_pct'])} at 0.25% a side; {_p(de['without_cupid']['median_pct'])} without Cupid. "
          "The dip cut was chosen on this same window, so this is the most flattered number in the report.",
          f"5. **Resting limit orders did worse, not better.** Dip leaders with the same exit: next open {_p(de['median_pct'])}, limit at the close {_p(dl_['median_pct'])}. Gaps: {_p(go['median_pct'])} against {_p(gl['median_pct'])}. "
          "A limit at the close fills on the stocks that fall the next day and misses the ones that leave. Not chasing has a cost.",
          f"6. **The strongest sign in the scan is not a trade.** Two limit-style closes, bought next open: median {_p(l2['median_pct'])}.",
          f"7. **A gap that held is the calmest candidate:** with a core, median {_p(go['median_pct'])}, worst {_p(go['worst_pct'])}, drawdown {_p(go['worst_drawdown_pct'])}, on about {g['GAP_OPEN|CORE_E20']['first_start']['trades']} trades.",
          f"8. **The unseen two months were bad for all of it:** leaders swing {_p(u['LEADER|SWING']['return_pct'])}, leaders core {_p(u['LEADER|CORE_E20']['return_pct'])}, dip core {_p(u['DIP_OPEN|CORE_E20']['return_pct'])}, gap core {_p(u['GAP_OPEN|CORE_E20']['return_pct'])}; holding every stock {_p(doc['unseen']['hold_every_stock_pct'])}.",
          f"9. **Accounts passing every pre-set condition: {len(passing)} of {len(g) - 1}**" + (": " + "; ".join(f"{EN[k.split('|')[0]].lower()} + {EX[k.split('|')[1]].lower()}" for k in passing) + "." if passing else "."), ""]
    L += ["## Part 0. The price loader", "",
          f"{p0['corporate_action_days']} days in the store were flagged as corporate actions. {p0['resolved_with_a_ratio']} now get their share ratio; {len(p0['kept_as_real_falls'])} were real crashes the old rule had flattened ("
          + ", ".join(f"{s} {d} {r:+.1f}%" for s, d, r in p0["kept_as_real_falls"]) + f"); {p0['left_flat']} stay flat (rises beyond 25%, listing prints, no ratio fits).",
          f"CUPID 2026-03-09 resolves to a ratio of {p0['cupid_2026_03_09']['ratio']:g} (4:1 bonus), day's move {p0['cupid_2026_03_09']['day_return_pct']:+.1f}%.",
          f"Edge hunt A's baseline, ten starts: old loader worst {_p(p0['baseline_ten_starts_old_loader']['worst_pct'])}, median {_p(p0['baseline_ten_starts_old_loader']['median_pct'])}, best {_p(p0['baseline_ten_starts_old_loader']['best_pct'])}; "
          f"new loader worst {_p(p0['baseline_ten_starts_new_loader']['worst_pct'])}, median {_p(p0['baseline_ten_starts_new_loader']['median_pct'])}, best {_p(p0['baseline_ten_starts_new_loader']['best_pct'])}.", ""]
    L += ["## Parts 1 and 2. Every entry with every exit (Rs 1,50,000, ten starts, 0.20% a side)", "",
          f"Holding every seasoned stock from the same starts: median {_p(base['hold_every_stock_median_pct'])}.", "",
          "| Entry | Exit | Worst | Median | Best | Worst drawdown | Median at 0.125% / 0.25% a side | Trades (first start) | Win rate | 5x-risk trades | Passes |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for en in ENTRIES:
        for ex in EXITS:
            a = g[f"{en}|{ex}"]; s = a["support"]; fs = a["first_start"]; xx = a["first_start_extra"]
            L.append(f"| {EN[en]} | {EX[ex]} | {_p(a['worst_pct'])} | **{_p(a['median_pct'])}** | {_p(a['best_pct'])} | {_p(a['worst_drawdown_pct'])} | {_p(a['cost_0125']['median_pct'])} / {_p(a['cost_025']['median_pct'])} | {fs['trades']} | {fs['win_rate_pct']}% | {xx['plus5r']} | "
                     + ("baseline" if s.get("baseline") else "YES" if s["passes"] else "no: " + ", ".join(x.split(" ")[0] for x in s["failed"])) + " |")
    L += ["", "D1 median above the baseline; D2 worst start above zero; D3 drawdown no deeper than -35%; D4 above 95% of random accounts (only where the luck check ran); D5 median above zero at 0.25% a side; D6 median above the baseline without Cupid.", ""]
    L += ["## What holding the core did", ""]
    x = c10["first_start_extra"]; y = base["first_start_extra"]
    L += [f"- First start, leaders: the swing exit held a finished trade {y['mean_sessions_held_closed']} sessions on average (longest {y['longest_held_sessions']}); the core exit {x['mean_sessions_held_closed']} (longest {x['longest_held_sessions']}). "
          f"Trades making 5x their risk or more: {y['plus5r']} against {x['plus5r']}; 10x or more: {y['plus10r']} against {x['plus10r']}. Cost paid: Rs {y['cost_paid_rs']:,.0f} against Rs {x['cost_paid_rs']:,.0f}.",
          f"- Cupid under the core exit (first start): {doc['cupid_core10w_first_start']['trades']} trades, Rs {doc['cupid_core10w_first_start']['total_rs']:,.0f}, best {doc['cupid_core10w_first_start']['best_times_risk']} times its risk. Under the swing exit it was 10 trades and about Rs 14,100.",
          "- Its biggest trades: " + "; ".join(f"{t['sym']} Rs {t['result_rs']:,.0f} ({t['times_risk']}x risk, {t['buy']} to {t['sell'] or 'still open'})" for t in doc["core_top_trades_first_start"][:6]) + ".",
          f"- Open positions at the end carry {x['open_share_of_result_pct']}% of the first-start result ({x['open_at_end']} open): that part is not banked.", ""]
    e = doc["extra"]
    L += ["## Extra rows (leaders)", "", "| Account | Worst | Median | Best | Worst drawdown |", "|---|---|---|---|---|",
          f"| Core (10-week), 12 slots instead of 8 | {_p(e['CORE10W_12_open']['worst_pct'])} | {_p(e['CORE10W_12_open']['median_pct'])} | {_p(e['CORE10W_12_open']['best_pct'])} | {_p(e['CORE10W_12_open']['worst_drawdown_pct'])} |",
          f"| Swing exit, bigger after a washout (1.5% / 0.75% risk) | {_p(e['WASHOUT_SWING']['worst_pct'])} | {_p(e['WASHOUT_SWING']['median_pct'])} | {_p(e['WASHOUT_SWING']['best_pct'])} | {_p(e['WASHOUT_SWING']['worst_drawdown_pct'])} |",
          f"| Core (10-week), bigger after a washout | {_p(e['WASHOUT_CORE10W']['worst_pct'])} | {_p(e['WASHOUT_CORE10W']['median_pct'])} | {_p(e['WASHOUT_CORE10W']['best_pct'])} | {_p(e['WASHOUT_CORE10W']['worst_drawdown_pct'])} |", "",
          f"The bigger size applied on {e['press_evenings']} of {e['evenings']} evenings.", ""]
    L += ["## Is it the picking or just the holding? (200 random-pick accounts with the same exit)", ""]
    for k, v in doc["luck"].items():
        L.append(f"- {EN[k.split('|')[0]]}, {EX[k.split('|')[1]].lower()} (start {v['start_signal']}): real {_p(v['real_pct'])}; random picks median {_p(v['median_random_pct'])}, 95th best {_p(v['p95_random_pct'])}, best {_p(v['best_random_pct'])}. Above {v['position_pct']}% of them.")
    for k, v in doc.get("luck_added_after_the_run", {}).items():
        L.append(f"- Added after the run, for a passing account: {EN[k.split('|')[0]]}, {EX[k.split('|')[1]].lower()} (start {v['start_signal']}): real {_p(v['real_pct'])}; random picks median {_p(v['median_random_pct'])}, 95th best {_p(v['p95_random_pct'])}. Above {v['position_pct']}% of them.")
    u = doc["unseen"]
    L += ["", f"## The unseen stretch (signals {u['signals']}, marked to {u['marked_to']}; holding every stock {_p(u['hold_every_stock_pct'])})", "", "| Entry | Swing | Core (10-week) | Core (20-session) |", "|---|---|---|---|"]
    for en in ENTRIES: L.append(f"| {EN[en]} | " + " | ".join(f"{_p(u['accounts'][f'{en}|{ex}']['return_pct'])} ({u['accounts'][f'{en}|{ex}']['trades']} trades)" for ex in EXITS) + " |")
    L += ["", "Two months is too short for a core exit to show anything: no trade has had time to be held.", "",
          "## Limits", "", "- A used window: the entries and the idea of holding were both suggested by this same data. Expect less on new data.",
          "- The core exit's result leans on a handful of long trades; open positions at the end are marked, not sold.", "- Limit fills are judged from daily lows; a real resting order can miss a fill the low suggests, or fill and keep falling.",
          "- The bonus / split ratios are estimated from prices, not read from the exchange's corporate-action list.", "- No independent auditor; second-route checks in `tools/research/test_edge_hunt_d.py`.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--md-only", action="store_true"); a = ap.parse_args(argv)
    check_registration()
    if not a.md_only:
        doc = C._clean(study()); OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    doc = json.loads(OUT.read_text(encoding="utf-8")); MD.write_text(render(doc), encoding="utf-8")
    print("wrote", OUT.name, MD.name, "| passing:", [k for k, v in doc["grid"].items() if v["support"].get("passes")])


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Edge hunt L (21 Nov 2026): absorption days and distribution days (heavy delivery, and the close against the day's average traded price).
Registration: design/EDGE_HUNT_L_PREREG_2026-11-21.md (md5 checked before anything runs). patterns_core.py is used as frozen.
Usage, from SatMaps/: BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_l.py
Output: design/data/edge_hunt_l.json"""
import hashlib, json, os, sys, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
import edge_hunt_j as J
REG = ROOT / "design" / "EDGE_HUNT_L_PREREG_2026-11-21.md"; REG_MD5 = "e4a908548de170e8d6dfb75b91dd22e1"; OUT = ROOT / "design" / "data" / "edge_hunt_l.json"
GAP = 20; COST = 0.40; HEAVY = 1.5; TOP, BOTTOM = 0.70, 0.35; CLUSTER_N, CLUSTER_W = 3, 10


def main():
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, patterns_core as PC, asym_core as A
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; di = {d: i for i, d in enumerate(dates)}; col = {str(s): j for j, s in enumerate(P.syms)}; T, N = P.T, P.N
    try: fund = A.fund_symbol_mask(P); fund_from = "asym_core.fund_symbol_mask on this panel"
    except Exception:
        import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        fund = np.array([str(s) in fs for s in P.syms]); fund_from = "edge hunt F's fund list (the frozen screen failed on this long panel)"
    C, Hh, L, AV, DQ = P.C, P.Hh, P.L, P.AV, P.DQ
    ABS = np.zeros((T, N), bool); DIS = np.zeros((T, N), bool)
    with np.errstate(all="ignore"):
        for t in range(61, T):
            w = DQ[t - 60:t]; n_ok = np.isfinite(w).sum(axis=0); med = np.nanmedian(w, axis=0); heavy = (n_ok >= 40) & (med > 0) & (DQ[t] >= HEAVY * med)
            span = Hh[t] - L[t]; clv = np.where(span > 0, (C[t] - L[t]) / span, np.nan); ok = heavy & np.isfinite(clv) & np.isfinite(AV[t])
            ABS[t] = ok & (C[t] > AV[t]) & (clv >= TOP); DIS[t] = ok & (C[t] < AV[t]) & (clv <= BOTTOM)
    cs = lambda M: np.vstack([np.zeros((1, N), int), np.cumsum(M, axis=0)])
    cA, cD = cs(ABS), cs(DIS); roll = lambda c, t, w: c[t + 1] - c[t + 1 - w]
    lo = PC.LEAD + 5; kinds = ("L1", "L2", "L3", "L4"); last = {k: np.full(N, -10 ** 9) for k in kinds}; ev = {k: [] for k in kinds}; share = {k: [] for k in kinds}
    for t in range(lo, T - 1):
        u = PC.universe(P, t, fund); sig = {"L1": ABS[t], "L2": roll(cA, t, CLUSTER_W) >= CLUSTER_N, "L3": DIS[t], "L4": roll(cD, t, CLUSTER_W) >= CLUSTER_N}
        fw = PC.forward(P, t)
        for k in kinds:
            on = sig[k] & u; new = on & (t - last[k] > GAP); last[k][sig[k]] = t; share[k].append(float(on[u].mean()) if u.any() else 0.0)
            if fw is None or not new.any(): continue
            m = u & fw["ok"]; b20 = float(np.nanmean(fw["r20"][m])); b5 = float(np.nanmean(fw["r5"][m])); b10 = float(np.nanmean(fw["r10"][m]))
            for j in np.nonzero(new & fw["ok"])[0]:
                ev[k].append({"t": t, "entry": dates[t + 1], "x20": 100 * (float(fw["r20"][j]) - b20), "x5": 100 * (float(fw["r5"][j]) - b5), "x10": 100 * (float(fw["r10"][j]) - b10), "up10": bool(fw["up10"][j]), "dn10": bool(fw["dn10"][j])})
    rng = np.random.default_rng(20261121)
    def block(rows, cost):
        if not rows: return {"events": 0}
        g = defaultdict(list)
        for e in rows: g[e["t"]].append(e["x20"] - cost)
        b = J.boot_mean(g, rng)
        return {"events": len(rows), "evenings": len(g), "mean_pct": b[0], "range90_pct": b[1:], "after_5_pct": round(float(np.nanmean([e["x5"] for e in rows])), 2), "after_10_pct": round(float(np.nanmean([e["x10"] for e in rows])), 2),
                "rose_10pct_per_100": round(100 * float(np.mean([e["up10"] for e in rows])), 1), "fell_10pct_per_100": round(100 * float(np.mean([e["dn10"] for e in rows])), 1)}
    out = {"_meta": {"built_by": "tools/research/edge_hunt_l.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "fund_list": fund_from, "cost_pct": COST,
                     "showing_on_an_average_evening_per_100": {k: round(100 * float(np.mean(share[k])), 2) for k in kinds}}}
    for k in kinds:
        up = k in ("L1", "L2"); per = {"design": [e for e in ev[k] if e["entry"] <= "2024-12-31"], "holdout": [e for e in ev[k] if e["entry"] >= "2025-01-01"]}
        res = {p: block(rows, COST if up else 0.0) for p, rows in per.items()}
        if any(res[p]["events"] < 200 for p in per): rd = "too few to read"
        else:
            los = [res[p]["range90_pct"][0] for p in per]; his = [res[p]["range90_pct"][1] for p in per]
            want = all(x > 0 for x in los) if up else all(x < 0 for x in his); opp = all(x < 0 for x in his) if up else all(x > 0 for x in los)
            rd = "shown on history" if want else "the opposite is shown on history" if opp else "not shown here"
            res["narrow"] = bool(want and min(abs(x) for x in (los if up else his)) < 0.25)
        res["reading"] = rd; res["measure"] = "net excess after 0.40%" if up else "excess, no cost (a warning to a holder)"; out[k] = res
    # L5: an absorption day in the 10 sessions to the evening before a named institutional net buy day (2026)
    net = defaultdict(float)
    for r in J.jl("deals.jsonl"):
        if r.get("round_trip") is True or r.get("client_class") not in J.INST: continue
        net[(r["date"], r["symbol"])] += (r.get("value_cr") or 0.0) * (1 if r["side"] == "BUY" else -1)
    rows = []
    for (d, s), v in sorted(net.items()):
        j = col.get(s)
        if v <= 0 or j is None or d not in di: continue
        q = di[d] - 1
        if q < lo: continue
        u = PC.universe(P, q, fund)
        if not u[j]: continue
        had = roll(cA, q, CLUSTER_W) >= 1; rows.append((q, float(had[j]), float(had[u].mean())))
    b = J.boot_lift(rows, rng)
    out["L5"] = {"events": len(rows), "had_an_absorption_day_per_100": round(100 * float(np.mean([x[1] for x in rows])), 1) if rows else None, "any_stock_per_100": round(100 * float(np.mean([x[2] for x in rows])), 1) if rows else None, "lift": None if b is None else b[0], "range90": None if b is None else b[1:],
                 "reading": "too few to read" if len(rows) < 60 else "the sign is a tell" if b[0] >= 1.5 and b[1] > 1.0 else "not shown here"}
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

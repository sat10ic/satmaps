#!/usr/bin/env python3
"""Edge hunt N (21 Nov 2026): ratio charts. A stock's price over the market's, and its group's over the market's: do the ratio line's new highs mark better stocks?
Registration: design/EDGE_HUNT_N_PREREG_2026-11-21.md (md5 checked before anything runs). patterns_core.py is used as frozen.
Usage, from SatMaps/: BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_n.py
Output: design/data/edge_hunt_n.json"""
import hashlib, json, os, sys, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
import edge_hunt_j as J
REG = ROOT / "design" / "EDGE_HUNT_N_PREREG_2026-11-21.md"; REG_MD5 = "7efa7760fbe65670240bfb7c05f1a031"; OUT = ROOT / "design" / "data" / "edge_hunt_n.json"
GAP = 20; COST = 0.40; W = 250; WG = 63; UNDER = 0.97


def main():
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, patterns_core as PC, asym_core as A
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T, N = P.T, P.N; AC, C, TO = P.AC, P.C, P.TO; th = np.asarray(P.th)
    try: fund = A.fund_symbol_mask(P); fund_from = "asym_core.fund_symbol_mask on this panel"
    except Exception:
        import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        fund = np.array([str(s) in fs for s in P.syms]); fund_from = "edge hunt F's fund list (the frozen screen failed on this long panel)"
    # market line and group lines (equal weight, members fixed by yesterday's liquidity)
    groups = sorted(set(th.tolist())); gi = {g: k for k, g in enumerate(groups)}; gcol = np.array([gi[g] for g in th.tolist()]); G = len(groups)
    mkt = np.ones(T); grp = np.ones((T, G)); grp_ok = np.zeros((T, G), bool)
    with np.errstate(all="ignore"):
        for t in range(21, T):
            med = np.nanmedian(TO[t - 20:t], axis=0); r = AC[t] / AC[t - 1] - 1; m = np.isfinite(r) & (med >= PC.LIQ_FLOOR) & (C[t - 1] >= PC.PRICE_FLOOR) & ~fund
            mkt[t] = mkt[t - 1] * (1 + (float(np.mean(r[m])) if m.any() else 0.0))
            sums = np.bincount(gcol[m], weights=r[m], minlength=G); cnts = np.bincount(gcol[m], minlength=G); has = cnts >= 5
            grp[t] = grp[t - 1] * (1 + np.where(has, sums / np.maximum(1, cnts), 0.0)); grp_ok[t] = has
    ratio = AC / mkt[:, None]; gratio = grp / mkt[:, None]
    lo = max(PC.LEAD + 5, W + 22); kinds = ("N1", "N2", "PH_ONLY"); last = {k: np.full(N, -10 ** 9) for k in kinds}; ev = {k: [] for k in kinds}; share = defaultdict(list)
    for t in range(lo, T - 1):
        u = PC.universe(P, t, fund)
        with np.errstate(all="ignore"):
            wr = ratio[t - W + 1:t + 1]; enough = np.isfinite(wr).sum(axis=0) >= 240; rh = enough & np.isfinite(ratio[t]) & (ratio[t] >= np.nanmax(wr, axis=0))
            wp = AC[t - W + 1:t + 1]; pmax = np.nanmax(wp, axis=0); ph = enough & np.isfinite(AC[t]) & (AC[t] >= pmax)
            ghigh = grp_ok[t] & (gratio[t] >= np.max(gratio[t - WG + 1:t + 1], axis=0)); g_lead = ghigh[gcol]
        sig = {"N1": rh, "N2": rh & (AC[t] <= UNDER * pmax), "PH_ONLY": ph & ~rh}
        fw = PC.forward(P, t)
        for k in kinds:
            on = sig[k] & u; new = on & (t - last[k] > GAP); last[k][sig[k]] = t; share[k].append(float(on[u].mean()) if u.any() else 0.0)
            if fw is None or not new.any(): continue
            m = u & fw["ok"]; b20 = float(np.nanmean(fw["r20"][m])); b5 = float(np.nanmean(fw["r5"][m])); b10 = float(np.nanmean(fw["r10"][m]))
            for j in np.nonzero(new & fw["ok"])[0]:
                ev[k].append({"t": t, "entry": dates[t + 1], "x20": 100 * (float(fw["r20"][j]) - b20), "x5": 100 * (float(fw["r5"][j]) - b5), "x10": 100 * (float(fw["r10"][j]) - b10), "up10": bool(fw["up10"][j]), "dn10": bool(fw["dn10"][j]), "g_lead": bool(g_lead[j])})
    rng = np.random.default_rng(20261121); per = lambda rows: {"design": [e for e in rows if e["entry"] <= "2024-12-31"], "holdout": [e for e in rows if e["entry"] >= "2025-01-01"]}
    def block(rows, cost):
        if not rows: return {"events": 0}
        g = defaultdict(list)
        for e in rows: g[e["t"]].append(e["x20"] - cost)
        b = J.boot_mean(g, rng)
        return {"events": len(rows), "evenings": len(g), "mean_pct": b[0], "range90_pct": b[1:], "after_5_pct": round(float(np.nanmean([e["x5"] for e in rows])), 2), "after_10_pct": round(float(np.nanmean([e["x10"] for e in rows])), 2),
                "rose_10pct_per_100": round(100 * float(np.mean([e["up10"] for e in rows])), 1), "fell_10pct_per_100": round(100 * float(np.mean([e["dn10"] for e in rows])), 1)}
    def diff(a, b):
        ga, gb = defaultdict(list), defaultdict(list)
        for e in a: ga[e["t"]].append(e["x20"])
        for e in b: gb[e["t"]].append(e["x20"])
        d = J.boot_diff(ga, gb, rng)
        return {"first_side": len(a), "second_side": len(b), "first_side_excess_pct": round(float(np.mean([e["x20"] for e in a])), 3) if a else None, "second_side_excess_pct": round(float(np.mean([e["x20"] for e in b])), 3) if b else None,
                "difference_pct": None if d is None else d[0], "range90_pct": None if d is None else d[1:]}
    def read_net(res):
        if any(res[p]["events"] < 200 for p in ("design", "holdout")): return "too few to read"
        los = [res[p]["range90_pct"][0] for p in ("design", "holdout")]; his = [res[p]["range90_pct"][1] for p in ("design", "holdout")]
        return "shown on history" if all(x > 0 for x in los) else "the opposite is shown on history" if all(x < 0 for x in his) else "not shown here"
    def read_diff(res):
        if any(res[p]["first_side"] < 200 or res[p]["second_side"] < 200 for p in ("design", "holdout")): return "too few to read"
        los = [res[p]["range90_pct"][0] for p in ("design", "holdout")]; his = [res[p]["range90_pct"][1] for p in ("design", "holdout")]
        return "shown on history" if all(x > 0 for x in los) else "the opposite is shown on history" if all(x < 0 for x in his) else "not shown here"
    out = {"_meta": {"built_by": "tools/research/edge_hunt_n.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "fund_list": fund_from, "groups": G, "cost_pct": COST,
                     "showing_on_an_average_evening_per_100": {k: round(100 * float(np.mean(v)), 2) for k, v in share.items()}}}
    p1, p2, p3 = per(ev["N1"]), per(ev["N2"]), per(ev["PH_ONLY"])
    out["N1"] = {p: block(p1[p], COST) for p in p1}; out["N1"]["reading"] = read_net(out["N1"])
    out["N2"] = {p: block(p2[p], COST) for p in p2}; out["N2"]["reading"] = read_net(out["N2"])
    out["N3"] = {p: diff(p2[p], p3[p]) for p in p2}; out["N3"]["reading"] = read_diff(out["N3"])
    out["N4"] = {p: diff([e for e in p1[p] if e["g_lead"]], [e for e in p1[p] if not e["g_lead"]]) for p in p1}; out["N4"]["reading"] = read_diff(out["N4"])
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

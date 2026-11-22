#!/usr/bin/env python3
"""Situation map (22 Nov 2026). Owner: "find the edge cases from within the randomness". NOT a pass/fail test and not registered as one: an exploratory map of where the
big winners came from. For every leader signal (as edge hunts K, M, N) and for the whole universe, by the situation on the evening:
  market state (share of liquid stocks above their 50-session average: 60+ helping, 40 or less hurting, else mixed),
  sessions since the market was last washed out (that share under 20),
  whether the stock's group was at a 63-session ratio high, how stretched the stock was.
Outcomes from the next open: 20- and 60-session result against the average stock, and the tail: closed 30%+ up at some point in 60 sessions; closed 15%+ down at some point.
The cuts were written here before any number was seen; cells under 100 signals are not printed. Every number is a description of 2021-2026, to be read as a lead, not a rule.
Usage, from SatMaps/: BHAV=<joined store> EDGE_LONG_CACHE=<cache> python3 tools/research/situation_map.py
Output: design/data/situation_map.json"""
import json, os, sys, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
OUT = ROOT / "design" / "data" / "situation_map.json"; GAP = 20; LONG = 60; MIN_N = 100


def main():
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, patterns_core as PC, asym_core as A
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T, N = P.T, P.N; AC, AO, AH, AL, C, TO, RG = P.AC, P.AO, P.AH, P.AL, P.C, P.TO, P.rng; th = np.asarray(P.th)
    try: fund = A.fund_symbol_mask(P)
    except Exception:
        import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        fund = np.array([str(s) in fs for s in P.syms])
    groups = sorted(set(th.tolist())); gi = {g: k for k, g in enumerate(groups)}; gcol = np.array([gi[g] for g in th.tolist()]); G = len(groups); mkt = np.ones(T); grp = np.ones((T, G)); grp_ok = np.zeros((T, G), bool)
    with np.errstate(all="ignore"):
        for t in range(21, T):
            med = np.nanmedian(TO[t - 20:t], axis=0); r = AC[t] / AC[t - 1] - 1; m = np.isfinite(r) & (med >= PC.LIQ_FLOOR) & (C[t - 1] >= PC.PRICE_FLOOR) & ~fund
            mkt[t] = mkt[t - 1] * (1 + (float(np.mean(r[m])) if m.any() else 0.0)); sums = np.bincount(gcol[m], weights=r[m], minlength=G); cnts = np.bincount(gcol[m], minlength=G); has = cnts >= 5
            grp[t] = grp[t - 1] * (1 + np.where(has, sums / np.maximum(1, cnts), 0.0)); grp_ok[t] = has
    gratio = grp / mkt[:, None]; lo = PC.LEAD + 5; breadth = np.full(T, np.nan); U = {}
    for t in range(lo - 60, T):
        if t < PC.LEAD: continue
        u = PC.universe(P, t, fund); U[t] = u
        with np.errstate(all="ignore"): ma50 = np.nanmean(AC[t - 49:t + 1], axis=0); breadth[t] = 100 * float(np.mean((AC[t] > ma50)[u])) if u.any() else np.nan
    last = np.full(N, -10 ** 9); sig = []; base = []
    for t in range(lo, T - 1 - LONG):
        u = U[t]; e = t + 1
        with np.errstate(all="ignore"):
            st = AC[t] / AC[t - 63] - 1; ok = u & np.isfinite(st)
            if ok.sum() < 100: continue
            cut = np.nanpercentile(st[ok], 95); lead = ok & (st >= cut); new = lead & (t - last > GAP); last[lead] = t
            o = AO[e]; path = AC[e:e + LONG] / o - 1; good = u & np.isfinite(o) & (AH[e] != AL[e]) & np.isfinite(path[19]) & np.isfinite(path[LONG - 1])
            r20, r60 = path[19], path[LONG - 1]; up30 = np.nanmax(np.where(np.isfinite(path), path, -np.inf), axis=0) >= 0.30; dn15 = np.nanmin(np.where(np.isfinite(path), path, np.inf), axis=0) <= -0.15
            b20, b60 = float(np.nanmean(r20[good])), float(np.nanmean(r60[good])); bt, bd = float(np.mean(up30[good])), float(np.mean(dn15[good]))
            usual = np.nanmean(RG[t - 19:t + 1], axis=0); stretch = 100 * (AC[t] / np.nanmean(AC[t - 19:t + 1], axis=0) - 1) / usual
            ghigh = grp_ok[t] & (gratio[t] >= np.max(gratio[t - 62:t + 1], axis=0)); g_lead = ghigh[gcol]
        b = breadth[t]; state = "helping" if b >= 60 else "hurting" if b <= 40 else "mixed"; w = breadth[max(lo - 60, t - 59):t + 1]; since = int(len(w) - 1 - np.max(np.nonzero(w < 20)[0])) if (w < 20).any() else None
        wash = "within 20 sessions of a washout" if since is not None and since <= 20 else "21 to 60 sessions after a washout" if since is not None else "no washout in 60 sessions"
        b5 = breadth[t] - breadth[t - 5]; turn = "breadth rising over 5 sessions" if b5 > 3 else "breadth falling over 5 sessions" if b5 < -3 else "breadth flat"
        base.append({"t": t, "year": dates[e][:4], "state": state, "wash": wash, "turn": turn, "n": int(good.sum()), "tail": bt, "pain": bd})
        for j in np.nonzero(new & good)[0]:
            s3 = "stretched (3+ usual moves over its 20-day average)" if stretch[j] >= 3 else "near its average (under 1.5)" if stretch[j] < 1.5 else "between"
            sig.append({"t": t, "year": dates[e][:4], "state": state, "wash": wash, "turn": turn, "group": "group leading" if g_lead[j] else "group not leading", "stretch": s3,
                        "x20": 100 * (float(r20[j]) - b20), "x60": 100 * (float(r60[j]) - b60), "tail": bool(up30[j]), "pain": bool(dn15[j])})
    def cell(rows, bases):
        n = len(rows)
        if n < MIN_N: return None
        bt = float(np.average([b["tail"] for b in bases], weights=[b["n"] for b in bases])) if bases else None; bp = float(np.average([b["pain"] for b in bases], weights=[b["n"] for b in bases])) if bases else None
        tail = float(np.mean([r["tail"] for r in rows])); x60 = np.array([r["x60"] for r in rows])
        return {"signals": n, "evenings": len({r["t"] for r in rows}), "after_20_vs_average_pct": round(float(np.mean([r["x20"] for r in rows])), 2), "after_60_vs_average_pct": round(float(x60.mean()), 2), "middle_after_60_pct": round(float(np.median(x60)), 2),
                "rose_30pct_per_100": round(100 * tail, 1), "any_stock_rose_30pct_per_100": None if bt is None else round(100 * bt, 1), "tail_lift": None if not bt else round(tail / bt, 2),
                "fell_15pct_per_100": round(100 * float(np.mean([r["pain"] for r in rows])), 1), "any_stock_fell_15pct_per_100": None if bp is None else round(100 * bp, 1)}
    def table(keys):
        g = defaultdict(list)
        for r in sig: g[tuple(r[k] for k in keys)].append(r)
        out = {}
        for kv, rows in sorted(g.items()):
            ts = {r["t"] for r in rows}; c = cell(rows, [b for b in base if b["t"] in ts])
            if c: out[" | ".join(kv)] = c
        return out
    doc = {"_meta": {"built_by": "tools/research/situation_map.py", "what": "exploratory map, not a registered pass/fail test; leads, not rules", "store": f"{dates[0]} .. {dates[-1]}", "leader_signals": len(sig), "evenings": len(base), "cells_under": MIN_N,
                     "evenings_by_state": {s: sum(1 for b in base if b["state"] == s) for s in ("helping", "mixed", "hurting")}},
           "all": cell(sig, base), "by_state": table(["state"]), "by_washout": table(["wash"]), "by_turn": table(["turn"]), "by_group": table(["group"]), "by_stretch": table(["stretch"]), "by_year": table(["year"]),
           "state_x_group": table(["state", "group"]), "state_x_stretch": table(["state", "stretch"]), "washout_x_group": table(["wash", "group"]), "state_x_turn": table(["state", "turn"])}
    OUT.write_text(json.dumps(doc, indent=1), encoding="utf-8"); print(json.dumps(doc, indent=1))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Edge hunt J (21 Nov 2026): named buyers, results filings and the daily-file accumulation footprint, from the first price a person could get.
Registration: design/EDGE_HUNT_J_PREREG_2026-11-21.md (md5 checked before anything runs). patterns_core.py is used as frozen (its md5 is checked against the daily-patterns study).
Usage, from SatMaps/: BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_j.py
Output: design/data/edge_hunt_j.json, design/EDGE_HUNT_J_2026-11-21.md"""
import hashlib, json, os, sys, warnings
from collections import defaultdict
from datetime import datetime
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
REG = ROOT / "design" / "EDGE_HUNT_J_PREREG_2026-11-21.md"; REG_MD5 = "baf0312f5f8a825aa8249cad18809940"; FEEDS = ROOT / "design" / "data" / "feeds"
OUT = ROOT / "design" / "data" / "edge_hunt_j.json"; MD = ROOT / "design" / "EDGE_HUNT_J_2026-11-21.md"
COST = 0.40; GAP = 20; DRAWS = 2000; INST = {"FPI", "MF", "INSURANCE"}; ACC = ("A1", "A2", "A3")
jl = lambda f: [json.loads(x) for x in open(FEEDS / f, encoding="utf-8") if x.strip()]


def boot_mean(by_t, rng):
    """by_t: {evening: [values]} -> mean and 90% range, resampling evenings"""
    ks = list(by_t); n = len(ks)
    if not n: return None
    sums = np.array([sum(by_t[k]) for k in ks]); cnts = np.array([len(by_t[k]) for k in ks]); idx = rng.integers(0, n, (DRAWS, n)); m = sums[idx].sum(1) / cnts[idx].sum(1)
    return [round(float(sums.sum() / cnts.sum()), 3), round(float(np.percentile(m, 5)), 3), round(float(np.percentile(m, 95)), 3)]


def boot_diff(a_t, b_t, rng):
    ks = sorted(set(a_t) | set(b_t)); n = len(ks)
    sa = np.array([sum(a_t.get(k, [])) for k in ks]); ca = np.array([len(a_t.get(k, [])) for k in ks]); sb = np.array([sum(b_t.get(k, [])) for k in ks]); cb = np.array([len(b_t.get(k, [])) for k in ks])
    if ca.sum() == 0 or cb.sum() == 0: return None
    idx = rng.integers(0, n, (DRAWS, n)); A = sa[idx].sum(1) / np.maximum(1, ca[idx].sum(1)); B = sb[idx].sum(1) / np.maximum(1, cb[idx].sum(1)); d = (A - B)[(ca[idx].sum(1) > 0) & (cb[idx].sum(1) > 0)]
    return [round(float(sa.sum() / ca.sum() - sb.sum() / cb.sum()), 3), round(float(np.percentile(d, 5)), 3), round(float(np.percentile(d, 95)), 3)]


def boot_lift(rows, rng):
    """rows: [(evening, flagged 0/1, base rate that evening)]"""
    g = defaultdict(lambda: [0.0, 0.0])
    for t, f, b in rows: g[t][0] += f; g[t][1] += b
    ks = list(g); n = len(ks)
    if not n: return None
    F = np.array([g[k][0] for k in ks]); B = np.array([g[k][1] for k in ks]); idx = rng.integers(0, n, (DRAWS, n)); den = B[idx].sum(1); L = (F[idx].sum(1) / np.where(den > 0, den, np.nan))
    return [round(float(F.sum() / B.sum()), 2), round(float(np.nanpercentile(L, 5)), 2), round(float(np.nanpercentile(L, 95)), 2)]


def main():
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    core_md5 = hashlib.md5((ROOT / "web" / "tools" / "patterns_core.py").read_bytes()).hexdigest()
    if core_md5 != json.loads((ROOT / "design" / "data" / "daily_patterns.json").read_text())["_meta"]["core_md5"]: raise SystemExit("patterns_core.py is not the graded version")
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, patterns_core as PC, asym_core as A
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; di = {d: i for i, d in enumerate(dates)}; col = {str(s): j for j, s in enumerate(P.syms)}; T = P.T
    try: fund = A.fund_symbol_mask(P); fund_from = "asym_core.fund_symbol_mask on this panel"
    except Exception:                                   # the frozen screen can fail on a long slice: fall back to edge hunt F's per-block fund list
        import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        fund = np.array([str(s) in fs for s in P.syms]); fund_from = "edge hunt F's fund list (the frozen screen failed on this long panel)"
    arr = np.array(dates); last_before = lambda day: int(np.searchsorted(arr, day)) - 1

    def when(day, hhmm):
        """(signal evening, evening before the information was public)"""
        if day in di:
            i = di[day]
            return (i - 1, i - 1) if hhmm < "09:15" else (i, i - 1) if hhmm < "15:30" else (i, i)
        i = last_before(day); return (i, i)
    U, FW, FL = {}, {}, {}
    def uni(t):
        if t not in U: U[t] = PC.universe(P, t, fund)
        return U[t]
    def fwd(t):
        if t not in FW: FW[t] = PC.forward(P, t)
        return FW[t]
    def foot(t):
        if t not in FL: f = PC.flags(P, t); FL[t] = f["A1"][0] | f["A2"][0] | f["A3"][0]
        return FL[t]
    lo = PC.LEAD + 5

    # ---- events: (kind, stock column, signal evening, evening before, extra)
    raw = defaultdict(list)
    for r in jl("ep_earnings_merged.jsonl"):
        ts = r.get("nse_filed_at"); j = col.get(str(r.get("symbol")))
        if r.get("source") != "nse_announcements" or not ts or j is None: continue
        t, tp = when(ts[:10], ts[11:16]); raw["RESULTS"].append((j, t, tp, None))
    net = defaultdict(float)
    for r in jl("deals.jsonl"):
        if r.get("round_trip") is True or r.get("client_class") not in INST: continue
        net[(r["date"], r["symbol"])] += (r.get("value_cr") or 0.0) * (1 if r["side"] == "BUY" else -1)
    for (d, s), v in net.items():
        j = col.get(s)
        if v > 0 and j is not None and d in di: raw["INST_BUY"].append((j, di[d], di[d] - 1, None))
    for r in jl("insider.jsonl"):
        j = col.get(str(r.get("symbol")))
        if not (r.get("is_promoter") and r.get("acq_disp") == "ACQ" and r.get("mode") == "Market Purchase") or j is None or not r.get("filed_at"): continue
        fa = r["filed_at"].strip(); dt = datetime.strptime(fa, "%d-%b-%Y %H:%M:%S" if fa.count(":") == 2 else "%d-%b-%Y %H:%M"); t, tp = when(dt.strftime("%Y-%m-%d"), dt.strftime("%H:%M"))   # some filings carry no seconds
        tf = r.get("trade_from"); q = (di[tf] - 1 if tf in di else last_before(tf)) if tf else None
        raw["PROMOTER_BUY"].append((j, t, tp, q))

    ev = {}; dropped = {}
    for kind, rows in raw.items():
        seen = {}; keep = []; cnt = defaultdict(int)
        for j, t, tp, q in sorted(set(rows), key=lambda x: (x[1], x[0])):
            if t < lo or tp < lo or t >= T - 1: cnt["outside the store"] += 1; continue
            if (j in seen) and t - seen[j] <= GAP: cnt["same stock within 20 sessions"] += 1; continue
            seen[j] = t
            if not uni(t)[j]: cnt["not in the liquid universe that evening"] += 1; continue
            fw = fwd(t)
            if fw is None: cnt["fewer than 20 sessions of prices after it"] += 1; continue
            if not fw["ok"][j]: cnt["no usable entry bar"] += 1; continue
            m = uni(t) & fw["ok"]; base = float(np.nanmean(fw["r20"][m])); ex = lambda k: round(100 * (float(fw[k][j]) - float(np.nanmean(fw[k][m]))), 3)
            keep.append({"j": j, "t": t, "entry": dates[t + 1], "x20": round(100 * (float(fw["r20"][j]) - base), 3), "x5": ex("r5"), "x10": ex("r10"), "up10": bool(fw["up10"][j]), "dn10": bool(fw["dn10"][j]), "foot": bool(foot(tp)[j]), "q": q})
        ev[kind] = keep; dropped[kind] = dict(cnt)
    rng = np.random.default_rng(20261121)

    def by_t(rows, f=lambda e: e["x20"]):
        g = defaultdict(list)
        for e in rows: g[e["t"]].append(f(e))
        return g
    def block(rows, net_of_cost):
        if not rows: return {"events": 0}
        b = boot_mean(by_t(rows, (lambda e: e["x20"] - COST) if net_of_cost else (lambda e: e["x20"])), rng)
        return {"events": len(rows), "evenings": len({e["t"] for e in rows}), "mean_pct": b[0], "range90_pct": b[1:], "after_5_pct": round(float(np.mean([e["x5"] for e in rows])), 2), "after_10_pct": round(float(np.mean([e["x10"] for e in rows])), 2),
                "rose_10pct_per_100": round(100 * float(np.mean([e["up10"] for e in rows])), 1), "fell_10pct_per_100": round(100 * float(np.mean([e["dn10"] for e in rows])), 1)}
    def diff(rows):
        a = [e for e in rows if e["foot"]]; b = [e for e in rows if not e["foot"]]; d = boot_diff(by_t(a), by_t(b), rng)
        return {"with_footprint": len(a), "without": len(b), "difference_pct": None if d is None else d[0], "range90_pct": None if d is None else d[1:]}
    clear = lambda b: b.get("range90_pct") is not None and b["range90_pct"][0] > 0
    narrow = lambda b: clear(b) and b["range90_pct"][0] < 0.25

    R = ev["RESULTS"]; per = {"design": [e for e in R if e["entry"] <= "2024-12-31"], "holdout": [e for e in R if e["entry"] >= "2025-01-01"]}
    out = {"_meta": {"built_by": "tools/research/edge_hunt_j.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "patterns_core_md5": core_md5, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "fund_list": fund_from,
                     "cost_pct": COST, "dropped": dropped, "events_kept": {k: len(v) for k, v in ev.items()}, "footprint_share_pct": {k: round(100 * float(np.mean([e["foot"] for e in v])), 1) if v else None for k, v in ev.items()}}}
    out["R0"] = {p: block(rows, True) for p, rows in per.items()}
    out["R1"] = {p: diff(rows) for p, rows in per.items()}
    out["R2"] = {p: block([e for e in rows if e["foot"]], True) for p, rows in per.items()}
    r_ok = all(out["R2"][p].get("events", 0) >= 200 for p in per)
    out["R1"]["reading"] = "too few to read" if not r_ok else "shown on history" if all(clear(out["R1"][p]) for p in per) else "not shown here"
    out["R2"]["reading"] = "too few to read" if not r_ok else "shown on history" if all(clear(out["R2"][p]) for p in per) else "not shown here"
    for code, kind in (("N1", "INST_BUY"), ("N2", "PROMOTER_BUY")):
        rows = ev[kind]; h = {"first_half": [e for e in rows if e["entry"] <= "2026-06-30"], "second_half": [e for e in rows if e["entry"] > "2026-06-30"]}
        b = block(rows, True); b["halves"] = {k: block(v, True) for k, v in h.items()}
        same = all(v.get("mean_pct") is not None and v["mean_pct"] > 0 for v in b["halves"].values())
        b["reading"] = "too few to read" if b["events"] < 60 else "worth a forward lane" if clear(b) and same else "not shown here"; b["narrow"] = narrow(b); out[code] = b
        d = diff(rows); d["halves"] = {k: diff(v) for k, v in h.items()}
        same = all(v.get("difference_pct") is not None and v["difference_pct"] > 0 for v in d["halves"].values())
        d["reading"] = "too few to read" if d["with_footprint"] < 30 or len(rows) < 60 else "worth a forward lane" if clear(d) and same else "not shown here"; out["N3" if code == "N1" else "N4"] = d
    def lift(rows_q):
        rr = []
        for j, q in rows_q:
            if q is None or q < lo or not uni(q)[j]: continue
            rr.append((q, float(foot(q)[j]), float(foot(q)[uni(q)].mean())))
        b = boot_lift(rr, rng)
        res = {"events": len(rr), "footprint_showed_per_100": round(100 * float(np.mean([x[1] for x in rr])), 1) if rr else None, "any_stock_per_100": round(100 * float(np.mean([x[2] for x in rr])), 1) if rr else None, "lift": None if b is None else b[0], "range90": None if b is None else b[1:]}
        res["reading"] = "too few to read" if len(rr) < 60 else "the footprint is a tell" if b[0] >= 1.5 and b[1] > 1.0 else "not shown here"; return res
    out["C1"] = lift([(j, tp) for j, t, tp, q in sorted(set(raw["INST_BUY"]))]); out["C2"] = lift([(j, q) for j, t, tp, q in sorted(set(raw["PROMOTER_BUY"]))])
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("R0", "R1", "R2", "N1", "N3", "N2", "N4", "C1", "C2")}, indent=1)); print(json.dumps(out["_meta"], indent=1)[:1500])


if __name__ == "__main__":
    main()

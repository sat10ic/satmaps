#!/usr/bin/env python3
"""Daily patterns study (19 Nov 2026): what did prices do after each of the seven patterns, 2011-2026? Gives each pattern its confidence grade.
Registration: design/DAILY_PATTERNS_PREREG_2026-11-19.md (md5-guarded). Definitions: web/tools/patterns_core.py.
Usage, from SatMaps/: BHAV=<joined store> python3 tools/research/daily_patterns.py --plan | --slice K | --collect"""
import argparse, hashlib, json, os, sys, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
import patterns_core as PC
REG = ROOT / "design" / "DAILY_PATTERNS_PREREG_2026-11-19.md"; REG_MD5 = "3adce50037cfac68b9ac72c787327a42"
OUT = ROOT / "design" / "data" / "daily_patterns.json"; MD = ROOT / "design" / "DAILY_PATTERNS_2026-11-19.md"
CACHE = Path(os.environ.get("EDGE_LONG_CACHE", "/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/edge_long")) / "daily_patterns"
EVENINGS, AFTER, N_SLICES, DRAWS = 309, 21, 12, 2000; SPAN = PC.LEAD + EVENINGS + AFTER + 4


def check_registration():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration changed (md5 {h} != {REG_MD5}); refusing to run")


def slices():
    import bhav_store as B
    ds = [d for d, _ in B.sessions()]; out = []
    for k in range(N_SLICES):
        hi = len(ds) - 1 - k * EVENINGS; lo = hi - SPAN + 1
        if lo < 0: break
        out.append({"k": k, "since": ds[lo], "until": ds[hi], "signals_from": ds[hi - AFTER - EVENINGS + 1], "signals_to": ds[hi - AFTER]})
    return out


def run_slice(k):
    check_registration(); W = next(w for w in slices() if w["k"] == k); os.environ["STALK_SINCE"] = W["since"]; os.environ["STALK_UNTIL"] = W["until"]
    import panel_ca, asym_core as A
    P = panel_ca.load_panel(); fund_from = "asym_core.fund_symbol_mask on this slice"
    try: fund = A.fund_symbol_mask(P)
    except IndexError:      # a session with no liquid stock inside the slice breaks the frozen screen (seen on slice 1): take the symbols edge hunt F's blocks flagged as funds
        names = set()
        for f in sorted((CACHE.parent / "f_blocks").glob("b*.npz")): z = np.load(f, allow_pickle=True); names |= {str(x) for x, m in zip(z["syms"], z["fund"]) if m}
        fund = np.array([str(x) in names for x in P.syms]); fund_from = f"edge hunt F's blocks ({len(names)} fund symbols): the frozen screen fails on this slice"
    dates = [str(d) for d in P.dates]; t0 = dates.index(W["signals_from"]); t1 = dates.index(W["signals_to"]); assert t0 >= PC.LEAD, (t0, PC.LEAD)
    rows = {c: [] for c in PC.PATTERNS}; last = {c: {} for c in PC.PATTERNS}; base = {}; has = {"DQ": 0, "NT": 0}
    for t in range(t0 - PC.GAP, t1 + 1):
        u = PC.universe(P, t, fund); f = PC.flags(P, t); fw = PC.forward(P, t) if t >= t0 else None
        if t >= t0 and fw is not None:
            m = u & fw["ok"]; base[dates[t]] = {"n": int(m.sum()), "r20": float(np.mean(fw["r20"][m])), "up10": float(np.mean(fw["up10"][m])), "dn10": float(np.mean(fw["dn10"][m]))}
            has["DQ"] += int(np.isfinite(P.DQ[t][u]).mean() > 0.8); has["NT"] += int(np.isfinite(P.NT[t][u]).mean() > 0.8)
        for c in PC.PATTERNS:
            fl, me = f[c]
            for j in np.nonzero(fl & u)[0]:
                j = int(j); prev = last[c].get(j, -999); last[c][j] = t
                if t - prev <= PC.GAP or t < t0 or fw is None or not fw["ok"][j]: continue
                rows[c].append({"date": dates[t], "sym": str(P.syms[j]), "m": round(float(me[j]), 2), "r5": round(float(fw["r5"][j]), 4), "r10": round(float(fw["r10"][j]), 4), "r20": round(float(fw["r20"][j]), 4), "up10": bool(fw["up10"][j]), "dn10": bool(fw["dn10"][j])})
    CACHE.mkdir(parents=True, exist_ok=True); n_ev = len(base)
    (CACHE / f"slice_{k}.json").write_text(json.dumps({"slice": W, "evenings": n_ev, "fund_mask": fund_from, "funds": int(fund.sum()), "data_evenings": has, "base": base, "rows": rows}))
    print("slice", k, W["signals_from"], W["signals_to"], n_ev, "evenings", {c: len(v) for c, v in rows.items()}, has, flush=True)


def stats(rows, base, rng):
    """rows of one pattern (each with its slice k); excess = r20 minus that evening's base"""
    if not rows: return {"signals": 0}
    ex = np.array([r["r20"] - base[r["date"]]["r20"] for r in rows]); r20 = np.array([r["r20"] for r in rows]); by = {}
    for i, r in enumerate(rows): by.setdefault(r["date"], []).append(i)
    days = list(by); idx = [np.array(by[d]) for d in days]; draws = []
    for _ in range(DRAWS):
        pick = rng.integers(0, len(days), len(days)); sel = np.concatenate([idx[p] for p in pick]); draws.append(float(ex[sel].mean()))
    lo, hi = np.percentile(draws, [5, 95]); ks = sorted({r["k"] for r in rows}); per = {}
    for k in ks:
        e = [x for x, r in zip(ex, rows) if r["k"] == k]
        if len(e) >= 30: per[str(k)] = {"signals": len(e), "mean_excess_pct": round(100 * float(np.mean(e)), 2)}
    pos = sum(v["mean_excess_pct"] > 0 for v in per.values())
    return {"signals": len(rows), "stocks": len({r["sym"] for r in rows}), "evenings_with_a_signal": len(days), "mean_r5_pct": round(100 * float(np.mean([r["r5"] for r in rows])), 2), "mean_r10_pct": round(100 * float(np.mean([r["r10"] for r in rows])), 2),
            "mean_r20_pct": round(100 * float(r20.mean()), 2), "median_r20_pct": round(100 * float(np.median(r20)), 2), "base_r20_pct": round(100 * float(np.mean([base[r["date"]]["r20"] for r in rows])), 2),
            "mean_excess_pct": round(100 * float(ex.mean()), 2), "excess_range90_pct": [round(100 * float(lo), 2), round(100 * float(hi), 2)],
            "up10_per_100": round(100 * float(np.mean([r["up10"] for r in rows])), 1), "base_up10_per_100": round(100 * float(np.mean([base[r["date"]]["up10"] for r in rows])), 1),
            "dn10_per_100": round(100 * float(np.mean([r["dn10"] for r in rows])), 1), "base_dn10_per_100": round(100 * float(np.mean([base[r["date"]]["dn10"] for r in rows])), 1),
            "rose_per_100": round(100 * float((r20 > 0).mean()), 1), "by_slice": per, "slices_counted": len(per), "slices_above_zero": int(pos)}


def grade(s):
    n = s.get("signals", 0)
    if n < 150: return "too few"
    lo, hi = s["excess_range90_pct"]; c = s["slices_counted"]; share = s["slices_above_zero"] / c if c else 0.0
    if n >= 300 and lo > 0 and c >= 4 and share >= 0.75 and s["up10_per_100"] > s["base_up10_per_100"]: return "high"
    if hi < 0: return "fades"
    if s["mean_excess_pct"] > 0 and c >= 1 and share >= 0.6: return "medium"
    return "low"


def collect():
    check_registration(); files = sorted(CACHE.glob("slice_*.json"), key=lambda p: int(p.stem.split("_")[1])); S = [json.loads(f.read_text()) for f in files]; rng = np.random.default_rng(20261119)
    base = {}; [base.update(s["base"]) for s in S]; doc = {"_meta": {"built_by": "tools/research/daily_patterns.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "core_md5": hashlib.md5((ROOT / "web" / "tools" / "patterns_core.py").read_bytes()).hexdigest(),
           "slices": [dict(s["slice"], evenings=s["evenings"], fund_mask=s.get("fund_mask"), delivery_evenings=s["data_evenings"]["DQ"], trade_count_evenings=s["data_evenings"]["NT"]) for s in S], "graded_on": "slices 1 and older", "measure": "close to close from the next open, no cost, no exit price",
           "base": "every stock looked at that evening"}, "patterns": {}}
    for c, name in PC.PATTERNS.items():
        pool = lambda sel: [dict(r, k=s["slice"]["k"]) for s in S if sel(s["slice"]["k"]) for r in s["rows"][c]]
        old = stats(pool(lambda k: k >= 1), base, rng); rec = stats(pool(lambda k: k == 0), base, rng); old["grade"] = grade(old)
        doc["patterns"][c] = {"name": name, "plain": PC.PLAIN[c], "needs": PC.NEEDS.get(c), "graded": old, "recent_slice": rec}
    OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8"); doc = json.loads(OUT.read_text()); p_ = lambda x: f"{x:+.2f}%"
    L = ["# Daily patterns: what prices did after each, 2011-2026 (19 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-daily-patterns-20261119-139", "",
         "Rules committed before any run (`design/DAILY_PATTERNS_PREREG_2026-11-19.md`); main session alone, no independent auditor. Generated from `design/data/daily_patterns.json`. "
         "Close to close from the next open, no cost, no exit price: this says what prices tended to do, not that a trade made money. \"Excess\" = the stock's 20-session return minus the average of every stock looked at that evening.", "",
         "## Grades (slices 1 and older)", "", "| Pattern | Grade | Signals | 20 sessions on | Every stock, same evenings | Excess (90% range) | Rose 10%+ in 100 (base) | Fell 10%+ in 100 (base) | Slices above zero |", "|---|---|---|---|---|---|---|---|---|"]
    for c, v in doc["patterns"].items():
        g = v["graded"]
        if not g.get("signals"): L.append(f"| {c} {v['name']} | too few | 0 | | | | | | |"); continue
        L.append(f"| {c} {v['name']} | **{g['grade']}** | {g['signals']:,} | {p_(g['mean_r20_pct'])} | {p_(g['base_r20_pct'])} | {p_(g['mean_excess_pct'])} ({p_(g['excess_range90_pct'][0])} to {p_(g['excess_range90_pct'][1])}) | {g['up10_per_100']} ({g['base_up10_per_100']}) | {g['dn10_per_100']} ({g['base_dn10_per_100']}) | {g['slices_above_zero']} of {g['slices_counted']} |")
    L += ["", "## The most recent slice, shown apart", "", "| Pattern | Signals | 20 sessions on | Excess (90% range) | Rose 10%+ in 100 (base) |", "|---|---|---|---|---|"]
    for c, v in doc["patterns"].items():
        r = v["recent_slice"]
        if r.get("signals"): L.append(f"| {c} {v['name']} | {r['signals']:,} | {p_(r['mean_r20_pct'])} | {p_(r['mean_excess_pct'])} ({p_(r['excess_range90_pct'][0])} to {p_(r['excess_range90_pct'][1])}) | {r['up10_per_100']} ({r['base_up10_per_100']}) |")
    L += ["", "## What each pattern is", ""] + [f"- **{c} {v['name']}**: {v['plain']}." + (" Needs delivery or trade-count data (late 2019 on)." if v["needs"] else "") for c, v in doc["patterns"].items()]
    L += ["", "## Slices", "", "| Slice | Signals from | to | Evenings | With delivery data | With trade counts |", "|---|---|---|---|---|---|"] + [f"| {s['k']} | {s['signals_from']} | {s['signals_to']} | {s['evenings']} | {s['delivery_evenings']} | {s['trade_count_evenings']} |" for s in doc["_meta"]["slices"]] + [""]
    MD.write_text("\n".join(L), encoding="utf-8")
    for c, v in doc["patterns"].items(): g = v["graded"]; print(c, v["name"], "|", g.get("grade"), g.get("signals"), g.get("mean_excess_pct"), g.get("excess_range90_pct"), "up10", g.get("up10_per_100"), g.get("base_up10_per_100"), "slices", g.get("slices_above_zero"), "of", g.get("slices_counted"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--plan", action="store_true"); ap.add_argument("--slice", type=int); ap.add_argument("--collect", action="store_true"); a = ap.parse_args()
    if a.plan: [print(w) for w in slices()]
    elif a.slice is not None: run_slice(a.slice)
    elif a.collect: collect()

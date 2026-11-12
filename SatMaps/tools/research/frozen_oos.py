#!/usr/bin/env python3
"""Frozen-rule test (12 Nov 2026). Runs ONLY the three candidates in the paper ledger, exactly as frozen in
web/tools/engine_rules.py, with the 0.40% round-trip cost deducted, on whatever history the store holds.
The rules were chosen from Jun 2025 - Oct 2026 tables, so the clean test is history BEFORE that:
  LOCAL MACHINE:  STALK_UNTIL=2025-05-31 python tools/research/frozen_oos.py          (add STALK_SINCE=YYYY-MM-DD to run in blocks)
A stock's theme is tonight's map (setups.json), so ENGINE_B's "theme ahead of the market" test is approximate on old years.
No rule, band or exit may be changed after seeing this output; a changed rule is a new candidate with a new ledger.
REQ_AFTER=40 reproduces the replay's trade set (asymmetry_engines.py needed 40 sessions after every signal).
"""
import json, os, random, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / "web" / "tools"))
from stalk_core import load_panel, score_day, DATA
import engine_rules as ER
REQ = int(os.environ.get("REQ_AFTER", "10"))

def boot(xs, n=2000, block=5, seed=6):
    xs = np.array([x for x in xs if np.isfinite(x)])
    if xs.size < 12: return None
    rnd = random.Random(seed); nb = int(np.ceil(xs.size / block)); ms = []
    for _ in range(n):
        idx = []
        for _ in range(nb): s = rnd.randrange(0, max(1, xs.size - block + 1)); idx.extend(range(s, min(xs.size, s + block)))
        ms.append(xs[idx[:xs.size]].mean())
    lo, hi = np.percentile(ms, [5, 95]); return {"mean": round(float(xs.mean()), 3), "lo": round(float(lo), 3), "hi": round(float(hi), 3), "days": int(xs.size)}

def main():
    P = load_panel(); T = P.T; ctx = ER.prep(P); lock = ER.Lockout(); tr = {k: [] for k in ER.FROZEN}; prevS = None
    for t in range(126, T - REQ - 2):
        S = score_day(P, t)
        if S is None or prevS is None: prevS = S; continue
        sg = ER.day_signals(P, t, S, prevS, ctx)
        for eng, spec in ER.FROZEN.items():
            for j, stop, adr in sg[eng]:
                if not lock.take(eng, t, j) or not np.isfinite(P.RET[t + 1:t + REQ + 2, j]).all(): continue
                en = ER.entry_for(P, spec["entry"], t, j)
                if en is None or en[0] == "none" or not np.isfinite(en[1]): continue
                e, px, ce = en; r, x, why = ER.stop10(P, j, e, px, stop, ce); liq = S["liq"] & (np.isfinite(P.AC[t + REQ + 1]) if REQ == 40 else True)
                b = ER.bench(P, liq, e, x, ce); tr[eng].append({"t": t, "year": str(P.dates[t])[:4], "state": S["state"], "r": 100 * r, "x": 100 * (r - b), "why": why})
        prevS = S
    out = {"_meta": {"built_by": "tools/research/frozen_oos.py", "first": str(P.dates[126]), "last_signal": str(P.dates[T - REQ - 3]), "cost_pct": ER.COST_PCT, "req_after": REQ, "exit": "initial stop, else the close of the 10th session"}, "results": []}
    for eng, q in tr.items():
        if not q: out["results"].append({"engine": eng, "trades": 0}); continue
        by = {}
        for z in q: by.setdefault(z["t"], []).append(z["x"])
        r = np.array([z["r"] for z in q]); x = np.array([z["x"] for z in q]); days = sorted(by)
        cut = lambda key: {k: {"trades": sum(z[key] == k for z in q), "vs_avg_net_pct": round(float(np.mean([z["x"] for z in q if z[key] == k])) - ER.COST_PCT, 2)} for k in sorted({z[key] for z in q})}
        row = {"engine": eng, "label": ER.FROZEN[eng]["label"], "trades": len(q), "days": len(days), "raw_mean_pct": round(float(r.mean()), 2), "net_mean_pct": round(float(r.mean()) - ER.COST_PCT, 2), "vs_avg_before_cost": boot([float(np.mean(by[t])) for t in days]),
               "vs_avg_net_pct": round(float(x.mean()) - ER.COST_PCT, 2), "win_pct": round(100 * float((r > 0).mean()), 1), "lost_10pct_or_more_pct": round(100 * float((r <= -10).mean()), 1), "stopped_pct": round(100 * float(np.mean([z["why"] != "10 sessions" for z in q])), 1), "by_year": cut("year"), "by_market": cut("state")}
        out["results"].append(row)
    sfx = os.environ.get("OUT_SUFFIX", ""); (DATA / f"frozen_oos{sfx}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(out["_meta"]["first"], "->", out["_meta"]["last_signal"], "| cost", ER.COST_PCT, "% | need", REQ, "sessions after")
    for r in out["results"]:
        if not r["trades"]: print(f"{r['engine']:9} no trades"); continue
        b = r["vs_avg_before_cost"]; bs = "too few days" if not b else f"{b['mean']:+.2f}% [{b['lo']:+.2f},{b['hi']:+.2f}]"
        print(f"{r['engine']:9} n {r['trades']:5} raw {r['raw_mean_pct']:+.2f}% net {r['net_mean_pct']:+.2f}% | vs avg stock before cost {bs}, after cost {r['vs_avg_net_pct']:+.2f}% | win {r['win_pct']}% lost10+ {r['lost_10pct_or_more_pct']}% stopped {r['stopped_pct']}% | {r['by_year']} | {r['by_market']}")

if __name__ == "__main__":
    main()

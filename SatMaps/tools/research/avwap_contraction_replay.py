#!/usr/bin/env python3
"""Replay of the "contraction above AVWAP" setup (owner, 12 Nov 2026, from a trader's post: strong prior uptrend; at least 3 to 4
weeks of healthy base; price stays contracted above the anchored VWAP; range expansion = the buy trigger. "No prior trend: skip.
Price under AVWAP: skip. Tight coil, no expansion: still no trade.").

My earlier studies tested tightness alone and a big up-day alone. This tests the CONJUNCTION, and each rule's contribution.
Trigger day t (the only day anything is bought): up 4%+, closing above the high of the prior 5 sessions, in the top 40% of the day's
range, on volume at least 1.5x its 50-session median, liquid. For each trigger, four rule flags from data up to t-1:
  TREND   the high of the last 60 sessions (the anchor) was reached after a rise of 30%+ from the low of the 30 sessions before it
  BASE    that high is 12 to 45 sessions old and the pullback since has not exceeded 25%
  AVWAP   every close of the last 5 sessions is at or above the volume-weighted average price anchored at that high
          (the daily file's own average price x volume, summed from the anchor)
  COIL    the last 5 sessions span no more than 2 normal days (high to low)
SETUP = all four. Outcomes from the trigger close and from the next open: 10-session move over the average liquid stock, best close
within 5 sessions 10%+ / 15%+, a close 10% lower within 5 sessions; exits: none, stop under the coil's low, stop at the AVWAP.
Compared with: triggers that miss a rule (which rule matters), and all triggers. Prices are chained across splits and bonuses.
Before costs. Usage: BHAV=<folder> python tools/research/avwap_contraction_replay.py
"""
import json, random, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
from stalk_core import load_panel, score_day, DATA
H = 10

def boot(xs, n=2000, block=5, seed=4):
    xs = np.array([x for x in xs if np.isfinite(x)])
    if xs.size < 12: return None
    rnd = random.Random(seed); nb = int(np.ceil(xs.size / block)); ms = []
    for _ in range(n):
        idx = []
        for _ in range(nb): s = rnd.randrange(0, max(1, xs.size - block + 1)); idx.extend(range(s, min(xs.size, s + block)))
        ms.append(xs[idx[:xs.size]].mean())
    lo, hi = np.percentile(ms, [5, 95]); return {"mean": round(float(xs.mean()), 5), "lo": round(float(lo), 5), "hi": round(float(hi), 5), "days": int(xs.size)}

def main():
    P = load_panel(); T, N = P.T, P.N; AC, AH, AL, AO, C, V, RET, cir, rng, AV = P.AC, P.AH, P.AL, P.AO, P.C, P.V, P.RET, P.cir, P.rng, P.AV
    AVa = AV * (AC / C)                                                  # the day's average price on the chained scale
    ev = []                                                              # one dict per trigger
    for t in range(95, T):
        S = score_day(P, t)
        if S is None: continue
        with np.errstate(all="ignore"):
            vx = V[t] / np.nanmedian(V[t - 50:t], axis=0); hi5 = np.nanmax(AH[t - 5:t], axis=0)
            trig = S["liq"] & (RET[t] >= 0.04) & (AC[t] > hi5) & (cir[t] >= 0.6) & (vx >= 1.5)
        js = np.where(trig)[0]
        if js.size == 0: continue
        has_out = t + H < T
        if has_out:
            liq = S["liq"] & np.isfinite(AO[t + 1]) & np.isfinite(AC[t + H]); mo = np.nanmean((AC[t + H] / AO[t + 1] - 1)[liq]); mc = np.nanmean((AC[t + H] / AC[t] - 1)[liq])
        for j in js:
            w = AH[t - 60:t, j]
            if not np.isfinite(w).any(): continue
            k = int(np.nanargmax(w)); idx = t - 60 + k; L = t - idx; hh = AH[idx, j]; adr = float(S["adr"][j])
            lowp = np.nanmin(AL[max(0, idx - 30):idx + 1, j]); run = hh / lowp - 1 if lowp > 0 else np.nan
            depth = (hh - np.nanmin(AL[idx + 1:t, j])) / hh if L > 1 else 0.0
            vv = V[idx:t, j]; pv = AVa[idx:t, j] * vv; avwap = np.nansum(pv) / np.nansum(vv[np.isfinite(pv)]) if np.isfinite(pv).any() else np.nan
            c5 = AC[t - 5:t, j]; span5 = (np.nanmax(AH[t - 5:t, j]) / np.nanmin(AL[t - 5:t, j]) - 1) * 100 / adr
            e = {"t": t, "d": P.dates[t], "s": P.syms[j], "state": S["state"], "TREND": bool(run >= 0.30), "BASE": bool(12 <= L <= 45 and depth <= 0.25), "AVWAP": bool(np.isfinite(avwap) and np.all(c5 >= avwap)), "COIL": bool(span5 <= 2.0),
                 "run_pct": round(float(run) * 100, 1), "base_sessions": L, "depth_pct": round(float(depth) * 100, 1), "span5": round(float(span5), 2), "day_pct": round(float(RET[t, j]) * 100, 1), "vol_x": round(float(vx[j]), 1), "above_avwap_pct": round(float(AC[t - 1, j] / avwap - 1) * 100, 1) if np.isfinite(avwap) else None}
            e["SETUP"] = e["TREND"] and e["BASE"] and e["AVWAP"] and e["COIL"]
            if has_out and np.isfinite(AO[t + 1, j]) and np.isfinite(RET[t + 1:t + H + 1, j]).all():
                en = AO[t + 1, j]; b5 = np.nanmax(AC[t + 1:t + 6, j]) / en - 1; w5 = np.nanmin(AC[t + 1:t + 6, j]) / en - 1
                def sim(stop):
                    for u in range(t + 1, t + H + 1):
                        if AO[u, j] <= stop: return AO[u, j] / en - 1
                        if AL[u, j] <= stop: return stop / en - 1
                    return AC[t + H, j] / en - 1
                e.update(out=True, x10o=float(AC[t + H, j] / en - 1 - mo), x10c=float(AC[t + H, j] / AC[t, j] - 1 - mc), r10o=float(AC[t + H, j] / en - 1), hit10=bool(b5 >= 0.10), hit15=bool(b5 >= 0.15), crash=bool(w5 <= -0.10), best10=float(np.nanmax(AC[t + 1:t + H + 1, j]) / en - 1),
                         s_coil=float(sim(np.nanmin(AL[t - 5:t, j]))), s_avwap=float(sim(avwap)) if np.isfinite(avwap) else None, gap=float(en / AC[t, j] - 1), bench=float(mo))
            else: e["out"] = False
            ev.append(e)
    done = [e for e in ev if e["out"]]
    def grp(sel, name):
        g = [e for e in done if sel(e)]
        if not g: return {"name": name, "n": 0}
        by = {}
        for e in g: by.setdefault(e["t"], []).append(e)
        dm = lambda k: [float(np.mean([e[k] for e in v if e.get(k) is not None])) for _, v in sorted(by.items())]
        x = np.array([e["x10o"] for e in g]); r = np.array([e["r10o"] for e in g])
        return {"name": name, "n": len(g), "distinct_stocks": len({e["s"] for e in g}), "days_with_one": len(by), "hit10_pct": round(100 * float(np.mean([e["hit10"] for e in g])), 1), "hit15_pct": round(100 * float(np.mean([e["hit15"] for e in g])), 1), "crash_pct": round(100 * float(np.mean([e["crash"] for e in g])), 1),
                "x10_next_open": boot(dm("x10o")), "x10_from_close": boot(dm("x10c")), "raw10_next_open": boot(dm("r10o")), "median_x10_pct": round(100 * float(np.median(x)), 2), "beat_average_pct": round(100 * float((x > 0).mean()), 1), "win_pct": round(100 * float((r > 0).mean()), 1),
                "avg_win_pct": round(100 * float(r[r > 0].mean()), 2) if (r > 0).any() else None, "avg_loss_pct": round(100 * float(r[r <= 0].mean()), 2) if (r <= 0).any() else None, "best10_median_pct": round(100 * float(np.median([e["best10"] for e in g])), 1),
                "stop_coil_low": boot(dm("s_coil")), "stop_avwap": boot(dm("s_avwap")), "gap_next_open_pct": round(100 * float(np.mean([e["gap"] for e in g])), 2), "bench_raw10_pct": round(100 * float(np.mean([e["bench"] for e in g])), 2)}
    R = ["TREND", "BASE", "AVWAP", "COIL"]
    out = {"_meta": {"built_by": "tools/research/avwap_contraction_replay.py", "first": P.dates[95], "last_with_outcome": P.dates[T - H - 1], "last": P.dates[-1], "triggers": len(ev), "triggers_with_outcome": len(done),
                     "trigger": "up 4%+, close above the prior 5 sessions' high, top 40% of the day's range, volume 1.5x+ its 50-session median, liquid",
                     "rules": {"TREND": "anchor high reached after a 30%+ rise from the low of the 30 sessions before", "BASE": "anchor high 12-45 sessions old, pullback since 25% or less", "AVWAP": "last 5 closes all at or above the VWAP anchored at that high", "COIL": "last 5 sessions span 2 normal days or less"}},
           "groups": [grp(lambda e: e["SETUP"], "SETUP: all four rules"), grp(lambda e: not e["SETUP"], "triggers missing at least one rule"), grp(lambda e: True, "all triggers"),
                      *[grp(lambda e, r=r: all(e[q] for q in R if q != r) and not e[r], f"all rules except {r}") for r in R], *[grp(lambda e, r=r: e[r], f"{r} true (any others)") for r in R], *[grp(lambda e, r=r: not e[r], f"{r} false") for r in R],
                      *[grp(lambda e, s=s: e["SETUP"] and e["state"] == s, f"SETUP in {s} markets") for s in ("rising", "choppy", "falling")],
                      grp(lambda e: e["SETUP"] and e["span5"] <= 1.2, "SETUP with a very tight coil (5 sessions within 1.2 normal days)"), grp(lambda e: e["TREND"] and e["BASE"] and e["AVWAP"], "TREND + BASE + AVWAP (coil not required)")],
           "recent_setups": [{k: e[k] for k in ("d", "s", "run_pct", "base_sessions", "depth_pct", "span5", "day_pct", "vol_x", "above_avwap_pct")} for e in ev if e["SETUP"]][-25:],
           "examples_checked": {s: [{k: e[k] for k in ("d", "TREND", "BASE", "AVWAP", "COIL", "SETUP", "run_pct", "base_sessions", "depth_pct", "span5", "day_pct", "vol_x", "above_avwap_pct")} for e in ev if e["s"] == s][-3:] for s in ("CUPID", "AARTIPHARM")}}
    (DATA / "avwap_contraction_replay.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pf = lambda x: "n/a (too few days)" if not x else f"{100*x['mean']:+.2f}% [{100*x['lo']:+.2f},{100*x['hi']:+.2f}]"
    print(out["_meta"]["first"], "->", out["_meta"]["last_with_outcome"], "triggers", len(ev), "with outcome", len(done))
    for g in out["groups"]:
        if g["n"] == 0: print(f"{g['name']:62} n 0"); continue
        print(f"{g['name']:62} n {g['n']:5} ({g['distinct_stocks']} stocks, {g['days_with_one']} days) hit10 {g['hit10_pct']}% hit15 {g['hit15_pct']}% crash {g['crash_pct']}% | x10 open {pf(g['x10_next_open'])} close {pf(g['x10_from_close'])} | median {g['median_x10_pct']}% beat {g['beat_average_pct']}% | stop coil {pf(g['stop_coil_low'])} avwap {pf(g['stop_avwap'])} raw {pf(g['raw10_next_open'])} (avg stock {g['bench_raw10_pct']}%)")
    print("EXAMPLES", json.dumps(out["examples_checked"])[:1400]); print("RECENT", [(e["d"], e["s"]) for e in out["recent_setups"]][-14:])

if __name__ == "__main__":
    main()

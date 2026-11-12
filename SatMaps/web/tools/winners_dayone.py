#!/usr/bin/env python3
"""Day-one study (12 Nov 2026, owner: "Run the day-one study"). The earlier studies found that 83% of the +15% winners still had 10%+
to go after their first day. So: stop predicting, react. What happens when you act the evening a stock IGNITES?

IGNITION on session t (known at that close): up 5% or more, volume at least twice its 50-session median, close in the top 30% of the
day's range, liquid. Entry = the NEXT session's open (the only fill an evening reader has). Outcomes from that open:
  hit10 / hit15 = best close in the next 5 sessions 10% / 15% above the entry     crash = a close 10% below the entry within 5 sessions
  x10 = 10-session move over the median liquid stock                               locked = the next session never traded off one price
Polymorphic: every ignition is typed by where the stock stood the evening BEFORE (same six types as winners_polymorphic.py) and by
market state, and read against the ignition's own traits (size, gap share, volume, delivery behind it, group ignition, freshness,
whether it broke the 20-session high). Out of sample: traits fitted on the first 60% of sessions, top 4 ignitions a day scored on the
last 40%, with three exits (no stop; stop at the ignition day's low; stop at its midpoint). Before costs.
"""
import json, os, random
PEN = float(os.environ.get('CRASH_PEN', '0.5'))     # weight of the crash rate in a trait's score; 1.0 = pure hit-to-crash ratio (critique, 12 Nov)
OUT_SUFFIX = os.environ.get('OUT_SUFFIX', '')
import numpy as np
from stalk_core import load_panel, score_day, DATA

H5, H10, K = 5, 10, 4
TYPES = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]; STATES = ["rising", "choppy", "falling"]
BINS = {"day_pct": [5, 7, 10, 15, 26], "gap_share": [-9, 0.1, 0.4, 0.7, 9], "vol_x": [2, 3, 5, 10, 9999], "close_in_range": [0.7, 0.85, 0.95, 1.01], "deliv_z": [-99, 0, 1, 2, 3, 99], "deliv_share_lift": [-99, -10, -3, 3, 10, 99],
        "theme_hot": [0, 1, 2, 4, 99], "fresh10": [0, 1, 2, 11], "broke_hi20": [0, 1, 2], "from_hi120_pct": [-99, -40, -25, -10, -3, 0.01], "adr_pct": [0, 3, 4, 5, 6.5, 99], "turnover_cr": [5, 10, 25, 100, 1e9],
        "rs63_before": [0, 30, 50, 70, 90, 101], "ret20_before_pct": [-99, -10, 0, 10, 20, 999], "day_adr": [0, 1.5, 2.5, 4, 99]}

def boot(xs, n=1500, block=10, seed=9):
    xs = np.array([x for x in xs if np.isfinite(x)])
    if xs.size < 2 * block: return None
    rnd = random.Random(seed); nb = int(np.ceil(xs.size / block)); ms = []
    for _ in range(n):
        idx = []
        for _ in range(nb): s = rnd.randrange(0, xs.size - block + 1); idx.extend(range(s, s + block))
        ms.append(xs[idx[:xs.size]].mean())
    lo, hi = np.percentile(ms, [5, 95]); return {"mean": round(float(xs.mean()), 5), "lo": round(float(lo), 5), "hi": round(float(hi), 5), "days": int(xs.size)}

def main():
    P = load_panel(); T, N = P.T, P.N; AC, AH, AL, AO, C, V, RET, cir, rng, TO, DQ = P.AC, P.AH, P.AL, P.AO, P.C, P.V, P.RET, P.cir, P.rng, P.TO, P.DQ
    first = np.array([np.argmax(np.isfinite(C[:, j])) if np.isfinite(C[:, j]).any() else T for j in range(N)])
    lDQ = np.log(np.where(DQ > 0, DQ, np.nan)); DPs = DQ / V * 100
    rows, prevS, winners_total, winners_ign = [], None, 0, 0
    for t in range(126, T - H10 - 1):
        S = score_day(P, t)
        if S is None or prevS is None: prevS = S; continue
        B = prevS; adr = S["adr"]
        with np.errstate(all="ignore"):
            vx = V[t] / np.nanmedian(V[t - 50:t], axis=0)
            ign = S["liq"] & (RET[t] >= 0.05) & (vx >= 2) & (cir[t] >= 0.7) & np.isfinite(AO[t + 1]) & np.isfinite(AC[t + 1 + H10 - 1]) & np.isfinite(RET[t + 1:t + H10 + 1]).all(axis=0)
            dz = (lDQ[t] - np.nanmean(lDQ[t - 20:t], axis=0)) / np.nanstd(lDQ[t - 20:t], axis=0); dsl = DPs[t] - np.nanmean(DPs[t - 20:t], axis=0)
        # how many of the +15% winners (judged at the close of t-1, as in winners_study) ignited on t: is day one visible at all
        fm = np.nanmax(AC[t:t + H5], axis=0) / AC[t - 1] - 1; w = B["liq"] & (fm >= 0.15); winners_total += int(w.sum()); winners_ign += int((w & (RET[t] >= 0.05) & (vx >= 2) & (cir[t] >= 0.7)).sum())
        j = np.where(ign)[0]
        if j.size == 0: prevS = S; continue
        thh = np.zeros(N)
        for g in np.unique(P.th[j]):
            if g == P.q_id: continue
            m = S["liq"] & (P.th == g); thh[m] = (RET[t][m] >= 0.05).sum() - 1
        fhb = (AC[t - 1] / np.nanmax(AH[t - 120:t], axis=0) - 1) * 100; r20b = (AC[t - 1] / AC[t - 21] - 1) * 100
        young = (t - 1 - first) <= 120
        ty = np.where(young, 0, np.where((fhb <= -30) & (B["rs"] < 50), 1, np.where((r20b >= 20) | ((B["rs"] >= 90) & (B["below"] <= 0)), 2, np.where((B["rs"] >= 70) & (B["below"] > 0) & (B["below"] <= 3), 3, np.where((B["rs"] >= 70) & (B["below"] > 3), 4, 5)))))
        e = AO[t + 1]; best5 = np.nanmax(AC[t + 1:t + H5 + 1], axis=0) / e - 1; worst5 = np.nanmin(AC[t + 1:t + H5 + 1], axis=0) / e - 1
        liq_all = S["liq"] & np.isfinite(AO[t + 1]) & np.isfinite(AC[t + H10]); m10 = np.nanmean((AC[t + H10] / AO[t + 1] - 1)[liq_all])   # benchmark = the average liquid stock
        def sim(stop):
            out = AC[t + H10] / e - 1
            if stop is None: return out
            res = out.copy()
            for jj in j:
                st = stop[jj]
                for u in range(t + 1, t + H10 + 1):
                    if AO[u, jj] <= st: res[jj] = AO[u, jj] / e[jj] - 1; break
                    if AL[u, jj] <= st: res[jj] = st / e[jj] - 1; break
            return res
        f = {"day_pct": RET[t] * 100, "gap_share": (AO[t] / AC[t - 1] - 1) / RET[t], "vol_x": vx, "close_in_range": cir[t], "deliv_z": dz, "deliv_share_lift": dsl, "theme_hot": thh, "fresh10": (RET[t - 10:t] >= 0.05).sum(axis=0).astype(float),
             "broke_hi20": (AC[t] >= np.nanmax(AH[t - 20:t], axis=0)).astype(float), "from_hi120_pct": (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100, "adr_pct": adr, "turnover_cr": np.nanmedian(TO[t - 19:t + 1], axis=0) / 100,
             "rs63_before": B["rs"], "ret20_before_pct": r20b, "day_adr": RET[t] * 100 / B["adr"]}
        d = {k: v[j] for k, v in f.items()}
        d.update(t=t, state=S["state"], ty=ty[j], n=j.size, hit10=(best5[j] >= 0.10), hit15=(best5[j] >= 0.15), crash=(worst5[j] <= -0.10), x10=(AC[t + H10, j] / e[j] - 1) - m10, r10=(AC[t + H10, j] / e[j] - 1), best5=best5[j], gap_next=(e[j] / AC[t, j] - 1),
                 locked=(AH[t + 1, j] == AL[t + 1, j]), s_low=sim(AL[t])[j], s_mid=sim((AH[t] + AL[t]) / 2)[j], liq_n=int(liq_all.sum()),
                 base_hit10=float((np.nanmax(AC[t + 1:t + H5 + 1], axis=0)[liq_all] / e[liq_all] - 1 >= 0.10).mean()), base_hit15=float((np.nanmax(AC[t + 1:t + H5 + 1], axis=0)[liq_all] / e[liq_all] - 1 >= 0.15).mean()), base_crash=float((np.nanmin(AC[t + 1:t + H5 + 1], axis=0)[liq_all] / e[liq_all] - 1 <= -0.10).mean()))
        rows.append(d); prevS = S
    days_all = T - H10 - 1 - 126; cat = lambda k, rs=rows: np.concatenate([np.atleast_1d(r[k]) if not np.isscalar(r[k]) else np.full(r["n"], r[k]) for r in rs])
    h10, h15, cr, x10, r10, ty = cat("hit10"), cat("hit15"), cat("crash"), cat("x10"), cat("r10"), cat("ty"); st = np.concatenate([np.full(r["n"], STATES.index(r["state"])) for r in rows]); lk = cat("locked")
    out = {"_meta": {"built_by": "web/tools/winners_dayone.py", "first": P.dates[rows[0]["t"]], "last": P.dates[rows[-1]["t"]], "sessions": days_all, "sessions_with_an_ignition": len(rows), "ignitions": int(h10.size), "ignitions_a_day": round(h10.size / days_all, 1),
                     "ignition": "up 5%+ on at least twice its 50-session median volume, close in the top 30% of the day's range, liquid", "entry": "next session's open", "note": "before costs; types are judged the evening before the ignition"}}
    out["winners_seen_on_day_one"] = {"winners": winners_total, "ignited_on_their_first_day": winners_ign, "share_pct": round(100 * winners_ign / max(1, winners_total), 1)}
    bh10, bh15, bcr = np.mean([r["base_hit10"] for r in rows]), np.mean([r["base_hit15"] for r in rows]), np.mean([r["base_crash"] for r in rows])
    out["all_ignitions"] = {"hit10_pct": round(100 * float(h10.mean()), 2), "hit15_pct": round(100 * float(h15.mean()), 2), "crash_pct": round(100 * float(cr.mean()), 2), "any_stock_hit10_pct": round(100 * float(bh10), 2), "any_stock_hit15_pct": round(100 * float(bh15), 2), "any_stock_crash_pct": round(100 * float(bcr), 2),
                            "x10": boot([float(np.mean(r["x10"])) for r in rows]), "raw10": boot([float(np.mean(r["r10"])) for r in rows]), "median_x10_pct": round(100 * float(np.median(x10)), 2), "beat_median_stock_pct": round(100 * float((x10 > 0).mean()), 1),
                            "next_open_gap_pct": round(100 * float(np.mean(cat("gap_next"))), 2), "locked_next_day_pct": round(100 * float(lk.mean()), 2),
                            "exit_no_stop": boot([float(np.mean(r["r10"])) for r in rows]), "exit_stop_day_low": boot([float(np.mean(r["s_low"])) for r in rows]), "exit_stop_day_mid": boot([float(np.mean(r["s_mid"])) for r in rows]),
                            "win_pct_no_stop": round(100 * float((r10 > 0).mean()), 1), "avg_win_pct": round(100 * float(r10[r10 > 0].mean()), 2), "avg_loss_pct": round(100 * float(r10[r10 <= 0].mean()), 2), "top_tenth_share_of_gains_pct": round(100 * float(np.sort(r10)[-max(1, r10.size // 10):].sum() / r10[r10 > 0].sum()), 1)}
    out["by_state"] = {sn: (lambda m, rs: {"ignitions": int(m.sum()), "a_day": round(m.sum() / max(1, sum(1 for r in rows if r["state"] == sn)), 1), "hit10_pct": round(100 * float(h10[m].mean()), 2), "hit15_pct": round(100 * float(h15[m].mean()), 2), "crash_pct": round(100 * float(cr[m].mean()), 2), "x10": boot([float(np.mean(r["x10"])) for r in rs]),
                                           "exit_no_stop": boot([float(np.mean(r["r10"])) for r in rs]), "exit_stop_day_low": boot([float(np.mean(r["s_low"])) for r in rs])})(st == b, [r for r in rows if r["state"] == sn]) for b, sn in enumerate(STATES)}
    cells = {}
    for a, tn in enumerate(TYPES):
        for b, sn in enumerate(STATES):
            m = (ty == a) & (st == b)
            if m.sum() < 150: continue
            per = [float(np.mean(r["x10"][r["ty"] == a])) for r in rows if r["state"] == sn and (r["ty"] == a).any()]
            cells[f"{tn}|{sn}"] = {"ignitions": int(m.sum()), "hit10_pct": round(100 * float(h10[m].mean()), 1), "hit15_pct": round(100 * float(h15[m].mean()), 1), "crash_pct": round(100 * float(cr[m].mean()), 1), "x10": boot(per), "mean_x10_pct": round(100 * float(x10[m].mean()), 2)}
    out["cells"] = cells
    out["types"] = {tn: {"ignitions": int((ty == a).sum()), "share_pct": round(100 * float((ty == a).mean()), 1), "hit10_pct": round(100 * float(h10[ty == a].mean()), 1), "hit15_pct": round(100 * float(h15[ty == a].mean()), 1), "crash_pct": round(100 * float(cr[ty == a].mean()), 1), "mean_x10_pct": round(100 * float(x10[ty == a].mean()), 2)} for a, tn in enumerate(TYPES) if (ty == a).sum() >= 100}
    traits = {}
    for k, e in BINS.items():
        x = cat(k); bb = np.digitize(x, e[1:-1]); tab = []
        for i in range(len(e) - 1):
            m = (bb == i) & np.isfinite(x)
            if m.sum() >= 150: tab.append({"from": e[i], "to": e[i + 1], "n": int(m.sum()), "hit10_pct": round(100 * float(h10[m].mean()), 1), "hit15_pct": round(100 * float(h15[m].mean()), 1), "crash_pct": round(100 * float(cr[m].mean()), 1), "mean_x10_pct": round(100 * float(x10[m].mean()), 2)})
        traits[k] = tab
    out["traits"] = traits
    # out of sample: rank the day's ignitions
    cut_t = rows[int(len(rows) * 0.6)]["t"]; tr = [r for r in rows if r["t"] < cut_t]; te = [r for r in rows if r["t"] >= cut_t]
    f_ = np.concatenate([r["hit15"] for r in tr]); c_ = np.concatenate([r["crash"] for r in tr]); xx = np.concatenate([r["x10"] for r in tr]); b0, c0 = f_.mean(), c_.mean(); w = {}
    for k, e in BINS.items():
        x = np.concatenate([r[k] for r in tr]); bb = np.digitize(x, e[1:-1]); ww = np.zeros(len(e) - 1)
        for i in range(len(e) - 1):
            m = (bb == i) & np.isfinite(x)
            if m.sum() >= 100: ww[i] = np.log(((f_[m].sum() + 5 * b0) / (m.sum() + 5)) / b0) - PEN * np.log(((c_[m].sum() + 5 * c0) / (m.sum() + 5)) / c0)
        w[k] = ww
    def score(r): return sum(np.where(np.isfinite(r[k]), w[k][np.digitize(r[k], BINS[k][1:-1])], 0.0) for k in BINS)
    acc = {k: [] for k in ("hit10", "hit15", "crash", "x10", "r10", "s_low", "s_mid", "all_x10", "all_hit15", "all_crash")}; by = {s: {"x10": [], "all_x10": [], "r10": [], "s_low": []} for s in STATES}
    for r in te:
        if r["n"] < K + 1: continue
        o = np.argsort(-score(r), kind="stable")[:K]
        for k in ("hit10", "hit15", "crash", "x10", "r10", "s_low", "s_mid"): acc[k].append(float(np.mean(r[k][o])))
        acc["all_x10"].append(float(np.mean(r["x10"]))); acc["all_hit15"].append(float(np.mean(r["hit15"]))); acc["all_crash"].append(float(np.mean(r["crash"])))
        by[r["state"]]["x10"].append(float(np.mean(r["x10"][o]))); by[r["state"]]["all_x10"].append(float(np.mean(r["x10"]))); by[r["state"]]["r10"].append(float(np.mean(r["r10"][o]))); by[r["state"]]["s_low"].append(float(np.mean(r["s_low"][o])))
    top = sorted(((float(np.ptp(w[k])), k) for k in BINS), reverse=True)[:6]
    out["out_of_sample"] = {"fit_sessions": len(tr), "test_sessions": len(acc["x10"]), "test_from": P.dates[te[0]["t"]], "test_to": P.dates[te[-1]["t"]], "picks_a_day": K, **{k: boot(v) for k, v in acc.items()},
                            "by_state": {s: {k: boot(v) for k, v in d.items()} for s, d in by.items()}, "what_ranks_them": [{"trait": k, "spread": round(sp, 2), "best_range": f"{BINS[k][int(np.argmax(w[k]))]:g} to {BINS[k][int(np.argmax(w[k])) + 1]:g}", "worst_range": f"{BINS[k][int(np.argmin(w[k]))]:g} to {BINS[k][int(np.argmin(w[k])) + 1]:g}"} for sp, k in top]}
    (DATA / f"winners_dayone{OUT_SUFFIX}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pf = lambda x: "n/a" if not x else f"{100*x['mean']:+.2f}% [{100*x['lo']:+.2f},{100*x['hi']:+.2f}]"
    a = out["all_ignitions"]; print(out["_meta"]["first"], "->", out["_meta"]["last"], out["_meta"]["ignitions"], "ignitions,", out["_meta"]["ignitions_a_day"], "a day; winners seen on day one", out["winners_seen_on_day_one"])
    print(f"ALL hit10 {a['hit10_pct']}% (any stock {a['any_stock_hit10_pct']}%) hit15 {a['hit15_pct']}% ({a['any_stock_hit15_pct']}%) crash {a['crash_pct']}% ({a['any_stock_crash_pct']}%) | x10 {pf(a['x10'])} median {a['median_x10_pct']}% beat {a['beat_median_stock_pct']}% | gap next open {a['next_open_gap_pct']}% locked {a['locked_next_day_pct']}%")
    print(f"ALL exits: none {pf(a['exit_no_stop'])} | stop day low {pf(a['exit_stop_day_low'])} | stop day mid {pf(a['exit_stop_day_mid'])} | win {a['win_pct_no_stop']}% avg win {a['avg_win_pct']}% avg loss {a['avg_loss_pct']}% top tenth {a['top_tenth_share_of_gains_pct']}% of gains")
    for s, v in out["by_state"].items(): print(f"STATE {s:8} {v['ignitions']} ({v['a_day']}/day) hit10 {v['hit10_pct']}% hit15 {v['hit15_pct']}% crash {v['crash_pct']}% x10 {pf(v['x10'])} | no stop {pf(v['exit_no_stop'])} stop low {pf(v['exit_stop_day_low'])}")
    for k, v in out["types"].items(): print(f"TYPE {k:10} {v['ignitions']:5} ({v['share_pct']}%) hit10 {v['hit10_pct']}% hit15 {v['hit15_pct']}% crash {v['crash_pct']}% mean x10 {v['mean_x10_pct']:+.2f}%")
    for k, v in cells.items(): print(f"CELL {k:18} {v['ignitions']:5} hit10 {v['hit10_pct']}% hit15 {v['hit15_pct']}% crash {v['crash_pct']}% x10 {pf(v['x10'])}")
    for k, tab in traits.items(): print(f"TRAIT {k:17}" + " | ".join(f"{b['from']:g}..{b['to']:g}: hit15 {b['hit15_pct']}% crash {b['crash_pct']}% x10 {b['mean_x10_pct']:+.1f}% (n {b['n']})" for b in tab))
    o = out["out_of_sample"]; print("OOS", o["test_from"], "->", o["test_to"], o["test_sessions"], "sessions |", ", ".join(f"{w_['trait']} best {w_['best_range']} worst {w_['worst_range']}" for w_ in o["what_ranks_them"]))
    print(f"OOS top {K}: hit10 {pf(o['hit10'])} hit15 {pf(o['hit15'])} (all ign {pf(o['all_hit15'])}) crash {pf(o['crash'])} (all {pf(o['all_crash'])}) | x10 {pf(o['x10'])} (all ign {pf(o['all_x10'])}) | exits none {pf(o['r10'])} low {pf(o['s_low'])} mid {pf(o['s_mid'])}")
    for s, d in o["by_state"].items(): print(f"OOS {s:8} x10 top {pf(d['x10'])} all {pf(d['all_x10'])} | raw none {pf(d['r10'])} stop low {pf(d['s_low'])}")

if __name__ == "__main__":
    main()

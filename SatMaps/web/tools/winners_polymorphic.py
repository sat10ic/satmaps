#!/usr/bin/env python3
"""Polymorphic winner study (12 Nov 2026, owner: "adopt a polymorphic nature to figure out why those big moves happened, if there's
any way it can be detected by our tool (current arsenal in our engine or something additional)").

Same winners as winners_study.py (FAST = best close in the next 5 sessions 15%+ above; BIG = 30%+ within 10), but nothing is pooled:
every stock-day is first given a TYPE by where the stock stood that evening, and each type is studied inside each market state.
  YOUNG      listed within the last 120 sessions
  BOUNCE     30%+ under its 120-session high and 3-month strength under 50          (crashed, bouncing)
  IN_MOTION  up 20%+ in 20 sessions, or strength 90+ and already above its 20-session high (leader running)
  NEAR_HIGH  strength 70+ and within 3 normal days under its 20-session high         (the stalk zone)
  PULLBACK   strength 70+ and more than 3 normal days under that high                (leader pulled back)
  QUIET      everything else
Added arsenal, from the same daily files (the engine's footprint family, not replayed before):
  deliv_z      today's delivered quantity against its own last 20 sessions (z-score of the log)
  accum10      sessions in the last 10 that closed up on delivery well above its own normal (z above 1)
  deliv_lift   delivery share of the last 5 sessions minus its own prior 55-session average, in points
  ticket_x     average rupees per trade over the last 5 sessions against the prior 55 (bigger tickets = bigger hands)
  close_lift   close against the day's average price, last 5 sessions, in normal days (who wins the close)
  theme_5d     the theme's median member's 5-session move over the market's (is the group already lifting)
  theme_hot    members of the theme up 5%+ today (a group igniting together)
For every type x state cell: how many winners live there, the cell's own base rate, which traits lift the rate INSIDE the cell, and
an out-of-sample test of a cell-specific ranking (traits fitted on the first 60% of sessions, top 4 a day scored on the last 40%):
hit rate, crash rate, 10-session move over the median stock from the next open. A routed list (only cells that paid on the early
sessions) is compared with the pooled ranking of winners_study.py.
"""
import json, os, random
PEN = float(os.environ.get('CRASH_PEN', '0.5'))     # weight of the crash rate in a trait's score; 1.0 = pure hit-to-crash ratio (critique, 12 Nov)
OUT_SUFFIX = os.environ.get('OUT_SUFFIX', '')
import numpy as np
from stalk_core import load_panel, score_day, DATA

FAST_H, FAST_X, BIG_H, BIG_X, K = 5, 0.15, 10, 0.30, 4
TYPES = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]; STATES = ["rising", "choppy", "falling"]
BINS = {"rs63": [0, 30, 50, 70, 90, 95, 101], "ret5_pct": [-99, -5, 0, 5, 10, 20, 999], "ret20_pct": [-99, -10, 0, 10, 20, 40, 999], "adr_pct": [0, 3, 4, 5, 6.5, 99], "below_adr": [-99, -0.5, 0, 1, 2, 3, 6, 99],
        "from_hi120_pct": [-99, -40, -25, -15, -8, -3, 0.01], "coil3": [0, 0.8, 1.0, 1.3, 1.8, 99], "linear_pct": [0, 40, 60, 80, 101], "stretch_adr": [-99, -1, 0, 0.75, 1.5, 99], "today_adr": [-99, -1, -0.3, 0.3, 1, 2, 99],
        "vol_x": [0, 0.8, 1.2, 2, 4, 999], "close_in_range": [0, 0.3, 0.7, 0.9, 1.01], "turnover_cr": [5, 10, 25, 100, 1e9],
        "deliv_z": [-99, -1, 0, 1, 2, 99], "accum10": [0, 1, 2, 3, 4, 11], "deliv_lift": [-99, -8, -3, 3, 8, 99], "ticket_x": [0, 0.8, 1.0, 1.25, 1.6, 99], "close_lift": [-9, -0.1, -0.03, 0.03, 0.1, 9],
        "theme_5d": [-99, -3, -1, 1, 3, 99], "theme_hot": [0, 1, 2, 3, 5, 99]}
FOOT = ["deliv_z", "accum10", "deliv_lift", "ticket_x", "close_lift", "theme_5d", "theme_hot"]

def boot(xs, n=1500, block=10, seed=3):
    xs = np.array([x for x in xs if np.isfinite(x)])
    if xs.size < 2 * block: return None
    rnd = random.Random(seed); nb = int(np.ceil(xs.size / block)); ms = []
    for _ in range(n):
        idx = []
        for _ in range(nb): s = rnd.randrange(0, xs.size - block + 1); idx.extend(range(s, s + block))
        ms.append(xs[idx[:xs.size]].mean())
    lo, hi = np.percentile(ms, [5, 95]); return {"mean": round(float(xs.mean()), 5), "lo": round(float(lo), 5), "hi": round(float(hi), 5), "days": int(xs.size)}

def main():
    P = load_panel(); T, N = P.T, P.N; AC, AH, AL, AO, C, V, RET, cir, rng, TO, DQ, NT, AV = P.AC, P.AH, P.AL, P.AO, P.C, P.V, P.RET, P.cir, P.rng, P.TO, P.DQ, P.NT, P.AV
    first = np.array([np.argmax(np.isfinite(C[:, j])) if np.isfinite(C[:, j]).any() else T for j in range(N)])     # first session with a print in the store
    store_young_ok = 125                                                                                        # the store itself starts 125+ sessions before the first scored day
    lDQ = np.log(np.where(DQ > 0, DQ, np.nan)); TK = TO * 1e5 / NT; DPs = DQ / V * 100
    rows = []
    for t in range(125, T - BIG_H):
        S = score_day(P, t)
        if S is None: continue
        liq = S["liq"] & np.isfinite(AC[t + BIG_H]) & np.isfinite(AO[t + 1]); j = np.where(liq)[0]
        if j.size < 200: continue
        adr = S["adr"]
        with np.errstate(all="ignore"):
            dz = (lDQ[t] - np.nanmean(lDQ[t - 20:t], axis=0)) / np.nanstd(lDQ[t - 20:t], axis=0)
            zs = np.stack([(lDQ[u] - np.nanmean(lDQ[u - 20:u], axis=0)) / np.nanstd(lDQ[u - 20:u], axis=0) for u in range(t - 9, t + 1)])
            acc = ((zs > 1) & (RET[t - 9:t + 1] > 0)).sum(axis=0).astype(float)
            dl = np.nanmean(DPs[t - 4:t + 1], axis=0) - np.nanmean(DPs[t - 59:t - 4], axis=0)
            tx = np.nanmedian(TK[t - 4:t + 1], axis=0) / np.nanmedian(TK[t - 59:t - 4], axis=0)
            cl = np.nanmean((C[t - 4:t + 1] / AV[t - 4:t + 1] - 1) * 100, axis=0) / adr
        r5 = AC[t] / AC[t - 5] - 1; mk5 = np.nanmedian(r5[S["liq"]]); th5 = np.full(N, np.nan); thh = np.zeros(N)
        for g in np.unique(P.th[S["liq"]]):
            if g == P.q_id: continue
            m = S["liq"] & (P.th == g)
            if m.sum() >= 4: th5[m] = (np.nanmedian(r5[m]) - mk5) * 100; thh[m] = (RET[t][m] >= 0.05).sum()
        fmax5 = np.nanmax(AC[t + 1:t + FAST_H + 1], axis=0) / AC[t] - 1; fmax10 = np.nanmax(AC[t + 1:t + BIG_H + 1], axis=0) / AC[t] - 1
        f = {"rs63": S["rs"], "ret5_pct": r5 * 100, "ret20_pct": (AC[t] / AC[t - 20] - 1) * 100, "adr_pct": adr, "below_adr": S["below"], "from_hi120_pct": (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100,
             "coil3": S["coil"], "linear_pct": S["lin"] * 100, "stretch_adr": S["stretch"], "today_adr": RET[t] * 100 / adr, "vol_x": V[t] / np.nanmedian(V[t - 49:t + 1], axis=0), "close_in_range": cir[t],
             "turnover_cr": np.nanmedian(TO[t - 19:t + 1], axis=0) / 100, "deliv_z": dz, "accum10": acc, "deliv_lift": dl, "ticket_x": tx, "close_lift": cl, "theme_5d": th5, "theme_hot": thh}
        young = (t - first) <= 120
        ty = np.where(young, 0, np.where((f["from_hi120_pct"] <= -30) & (S["rs"] < 50), 1, np.where((f["ret20_pct"] >= 20) | ((S["rs"] >= 90) & (S["below"] <= 0)), 2,
                      np.where((S["rs"] >= 70) & (S["below"] > 0) & (S["below"] <= 3), 3, np.where((S["rs"] >= 70) & (S["below"] > 3), 4, 5)))))
        d = {k: v[j] for k, v in f.items()}
        m10o = np.nanmean((AC[t + BIG_H] / AO[t + 1] - 1)[j])   # benchmark = the average liquid stock
        d.update(t=t, state=S["state"], ty=ty[j], fast=(fmax5[j] >= FAST_X), big=(fmax10[j] >= BIG_X), crash=(np.nanmin(AC[t + 1:t + FAST_H + 1], axis=0)[j] / AC[t, j] - 1 <= -0.10),
                 x10o=(AC[t + BIG_H, j] / AO[t + 1, j] - 1) - m10o, r10o=(AC[t + BIG_H, j] / AO[t + 1, j] - 1), clean=np.isfinite(RET[t + 1:t + BIG_H + 1][:, j]).all(axis=0), day1=RET[t + 1, j], sym=j)
        rows.append(d)
    days = len(rows); cat = lambda k, rs=rows: np.concatenate([r[k] for r in rs]); fast, big, crash, ty = cat("fast"), cat("big"), cat("crash"), cat("ty"); st = np.concatenate([np.full(r["fast"].size, STATES.index(r["state"])) for r in rows])
    out = {"_meta": {"built_by": "web/tools/winners_polymorphic.py", "first": P.dates[rows[0]["t"]], "last": P.dates[rows[-1]["t"]], "days": days, "stock_days": int(fast.size), "base_fast_pct": round(100 * float(fast.mean()), 3), "base_big_pct": round(100 * float(big.mean()), 3),
                     "types": "YOUNG listed within 120 sessions; BOUNCE 30%+ under the 120-session high and strength under 50; IN_MOTION up 20%+ in 20 sessions or strength 90+ above its 20-session high; NEAR_HIGH strength 70+ within 3 normal days under that high; PULLBACK strength 70+ further under; QUIET the rest"}}
    # ---- 1. where the winners live: type x state ----
    cells = {}
    for a, tn in enumerate(TYPES):
        for b, sn in enumerate(STATES):
            m = (ty == a) & (st == b); nd = sum(1 for r in rows if r["state"] == sn)
            if m.sum() < 500: continue
            cells[f"{tn}|{sn}"] = {"stock_days": int(m.sum()), "names_a_day": round(m.sum() / max(1, nd), 1), "fast_pct": round(100 * float(fast[m].mean()), 2), "big_pct": round(100 * float(big[m].mean()), 2), "crash_pct": round(100 * float(crash[m].mean()), 2),
                                   "fast_winners_a_day": round(float(fast[m].sum()) / max(1, nd), 1), "share_of_all_fast_pct": round(100 * float(fast[m].sum() / fast.sum()), 1), "share_of_all_big_pct": round(100 * float(big[m].sum() / big.sum()), 1),
                                   "buy_all_x10_next_open_pct": round(100 * float(np.nanmean(cat("x10o")[m & cat("clean")])), 2)}
    out["cells"] = cells
    out["types"] = {tn: {"share_of_stock_days_pct": round(100 * float((ty == a).mean()), 1), "fast_pct": round(100 * float(fast[ty == a].mean()), 2), "big_pct": round(100 * float(big[ty == a].mean()), 2), "crash_pct": round(100 * float(crash[ty == a].mean()), 2),
                         "share_of_all_fast_pct": round(100 * float(fast[ty == a].sum() / fast.sum()), 1), "share_of_all_big_pct": round(100 * float(big[ty == a].sum() / big.sum()), 1)} for a, tn in enumerate(TYPES)}
    # ---- 2. footprint traits, pooled: do big hands show before the move ----
    foot = {}
    for k in FOOT:
        x = cat(k); bb = np.digitize(x, BINS[k][1:-1]); tab = []
        for i in range(len(BINS[k]) - 1):
            m = (bb == i) & np.isfinite(x)
            if m.sum() >= 500: tab.append({"from": BINS[k][i], "to": BINS[k][i + 1], "share_pct": round(100 * float(m.mean()), 1), "fast_pct": round(100 * float(fast[m].mean()), 2), "lift": round(float(fast[m].mean() / fast.mean()), 2), "crash_lift": round(float(crash[m].mean() / crash.mean()), 2)})
        foot[k] = tab
    out["footprint_pooled"] = foot
    # ---- 3. inside each cell: what lifts the rate there, and an out-of-sample cell ranking ----
    cut = int(days * 0.6); tr, te = rows[:cut], rows[cut:]; out["split"] = {"fit_days": cut, "test_days": len(te), "test_from": P.dates[te[0]["t"]], "test_to": P.dates[te[-1]["t"]], "picks_a_day_per_cell": K}
    def fit(sel_rows, mask_fn):
        f_ = np.concatenate([r["fast"][mask_fn(r)] for r in sel_rows]); c_ = np.concatenate([r["crash"][mask_fn(r)] for r in sel_rows])
        if f_.size < 3000 or f_.sum() < 60: return None
        b0, c0 = f_.mean(), max(c_.mean(), 1e-6); w = {}
        for k, e in BINS.items():
            x = np.concatenate([r[k][mask_fn(r)] for r in sel_rows]); bb = np.digitize(x, e[1:-1]); ww = np.zeros(len(e) - 1)
            for i in range(len(e) - 1):
                m = (bb == i) & np.isfinite(x)
                if m.sum() >= 150:                                      # reward traits that raise the hit rate more than they raise the crash rate
                    ww[i] = np.log(((f_[m].sum() + 5 * b0) / (m.sum() + 5)) / b0) - PEN * np.log(((c_[m].sum() + 5 * c0) / (m.sum() + 5)) / c0)
            w[k] = ww
        return w
    def score(r, w): return sum(np.where(np.isfinite(r[k]), w[k][np.digitize(r[k], BINS[k][1:-1])], 0.0) for k in BINS)
    cell_res, routed, routed_tr = {}, {}, {}
    for a, tn in enumerate(TYPES):
        for sn in STATES:
            mf = lambda r, a=a: r["ty"] == a
            w = fit([r for r in tr if r["state"] == sn], mf)
            if w is None: continue
            def run(rs):
                acc = {k: [] for k in ("fast", "big", "crash", "x10o", "r10o", "base_fast", "n")}
                per = {}
                for r in rs:
                    if r["state"] != sn: continue
                    m = np.where(mf(r) & r["clean"])[0]
                    if m.size < K * 2: continue
                    o = m[np.argsort(-score(r, w)[m], kind="stable")[:K]]
                    acc["fast"].append(r["fast"][o].mean()); acc["big"].append(r["big"][o].mean()); acc["crash"].append(r["crash"][o].mean()); acc["x10o"].append(np.nanmean(r["x10o"][o])); acc["r10o"].append(np.nanmean(r["r10o"][o])); acc["base_fast"].append(r["fast"][m].mean()); acc["n"].append(m.size)
                    per[r["t"]] = (r, o)
                return acc, per
            a_tr, _ = run(tr); a_te, per_te = run(te)
            top = sorted(((float(np.ptp(w[k])), k) for k in BINS), reverse=True)[:5]
            def best_bin(k):
                i = int(np.argmax(w[k])); return f"{BINS[k][i]:g} to {BINS[k][i + 1]:g}"
            cell_res[f"{tn}|{sn}"] = {"train_days": len(a_tr["fast"]), "train_x10o": round(100 * float(np.mean(a_tr["x10o"])), 2) if a_tr["x10o"] else None, "test_days": len(a_te["fast"]),
                                      "test": None if len(a_te["fast"]) < 20 else {"fast": boot(a_te["fast"]), "cell_base_fast": boot(a_te["base_fast"]), "big": boot(a_te["big"]), "crash": boot(a_te["crash"]), "x10_next_open": boot(a_te["x10o"]), "raw10_next_open": boot(a_te["r10o"])},
                                      "what_matters_here": [{"trait": k, "spread": round(sp, 2), "best_range": best_bin(k), "footprint": k in FOOT} for sp, k in top]}
            if a_tr["x10o"] and np.mean(a_tr["x10o"]) > 0.01 and len(a_tr["x10o"]) >= 20:      # the cell paid 1%+ over the median on the early sessions: route to it
                for t_, v in per_te.items(): routed.setdefault(t_, []).append(v)
    out["cell_rankings"] = cell_res
    # ---- 4. routed list: only the cells that paid on the early sessions ----
    rr = {k: [] for k in ("fast", "big", "crash", "x10o", "r10o", "n")}; by = {s: [] for s in STATES}
    for t_, lst in sorted(routed.items()):
        r = lst[0][0]; o = np.concatenate([x[1] for x in lst])
        rr["fast"].append(r["fast"][o].mean()); rr["big"].append(r["big"][o].mean()); rr["crash"].append(r["crash"][o].mean()); rr["x10o"].append(np.nanmean(r["x10o"][o])); rr["r10o"].append(np.nanmean(r["r10o"][o])); rr["n"].append(o.size); by[r["state"]].append(np.nanmean(r["x10o"][o]))
    out["routed"] = {"cells_used": sorted(k for k, v in cell_res.items() if v["train_x10o"] is not None and v["train_x10o"] > 1.0 and v["train_days"] >= 20), "days_with_picks": len(rr["fast"]), "test_days": len(te), "picks_a_day": round(float(np.mean(rr["n"])), 1) if rr["n"] else 0,
                     "fast": boot(rr["fast"]), "big": boot(rr["big"]), "crash": boot(rr["crash"]), "x10_next_open": boot(rr["x10o"]), "raw10_next_open": boot(rr["r10o"]), "by_state_x10": {s: boot(v) for s, v in by.items()}}
    (DATA / f"winners_polymorphic{OUT_SUFFIX}.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pf = lambda x: "n/a" if not x else f"{100*x['mean']:.1f}% [{100*x['lo']:.1f},{100*x['hi']:.1f}]"
    print(out["_meta"]["first"], "->", out["_meta"]["last"], days, "days; base fast", out["_meta"]["base_fast_pct"], "big", out["_meta"]["base_big_pct"])
    for tn, v in out["types"].items(): print(f"TYPE {tn:10} {v['share_of_stock_days_pct']:5.1f}% of stock-days | fast {v['fast_pct']:5.2f}% big {v['big_pct']:5.2f}% crash {v['crash_pct']:5.2f}% | holds {v['share_of_all_fast_pct']:4.1f}% of fast, {v['share_of_all_big_pct']:4.1f}% of big winners")
    for k, v in cells.items(): print(f"CELL {k:18} {v['names_a_day']:6.1f} names/day fast {v['fast_pct']:5.2f}% big {v['big_pct']:5.2f}% crash {v['crash_pct']:5.2f}% | {v['fast_winners_a_day']:4.1f} winners/day | buy-all x10 {v['buy_all_x10_next_open_pct']:+.2f}%")
    for k, tab in foot.items(): print(f"FOOT {k:11}" + " | ".join(f"{b['from']:g}..{b['to']:g}: {b['fast_pct']:.1f}% x{b['lift']:.1f} (crash x{b['crash_lift']:.1f})" for b in tab))
    for k, v in cell_res.items():
        tst = v["test"]; print(f"RANK {k:18} train x10 {v['train_x10o']}% | test {v['test_days']}d " + ("n/a" if not tst else f"fast {pf(tst['fast'])} (cell base {pf(tst['cell_base_fast'])}) big {pf(tst['big'])} crash {pf(tst['crash'])} x10 {pf(tst['x10_next_open'])}") + " | " + ", ".join(f"{w['trait']}{'*' if w['footprint'] else ''} {w['best_range']}" for w in v["what_matters_here"]))
    ro = out["routed"]; print("ROUTED cells", ro["cells_used"]); print(f"ROUTED {ro['days_with_picks']} of {ro['test_days']} test days, {ro['picks_a_day']} picks/day | fast {pf(ro['fast'])} big {pf(ro['big'])} crash {pf(ro['crash'])} | x10 next open {pf(ro['x10_next_open'])} raw {pf(ro['raw10_next_open'])} | by state " + " ".join(f"{s} {pf(v)}" for s, v in ro["by_state_x10"].items()))

if __name__ == "__main__":
    main()

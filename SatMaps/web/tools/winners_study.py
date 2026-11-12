#!/usr/bin/env python3
"""Winner-first study (12 Nov 2026, owner: "1% over 10 sessions is hardly any edge... stocks doing 10-15%+ in a few days and 30-40% in
10-14 days, even in choppy markets... study why, and if we can spot the moves before they happen").

Works backwards from the outcome on NSE daily files (BHAV=<folder>), every liquid stock, every session:
  FAST = the highest close in the next 5 sessions is 15% or more above today's close
  BIG  = the highest close in the next 10 sessions is 30% or more above today's close
1. How common are they, by market state.            2. What did they look like at the close BEFORE (lift of each trait vs the base rate).
3. Did my stalk gates let them in, and if not, which gate shut them out; where did they rank.
4. How the move starts (gap, first-day size), i.e. how much was visible only after the fact.
5. Can a ranking built from the traits on the first 60% of sessions find them in the last 40% (top 12 a day), against the stalk list
   and against chance. That split is the honesty check: traits picked and weighted on the early sessions, scored on the later ones.
Prices are chained from each day's previous-close field; days beyond 25% are dropped as corporate actions (NSE's daily limit is 20%),
so nothing here is a split artefact. A stock locked at its upper limit cannot actually be bought; share of such first days is reported.
"""
import json, random, sys
from pathlib import Path
import numpy as np
from stalk_core import load_panel, score_day, TOP_N, DATA

FAST_H, FAST_X, BIG_H, BIG_X = 5, 0.15, 10, 0.30
BINS = {  # trait -> bin edges (left-closed); labels are built from the edges
    "rs63": [0, 30, 50, 70, 80, 90, 95, 101], "rs21": [0, 30, 50, 70, 80, 90, 95, 101], "ret5_pct": [-99, -5, 0, 5, 10, 20, 999], "ret20_pct": [-99, -10, 0, 10, 20, 40, 999],
    "adr_pct": [0, 2, 3, 4, 5, 6.5, 9, 99], "adr_exp": [0, 0.7, 0.9, 1.1, 1.4, 99], "below_adr": [-99, -2, -0.5, 0, 0.5, 1, 2, 3, 99], "from_hi120_pct": [-99, -40, -25, -15, -8, -3, 0.01],
    "coil3": [0, 0.6, 0.8, 1.0, 1.3, 1.8, 99], "linear_pct": [0, 20, 40, 60, 80, 101], "quiet_signs": [0, 1, 2, 3, 4, 6], "theme_pts": [0, 3, 6, 9, 12, 16],
    "stretch_adr": [-99, -1, 0, 0.75, 1.5, 3, 99], "today_adr": [-99, -1, -0.3, 0.3, 1, 2, 99], "vol_x": [0, 0.5, 0.8, 1.2, 2, 4, 999], "close_in_range": [0, 0.3, 0.5, 0.7, 0.9, 1.01],
    "price": [0, 50, 100, 250, 500, 1000, 1e9], "turnover_cr": [5, 10, 25, 50, 100, 300, 1e9], "up_days5": [0, 1, 2, 3, 4, 5, 6],
}

def boot(xs, n=2000, block=10, seed=5):
    xs = np.array([x for x in xs if np.isfinite(x)])
    if xs.size < 2 * block: return None
    rnd = random.Random(seed); nb = int(np.ceil(xs.size / block)); ms = []
    for _ in range(n):
        idx = []
        for _ in range(nb): s = rnd.randrange(0, xs.size - block + 1); idx.extend(range(s, s + block))
        ms.append(xs[idx[:xs.size]].mean())
    lo, hi = np.percentile(ms, [5, 95]); return {"mean": round(float(xs.mean()), 5), "lo": round(float(lo), 5), "hi": round(float(hi), 5), "days": int(xs.size)}

def main():
    P = load_panel(); T, N = P.T, P.N; AC, AH, AL, AO, C, V, RET, cir, rng, TO = P.AC, P.AH, P.AL, P.AO, P.C, P.V, P.RET, P.cir, P.rng, P.TO
    rows = []   # one dict of arrays per day
    for t in range(125, T - BIG_H):
        S = score_day(P, t)
        if S is None: continue
        liq = S["liq"] & np.isfinite(AC[t + BIG_H]); j = np.where(liq)[0]
        if j.size < 200: continue
        fmax5 = np.nanmax(AC[t + 1:t + FAST_H + 1], axis=0) / AC[t] - 1; fmax10 = np.nanmax(AC[t + 1:t + BIG_H + 1], axis=0) / AC[t] - 1
        adr = S["adr"]; r21 = AC[t] / AC[t - 21] - 1
        rs21 = np.full(N, np.nan); ok = liq & np.isfinite(r21); rs21[ok] = (np.argsort(np.argsort(r21[ok])) + 1) / ok.sum() * 100
        g = np.where(S["gate"])[0]; top = set(g[np.argsort(-S["score"][g], kind="stable")][:TOP_N].tolist()); rank = np.full(N, np.nan); rank[g[np.argsort(-S["score"][g], kind="stable")]] = np.arange(1, g.size + 1)
        f = {"rs63": S["rs"], "rs21": rs21, "ret5_pct": (AC[t] / AC[t - 5] - 1) * 100, "ret20_pct": (AC[t] / AC[t - 20] - 1) * 100, "adr_pct": adr, "adr_exp": np.nanmean(rng[t - 4:t + 1], axis=0) / adr,
             "below_adr": S["below"], "from_hi120_pct": (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100, "coil3": S["coil"], "linear_pct": S["lin"] * 100, "quiet_signs": S["signs"].astype(float), "theme_pts": S["p_theme"],
             "stretch_adr": S["stretch"], "today_adr": RET[t] * 100 / adr, "vol_x": V[t] / np.nanmedian(V[t - 49:t + 1], axis=0), "close_in_range": cir[t], "price": C[t], "turnover_cr": np.nanmedian(TO[t - 19:t + 1], axis=0) / 100,
             "up_days5": (RET[t - 4:t + 1] > 0).sum(axis=0).astype(float)}
        d = {k: v[j] for k, v in f.items()}
        fastn = (fmax5 >= 3 * adr / 100)                       # range-adjusted label: best close 3+ normal days above (audit: is the daily-range effect just arithmetic)
        newfast = (fmax5 >= FAST_X) & ~((np.nanmax(AC[t:t + FAST_H], axis=0) / AC[t - 1] - 1) >= FAST_X)   # a winner tonight that was not already one last night
        d.update(fastn=fastn[j], newfast=newfast[j])
        d.update(t=t, j=j, state=S["state"], fast=(fmax5[j] >= FAST_X), big=(fmax10[j] >= BIG_X), gate=S["gate"][j], top=np.array([x in top for x in j]), rank=rank[j], score=S["score"][j],
                 g_rs=(S["rs"][j] >= 70), g_adr=((adr[j] >= 2) & (adr[j] <= 9)), g_under=(S["below"][j] > 0), g_near=(S["below"][j] <= 3), g_stretch=(S["stretch"][j] <= 1.5),
                 fwd5=(AC[t + 5, j] / AC[t, j] - 1), fwd10=(AC[t + 10, j] / AC[t, j] - 1), fwd5o=(AC[t + 5, j] / AO[t + 1, j] - 1), fwd10o=(AC[t + 10, j] / AO[t + 1, j] - 1),
                 crash=(np.nanmin(AC[t + 1:t + FAST_H + 1], axis=0)[j] / AC[t, j] - 1 <= -0.10), day1=RET[t + 1, j], gap1=AO[t + 1, j] / AC[t, j] - 1, best_day=np.nanmax(RET[t + 1:t + FAST_H + 1, j], axis=0), fmax5=fmax5[j], lock1=((RET[t + 1, j] >= 0.045) & (cir[t + 1, j] >= 0.98) & (AH[t + 1, j] == AL[t + 1, j])))
        rows.append(d)
    days = len(rows); cat = lambda k: np.concatenate([r[k] for r in rows]); fast, big = cat("fast"), cat("big"); n_all = fast.size
    out = {"_meta": {"built_by": "web/tools/winners_study.py", "first": P.dates[rows[0]["t"]], "last": P.dates[rows[-1]["t"]], "days": days, "stock_days": int(n_all),
                     "fast": f"highest close in the next {FAST_H} sessions at least {int(FAST_X*100)}% above the close", "big": f"highest close in the next {BIG_H} sessions at least {int(BIG_X*100)}% above the close", "universe": "liquid: Rs 5 Cr a day median turnover"}}
    # 1. base rates
    out["base"] = {"fast_pct": round(100 * fast.mean(), 3), "big_pct": round(100 * big.mean(), 3), "fast_a_day": round(fast.sum() / days, 1), "big_a_day": round(big.sum() / days, 1),
                   "by_state": {s: {"days": sum(1 for r in rows if r["state"] == s), "fast_pct": round(100 * np.concatenate([r["fast"] for r in rows if r["state"] == s]).mean(), 3), "big_pct": round(100 * np.concatenate([r["big"] for r in rows if r["state"] == s]).mean(), 3),
                                        "fast_a_day": round(np.concatenate([r["fast"] for r in rows if r["state"] == s]).sum() / max(1, sum(1 for r in rows if r["state"] == s)), 1)} for s in ("rising", "choppy", "falling")}}
    # audit additions (12 Nov): distinct new winners, the tightness effect inside one daily-range band, traits against a range-adjusted label
    fastn, newfast = cat("fastn"), cat("newfast")
    out["base"]["new_fast_a_day"] = round(float(newfast.sum()) / days, 1); out["base"]["fastn_pct"] = round(100 * float(fastn.mean()), 3)
    adrv, coilv, crv = cat("adr_pct"), cat("coil3"), np.concatenate([r["crash"] for r in rows])
    out["tight_within_range_band"] = [{"adr_from": lo, "adr_to": hi, **{nm: {"n": int(m.sum()), "fast_pct": round(100 * float(fast[m].mean()), 2), "crash_pct": round(100 * float(crv[m].mean()), 2), "fastn_pct": round(100 * float(fastn[m].mean()), 2)}
                                       for nm, m in (("tight (3-day span up to 1 normal day)", (adrv >= lo) & (adrv < hi) & (coilv <= 1.0)), ("middle (1 to 1.8)", (adrv >= lo) & (adrv < hi) & (coilv > 1.0) & (coilv <= 1.8)), ("loose (over 1.8)", (adrv >= lo) & (adrv < hi) & (coilv > 1.8)))}} for lo, hi in ((3, 4), (4, 5), (5, 6.5))]
    base_n = fastn.mean(); tn = {}
    for k in ("adr_pct", "ret5_pct", "ret20_pct", "rs63", "from_hi120_pct", "coil3", "vol_x", "stretch_adr", "below_adr"):
        x = cat(k); bb = np.digitize(x, BINS[k][1:-1]); tn[k] = [{"from": BINS[k][i], "to": BINS[k][i + 1], "fastn_pct": round(100 * float(fastn[(bb == i) & np.isfinite(x)].mean()), 2), "lift": round(float(fastn[(bb == i) & np.isfinite(x)].mean() / base_n), 2)} for i in range(len(BINS[k]) - 1) if ((bb == i) & np.isfinite(x)).sum() >= 300]
    out["traits_range_adjusted"] = tn
    # 2. traits the evening before: rate in each bin and lift over the base rate
    base_f, base_b = fast.mean(), big.mean(); traits = {}
    for k, edges in BINS.items():
        x = cat(k); b = np.digitize(x, edges[1:-1]); tab = []
        for i in range(len(edges) - 1):
            m = (b == i) & np.isfinite(x)
            if m.sum() < 300: continue
            tab.append({"from": edges[i], "to": edges[i + 1], "n": int(m.sum()), "share_of_days_pct": round(100 * m.mean(), 1), "fast_pct": round(100 * fast[m].mean(), 2), "fast_lift": round(float(fast[m].mean() / base_f), 2), "big_pct": round(100 * big[m].mean(), 2), "big_lift": round(float(big[m].mean() / base_b), 2), "share_of_fast_pct": round(100 * fast[m].sum() / fast.sum(), 1)})
        traits[k] = tab
    out["traits"] = traits
    # 3. my gates and the winners
    gate, top = cat("gate"), cat("top"); W = fast
    def sh(m): return round(100 * float(m[W].mean()), 1)
    out["gates"] = {"fast_winners": int(W.sum()), "passed_all_gates_pct": sh(gate), "on_the_top12_pct": sh(top), "all_stock_days_passing_gates_pct": round(100 * float(gate.mean()), 1),
                    "failed": {"strength under 70": sh(~cat("g_rs")), "normal day outside 2-9%": sh(~cat("g_adr")), "already above its 20-session high": sh(~cat("g_under")), "more than 3 normal days under it": sh(~cat("g_near")), "stretched above the 10-day average": sh(~cat("g_stretch"))},
                    "fast_rate_inside_gates_pct": round(100 * float(fast[gate].mean()), 2), "fast_rate_outside_gates_pct": round(100 * float(fast[~gate].mean()), 2), "fast_rate_top12_pct": round(100 * float(fast[top].mean()), 2),
                    "median_rank_of_winners_inside_gates": float(np.nanmedian(cat("rank")[W & gate])), "median_candidates_a_day": float(np.median([int(r["gate"].sum()) for r in rows]))}
    # 4. how the move starts
    d1, gp, bd, fm, lk = cat("day1")[W], cat("gap1")[W], cat("best_day")[W], cat("fmax5")[W], cat("lock1")[W]
    out["anatomy"] = {"first_day_up_5pct_or_more_pct": round(100 * float((d1 >= 0.05).mean()), 1), "first_day_up_10pct_or_more_pct": round(100 * float((d1 >= 0.10).mean()), 1), "opened_3pct_or_more_higher_pct": round(100 * float((gp >= 0.03).mean()), 1),
                      "first_day_locked_at_limit_pct": round(100 * float(lk.mean()), 1), "median_share_of_move_from_best_single_day_pct": round(100 * float(np.nanmedian(bd / fm)), 1), "median_first_day_pct": round(100 * float(np.nanmedian(d1)), 2),
                      "after_first_day_still_10pct_to_go_pct": round(100 * float((((1 + fm) / (1 + d1) - 1) >= 0.10).mean()), 1)}
    # 5. can the traits find them out of sample: fit bin log-odds on the first 60% of days, score the last 40%
    cut = int(days * 0.6); tr, te = rows[:cut], rows[cut:]
    ftr = np.concatenate([r["fast"] for r in tr]); b0 = ftr.mean(); w = {}
    for k, edges in BINS.items():
        x = np.concatenate([r[k] for r in tr]); b = np.digitize(x, edges[1:-1]); ww = np.zeros(len(edges) - 1)
        for i in range(len(edges) - 1):
            m = (b == i) & np.isfinite(x)
            if m.sum() >= 300: p = (ftr[m].sum() + 5 * b0) / (m.sum() + 5); ww[i] = np.log(p / b0)
        w[k] = ww
    use = [k for k in BINS if np.ptp(w[k]) >= 0.5]        # traits whose bins differ by at least e^0.5 = 1.65x in fast rate on the early sessions
    def model(r): return sum(np.where(np.isfinite(r[k]), w[k][np.digitize(r[k], BINS[k][1:-1])], 0.0) for k in use)
    def trade(t, js, k_stop):
        """buy the next open; stop k normal days under the entry (filled at the stop, or at the open if it opens under it); out at the close of session 10. Returns percent results."""
        outp = []
        for j_ in js:
            e = AO[t + 1, j_]; a_ = np.nanmean(rng[t - 19:t + 1, j_])
            if not np.isfinite(e) or not np.isfinite(a_) or not np.isfinite(RET[t + 1:t + BIG_H + 1, j_]).all(): continue   # a dropped day in the path (corporate action or no print) would fake the result
            st = e * (1 - k_stop * a_ / 100) if k_stop else -1; x = AC[t + BIG_H, j_]
            for u in range(t + 1, t + BIG_H + 1):
                if k_stop and u > t + 1 and np.isfinite(AO[u, j_]) and AO[u, j_] <= st: x = AO[u, j_]; break
                if k_stop and np.isfinite(AL[u, j_]) and AL[u, j_] <= st: x = st; break
            if np.isfinite(x): outp.append(x / e - 1)
        return outp
    sim = {f"{who}_{k}_{st}": [] for who in ("model", "stalk") for k in ("nostop", "stop1", "stop15") for st in ("up", "falling")}; simtr = {k: [] for k in sim}
    uniq, base_raw = set(), {"up": [], "falling": []}
    res = {k: [] for k in ("model", "stalk", "chance", "model_big", "stalk_big", "chance_big", "model_recall", "model_mean5", "stalk_mean5", "all_mean5",
                           "model_crash", "stalk_crash", "chance_crash", "model_x5", "model_x10", "model_x5o", "model_x10o", "stalk_x5", "stalk_x10", "model_x10o_rising", "model_x10o_choppy", "model_x10o_falling", "model_med10o", "model_win10o")}; picks = []
    for r in te:
        sc = model(r); o = np.argsort(-sc, kind="stable")[:TOP_N]
        res["model"].append(r["fast"][o].mean()); res["chance"].append(r["fast"].mean()); res["model_big"].append(r["big"][o].mean()); res["chance_big"].append(r["big"].mean())
        res["model_recall"].append(r["fast"][o].sum() / max(1, r["fast"].sum())); res["model_mean5"].append(np.nanmean(r["fmax5"][o])); res["all_mean5"].append(np.nanmean(r["fmax5"]))
        if r["top"].any(): res["stalk"].append(r["fast"][r["top"]].mean()); res["stalk_big"].append(r["big"][r["top"]].mean()); res["stalk_mean5"].append(np.nanmean(r["fmax5"][r["top"]]))
        m5, m10, m5o, m10o = (np.nanmean(r[k]) for k in ("fwd5", "fwd10", "fwd5o", "fwd10o"))   # benchmark = the average liquid stock
        res["model_crash"].append(r["crash"][o].mean()); res["chance_crash"].append(r["crash"].mean()); res["model_x5"].append(np.nanmean(r["fwd5"][o]) - m5); res["model_x10"].append(np.nanmean(r["fwd10"][o]) - m10)
        res["model_x5o"].append(np.nanmean(r["fwd5o"][o]) - m5o); res["model_x10o"].append(np.nanmean(r["fwd10o"][o]) - m10o); res[f"model_x10o_{r['state']}"].append(np.nanmean(r["fwd10o"][o]) - m10o)
        res["model_med10o"].append(np.nanmedian(r["fwd10o"][o]) - m10o); res["model_win10o"].append(float((r["fwd10o"][o] > m10o).mean()))
        if r["top"].any(): res["stalk_crash"].append(r["crash"][r["top"]].mean()); res["stalk_x5"].append(np.nanmean(r["fwd5"][r["top"]]) - m5); res["stalk_x10"].append(np.nanmean(r["fwd10"][r["top"]]) - m10)
        grp = "falling" if r["state"] == "falling" else "up"; uniq.update(int(x) for x in r["j"][o]); base_raw[grp].append(float(np.nanmean(r["fwd10o"])))
        for who, js in (("model", r["j"][o]), ("stalk", r["j"][r["top"]])):
            for nm, ks in (("nostop", 0), ("stop1", 1.0), ("stop15", 1.5)):
                tr_ = trade(r["t"], js, ks)
                if tr_: sim[f"{who}_{nm}_{grp}"].append(float(np.mean(tr_))); simtr[f"{who}_{nm}_{grp}"].extend(tr_)
        picks.append((r["t"], o))
    out["out_of_sample"] = {"fit_days": cut, "test_days": len(te), "test_from": P.dates[te[0]["t"]], "test_to": P.dates[te[-1]["t"]], "traits_used": use, "weights": {k: [round(float(x), 2) for x in w[k]] for k in use},
                            **{k: boot(v) for k, v in res.items()}, "model_minus_chance": boot([a - b for a, b in zip(res["model"], res["chance"])]), "model_minus_stalk": boot([a - b for a, b in zip(res["model"][:len(res["stalk"])], res["stalk"])])}
    runs = []; 
    for r in te:
        if not runs or runs[-1][0] != r["state"]: runs.append([r["state"], 0])
        runs[-1][1] += 1
    out["audit"] = {"distinct_stocks_in_model_picks": len(uniq), "model_picks": len(te) * TOP_N, "test_state_runs": [{"state": s_, "sessions": n_} for s_, n_ in runs],
                    "average_stock_raw10_next_open": {k: boot(v) for k, v in base_raw.items()}}
    out["trade_sim"] = {"rule": "buy the next open, stop 1 or 1.5 normal days under the entry (filled at the stop, or at the open when it opens below), out at the close of session 10; no costs; 'up' = rising or choppy market",
                        **{k: {"per_day": boot(sim[k]), "trades": len(simtr[k]), "win_pct": round(100 * float(np.mean(np.array(simtr[k]) > 0)), 1) if simtr[k] else None, "avg_win_pct": round(100 * float(np.mean([x for x in simtr[k] if x > 0])), 2) if simtr[k] else None,
                               "avg_loss_pct": round(100 * float(np.mean([x for x in simtr[k] if x <= 0])), 2) if simtr[k] else None, "best_pct": round(100 * float(np.max(simtr[k])), 1) if simtr[k] else None, "worst_pct": round(100 * float(np.min(simtr[k])), 1) if simtr[k] else None,
                               "share_of_gain_from_top_tenth_pct": (lambda a: round(100 * float(np.sort(a)[-max(1, a.size // 10):].sum() / max(1e-9, a[a > 0].sum())), 1))(np.array(simtr[k])) if simtr[k] else None} for k in sim}}
    # the model's own picks on the latest scorable session, for the record
    t_last = P.T - 1; S = score_day(P, t_last)
    (DATA / "winners_study.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pf = lambda x: "n/a" if not x else f"{100*x['mean']:.2f}% [{100*x['lo']:.2f},{100*x['hi']:.2f}]"
    print(out["_meta"]["first"], "->", out["_meta"]["last"], days, "days", n_all, "stock-days"); print("BASE", out["base"]); print("GATES", json.dumps(out["gates"])); print("ANATOMY", out["anatomy"])
    for k, tab in traits.items():
        print(f"{k:16}" + " | ".join(f"{b['from']:g}..{b['to']:g}: {b['fast_pct']:.1f}% x{b['fast_lift']:.1f} ({b['share_of_fast_pct']:.0f}% of winners)" for b in tab))
    o = out["out_of_sample"]; print("OOS", o["test_from"], "->", o["test_to"], o["test_days"], "days; traits", o["traits_used"])
    print("  fast in top 12: model", pf(o["model"]), "| stalk", pf(o["stalk"]), "| chance", pf(o["chance"]), "| model-chance", pf(o["model_minus_chance"]), "| model-stalk", pf(o["model_minus_stalk"]))
    print("  big  in top 12: model", pf(o["model_big"]), "| stalk", pf(o["stalk_big"]), "| chance", pf(o["chance_big"]), "| recall of fast", pf(o["model_recall"]))
    print("  crash (a close 10% lower within 5 sessions): model", pf(o["model_crash"]), "| stalk", pf(o["stalk_crash"]), "| chance", pf(o["chance_crash"]))
    print("  model, move over the median stock: 5 sessions from close", pf(o["model_x5"]), "| 10 from close", pf(o["model_x10"]), "| 5 from next open", pf(o["model_x5o"]), "| 10 from next open", pf(o["model_x10o"]))
    print("  model 10 from next open by state: rising", pf(o["model_x10o_rising"]), "| choppy", pf(o["model_x10o_choppy"]), "| falling", pf(o["model_x10o_falling"]), "| median pick", pf(o["model_med10o"]), "| picks beating the median stock", pf(o["model_win10o"]))
    print("  stalk, move over the median stock: 5 sessions", pf(o["stalk_x5"]), "| 10 sessions", pf(o["stalk_x10"]))
    for k, v in out["trade_sim"].items():
        if k != "rule": print(f"  SIM {k:22} per day {pf(v['per_day'])} | trades {v['trades']} win {v['win_pct']}% avg win {v['avg_win_pct']}% avg loss {v['avg_loss_pct']}% best {v['best_pct']}% worst {v['worst_pct']}% | top tenth of trades = {v['share_of_gain_from_top_tenth_pct']}% of all gains")
    au = out["audit"]; print("  AUDIT new winners a day", out["base"]["new_fast_a_day"], "| range-adjusted base", out["base"]["fastn_pct"], "| distinct stocks in model picks", au["distinct_stocks_in_model_picks"], "of", au["model_picks"], "| average stock raw 10 from next open: up", pf(au["average_stock_raw10_next_open"]["up"]), "falling", pf(au["average_stock_raw10_next_open"]["falling"]))
    print("  AUDIT test state runs", [(x["state"], x["sessions"]) for x in au["test_state_runs"]])
    for b_ in out["tight_within_range_band"]: print("  AUDIT range", b_["adr_from"], "-", b_["adr_to"], {k: (v["n"], v["fast_pct"], v["crash_pct"], v["fastn_pct"]) for k, v in b_.items() if isinstance(v, dict)})
    for k, tab in out["traits_range_adjusted"].items(): print(f"  ADJ {k:15}" + " | ".join(f"{b['from']:g}..{b['to']:g}: x{b['lift']:.1f}" for b in tab))
    print("  mean best 5-session gain: model", pf(o["model_mean5"]), "| stalk", pf(o["stalk_mean5"]), "| all liquid", pf(o["all_mean5"]))

if __name__ == "__main__":
    main()

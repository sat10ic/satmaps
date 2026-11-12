#!/usr/bin/env python3
"""Hindcast of the stalk score on NSE daily files (12 Nov 2026). Answers the gap build_stalk.py states: does a high stalk score
come before a trigger and a better 10-session move, and which parts carry the information, by market state?

Self-contained on bhavcopy (BHAV=<folder>): every measure is recomputed from prices, so it is a REPLICA of build_stalk.py's parts,
not the nightly's own files. Differences, stated: trigger = the prior 20-session high (the nightly uses each plan's pivot); the
"base contracting" 4 points are not replicated; theme membership is tonight's setups.json map applied to every past day.
Prices are chained from each day's own previous-close field, and any day with a move beyond 25% is dropped (corporate actions).

Each session t (needs 63 back, 10 forward): gate-passers as in build_stalk.py; score them; outcomes over t+1..t+10:
  fired   = a close at or above the trigger in the top 30% of that day's range
  fwd10   = close[t+10] / close[t] - 1, and the same in excess of that day's median gate-passer
  early R = buy the close at t, stop at the last 3 days' low: exit at the stop if a low touches it, else at close[t+10]; gross, no costs
Compared: the day's top 12 by score (the list) vs the other gate-passers. Uncertainty: 10-session block bootstrap over days.
Market state by the share of liquid stocks above their 50-day average: 60+ rising, 40- falling, else choppy.
"""
import json, os, sys, random
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bhav_store as B

ROOT = Path(__file__).resolve().parents[2]
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
H, TOP_N = 10, 12

def rank_pct(x, mask):
    out = np.full(x.shape, np.nan); ok = mask & np.isfinite(x); v = x[ok]
    if v.size: out[ok] = (np.argsort(np.argsort(v)) + 1) / v.size
    return out

def spearman(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 8: return np.nan
    ra, rb = np.argsort(np.argsort(a[ok])), np.argsort(np.argsort(b[ok]))
    if ra.std() == 0 or rb.std() == 0: return np.nan
    return float(np.corrcoef(ra, rb)[0, 1])

def boot(vals_by_day, days, n=2000, block=H, seed=7):
    """mean and 90% interval of a per-day statistic, resampling blocks of consecutive days"""
    xs = np.array([vals_by_day[d] for d in days if d in vals_by_day and np.isfinite(vals_by_day[d])])
    if xs.size < block * 2: return None
    rnd = random.Random(seed); nb = int(np.ceil(xs.size / block)); means = []
    for _ in range(n):
        idx = []
        for _ in range(nb):
            s = rnd.randrange(0, xs.size - block + 1); idx.extend(range(s, s + block))
        means.append(xs[idx[:xs.size]].mean())
    lo, hi = np.percentile(means, [5, 95])
    return {"mean": round(float(xs.mean()), 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "days": int(xs.size)}

def main():
    ss = B.sessions(); dates = [d for d, _ in ss]; T = len(ss)
    th_map = {s: v.get("th") for s, v in json.loads((PUB / "setups.json").read_text(encoding="utf-8"))["stocks"].items()}
    syms, idx = [], {}
    raw = []
    for d, path in ss:
        day = {}
        for r in B.rows(path):
            if r.get("ser") not in ("EQ", "BE") or None in (r.get("o"), r.get("h"), r.get("l"), r.get("c"), r.get("prev")) or r["c"] <= 0 or r["prev"] <= 0: continue
            day[r["sym"]] = r
            if r["sym"] not in idx: idx[r["sym"]] = len(syms); syms.append(r["sym"])
        raw.append(day)
    N = len(syms)
    O, Hh, L, C, V, TO, RET = (np.full((T, N), np.nan) for _ in range(7))
    for t, day in enumerate(raw):
        for s, r in day.items():
            j = idx[s]; O[t, j], Hh[t, j], L[t, j], C[t, j] = r["o"], r["h"], r["l"], r["c"]; V[t, j] = r.get("v") or np.nan; TO[t, j] = r.get("turn") or np.nan; RET[t, j] = r["c"] / r["prev"] - 1
    del raw
    RET[np.abs(RET) > 0.25] = np.nan                              # corporate actions and bad prints
    # chained close: last raw close, walked backwards by each day's own return
    AC = np.full((T, N), np.nan); AC[-1] = C[-1]
    for t in range(T - 2, -1, -1):
        nxt = AC[t + 1] / (1 + RET[t + 1]); AC[t] = np.where(np.isfinite(nxt), nxt, C[t])
    F = AC / C; AO, AH, AL = O * F, Hh * F, L * F
    rng = (AH / AL - 1) * 100
    cir = np.where(AH > AL, (AC - AL) / (AH - AL), np.nan)        # close in range, 0-1
    lnc = np.log(AC)
    theme_ids = {}; th = np.array([theme_ids.setdefault(th_map.get(s) or "?", len(theme_ids)) for s in syms]); q_id = theme_ids.get("?", -1)
    rows_by_day, day_stats, state_of = {}, {}, {}
    mkt = np.nanmedian(RET, axis=1)
    for t in range(63, T - H):
        w20, w63 = slice(t - 19, t + 1), slice(t - 62, t + 1)
        liq = (np.nanmedian(TO[w20], axis=0) >= 500) & (np.isfinite(C[w20]).sum(axis=0) >= 15) & np.isfinite(AC[t]) & np.isfinite(AC[t - 62])
        if liq.sum() < 100: continue
        adr = np.nanmean(rng[w20], axis=0)
        ret63 = AC[t] / AC[t - 62] - 1; rs = rank_pct(ret63, liq) * 100
        ma50 = np.nanmean(AC[t - 49:t + 1], axis=0); breadth = 100 * np.nanmean((AC[t] > ma50)[liq])
        state_of[dates[t]] = "rising" if breadth >= 60 else "falling" if breadth <= 40 else "choppy"
        pivot = np.nanmax(AH[t - 20:t], axis=0)                   # prior 20-session high
        below = (pivot / AC[t] - 1) * 100 / adr
        k = 2 / 11; ema = AC[t - 30].copy()
        for u in range(t - 29, t + 1): ema = np.where(np.isfinite(AC[u]), k * AC[u] + (1 - k) * np.where(np.isfinite(ema), ema, AC[u]), ema)
        stretch = (AC[t] - ema) / (adr / 100 * AC[t])
        gate = liq & (rs >= 70) & (adr >= 2) & (adr <= 9) & (below > 0) & (below <= 3) & (stretch <= 1.5)
        if gate.sum() < TOP_N + 8: continue
        # tight
        coil = (np.nanmax(AH[t - 2:t + 1], axis=0) / np.nanmin(AL[t - 2:t + 1], axis=0) - 1) * 100 / adr
        r7 = rng[t - 6:t + 1]; nr7 = rng[t] <= np.nanmin(r7, axis=0); inside = (AH[t] <= AH[t - 1]) & (AL[t] >= AL[t - 1])
        p_tight = np.select([coil <= 0.8, coil <= 1.2, coil <= 1.6], [12, 8, 4], 0) + 4 * (nr7 | inside)
        # linear: four straightness measures, universe percentile
        x = np.arange(63) - 31.0; y = lnc[w63]; ym = np.nanmean(y, axis=0); sxx = (x ** 2).sum()
        slope = np.nansum((y - ym) * x[:, None], axis=0) / sxx; resid = y - ym - slope * x[:, None]
        r2 = 1 - np.nansum(resid ** 2, axis=0) / np.maximum(np.nansum((y - ym) ** 2, axis=0), 1e-12)
        clenow = (np.exp(slope * 250) - 1) * r2
        er = np.abs(AC[t] - AC[t - 15]) / np.nansum(np.abs(np.diff(AC[t - 15:t + 1], axis=0)), axis=0)
        upshare = np.nanmean((RET[w63] > 0).astype(float), axis=0)
        wick = np.nanmedian(np.where(AH[w20] > AL[w20], 1 - np.abs(AC[w20] - AO[w20]) / (AH[w20] - AL[w20]), np.nan), axis=0)
        lin = np.nanmean(np.vstack([rank_pct(clenow, liq), rank_pct(er, liq), rank_pct(upshare, liq), rank_pct(-wick, liq)]), axis=0)
        p_lin = np.round(20 * np.nan_to_num(lin))
        # quiet buying: five signs, top third of liquid stocks that day
        strong_c = ((cir[w20] >= 0.7) & (RET[w20] > 0)).sum(axis=0); weak_c = ((cir[w20] <= 0.3) & (RET[w20] < 0)).sum(axis=0); cpnet = (strong_c - weak_c).astype(float)
        upm = np.nanmean(np.where(RET[w20] > 0, RET[w20], np.nan), axis=0); dnm = -np.nanmean(np.where(RET[w20] < 0, RET[w20], np.nan), axis=0); asym = upm / dnm
        red_days = [u for u in range(max(1, t - 249), t + 1) if mkt[u] < -0.005][-20:]
        red = (np.nanmean(RET[red_days], axis=0) - np.mean(mkt[red_days])) * 100 if len(red_days) >= 5 else np.full(N, np.nan)
        pp = np.zeros(N)
        for u in range(t - 19, t + 1):
            dv = np.where(RET[u - 10:u] < 0, V[u - 10:u], np.nan); mx = np.nanmax(np.where(np.isfinite(dv), dv, -1), axis=0)
            pp += ((RET[u] > 0) & (V[u] > mx) & (mx > 0)).astype(float)
        dry = np.nanmedian(np.where(RET[t - 9:t + 1] < 0, V[t - 9:t + 1], np.nan), axis=0) / np.nanmedian(V[t - 49:t + 1], axis=0)
        def top3(v, top=True):
            xs = np.sort(v[liq & np.isfinite(v)]); cut = xs[int(xs.size * 2 / 3)] if top else xs[int(xs.size / 3)]
            return (v >= cut) if top else (v <= cut)
        with np.errstate(invalid="ignore"):
            signs = (top3(cpnet) & np.isfinite(cpnet)).astype(int) + (top3(asym) & np.isfinite(asym)) + (top3(red) & np.isfinite(red)) + ((pp >= max(1, np.sort(pp[liq])[int(liq.sum() * 2 / 3)]))) + (top3(dry, False) & np.isfinite(dry))
        p_quiet = 4 * signs
        # theme: quiet share in the top quarter of themes, group not moved more than the median stock in 10 sessions, strong share
        mv10 = AC[t] / AC[t - 10] - 1; mkt_mv = np.nanmedian(mv10[liq]); tq, tm, tsg = {}, {}, {}
        for g in np.unique(th[liq]):
            if g == q_id: continue
            m = liq & (th == g)
            if m.sum() < 5: continue
            tq[g] = (signs[m] >= 3).mean() * 100; tm[g] = np.nanmedian(mv10[m]); tsg[g] = (rs[m] >= 70).mean() * 100
        qhi = np.sort(list(tq.values()))[int(len(tq) * 0.75)] if tq else 0
        p_theme = np.zeros(N)
        for g in tq:
            hi = tq[g] >= qhi and (signs[liq & (th == g)] >= 3).sum() >= 2
            p_theme[th == g] = (9 if hi and tm[g] <= mkt_mv else 6 if hi else 0) + (6 if tsg[g] >= 50 else 3 if tsg[g] >= 30 else 0)
        p_strong = np.select([rs >= 90, rs >= 80], [25, 20], 12)
        score = p_strong + p_tight + p_lin + p_quiet + p_theme
        # outcomes over the next H sessions
        fwd = AC[t + H] / AC[t] - 1
        fut = slice(t + 1, t + H + 1)
        fired = np.nanmax(((AC[fut] >= pivot) & (cir[fut] >= 0.7)).astype(float), axis=0) > 0
        stop = np.nanmin(AL[t - 2:t + 1], axis=0); risk = AC[t] - stop
        hit = np.nanmin(AL[fut], axis=0) <= stop
        r_mult = np.where(risk > 0, np.where(hit, -1.0, (AC[t + H] - AC[t]) / risk), np.nan)
        # wider early stops, same rule: under the 10-day low; 1.5 normal days under the close
        alt = {}
        for nm, st in (("low10", np.nanmin(AL[t - 9:t + 1], axis=0)), ("adr15", AC[t] * (1 - 1.5 * adr / 100))):
            rk = AC[t] - st; ht = np.nanmin(AL[fut], axis=0) <= st
            alt[nm] = (ht, np.where(rk > 0, np.where(ht, -1.0, (AC[t + H] - AC[t]) / rk), np.nan), rk / AC[t] * 100)
        g = np.where(gate & np.isfinite(fwd))[0]
        if g.size < TOP_N + 8: continue
        order = g[np.argsort(-score[g], kind="stable")]; top, rest = order[:TOP_N], order[TOP_N:]
        med = np.nanmedian(fwd[g]); d = dates[t]
        # owner decision 12 Nov: test tightness only where it should matter: in a base (20-session range no deeper than the day's median
        # candidate, in normal days) and within one normal day under the trigger
        depth = (np.nanmax(AH[t - 19:t + 1], axis=0) / np.nanmin(AL[t - 19:t + 1], axis=0) - 1) * 100 / adr
        nb = g[(below[g] <= 1.0) & (depth[g] <= np.nanmedian(depth[g]))]
        tb = {"n": int(nb.size)}
        if nb.size >= 10:
            tg, ls = nb[coil[nb] <= 1.0], nb[coil[nb] > 1.0]
            tb.update({"ic_fired": spearman(-coil[nb], fired[nb].astype(float)), "ic_fwd": spearman(-coil[nb], fwd[nb])})
            if tg.size >= 3 and ls.size >= 3: tb.update({"fired_tight": float(fired[tg].mean()), "fired_loose": float(fired[ls].mean()), "fired_diff": float(fired[tg].mean() - fired[ls].mean()), "fwd_diff": float(np.nanmean(fwd[tg]) - np.nanmean(fwd[ls])), "n_tight": int(tg.size), "n_loose": int(ls.size)})
        day_stats[d] = {"n": int(g.size), "fired_top": float(fired[top].mean()), "fired_rest": float(fired[rest].mean()), "fired_diff": float(fired[top].mean() - fired[rest].mean()),
                        "exc_top": float(np.nanmean(fwd[top]) - med), "exc_rest": float(np.nanmean(fwd[rest]) - med), "fwd_top": float(np.nanmean(fwd[top])), "fwd_rest": float(np.nanmean(fwd[rest])),
                        "r_top": float(np.nanmean(r_mult[top])), "r_rest": float(np.nanmean(r_mult[rest])), "stop_top": float(hit[top].mean()), "stop_rest": float(hit[rest].mean()),
                        "risk3_pct": float(np.nanmedian((risk / AC[t] * 100)[top])), **{f"tb_{k}": v for k, v in tb.items()},
                        **{f"stop_{nm}": float(v[0][top].mean()) for nm, v in alt.items()}, **{f"r_{nm}": float(np.nanmean(v[1][top])) for nm, v in alt.items()}, **{f"risk_{nm}_pct": float(np.nanmedian(v[2][top])) for nm, v in alt.items()},
                        "ic_score": spearman(score[g], fwd[g]), "ic_strong": spearman(rs[g], fwd[g]), "ic_tight": spearman(-coil[g], fwd[g]), "ic_linear": spearman(lin[g], fwd[g]),
                        "ic_quiet": spearman(signs[g].astype(float), fwd[g]), "ic_theme": spearman(p_theme[g], fwd[g]),
                        "icf_score": spearman(score[g], fired[g].astype(float)), "icf_tight": spearman(-coil[g], fired[g].astype(float)), "icf_linear": spearman(lin[g], fired[g].astype(float)), "icf_quiet": spearman(signs[g].astype(float), fired[g].astype(float)), "icf_strong": spearman(rs[g], fired[g].astype(float)), "icf_theme": spearman(p_theme[g], fired[g].astype(float))}
    days = sorted(day_stats)
    def block(sel):
        ds = [d for d in days if sel(d)]
        out = {"days": len(ds)}
        if len(ds) < 2 * H: out["note"] = "fewer than 20 sessions: not summarised"; return out
        for k in ("risk3_pct", "stop_low10", "r_low10", "risk_low10_pct", "stop_adr15", "r_adr15", "risk_adr15_pct", "fired_top", "fired_rest", "fired_diff", "exc_top", "fwd_top", "fwd_rest", "r_top", "r_rest", "stop_top", "stop_rest", "ic_score", "ic_strong", "ic_tight", "ic_linear", "ic_quiet", "ic_theme", "icf_score", "icf_strong", "icf_tight", "icf_linear", "icf_quiet", "icf_theme"):
            out[k] = boot({d: day_stats[d][k] for d in ds}, ds)
        dfr = {d: day_stats[d]["r_top"] - day_stats[d]["r_rest"] for d in ds}; out["r_diff"] = boot(dfr, ds)
        out["tight_in_base"] = {k: boot({d: day_stats[d][f"tb_{k}"] for d in ds if f"tb_{k}" in day_stats[d]}, [d for d in ds if f"tb_{k}" in day_stats[d]]) for k in ("ic_fired", "ic_fwd", "fired_tight", "fired_loose", "fired_diff", "fwd_diff")}
        out["tight_in_base"]["median_names_a_day"] = float(np.median([day_stats[d]["tb_n"] for d in ds]))
        out["tight_in_base"]["rule"] = "candidates within one normal day under the trigger whose 20-session range is no deeper than the day's median candidate; tight = last 3 days span one normal day or less"
        return out
    doc = {"_meta": {"built_by": "web/tools/stalk_hindcast.py", "sessions_in_store": T, "first": dates[0], "last": dates[-1], "scored_days": len(days), "scored_from": days[0] if days else None, "scored_to": days[-1] if days else None,
                     "horizon_sessions": H, "list_size": TOP_N,
                     "replica_note": "Parts recomputed from NSE daily files; trigger = prior 20-session high (the nightly uses plan pivots); base-contracting points not replicated; theme map = tonight's, applied to the past; early R is gross of costs.",
                     "interval": "90% from a 10-session block bootstrap over days"},
           "states": {s: sum(1 for d in days if state_of[d] == s) for s in ("rising", "choppy", "falling")},
           "all": block(lambda d: True), "by_state": {s: block(lambda d, s=s: state_of[d] == s) for s in ("rising", "choppy", "falling")}}
    (DATA / "stalk_hindcast.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")
    def show(name, b):
        if "note" in b: print(f"{name:8} days {b['days']}: {b['note']}"); return
        f = lambda k, pct=True: (lambda x: "n/a" if x is None else (f"{100*x['mean']:+.1f}% [{100*x['lo']:+.1f},{100*x['hi']:+.1f}]" if pct else f"{x['mean']:+.3f} [{x['lo']:+.3f},{x['hi']:+.3f}]"))(b.get(k))
        print(f"{name:8} days {b['days']} | fired top {f('fired_top')} rest {f('fired_rest')} diff {f('fired_diff')} | excess10 top {f('exc_top')} | R top {f('r_top', False)} rest {f('r_rest', False)} diff {f('r_diff', False)} | stopped top {f('stop_top')} rest {f('stop_rest')}")
        print(f"         IC vs fwd10: score {f('ic_score', False)} strong {f('ic_strong', False)} tight {f('ic_tight', False)} linear {f('ic_linear', False)} quiet {f('ic_quiet', False)} theme {f('ic_theme', False)}")
        print(f"         stops (top 12): 3-day low {f('stop_top')} touched, risk {b['risk3_pct']['mean']:.1f}%, R {f('r_top', False)} | 10-day low {f('stop_low10')} risk {b['risk_low10_pct']['mean']:.1f}% R {f('r_low10', False)} | 1.5 normal days {f('stop_adr15')} risk {b['risk_adr15_pct']['mean']:.1f}% R {f('r_adr15', False)}")
        tb = b["tight_in_base"]; g2 = lambda k, pct=False: (lambda x: "n/a" if x is None else (f"{100*x['mean']:+.1f}% [{100*x['lo']:+.1f},{100*x['hi']:+.1f}]" if pct else f"{x['mean']:+.3f} [{x['lo']:+.3f},{x['hi']:+.3f}]"))(tb.get(k))
        print(f"         tight in a base near the trigger ({tb['median_names_a_day']:.0f} names a day): link with firing {g2('ic_fired')} with move {g2('ic_fwd')} | fired tight {g2('fired_tight', True)} loose {g2('fired_loose', True)} diff {g2('fired_diff', True)} | move diff {g2('fwd_diff', True)}")
        print(f"         IC vs fired: score {f('icf_score', False)} strong {f('icf_strong', False)} tight {f('icf_tight', False)} linear {f('icf_linear', False)} quiet {f('icf_quiet', False)} theme {f('icf_theme', False)}")
    print(doc["_meta"]["scored_from"], "->", doc["_meta"]["scored_to"], doc["_meta"]["scored_days"], "days", doc["states"])
    show("all", doc["all"])
    for s, b in doc["by_state"].items(): show(s, b)

if __name__ == "__main__":
    main()

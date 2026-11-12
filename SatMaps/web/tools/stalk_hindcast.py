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
from stalk_core import load_panel, score_day, TOP_N

ROOT = Path(__file__).resolve().parents[2]
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
H = 10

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
    P = load_panel(); dates, T, N = P.dates, P.T, P.N; AC, AL, AH, cir = P.AC, P.AL, P.AH, P.cir
    day_stats, state_of = {}, {}
    recent_top, recent_gate, fire_stats = [], [], {}     # last 5 sessions' listed names and candidates, for the fire study
    for t in range(63, T - H):
        S = score_day(P, t)
        if S is None: continue
        state_of[dates[t]] = S["state"]; gate, score, rs, adr, coil, lin, signs, pivot, below, p_theme = (S[k] for k in ("gate", "score", "rs", "adr", "coil", "lin", "signs", "pivot", "below", "p_theme"))
        # ---- fire study (12 Nov): what happens AFTER a strong close above the trigger, by where the name came from ----
        # fire = close at or above the prior 20-session high, in the top 30% of the day's range, liquid. Groups: listed in any of the
        # previous 5 sessions' top 12; a candidate (passed the gates) in those sessions but never listed; any other liquid stock.
        fire = S["liq"] & (AC[t] >= pivot) & (cir[t] >= 0.7) & np.isfinite(AC[t + H]) & np.isfinite(P.AO[t + 1])
        if recent_top:
            fw_c, fw_o = AC[t + H] / AC[t] - 1, AC[t + H] / P.AO[t + 1] - 1
            mc, mo = np.nanmean(fw_c[S["liq"]]), np.nanmean(fw_o[S["liq"]])   # average liquid stock
            st_f = AL[t]; rk = AC[t] - st_f; hit_f = np.nanmin(AL[t + 1:t + H + 1], axis=0) <= st_f
            r_f = np.where(rk > 0, np.where(hit_f, -1.0, (AC[t + H] - AC[t]) / rk), np.nan); gap = P.AO[t + 1] / AC[t] - 1
            listed = np.zeros(N, bool); cand = np.zeros(N, bool)
            for a_ in recent_top: listed[a_] = True
            for a_ in recent_gate: cand[a_] = True
            cand &= ~listed; fs = {}
            for nm, m in (("listed", fire & listed), ("candidate", fire & cand), ("other", fire & ~listed & ~cand)):
                fs[f"n_{nm}"] = int(m.sum())
                if m.sum() >= 1: fs.update({f"c_{nm}": float(np.nanmean(fw_c[m]) - mc), f"o_{nm}": float(np.nanmean(fw_o[m]) - mo), f"r_{nm}": float(np.nanmean(r_f[m])), f"hit_{nm}": float(hit_f[m].mean()), f"gap_{nm}": float(np.nanmean(gap[m])), f"risk_{nm}": float(np.nanmean((rk / AC[t])[m]))})
            fire_stats[dates[t]] = fs
        g0 = np.where(gate)[0]; recent_top.append(g0[np.argsort(-score[g0], kind="stable")][:TOP_N]); recent_gate.append(g0)
        recent_top, recent_gate = recent_top[-5:], recent_gate[-5:]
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
        med = np.nanmean(fwd[g]); d = dates[t]      # benchmark = the AVERAGE candidate (audit 12 Nov: the median understated it by about 0.5%)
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
    def fire_block(sel):
        ds = [d for d in sorted(fire_stats) if sel(d)]; out = {"days": len(ds)}
        for nm in ("listed", "candidate", "other"):
            out[nm] = {"fires": int(sum(fire_stats[d].get(f"n_{nm}", 0) for d in ds)), "days_with_a_fire": int(sum(1 for d in ds if fire_stats[d].get(f"n_{nm}", 0) > 0)),
                       **{k: boot({d: fire_stats[d][f"{k}_{nm}"] for d in ds if f"{k}_{nm}" in fire_stats[d]}, [d for d in ds if f"{k}_{nm}" in fire_stats[d]]) for k in ("c", "o", "r", "hit", "gap", "risk")}}
        return out
    doc = {"_meta": {"built_by": "web/tools/stalk_hindcast.py", "sessions_in_store": T, "first": dates[0], "last": dates[-1], "scored_days": len(days), "scored_from": days[0] if days else None, "scored_to": days[-1] if days else None,
                     "horizon_sessions": H, "list_size": TOP_N,
                     "replica_note": "Parts recomputed from NSE daily files; trigger = prior 20-session high (the nightly uses plan pivots); base-contracting points not replicated; theme map = tonight's, applied to the past; early R is gross of costs.",
                     "interval": "90% from a 10-session block bootstrap over days"},
           "states": {s: sum(1 for d in days if state_of[d] == s) for s in ("rising", "choppy", "falling")},
           "fires": {"rule": "fire = a close at or above the prior 20-session high in the top 30% of the day's range. listed = on the top 12 in any of the previous 5 sessions; candidate = passed the gates in those sessions, never listed; other = any other liquid stock. c / o = 10-session move over the median liquid stock from the fire close / from the next open; r = result in units of risk with the stop at the fire day's low (gross); hit = share that touched that stop; gap = next open vs the fire close; risk = fire close to the day's low.",
                     "all": fire_block(lambda d: True), **{s_: fire_block(lambda d, s_=s_: state_of.get(d) == s_) for s_ in ("rising", "choppy", "falling")}},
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
    pf = lambda x, pct=True: "n/a" if not x else (f"{100*x['mean']:+.2f}% [{100*x['lo']:+.2f},{100*x['hi']:+.2f}]" if pct else f"{x['mean']:+.3f} [{x['lo']:+.3f},{x['hi']:+.3f}]")
    for st_ in ("all", "rising", "choppy", "falling"):
        fb = doc["fires"][st_]
        for nm in ("listed", "candidate", "other"):
            x = fb[nm]; print(f"FIRE {st_:8} {nm:9} fires {x['fires']:5} on {x['days_with_a_fire']:3} days | from close {pf(x['c'])} | next open {pf(x['o'])} | gap {pf(x['gap'])} | stop touched {pf(x['hit'])} risk {pf(x['risk'])} | R {pf(x['r'], False)}")
    print(doc["_meta"]["scored_from"], "->", doc["_meta"]["scored_to"], doc["_meta"]["scored_days"], "days", doc["states"])
    show("all", doc["all"])
    for s, b in doc["by_state"].items(): show(s, b)

if __name__ == "__main__":
    main()

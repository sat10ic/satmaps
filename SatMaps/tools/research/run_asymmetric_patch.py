#!/usr/bin/env python3
"""Runs the owner-supplied web/tools/asymmetric_movers_patch.py (12 Nov 2026) as written on NSE daily files.
The patch's own functions are called unchanged: filter_goldilocks_ignitions (Engine A), filter_stealth_near_high (Engine B),
simulate_asymmetric_mover_trade (velocity harvest, squat and time stop, 0.40% round-trip cost), score_trait_bins_asymmetric.
This adapter only builds the columns they expect from the same panel the other studies use, and adds a CONTROL: on each signal
day, up to 25 random liquid stocks are run through the same simulator with the same settings, so "edge" means "better than a
random liquid stock traded the same way on the same day". No catalyst column exists in the cloud copy (has_catalyst absent).
One audit variant: the patch's strong-start entry rejects a trade when the WHOLE second day's low is under the signal midpoint,
which is not known when the price crosses the signal high; STRONG_NOPEEK enters on the same cross without that rejection.
Engine B: the patch ranks rows but does not say how many to take; top 4 a day by its score, a name not re-entered within 10 sessions.
"""
import json, random, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
from stalk_core import load_panel, score_day, DATA
import asymmetric_movers_patch as AP
TYPES = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]

def boot(xs, n=2000, block=5, seed=8):
    xs = np.array([x for x in xs if np.isfinite(x)])
    if xs.size < 12: return None
    rnd = random.Random(seed); nb = int(np.ceil(xs.size / block)); ms = []
    for _ in range(n):
        idx = []
        for _ in range(nb): s = rnd.randrange(0, max(1, xs.size - block + 1)); idx.extend(range(s, min(xs.size, s + block)))
        ms.append(xs[idx[:xs.size]].mean())
    lo, hi = np.percentile(ms, [5, 95]); return {"mean": round(float(xs.mean()), 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "days": int(xs.size)}

def main():
    P = load_panel(); T, N = P.T, P.N; AC, AH, AL, AO, C, V, RET, cir, DQ = P.AC, P.AH, P.AL, P.AO, P.C, P.V, P.RET, P.cir, P.DQ
    lDQ = np.log(np.where(DQ > 0, DQ, np.nan)); first = np.array([np.argmax(np.isfinite(C[:, j])) if np.isfinite(C[:, j]).any() else T for j in range(N)])
    rowsA, rowsB, liq_of, state_of, adr_of = [], [], {}, {}, {}; prevS = None
    for t in range(126, T - 12):
        S = score_day(P, t)
        if S is None or prevS is None: prevS = S; continue
        B = prevS; adr = S["adr"]; liq_of[t] = np.where(S["liq"] & np.isfinite(AO[t + 1]) & np.isfinite(AC[t + 10]))[0]; state_of[t] = S["state"]; adr_of[t] = adr
        with np.errstate(all="ignore"):
            vx = V[t] / np.nanmedian(V[t - 50:t], axis=0); dz = (lDQ[t] - np.nanmean(lDQ[t - 20:t], axis=0)) / np.nanstd(lDQ[t - 20:t], axis=0)
            zs = np.stack([(lDQ[u] - np.nanmean(lDQ[u - 20:u], axis=0)) / np.nanstd(lDQ[u - 20:u], axis=0) for u in range(t - 9, t + 1)]); acc = ((zs > 1) & (RET[t - 9:t + 1] > 0)).sum(axis=0)
        r5 = AC[t] / AC[t - 5] - 1; mk5 = np.nanmedian(r5[S["liq"]]); th5 = np.full(N, np.nan); thh = np.zeros(N)
        for g in np.unique(P.th[S["liq"]]):
            if g == P.q_id: continue
            m = S["liq"] & (P.th == g)
            if m.sum() >= 4: th5[m] = (np.nanmedian(r5[m]) - mk5) * 100; thh[m] = (RET[t][m] >= 0.05).sum()
        peers = thh - (RET[t] >= 0.05)
        fhb = (AC[t - 1] / np.nanmax(AH[t - 120:t], axis=0) - 1) * 100; r20b = (AC[t - 1] / AC[t - 21] - 1) * 100; young = (t - 1 - first) <= 120
        tyB = np.where(young, 0, np.where((fhb <= -30) & (B["rs"] < 50), 1, np.where((r20b >= 20) | ((B["rs"] >= 90) & (B["below"] <= 0)), 2, np.where((B["rs"] >= 70) & (B["below"] > 0) & (B["below"] <= 3), 3, np.where((B["rs"] >= 70) & (B["below"] > 3), 4, 5)))))
        for j in np.where(S["liq"] & (RET[t] >= 0.05))[0]:       # Engine A candidates: any liquid stock up 5%+ (the patch applies its own bands); type judged the evening before
            rowsA.append({"date": P.dates[t], "t": t, "j": int(j), "sym": P.syms[j], "market_state": S["state"], "other_5pct_days_10d": int((RET[t - 10:t, j] >= 0.05).sum()), "day_ret_pct": float(RET[t, j] * 100), "vol_vs_med50": float(vx[j]), "deliv_z_20d": float(dz[j]),
                          "dcr": float(cir[t, j]), "open_share_of_move": float((AO[t, j] / AC[t - 1, j] - 1) / RET[t, j]), "ret_5d_prior_pct": float((AC[t - 1, j] / AC[t - 6, j] - 1) * 100), "adr_pct": float(adr[j]), "theme_peers_up_5pct": float(peers[j]), "stock_type": TYPES[int(tyB[j])]})
        fh = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100; r20 = (AC[t] / AC[t - 20] - 1) * 100; youngT = (t - first) <= 120
        nh = S["liq"] & ~youngT & ~((fh <= -30) & (S["rs"] < 50)) & ~((r20 >= 20) | ((S["rs"] >= 90) & (S["below"] <= 0))) & (S["rs"] >= 70) & (S["below"] > 0) & (S["below"] <= 3)
        for j in np.where(nh)[0]:                                 # Engine B candidates: Near high tonight
            rowsB.append({"date": P.dates[t], "t": t, "j": int(j), "sym": P.syms[j], "market_state": S["state"], "stock_type": "NEAR_HIGH", "heavy_deliv_up_closes_10d": int(acc[j]), "adr_pct": float(adr[j]), "dist_20d_high_norm": float(S["below"][j]),
                          "ret_5d_prior_pct": float(r5[j] * 100), "theme_peers_up_5pct": float(thh[j]), "theme_5d_rel_pct": float(th5[j]) if np.isfinite(th5[j]) else 0.0})
        prevS = S
    dfA, dfB = pd.DataFrame(rowsA), pd.DataFrame(rowsB)
    A = AP.filter_goldilocks_ignitions(dfA); Bf = AP.filter_stealth_near_high(dfB)
    # Engine B: top 4 a day by the patch's score, no re-entry within 10 sessions
    keep, last = [], {}
    for d, g in Bf.groupby("date", sort=True):
        n = 0
        for _, r in g.iterrows():
            if n >= 4: break
            if r["j"] in last and r["t"] - last[r["j"]] <= 10: continue
            last[r["j"]] = r["t"]; keep.append(r); n += 1
    Bsel = pd.DataFrame(keep)
    def frame(t, j):
        sl = slice(t, t + 12); df = pd.DataFrame({"open": AO[sl, j], "high": AH[sl, j], "low": AL[sl, j], "close": AC[sl, j]})
        return None if df.isna().any().any() else df
    def sim(t, j, adr, strong):
        df = frame(t, j)
        if df is None: return None
        if strong == "NOPEEK":                                   # same cross-the-high entry, without rejecting on the full day's low
            t1 = df.iloc[1]; s = df.iloc[0]
            if (t1["open"] / s["close"] - 1) > 0.045 or t1["high"] < s["high"]: return None
            df = df.copy(); df.loc[0, "low"] = -1e9              # midpoint becomes unreachable, so the patch's low test always passes
            return AP.simulate_asymmetric_mover_trade(df, 0, adr, require_day2_strong_start=True)
        return AP.simulate_asymmetric_mover_trade(df, 0, adr, require_day2_strong_start=bool(strong))
    rnd = random.Random(21); ctrl_cache = {}
    def control(t, strong):
        key = (t, strong)
        if key not in ctrl_cache:
            js = list(liq_of[t]); rnd.shuffle(js); out = []
            for j in js[:60]:
                r = sim(t, j, float(adr_of[t][j]), strong)
                if r: out.append(r)
                if len(out) >= 25: break
            ctrl_cache[key] = out
        return ctrl_cache[key]
    def evaluate(sel, name):
        res = {}
        for mode, lab in ((False, "NEXT_OPEN (with the patch's day-1 squat cut)"), (True, "STRONG_START as written"), ("NOPEEK", "STRONG_NOPEEK")):
            tr = []; by = {}; cb = {}
            for _, r in sel.iterrows():
                o = sim(int(r["t"]), int(r["j"]), float(r["adr_pct"]), mode)
                if not o: continue
                tr.append({**o, "t": int(r["t"]), "sym": r["sym"], "state": r["market_state"]}); by.setdefault(int(r["t"]), []).append(o["gross_ret_pct"])
            for t in by:
                c = control(t, mode); cb[t] = float(np.mean([x["gross_ret_pct"] for x in c])) if c else np.nan
            if not tr: res[lab] = {"trades": 0}; continue
            g = np.array([x["gross_ret_pct"] for x in tr]); n_ = np.array([x["net_ret_pct"] for x in tr]); days = sorted(by)
            call = [x["gross_ret_pct"] for t in days for x in control(t, mode)]
            half = days[int(len(days) * 0.6)] if len(days) > 4 else None
            res[lab] = {"signals": int(len(sel)), "trades": len(tr), "stocks": len({x["sym"] for x in tr}), "days": len(days), "gross_mean_pct": round(float(g.mean()), 2), "net_mean_pct": round(float(n_.mean()), 2), "median_gross_pct": round(float(np.median(g)), 2), "win_pct": round(100 * float((g > 0).mean()), 1),
                        "avg_win_pct": round(float(g[g > 0].mean()), 2) if (g > 0).any() else None, "avg_loss_pct": round(float(g[g <= 0].mean()), 2) if (g <= 0).any() else None, "harvested_pct": round(100 * float(np.mean([x["harvested_fast_target"] for x in tr])), 1),
                        "lost_5pct_or_more_pct": round(100 * float((g <= -5).mean()), 1), "control_gross_mean_pct": round(float(np.mean(call)), 2) if call else None, "control_harvested_pct": round(100 * float(np.mean([x["harvested_fast_target"] for t in days for x in control(t, mode)])), 1) if call else None,
                        "excess_over_control": boot([float(np.mean(by[t])) - cb[t] for t in days]), "early_excess_pct": round(float(np.mean([np.mean(by[t]) - cb[t] for t in days if half and t < half])), 2) if half else None, "late_excess_pct": round(float(np.mean([np.mean(by[t]) - cb[t] for t in days if half and t >= half])), 2) if half else None,
                        "by_state_gross": {s: round(float(np.mean([x["gross_ret_pct"] for x in tr if x["state"] == s])), 2) for s in ("rising", "choppy") if any(x["state"] == s for x in tr)}}
        return res
    drivers = {"group thrust": int((A["theme_peers_up_5pct"] >= 2).sum()), "quiet in rising": int(((A["stock_type"] == "QUIET") & (A["market_state"] == "rising")).sum())}
    out = {"_meta": {"built_by": "tools/research/run_asymmetric_patch.py", "patch": "web/tools/asymmetric_movers_patch.py (owner-supplied, unchanged)", "first": P.dates[126], "last_signal": P.dates[T - 13], "sessions": T - 12 - 126, "candidates_engine_a": int(len(dfA)), "candidates_engine_b": int(len(dfB)),
                     "note": "control = up to 25 random liquid stocks a signal day through the same simulator; gross and net are the patch's own (net = gross - 0.40%); no catalyst data"},
           "engine_a": {"passed_filter": int(len(A)), "a_day": round(len(A) / (T - 12 - 126), 2), "drivers": drivers, **evaluate(A, "A")}, "engine_b": {"passed_filter": int(len(Bf)), "taken": int(len(Bsel)), **evaluate(Bsel, "B")},
           "all_5pct_days": evaluate(dfA.sample(n=min(3000, len(dfA)), random_state=5), "ALL")}
    (DATA / "asymmetric_patch_run.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pf = lambda x: "too few days" if not x else f"{x['mean']:+.2f}% [{x['lo']:+.2f},{x['hi']:+.2f}]"
    print(out["_meta"]["first"], "->", out["_meta"]["last_signal"], "| Engine A passed", out["engine_a"]["passed_filter"], f"({out['engine_a']['a_day']}/day)", drivers, "| Engine B passed", out["engine_b"]["passed_filter"], "taken", out["engine_b"]["taken"])
    for nm in ("engine_a", "engine_b", "all_5pct_days"):
        for lab, v in out[nm].items():
            if not isinstance(v, dict) or "trades" not in v: continue
            if v["trades"] == 0: print(f"{nm:14} {lab:46} no trades"); continue
            print(f"{nm:14} {lab:46} n {v['trades']:4} ({v['stocks']} stk) gross {v['gross_mean_pct']:+.2f}% net {v['net_mean_pct']:+.2f}% med {v['median_gross_pct']:+.2f}% win {v['win_pct']}% W {v['avg_win_pct']} L {v['avg_loss_pct']} harvested {v['harvested_pct']}% lost5+ {v['lost_5pct_or_more_pct']}% | control {v['control_gross_mean_pct']}% (harv {v['control_harvested_pct']}%) | excess {pf(v['excess_over_control'])} early {v['early_excess_pct']} late {v['late_excess_pct']} | {v['by_state_gross']}")

if __name__ == "__main__":
    main()

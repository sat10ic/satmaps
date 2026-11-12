#!/usr/bin/env python3
"""Entry sets x exits (12 Nov 2026). Two asks from the owner: (1) test the "contraction above AVWAP" setup with a trailing exit;
(2) test the rules proposed in a critique of the high-movers study: an anti-crash gate, "Engine A" (a moderate first ignition with
group thrust), "Engine B" (near high with heavy-delivery up-closes), a strong-start entry, and a "velocity harvest" exit, on the
argument that the fixed 10-session hold hid the edge.

ENTRY SETS (signal known at the close of day t; first qualifying day only, a name cannot re-enter within 10 sessions):
  AVWAP        all four rules + range-expansion trigger (avwap_contraction_replay.py)
  AVWAP_TIGHT  the same with the last 5 sessions inside 1.2 normal days
  IGN          every ignition: up 5%+, volume 2x+, close in the top 30% of the range (winners_dayone.py)
  GATED        ignitions passing the anti-crash gate: not a falling market, up 15% or less in the prior 5 sessions, day move 10% or
               less, volume 8x or less, delivery z 3 or less, fewer than 2 other 5%+ days in the prior 10 sessions
  A_CORE       gated + stock Quiet or Near high the evening before + no 5%+ day in the prior 10 + day move 5-9% + volume 2-5x
  A_GROUP      A_CORE + at least 2 other members of its theme up 5%+ that day
  A_FULL       A_GROUP + close in the top 5-15% band (0.85-0.95) + 40-70% of the move made at the open + delivery z 1 to 2.5
  ENGINE_B     Near high (strength 70+, within 3 normal days under the 20-session high), 4+ up-closes on heavy delivery in 10
               sessions, normal day 4-6.5%, theme's 5-session move above the market's; not a falling market
ENTRIES: NEXT_OPEN; STRONG_START (enter at the close of t+1 only if that close is above day t's high and its low held day t's midpoint).
EXITS (all with an initial stop: AVWAP sets = the coil's low; ignition sets = the signal day's midpoint; ENGINE_B = 1.5 normal days):
  HOLD10     close of the 10th session, no stop (the earlier studies' exit)
  STOP10     initial stop, else close of the 10th session
  HARVEST    sell half at +12%; time stop at the close of day 3 if the gain is under 1 normal day; the rest trails under the lower
             low of the prior 2 sessions; 20 sessions at most
  TRAIL3     initial stop, then the stop ratchets up under the lowest low of the prior 3 sessions; 40 sessions at most
  EMA10      initial stop, then out on the first close under the 10-day average from day 4; 40 sessions at most
Each trade is compared with the average liquid stock from the same entry to the same exit. Before costs. Trades need 40 sessions of
data after entry, so every exit sees the same trades. Early / late = first 60% / last 40% of sessions: NOT a clean out-of-sample
test for the critique's rules, which were chosen from tables covering the whole period.
"""
import json, random, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
from stalk_core import load_panel, score_day, DATA
MAXH = 40

def boot(xs, n=2000, block=5, seed=6):
    xs = np.array([x for x in xs if np.isfinite(x)])
    if xs.size < 12: return None
    rnd = random.Random(seed); nb = int(np.ceil(xs.size / block)); ms = []
    for _ in range(n):
        idx = []
        for _ in range(nb): s = rnd.randrange(0, max(1, xs.size - block + 1)); idx.extend(range(s, min(xs.size, s + block)))
        ms.append(xs[idx[:xs.size]].mean())
    lo, hi = np.percentile(ms, [5, 95]); return {"mean": round(float(xs.mean()), 5), "lo": round(float(lo), 5), "hi": round(float(hi), 5), "days": int(xs.size)}

def main():
    P = load_panel(); T, N = P.T, P.N; AC, AH, AL, AO, C, V, RET, cir, rng, AV, DQ = P.AC, P.AH, P.AL, P.AO, P.C, P.V, P.RET, P.cir, P.rng, P.AV, P.DQ
    AVa = AV * (AC / C); lDQ = np.log(np.where(DQ > 0, DQ, np.nan))
    k = 2 / 11; E10 = np.full((T, N), np.nan); e = np.full(N, np.nan)
    for t in range(T): e = np.where(np.isfinite(AC[t]), np.where(np.isfinite(e), k * AC[t] + (1 - k) * e, AC[t]), e); E10[t] = e
    first = np.array([np.argmax(np.isfinite(C[:, j])) if np.isfinite(C[:, j]).any() else T for j in range(N)])
    sig = []; prevS = None; last_in = {}
    def add(name, t, j, stop, adr, state, liq):
        key = (name, j)
        if key in last_in and t - last_in[key] <= 10: last_in[key] = t; return
        last_in[key] = t; sig.append({"set": name, "t": t, "j": int(j), "stop": float(stop), "adr": float(adr), "state": state})
    liq_of = {}
    for t in range(126, T - MAXH - 2):
        S = score_day(P, t)
        if S is None or prevS is None: prevS = S; continue
        B = prevS; adr = S["adr"]; liq_of[t] = S["liq"]
        with np.errstate(all="ignore"):
            vx = V[t] / np.nanmedian(V[t - 50:t], axis=0); dz = (lDQ[t] - np.nanmean(lDQ[t - 20:t], axis=0)) / np.nanstd(lDQ[t - 20:t], axis=0)
            zs = np.stack([(lDQ[u] - np.nanmean(lDQ[u - 20:u], axis=0)) / np.nanstd(lDQ[u - 20:u], axis=0) for u in range(t - 9, t + 1)]); acc = ((zs > 1) & (RET[t - 9:t + 1] > 0)).sum(axis=0)
        r5 = AC[t] / AC[t - 5] - 1; mk5 = np.nanmedian(r5[S["liq"]]); th5 = np.full(N, np.nan); thh = np.zeros(N)
        for g in np.unique(P.th[S["liq"]]):
            if g == P.q_id: continue
            m = S["liq"] & (P.th == g)
            if m.sum() >= 4: th5[m] = (np.nanmedian(r5[m]) - mk5) * 100; thh[m] = (RET[t][m] >= 0.05).sum()
        thh_other = thh - (RET[t] >= 0.05)
        fhb = (AC[t - 1] / np.nanmax(AH[t - 120:t], axis=0) - 1) * 100; r20b = (AC[t - 1] / AC[t - 21] - 1) * 100; young = (t - 1 - first) <= 120
        ty = np.where(young, 0, np.where((fhb <= -30) & (B["rs"] < 50), 1, np.where((r20b >= 20) | ((B["rs"] >= 90) & (B["below"] <= 0)), 2, np.where((B["rs"] >= 70) & (B["below"] > 0) & (B["below"] <= 3), 3, np.where((B["rs"] >= 70) & (B["below"] > 3), 4, 5)))))
        mid = (AH[t] + AL[t]) / 2; prior5 = (RET[t - 10:t] >= 0.05).sum(axis=0); ret5b = AC[t - 1] / AC[t - 6] - 1; gshare = (AO[t] / AC[t - 1] - 1) / RET[t]
        ign = S["liq"] & (RET[t] >= 0.05) & (vx >= 2) & (cir[t] >= 0.7)
        gated = ign & (S["state"] != "falling") & (ret5b <= 0.15) & (RET[t] <= 0.10) & (vx <= 8) & ~(dz > 3) & (prior5 < 2)
        a_core = gated & ((ty == 5) | (ty == 3)) & (prior5 == 0) & (RET[t] <= 0.09) & (vx <= 5)
        a_group = a_core & (thh_other >= 2)
        a_full = a_group & (cir[t] >= 0.85) & (cir[t] <= 0.95) & (gshare >= 0.4) & (gshare <= 0.7) & (dz >= 1) & (dz <= 2.5)
        for name, m in (("IGN", ign), ("GATED", gated), ("A_CORE", a_core), ("A_GROUP", a_group), ("A_FULL", a_full)):
            for j in np.where(m)[0]: add(name, t, j, mid[j], adr[j], S["state"], None)
        eb = S["liq"] & (S["rs"] >= 70) & (S["below"] > 0) & (S["below"] <= 3) & (acc >= 4) & (adr >= 4) & (adr <= 6.5) & (th5 > 0) & (S["state"] != "falling")
        for j in np.where(eb)[0]: add("ENGINE_B", t, j, AC[t, j] * (1 - 1.5 * adr[j] / 100), adr[j], S["state"], None)
        # AVWAP setup
        hi5 = np.nanmax(AH[t - 5:t], axis=0); trig = S["liq"] & (RET[t] >= 0.04) & (AC[t] > hi5) & (cir[t] >= 0.6) & (vx >= 1.5)
        for j in np.where(trig)[0]:
            w = AH[t - 60:t, j]
            if not np.isfinite(w).any(): continue
            idx = t - 60 + int(np.nanargmax(w)); L = t - idx; hh = AH[idx, j]; lowp = np.nanmin(AL[max(0, idx - 30):idx + 1, j])
            if not (lowp > 0 and hh / lowp - 1 >= 0.30 and 12 <= L <= 45): continue
            if (hh - np.nanmin(AL[idx + 1:t, j])) / hh > 0.25: continue
            vv = V[idx:t, j]; pv = AVa[idx:t, j] * vv
            if not np.isfinite(pv).any(): continue
            avwap = np.nansum(pv) / np.nansum(vv[np.isfinite(pv)]); span5 = (np.nanmax(AH[t - 5:t, j]) / np.nanmin(AL[t - 5:t, j]) - 1) * 100 / adr[j]
            if not np.all(AC[t - 5:t, j] >= avwap) or span5 > 2.0: continue
            cl = float(np.nanmin(AL[t - 5:t, j])); add("AVWAP", t, j, cl, adr[j], S["state"], None)
            if span5 <= 1.2: add("AVWAP_TIGHT", t, j, cl, adr[j], S["state"], None)
        prevS = S
    def run_exit(j, e, entry, stop0, adr, mode):
        """returns (trade return, exit session index). e = entry session (fill at `entry` on that session)."""
        if mode == "HOLD10": return AC[e + 9, j] / entry - 1, e + 9
        stop = stop0; half = False; got = 0.0; start = e if entry == AO[e, j] else e + 1          # a close entry cannot be stopped the same day
        last = e + (9 if mode == "STOP10" else 19 if mode == "HARVEST" else MAXH - 1)
        for u in range(start, last + 1):
            o, h, l, c = AO[u, j], AH[u, j], AL[u, j], AC[u, j]
            if not np.isfinite(c): continue
            if mode == "TRAIL3" and u >= e + 2: stop = max(stop, np.nanmin(AL[u - 3:u, j]))
            if mode == "HARVEST" and u >= e + 2: stop = max(stop, np.nanmin(AL[u - 2:u, j]))
            if np.isfinite(o) and o <= stop: px = o; return (0.5 * got + 0.5 * (px / entry - 1)) if half else px / entry - 1, u
            if l <= stop: return (0.5 * got + 0.5 * (stop / entry - 1)) if half else stop / entry - 1, u
            if mode == "HARVEST":
                tgt = entry * 1.12
                if not half and h >= tgt: half = True; got = max(o, tgt) / entry - 1 if np.isfinite(o) else 0.12
                if u == e + 2 and not half and c / entry - 1 < adr / 100: return c / entry - 1, u
            if mode == "EMA10" and u >= e + 3 and c < E10[u, j]: return c / entry - 1, u
        c = AC[last, j]; return (0.5 * got + 0.5 * (c / entry - 1)) if half else c / entry - 1, last
    EXITS = ["HOLD10", "STOP10", "HARVEST", "TRAIL3", "EMA10"]; res = {}
    days_all = sorted({s["t"] for s in sig}); cut = days_all[int(len(days_all) * 0.6)]
    for s in sig:
        t, j = s["t"], s["j"]
        if not np.isfinite(RET[t + 1:t + MAXH + 2, j]).all(): continue
        liq = liq_of[t] & np.isfinite(AO[t + 1]) & np.isfinite(AC[t + MAXH + 1])
        entries = [("NEXT_OPEN", t + 1, AO[t + 1, j])]
        if AC[t + 1, j] > AH[t, j] and AL[t + 1, j] >= (AH[t, j] + AL[t, j]) / 2: entries.append(("STRONG_START", t + 1, AC[t + 1, j]))
        for en, e, px in entries:
            if not np.isfinite(px): continue
            for ex in EXITS:
                r, x = run_exit(j, e, px, s["stop"], s["adr"], ex)
                base_px = AO[e] if en == "NEXT_OPEN" else AC[e]
                bench = float(np.nanmean((AC[x] / base_px - 1)[liq]))
                res.setdefault((s["set"], en, ex), []).append({"t": t, "j": j, "r": float(r), "x": float(r - bench), "hold": x - e + 1, "state": s["state"], "late": t >= cut})
    out = {"_meta": {"built_by": "tools/research/asymmetry_engines.py", "first": P.dates[126], "last_signal": P.dates[T - MAXH - 3], "split_at": P.dates[cut], "signals": {k: sum(1 for s in sig if s["set"] == k) for k in sorted({s["set"] for s in sig})},
                     "note": "excess = trade return minus the average liquid stock from the same entry to the same exit; before costs; the critique's rules were chosen from full-period tables, so early / late is not a clean out-of-sample test"}, "results": []}
    def summ(tr):
        by = {}
        for q in tr: by.setdefault(q["t"], []).append(q)
        r = np.array([q["r"] for q in tr]); x = np.array([q["x"] for q in tr])
        return {"trades": len(tr), "stocks": len({q["j"] for q in tr}), "days": len(by), "excess": boot([float(np.mean([q["x"] for q in v])) for _, v in sorted(by.items())]), "mean_excess_pct": round(100 * float(x.mean()), 2), "median_excess_pct": round(100 * float(np.median(x)), 2),
                "raw_mean_pct": round(100 * float(r.mean()), 2), "win_pct": round(100 * float((r > 0).mean()), 1), "avg_win_pct": round(100 * float(r[r > 0].mean()), 2) if (r > 0).any() else None, "avg_loss_pct": round(100 * float(r[r <= 0].mean()), 2) if (r <= 0).any() else None,
                "lost_10pct_or_more_pct": round(100 * float((r <= -0.10).mean()), 1), "gained_15pct_or_more_pct": round(100 * float((r >= 0.15).mean()), 1), "avg_hold": round(float(np.mean([q["hold"] for q in tr])), 1)}
    for (st, en, ex), tr in sorted(res.items()):
        row = {"set": st, "entry": en, "exit": ex, **summ(tr)}
        for nm, sel in (("early", lambda q: not q["late"]), ("late", lambda q: q["late"]), ("rising", lambda q: q["state"] == "rising"), ("choppy", lambda q: q["state"] == "choppy")):
            sub = [q for q in tr if sel(q)]; row[nm] = None if len(sub) < 8 else {"trades": len(sub), "mean_excess_pct": round(100 * float(np.mean([q["x"] for q in sub])), 2), "lost_10pct_or_more_pct": round(100 * float(np.mean([q["r"] <= -0.10 for q in sub])), 1)}
        out["results"].append(row)
    (DATA / "asymmetry_engines.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    pf = lambda x: "too few days" if not x else f"{100*x['mean']:+.2f}% [{100*x['lo']:+.2f},{100*x['hi']:+.2f}]"
    print(out["_meta"]["first"], "->", out["_meta"]["last_signal"], "split", out["_meta"]["split_at"], out["_meta"]["signals"])
    for r in out["results"]:
        el = lambda k: "-" if not r[k] else f"{r[k]['mean_excess_pct']:+.1f}%/{r[k]['trades']}"
        print(f"{r['set']:11} {r['entry']:12} {r['exit']:7} n {r['trades']:4} ({r['stocks']} stk) excess {pf(r['excess'])} med {r['median_excess_pct']:+.2f}% | raw {r['raw_mean_pct']:+.2f}% win {r['win_pct']}% W {r['avg_win_pct']} L {r['avg_loss_pct']} | -10% {r['lost_10pct_or_more_pct']}% +15% {r['gained_15pct_or_more_pct']}% hold {r['avg_hold']} | early {el('early')} late {el('late')} rising {el('rising')} choppy {el('choppy')}")

if __name__ == "__main__":
    main()

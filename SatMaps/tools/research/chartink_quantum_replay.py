#!/usr/bin/env python3
"""Replay of the Chartink scan "Quantum Fresh Stage 2 BO by Wealytics" (clause pasted by the owner, 12 Nov 2026) on NSE daily files.

The clause is four blocks joined by OR. Each is replayed alone and together:
  A weekly stage-2 cross : weekly close > 30-week EMA > 40-week EMA; the 10-week EMA was at or under the 30-week six weeks ago and
                           at or above it one week ago; turnover (close x 20-day average volume) above Rs 10 Cr
  B burst day            : up more than 4.5% (under 20%), volume above yesterday's and above twice its 20-day average, above the
                           200-day average, turnover (50-day) above Rs 10 Cr
  C trend + up-close     : close > 50-day EMA > 150-day EMA, 150-day EMA above its level 20 days ago, close above yesterday's high,
                           volume above 1.5x its 20-day average, turnover above Rs 10 Cr
  D leader state         : stacked 20/50/150/200-day EMAs, 5-day EMA up 15% / 30% / 50% on 63 / 126 / 252 days ago with a weighted
                           score above 0.35, within 10% of the 250-day high, 20-day volume EMA above the 100-day, up 5% in 20 days
                           and 10% in 63 days, turnover above Rs 10 Cr (its last two conditions are always true and are dropped)
Not replicated: "market cap > 1" (no market-cap data; it excludes nothing liquid). Weekly bars are built from daily closes with the
running week as the latest bar. Prices are chained from each day's previous-close field; days moving more than 25% are dropped.
Outcome for a hit on day t: 10-session move in excess of that day's median liquid stock (turnover above Rs 10 Cr), entered at the
close of t and, separately, at the next session's open (a scan read after the close can only be bought there).
Also: hits a day, and the share of today's hits that were hits yesterday (how "fresh" the list is).
Usage: BHAV=<folder> python tools/research/chartink_quantum_replay.py
"""
import json, sys, random
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
import bhav_store as B
H = 10

def ema(x, n):
    k = 2 / (n + 1); out = np.full(x.shape, np.nan); e = np.full(x.shape[1], np.nan)
    for t in range(x.shape[0]):
        v = x[t]; e = np.where(np.isfinite(v), np.where(np.isfinite(e), k * v + (1 - k) * e, v), e); out[t] = e
    return out
def sma(x, n):
    c = np.nancumsum(np.where(np.isfinite(x), x, 0), axis=0); cnt = np.cumsum(np.isfinite(x), axis=0)
    out = np.full(x.shape, np.nan); out[n - 1:] = (c[n - 1:] - np.vstack([np.zeros((1, x.shape[1])), c[:-n]])) / np.maximum(cnt[n - 1:] - np.vstack([np.zeros((1, x.shape[1])), cnt[:-n]]), 1)
    full = np.full(x.shape, False); full[n - 1:] = (cnt[n - 1:] - np.vstack([np.zeros((1, x.shape[1])), cnt[:-n]])) >= n * 0.9
    return np.where(full, out, np.nan)
def boot(xs, n=2000, block=H, seed=11):
    xs = np.array([x for x in xs if np.isfinite(x)])
    if xs.size < 2 * block: return None
    rnd = random.Random(seed); nb = int(np.ceil(xs.size / block)); ms = []
    for _ in range(n):
        idx = []
        for _ in range(nb): s = rnd.randrange(0, xs.size - block + 1); idx.extend(range(s, s + block))
        ms.append(xs[idx[:xs.size]].mean())
    lo, hi = np.percentile(ms, [5, 95]); return {"mean": round(float(xs.mean()), 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "days": int(xs.size)}

def main():
    ss = B.sessions(); dates = [d for d, _ in ss]; T = len(ss); idx, syms, raw = {}, [], []
    for d, path in ss:
        day = {}
        for r in B.rows(path):
            if r.get("ser") not in ("EQ", "BE") or None in (r.get("o"), r.get("h"), r.get("l"), r.get("c"), r.get("prev")) or r["c"] <= 0 or r["prev"] <= 0 or r["sym"].endswith("-RE"): continue
            day[r["sym"]] = r
            if r["sym"] not in idx: idx[r["sym"]] = len(syms); syms.append(r["sym"])
        raw.append(day)
    N = len(syms); O, Hh, L, C, V, RET = (np.full((T, N), np.nan) for _ in range(6))
    for t, day in enumerate(raw):
        for s, r in day.items():
            j = idx[s]; O[t, j], Hh[t, j], L[t, j], C[t, j] = r["o"], r["h"], r["l"], r["c"]; V[t, j] = r.get("v") or np.nan; RET[t, j] = r["c"] / r["prev"] - 1
    del raw; CA = np.abs(RET) > 0.25; RET[CA] = np.nan      # corporate actions: carry the chain across the day (audit 12 Nov)
    AC = np.full((T, N), np.nan); AC[-1] = C[-1]
    for t in range(T - 2, -1, -1):
        nxt = np.where(CA[t + 1], AC[t + 1], AC[t + 1] / (1 + RET[t + 1])); AC[t] = np.where(np.isfinite(nxt) & np.isfinite(C[t]), nxt, C[t])
    F = AC / C; AO, AH, AL = O * F, Hh * F, L * F
    e5, e20, e50, e150, e200 = (ema(AC, n) for n in (5, 20, 50, 150, 200)); s200 = sma(AC, 200)
    v20, v50, ve20, ve100 = sma(V, 20), sma(V, 50), ema(V, 20), ema(V, 100)
    turn20, turn50, turne20 = C * v20, C * v50, C * ve20
    hi250 = np.full((T, N), np.nan)
    for t in range(249, T): hi250[t] = np.nanmax(AH[t - 249:t + 1], axis=0)
    # weekly EMAs with the running week as the latest bar: carry last week's EMA, update with today's close
    import datetime as dt
    wk = [dt.date.fromisoformat(d).isocalendar()[:2] for d in dates]
    def weekly(n):
        k = 2 / (n + 1); prev = np.full(N, np.nan); out = np.full((T, N), np.nan); ends = []   # ends = EMA at each completed week
        for t in range(T):
            cur = np.where(np.isfinite(AC[t]), np.where(np.isfinite(prev), k * AC[t] + (1 - k) * prev, AC[t]), prev); out[t] = cur
            if t == T - 1 or wk[t + 1] != wk[t]: prev = cur; ends.append((t, cur))
        return out, ends
    w10, w10e = weekly(10); w30, w30e = weekly(30); w40, _ = weekly(40)
    week_no = np.cumsum([1] + [int(wk[t] != wk[t - 1]) for t in range(1, T)]) - 1          # index of the week each day belongs to
    def wago(ends, t, k):                                                                  # EMA value at the end of the week k weeks before day t's week
        i = week_no[t] - k; return ends[i][1] if 0 <= i < len(ends) else np.full(N, np.nan)
    hits = {k: np.zeros((T, N), bool) for k in "ABCD"}
    start = 262
    for t in range(start, T):
        liqA = turn20[t] > 1e8
        hits["A"][t] = liqA & (AC[t] > w30[t]) & (w30[t] > w40[t]) & (wago(w10e, t, 6) <= wago(w30e, t, 6)) & (wago(w10e, t, 1) >= wago(w30e, t, 1))
        hits["B"][t] = (AC[t] / AC[t - 1] > 1.045) & (AC[t] < AC[t - 1] * 1.20) & (V[t] > V[t - 1]) & (V[t] > 2 * v20[t]) & (turn50[t] > 1e8) & (AC[t] > s200[t])
        hits["C"][t] = (AC[t] > e150[t]) & (e150[t] > e150[t - 20]) & (AC[t] > e50[t]) & (e50[t] > e150[t]) & (AC[t] > AH[t - 1]) & (V[t] > 1.5 * v20[t]) & liqA
        sc = 0.4 * (e5[t] / e5[t - 63] - 1) + 0.3 * (e5[t] / e5[t - 126] - 1) + 0.3 * (e5[t] / e5[t - 252] - 1)
        hits["D"][t] = ((turne20[t] > 1e8) & (AC[t] > e50[t]) & (AC[t] > e200[t]) & (e50[t] > e200[t]) & (e50[t] > e150[t]) & (e20[t] > e50[t]) & (e50[t] > e50[t - 20]) & (e5[t] > e5[t - 63] * 1.15) & (e5[t] > e5[t - 126] * 1.30)
                        & (e5[t] > e5[t - 252] * 1.50) & (sc > 0.35) & (e5[t] > e5[t - 21]) & (AC[t] > hi250[t] * 0.90) & (ve20[t] > ve100[t]) & (AC[t] / AC[t - 20] > 1.05) & (AC[t] / AC[t - 63] > 1.10))
    hits["ANY"] = hits["A"] | hits["B"] | hits["C"] | hits["D"]
    ma50 = sma(AC, 50); out = {"_meta": {"built_by": "tools/research/chartink_quantum_replay.py", "sessions": T, "first": dates[0], "last": dates[-1], "replayed_from": dates[start], "replayed_to": dates[T - H - 1], "horizon": H, "interval": "90% from a 10-session block bootstrap over days", "last_session_hits": {}}, "blocks": {}}
    state = {}
    for t in range(start, T - H):
        liq = turn20[t] > 1e8; b = 100 * np.nanmean((AC[t] > ma50[t])[liq]); state[t] = "rising" if b >= 60 else "falling" if b <= 40 else "choppy"
    for k, hm in hits.items():
        per = {"close": {}, "open": {}, "n": {}, "repeat": {}, "pos": {}}
        for t in range(start, T - H):
            liq = turn20[t] > 1e8; fwd = AC[t + H] / AC[t] - 1; fo = AC[t + H] / AO[t + 1] - 1; med = np.nanmean(fwd[liq]); medo = np.nanmean(fo[liq])   # benchmark = the average liquid stock (audit 12 Nov)
            h = hm[t] & np.isfinite(fwd); per["n"][t] = int(h.sum())
            if h.sum() >= 3:
                per["close"][t] = float(np.nanmean(fwd[h]) - med); per["open"][t] = float(np.nanmean(fo[h & np.isfinite(fo)]) - medo); per["pos"][t] = float((fwd[h] > med).mean())
                per["repeat"][t] = float((hm[t] & hm[t - 1]).sum() / max(1, hm[t].sum()))
        def blk(sel):
            ds = [t for t in range(start, T - H) if sel(t)]
            return {"days": len(ds), "hits_a_day_median": float(np.median([per["n"][t] for t in ds])) if ds else None, "repeat_share": boot([per["repeat"].get(t, np.nan) for t in ds]),
                    "excess_close": boot([per["close"].get(t, np.nan) for t in ds]), "excess_next_open": boot([per["open"].get(t, np.nan) for t in ds]), "beat_median_share": boot([per["pos"].get(t, np.nan) for t in ds])}
        out["blocks"][k] = {"all": blk(lambda t: True), **{s: blk(lambda t, s=s: state[t] == s) for s in ("rising", "choppy", "falling")}}
        out["_meta"]["last_session_hits"][k] = sorted(syms[j] for j in np.where(hm[T - 1])[0])[:60]
    out["_meta"]["states"] = {s: sum(1 for v in state.values() if v == s) for s in ("rising", "choppy", "falling")}
    (ROOT / "design" / "data" / "chartink_quantum_replay.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    f = lambda x: "n/a" if not x else f"{100*x['mean']:+.2f}% [{100*x['lo']:+.2f},{100*x['hi']:+.2f}]"
    print(out["_meta"]["replayed_from"], "->", out["_meta"]["replayed_to"], out["_meta"]["states"])
    for k, b in out["blocks"].items():
        a = b["all"]; print(f"{k:3} hits/day {a['hits_a_day_median']:.0f} | repeats from yesterday {f(a['repeat_share'])} | excess10 at close {f(a['excess_close'])} | at next open {f(a['excess_next_open'])} | beat median {f(a['beat_median_share'])}")
        print("     " + " | ".join(f"{s}: close {f(b[s]['excess_close'])} open {f(b[s]['excess_next_open'])}" for s in ("rising", "choppy", "falling")))
    print("11 Nov hits:", {k: len(v) for k, v in out["_meta"]["last_session_hits"].items()})

if __name__ == "__main__":
    main()

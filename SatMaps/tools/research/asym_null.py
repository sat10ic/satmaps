#!/usr/bin/env python3
"""Measured null for R outcomes (13 Nov 2026). 20,000 driftless trades on synthetic daily bars, run through asym_core exactly as
real trades are. Theory for a continuous driftless walk: P(+kR before -1R) = 1/(k+1) (2R 33.3%, 3R 25%, 5R 16.7%, 8R 11.1%), mean
R = 0. Daily bars cannot order the high and the low inside a bar (the stop is assumed first) and overnight gaps jump through the
stop, so the measured numbers sit below theory: the measured null is the honest zero line for the map.

Synthetic stock: price is a martingale (no drift in price, so expectancy in R is zero by construction).
  overnight gap: log return ~ N(-sg^2/2, sg), sg = 1.0%
  session: 375-step (one per trading minute) Brownian path from the open, total sd si, calibrated so the mean of (high/low - 1) = 4.0% (a 4% normal day)
  high / low = extremes of the path (open included), close = end of the path.
Each trade: 25 bars of history (normal day = mean range of the last 20, as score_day), signal session t = 24, entry at the open
of t+1, horizon 40. Stops: ADR1 (1 normal day under the entry) and LOW3 (lowest low of t-2..t, floor 0.5 / ceiling 2.5 normal days).
Usage: python3 tools/research/asym_null.py        (runs the per-trade reference loops AND the vectorised path; asserts equal)
"""
import sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
import asym_core as A

SG, M, HIST, N_TRADES, SEED = 0.010, 375, 25, 20000, 20261113     # M = 375 steps = one per trading minute (09:15-15:30); with 40 steps the path jumps past the stop and crediting the fill AT the stop gave a spurious +0.02 to +0.09R (measured 13 Nov)

class Syn: pass

def _bars(n, si, rng, T):
    lc = np.zeros(n); O, H, L, C = (np.empty((T, n)) for _ in range(4))
    for t in range(T):
        lo = lc + rng.normal(-SG ** 2 / 2, SG, n)
        path = lo[:, None] + np.cumsum(rng.normal(-si ** 2 / (2 * M), si / np.sqrt(M), (n, M)), axis=1)
        O[t] = np.exp(lo); H[t] = np.exp(np.maximum(lo, path.max(axis=1))); L[t] = np.exp(np.minimum(lo, path.min(axis=1))); C[t] = np.exp(path[:, -1]); lc = path[:, -1]
    return O * 100, H * 100, L * 100, C * 100

def calibrate(target=4.0):
    si = 0.025
    for _ in range(6):
        O, H, L, C = _bars(20000, si, np.random.default_rng(1), 1)
        m = float(np.mean((H / L - 1) * 100)); si *= target / m
    return si

def panel(n=N_TRADES, seed=SEED):
    si = calibrate(); rng = np.random.default_rng(seed); T = HIST + A.HORIZON + 1
    P = Syn(); P.AO, P.AH, P.AL, P.AC = _bars(n, si, rng, T); P.T, P.N = T, n
    P.adr = np.mean((P.AH[HIST - 20:HIST] / P.AL[HIST - 20:HIST] - 1) * 100, axis=0)
    P.si = si; P.mean_range = float(np.mean((P.AH / P.AL - 1) * 100)); P.mean_gap_abs = float(np.mean(np.abs(P.AO[1:] / P.AC[:-1] - 1)) * 100)
    return P

def run_null(stop_kind="ADR1", P=None, reference=False):
    """returns the null summary; reference=True also runs the per-trade loops and asserts they equal the vectorised result"""
    P = P or panel(); t = HIST - 1; e = HIST; js = np.arange(P.N); entry = P.AO[e]
    stop = A.stop_raw(P, stop_kind, t, js, entry, P.adr); stop, wid, tw, _ = A.apply_bounds(entry, stop, P.adr)
    ok = ~tw & (P.AH[e] != P.AL[e]); js = js[ok]; en, st = entry[ok], stop[ok]
    v = A.simulate(P, js, e, en, st)
    if reference:
        for i, j in enumerate(js):
            f = A.first_passage(P, j, e, en[i], st[i])
            assert f["stopped"] == v["stopped"][i] and all(f["hit"][k] == v["hit"][a, i] for a, k in enumerate(A.KS))
            for ex in A.EXITS: assert abs(A.realized(P, j, e, en[i], st[i], ex) - v["gross"][ex][i]) < 1e-9
    r = en - st; cr = A.cost_r(en, r)
    out = {"stop": stop_kind, "trades": int(js.size), "excluded_too_wide": int(tw.sum()), "widened_to_floor": int(wid.sum()),
           "p_hit_pct": {f"{k}R": round(100 * float(v["hit"][a].mean()), 2) for a, k in enumerate(A.KS)},
           "theory_pct": {f"{k}R": round(100 / (k + 1), 2) for k in A.KS},
           "mean_mfe_r": round(float(v["mfe"].mean()), 3), "ambiguous_pct": round(100 * float(v["ambiguous"].mean()), 2),
           "gap_through_stop_pct": round(100 * float((v["stopped"] & (v["exit_r"] < -1)).mean()), 2),
           "stopped_within_3_pct": round(100 * float((v["stopped"] & (v["t_exit"] <= 2)).mean()), 2),
           "median_risk_pct": round(float(np.median(r / en * 100)), 3), "mean_cost_r": round(float(cr.mean()), 4),
           "gross_mean_r": {ex: round(float(np.mean(v["gross"][ex])), 4) for ex in A.EXITS},
           "net_mean_r": {ex: round(float(np.mean(v["gross"][ex] - cr)), 4) for ex in A.EXITS},
           "gross_se_r": {ex: round(float(np.std(v["gross"][ex]) / np.sqrt(js.size)), 4) for ex in A.EXITS}}
    return out

def meta(P):
    return {"trades": P.N, "seed": SEED, "overnight_gap_sd_pct": SG * 100, "session_sd_pct": round(P.si * 100, 3), "steps_per_session": M,
            "mean_range_pct": round(P.mean_range, 3), "mean_abs_gap_pct": round(P.mean_gap_abs, 3), "horizon": A.HORIZON,
            "model": "martingale price: overnight log gap N(-sg^2/2, sg); 375-step (one per minute) Brownian session from the open; high/low = path extremes incl. the open"}

if __name__ == "__main__":
    t0 = time.time(); P = panel()
    print("synthetic:", meta(P))
    for sk in ("ADR1", "LOW3"):
        res = run_null(sk, P, reference=True)
        print(f"\nNULL {sk}: {res['trades']} trades (too wide {res['excluded_too_wide']}, widened {res['widened_to_floor']}), median risk {res['median_risk_pct']}%, cost {res['mean_cost_r']}R")
        print("  P(+kR before -1R) measured", res["p_hit_pct"], " theory", res["theory_pct"])
        print(f"  ambiguous bars {res['ambiguous_pct']}%, gap through the stop {res['gap_through_stop_pct']}%, stopped within 3 sessions {res['stopped_within_3_pct']}%, mean MFE {res['mean_mfe_r']}R")
        for ex in A.EXITS: print(f"  {ex:12} gross {res['gross_mean_r'][ex]:+.4f}R (se {res['gross_se_r'][ex]:.4f})  net {res['net_mean_r'][ex]:+.4f}R")
    print(f"\nreference loops == vectorised: yes; {time.time() - t0:.1f}s")

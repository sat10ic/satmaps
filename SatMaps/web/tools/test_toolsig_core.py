#!/usr/bin/env python3
"""Tests for toolsig_core (run as a script: python3 web/tools/test_toolsig_core.py). Synthetic data only; no files read.
  1. mswing against three hand-computed stocks (full history, a young listing, a stock with a missing session)
  2. MBI states equal teachers.market.mbi_em called directly
  3. no look-ahead: changing every bar after a session changes nothing computed on or before it (mswing, market mswing, MBI, Reactor)
  4. Reactor formula at the published reference points; Pine EMA seeding; the contrast bootstrap
"""
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import toolsig_core as TS
from teachers.market import mbi_em

FAILS = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond: FAILS.append(name)


class Pn: pass


def panel(T=260, N=120, seed=3):
    rng = np.random.default_rng(seed); P = Pn()
    P.T, P.N = T, N; P.dates = [f"2025-{1 + i // 28:02d}-{1 + i % 28:02d}" for i in range(T)]; P.syms = [f"S{j:03d}" for j in range(N)]
    P.AC = 100 * np.exp(np.cumsum(rng.normal(0.0005, 0.02, (T, N)), axis=0)); P.C = P.AC.copy()
    P.AC[:40, :10] = np.nan; P.C[:40, :10] = np.nan                    # ten young listings
    P.AC[100, 20] = np.nan; P.C[100, 20] = np.nan                      # a missing session
    P.V = rng.integers(10000, 50000, (T, N)).astype(float); P.NT = rng.integers(100, 900, (T, N)).astype(float)
    P.DQ = P.V * rng.uniform(0.2, 0.7, (T, N)); P.AV = P.C * rng.uniform(0.99, 1.01, (T, N)); P.TO = np.full((T, N), 200.0)
    for M in (P.V, P.NT, P.DQ, P.AV, P.TO): M[~np.isfinite(P.C)] = np.nan
    return P


# ---------------------------------------------------------------- 1. mswing by hand
c = 100 * 1.01 ** np.arange(60)
m, _ = TS.mswing_series(c)
hand = (1.01 ** 20 - 1) * 100 / 20 + (1.01 ** 50 - 1) * 100 / 50          # 1.100950 + 1.289263
check("mswing full history = (1.01^20-1)*100/20 + (1.01^50-1)*100/50 = 2.390213", abs(m[59] - 2.390213) < 1e-5 and abs(m[59] - hand) < 1e-12)
c = 100 + 2.0 * np.arange(10)
m, _ = TS.mswing_series(c)
check("mswing young listing (10 bars, +2 a bar): bar 9 uses 9 bars for both lengths = 2.0 + 2.0", abs(m[9] - 4.0) < 1e-12)
check("mswing young listing: first bar is missing (actual length = len, no bar that far back)", np.isnan(m[0]))
check("mswing young listing: bar 1 = (102-100)*100/100/1 * 2 = 4.0", abs(m[1] - 4.0) < 1e-12)
AC = np.full((31, 1), np.nan); own = 100.0 + np.arange(30); rows = [i for i in range(31) if i != 10]; AC[rows, 0] = own
M, _ = TS.mswing_panel(AC)
hand3 = (129 - 109) * 100 / 109 / 20 + (129 - 100) * 100 / 100 / 29      # 0.917431 + 1.0
check("mswing with a missing session counts the stock's own bars: 0.917431 + 1.0 = 1.917431", abs(M[30, 0] - 1.917431) < 1e-5 and abs(M[30, 0] - hand3) < 1e-12)
check("mswing on the missing session is missing", np.isnan(M[10, 0]))
e = TS.pine_ema(np.r_[np.nan, np.full(20, 3.0)])
check("Pine EMA(9): missing for the first 8 values, seeded at the 9th with their mean", np.isnan(e[8]) and e[9] == 3.0 and abs(e[20] - 3.0) < 1e-12)
e = TS.pine_ema(np.arange(1.0, 13.0))
check("Pine EMA(9) on 1..12: seed 5 at the 9th, then 0.2 x 10 + 0.8 x 5 = 6", e[8] == 5.0 and abs(e[9] - 6.0) < 1e-12)

# ---------------------------------------------------------------- 2. MBI equals market.mbi_em directly
P = panel()
close, turn = TS.frames(P)
same = True
for t in (60, 120, 200, 259):
    ours = TS.mbi_at(close, turn, t)
    # dispatcher rule: turnover 200 lakh everywhere, 15+ prints in the 20 before, a close on t
    uni = [s for j, s in enumerate(P.syms) if np.isfinite(P.AC[t, j]) and np.isfinite(P.AC[max(0, t - 20):t, j]).sum() >= 15]
    direct = mbi_em(close.iloc[:t + 1], uni)
    same &= (ours.get("state") == direct.get("state") and ours.get("score") == direct.get("score") and ours.get("warning_day") == direct.get("warning_day")
             and ours.get("components") == direct.get("components"))
check("MBI state, score, warning and components equal teachers.market.mbi_em called directly (4 sessions)", same)

# ---------------------------------------------------------------- 3. no look-ahead
P2 = panel(); t0 = 150
rng = np.random.default_rng(99)
for M in (P2.AC, P2.C, P2.V, P2.NT, P2.DQ, P2.AV):
    M[t0 + 1:] = M[t0 + 1:] * rng.uniform(0.5, 1.5, M[t0 + 1:].shape)
Ma, _ = TS.mswing_panel(P.AC); Mb, _ = TS.mswing_panel(P2.AC)
check("no look-ahead: mswing up to t0 unchanged when later bars change", np.allclose(Ma[:t0 + 1], Mb[:t0 + 1], equal_nan=True))
U = np.isfinite(P.AC)
la, lb = TS.market_index(P.AC, U), TS.market_index(P2.AC, U)
ma, _ = TS.market_mswing(la); mb, _ = TS.market_mswing(lb)
check("no look-ahead: market index and market mswing up to t0 unchanged", np.allclose(la[:t0 + 1], lb[:t0 + 1], equal_nan=True) and np.allclose(ma[:t0 + 1], mb[:t0 + 1], equal_nan=True))
c2, tu2 = TS.frames(P2)
check("no look-ahead: MBI on t0 unchanged", TS.mbi_at(close, turn, t0) == TS.mbi_at(c2, tu2, t0))
ok = True
for var in TS.VARIANTS:
    ra, rb = TS.reactor_panel(P, var), TS.reactor_panel(P2, var)
    ok &= np.allclose(ra[:t0 + 1], rb[:t0 + 1], equal_nan=True)
check("no look-ahead: Reactor (all six variants) up to t0 unchanged", ok)
cut = Pn()
for k in ("AC", "C", "V", "NT", "DQ", "AV", "TO"): setattr(cut, k, getattr(P, k)[:t0 + 1])
cut.T, cut.N, cut.dates, cut.syms = t0 + 1, P.N, P.dates[:t0 + 1], P.syms
ca, _ = TS.mswing_panel(cut.AC)
check("cut store: mswing on a store cut at t0 equals the full store's up to t0", np.allclose(ca, Ma[:t0 + 1], equal_nan=True))
ok = all(np.allclose(TS.reactor_panel(cut, v), TS.reactor_panel(P, v)[:t0 + 1], equal_nan=True) for v in TS.VARIANTS)
check("cut store: Reactor on a store cut at t0 equals the full store's", ok)

# ---------------------------------------------------------------- 4. Reactor reference points, contrast
check("Reactor at q = d = 1 is 3.149878 (DEC-032)", abs(float(TS.reactor_raw(1.0, 1.0)) - 3.149878) < 1e-9)
check("Reactor q = 1, d = 2 rounds to 5.11 (V09 fixture: 100x volume, 80% delivery on a 40% usual)", round(float(TS.reactor_raw(1.0, 2.0)), 2) == 5.11)
check("Reactor q = 1, d = 2.25 rounds to 5.58 (V09 fixture: 300x, 90%)", round(float(TS.reactor_raw(1.0, 2.25)), 2) == 5.58)
v = np.full(30, 1000.0); nt = np.full(30, 10.0); dq = np.full(30, 400.0); v[25] = 2000.0; dq[25] = 1600.0
sc, q, d = TS.reactor_bars(v, nt, dq, ("mean", "mean"))
check("Reactor bars: missing before 20 previous prints; a usual day 3.149878; trade size x2 and delivery x2 on bar 25",
      np.isnan(sc[19]) and abs(sc[20] - 3.149878) < 1e-6 and abs(q[25] - 2.0) < 1e-12 and abs(d[25] - 2.0) < 1e-12)
check("round1 rounds half away from zero", list(TS.round1(np.array([4.95, 5.04, -1.25]))) == [5.0, 5.0, -1.3])
c = TS.contrast(np.r_[np.full(30, 1.0)], np.r_[np.full(30, 0.0)])
check("contrast of two constant groups: diff 1, range [1, 1], p small", c["diff"] == 1.0 and c["lo"] == 1.0 and c["hi"] == 1.0 and c["p"] < 0.01)
check("strength decile: 100 -> 9, 95 -> 9, 80 -> 8, 5 -> 0", list(TS.strength_decile(np.array([100, 95, 80, 5.0]))) == [9, 9, 8, 0])

print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'}")
sys.exit(1 if FAILS else 0)

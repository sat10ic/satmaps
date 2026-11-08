# Does any SatMaps pick engine beat random same-day stocks?

Attribution-ID: attr-satmaps-ds-selection-census-20261104-001

Generated 2026-11-05T01:31:55+05:30. Analysis only: no product selection, entry, stop, exit, sizing or ranking code was changed. Costs are NSE tier costs. Every engine is measured as-of: signal membership and the control pool use only data at or before the signal session.

**Measurement.** Selection first: forward close return from the signal-day close at D1/D3/D5/D10/D20 in ADR20 units, call minus the mean of 10 seeded same-date / same-trailing-liquidity-tier / same-ADR-band controls. Then the same call/control comparison under one common mechanics baseline: buy-stop at the recorded trigger (fill = max(trigger, next open)) where the engine has one, else the next-session open; stop = max(structure stop, entry - 2.0 x ADR20); constant rupee risk; the mechanics test's time3 exit; tier costs. CIs are date-cluster bootstrap 95% intervals (2,000 draws). N_eff is the effective sample size of the per-session mean-lift series. BH-FDR is across every engine x state x horizon selection cell at q <= 0.10.

**Verdict words only:** PROMISING-IN-STATE / WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N. A cell is INSUFFICIENT-N below 20 calls or 5 distinct sessions. PROMISING-IN-STATE needs mean > 0, CI lower bound > 0, and BH q <= 0.10. WEAK-IN-STATE needs mean < 0, CI upper bound < 0, and q <= 0.10. Everything else is UNPROVEN.

## 1. One-screen answer

**Yes, in a small number of conditional cells.** The strongest is `ipo:SHALLOW_NARROW` in **EXPANDING** at **D20**: +1.12 [+0.38, +1.95] (n=93, N_eff=47.0) ADR lift, q=0.08211. The full set of seven triples is in Section 8. 

**12 cells are WEAK-IN-STATE** (negative lift with a CI entirely below zero after FDR); Section 8 names them. A WEAK cell is evidence that the engine's picks underperform a random same-day name in that state, not proof that no variant could work.

The census covers **121669 signals** across **550 sessions** and **52 engine variants**. The three presence archive dates inside the bar window are forward-only and are labelled `archive`; the monthly presence rows are an as-of replay through `web/tools/presence.py` and are labelled `asof_recompute`. The as-of guard rebuilt the three archive dates inside the bar window: the 2026-10-30 and 2026-11-03 documents match exactly (counts and names); the 2026-10-26 archive does **not** match the current code (32 vs 101 non-NOISE names), so that archive is used only as the forward-only publication it was, not as evidence of as-of replay. Raw membership was 128,741 events; 6,074 had unknown router state, 997 had no ADR20, and 1 was below the ADR floor (see method).

## 2. Engine x state: best selection horizon

Best horizon by mean lift for each engine variant and router state. This is a best-of-five read, so the q value (which covers all five horizons and every other cell) is the test, not the CI alone.

| Engine | State | Best h | Calls n | Sessions | N_eff | Call ADR | Control ADR | Lift [95% CI] | q | Verdict |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---|
| dep:12-20% | CHOPPY | D10 | 18 | 17 | 17.0 | +0.863 | +0.551 | +0.311 [-0.58, +1.12] | 1.0 | INSUFFICIENT-N |
| dep:12-20% | EXPANDING | D10 | 17 | 15 | 15.0 | +0.418 | -0.108 | +0.527 [-0.08, +1.27] | 0.69755 | INSUFFICIENT-N |
| dep:6-8% | CHOPPY | D10 | 35 | 31 | 31.0 | +0.439 | +0.051 | +0.388 [-0.14, +0.99] | 0.83473 | UNPROVEN |
| dep:6-8% | EXPANDING | D5 | 28 | 23 | 18.615 | -0.035 | -0.144 | +0.108 [-0.39, +0.58] | 1.0 | UNPROVEN |
| dep:8-12% | CHOPPY | D20 | 48 | 42 | 42.0 | +1.289 | +0.333 | +0.956 [-0.05, +2.04] | 0.52742 | UNPROVEN |
| dep:8-12% | EXPANDING | D20 | 22 | 18 | 18.0 | -0.013 | -1.061 | +1.048 [-0.04, +2.37] | 0.4862 | UNPROVEN |
| dep:<6% | CHOPPY | D20 | 135 | 111 | 108.766 | +0.153 | -0.301 | +0.455 [-0.01, +0.95] | 0.48565 | UNPROVEN |
| dep:<6% | EXPANDING | D1 | 124 | 82 | 67.781 | -0.055 | -0.009 | -0.046 [-0.14, +0.05] | 1.0 | UNPROVEN |
| ep:12-20% | CHOPPY | D20 | 28 | 25 | 25.0 | +1.676 | +0.515 | +1.161 [-0.49, +2.80] | 0.88358 | UNPROVEN |
| ep:12-20% | EXPANDING | D20 | 20 | 15 | 15.0 | +0.593 | -0.888 | +1.482 [+0.11, +3.81] | 0.32639 | UNPROVEN |
| ep:6-8% | CHOPPY | D1 | 68 | 61 | 53.98 | +0.062 | -0.064 | +0.126 [-0.12, +0.37] | 1.0 | UNPROVEN |
| ep:6-8% | EXPANDING | D10 | 33 | 24 | 17.284 | +0.336 | -0.086 | +0.422 [-0.35, +1.64] | 1.0 | UNPROVEN |
| ep:8-12% | CHOPPY | D20 | 63 | 53 | 53.0 | +1.585 | +0.188 | +1.397 [+0.38, +2.29] | 0.16 | UNPROVEN |
| ep:8-12% | EXPANDING | D20 | 32 | 25 | 25.0 | +0.288 | -0.707 | +0.995 [-0.36, +2.64] | 0.91082 | UNPROVEN |
| ep:<6% | CHOPPY | D1 | 206 | 140 | 140.0 | +0.078 | -0.011 | +0.090 [-0.06, +0.25] | 1.0 | UNPROVEN |
| ep:<6% | EXPANDING | D1 | 149 | 93 | 93.0 | +0.066 | +0.037 | +0.029 [-0.16, +0.22] | 1.0 | UNPROVEN |
| footprint_absorb | CHOPPY | D10 | 1393 | 336 | 336.0 | +0.031 | -0.038 | +0.069 [-0.05, +0.20] | 1.0 | UNPROVEN |
| footprint_absorb | EXPANDING | D3 | 704 | 157 | 157.0 | +0.032 | -0.017 | +0.050 [-0.06, +0.16] | 1.0 | UNPROVEN |
| footprint_accdist | CHOPPY | D20 | 14966 | 370 | 302.96 | +0.329 | +0.218 | +0.110 [+0.05, +0.17] | 0.03714 | PROMISING-IN-STATE |
| footprint_accdist | EXPANDING | D20 | 6743 | 160 | 137.517 | -0.452 | -0.497 | +0.045 [-0.03, +0.12] | 1.0 | UNPROVEN |
| footprint_hv1 | CHOPPY | D1 | 2083 | 364 | 364.0 | +0.059 | +0.001 | +0.058 [+0.01, +0.10] | 0.22045 | UNPROVEN |
| footprint_hv1 | EXPANDING | D20 | 831 | 124 | 119.226 | -0.392 | -0.492 | +0.100 [-0.13, +0.32] | 1.0 | UNPROVEN |
| footprint_vdu_red | CHOPPY | D1 | 3201 | 355 | 353.707 | -0.035 | -0.015 | -0.019 [-0.04, +0.00] | 0.68127 | UNPROVEN |
| footprint_vdu_red | EXPANDING | D1 | 2244 | 158 | 158.0 | -0.049 | -0.027 | -0.022 [-0.05, +0.01] | 0.78881 | UNPROVEN |
| footprint_volstep50 | CHOPPY | D20 | 27453 | 370 | 260.968 | +0.289 | +0.251 | +0.038 [+0.00, +0.07] | 0.33079 | UNPROVEN |
| footprint_volstep50 | EXPANDING | D1 | 13026 | 160 | 138.445 | -0.017 | -0.009 | -0.007 [-0.02, +0.01] | 1.0 | UNPROVEN |
| ipo:BOTTOM_CARVING | CHOPPY | D3 | 21 | 18 | 14.803 | +0.029 | +0.015 | +0.013 [-0.48, +0.44] | 1.0 | UNPROVEN |
| ipo:BOTTOM_CARVING | EXPANDING | D10 | 4 | 4 | 3.301 | +0.695 | -0.928 | +1.623 — | 1.0 | INSUFFICIENT-N |
| ipo:DEEP_NARROW | CHOPPY | D20 | 53 | 26 | 20.387 | +0.516 | -0.163 | +0.679 [-0.25, +1.66] | 0.83473 | UNPROVEN |
| ipo:DEEP_NARROW | EXPANDING | D20 | 8 | 5 | 4.525 | -0.306 | -1.009 | +0.703 [-0.82, +1.80] | 1.0 | INSUFFICIENT-N |
| ipo:DEEP_WIDE | CHOPPY | D10 | 2 | 2 | 2.0 | +0.487 | -0.666 | +1.153 — | 1.0 | INSUFFICIENT-N |
| ipo:SHALLOW_NARROW | CHOPPY | D20 | 183 | 94 | 94.0 | +0.682 | +0.002 | +0.680 [+0.22, +1.14] | 0.08211 | PROMISING-IN-STATE |
| ipo:SHALLOW_NARROW | EXPANDING | D20 | 93 | 47 | 47.0 | +0.737 | -0.381 | +1.119 [+0.38, +1.95] | 0.08211 | PROMISING-IN-STATE |
| ipo:UNKNOWN_CLASS | CHOPPY | D20 | 15 | 14 | 11.789 | +1.502 | -0.127 | +1.630 [+0.18, +3.20] | 0.28587 | INSUFFICIENT-N |
| ipo:UNKNOWN_CLASS | EXPANDING | D3 | 5 | 5 | 5.0 | -0.548 | -0.267 | -0.282 [-1.99, +0.89] | 1.0 | INSUFFICIENT-N |
| presence | CHOPPY | D1 | 468 | 10 | 10.0 | +0.164 | +0.211 | -0.047 [-0.23, +0.11] | 1.0 | UNPROVEN |
| presence | EXPANDING | D20 | 180 | 5 | 3.503 | -0.319 | -0.486 | +0.167 [-0.47, +0.77] | 1.0 | UNPROVEN |
| teacher:CHHIRAG_CONTINUATION_PIVOT | EXPANDING | D20 | 695 | 95 | 95.0 | -0.032 | -0.283 | +0.252 [-0.04, +0.53] | 0.62082 | UNPROVEN |
| teacher:CHHIRAG_DEEP_BASE_LOW_CHEAT | CHOPPY | D3 | 16 | 14 | 14.0 | +0.086 | +0.048 | +0.038 [-0.45, +0.52] | 1.0 | INSUFFICIENT-N |
| teacher:CHHIRAG_DEPTH_DURATION_BREAKOUT | EXPANDING | D10 | 667 | 149 | 149.0 | -0.071 | -0.106 | +0.035 [-0.13, +0.21] | 1.0 | UNPROVEN |
| teacher:CHHIRAG_FIRST_POCKET_PIVOT | CHOPPY | D10 | 753 | 210 | 192.484 | -0.059 | -0.080 | +0.021 [-0.13, +0.19] | 1.0 | UNPROVEN |
| teacher:CHHIRAG_MOMENTUM_BURST | EXPANDING | D10 | 4 | 3 | 3.0 | +1.610 | -0.376 | +1.986 — | 1.0 | INSUFFICIENT-N |
| teacher:CHHIRAG_POWER_PLAY | EXPANDING | D20 | 337 | 119 | 108.741 | -0.040 | -0.458 | +0.418 [+0.10, +0.75] | 0.2179 | UNPROVEN |
| teacher:CHHIRAG_WIB_MOTHER_CHILD | CHOPPY | D5 | 77 | 58 | 53.199 | +0.280 | +0.092 | +0.188 [-0.11, +0.50] | 0.97863 | UNPROVEN |
| teacher:CHHIRAG_WIB_MOTHER_CHILD | EXPANDING | D20 | 52 | 39 | 39.0 | +0.557 | +0.043 | +0.514 [-0.19, +1.39] | 0.92229 | UNPROVEN |
| teacher:DALTON_3TO1_EOD | EXPANDING | D10 | 1873 | 155 | 155.0 | -0.009 | -0.121 | +0.112 [+0.01, +0.21] | 0.32178 | UNPROVEN |
| teacher:DALTON_ONE_TIMEFRAMING | EXPANDING | D10 | 4141 | 157 | 157.0 | -0.147 | -0.184 | +0.036 [-0.04, +0.11] | 1.0 | UNPROVEN |
| teacher:LAUNCH_PAD | CHOPPY | D20 | 4 | 4 | 4.0 | -0.658 | -0.224 | -0.434 — | 1.0 | INSUFFICIENT-N |
| teacher:LAUNCH_PAD | EXPANDING | D10 | 1 | 1 | 1.0 | +1.102 | +0.075 | +1.026 — | 1.0 | INSUFFICIENT-N |
| teacher:MANAS_BOTTOM_REVERSAL | CHOPPY | D20 | 2388 | 289 | 289.0 | +0.252 | +0.258 | -0.005 [-0.13, +0.12] | 1.0 | UNPROVEN |
| teacher:MANAS_INSIDE_WEEK_FRIDAY | EXPANDING | D1 | 337 | 28 | 28.0 | +0.124 | +0.049 | +0.075 [-0.03, +0.19] | 0.83473 | UNPROVEN |
| teacher:MANAS_LINEAR_50_PULLBACK | EXPANDING | D20 | 757 | 121 | 121.0 | -0.243 | -0.378 | +0.135 [-0.11, +0.38] | 1.0 | UNPROVEN |
| teacher:MANAS_QUIET_BASE_BREAKOUT | EXPANDING | D20 | 2 | 2 | 2.0 | +1.696 | -0.814 | +2.509 — | 1.0 | INSUFFICIENT-N |
| teacher:MANAS_SVRO | EXPANDING | D10 | 12 | 11 | 11.0 | +0.865 | +0.070 | +0.795 [-0.03, +1.58] | 0.50401 | INSUFFICIENT-N |
| teacher:MANAS_TREND_CONTINUATION | EXPANDING | D1 | 612 | 122 | 108.635 | +0.010 | +0.007 | +0.003 [-0.06, +0.06] | 1.0 | UNPROVEN |
| teacher:SAKATA_CHEAT_PIVOT | CHOPPY | D20 | 4 | 4 | 4.0 | -0.645 | -1.835 | +1.189 — | 1.0 | INSUFFICIENT-N |
| teacher:SAKATA_CONTRACTION_PIVOT | EXPANDING | D5 | 549 | 134 | 100.08 | -0.030 | -0.072 | +0.042 [-0.12, +0.20] | 1.0 | UNPROVEN |
| teacher:SAKATA_FLAG | EXPANDING | D20 | 960 | 141 | 120.885 | -0.368 | -0.387 | +0.019 [-0.24, +0.27] | 1.0 | UNPROVEN |
| teacher:SAKATA_FLUSH_RECLAIM | CHOPPY | D1 | 410 | 183 | 183.0 | -0.022 | +0.021 | -0.043 [-0.12, +0.04] | 1.0 | UNPROVEN |
| teacher:SAKATA_OOPS_REVERSAL | CHOPPY | D20 | 7490 | 351 | 283.311 | +0.308 | +0.291 | +0.017 [-0.05, +0.08] | 1.0 | UNPROVEN |
| teacher:SAKATA_SHAKEOUT_RECLAIM | CHOPPY | D1 | 18123 | 380 | 372.727 | +0.004 | +0.029 | -0.024 [-0.04, -0.01] | 0.03714 | WEAK-IN-STATE |
| teacher:SAKATA_STAGE2_PIVOT | EXPANDING | D20 | 561 | 99 | 87.338 | +0.257 | -0.298 | +0.555 [+0.25, +0.87] | 0.03714 | PROMISING-IN-STATE |
| teacher:UMANG_OVERSOLD_UNDERCUT | CHOPPY | D1 | 224 | 95 | 78.101 | +0.083 | +0.100 | -0.017 [-0.13, +0.08] | 1.0 | UNPROVEN |
| teacher:UMANG_RECURSION | EXPANDING | D10 | 2064 | 153 | 149.299 | -0.082 | -0.105 | +0.023 [-0.07, +0.11] | 1.0 | UNPROVEN |
| teacher:UMANG_SPURT | EXPANDING | D10 | 254 | 113 | 113.0 | -0.165 | -0.246 | +0.081 [-0.35, +0.53] | 1.0 | UNPROVEN |

*Cells with no measured calls are omitted. A variant that has no signals in a state is absent, not a zero. The best-horizon rule can pick a horizon whose q is weaker than another horizon of the same engine; for example EP 8-12% CHOPPY's largest mean is D20 (q=0.16, UNPROVEN) while its D1 and D3 cells are PROMISING. Section 8 is authoritative for the promoted triples.*

## 3. Tradeable mechanics: call vs matched controls

The same signals under the common mechanics baseline. Calls and controls use the same entry family, the same stop width in ADR units, the same exit and the same costs. Pairing requires at least 5 filled controls; the selection table requires 10.

| Engine | State | Calls filled | Call net R | Control net R | Lift [95% CI] | q | Verdict |
|---|---|---:|---:|---:|---|---:|---|
| dep:12-20% | CHOPPY | 18 | -0.37 [-0.98, +0.34] (n=18, N_eff=13.59) | -0.35 [-0.80, +0.15] (n=18, N_eff=13.62) | -0.021 [-0.615, +0.587] | 1.0 | INSUFFICIENT-N |
| dep:12-20% | EXPANDING | 17 | -1.02 [-1.45, -0.66] (n=17, N_eff=15.0) | -0.83 [-1.39, -0.37] (n=17, N_eff=15.0) | -0.190 [-0.565, +0.165] | 1.0 | INSUFFICIENT-N |
| dep:6-8% | CHOPPY | 37 | -0.58 [-1.00, -0.03] (n=37, N_eff=33.0) | -0.36 [-0.93, +0.48] (n=37, N_eff=33.0) | -0.221 [-1.259, +0.579] | 1.0 | UNPROVEN |
| dep:6-8% | EXPANDING | 29 | -0.44 [-0.90, -0.02] (n=29, N_eff=18.297) | -0.53 [-0.78, -0.31] (n=29, N_eff=22.277) | +0.092 [-0.273, +0.429] | 1.0 | UNPROVEN |
| dep:8-12% | CHOPPY | 50 | -0.67 [-0.86, -0.45] (n=50, N_eff=44.0) | -0.28 [-0.51, -0.03] (n=50, N_eff=44.0) | -0.389 [-0.673, -0.138] | 0.078 | WEAK-IN-STATE |
| dep:8-12% | EXPANDING | 22 | -0.82 [-1.60, -0.05] (n=22, N_eff=18.0) | -0.90 [-1.92, -0.27] (n=22, N_eff=15.94) | +0.080 [-0.430, +0.795] | 1.0 | UNPROVEN |
| dep:<6% | CHOPPY | 143 | -0.75 [-0.95, -0.53] (n=143, N_eff=117.0) | -0.64 [-0.80, -0.47] (n=143, N_eff=117.0) | -0.106 [-0.306, +0.100] | 1.0 | UNPROVEN |
| dep:<6% | EXPANDING | 124 | -0.72 [-1.04, -0.44] (n=124, N_eff=65.282) | -0.73 [-1.12, -0.43] (n=124, N_eff=82.0) | +0.008 [-0.309, +0.333] | 1.0 | UNPROVEN |
| ep:12-20% | CHOPPY | 28 | +0.13 [-0.34, +0.64] (n=28, N_eff=25.0) | -0.19 [-0.33, -0.06] (n=28, N_eff=25.0) | +0.327 [-0.132, +0.788] | 1.0 | UNPROVEN |
| ep:12-20% | EXPANDING | 20 | +0.15 [-0.45, +0.70] (n=20, N_eff=15.0) | -0.04 [-0.28, +0.11] (n=20, N_eff=15.0) | +0.190 [-0.332, +0.799] | 1.0 | UNPROVEN |
| ep:6-8% | CHOPPY | 67 | -0.30 [-0.49, -0.10] (n=67, N_eff=60.0) | -0.23 [-0.33, -0.13] (n=67, N_eff=48.994) | -0.067 [-0.261, +0.126] | 1.0 | UNPROVEN |
| ep:6-8% | EXPANDING | 34 | -0.30 [-0.57, -0.05] (n=34, N_eff=20.31) | -0.19 [-0.36, -0.07] (n=34, N_eff=23.505) | -0.111 [-0.338, +0.173] | 1.0 | UNPROVEN |
| ep:8-12% | CHOPPY | 67 | +0.32 [-0.01, +0.65] (n=67, N_eff=47.415) | -0.13 [-0.25, -0.01] (n=67, N_eff=41.878) | +0.449 [+0.136, +0.790] | 0.08667 | PROMISING-IN-STATE |
| ep:8-12% | EXPANDING | 32 | -0.22 [-0.51, +0.02] (n=32, N_eff=25.0) | -0.11 [-0.28, +0.05] (n=32, N_eff=25.0) | -0.117 [-0.323, +0.059] | 1.0 | UNPROVEN |
| ep:<6% | CHOPPY | 203 | -0.17 [-0.29, -0.06] (n=203, N_eff=139.0) | -0.14 [-0.20, -0.10] (n=203, N_eff=133.345) | -0.027 [-0.131, +0.080] | 1.0 | UNPROVEN |
| ep:<6% | EXPANDING | 149 | -0.26 [-0.37, -0.15] (n=149, N_eff=79.453) | -0.12 [-0.17, -0.07] (n=149, N_eff=90.086) | -0.147 [-0.246, -0.046] | 0.117 | UNPROVEN |
| footprint_absorb | CHOPPY | 1415 | -0.10 [-0.15, -0.05] (n=1415, N_eff=227.59) | -0.10 [-0.14, -0.07] (n=1415, N_eff=159.23) | +0.008 [-0.029, +0.043] | 1.0 | UNPROVEN |
| footprint_absorb | EXPANDING | 705 | -0.11 [-0.18, -0.04] (n=705, N_eff=146.57) | -0.13 [-0.18, -0.09] (n=705, N_eff=78.98) | +0.022 [-0.034, +0.081] | 1.0 | UNPROVEN |
| footprint_accdist | CHOPPY | 15613 | -0.09 [-0.13, -0.05] (n=15613, N_eff=148.908) | -0.10 [-0.14, -0.06] (n=15613, N_eff=143.563) | +0.014 [+0.002, +0.025] | 0.28877 | UNPROVEN |
| footprint_accdist | EXPANDING | 6791 | -0.14 [-0.18, -0.10] (n=6791, N_eff=102.394) | -0.13 [-0.17, -0.10] (n=6791, N_eff=74.956) | -0.006 [-0.021, +0.011] | 1.0 | UNPROVEN |
| footprint_hv1 | CHOPPY | 2070 | -0.12 [-0.16, -0.07] (n=2070, N_eff=216.611) | -0.13 [-0.16, -0.10] (n=2070, N_eff=152.38) | +0.017 [-0.018, +0.054] | 1.0 | UNPROVEN |
| footprint_hv1 | EXPANDING | 841 | -0.17 [-0.22, -0.11] (n=841, N_eff=124.0) | -0.14 [-0.18, -0.09] (n=841, N_eff=57.346) | -0.035 [-0.082, +0.014] | 1.0 | UNPROVEN |
| footprint_vdu_red | CHOPPY | 3194 | -0.19 [-0.23, -0.14] (n=3194, N_eff=174.946) | -0.16 [-0.19, -0.12] (n=3194, N_eff=139.885) | -0.031 [-0.053, -0.010] | 0.0832 | WEAK-IN-STATE |
| footprint_vdu_red | EXPANDING | 2244 | -0.17 [-0.22, -0.12] (n=2244, N_eff=97.027) | -0.15 [-0.19, -0.12] (n=2244, N_eff=81.163) | -0.014 [-0.038, +0.011] | 1.0 | UNPROVEN |
| footprint_volstep50 | CHOPPY | 28908 | -0.08 [-0.11, -0.05] (n=28908, N_eff=154.702) | -0.10 [-0.13, -0.07] (n=28906, N_eff=146.932) | +0.021 [+0.014, +0.027] | 0.052 | PROMISING-IN-STATE |
| footprint_volstep50 | EXPANDING | 13013 | -0.14 [-0.17, -0.11] (n=13013, N_eff=81.656) | -0.14 [-0.17, -0.11] (n=13013, N_eff=78.175) | +0.002 [-0.009, +0.013] | 1.0 | UNPROVEN |
| ipo:BOTTOM_CARVING | CHOPPY | 2 | -1.05 (n=2, N_eff=2.0) | -1.24 (n=2, N_eff=2.0) | +0.186 — | 1.0 | INSUFFICIENT-N |
| ipo:DEEP_NARROW | CHOPPY | 2 | -0.57 (n=2, N_eff=2.0) | -0.31 (n=2, N_eff=2.0) | -0.252 — | 1.0 | INSUFFICIENT-N |
| ipo:DEEP_NARROW | EXPANDING | 3 | +0.10 (n=3, N_eff=2.0) | -0.31 (n=3, N_eff=2.0) | +0.402 — | 1.0 | INSUFFICIENT-N |
| ipo:DEEP_WIDE | CHOPPY | 2 | -0.31 (n=2, N_eff=2.0) | -0.88 (n=2, N_eff=2.0) | +0.570 — | 1.0 | INSUFFICIENT-N |
| ipo:SHALLOW_NARROW | CHOPPY | 20 | -0.11 [-0.53, +0.47] (n=20, N_eff=17.0) | -0.33 [-0.55, -0.13] (n=20, N_eff=17.0) | +0.223 [-0.289, +0.914] | 1.0 | UNPROVEN |
| ipo:SHALLOW_NARROW | EXPANDING | 10 | -0.45 [-0.77, -0.14] (n=10, N_eff=9.207) | -0.12 [-0.35, +0.11] (n=10, N_eff=10.0) | -0.321 [-0.629, -0.059] | 0.104 | INSUFFICIENT-N |
| ipo:UNKNOWN_CLASS | CHOPPY | 6 | +1.32 [-0.80, +4.22] (n=6, N_eff=6.0) | -0.13 [-0.70, +0.41] (n=6, N_eff=6.0) | +1.449 [-0.550, +4.046] | 1.0 | INSUFFICIENT-N |
| ipo:UNKNOWN_CLASS | EXPANDING | 1 | +1.07 (n=1, N_eff=1.0) | +1.36 (n=1, N_eff=1.0) | -0.294 — | 1.0 | INSUFFICIENT-N |
| presence | CHOPPY | 269 | -0.01 [-0.36, +0.26] (n=269, N_eff=10.0) | +0.02 [-0.40, +0.37] (n=266, N_eff=10.0) | -0.018 [-0.295, +0.233] | 1.0 | UNPROVEN |
| presence | EXPANDING | 111 | +0.06 [-0.32, +0.32] (n=111, N_eff=5.0) | +0.01 [-0.39, +0.16] (n=111, N_eff=5.0) | +0.048 [-0.157, +0.230] | 1.0 | UNPROVEN |
| teacher:CHHIRAG_CONTINUATION_PIVOT | EXPANDING | 467 | -0.09 [-0.19, -0.00] (n=467, N_eff=66.884) | -0.17 [-0.23, -0.11] (n=467, N_eff=48.609) | +0.075 [-0.003, +0.152] | 0.54376 | UNPROVEN |
| teacher:CHHIRAG_DEEP_BASE_LOW_CHEAT | CHOPPY | 16 | -0.37 [-0.73, -0.04] (n=16, N_eff=14.0) | -0.28 [-0.58, -0.00] (n=16, N_eff=14.0) | -0.090 [-0.393, +0.152] | 1.0 | INSUFFICIENT-N |
| teacher:CHHIRAG_DEPTH_DURATION_BREAKOUT | EXPANDING | 665 | -0.13 [-0.19, -0.07] (n=665, N_eff=149.0) | -0.14 [-0.18, -0.09] (n=665, N_eff=101.817) | +0.006 [-0.046, +0.057] | 1.0 | UNPROVEN |
| teacher:CHHIRAG_FIRST_POCKET_PIVOT | CHOPPY | 496 | -0.14 [-0.24, -0.04] (n=496, N_eff=107.0) | -0.13 [-0.20, -0.07] (n=496, N_eff=102.251) | -0.008 [-0.072, +0.060] | 1.0 | UNPROVEN |
| teacher:CHHIRAG_MOMENTUM_BURST | EXPANDING | 3 | -0.59 (n=3, N_eff=3.0) | -0.01 (n=3, N_eff=3.0) | -0.575 — | 1.0 | INSUFFICIENT-N |
| teacher:CHHIRAG_POWER_PLAY | EXPANDING | 339 | -0.16 [-0.27, -0.04] (n=339, N_eff=114.162) | -0.19 [-0.28, -0.10] (n=339, N_eff=66.878) | +0.033 [-0.079, +0.158] | 1.0 | UNPROVEN |
| teacher:CHHIRAG_WIB_MOTHER_CHILD | CHOPPY | 39 | -0.17 [-0.93, +0.86] (n=39, N_eff=33.0) | -0.38 [-0.64, -0.12] (n=39, N_eff=18.892) | +0.205 [-0.580, +1.260] | 1.0 | UNPROVEN |
| teacher:CHHIRAG_WIB_MOTHER_CHILD | EXPANDING | 28 | +0.06 [-0.63, +0.96] (n=28, N_eff=22.0) | -0.50 [-0.80, -0.18] (n=28, N_eff=22.0) | +0.562 [-0.013, +1.324] | 0.54376 | UNPROVEN |
| teacher:DALTON_3TO1_EOD | EXPANDING | 1855 | -0.14 [-0.19, -0.09] (n=1855, N_eff=97.223) | -0.15 [-0.20, -0.10] (n=1855, N_eff=77.668) | +0.013 [-0.018, +0.045] | 1.0 | UNPROVEN |
| teacher:DALTON_ONE_TIMEFRAMING | EXPANDING | 2501 | -0.13 [-0.19, -0.08] (n=2501, N_eff=108.089) | -0.15 [-0.20, -0.09] (n=2500, N_eff=74.684) | +0.015 [-0.014, +0.046] | 1.0 | UNPROVEN |
| teacher:LAUNCH_PAD | CHOPPY | 3 | +0.09 (n=3, N_eff=3.0) | -0.14 (n=3, N_eff=3.0) | +0.225 — | 1.0 | INSUFFICIENT-N |
| teacher:LAUNCH_PAD | EXPANDING | 1 | -0.08 (n=1, N_eff=1.0) | -0.38 (n=1, N_eff=1.0) | +0.307 — | 1.0 | INSUFFICIENT-N |
| teacher:MANAS_BOTTOM_REVERSAL | CHOPPY | 1721 | -0.11 [-0.22, +0.00] (n=1721, N_eff=213.566) | -0.11 [-0.20, -0.01] (n=1721, N_eff=148.34) | -0.005 [-0.047, +0.035] | 1.0 | UNPROVEN |
| teacher:MANAS_INSIDE_WEEK_FRIDAY | EXPANDING | 330 | -0.16 [-0.26, -0.05] (n=330, N_eff=28.0) | -0.16 [-0.26, -0.06] (n=330, N_eff=26.101) | +0.001 [-0.096, +0.103] | 1.0 | UNPROVEN |
| teacher:MANAS_LINEAR_50_PULLBACK | EXPANDING | 477 | -0.21 [-0.28, -0.14] (n=477, N_eff=109.0) | -0.14 [-0.21, -0.08] (n=477, N_eff=72.908) | -0.070 [-0.141, +0.002] | 0.54376 | UNPROVEN |
| teacher:MANAS_QUIET_BASE_BREAKOUT | EXPANDING | 2 | -1.11 (n=2, N_eff=2.0) | -0.27 (n=2, N_eff=2.0) | -0.834 — | 1.0 | INSUFFICIENT-N |
| teacher:MANAS_SVRO | EXPANDING | 12 | +0.20 [-0.17, +0.55] (n=12, N_eff=9.078) | +0.03 [-0.11, +0.19] (n=12, N_eff=11.0) | +0.171 [-0.249, +0.585] | 1.0 | INSUFFICIENT-N |
| teacher:MANAS_TREND_CONTINUATION | EXPANDING | 604 | -0.20 [-0.27, -0.13] (n=604, N_eff=87.207) | -0.13 [-0.19, -0.07] (n=604, N_eff=67.07) | -0.074 [-0.122, -0.029] | 0.052 | WEAK-IN-STATE |
| teacher:SAKATA_CHEAT_PIVOT | CHOPPY | 4 | -0.84 (n=4, N_eff=4.0) | -0.37 (n=4, N_eff=4.0) | -0.464 — | 1.0 | INSUFFICIENT-N |
| teacher:SAKATA_CONTRACTION_PIVOT | EXPANDING | 540 | -0.13 [-0.21, -0.06] (n=540, N_eff=106.415) | -0.13 [-0.17, -0.08] (n=540, N_eff=80.145) | -0.008 [-0.069, +0.055] | 1.0 | UNPROVEN |
| teacher:SAKATA_FLAG | EXPANDING | 958 | -0.14 [-0.20, -0.09] (n=958, N_eff=141.0) | -0.14 [-0.19, -0.09] (n=958, N_eff=75.183) | -0.004 [-0.049, +0.042] | 1.0 | UNPROVEN |
| teacher:SAKATA_FLUSH_RECLAIM | CHOPPY | 225 | -0.16 [-0.29, -0.03] (n=225, N_eff=97.048) | -0.08 [-0.15, -0.01] (n=225, N_eff=95.908) | -0.079 [-0.183, +0.026] | 0.98748 | UNPROVEN |
| teacher:SAKATA_OOPS_REVERSAL | CHOPPY | 5120 | -0.09 [-0.25, +0.08] (n=5120, N_eff=218.163) | -0.08 [-0.24, +0.07] (n=5118, N_eff=175.733) | -0.007 [-0.044, +0.026] | 1.0 | UNPROVEN |
| teacher:SAKATA_SHAKEOUT_RECLAIM | CHOPPY | 8338 | -0.09 [-0.15, -0.03] (n=8338, N_eff=215.755) | -0.06 [-0.11, +0.00] (n=8336, N_eff=143.829) | -0.032 [-0.049, -0.015] | 0.078 | WEAK-IN-STATE |
| teacher:SAKATA_STAGE2_PIVOT | EXPANDING | 565 | -0.10 [-0.16, -0.04] (n=565, N_eff=98.0) | -0.11 [-0.16, -0.06] (n=564, N_eff=63.444) | +0.012 [-0.046, +0.073] | 1.0 | UNPROVEN |
| teacher:UMANG_OVERSOLD_UNDERCUT | CHOPPY | 154 | -0.11 [-0.23, +0.01] (n=154, N_eff=60.009) | -0.03 [-0.12, +0.08] (n=154, N_eff=68.0) | -0.080 [-0.176, +0.007] | 0.54376 | UNPROVEN |
| teacher:UMANG_RECURSION | EXPANDING | 1144 | -0.29 [-0.41, -0.17] (n=1144, N_eff=145.0) | -0.25 [-0.37, -0.14] (n=1144, N_eff=61.473) | -0.038 [-0.108, +0.037] | 1.0 | UNPROVEN |
| teacher:UMANG_SPURT | EXPANDING | 150 | -0.17 [-0.29, -0.05] (n=150, N_eff=72.917) | -0.11 [-0.16, -0.05] (n=150, N_eff=58.929) | -0.060 [-0.174, +0.058] | 1.0 | UNPROVEN |

*The mechanical baseline is deliberately one rule for every engine. The literal `max(structure stop, entry - 2.0 ADR)` is the **tighter** of the two stops; it is not the mechanics test's wide-stop variant, which used `min(recorded stop, entry - 2.0 ADR)`. The tradeable cells are therefore a conservative common yardstick, not a proposed rule.*

### 3a. Reference: snipe / leader pullback (copied, not recomputed)

The first engine in the brief is the saved snipe / leader-pullback baseline; its numbers come from the two prior studies and are reproduced here only for comparison. They are not part of this census's FDR family, and the selection figure is in ADR units while the state split below is in R units, so they are not merged into the tables above.

| Item | Value | Source |
|---|---|---|
| Signals / filled | 3668 / 3384 | call autopsy |
| Selection lift D5 | +0.050 ADR [-0.010, +0.100], n=3381 | call autopsy §3.1 |
| Selection R D5 by state | CHOPPY +0.090R; EXPANDING -0.010R | call autopsy §3.5 |
| Net R baseline | -0.155R [-0.221, -0.093], n=3384 | mechanics test §2 |

The copied verdict is the one both prior studies reached: the selection lift is small and indistinguishable from zero at 5/10/20 sessions, while the trade mechanics and costs are negative. This census asks whether any *other* pick engine does better than that baseline.

## 4. EP / dEP by gap bucket

| Engine | State | Best h | Calls n | Lift [95% CI] | q | Verdict |
|---|---|---:|---:|---|---:|---|
| dep:12-20% | CHOPPY | D10 | 18 | +0.311 [-0.58, +1.12] | 1.0 | INSUFFICIENT-N |
| dep:12-20% | EXPANDING | D10 | 17 | +0.527 [-0.08, +1.27] | 0.69755 | INSUFFICIENT-N |
| dep:6-8% | CHOPPY | D10 | 35 | +0.388 [-0.14, +0.99] | 0.83473 | UNPROVEN |
| dep:6-8% | EXPANDING | D5 | 28 | +0.108 [-0.39, +0.58] | 1.0 | UNPROVEN |
| dep:8-12% | CHOPPY | D20 | 48 | +0.956 [-0.05, +2.04] | 0.52742 | UNPROVEN |
| dep:8-12% | EXPANDING | D20 | 22 | +1.048 [-0.04, +2.37] | 0.4862 | UNPROVEN |
| dep:<6% | CHOPPY | D20 | 135 | +0.455 [-0.01, +0.95] | 0.48565 | UNPROVEN |
| dep:<6% | EXPANDING | D1 | 124 | -0.046 [-0.14, +0.05] | 1.0 | UNPROVEN |
| ep:12-20% | CHOPPY | D20 | 28 | +1.161 [-0.49, +2.80] | 0.88358 | UNPROVEN |
| ep:12-20% | EXPANDING | D20 | 20 | +1.482 [+0.11, +3.81] | 0.32639 | UNPROVEN |
| ep:6-8% | CHOPPY | D1 | 68 | +0.126 [-0.12, +0.37] | 1.0 | UNPROVEN |
| ep:6-8% | EXPANDING | D10 | 33 | +0.422 [-0.35, +1.64] | 1.0 | UNPROVEN |
| ep:8-12% | CHOPPY | D20 | 63 | +1.397 [+0.38, +2.29] | 0.16 | UNPROVEN |
| ep:8-12% | EXPANDING | D20 | 32 | +0.995 [-0.36, +2.64] | 0.91082 | UNPROVEN |
| ep:<6% | CHOPPY | D1 | 206 | +0.090 [-0.06, +0.25] | 1.0 | UNPROVEN |
| ep:<6% | EXPANDING | D1 | 149 | +0.029 [-0.16, +0.22] | 1.0 | UNPROVEN |

*Each EP/dEP row aggregates both shapes inside its gap bucket (`gap` and `no_gap`), so it is not exactly the published ladder's gap-only cell. The membership itself was validated cell-for-cell by state x gap x shape against `ep.json` before aggregation. The tradeable metric uses the ladder's primary next-session-open fill; the ladder's high-touch trigger is not used.*

## 5. IPO by class and state

| Engine | State | Best h | Calls n | Lift [95% CI] | q | Verdict |
|---|---|---:|---:|---|---:|---|
| ipo:BOTTOM_CARVING | CHOPPY | D3 | 21 | +0.013 [-0.48, +0.44] | 1.0 | UNPROVEN |
| ipo:BOTTOM_CARVING | EXPANDING | D10 | 4 | +1.623 — | 1.0 | INSUFFICIENT-N |
| ipo:DEEP_NARROW | CHOPPY | D20 | 53 | +0.679 [-0.25, +1.66] | 0.83473 | UNPROVEN |
| ipo:DEEP_NARROW | EXPANDING | D20 | 8 | +0.703 [-0.82, +1.80] | 1.0 | INSUFFICIENT-N |
| ipo:DEEP_WIDE | CHOPPY | D10 | 2 | +1.153 — | 1.0 | INSUFFICIENT-N |
| ipo:SHALLOW_NARROW | CHOPPY | D20 | 183 | +0.680 [+0.22, +1.14] | 0.08211 | PROMISING-IN-STATE |
| ipo:SHALLOW_NARROW | EXPANDING | D20 | 93 | +1.119 [+0.38, +1.95] | 0.08211 | PROMISING-IN-STATE |
| ipo:UNKNOWN_CLASS | CHOPPY | D20 | 15 | +1.630 [+0.18, +3.20] | 0.28587 | INSUFFICIENT-N |
| ipo:UNKNOWN_CLASS | EXPANDING | D3 | 5 | -0.282 [-1.99, +0.89] | 1.0 | INSUFFICIENT-N |

*IPO episodes are de-duplicated; only 47 of 461 episodes fill on the next session under the producer's own trigger. Many class x state cells are empty or INSUFFICIENT-N. This table aggregates the published episodes across age buckets and signal types within a class x state; it is therefore not the same cell as the published class x age x state ladder.*

## 6. Teacher setups (28 native, intended states only)

| Setup | State | Best h | Calls n | Lift [95% CI] | q | Verdict |
|---|---|---:|---:|---|---:|---|
| CHHIRAG_CONTINUATION_PIVOT | EXPANDING | D20 | 695 | +0.252 [-0.04, +0.53] | 0.62082 | UNPROVEN |
| CHHIRAG_DEEP_BASE_LOW_CHEAT | CHOPPY | D3 | 16 | +0.038 [-0.45, +0.52] | 1.0 | INSUFFICIENT-N |
| CHHIRAG_DEPTH_DURATION_BREAKOUT | EXPANDING | D10 | 667 | +0.035 [-0.13, +0.21] | 1.0 | UNPROVEN |
| CHHIRAG_FIRST_POCKET_PIVOT | CHOPPY | D10 | 753 | +0.021 [-0.13, +0.19] | 1.0 | UNPROVEN |
| CHHIRAG_MOMENTUM_BURST | EXPANDING | D10 | 4 | +1.986 — | 1.0 | INSUFFICIENT-N |
| CHHIRAG_POWER_PLAY | EXPANDING | D20 | 337 | +0.418 [+0.10, +0.75] | 0.2179 | UNPROVEN |
| CHHIRAG_WIB_MOTHER_CHILD | CHOPPY | D5 | 77 | +0.188 [-0.11, +0.50] | 0.97863 | UNPROVEN |
| CHHIRAG_WIB_MOTHER_CHILD | EXPANDING | D20 | 52 | +0.514 [-0.19, +1.39] | 0.92229 | UNPROVEN |
| DALTON_3TO1_EOD | EXPANDING | D10 | 1873 | +0.112 [+0.01, +0.21] | 0.32178 | UNPROVEN |
| DALTON_ONE_TIMEFRAMING | EXPANDING | D10 | 4141 | +0.036 [-0.04, +0.11] | 1.0 | UNPROVEN |
| LAUNCH_PAD | CHOPPY | D20 | 4 | -0.434 — | 1.0 | INSUFFICIENT-N |
| LAUNCH_PAD | EXPANDING | D10 | 1 | +1.026 — | 1.0 | INSUFFICIENT-N |
| MANAS_BOTTOM_REVERSAL | CHOPPY | D20 | 2388 | -0.005 [-0.13, +0.12] | 1.0 | UNPROVEN |
| MANAS_INSIDE_WEEK_FRIDAY | EXPANDING | D1 | 337 | +0.075 [-0.03, +0.19] | 0.83473 | UNPROVEN |
| MANAS_LINEAR_50_PULLBACK | EXPANDING | D20 | 757 | +0.135 [-0.11, +0.38] | 1.0 | UNPROVEN |
| MANAS_QUIET_BASE_BREAKOUT | EXPANDING | D20 | 2 | +2.509 — | 1.0 | INSUFFICIENT-N |
| MANAS_SVRO | EXPANDING | D10 | 12 | +0.795 [-0.03, +1.58] | 0.50401 | INSUFFICIENT-N |
| MANAS_TREND_CONTINUATION | EXPANDING | D1 | 612 | +0.003 [-0.06, +0.06] | 1.0 | UNPROVEN |
| SAKATA_CHEAT_PIVOT | CHOPPY | D20 | 4 | +1.189 — | 1.0 | INSUFFICIENT-N |
| SAKATA_CONTRACTION_PIVOT | EXPANDING | D5 | 549 | +0.042 [-0.12, +0.20] | 1.0 | UNPROVEN |
| SAKATA_FLAG | EXPANDING | D20 | 960 | +0.019 [-0.24, +0.27] | 1.0 | UNPROVEN |
| SAKATA_FLUSH_RECLAIM | CHOPPY | D1 | 410 | -0.043 [-0.12, +0.04] | 1.0 | UNPROVEN |
| SAKATA_OOPS_REVERSAL | CHOPPY | D20 | 7490 | +0.017 [-0.05, +0.08] | 1.0 | UNPROVEN |
| SAKATA_SHAKEOUT_RECLAIM | CHOPPY | D1 | 18123 | -0.024 [-0.04, -0.01] | 0.03714 | WEAK-IN-STATE |
| SAKATA_STAGE2_PIVOT | EXPANDING | D20 | 561 | +0.555 [+0.25, +0.87] | 0.03714 | PROMISING-IN-STATE |
| UMANG_OVERSOLD_UNDERCUT | CHOPPY | D1 | 224 | -0.017 [-0.13, +0.08] | 1.0 | UNPROVEN |
| UMANG_RECURSION | EXPANDING | D10 | 2064 | +0.023 [-0.07, +0.11] | 1.0 | UNPROVEN |
| UMANG_SPURT | EXPANDING | D10 | 254 | +0.081 [-0.35, +0.53] | 1.0 | UNPROVEN |

*Two native setups fired no signal in this sample (SAKATA_SAN_PO_DELIVERY, UMANG_EP_GAP_VOLUME); they are absent from the table and INSUFFICIENT-N by construction. The pooled teacher engine is not shown as a separate FDR trial because it is the sum of the 28 setup rows above.*

## 7. Presence and footprint detail

| Engine | State | Best h | Calls n | Lift [95% CI] | q | Verdict |
|---|---|---:|---:|---|---:|---|
| footprint_absorb | CHOPPY | D10 | 1393 | +0.069 [-0.05, +0.20] | 1.0 | UNPROVEN |
| footprint_absorb | EXPANDING | D3 | 704 | +0.050 [-0.06, +0.16] | 1.0 | UNPROVEN |
| footprint_accdist | CHOPPY | D20 | 14966 | +0.110 [+0.05, +0.17] | 0.03714 | PROMISING-IN-STATE |
| footprint_accdist | EXPANDING | D20 | 6743 | +0.045 [-0.03, +0.12] | 1.0 | UNPROVEN |
| footprint_hv1 | CHOPPY | D1 | 2083 | +0.058 [+0.01, +0.10] | 0.22045 | UNPROVEN |
| footprint_hv1 | EXPANDING | D20 | 831 | +0.100 [-0.13, +0.32] | 1.0 | UNPROVEN |
| footprint_vdu_red | CHOPPY | D1 | 3201 | -0.019 [-0.04, +0.00] | 0.68127 | UNPROVEN |
| footprint_vdu_red | EXPANDING | D1 | 2244 | -0.022 [-0.05, +0.01] | 0.78881 | UNPROVEN |
| footprint_volstep50 | CHOPPY | D20 | 27453 | +0.038 [+0.00, +0.07] | 0.33079 | UNPROVEN |
| footprint_volstep50 | EXPANDING | D1 | 13026 | -0.007 [-0.02, +0.01] | 1.0 | UNPROVEN |
| presence | CHOPPY | D1 | 468 | -0.047 [-0.23, +0.11] | 1.0 | UNPROVEN |
| presence | EXPANDING | D20 | 180 | +0.167 [-0.47, +0.77] | 1.0 | UNPROVEN |

### 7a. Phase split (descriptive, no FDR)

The same selection metric split by router phase. Phase is not the primary family, so no q value is attached; rows are shown only where n >= 30 and there are at least 5 sessions. The state verdicts above are the tested cells.

| Engine | Phase | Best h | Calls n | Sessions | Lift [95% CI] | Verdict |
|---|---|---:|---:|---:|---|---|
| ep:8-12% | BOUNCE | D20 | 35 | 27 | +0.974 [-0.24, +2.37] | UNPROVEN |
| ep:8-12% | FAILED_RALLY | D20 | 30 | 23 | +1.451 [+0.39, +2.49] | UNPROVEN |
| footprint_accdist | BOUNCE | D20 | 7650 | 159 | +0.128 [+0.06, +0.20] | UNPROVEN |
| footprint_accdist | FAILED_RALLY | D20 | 5494 | 142 | +0.111 [-0.01, +0.22] | UNPROVEN |
| footprint_accdist | FLUSH | D3 | 1576 | 59 | +0.043 [-0.03, +0.11] | UNPROVEN |
| footprint_accdist | ROTATION | D20 | 4765 | 117 | +0.083 [-0.02, +0.19] | UNPROVEN |
| footprint_accdist | TREND | D1 | 2422 | 60 | -0.010 [-0.06, +0.04] | UNPROVEN |
| footprint_vdu_red | BOUNCE | D1 | 1700 | 156 | -0.025 [-0.06, +0.01] | UNPROVEN |
| footprint_vdu_red | FAILED_RALLY | D1 | 674 | 129 | -0.009 [-0.06, +0.05] | UNPROVEN |
| footprint_vdu_red | FLUSH | D1 | 236 | 51 | -0.053 [-0.15, +0.04] | UNPROVEN |
| footprint_vdu_red | ROTATION | D1 | 1855 | 117 | -0.021 [-0.05, +0.01] | UNPROVEN |
| footprint_vdu_red | TREND | D3 | 980 | 60 | -0.009 [-0.08, +0.06] | UNPROVEN |
| ipo:DEEP_NARROW | FAILED_RALLY | D20 | 30 | 13 | +1.341 [+0.01, +2.76] | UNPROVEN |
| ipo:SHALLOW_NARROW | BOUNCE | D20 | 69 | 39 | +1.088 [+0.30, +1.95] | UNPROVEN |
| ipo:SHALLOW_NARROW | FAILED_RALLY | D20 | 72 | 35 | +0.680 [+0.03, +1.44] | UNPROVEN |
| ipo:SHALLOW_NARROW | FLUSH | D3 | 34 | 17 | +0.425 [+0.12, +0.73] | UNPROVEN |
| ipo:SHALLOW_NARROW | ROTATION | D10 | 70 | 36 | +0.611 [+0.09, +1.21] | UNPROVEN |
| ipo:SHALLOW_NARROW | TREND | D20 | 41 | 20 | +1.399 [+0.00, +3.05] | UNPROVEN |
| teacher:MANAS_TREND_CONTINUATION | BOUNCE | D1 | 338 | 69 | -0.007 [-0.09, +0.07] | UNPROVEN |
| teacher:MANAS_TREND_CONTINUATION | TREND | D3 | 258 | 47 | +0.026 [-0.16, +0.20] | UNPROVEN |
| teacher:SAKATA_SHAKEOUT_RECLAIM | BOUNCE | D20 | 1594 | 59 | +0.079 [-0.13, +0.26] | UNPROVEN |
| teacher:SAKATA_SHAKEOUT_RECLAIM | FAILED_RALLY | D1 | 10370 | 146 | -0.026 [-0.05, -0.01] | UNPROVEN |
| teacher:SAKATA_SHAKEOUT_RECLAIM | FLUSH | D20 | 1691 | 50 | +0.029 [-0.11, +0.19] | UNPROVEN |
| teacher:SAKATA_SHAKEOUT_RECLAIM | ROTATION | D1 | 4046 | 116 | -0.037 [-0.06, -0.01] | UNPROVEN |
| teacher:SAKATA_STAGE2_PIVOT | BOUNCE | D20 | 263 | 45 | +0.347 [-0.02, +0.67] | UNPROVEN |
| teacher:SAKATA_STAGE2_PIVOT | TREND | D20 | 287 | 49 | +0.748 [+0.27, +1.30] | UNPROVEN |

*The phase table covers only the engines that produced a PROMISING or WEAK state cell; adding every engine x phase x horizon would be an unrewarded second search. No phase cell is used for the forward candidates.*

## 8. Where, if anywhere, does SatMaps pick better than chance?

The only defensible reading is conditional and narrow. The cells below clear the predeclared bar after controls and FDR. They are still spent-sample observations: the census tried every engine x state x horizon in one family, so a q just under 0.10 is a candidate for forward paper, not a proven edge.

- **ipo:SHALLOW_NARROW in EXPANDING at D20**: +1.12 [+0.38, +1.95] (n=93, N_eff=47.0) ADR lift, q=0.08211, 47 sessions.
- **ep:8-12% in CHOPPY at D1**: +0.76 [+0.42, +1.09] (n=68, N_eff=58.0) ADR lift, q=0.03714, 58 sessions.
- **ep:8-12% in CHOPPY at D3**: +0.75 [+0.28, +1.23] (n=67, N_eff=57.0) ADR lift, q=0.06118, 57 sessions.
- **ipo:SHALLOW_NARROW in CHOPPY at D20**: +0.68 [+0.22, +1.14] (n=183, N_eff=94.0) ADR lift, q=0.08211, 94 sessions.
- **teacher:SAKATA_STAGE2_PIVOT in EXPANDING at D20**: +0.55 [+0.25, +0.87] (n=561, N_eff=87.338) ADR lift, q=0.03714, 99 sessions.
- **teacher:SAKATA_STAGE2_PIVOT in EXPANDING at D10**: +0.35 [+0.14, +0.57] (n=563, N_eff=85.488) ADR lift, q=0.03714, 99 sessions.
- **footprint_accdist in CHOPPY at D20**: +0.11 [+0.05, +0.17] (n=14966, N_eff=302.96) ADR lift, q=0.03714, 370 sessions.

**WEAK-IN-STATE cells** (negative lift with a CI entirely below zero after FDR). These are the mirror image: the engine's picks underperformed matched random names in that state and horizon.

| Engine | State | h | Calls n | Sessions | Lift [95% CI] | q |
|---|---|---:|---:|---:|---|---:|
| footprint_vdu_red | EXPANDING | D20 | 2224 | 158 | -0.414 [-0.54, -0.28] | 0.03714 |
| footprint_vdu_red | EXPANDING | D10 | 2238 | 158 | -0.248 [-0.34, -0.16] | 0.03714 |
| footprint_vdu_red | CHOPPY | D20 | 3137 | 339 | -0.233 [-0.36, -0.11] | 0.03714 |
| teacher:MANAS_TREND_CONTINUATION | EXPANDING | D5 | 611 | 122 | -0.231 [-0.37, -0.09] | 0.03714 |
| ipo:DEEP_NARROW | CHOPPY | D1 | 89 | 38 | -0.214 [-0.33, -0.09] | 0.03714 |
| footprint_vdu_red | CHOPPY | D10 | 3182 | 349 | -0.174 [-0.26, -0.10] | 0.03714 |
| footprint_vdu_red | EXPANDING | D5 | 2243 | 158 | -0.114 [-0.17, -0.05] | 0.06118 |
| footprint_vdu_red | CHOPPY | D5 | 3191 | 352 | -0.107 [-0.17, -0.05] | 0.03714 |
| footprint_vdu_red | CHOPPY | D3 | 3194 | 353 | -0.070 [-0.11, -0.03] | 0.03714 |
| teacher:SAKATA_SHAKEOUT_RECLAIM | CHOPPY | D5 | 17767 | 376 | -0.049 [-0.08, -0.02] | 0.03714 |
| teacher:SAKATA_SHAKEOUT_RECLAIM | CHOPPY | D3 | 18029 | 378 | -0.040 [-0.06, -0.02] | 0.06118 |
| teacher:SAKATA_SHAKEOUT_RECLAIM | CHOPPY | D1 | 18123 | 380 | -0.024 [-0.04, -0.01] | 0.03714 |

There is no single repeated shape behind the positives. The EP 8-12% CHOPPY edge is strongest at D1-D3 (the D20 mean is also positive but its q is 0.16); the IPO SHALLOW_NARROW and SAKATA_STAGE2_PIVOT edges are strongest at D20. What they share is that they are conditional on a state plus a gap/class, and that their sample is one spent period.

Selection and tradeability disagree in both directions. **SAKATA_STAGE2_PIVOT** has a positive D10/D20 selection lift in EXPANDING, but under the common mechanics its lift is only +0.012R (UNPROVEN): the names moved more than controls, but not in a way the common trade rule kept. **EP 8-12% CHOPPY** is the one cell where both readings agree: +0.449R tradeable lift [+0.136, +0.790], q=0.087. **Footprint accdist CHOPPY** has a tiny selection lift (+0.110 ADR on 14,966 signals) and an even smaller tradeable lift (+0.014R, UNPROVEN). The only other mechanics PROMISING cell is volstep50 CHOPPY (+0.021R on 28,908 trades), far too small to be a strategy on its own.

This is what a selection census should say: the flagged *names* sometimes beat matched random names, but a positive selection term is not a trade edge until entry, stop, exit and costs are applied. The mechanics table is the honest second test, and only one of the seven selection positives survives it.

## 9. Method, provenance and limits

- Bars: local NSE bhavcopy via `web/tools/bhav_store.py` (2024-06-01 .. 2026-11-03); EQ preferred over BE. Signal membership uses only data at or before the signal session; future bars measure the outcome only.
- Controls: seeded random draw from the same date and trailing-20-session liquidity tier, with ADR20 within 0.5-2.0x the call's; nearest by ADR when fewer than 20 qualify. The call symbol is excluded. The same seed is used for every horizon of a call.
- Selection metric: close-to-close forward return in the stock's own trailing ADR20 units. It is unmanaged: no stop, no fill, no cost. It answers only whether the flagged names moved more than matched random names. Any split/bonus scale break inside the holding window (a close outside 0.55-1.80x the prior close) voids that horizon for the call and for its controls.
- ADR floor: a call or control with ADR20 below 0.5% is dropped. A fixed-price or fund-like row with ADR near zero turns a 1% move into hundreds of ADR units and makes the unit meaningless; the floor removed 473 raw events before the ETF-universe rebuild and 1 after it. It is a data-quality guard, not a selection rule.
- Mechanics metric: buy-stop at the engine's recorded trigger where it has one, else next open; stop = max(structure stop, entry - 2.0 ADR20); constant rupee risk; time3 exit (stop-first each bar, day-3 close below entry + 0.5R, else day-5 close); `tier_costs`.
- Cluster bootstrap: date-cluster resampling, 2,000 draws. N_eff is computed on the per-session mean-lift series with the Bartlett-weighted autocorrelation formula in `tools/testlab/polykit/stats.py`.
- Presence: the three daily archives are forward-only snapshots and are labelled `archive`; the monthly replay uses `presence.build(session=..., ctx=...)` and is labelled `asof_recompute`. The replay reproduces the 2026-10-30 and 2026-11-03 archives exactly; the 2026-10-26 archive predates the current constants and does not reproduce (32 vs 101 non-NOISE names), so it is treated as a published forward-only record, not as a replay check. The as-of replay is a systematic month-end sample (one session per calendar month), not every session; a full daily replay of the presence engine is about 40-120 s per session and was not run. A 2026-11-04 archive exists but is outside the bar snapshot and is not used. The earliest replay month (2025-08) produced no eligible rows because its feature window is warm-up.
- EP/dEP: rebuilt from `build_ep` and validated cell-for-cell against the published `ep.json` ladder (1,049 observations, 19 non-empty state x gap x shape cells, exact). dEP uses the producer's own D3-D15 held / SMA20 / drift rule.
- IPO: the published de-duplicated 461-episode study events, by class and state; trigger and base-low come from the study. Fills are sparse (47), so most IPO cells are INSUFFICIENT-N by construction.
- Counts on real data: EP/dEP 1,049; IPO 461 episodes (47 fills); presence 737 rows over 17 sessions; teacher 44,078 signals after a 5-session cooldown; footprint flags 75,344 signals after a 5-session cooldown. The EP membership reproduces ep.json cell-for-cell; the IPO count and fill count are read from the published study; the presence rebuild matches the 2026-10-30 and 2026-11-03 archives, while 2026-10-26 predates the current constants.
- Teachers: the 28 setups classified natively as-of; each detect call sees only bars at or before its session and only runs in the setup's intended router x phase states. A 5-session per-symbol cooldown removes overlapping repeat signals. The panel universe excludes the NSE ETF list and applies Rs 5 Cr trailing turnover and Rs 20 price floors; a residual fund-like symbol can remain if it is absent from that list.
- Footprint flags: `footprint.py`'s HV1, volstep50, vdu_red, absorb and accdist detectors on as-of bars, evaluated on the trailing-liquidity universe; 5-session per-symbol cooldown. HV1/volstep use the adjusted volume chain; the rest use the same footprint kernel as the product, including the absorb deal cross-check from the structure inputs.
- Trials: every engine x state x horizon selection cell and every engine x state mechanics cell is written to the local trial log. `tools/testlab/polykit/trials.py` was not used because its BH pool is every polykit trial ever run, not this predeclared census family; using it would change other studies' q values.
- Not done: no holdout (the whole span is the spent sample), no intraday order proof, no pre-session publication proof for the archives, no `.env` read, no nightly, no port process touched, no `web/public/data` write.

## 10. Forward paper candidates

The PROMISING-IN-STATE triples were written to `design/data/pe_forward_candidates.json`:

- `ep` in CHOPPY at D1: selection lift +0.759 ADR [+0.417, +1.089], n=68, sessions=58, N_eff=58.0, BH q=0.03714; tradeable lift +0.449R (PROMISING-IN-STATE)
- `ep` in CHOPPY at D3: selection lift +0.748 ADR [+0.285, +1.234], n=67, sessions=57, N_eff=57.0, BH q=0.06118; tradeable lift +0.449R (PROMISING-IN-STATE)
- `footprint_accdist` in CHOPPY at D20: selection lift +0.110 ADR [+0.051, +0.167], n=14966, sessions=370, N_eff=302.96, BH q=0.03714; tradeable lift +0.014R (UNPROVEN)
- `ipo` in CHOPPY at D20: selection lift +0.680 ADR [+0.224, +1.135], n=183, sessions=94, N_eff=94.0, BH q=0.08211; tradeable lift +0.223R (UNPROVEN)
- `ipo` in EXPANDING at D20: selection lift +1.119 ADR [+0.380, +1.946], n=93, sessions=47, N_eff=47.0, BH q=0.08211; tradeable lift -0.321R (INSUFFICIENT-N)
- `teacher` in EXPANDING at D10: selection lift +0.352 ADR [+0.145, +0.569], n=563, sessions=99, N_eff=85.488, BH q=0.03714; tradeable lift +0.012R (UNPROVEN)
- `teacher` in EXPANDING at D20: selection lift +0.555 ADR [+0.246, +0.872], n=561, sessions=99, N_eff=87.338, BH q=0.03714; tradeable lift +0.012R (UNPROVEN)

## 11. Reproduce

```text
python tools/testlab/diagnostics/selection_census.py
# only when the intermediate membership files are absent (about 1.5 h):
python tools/testlab/diagnostics/selection_census.py --build-memberships
python -m pytest tools/testlab/diagnostics/test_selection_census.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_sel
```


# Presence-pullback study, 2026-10-31

Status: exploratory, not a registry input. Pre-registration sha256 (protocol): `7c9fd3bcf2deab529d8bdcaa621bd45bc285885a96295166fdcd3b2c4d022f0f`; file sha256: `c2affb449b9948d691247e54beb11a00c0b5fab75ba72f3d374abfa3d3675abc`. Prereg written before any outcome was computed (Certain: runner refuses without it).

## 1. Window, signals, fills
Window 2025-10-21 to 2026-10-27 (250 sessions); scored signals 2025-10-21 to 2026-10-14 (last 8 sessions censored). Pool: 205,610 liquid stock-days.

| signal | events scored | per session mean / median / max |
|---|---|---|
| >=5 flags | 2380 | 9.83 / 9.0 / 35 |
| >=6 flags | 1252 | 5.17 / 5.0 / 18 |

Fill rate (filled / (filled + not filled)); voids are corporate-action or data gaps:

| signal | P1 | P1-sens | P2 | C1 | P1-touch |
|---|---|---|---|---|---|
| S5 | 77.0% | 75.0% | 72.8% | 100.0% | 77.2% |
| S6 | 73.9% | 71.8% | 75.8% | 99.9% | 74.2% |

## 2. Main table (net of tier costs; R = 1 ADR stop)

| sig | entry | exit | n fill | fill % | mean net R [CI95 wider-of-two] | net % | win % | p05 / p95 R | lift vs random [CI] | q | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| S5 | P1 | T15 | 1806 | 77 | -0.175 [-0.246, -0.092] | -0.45 | 39 | -1.26 / +1.44 | +0.046 [-0.009, +0.100] | 0.001 | NO EDGE SEEN |
| S5 | P1 | T20 | 1806 | 77 | -0.193 [-0.274, -0.112] | -0.50 | 34 | -1.27 / +1.92 | +0.047 [-0.015, +0.109] | 0.001 | NO EDGE SEEN |
| S5 | P1 | D5 | 1806 | 77 | -0.199 [-0.297, -0.098] | -0.51 | 32 | -1.27 / +3.00 | +0.048 [-0.025, +0.118] | 0.001 | NO EDGE SEEN |
| S5 | P1s | T15 | 1759 | 75 | -0.207 [-0.278, -0.134] | -0.57 | 38 | -1.26 / +1.43 | +0.037 [-0.016, +0.090] | 0.001 | NO EDGE SEEN |
| S5 | P1s | T20 | 1759 | 75 | -0.226 [-0.305, -0.148] | -0.62 | 33 | -1.27 / +1.92 | +0.037 [-0.024, +0.100] | 0.001 | NO EDGE SEEN |
| S5 | P1s | D5 | 1759 | 75 | -0.241 [-0.336, -0.134] | -0.66 | 30 | -1.27 / +2.91 | +0.029 [-0.040, +0.099] | 0.001 | NO EDGE SEEN |
| S5 | P2 | T15 | 1709 | 73 | -0.231 [-0.306, -0.154] | -0.58 | 36 | -1.27 / +1.43 | -0.097 [-0.154, -0.037] | 0.001 | NO EDGE SEEN |
| S5 | P2 | T20 | 1709 | 73 | -0.241 [-0.323, -0.154] | -0.60 | 33 | -1.28 / +1.92 | -0.088 [-0.151, -0.024] | 0.001 | NO EDGE SEEN |
| S5 | P2 | D5 | 1709 | 73 | -0.259 [-0.362, -0.153] | -0.64 | 30 | -1.29 / +2.81 | -0.103 [-0.175, -0.030] | 0.001 | NO EDGE SEEN |
| S5 | C1 | T15 | 2346 | 100 | -0.211 [-0.271, -0.149] | -0.61 | 38 | -1.26 / +1.42 | +0.004 [-0.044, +0.054] | 0.001 | NO EDGE SEEN |
| S5 | C1 | T20 | 2346 | 100 | -0.231 [-0.308, -0.162] | -0.65 | 32 | -1.27 / +1.91 | +0.003 [-0.053, +0.060] | 0.001 | NO EDGE SEEN |
| S5 | C1 | D5 | 2346 | 100 | -0.236 [-0.329, -0.142] | -0.67 | 28 | -1.28 / +3.30 | +0.004 [-0.065, +0.074] | 0.001 | NO EDGE SEEN |
| S6 | P1 | T15 | 911 | 74 | -0.208 [-0.295, -0.122] | -0.59 | 38 | -1.26 / +1.43 | +0.030 [-0.046, +0.110] | 0.001 | NO EDGE SEEN |
| S6 | P1 | T20 | 911 | 74 | -0.211 [-0.313, -0.103] | -0.57 | 34 | -1.26 / +1.92 | +0.044 [-0.043, +0.132] | 0.001 | NO EDGE SEEN |
| S6 | P1 | D5 | 911 | 74 | -0.231 [-0.348, -0.107] | -0.64 | 30 | -1.26 / +2.87 | +0.030 [-0.076, +0.133] | 0.002 | NO EDGE SEEN |
| S6 | P1s | T15 | 885 | 72 | -0.244 [-0.335, -0.159] | -0.72 | 37 | -1.26 / +1.43 | +0.019 [-0.055, +0.092] | 0.001 | NO EDGE SEEN |
| S6 | P1s | T20 | 885 | 72 | -0.248 [-0.352, -0.140] | -0.70 | 33 | -1.26 / +1.91 | +0.029 [-0.057, +0.115] | 0.001 | NO EDGE SEEN |
| S6 | P1s | D5 | 885 | 72 | -0.283 [-0.402, -0.156] | -0.83 | 29 | -1.26 / +2.83 | -0.001 [-0.097, +0.104] | 0.001 | NO EDGE SEEN |
| S6 | P2 | T15 | 934 | 76 | -0.213 [-0.297, -0.121] | -0.54 | 36 | -1.26 / +1.44 | -0.083 [-0.159, -0.001] | 0.001 | NO EDGE SEEN |
| S6 | P2 | T20 | 934 | 76 | -0.212 [-0.320, -0.106] | -0.52 | 33 | -1.26 / +1.93 | -0.067 [-0.159, +0.028] | 0.001 | NO EDGE SEEN |
| S6 | P2 | D5 | 934 | 76 | -0.227 [-0.353, -0.097] | -0.55 | 31 | -1.26 / +2.99 | -0.079 [-0.186, +0.033] | 0.003 | NO EDGE SEEN |
| S6 | C1 | T15 | 1231 | 100 | -0.228 [-0.298, -0.154] | -0.70 | 37 | -1.25 / +1.42 | -0.004 [-0.066, +0.062] | 0.001 | NO EDGE SEEN |
| S6 | C1 | T20 | 1231 | 100 | -0.252 [-0.339, -0.168] | -0.77 | 31 | -1.26 / +1.91 | -0.009 [-0.086, +0.062] | 0.001 | NO EDGE SEEN |
| S6 | C1 | D5 | 1231 | 100 | -0.282 [-0.388, -0.170] | -0.86 | 26 | -1.27 / +3.20 | -0.032 [-0.122, +0.061] | 0.001 | NO EDGE SEEN |

Context (quoted, not recomputed): July-Oct study next-open/day-5 close -0.79% net (n 1,538); Phase 1 PRESENCE_T1 buy-stop E1|X1 -0.073R [-0.104, -0.043].

## 3. Touch vs trade-through (S5, P1)

| exit | fill % through | fill % touch | n through / touch / touch-only | mean R through | mean R touch | touch-only fills mean R | flattery (touch - through) |
|---|---|---|---|---|---|---|---|
| T15 | 77.0 | 77.2 | 1806 / 1813 / 7 | -0.175 | -0.173 | +0.563 | +0.003 |
| T20 | 77.0 | 77.2 | 1806 / 1813 / 7 | -0.193 | -0.192 | +0.125 | +0.001 |
| D5 | 77.0 | 77.2 | 1806 / 1813 / 7 | -0.199 | -0.195 | +0.841 | +0.004 |

## 4. Halves, regime, tier (S5, P1; descriptive, no verdicts)

| exit | half1 mean R (n) | half2 mean R (n) | FLUSH | STRIKE | RECOVERY | NORMAL | ge50cr | 10to50cr | lt10cr |
|---|---|---|---|---|---|---|---|---|---|
| T15 | -0.193 (864) | -0.160 (942) | -0.34 (66) | -0.26 (180) | +0.00 (456) | -0.23 (1104) | -0.15 (508) | -0.14 (869) | -0.29 (429) |
| T20 | -0.228 (864) | -0.162 (942) | -0.39 (66) | -0.31 (180) | +0.00 (456) | -0.24 (1104) | -0.15 (508) | -0.17 (869) | -0.28 (429) |
| D5 | -0.222 (864) | -0.178 (942) | -0.36 (66) | -0.29 (180) | +0.01 (456) | -0.26 (1104) | -0.10 (508) | -0.19 (869) | -0.34 (429) |

Descriptive variants (no verdict cells), P1 T15 mean net R: signal-day-low stop S5 -0.117 [-0.190, -0.048], S6 -0.107 [-0.177, -0.035]; target credited on the fill day (optimistic) S5 -0.115 [-0.187, -0.039], S6 -0.088 [-0.170, +0.003].

## 5. Answer
1. No, not with these definitions. 24 of 24 verdict cells are NO EDGE SEEN; absolute mean net R runs -0.283 to -0.175 (best cell S5|P1|T15: -0.175 [-0.246, -0.092]). Certain (from this run).
2. Pullback vs random: P1/P1-sens lift is -0.001 to +0.048 R, CI95 includes 0 in 12 of 12 cells (Likely: small positive, unproven). The deeper P2 limit is worse than random in S5 (lift -0.103 to -0.088, CI excludes 0). P1 fills 77% of S5 signals.
3. Why negative: matched random liquid stock-days score -0.261 to -0.221 R under the same stop, exit and costs, so the point-estimate gain of the Presence entry over random is about 0.05 R at best. Touch vs trade-through moves S5/P1/T15 by +0.0025 R (7 touch-only fills of 1813): at a one-tick trade-through the old touch rule flatters little.

Limits: one 250-session retrospective window, overlapping outcomes. Unverified: out-of-sample behaviour. All 24 cells have q <= 0.10 as a two-sided test of mean = 0, i.e. significantly NEGATIVE; PROMISING also needs CI-low > 0.

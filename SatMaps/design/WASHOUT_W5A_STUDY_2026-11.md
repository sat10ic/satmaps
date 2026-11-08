# WASHOUT honest re-test (EGE W5a), 2026-11

Status: EXPLORATORY. Nothing here is a registry input and no cell is called proven. Node EGE_W5A. Script `tools/testlab/study_washout_w5a.py`, numbers `design/data/washout_w5a/results.json`, tests `tools/testlab/test_study_washout_w5a.py`. Pre-registration `design/data/washout_w5a/prereg.json`, protocol sha256 `e278ac9a953e6721a36348184641934a221e873c75c6a9980eee022b431fff1a` (written before any outcome; the runner refuses without it).

Script drift after pre-registration: YES (script sha256 `5ecb759de467` now; `3c81de2e57e9` recorded at write; the pre-M3 script was `6403f237…`, edited after the 00:00 results per the final audit). The 2026-11-01 M3 edit added the script-hash guard and runs.log, so the runner now refuses to run; no runs.log entry predates this report, and the drift is disclosed, not re-verified by a rerun.

## 1. What was run
- Signal: Phase 1 WASHOUT_RSI2 unchanged (same code path), liquid universe, per-stock cooldown 5. Signals 17042; resolved 16771 (censored last sessions 189, corporate-action voids 82).
- Windows (signal sessions): ALL 2023-11-01 to 2026-10-12; PRE 2023-11-01 to 2025-10-20 (not in Phase 1, the only fresh evidence); P1 2025-10-21 to 2026-10-12 (Phase 1 window).
- **Locked year (2025-11-01 to 2026-10-27):** P1 sits inside it. It was not used for anything new beyond what Phase 1 already used: the same signals and the same bars, only the fill, exit and cost rules and the declared axes differ. No new signal family, universe or parameter was tuned on it; every number there is a re-scoring of Phase 1 events. The extended run adds 2023-11-01 to 2025-10-20, which is outside the lock.
- Fills: limit = close - 0.75 ADR floored to a 0.05 tick. `tt` (primary): fills when the next open is below the limit (at the open) or the next low is at least one tick through it (at the limit). `touch` (Phase 1 rule): low <= limit. `tt05`: trade-through of max(tick, 0.05 ADR). Lower-circuit sessions never fill. Same-bar stop and target is a stop; open through the stop exits at the open; a gap fill with the open already through the stop exits at the fill-day low; a target needs a trade-through and is never taken on the fill bar. 1R = limit - stop (planned), so a gap-down fill cannot shrink the denominator.
- Exits (max 10 sessions): X4 first close > SMA5; X_EMA50 take profit at the untapped overhead Daily EMA50 when the stock is below a flat/falling EMA50, else hold to session 10; X10 = X4 capped by that ceiling. Stop = Phase 1 generic stop.
- Costs: `snipe_ledger.tier_costs` (0.10 % buy + 0.15 % sell = the ~0.24-0.25 % delivery round trip, plus tiered slippage). A +0.10 %/side stress is reported.
- Controls: 80 random same-session same-tier non-washout stocks per event, each given the event's own stop and target distance in ADR units and the same fill and exit rules. Events without controls 0, same-session fallback 0.
- CI = the wider of the date-clustered and stock-clustered bootstrap (2000 resamples). BH q across all cells of the window, absolute and lift separately. Partial pooling (in JSON as `shrunk_*`) for n < 100.

## 2. Headline: all signals, no axis filter (window ALL)

| Fill | Exit | n filled | Fill rate | Mean net R [CI95 wider] | Median | P(win) | Cost-stress mean | Lift vs control [CI95] | ADR-unit mean | Halves (mean) | q_abs | q_lift | Verdict ALL | Verdict P1 | Verdict PRE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| touch | X4 | 3523 | 0.21 | -0.071 [-0.177, +0.058] | -1.067 | 0.42 | -0.147 | +0.068 [+0.016, +0.119] | -0.051 | -0.096 / -0.041 | 0.620 | 0.062 | **LIFT ONLY** | LIFT ONLY | NO EDGE SEEN |
| touch | X_EMA50 | 3523 | 0.21 | +0.004 [-0.175, +0.207] | -1.102 | 0.29 | -0.072 | +0.104 [+0.019, +0.191] | +0.006 | +0.096 / -0.103 | 1.000 | 0.084 | **LIFT ONLY** | NO EDGE SEEN | NO EDGE SEEN |
| touch | X10 | 3523 | 0.21 | -0.071 [-0.182, +0.047] | -1.067 | 0.42 | -0.147 | +0.068 [+0.014, +0.118] | -0.051 | -0.096 / -0.041 | 0.607 | 0.088 | **LIFT ONLY** | LIFT ONLY | NO EDGE SEEN |
| tt | X4 | 3486 | 0.21 | -0.075 [-0.178, +0.044] | -1.068 | 0.42 | -0.151 | +0.066 [+0.015, +0.116] | -0.055 | -0.098 / -0.049 | 0.548 | 0.088 | **LIFT ONLY** | LIFT ONLY | NO EDGE SEEN |
| tt | X_EMA50 | 3486 | 0.21 | -0.008 [-0.182, +0.180] | -1.103 | 0.29 | -0.084 | +0.095 [+0.012, +0.180] | -0.004 | +0.087 / -0.120 | 1.000 | 0.113 | **NO EDGE SEEN** | NO EDGE SEEN | NO EDGE SEEN |
| tt | X10 | 3486 | 0.21 | -0.075 [-0.183, +0.039] | -1.068 | 0.42 | -0.151 | +0.066 [+0.018, +0.115] | -0.055 | -0.098 / -0.049 | 0.566 | 0.083 | **LIFT ONLY** | LIFT ONLY | NO EDGE SEEN |
| tt05 | X4 | 3106 | 0.19 | -0.128 [-0.234, -0.011] | -1.075 | 0.40 | -0.204 | +0.068 [+0.014, +0.122] | -0.094 | -0.155 / -0.095 | 0.210 | 0.080 | **LIFT ONLY** | LIFT ONLY | NO EDGE SEEN |
| tt05 | X_EMA50 | 3106 | 0.19 | -0.077 [-0.245, +0.112] | -1.106 | 0.27 | -0.154 | +0.091 [-0.000, +0.182] | -0.055 | +0.021 / -0.195 | 0.722 | 0.169 | **NO EDGE SEEN** | NO EDGE SEEN | NO EDGE SEEN |
| tt05 | X10 | 3106 | 0.19 | -0.128 [-0.236, -0.009] | -1.075 | 0.40 | -0.204 | +0.069 [+0.017, +0.120] | -0.094 | -0.155 / -0.095 | 0.210 | 0.080 | **LIFT ONLY** | LIFT ONLY | NO EDGE SEEN |

Window split of the primary fill (`tt`):

| Exit | Window | n | Mean net R [CI95] | Lift [CI95] | Halves |
|---|---|---|---|---|---|
| X4 | PRE | 2456 | -0.112 [-0.249, +0.035] | +0.024 [-0.036, +0.085] | -0.001 / -0.263 |
| X4 | P1 | 1030 | +0.012 [-0.127, +0.170] | +0.168 [+0.081, +0.250] | -0.079 / +0.079 |
| X4 | ALL | 3486 | -0.075 [-0.178, +0.044] | +0.066 [+0.015, +0.116] | -0.098 / -0.049 |
| X_EMA50 | PRE | 2456 | +0.041 [-0.182, +0.294] | +0.093 [-0.011, +0.207] | +0.297 / -0.308 |
| X_EMA50 | P1 | 1030 | -0.123 [-0.301, +0.070] | +0.102 [-0.048, +0.238] | -0.299 / +0.005 |
| X_EMA50 | ALL | 3486 | -0.008 [-0.182, +0.180] | +0.095 [+0.012, +0.180] | +0.087 / -0.120 |
| X10 | PRE | 2456 | -0.112 [-0.247, +0.044] | +0.024 [-0.037, +0.083] | -0.001 / -0.263 |
| X10 | P1 | 1030 | +0.012 [-0.125, +0.163] | +0.168 [+0.079, +0.251] | -0.079 / +0.079 |
| X10 | ALL | 3486 | -0.075 [-0.183, +0.039] | +0.066 [+0.018, +0.115] | -0.098 / -0.049 |

## 3. Touch-fill versus trade-through (window ALL, X4)

| Fill | Fill rate | Gap fills | Exit mix (stop / gap stop / target / close>SMA5 / time) |
|---|---|---|---|
| touch | 0.210 | 224 | 1857 / 123 / 0 / 1541 / 2 |
| tt | 0.208 | 224 | 1844 / 122 / 0 / 1519 / 1 |
| tt05 | 0.185 | 224 | 1701 / 118 / 0 / 1286 / 1 |

Touch-only fills (touch filled, trade-through did not; these are the flattering fills): n 37, mean net R +0.362. Trade-through fills: n 3486, mean net R -0.075.
Lower-circuit fill sessions among events: 25. EMA50 ceiling applicable: 27 of 16771 events, median target distance +2.12 ADR above the limit.

Pipeline check, Phase 1 rules through this engine (touch, 0.01 limit, ledger X4, 5 sessions, actual-risk R): events 5241, filled 1085, fill 0.207, mean +0.018. Phase 1 reported: {'events_resolved': 5249, 'n_filled': 1086, 'fill_rate': 0.2075, 'mean_net_r': 0.0179}.

## 4. Axes (primary fill `tt`, window ALL): Model A filters as cells, not gates

**Exit X4**

| Axis = level | n | Mean net R [CI95] | Shrunk mean | Lift [CI95] | q_abs | q_lift | Verdict |
|---|---|---|---|---|---|---|---|
| chop = CHOP | 1479 | -0.039 [-0.215, +0.169] | -0.075 | +0.068 [-0.024, +0.153] | 0.940 | 0.262 | NO EDGE SEEN |
| chop = MIXED | 542 | +0.005 [-0.277, +0.283] | -0.075 | +0.112 [-0.003, +0.219] | 1.000 | 0.172 | NO EDGE SEEN |
| chop = TRENDING | 1465 | -0.141 [-0.280, +0.011] | -0.075 | +0.048 [-0.017, +0.115] | 0.299 | 0.262 | NO EDGE SEEN |
| stretch = deep | 1264 | +0.093 [-0.088, +0.292] | +0.013 | +0.139 [+0.051, +0.225] | 0.719 | 0.039 | LIFT ONLY |
| stretch = mid | 1144 | -0.183 [-0.285, -0.077] | -0.160 | -0.006 [-0.082, +0.071] | 0.023 | 1.000 | NO EDGE SEEN |
| stretch = shallow | 1078 | -0.159 [-0.272, -0.043] | -0.138 | +0.057 [-0.021, +0.136] | 0.100 | 0.262 | NO EDGE SEEN |
| rs = <50 | 810 | -0.173 [-0.315, -0.019] | -0.075 | -0.060 [-0.154, +0.037] | 0.210 | 0.348 | NO EDGE SEEN |
| rs = 50-80 | 1519 | -0.066 [-0.190, +0.069] | -0.075 | +0.077 [+0.010, +0.148] | 0.683 | 0.106 | NO EDGE SEEN |
| rs = >=80 | 1133 | -0.021 [-0.148, +0.106] | -0.075 | +0.142 [+0.062, +0.219] | 1.000 | 0.029 | LIFT ONLY |
| rs = NA | 24 | +0.106 - | - | - - | 1.000 | 1.000 | NO EDGE SEEN (n<100) |
| regime = FLUSH | 1003 | +0.124 [-0.165, +0.452] | +0.026 | +0.086 [-0.013, +0.177] | 0.763 | 0.204 | NO EDGE SEEN |
| regime = STRIKE | 159 | +0.185 [-0.173, +0.519] | +0.042 | +0.064 [-0.191, +0.296] | 0.719 | 0.833 | NO EDGE SEEN |
| regime = RECOVERY | 660 | -0.329 [-0.481, -0.200] | -0.287 | +0.017 [-0.106, +0.114] | 0.023 | 0.994 | NO EDGE SEEN |
| regime = NORMAL | 1664 | -0.119 [-0.234, -0.010] | -0.115 | +0.074 [-0.001, +0.150] | 0.210 | 0.171 | NO EDGE SEEN |
| liq = ge50cr | 1322 | -0.077 [-0.219, +0.084] | -0.075 | -0.007 [-0.087, +0.071] | 0.665 | 1.000 | NO EDGE SEEN |
| liq = 10to50cr | 1520 | -0.053 [-0.167, +0.070] | -0.075 | +0.112 [+0.051, +0.176] | 0.739 | 0.039 | LIFT ONLY |
| liq = lt10cr | 644 | -0.125 [-0.259, +0.012] | -0.075 | +0.108 [+0.012, +0.207] | 0.299 | 0.134 | NO EDGE SEEN |
| themeft = low | 1411 | -0.056 [-0.178, +0.070] | -0.075 | +0.048 [-0.018, +0.118] | 0.760 | 0.282 | NO EDGE SEEN |
| themeft = mid | 997 | -0.078 [-0.209, +0.061] | -0.075 | +0.070 [-0.018, +0.154] | 0.624 | 0.230 | NO EDGE SEEN |
| themeft = high | 930 | -0.118 [-0.252, +0.035] | -0.075 | +0.074 [-0.014, +0.160] | 0.413 | 0.219 | NO EDGE SEEN |
| themeft = NA | 148 | +0.029 [-0.312, +0.363] | -0.075 | +0.173 [-0.067, +0.403] | 1.000 | 0.283 | NO EDGE SEEN |
| auction = auction | 48 | -0.212 [-0.573, +0.270] | -0.075 | -0.060 [-0.391, +0.297] | 1.000 | 1.000 | NO EDGE SEEN (n<100) |
| auction = regular | 3438 | -0.073 [-0.179, +0.044] | -0.075 | +0.068 [+0.018, +0.119] | 0.570 | 0.083 | LIFT ONLY |
| ceiling = applicable | 4 | -0.318 - | - | - - | 1.000 | 1.000 | NO EDGE SEEN (n<100) |
| ceiling = not_applicable | 3482 | -0.075 [-0.180, +0.045] | -0.075 | +0.067 [+0.015, +0.117] | 0.566 | 0.080 | LIFT ONLY |

**Exit X_EMA50**

| Axis = level | n | Mean net R [CI95] | Shrunk mean | Lift [CI95] | q_abs | q_lift | Verdict |
|---|---|---|---|---|---|---|---|
| chop = CHOP | 1479 | +0.129 [-0.188, +0.488] | -0.008 | +0.111 [-0.035, +0.257] | 0.812 | 0.253 | NO EDGE SEEN |
| chop = MIXED | 542 | +0.113 [-0.290, +0.504] | -0.008 | +0.167 [-0.052, +0.371] | 0.987 | 0.289 | NO EDGE SEEN |
| chop = TRENDING | 1465 | -0.191 [-0.357, +0.005] | -0.008 | +0.053 [-0.055, +0.154] | 0.285 | 0.508 | NO EDGE SEEN |
| stretch = deep | 1264 | +0.207 [-0.095, +0.554] | +0.054 | +0.203 [+0.068, +0.342] | 0.571 | 0.080 | LIFT ONLY |
| stretch = mid | 1144 | -0.147 [-0.305, +0.007] | -0.097 | -0.006 [-0.119, +0.113] | 0.299 | 1.000 | NO EDGE SEEN |
| stretch = shallow | 1078 | -0.112 [-0.292, +0.081] | -0.065 | +0.078 [-0.071, +0.237] | 0.620 | 0.458 | NO EDGE SEEN |
| rs = <50 | 810 | -0.033 [-0.258, +0.200] | -0.008 | -0.007 [-0.169, +0.165] | 1.000 | 1.000 | NO EDGE SEEN |
| rs = 50-80 | 1519 | -0.016 [-0.218, +0.215] | -0.008 | +0.100 [-0.016, +0.225] | 1.000 | 0.204 | NO EDGE SEEN |
| rs = >=80 | 1133 | +0.028 [-0.154, +0.237] | -0.008 | +0.170 [+0.030, +0.301] | 1.000 | 0.084 | LIFT ONLY |
| rs = NA | 24 | -0.355 - | - | - - | 1.000 | 1.000 | NO EDGE SEEN (n<100) |
| regime = FLUSH | 1003 | +0.348 [-0.154, +0.911] | +0.063 | +0.210 [+0.032, +0.389] | 0.548 | 0.107 | NO EDGE SEEN |
| regime = STRIKE | 159 | +0.206 [-0.250, +0.634] | +0.049 | -0.234 [-0.795, +0.235] | 0.760 | 0.559 | NO EDGE SEEN |
| regime = RECOVERY | 660 | -0.204 [-0.482, +0.063] | -0.103 | +0.180 [-0.040, +0.354] | 0.412 | 0.219 | NO EDGE SEEN |
| regime = NORMAL | 1664 | -0.165 [-0.320, -0.018] | -0.127 | +0.024 [-0.065, +0.120] | 0.210 | 0.823 | NO EDGE SEEN |
| liq = ge50cr | 1322 | +0.034 [-0.211, +0.319] | -0.008 | +0.034 [-0.102, +0.181] | 1.000 | 0.836 | NO EDGE SEEN |
| liq = 10to50cr | 1520 | -0.028 [-0.188, +0.149] | -0.008 | +0.124 [+0.022, +0.224] | 1.000 | 0.094 | LIFT ONLY |
| liq = lt10cr | 644 | -0.049 [-0.278, +0.172] | -0.008 | +0.153 [-0.004, +0.338] | 0.987 | 0.175 | NO EDGE SEEN |
| themeft = low | 1411 | -0.002 [-0.175, +0.198] | -0.008 | +0.052 [-0.063, +0.162] | 1.000 | 0.539 | NO EDGE SEEN |
| themeft = mid | 997 | -0.002 [-0.231, +0.262] | -0.008 | +0.121 [-0.017, +0.261] | 1.000 | 0.199 | NO EDGE SEEN |
| themeft = high | 930 | -0.032 [-0.243, +0.202] | -0.008 | +0.135 [-0.003, +0.297] | 1.000 | 0.175 | NO EDGE SEEN |
| themeft = NA | 148 | +0.046 [-0.417, +0.574] | -0.008 | +0.082 [-0.260, +0.432] | 1.000 | 0.898 | NO EDGE SEEN |
| auction = auction | 48 | -0.678 [-1.092, -0.111] | -0.383 | -0.285 [-0.656, +0.326] | 1.000 | 1.000 | NO EDGE SEEN (n<100) |
| auction = regular | 3438 | +0.001 [-0.168, +0.203] | +0.001 | +0.101 [+0.013, +0.187] | 1.000 | 0.087 | LIFT ONLY |
| ceiling = applicable | 4 | +0.371 - | - | - - | 1.000 | 1.000 | NO EDGE SEEN (n<100) |
| ceiling = not_applicable | 3482 | -0.008 [-0.186, +0.197] | -0.008 | +0.095 [+0.013, +0.177] | 1.000 | 0.094 | LIFT ONLY |

**Exit X10**

| Axis = level | n | Mean net R [CI95] | Shrunk mean | Lift [CI95] | q_abs | q_lift | Verdict |
|---|---|---|---|---|---|---|---|
| chop = CHOP | 1479 | -0.039 [-0.218, +0.182] | -0.075 | +0.068 [-0.026, +0.152] | 1.000 | 0.262 | NO EDGE SEEN |
| chop = MIXED | 542 | +0.005 [-0.278, +0.275] | -0.075 | +0.112 [-0.009, +0.219] | 1.000 | 0.175 | NO EDGE SEEN |
| chop = TRENDING | 1465 | -0.141 [-0.279, +0.009] | -0.075 | +0.048 [-0.018, +0.114] | 0.301 | 0.280 | NO EDGE SEEN |
| stretch = deep | 1264 | +0.093 [-0.093, +0.308] | +0.008 | +0.139 [+0.047, +0.229] | 0.719 | 0.062 | LIFT ONLY |
| stretch = mid | 1144 | -0.183 [-0.284, -0.077] | -0.160 | -0.006 [-0.082, +0.074] | 0.036 | 1.000 | NO EDGE SEEN |
| stretch = shallow | 1078 | -0.159 [-0.269, -0.047] | -0.139 | +0.057 [-0.018, +0.132] | 0.122 | 0.270 | NO EDGE SEEN |
| rs = <50 | 810 | -0.173 [-0.313, -0.015] | -0.075 | -0.060 [-0.157, +0.040] | 0.210 | 0.370 | NO EDGE SEEN |
| rs = 50-80 | 1519 | -0.066 [-0.188, +0.066] | -0.075 | +0.077 [+0.009, +0.145] | 0.683 | 0.106 | NO EDGE SEEN |
| rs = >=80 | 1133 | -0.021 [-0.143, +0.109] | -0.075 | +0.142 [+0.060, +0.220] | 1.000 | 0.029 | LIFT ONLY |
| rs = NA | 24 | +0.106 - | - | - - | 1.000 | 1.000 | NO EDGE SEEN (n<100) |
| regime = FLUSH | 1003 | +0.124 [-0.190, +0.449] | +0.021 | +0.086 [-0.007, +0.180] | 0.784 | 0.189 | NO EDGE SEEN |
| regime = STRIKE | 159 | +0.185 [-0.179, +0.541] | +0.035 | +0.065 [-0.190, +0.300] | 0.683 | 0.836 | NO EDGE SEEN |
| regime = RECOVERY | 660 | -0.329 [-0.474, -0.200] | -0.287 | +0.017 [-0.100, +0.114] | 0.023 | 0.994 | NO EDGE SEEN |
| regime = NORMAL | 1664 | -0.119 [-0.232, -0.004] | -0.114 | +0.074 [-0.006, +0.151] | 0.239 | 0.175 | NO EDGE SEEN |
| liq = ge50cr | 1322 | -0.077 [-0.214, +0.081] | -0.075 | -0.007 [-0.091, +0.070] | 0.683 | 1.000 | NO EDGE SEEN |
| liq = 10to50cr | 1520 | -0.053 [-0.171, +0.074] | -0.075 | +0.112 [+0.050, +0.176] | 0.733 | 0.047 | LIFT ONLY |
| liq = lt10cr | 644 | -0.125 [-0.262, +0.012] | -0.075 | +0.108 [+0.012, +0.207] | 0.299 | 0.106 | NO EDGE SEEN |
| themeft = low | 1411 | -0.056 [-0.178, +0.073] | -0.075 | +0.048 [-0.019, +0.117] | 0.719 | 0.277 | NO EDGE SEEN |
| themeft = mid | 997 | -0.078 [-0.215, +0.071] | -0.075 | +0.070 [-0.015, +0.152] | 0.653 | 0.219 | NO EDGE SEEN |
| themeft = high | 930 | -0.118 [-0.246, +0.026] | -0.075 | +0.074 [-0.015, +0.163] | 0.364 | 0.224 | NO EDGE SEEN |
| themeft = NA | 148 | +0.029 [-0.276, +0.349] | -0.075 | +0.173 [-0.063, +0.435] | 1.000 | 0.262 | NO EDGE SEEN |
| auction = auction | 48 | -0.212 [-0.582, +0.267] | -0.075 | -0.060 [-0.405, +0.317] | 1.000 | 1.000 | NO EDGE SEEN (n<100) |
| auction = regular | 3438 | -0.073 [-0.178, +0.049] | -0.075 | +0.068 [+0.016, +0.118] | 0.548 | 0.080 | LIFT ONLY |
| ceiling = applicable | 4 | -0.318 - | - | - - | 1.000 | 1.000 | NO EDGE SEEN (n<100) |
| ceiling = not_applicable | 3482 | -0.075 [-0.184, +0.046] | -0.075 | +0.067 [+0.014, +0.116] | 0.594 | 0.080 | LIFT ONLY |

## 5. Best three cells (primary fill, n >= 100, by absolute mean net R; picked from many cells, read with the q)

| Cell | n | Mean net R [CI95 wider] | Lift [CI95] | q_abs | PRE mean | P1 mean | Verdict |
|---|---|---|---|---|---|---|---|
| tt|X_EMA50|regime=FLUSH | 1003 | +0.348 [-0.154, +0.911] | +0.210 [+0.032, +0.389] | 0.548 | +0.440 | -0.034 | NO EDGE SEEN |
| tt|X_EMA50|stretch=deep | 1264 | +0.207 [-0.095, +0.554] | +0.203 [+0.068, +0.342] | 0.571 | +0.310 | -0.030 | LIFT ONLY |
| tt|X_EMA50|regime=STRIKE | 159 | +0.206 [-0.250, +0.634] | -0.234 [-0.795, +0.235] | 0.760 | +0.381 | -0.016 | NO EDGE SEEN |

BH family: 234 cells, 207 with n >= 100. Survivors (q <= 0.1): absolute 19 (two-sided: a survivor can be significantly NEGATIVE), lift 50.
- absolute survivors with CI wholly above zero: 0; wholly below zero: 19
- lift survivors: 50 cells (first 12: touch|X4|ALL=all; touch|X4|stretch=deep; touch|X4|rs=50-80; touch|X4|rs=>=80; touch|X4|liq=10to50cr; touch|X4|liq=lt10cr; touch|X4|auction=regular; touch|X4|ceiling=not_applicable; touch|X_EMA50|ALL=all; touch|X_EMA50|stretch=deep; touch|X_EMA50|rs=>=80; touch|X_EMA50|liq=10to50cr)

Verdict counts over all cells (fill x exit x axis level):

| Window | PROFITABLE AFTER COSTS | LIFT ONLY | NO EDGE SEEN |
|---|---|---|---|
| ALL | 0 | 50 | 184 |
| P1 | 0 | 62 | 172 |
| PRE | 0 | 0 | 234 |

## 6. Reading

Markers: plain = Certain (computed in this run), `Likely:`, `Assumption:`, `Unverified:`.

1. **Pipeline check passes.** The signal set is Phase 1's: 5,342 events after cooldown and 5,249 resolved on the Phase 1 window, both identical to `candidate_setups/results.json`. Phase 1's own rules (touch fill, 0.01 limit, ledger X4, 5 sessions, actual-risk R) run through this engine give 1,085 fills (Phase 1: 1,086), fill rate 0.207 (0.2075), mean +0.0179R (+0.0179). So the new numbers differ from Phase 1 because of the rules and the window, not because of a different data path.
2. **Trade-through barely changes the headline; a deeper one does.** One tick through removes 37 of 3,523 touch fills (1.1 %). Those 37 averaged +0.362R; the 3,486 that remain average -0.075R (touch -0.071R). Requiring 0.05 ADR through (`tt05`) drops 11 % of fills and the mean falls to -0.128R [-0.234, -0.011], the only fill rule whose absolute CI sits wholly below zero. 56 % of filled `tt` trades end at the stop (122 of 1,966 stop exits are gap-throughs at the open). The fill-realism fix is real but is not what turned Phase 1's +0.018R into a negative number.
3. **What did: the window.** `tt|X4` on the Phase 1 window alone is +0.012R [-0.127, +0.170] (n 1,030), the same as Phase 1. The two earlier years (2023-11 to 2025-10, n 2,456) are -0.112R [-0.249, +0.035] (the stock-clustered CI alone, [-0.164, -0.058], is wholly negative; the wider date-clustered CI is the one reported). Pooled: -0.075R [-0.178, +0.044], median -1.07R, win rate 42 %, profit factor 0.88, +0.10 %/side cost stress -0.151R.
4. **The lift did not replicate on fresh data.** Versus matched random controls (control mean -0.145R): ALL +0.066R [+0.015, +0.116], q_lift 0.088, ADR-unit lift +0.051 [+0.012, +0.088], both halves positive, which meets the pre-registered LIFT ONLY rule. By window: P1 +0.168R [+0.081, +0.250] (Phase 1 reported +0.164), PRE +0.024R [-0.036, +0.085]. LIFT ONLY cells: 62 of 234 in P1, 50 in ALL, **0 in PRE**. `Likely:` the Phase 1 lift is largely a feature of its own window (the window it was discovered in), not a stable property of washout stocks. `Unverified:` why PRE differs (a different regime mix is one candidate; filled `tt|X4` trades in FLUSH: 807 in PRE, 196 in P1).
5. **Nothing is profitable after costs.** 0 PROFITABLE AFTER COSTS cells of 234 in each of ALL, P1 and PRE. The absolute BH survivors are all significantly negative cells (for example `tt|X4|regime=RECOVERY` -0.329R [-0.481, -0.200], `stretch=mid` -0.183R [-0.285, -0.077]).
6. **Model A filters as axes.** Deep stretch below EMA10 (stretchEma10Adr <= -0.57 ADR) and RS63 >= 80 carry the larger lifts in ALL (+0.139 [+0.051, +0.225] and +0.142 [+0.062, +0.219]) with absolute means +0.093 [-0.088, +0.292] and -0.021 [-0.148, +0.106]. PRE lifts for the same cells are +0.097 [-0.018, +0.206] and +0.093 [-0.003, +0.188]: same sign, intervals touching zero, not confirmed. Chop state, theme_FT tercile (low -0.056, mid -0.078, high -0.118R), auction flag (n 48) and liquidity tier show no usable gradient; 10-50 Cr has an ALL lift (+0.112) that is +0.046 in PRE. FLUSH and STRIKE are the only regimes with a positive mean (+0.124, +0.185R) and their CIs cross zero by a wide margin (few dates).
7. **The EMA50 ceiling could not be tested.** It applies to 27 of 16,771 WASHOUT signals (4 filled trades), because these stocks are in uptrends and almost never sit under a flat or falling EMA50. So X10 equals X4 to the third decimal, and X_EMA50 is in practice "hold up to 10 sessions with the stop" (mean -0.008R [-0.182, +0.180], win rate 29 %). The three highest-mean cells (`tt|X_EMA50|regime=FLUSH` +0.348R [-0.154, +0.911], `stretch=deep` +0.207R [-0.095, +0.554], `regime=STRIKE` +0.206R [-0.250, +0.634]) are that 10-session hold, come from PRE (+0.44, +0.31, +0.38) and not P1 (-0.03, -0.03, -0.02), have q_abs 0.55 to 0.76, and every CI crosses zero. Reading them as an edge would be picking the best of 234 cells. I do not know whether an EMA50 take-profit helps a washout that starts below its EMA50. To find out: run X_EMA50 on a family whose signals sit under the EMA50 (CAPITULATION_BEAR or a below-EMA50 washout variant); that is a separate pre-registration.

## 7. Verdict (pre-registered rule, per cell; window ALL is the headline, P1 and PRE shown)

| Cell | ALL | P1 | PRE |
|---|---|---|---|
| tt (primary) X4, all signals | LIFT ONLY | LIFT ONLY | NO EDGE SEEN |
| tt X10, all signals | LIFT ONLY | LIFT ONLY | NO EDGE SEEN |
| tt X_EMA50, all signals | NO EDGE SEEN | NO EDGE SEEN | NO EDGE SEEN |
| touch X4 / X10 / X_EMA50 | LIFT ONLY | LIFT ONLY / LIFT ONLY / NO EDGE SEEN | NO EDGE SEEN |
| tt05 X4 / X10 | LIFT ONLY | LIFT ONLY | NO EDGE SEEN |
| any cell | none PROFITABLE AFTER COSTS | none | none |

**Net:** WASHOUT is a relative signal (it beats random liquid stocks on the window it was found in), not an absolute one (net R is negative after costs on all signals and on every aggregate cell). The relative edge did not show up in the two earlier years. Nothing PROVEN or SUPPORTED. It stays an experiment-sleeve idea; do not size or promote it on this evidence.

## 8. Limits and assumptions

- `Assumption: the 0.10 % buy + 0.15 % sell base inside snipe_ledger.tier_costs IS the ~0.24-0.25 % delivery round trip, so slippage is the tier increment only (+0.10 %/side at 10-50 Cr, +0.25 %/side below 10 Cr). Adding 0.24 % on top would double count. A +0.10 %/side stress is in the table (-0.151R on the headline cell) — tell me if wrong.`
- `Assumption: a lower-circuit session (zero range, or a close on the 5/10/20 % band) never fills; 25 event fill-sessions were blocked. Queue position, partial fills and order-book depth are not modelled.`
- A gap fill whose open is already through the stop exits at the fill-day low (conservative); 122 gap stops among 3,486 `tt` fills.
- 1R is the planned risk (limit - stop). Phase 1 divided by the realised entry - stop, which is smaller on a gap-down fill and inflates R; that effect is not in the touch row here, so touch (-0.071R) is not comparable to Phase 1's +0.018R except through the window split above.
- Controls are random liquid non-washout stocks, same session and tier, with the event's stop and target distance in ADR units. They answer "is a washout better than a random stock", not "is it better than another dip". Overlapping positions in one stock are allowed (cooldown 5 < hold 10); the stock-clustered bootstrap covers this.
- Theme taxonomy is today's snapshot (no point-in-time membership), the auction flag uses today's F&O list, and the `ceiling` axis has 4 filled trades. `Unverified:` anything that depends on those three.
- Locked year: P1 (2025-10-21 to 2026-10-12) lies inside 2025-11-01 to 2026-10-27. It is the Phase 1 sample re-scored; nothing was newly selected on it, and the verdict does not lean on it (the fresh PRE window is reported separately). Signals dated after 2026-10-12 are censored (a trade needs 10 sessions; Phase 1 resolved to 2026-10-19 with 5), so P1 here is a subset of what Phase 1 used.
- 234 cells per window is a large family; the BH q is the guard, and the best-three table is a selection read with its q.

Risks:
- The PRE (2023-11 to 2025-10) vs P1 contrast is two windows, not independent draws; a regime story cannot be ruled out. Not enough to call the lift dead, enough to refuse to call it stable.
- Date-clustered CIs are wide (530 sessions) while stock-clustered ones are narrower; the report takes the wider, which can understate a real small edge.
- `ema50_overhead_ceiling` is untested, not rejected; do not read the X_EMA50 rows as a verdict on it.
- Self-attack: "the PRE window is simply a harder market" is fair, but the control mean in PRE (-0.139R) is about the same as in P1 (-0.159R), so a harder market does not explain a lift that went from +0.168 to +0.024.

resolver aligned to snipe_ledger B2/m3 after the study ran; published results stand as run

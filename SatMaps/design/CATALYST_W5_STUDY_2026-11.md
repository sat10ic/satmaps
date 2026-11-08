# EGE_W5 Catalyst Study v2 (rework): discovery re-run after the audit

<!-- Attribution-ID: attr-satmaps-w5-rework-20261101-001 -->

**Answer:** 6 event cells are PROFITABLE AFTER COSTS on absolute net R, all ARM3_DEP at E1 (hold20 or X5), but none of them beats matched controls significantly (lift q = 0.32-0.33). Of 108 event cells: 6 PROFITABLE AFTER COSTS, 6 LIFT ONLY, 62 PROMISING, 34 NO EDGE SEEN, 0 UNDERPOWERED. Correction: the generator's hard-coded phrase "no event cell is PROFITABLE AFTER COSTS" was wrong and is replaced here by hand; the script was not edited, to keep the registered hash. APOLLO verdict: **UNDERPOWERED** (see APOLLO). Best cell by net R (n >= 30): `ARM1_EP_GAP|E1|1.8adr|hold20` at +0.409 R net, lift vs control +0.395 R, 2-way CI [-0.039, +0.829].

**Status:** EXPLORATORY and UNPROVEN. Discovery window only: signal sessions 2023-11-01..2025-10-01 (bars loaded to 2025-10-31). The locked year 2025-11-01..2026-10-31 was not loaded. Pre-registration: `design/data/catalyst_w5/prereg_v2.json`, protocol sha256 `b4f1b679641c212eba9a4c3dcfdcebabe73a0c48b93af3c6a4190b53184c924e`, script sha256 `21919718dace9ddbb13bc434513d83f61d182d8873a27a865d503ed83fa11125`.

Risks: (1) the v1 run already read data overlapping the locked year, so v2 is a post-hoc re-registration with that disclosed; (2) the APOLLO rule cannot be tested inside the discovery window (no pre-2025-12 board-meeting intimations); (3) the ladder labels are the registered ones, but the BH family is large, the 6 PROFITABLE cells have lift q around 0.33 (not significant against controls), and 62 cells are PROMISING, not confirmed; (4) the stop-width matching is by construction, so a stop-width gap cannot explain lift, but control draws are one seed; (5) the results-backfill completeness against NSE totals is unverified; (6) costs are the snipe_ledger tier costs, not a broker's actual fills.

## 1. Verdict table v1 to v2

| Label | v1 (84 cells, locked-year overlap, ADR-capped controls) | v2 (108 event cells, discovery only) |
|---|---|---|
| PROFITABLE AFTER COSTS | 0 | 6 |
| LIFT ONLY | 21 | 6 |
| PROMISING | 16 | 62 |
| NO EDGE SEEN | 47 | 34 |
| UNDERPOWERED | 0 | 0 |

APOLLO: v1 verdict `HOLD_ALL_SUPERIOR` (sample from the locked year, 4,368 events, non-PIT label); v2 verdict **UNDERPOWERED**.

### Cell-by-cell, cells present in both versions (hold10, hold20, X4, X5; 1.25/1.5/1.8 ADR; E1/E2; 3 arms)

| Cell | v1 verdict | v2 verdict | v1 net R | v2 net R | v1 lift R [95% CI] | v2 lift R [95% CI] | v2 n | v2 event / control stop (ADR) |
|---|---|---|---|---|---|---|---|---|
| `ARM1_EP_GAP|E1|1.25adr|X4` | NO EDGE SEEN | PROMISING | -0.360 | -0.056 | +0.002 [-0.239, +0.242] | +0.035 [-0.069, +0.138] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.25adr|X5` | NO EDGE SEEN | NO EDGE SEEN | -0.451 | +0.189 | -0.054 [-0.345, +0.238] | +0.240 [-0.118, +0.599] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.25adr|hold10` | NO EDGE SEEN | PROMISING | -0.594 | +0.052 | -0.100 [-0.455, +0.255] | +0.144 [-0.185, +0.472] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.25adr|hold20` | NO EDGE SEEN | PROMISING | -0.746 | +0.358 | -0.296 [-0.673, +0.081] | +0.347 [-0.105, +0.799] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.5adr|X4` | NO EDGE SEEN | PROMISING | -0.262 | -0.054 | +0.070 [-0.135, +0.275] | +0.036 [-0.067, +0.139] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.5adr|X5` | PROMISING | NO EDGE SEEN | -0.252 | +0.190 | +0.131 [-0.146, +0.408] | +0.237 [-0.124, +0.598] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.5adr|hold10` | NO EDGE SEEN | PROMISING | -0.419 | +0.053 | -0.006 [-0.369, +0.356] | +0.142 [-0.187, +0.472] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.5adr|hold20` | NO EDGE SEEN | PROMISING | -0.545 | +0.359 | -0.016 [-0.436, +0.404] | +0.341 [-0.113, +0.796] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.8adr|X4` | PROMISING | PROMISING | -0.202 | -0.053 | +0.119 [-0.038, +0.276] | +0.038 [-0.063, +0.140] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.8adr|X5` | NO EDGE SEEN | PROMISING | -0.312 | +0.248 | +0.041 [-0.239, +0.320] | +0.315 [-0.021, +0.651] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.8adr|hold10` | NO EDGE SEEN | PROMISING | -0.435 | +0.057 | -0.019 [-0.335, +0.297] | +0.148 [-0.177, +0.473] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E1|1.8adr|hold20` | NO EDGE SEEN | PROMISING | -0.568 | +0.409 | -0.085 [-0.448, +0.279] | +0.395 [-0.039, +0.829] | 34 | 2.80 / 2.99 |
| `ARM1_EP_GAP|E2|1.25adr|X4` | LIFT ONLY | LIFT ONLY | -0.070 | +0.019 | +0.381 [+0.159, +0.603] | +0.172 [+0.070, +0.274] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.25adr|X5` | LIFT ONLY | PROMISING | -0.143 | +0.178 | +0.469 [+0.234, +0.704] | +0.354 [+0.036, +0.672] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.25adr|hold10` | PROMISING | PROMISING | -0.343 | +0.126 | +0.383 [+0.050, +0.715] | +0.322 [-0.070, +0.714] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.25adr|hold20` | NO EDGE SEEN | PROMISING | -0.443 | +0.362 | +0.224 [-0.214, +0.662] | +0.503 [+0.029, +0.977] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.5adr|X4` | LIFT ONLY | LIFT ONLY | -0.072 | +0.022 | +0.458 [+0.277, +0.639] | +0.168 [+0.068, +0.268] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.5adr|X5` | LIFT ONLY | PROMISING | -0.159 | +0.222 | +0.545 [+0.291, +0.800] | +0.392 [+0.089, +0.694] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.5adr|hold10` | PROMISING | PROMISING | -0.278 | +0.115 | +0.371 [+0.108, +0.634] | +0.302 [-0.076, +0.681] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.5adr|hold20` | PROMISING | PROMISING | -0.383 | +0.390 | +0.490 [+0.147, +0.832] | +0.524 [+0.083, +0.966] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.8adr|X4` | LIFT ONLY | LIFT ONLY | -0.073 | +0.025 | +0.522 [+0.343, +0.702] | +0.163 [+0.067, +0.259] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.8adr|X5` | LIFT ONLY | PROMISING | -0.068 | +0.187 | +0.616 [+0.347, +0.885] | +0.344 [+0.046, +0.643] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.8adr|hold10` | PROMISING | PROMISING | -0.208 | +0.102 | +0.485 [+0.176, +0.793] | +0.282 [-0.083, +0.647] | 56 | 2.15 / 2.11 |
| `ARM1_EP_GAP|E2|1.8adr|hold20` | PROMISING | PROMISING | -0.277 | +0.369 | +0.469 [+0.067, +0.872] | +0.494 [+0.078, +0.910] | 56 | 2.15 / 2.11 |
| `ARM2_EP_BURST|E1|1.25adr|X4` | NO EDGE SEEN | NO EDGE SEEN | -0.325 | -0.047 | +0.038 [-0.146, +0.223] | +0.013 [-0.065, +0.091] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.25adr|X5` | NO EDGE SEEN | PROMISING | -0.526 | +0.093 | -0.084 [-0.277, +0.110] | +0.132 [-0.032, +0.295] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.25adr|hold10` | NO EDGE SEEN | PROMISING | -0.570 | +0.033 | -0.022 [-0.295, +0.251] | +0.130 [-0.023, +0.282] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.25adr|hold20` | NO EDGE SEEN | PROMISING | -0.593 | +0.143 | -0.072 [-0.444, +0.300] | +0.151 [-0.081, +0.382] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.5adr|X4` | NO EDGE SEEN | NO EDGE SEEN | -0.245 | -0.047 | +0.088 [-0.083, +0.260] | +0.013 [-0.065, +0.091] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.5adr|X5` | NO EDGE SEEN | PROMISING | -0.356 | +0.093 | +0.065 [-0.126, +0.256] | +0.132 [-0.032, +0.295] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.5adr|hold10` | NO EDGE SEEN | PROMISING | -0.327 | +0.033 | +0.149 [-0.129, +0.428] | +0.130 [-0.023, +0.282] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.5adr|hold20` | PROMISING | PROMISING | -0.347 | +0.143 | +0.215 [-0.100, +0.531] | +0.151 [-0.081, +0.382] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.8adr|X4` | LIFT ONLY | NO EDGE SEEN | -0.139 | -0.047 | +0.193 [+0.042, +0.344] | +0.013 [-0.065, +0.091] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.8adr|X5` | PROMISING | PROMISING | -0.257 | +0.093 | +0.186 [+0.019, +0.354] | +0.132 [-0.032, +0.295] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.8adr|hold10` | PROMISING | PROMISING | -0.279 | +0.033 | +0.229 [-0.031, +0.488] | +0.130 [-0.023, +0.282] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E1|1.8adr|hold20` | PROMISING | PROMISING | -0.313 | +0.143 | +0.207 [-0.060, +0.474] | +0.151 [-0.081, +0.383] | 90 | 3.67 / 3.68 |
| `ARM2_EP_BURST|E2|1.25adr|X4` | LIFT ONLY | NO EDGE SEEN | -0.119 | -0.113 | +0.470 [+0.238, +0.702] | -0.037 [-0.116, +0.042] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.25adr|X5` | LIFT ONLY | NO EDGE SEEN | -0.203 | -0.025 | +0.532 [+0.318, +0.745] | +0.001 [-0.161, +0.162] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.25adr|hold10` | NO EDGE SEEN | NO EDGE SEEN | -0.312 | -0.052 | +0.424 [+0.142, +0.707] | +0.022 [-0.124, +0.168] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.25adr|hold20` | NO EDGE SEEN | PROMISING | -0.373 | +0.042 | +0.394 [+0.067, +0.721] | +0.042 [-0.176, +0.261] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.5adr|X4` | LIFT ONLY | NO EDGE SEEN | -0.082 | -0.113 | +0.507 [+0.288, +0.727] | -0.037 [-0.116, +0.042] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.5adr|X5` | LIFT ONLY | NO EDGE SEEN | -0.157 | -0.025 | +0.582 [+0.382, +0.781] | +0.001 [-0.161, +0.162] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.5adr|hold10` | NO EDGE SEEN | NO EDGE SEEN | -0.243 | -0.052 | +0.439 [+0.149, +0.728] | +0.022 [-0.124, +0.168] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.5adr|hold20` | NO EDGE SEEN | PROMISING | -0.222 | +0.042 | +0.552 [+0.281, +0.824] | +0.042 [-0.176, +0.261] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.8adr|X4` | LIFT ONLY | NO EDGE SEEN | -0.056 | -0.113 | +0.550 [+0.359, +0.742] | -0.037 [-0.116, +0.041] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.8adr|X5` | LIFT ONLY | NO EDGE SEEN | -0.109 | -0.025 | +0.633 [+0.422, +0.844] | -0.000 [-0.162, +0.161] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.8adr|hold10` | NO EDGE SEEN | NO EDGE SEEN | -0.192 | -0.052 | +0.521 [+0.278, +0.763] | +0.022 [-0.125, +0.168] | 143 | 3.08 / 3.08 |
| `ARM2_EP_BURST|E2|1.8adr|hold20` | LIFT ONLY | PROMISING | -0.134 | +0.042 | +0.608 [+0.338, +0.877] | +0.042 [-0.177, +0.260] | 143 | 3.08 / 3.08 |
| `ARM3_DEP|E1|1.25adr|X4` | PROMISING | PROMISING | -0.212 | -0.031 | +0.085 [-0.014, +0.184] | +0.015 [-0.016, +0.046] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.25adr|X5` | NO EDGE SEEN | PROFITABLE AFTER COSTS | -0.407 | +0.187 | -0.093 [-0.265, +0.079] | +0.097 [-0.009, +0.202] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.25adr|hold10` | NO EDGE SEEN | LIFT ONLY | -0.325 | +0.131 | +0.019 [-0.232, +0.269] | +0.132 [+0.042, +0.221] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.25adr|hold20` | NO EDGE SEEN | PROFITABLE AFTER COSTS | -0.086 | +0.266 | +0.261 [-0.133, +0.655] | +0.144 [-0.004, +0.291] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.5adr|X4` | LIFT ONLY | NO EDGE SEEN | -0.112 | -0.032 | +0.192 [+0.115, +0.270] | +0.013 [-0.018, +0.043] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.5adr|X5` | LIFT ONLY | PROFITABLE AFTER COSTS | -0.114 | +0.189 | +0.249 [+0.058, +0.440] | +0.099 [-0.007, +0.205] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.5adr|hold10` | PROMISING | LIFT ONLY | -0.184 | +0.132 | +0.163 [-0.051, +0.376] | +0.130 [+0.040, +0.219] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.5adr|hold20` | LIFT ONLY | PROFITABLE AFTER COSTS | +0.025 | +0.270 | +0.481 [+0.137, +0.826] | +0.145 [-0.002, +0.291] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.8adr|X4` | PROMISING | NO EDGE SEEN | -0.206 | -0.031 | +0.056 [-0.038, +0.150] | +0.011 [-0.018, +0.040] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.8adr|X5` | NO EDGE SEEN | PROFITABLE AFTER COSTS | -0.334 | +0.198 | +0.003 [-0.172, +0.178] | +0.107 [+0.000, +0.214] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.8adr|hold10` | NO EDGE SEEN | LIFT ONLY | -0.306 | +0.134 | +0.019 [-0.209, +0.246] | +0.131 [+0.043, +0.219] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E1|1.8adr|hold20` | NO EDGE SEEN | PROFITABLE AFTER COSTS | -0.042 | +0.277 | +0.332 [-0.048, +0.711] | +0.150 [+0.003, +0.296] | 238 | 3.68 / 3.69 |
| `ARM3_DEP|E2|1.25adr|X4` | NO EDGE SEEN | PROMISING | -0.315 | -0.033 | +0.209 [+0.090, +0.327] | +0.017 [-0.013, +0.047] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.25adr|X5` | NO EDGE SEEN | PROMISING | -0.418 | +0.162 | +0.194 [+0.040, +0.348] | +0.087 [-0.013, +0.187] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.25adr|hold10` | NO EDGE SEEN | NO EDGE SEEN | -0.416 | +0.110 | +0.260 [+0.024, +0.496] | +0.122 [+0.028, +0.216] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.25adr|hold20` | LIFT ONLY | PROMISING | -0.189 | +0.219 | +0.539 [+0.167, +0.912] | +0.119 [-0.022, +0.260] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.5adr|X4` | NO EDGE SEEN | PROMISING | -0.137 | -0.030 | +0.546 [+0.422, +0.671] | +0.018 [-0.011, +0.047] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.5adr|X5` | LIFT ONLY | PROMISING | -0.141 | +0.153 | +0.691 [+0.498, +0.884] | +0.081 [-0.019, +0.181] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.5adr|hold10` | NO EDGE SEEN | NO EDGE SEEN | -0.197 | +0.110 | +0.621 [+0.441, +0.801] | +0.121 [+0.029, +0.213] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.5adr|hold20` | LIFT ONLY | PROMISING | -0.009 | +0.222 | +0.853 [+0.532, +1.174] | +0.120 [-0.019, +0.260] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.8adr|X4` | NO EDGE SEEN | PROMISING | -0.310 | -0.030 | +0.194 [+0.075, +0.313] | +0.016 [-0.012, +0.043] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.8adr|X5` | NO EDGE SEEN | PROMISING | -0.386 | +0.157 | +0.234 [+0.082, +0.385] | +0.085 [-0.015, +0.185] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.8adr|hold10` | NO EDGE SEEN | NO EDGE SEEN | -0.407 | +0.112 | +0.255 [+0.011, +0.499] | +0.118 [+0.029, +0.207] | 355 | 3.34 / 3.34 |
| `ARM3_DEP|E2|1.8adr|hold20` | LIFT ONLY | PROMISING | -0.182 | +0.226 | +0.496 [+0.128, +0.863] | +0.121 [-0.017, +0.259] | 355 | 3.34 / 3.34 |

## 2. Event cells (v2, all 108)

Net R is the event's own net R. Lift is the event minus the mean of its matched controls (same session, tier and ADR stop distance). ADR lift is the same difference in ADR units. q values are BH over the declared family.

1R in ADR, event vs control medians are taken over different filled samples (controls are conditional on their own fills), so they can differ; the paired check is the maximum absolute difference between each filled control's 1R and its paired event's 1R (must be about 0).

| Cell | n | Net R [CI] | Lift R [CI] | ADR lift [CI] | q_lift | halves (lift) | 1R ADR ev / ctrl (median) | max pair diff | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| `ARM1_EP_GAP|E1|1.25adr|EMA21_TRAIL` | 34 | +0.092 [-0.341, +0.526] | +0.155 [-0.274, +0.584] | +0.440 [-0.735, +1.615] | 0.636 | -0.040 / +0.374 | 2.80 / 2.99 | 0.00 | **NO EDGE SEEN** |
| `ARM1_EP_GAP|E1|1.25adr|SWING_LOW_TRAIL` | 34 | -0.002 [-0.348, +0.343] | +0.127 [-0.209, +0.462] | +0.347 [-0.586, +1.280] | 0.624 | +0.238 / +0.001 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.25adr|X4` | 34 | -0.056 [-0.156, +0.044] | +0.035 [-0.069, +0.138] | +0.099 [-0.174, +0.372] | 0.662 | +0.039 / +0.030 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.25adr|X5` | 34 | +0.189 [-0.170, +0.548] | +0.240 [-0.118, +0.599] | +0.959 [-0.046, +1.964] | 0.421 | +0.480 / -0.029 | 2.80 / 2.99 | 0.00 | **NO EDGE SEEN** |
| `ARM1_EP_GAP|E1|1.25adr|hold10` | 34 | +0.052 [-0.277, +0.382] | +0.144 [-0.185, +0.472] | +0.473 [-0.454, +1.401] | 0.589 | +0.223 / +0.054 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.25adr|hold20` | 34 | +0.358 [-0.120, +0.837] | +0.347 [-0.105, +0.799] | +1.092 [-0.157, +2.340] | 0.351 | +0.330 / +0.367 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.5adr|EMA21_TRAIL` | 34 | +0.095 [-0.338, +0.527] | +0.157 [-0.270, +0.585] | +0.437 [-0.739, +1.613] | 0.632 | -0.036 / +0.375 | 2.80 / 2.99 | 0.00 | **NO EDGE SEEN** |
| `ARM1_EP_GAP|E1|1.5adr|SWING_LOW_TRAIL` | 34 | +0.002 [-0.342, +0.345] | +0.131 [-0.203, +0.465] | +0.347 [-0.586, +1.280] | 0.624 | +0.245 / +0.002 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.5adr|X4` | 34 | -0.054 [-0.154, +0.045] | +0.036 [-0.067, +0.139] | +0.099 [-0.174, +0.372] | 0.646 | +0.041 / +0.030 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.5adr|X5` | 34 | +0.190 [-0.169, +0.548] | +0.237 [-0.124, +0.598] | +0.942 [-0.072, +1.957] | 0.421 | +0.472 / -0.028 | 2.80 / 2.99 | 0.00 | **NO EDGE SEEN** |
| `ARM1_EP_GAP|E1|1.5adr|hold10` | 34 | +0.053 [-0.276, +0.382] | +0.142 [-0.187, +0.472] | +0.461 [-0.474, +1.396] | 0.589 | +0.220 / +0.055 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.5adr|hold20` | 34 | +0.359 [-0.119, +0.837] | +0.341 [-0.113, +0.796] | +1.071 [-0.187, +2.329] | 0.365 | +0.318 / +0.367 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.8adr|EMA21_TRAIL` | 34 | +0.098 [-0.327, +0.522] | +0.162 [-0.259, +0.583] | +0.443 [-0.732, +1.617] | 0.624 | -0.028 / +0.376 | 2.80 / 2.99 | 0.00 | **NO EDGE SEEN** |
| `ARM1_EP_GAP|E1|1.8adr|SWING_LOW_TRAIL` | 34 | +0.004 [-0.332, +0.341] | +0.134 [-0.194, +0.463] | +0.352 [-0.580, +1.284] | 0.611 | +0.252 / +0.002 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.8adr|X4` | 34 | -0.053 [-0.151, +0.046] | +0.038 [-0.063, +0.140] | +0.102 [-0.170, +0.374] | 0.624 | +0.043 / +0.033 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.8adr|X5` | 34 | +0.248 [-0.089, +0.584] | +0.315 [-0.021, +0.651] | +1.102 [+0.140, +2.063] | 0.334 | +0.578 / +0.020 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.8adr|hold10` | 34 | +0.057 [-0.268, +0.381] | +0.148 [-0.177, +0.473] | +0.460 [-0.475, +1.395] | 0.582 | +0.231 / +0.055 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E1|1.8adr|hold20` | 34 | +0.409 [-0.042, +0.861] | +0.395 [-0.039, +0.829] | +1.198 [-0.017, +2.413] | 0.334 | +0.426 / +0.361 | 2.80 / 2.99 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.25adr|EMA21_TRAIL` | 56 | +0.204 [-0.272, +0.680] | +0.341 [-0.129, +0.812] | +0.496 [-0.427, +1.420] | 0.385 | +0.201 / +0.542 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.25adr|SWING_LOW_TRAIL` | 56 | +0.104 [-0.301, +0.510] | +0.265 [-0.130, +0.660] | +0.422 [-0.321, +1.165] | 0.421 | +0.280 / +0.243 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.25adr|X4` | 56 | +0.019 [-0.080, +0.117] | +0.172 [+0.070, +0.274] | +0.331 [+0.104, +0.557] | 0.038 | +0.129 / +0.233 | 2.15 / 2.11 | 0.00 | **LIFT ONLY** |
| `ARM1_EP_GAP|E2|1.25adr|X5` | 56 | +0.178 [-0.145, +0.502] | +0.354 [+0.036, +0.672] | +0.668 [-0.051, +1.387] | 0.235 | +0.343 / +0.370 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.25adr|hold10` | 56 | +0.126 [-0.276, +0.527] | +0.322 [-0.070, +0.714] | +0.623 [-0.153, +1.399] | 0.334 | +0.369 / +0.256 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.25adr|hold20` | 56 | +0.362 [-0.155, +0.880] | +0.503 [+0.029, +0.977] | +0.853 [-0.140, +1.845] | 0.284 | +0.458 / +0.567 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.5adr|EMA21_TRAIL` | 56 | +0.184 [-0.266, +0.633] | +0.314 [-0.133, +0.761] | +0.485 [-0.440, +1.411] | 0.398 | +0.164 / +0.529 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.5adr|SWING_LOW_TRAIL` | 56 | +0.091 [-0.296, +0.479] | +0.244 [-0.136, +0.624] | +0.412 [-0.332, +1.156] | 0.425 | +0.252 / +0.232 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.5adr|X4` | 56 | +0.022 [-0.075, +0.120] | +0.168 [+0.068, +0.268] | +0.329 [+0.102, +0.556] | 0.038 | +0.129 / +0.225 | 2.15 / 2.11 | 0.00 | **LIFT ONLY** |
| `ARM1_EP_GAP|E2|1.5adr|X5` | 56 | +0.222 [-0.083, +0.526] | +0.392 [+0.089, +0.694] | +0.739 [+0.034, +1.444] | 0.129 | +0.413 / +0.360 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.5adr|hold10` | 56 | +0.115 [-0.267, +0.498] | +0.302 [-0.076, +0.681] | +0.605 [-0.174, +1.385] | 0.334 | +0.340 / +0.249 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.5adr|hold20` | 56 | +0.390 [-0.089, +0.869] | +0.524 [+0.083, +0.966] | +0.913 [-0.064, +1.891] | 0.190 | +0.506 / +0.551 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.8adr|EMA21_TRAIL` | 56 | +0.180 [-0.237, +0.597] | +0.304 [-0.115, +0.723] | +0.516 [-0.412, +1.444] | 0.385 | +0.130 / +0.554 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.8adr|SWING_LOW_TRAIL` | 56 | +0.075 [-0.288, +0.439] | +0.222 [-0.137, +0.582] | +0.409 [-0.338, +1.156] | 0.443 | +0.236 / +0.203 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.8adr|X4` | 56 | +0.025 [-0.070, +0.120] | +0.163 [+0.067, +0.259] | +0.330 [+0.102, +0.557] | 0.038 | +0.126 / +0.215 | 2.15 / 2.11 | 0.00 | **LIFT ONLY** |
| `ARM1_EP_GAP|E2|1.8adr|X5` | 56 | +0.187 [-0.106, +0.480] | +0.344 [+0.046, +0.643] | +0.684 [-0.025, +1.393] | 0.208 | +0.334 / +0.359 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.8adr|hold10` | 56 | +0.102 [-0.264, +0.467] | +0.282 [-0.083, +0.647] | +0.582 [-0.206, +1.371] | 0.351 | +0.308 / +0.244 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM1_EP_GAP|E2|1.8adr|hold20` | 56 | +0.369 [-0.076, +0.815] | +0.494 [+0.078, +0.910] | +0.921 [-0.054, +1.895] | 0.190 | +0.443 / +0.568 | 2.15 / 2.11 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.25adr|EMA21_TRAIL` | 90 | +0.072 [-0.211, +0.355] | +0.123 [-0.135, +0.381] | +0.384 [-0.627, +1.395] | 0.574 | +0.293 / -0.098 | 3.67 / 3.68 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E1|1.25adr|SWING_LOW_TRAIL` | 90 | +0.031 [-0.172, +0.234] | +0.091 [-0.087, +0.270] | +0.355 [-0.352, +1.061] | 0.564 | +0.159 / +0.002 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.25adr|X4` | 90 | -0.047 [-0.123, +0.029] | +0.013 [-0.065, +0.091] | +0.045 [-0.243, +0.333] | 0.880 | -0.010 / +0.043 | 3.67 / 3.68 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E1|1.25adr|X5` | 90 | +0.093 [-0.120, +0.307] | +0.132 [-0.032, +0.295] | +0.461 [-0.214, +1.136] | 0.334 | +0.172 / +0.080 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.25adr|hold10` | 90 | +0.033 [-0.164, +0.230] | +0.130 [-0.023, +0.282] | +0.547 [-0.075, +1.170] | 0.334 | +0.201 / +0.036 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.25adr|hold20` | 90 | +0.143 [-0.163, +0.448] | +0.151 [-0.081, +0.382] | +0.599 [-0.335, +1.533] | 0.421 | +0.247 / +0.025 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.5adr|EMA21_TRAIL` | 90 | +0.072 [-0.211, +0.355] | +0.123 [-0.135, +0.381] | +0.384 [-0.627, +1.395] | 0.574 | +0.293 / -0.098 | 3.67 / 3.68 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E1|1.5adr|SWING_LOW_TRAIL` | 90 | +0.031 [-0.172, +0.234] | +0.091 [-0.087, +0.270] | +0.355 [-0.352, +1.061] | 0.564 | +0.159 / +0.002 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.5adr|X4` | 90 | -0.047 [-0.123, +0.029] | +0.013 [-0.065, +0.091] | +0.045 [-0.243, +0.333] | 0.880 | -0.010 / +0.043 | 3.67 / 3.68 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E1|1.5adr|X5` | 90 | +0.093 [-0.120, +0.307] | +0.132 [-0.032, +0.295] | +0.461 [-0.214, +1.136] | 0.334 | +0.172 / +0.080 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.5adr|hold10` | 90 | +0.033 [-0.164, +0.230] | +0.130 [-0.023, +0.282] | +0.547 [-0.075, +1.170] | 0.334 | +0.201 / +0.036 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.5adr|hold20` | 90 | +0.143 [-0.163, +0.448] | +0.151 [-0.081, +0.382] | +0.599 [-0.335, +1.533] | 0.421 | +0.247 / +0.025 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.8adr|EMA21_TRAIL` | 90 | +0.073 [-0.210, +0.356] | +0.124 [-0.134, +0.382] | +0.384 [-0.627, +1.396] | 0.574 | +0.293 / -0.098 | 3.67 / 3.68 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E1|1.8adr|SWING_LOW_TRAIL` | 90 | +0.032 [-0.171, +0.235] | +0.091 [-0.087, +0.270] | +0.355 [-0.352, +1.062] | 0.564 | +0.159 / +0.003 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.8adr|X4` | 90 | -0.047 [-0.123, +0.029] | +0.013 [-0.065, +0.091] | +0.045 [-0.243, +0.333] | 0.880 | -0.010 / +0.043 | 3.67 / 3.68 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E1|1.8adr|X5` | 90 | +0.093 [-0.120, +0.307] | +0.132 [-0.032, +0.295] | +0.461 [-0.215, +1.136] | 0.334 | +0.172 / +0.080 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.8adr|hold10` | 90 | +0.033 [-0.164, +0.230] | +0.130 [-0.023, +0.282] | +0.547 [-0.076, +1.169] | 0.334 | +0.201 / +0.036 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E1|1.8adr|hold20` | 90 | +0.143 [-0.163, +0.448] | +0.151 [-0.081, +0.383] | +0.599 [-0.335, +1.533] | 0.421 | +0.247 / +0.025 | 3.67 / 3.68 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E2|1.25adr|EMA21_TRAIL` | 143 | -0.025 [-0.267, +0.217] | +0.023 [-0.199, +0.246] | +0.108 [-0.624, +0.840] | 0.892 | +0.084 / -0.058 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.25adr|SWING_LOW_TRAIL` | 143 | -0.082 [-0.269, +0.105] | -0.022 [-0.184, +0.139] | +0.021 [-0.508, +0.549] | 0.880 | +0.019 / -0.079 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.25adr|X4` | 143 | -0.113 [-0.193, -0.034] | -0.037 [-0.116, +0.042] | -0.096 [-0.337, +0.145] | 0.574 | -0.084 / +0.026 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.25adr|X5` | 143 | -0.025 [-0.213, +0.164] | +0.001 [-0.161, +0.162] | +0.035 [-0.490, +0.559] | 1.000 | -0.036 / +0.051 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.25adr|hold10` | 143 | -0.052 [-0.234, +0.130] | +0.022 [-0.124, +0.168] | +0.165 [-0.330, +0.660] | 0.880 | +0.064 / -0.035 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.25adr|hold20` | 143 | +0.042 [-0.226, +0.310] | +0.042 [-0.176, +0.261] | +0.233 [-0.482, +0.948] | 0.877 | +0.050 / +0.033 | 3.08 / 3.08 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E2|1.5adr|EMA21_TRAIL` | 143 | -0.025 [-0.267, +0.218] | +0.023 [-0.199, +0.246] | +0.108 [-0.624, +0.840] | 0.892 | +0.084 / -0.058 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.5adr|SWING_LOW_TRAIL` | 143 | -0.082 [-0.268, +0.105] | -0.022 [-0.184, +0.140] | +0.021 [-0.508, +0.549] | 0.880 | +0.019 / -0.079 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.5adr|X4` | 143 | -0.113 [-0.193, -0.034] | -0.037 [-0.116, +0.042] | -0.096 [-0.337, +0.145] | 0.574 | -0.084 / +0.025 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.5adr|X5` | 143 | -0.025 [-0.213, +0.164] | +0.001 [-0.161, +0.162] | +0.034 [-0.490, +0.559] | 1.000 | -0.036 / +0.050 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.5adr|hold10` | 143 | -0.052 [-0.234, +0.130] | +0.022 [-0.124, +0.168] | +0.165 [-0.330, +0.660] | 0.880 | +0.064 / -0.035 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.5adr|hold20` | 143 | +0.042 [-0.226, +0.310] | +0.042 [-0.176, +0.261] | +0.232 [-0.483, +0.947] | 0.877 | +0.050 / +0.032 | 3.08 / 3.08 | 0.00 | **PROMISING** |
| `ARM2_EP_BURST|E2|1.8adr|EMA21_TRAIL` | 143 | -0.023 [-0.265, +0.219] | +0.024 [-0.199, +0.246] | +0.107 [-0.625, +0.840] | 0.892 | +0.084 / -0.057 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.8adr|SWING_LOW_TRAIL` | 143 | -0.080 [-0.266, +0.106] | -0.021 [-0.183, +0.140] | +0.021 [-0.507, +0.549] | 0.880 | +0.019 / -0.076 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.8adr|X4` | 143 | -0.113 [-0.192, -0.034] | -0.037 [-0.116, +0.041] | -0.095 [-0.337, +0.146] | 0.574 | -0.084 / +0.025 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.8adr|X5` | 143 | -0.025 [-0.213, +0.164] | -0.000 [-0.162, +0.161] | +0.031 [-0.494, +0.556] | 1.000 | -0.036 / +0.049 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.8adr|hold10` | 143 | -0.052 [-0.234, +0.130] | +0.022 [-0.125, +0.168] | +0.163 [-0.333, +0.659] | 0.880 | +0.064 / -0.036 | 3.08 / 3.08 | 0.00 | **NO EDGE SEEN** |
| `ARM2_EP_BURST|E2|1.8adr|hold20` | 143 | +0.042 [-0.226, +0.310] | +0.042 [-0.177, +0.260] | +0.229 [-0.486, +0.945] | 0.877 | +0.050 / +0.031 | 3.08 / 3.08 | 0.00 | **PROMISING** |
| `ARM3_DEP|E1|1.25adr|EMA21_TRAIL` | 238 | +0.130 [-0.024, +0.284] | +0.102 [-0.022, +0.226] | +0.450 [-0.054, +0.955] | 0.334 | +0.153 / +0.010 | 3.68 / 3.69 | 0.00 | **PROMISING** |
| `ARM3_DEP|E1|1.25adr|SWING_LOW_TRAIL` | 238 | -0.003 [-0.097, +0.091] | +0.011 [-0.066, +0.088] | +0.025 [-0.244, +0.293] | 0.880 | +0.055 / -0.067 | 3.68 / 3.69 | 0.00 | **NO EDGE SEEN** |
| `ARM3_DEP|E1|1.25adr|X4` | 238 | -0.031 [-0.064, +0.001] | +0.015 [-0.016, +0.046] | +0.042 [-0.047, +0.131] | 0.574 | +0.023 / +0.001 | 3.68 / 3.69 | 0.00 | **PROMISING** |
| `ARM3_DEP|E1|1.25adr|X5` | 238 | +0.187 [+0.052, +0.323] | +0.097 [-0.009, +0.202] | +0.373 [-0.031, +0.778] | 0.334 | +0.150 / -0.000 | 3.68 / 3.69 | 0.00 | **PROFITABLE AFTER COSTS** |
| `ARM3_DEP|E1|1.25adr|hold10` | 238 | +0.131 [+0.020, +0.243] | +0.132 [+0.042, +0.221] | +0.399 [+0.132, +0.666] | 0.086 | +0.191 / +0.025 | 3.68 / 3.69 | 0.00 | **LIFT ONLY** |
| `ARM3_DEP|E1|1.25adr|hold20` | 238 | +0.266 [+0.082, +0.449] | +0.144 [-0.004, +0.291] | +0.529 [-0.015, +1.074] | 0.334 | +0.182 / +0.075 | 3.68 / 3.69 | 0.00 | **PROFITABLE AFTER COSTS** |
| `ARM3_DEP|E1|1.5adr|EMA21_TRAIL` | 238 | +0.132 [-0.022, +0.285] | +0.102 [-0.022, +0.226] | +0.448 [-0.057, +0.953] | 0.334 | +0.153 / +0.010 | 3.68 / 3.69 | 0.00 | **PROMISING** |
| `ARM3_DEP|E1|1.5adr|SWING_LOW_TRAIL` | 238 | -0.002 [-0.096, +0.091] | +0.009 [-0.067, +0.086] | +0.021 [-0.247, +0.290] | 0.887 | +0.052 / -0.068 | 3.68 / 3.69 | 0.00 | **NO EDGE SEEN** |
| `ARM3_DEP|E1|1.5adr|X4` | 238 | -0.032 [-0.064, +0.001] | +0.013 [-0.018, +0.043] | +0.039 [-0.051, +0.128] | 0.605 | +0.020 / -0.001 | 3.68 / 3.69 | 0.00 | **NO EDGE SEEN** |
| `ARM3_DEP|E1|1.5adr|X5` | 238 | +0.189 [+0.054, +0.325] | +0.099 [-0.007, +0.205] | +0.376 [-0.029, +0.780] | 0.334 | +0.149 / +0.007 | 3.68 / 3.69 | 0.00 | **PROFITABLE AFTER COSTS** |
| `ARM3_DEP|E1|1.5adr|hold10` | 238 | +0.132 [+0.020, +0.243] | +0.130 [+0.040, +0.219] | +0.396 [+0.129, +0.664] | 0.086 | +0.187 / +0.026 | 3.68 / 3.69 | 0.00 | **LIFT ONLY** |
| `ARM3_DEP|E1|1.5adr|hold20` | 238 | +0.270 [+0.089, +0.451] | +0.145 [-0.002, +0.291] | +0.529 [-0.015, +1.074] | 0.334 | +0.186 / +0.070 | 3.68 / 3.69 | 0.00 | **PROFITABLE AFTER COSTS** |
| `ARM3_DEP|E1|1.8adr|EMA21_TRAIL` | 238 | +0.142 [-0.010, +0.293] | +0.111 [-0.012, +0.234] | +0.463 [-0.041, +0.968] | 0.334 | +0.153 / +0.035 | 3.68 / 3.69 | 0.00 | **PROMISING** |
| `ARM3_DEP|E1|1.8adr|SWING_LOW_TRAIL` | 238 | +0.000 [-0.092, +0.093] | +0.010 [-0.066, +0.086] | +0.020 [-0.249, +0.289] | 0.880 | +0.052 / -0.066 | 3.68 / 3.69 | 0.00 | **NO EDGE SEEN** |
| `ARM3_DEP|E1|1.8adr|X4` | 238 | -0.031 [-0.062, -0.001] | +0.011 [-0.018, +0.040] | +0.036 [-0.054, +0.126] | 0.624 | +0.018 / -0.001 | 3.68 / 3.69 | 0.00 | **NO EDGE SEEN** |
| `ARM3_DEP|E1|1.8adr|X5` | 238 | +0.198 [+0.063, +0.332] | +0.107 [+0.000, +0.214] | +0.392 [-0.015, +0.798] | 0.333 | +0.153 / +0.024 | 3.68 / 3.69 | 0.00 | **PROFITABLE AFTER COSTS** |
| `ARM3_DEP|E1|1.8adr|hold10` | 238 | +0.134 [+0.025, +0.244] | +0.131 [+0.043, +0.219] | +0.401 [+0.132, +0.669] | 0.086 | +0.185 / +0.033 | 3.68 / 3.69 | 0.00 | **LIFT ONLY** |
| `ARM3_DEP|E1|1.8adr|hold20` | 238 | +0.277 [+0.098, +0.457] | +0.150 [+0.003, +0.296] | +0.540 [-0.006, +1.085] | 0.322 | +0.184 / +0.088 | 3.68 / 3.69 | 0.00 | **PROFITABLE AFTER COSTS** |
| `ARM3_DEP|E2|1.25adr|EMA21_TRAIL` | 355 | +0.091 [-0.054, +0.235] | +0.082 [-0.035, +0.199] | +0.297 [-0.112, +0.707] | 0.398 | +0.108 / +0.042 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.25adr|SWING_LOW_TRAIL` | 355 | +0.009 [-0.087, +0.105] | +0.031 [-0.041, +0.103] | +0.057 [-0.160, +0.274] | 0.589 | +0.044 / +0.012 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.25adr|X4` | 355 | -0.033 [-0.070, +0.005] | +0.017 [-0.013, +0.047] | +0.044 [-0.037, +0.127] | 0.500 | +0.023 / +0.008 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.25adr|X5` | 355 | +0.162 [+0.027, +0.296] | +0.087 [-0.013, +0.187] | +0.286 [-0.058, +0.630] | 0.334 | +0.113 / +0.047 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.25adr|hold10` | 355 | +0.110 [-0.011, +0.231] | +0.122 [+0.028, +0.216] | +0.314 [+0.052, +0.576] | 0.129 | +0.158 / +0.067 | 3.34 / 3.34 | 0.00 | **NO EDGE SEEN** |
| `ARM3_DEP|E2|1.25adr|hold20` | 355 | +0.219 [+0.040, +0.398] | +0.119 [-0.022, +0.260] | +0.378 [-0.087, +0.844] | 0.334 | +0.141 / +0.086 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.5adr|EMA21_TRAIL` | 355 | +0.093 [-0.051, +0.237] | +0.083 [-0.033, +0.200] | +0.296 [-0.114, +0.705] | 0.390 | +0.110 / +0.043 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.5adr|SWING_LOW_TRAIL` | 355 | +0.012 [-0.084, +0.107] | +0.032 [-0.039, +0.103] | +0.056 [-0.162, +0.273] | 0.582 | +0.045 / +0.013 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.5adr|X4` | 355 | -0.030 [-0.066, +0.005] | +0.018 [-0.011, +0.047] | +0.045 [-0.037, +0.127] | 0.443 | +0.023 / +0.010 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.5adr|X5` | 355 | +0.153 [+0.019, +0.288] | +0.081 [-0.019, +0.181] | +0.276 [-0.070, +0.621] | 0.334 | +0.117 / +0.025 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.5adr|hold10` | 355 | +0.110 [-0.010, +0.230] | +0.121 [+0.029, +0.213] | +0.312 [+0.050, +0.575] | 0.129 | +0.156 / +0.068 | 3.34 / 3.34 | 0.00 | **NO EDGE SEEN** |
| `ARM3_DEP|E2|1.5adr|hold20` | 355 | +0.222 [+0.045, +0.398] | +0.120 [-0.019, +0.260] | +0.377 [-0.088, +0.843] | 0.334 | +0.143 / +0.085 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.8adr|EMA21_TRAIL` | 355 | +0.101 [-0.040, +0.243] | +0.088 [-0.026, +0.203] | +0.304 [-0.106, +0.713] | 0.351 | +0.107 / +0.060 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.8adr|SWING_LOW_TRAIL` | 355 | +0.015 [-0.079, +0.109] | +0.032 [-0.038, +0.102] | +0.053 [-0.165, +0.271] | 0.582 | +0.044 / +0.014 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.8adr|X4` | 355 | -0.030 [-0.064, +0.004] | +0.016 [-0.012, +0.043] | +0.042 [-0.040, +0.124] | 0.486 | +0.021 / +0.007 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.8adr|X5` | 355 | +0.157 [+0.023, +0.292] | +0.085 [-0.015, +0.185] | +0.284 [-0.065, +0.632] | 0.334 | +0.115 / +0.038 | 3.34 / 3.34 | 0.00 | **PROMISING** |
| `ARM3_DEP|E2|1.8adr|hold10` | 355 | +0.112 [-0.005, +0.229] | +0.118 [+0.029, +0.207] | +0.312 [+0.049, +0.575] | 0.129 | +0.148 / +0.072 | 3.34 / 3.34 | 0.00 | **NO EDGE SEEN** |
| `ARM3_DEP|E2|1.8adr|hold20` | 355 | +0.226 [+0.052, +0.401] | +0.121 [-0.017, +0.259] | +0.382 [-0.086, +0.849] | 0.334 | +0.137 / +0.097 | 3.34 / 3.34 | 0.00 | **PROMISING** |

## 3. APOLLO (pre-results rule), registered verdict

- Sample in the discovery window: **0** positions. Board-meeting intimations in window: 0.
- Verdict rule (registered): PROFITABLE AFTER COSTS, LIFT ONLY (SELECTIVE minus HOLD_ALL, and SELECTIVE must beat EXIT_BEFORE on the mean), PROMISING, NO EDGE SEEN, UNDERPOWERED (n < 30 or sessions < 15).
- Verdict: **UNDERPOWERED**. The discovery window has no board-meeting intimations (announcements feed starts 2025-12), so the PIT sample is empty.
- HOLD_ALL n/a R n/a; EXIT_BEFORE_ALL n/a R n/a; SELECTIVE n/a R n/a.
- Units: every policy in R of the original risk unit (1.5 ADR per share).

## 4. In-family ranker (EXPLORATORY, not a ladder verdict)

| Arm | Q1 minus all (E2, 1.5 ADR, hold10) | CI | q_lift | halves |
|---|---|---|---|---|
| ARM1_EP_GAP | +0.041 | [-0.443, +0.524] | 1.000 | -0.098 / +0.290 |
| ARM2_EP_BURST | +0.160 | [-0.114, +0.433] | 0.486 | +0.229 / +0.063 |
| ARM3_DEP | +0.039 | [-0.139, +0.217] | 0.854 | -0.035 / +0.139 |

## 5. PEAD swing drift (hold10 vs hold20, E2, 1.5 ADR) - descriptive, outside the prereg ladder, point estimates only

- ARM1_EP_GAP: hold10 +0.115 R, hold20 +0.390 R, expansion +0.275 R, descriptive: SUSTAINED_PEAD_DRIFT.
- ARM2_EP_BURST: hold10 -0.052 R, hold20 +0.042 R, expansion +0.094 R, descriptive: SUSTAINED_PEAD_DRIFT.
- ARM3_DEP: hold10 +0.110 R, hold20 +0.222 R, expansion +0.111 R, descriptive: SUSTAINED_PEAD_DRIFT.

## 6. Premise checks and data facts (measured)

- Source file `results_backfill.jsonl`: 40734 rows, not 4,218. The 4,218 figure is the Dec-2025..Jun-2026 subset from the earlier backfill; that subset is in the locked year.
- Excluded rows: upcoming 0, no quarter label 570, outside discovery 19867, symbol not in bar universe 1043, reaction after last session 24, duplicate symbol-session 40.
- Reactions mapped (point-in-time from published_at): 19190.
- Board-meeting intimations in window: 0 (announcements feed first intimation 2025-12-01, cover from 2025-12-31).
- F&O auction break (2026-08-03) masks 0 cells: none inside the discovery window.
- Completeness of the results backfill against NSE totals: Unverified.

## 7. Method

- Stop: min(entry_ref - m*ADR, structural low), m in {1.25, 1.5, 1.8}. Controls: same ADR distance as the paired event, own entry and ADR.
- Exits: hold10, hold20, X4, X5 (legacy), EMA21_TRAIL, SWING_LOW_TRAIL (both from day 3). Trail rules have no day-2 choke.
- Controls: K = 80 draws per event on the same session and tier, excluding every signal name of that session. Event statistics use 2-way clustered bootstrap (2000 resamples).
- BH q-values over every declared cell (net family and lift family). Cells with n < 30 get p = 1.
- Changelog and every deviation from v1: `design/data/catalyst_w5/prereg_v2.json` (`changelog`).
- v1 report: `design/data/catalyst_w5/report_v1_superseded.md`.

## 8. Not done in this study's files

- copilot.py APOLLO wiring and tests (audit 1.18, item 8): owned by the other agent; not edited.
- build_graph_v2.json EGE_W5 status (item 9): not edited (not an owned file). Recommended status IN_PROGRESS, not DONE, because the APOLLO verdict is UNDERPOWERED.


## Locked-year confirmation (attr-satmaps-dep-confirm-20261101-001)

Study script changed after this confirmation (m9/m10, labels/constants only); confirmation results stand as run at hash 21919718dace9ddbb13bc434513d83f61d182d8873a27a865d503ed83fa11125.

**Answer:** Not confirmed. None of the 7 pre-declared cells (the 6 ARM3_DEP|E1 cells that were PROFITABLE AFTER COSTS in discovery, plus `ARM1_EP_GAP|E1|1.8adr|hold20`) has a net R CI lower bound above 0 or a lift CI lower bound above 0 on 2025-11-01..2026-10-27. The pooled six-cell ARM3 result is NOT CONFIRMED. Lift point estimates stay positive (+0.09 to +0.17 R on the ARM3 cells) but their CIs cross zero. Net R is about zero (X5 cells -0.04 to -0.07 R; hold20 cells +0.005 to +0.012 R), against +0.27 R in discovery.

**Status:** CONFIRMATION, one run. Not PROVEN. Only 3 results seasons were covered (see the coverage note under Risks).

Pre-registration: `design/data/catalyst_w5/confirm_prereg.json`, file sha256 `764969b71884d584f66e9db0df433d6b60767c53cd4af963e38917fcf38324c9`, protocol sha256 `7f40a26b7613d313c349b1c31a3f13028b083eb0ab0d8237b872eb908aa3d1bc`, study script sha256 `21919718dace9ddbb13bc434513d83f61d182d8873a27a865d503ed83fa11125`. Runner: `tools/testlab/confirm_dep.py`. Output: `design/data/catalyst_w5/confirm_results.json`.

| Cell (E1 buy-stop) | Signals / sessions | Net R mean [95% CI] | Lift R mean [95% CI] | Net halves | Lift halves | Verdict |
|---|---|---|---|---|---|---|
| `ARM3_DEP|1.25adr|X5` | 106 / 54 | -0.041 [-0.265, +0.184] | +0.109 [-0.073, +0.290] | -0.36 / +0.49 | -0.08 / +0.43 | NOT CONFIRMED |
| `ARM3_DEP|1.25adr|hold20` | 106 / 54 | +0.008 [-0.279, +0.294] | +0.166 [-0.062, +0.393] | -0.41 / +0.69 | -0.10 / +0.60 | NOT CONFIRMED |
| `ARM3_DEP|1.5adr|X5` | 106 / 54 | -0.066 [-0.298, +0.167] | +0.088 [-0.099, +0.274] | -0.39 / +0.48 | -0.11 / +0.41 | NOT CONFIRMED |
| `ARM3_DEP|1.5adr|hold20` | 106 / 54 | +0.005 [-0.279, +0.289] | +0.164 [-0.061, +0.389] | -0.40 / +0.67 | -0.08 / +0.57 | NOT CONFIRMED |
| `ARM3_DEP|1.8adr|X5` | 106 / 54 | -0.052 [-0.282, +0.178] | +0.098 [-0.086, +0.281] | -0.37 / +0.47 | -0.08 / +0.40 | NOT CONFIRMED |
| `ARM3_DEP|1.8adr|hold20` | 106 / 54 | +0.012 [-0.267, +0.290] | +0.165 [-0.056, +0.385] | -0.38 / +0.65 | -0.07 / +0.55 | NOT CONFIRMED |
| `ARM1_EP_GAP|1.8adr|hold20` | 23 / 17 | -0.113 [-0.504, +0.279] | +0.084 [-0.253, +0.421] | -0.15 / -0.07 | +0.26 / -0.14 | NOT CONFIRMED (UNDERPOWERED, n < 30) |
| **Pooled ARM3, 6 cells, per event** | 106 / 54 | -0.022 [-0.276, +0.232] | +0.131 [-0.070, +0.332] | -0.38 / +0.57 | -0.09 / +0.49 | **NOT CONFIRMED** |

Splits: `all_rows` and `excl_postswitch_fno` are identical. Zero signals were dropped and zero filled trades touch a post-switch F&O stock-day, because no signal is dated on or after 2026-06-10 (last signal 2026-06-09). The labels use both splits, so this changes nothing. Events: 184 ARM3 signals, 106 filled at E1 (the fill count is the same for every stop and exit). Reactions mapped: 9,780 (point-in-time from `published_at`). Board-meeting intimations: first 2025-12-01 (not used).

Rules applied (pre-declared): CONFIRMED PROFITABLE = net R 2-way CI lower bound > 0 in both splits; LIFT CONFIRMED = lift CI lower bound > 0 in both splits; otherwise NOT CONFIRMED; any cell with n < 30 or sessions < 15 is UNDERPOWERED and cannot be confirmed. No multiplicity correction is applied (7 cells and 1 pool, each at 95%).

Disclosures:
1. Not blind. Study v1 (`results_v1.json`) read locked-year sessions (the 250 sessions ending 2026-10-27), and the v2 design changes (stop floor, added exits, dropped hold5) followed v1 outcomes. The 6 ARM3 cells and the ARM1 cell were chosen only from v2 discovery results (window ends 2025-10-31), so they were not picked on locked-year results. The design they came from was shaped after v1 saw locked-year data, so indirect exposure cannot be ruled out.
2. Two executions. The first run computed both splits in memory and then crashed (KeyError in label lookup) before writing any output. No numbers were inspected. The second run used the same seeded path with a fixed label lookup. `runs.log` records the aborted attempt.
3. Post-result diagnostics. After the results, I counted F&O mask coverage and signal dates (counts only, used to explain the identical splits). I did not tune anything on them.
4. Replica check. `confirm_dep.py --validate-discovery` replays the path on the discovery window and reproduces the 7 cells of `results_v2.json` exactly (worst absolute difference 0.000000).
5. Reporting slip. The pooled row's `ctrl_net_R_mean` field holds the mean lift value. No label uses it, and the pooled control mean is not reported.

Risks:
- Coverage: the results feed (`results_backfill.jsonl`) has 1,720 usable rows for Nov 2025, 1,537 for Feb 2026, 1,907 for May 2026, 21 for Jun 2026, 2 for Jul 2026, and none for Aug-Oct 2026. The Q1 FY27 season is effectively untested. Whether the feed is complete for Jul-Oct 2026 is Unverified; v2 also left feed completeness against NSE totals Unverified.
- Sample size: the ARM3 cells rest on 106 events across 54 sessions. The CIs are wide, and any positive lift is inside the noise.
- The locked window ends 2026-10-27 as specified. Sessions 2026-10-28..30 exist in the bhav calendar and were not loaded.
- The NSE holiday-list warning (stale 2025 list, weekday rule only) was printed by `stamps.py` during the runs. The session list comes from the bhav files, not that calendar, but I did not verify this path further.

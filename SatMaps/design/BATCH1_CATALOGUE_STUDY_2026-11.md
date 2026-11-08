# Batch 1 Catalogue study, v2 (RB_BATCH1_STUDY): report

Attribution-ID: `attr-satmaps-batch1-rework-20261101-001`

Pre-registration: `design/data/batch1_catalogue/prereg_v2.json`, protocol SHA-256 `45c368a1b773f0aa6e23fe46c9607d4b4b43b71459f40afea4c8cb4a3e9b2c42`, script SHA-256 `6704c7c9dcb18c857400616b7ca183d0755a5cb60d00caea038e2eb77f60ab7a`. Supersedes v1 (`prereg_v1.json`, protocol SHA-256 `a709384873fba7dd...`).

Status: EXPLORATORY. Nothing here is PROVEN or SUPPORTED. v2 was registered after the v1 outcomes had been computed and read, so it is a corrected post-hoc study, not a blind test.

## Answer

No cell is PROFITABLE AFTER COSTS and none is LIFT ONLY. Of 39 declared cells, 24 are PROMISING, 15 NO EDGE SEEN, 0 UNDERPOWERED.

- The v1 LIFT ONLY labels on the leader arms do not survive. The leader control is now the #1 RS63 member; its lift falls to +0.017R and +0.030R with CIs crossing zero.
- The leader-beats-laggard claim is not supported. The paired laggard-minus-leader difference is +0.04R (CI -0.24 to +0.30, 365 pairs, 179 dates).
- The "+0.333R" figure is a Q1 sub-split (v1 n=16). In v2 the F12 Q1 sub-split is +0.347R at n=15, with a CI that crosses zero, and it carries no label.
- Caution: under the prereg text, PROMISING needs only a positive lift in both halves and a CI that crosses zero or n < 100. It does not need positive net R. 14 of the 24 PROMISING cells have negative net R. Read PROMISING as a lift candidate, not as a profitable cell.
- True E3 fill rate: 250 of 768 valid setups (32.6%). No setup is invalid under the 1.25 ADR floor. The audit's 467 invalid setups came from the old max() stop.
- Stop-width medians (ADR, valid signals): F17 laggard N10 E2 1.25, laggard N10 E1 1.37, leader N10 E2 1.43, laggard ALL 1.25, leader ALL 1.32; F11 1.39; F12 1.25; F04 E2 1.25 (p95 1.25, max 2.27); F04 E3 1.25 (max 1.77). For F04 the floor binds for most signals.

## 1. v2 verdict cells

Fill (valid) = filled / signals with stop < entry. Invalid = stop >= entry (counted separately, not unfilled). Net R and lift are in R units; lift is the paired difference to matched random controls.

| Cell | Stop rule | Signals | Invalid | Valid | Filled | Fill (valid) | Sessions | Net R [95% CI] | Win% | Net ADR | Lift [95% CI] | q_lift | Halves net R | Halves lift | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `F17_LAGGARD_N10_E2_X5` | F17 | 1735 | 0 | 1735 | 1735 | 100.0% | 219 | -0.150 [-0.246, -0.051] | 47.3% | -0.19 | +0.076 [-0.003, +0.160] | 0.351 | -0.260 / -0.085 | +0.069 / +0.081 | **PROMISING** |
| `F17_LAGGARD_N10_E2_X4` | F17 | 1735 | 0 | 1735 | 1735 | 100.0% | 219 | -0.104 [-0.171, -0.036] | 47.0% | -0.14 | +0.062 [+0.011, +0.118] | 0.304 | -0.114 / -0.099 | +0.102 / +0.038 | **NO EDGE SEEN** |
| `F17_LAGGARD_N10_E2_HOLD10` | F17 | 1735 | 0 | 1735 | 1735 | 100.0% | 219 | -0.141 [-0.267, -0.010] | 35.2% | -0.18 | +0.142 [+0.034, +0.258] | 0.234 | -0.284 / -0.055 | +0.127 / +0.150 | **NO EDGE SEEN** |
| `F17_LAGGARD_N10_E2_HOLD15` | F17 | 1735 | 0 | 1735 | 1735 | 100.0% | 219 | -0.122 [-0.270, +0.040] | 32.5% | -0.16 | +0.144 [+0.008, +0.289] | 0.304 | -0.328 / +0.002 | +0.107 / +0.166 | **NO EDGE SEEN** |
| `F17_LAGGARD_N10_E2_HOLD20` | F17 | 1735 | 0 | 1735 | 1735 | 100.0% | 219 | -0.133 [-0.304, +0.045] | 29.0% | -0.17 | +0.143 [-0.011, +0.314] | 0.351 | -0.353 / -0.002 | +0.132 / +0.150 | **PROMISING** |
| `F17_LAGGARD_N10_E2_X6` | F17 | 1735 | 0 | 1735 | 1735 | 100.0% | 219 | -0.142 [-0.252, -0.029] | 49.3% | -0.18 | +0.098 [+0.011, +0.193] | 0.304 | -0.249 / -0.078 | +0.131 / +0.079 | **NO EDGE SEEN** |
| `F17_LAGGARD_N10_E1_X5` | F17 | 1735 | 0 | 1735 | 736 | 42.4% | 184 | -0.199 [-0.332, -0.062] | 45.4% | -0.26 | +0.055 [-0.069, +0.182] | 0.679 | -0.303 / -0.135 | +0.029 / +0.071 | **PROMISING** |
| `F17_LEADER_N10_E2_X5` | F17 | 553 | 0 | 553 | 553 | 100.0% | 213 | -0.202 [-0.406, -0.012] | 45.0% | -0.28 | +0.017 [-0.175, +0.176] | 0.893 | -0.288 / -0.113 | -0.023 / +0.057 | **NO EDGE SEEN** |
| `F17_LEADER_N10_E2_HOLD10` | F17 | 553 | 0 | 553 | 553 | 100.0% | 213 | -0.217 [-0.486, +0.018] | 33.6% | -0.30 | +0.030 [-0.204, +0.248] | 0.893 | -0.290 / -0.142 | -0.013 / +0.075 | **NO EDGE SEEN** |
| `F17_LEADER_N10_E2_HOLD15` | F17 | 553 | 0 | 553 | 553 | 100.0% | 213 | -0.180 [-0.507, +0.127] | 29.5% | -0.25 | +0.082 [-0.202, +0.368] | 0.728 | -0.291 / -0.064 | +0.054 / +0.111 | **PROMISING** |
| `F17_LEADER_N10_E2_HOLD20` | F17 | 553 | 0 | 553 | 553 | 100.0% | 213 | -0.159 [-0.504, +0.224] | 26.0% | -0.22 | +0.130 [-0.190, +0.459] | 0.708 | -0.298 / -0.014 | +0.099 / +0.162 | **PROMISING** |
| `F17_LEADER_N10_E2_X6` | F17 | 553 | 0 | 553 | 553 | 100.0% | 213 | -0.171 [-0.413, +0.047] | 45.8% | -0.24 | +0.060 [-0.169, +0.271] | 0.728 | -0.280 / -0.058 | +0.013 / +0.110 | **PROMISING** |
| `F17_LAGGARD_ALL_E2_X5` | F17 | 2916 | 0 | 2916 | 2916 | 100.0% | 225 | -0.173 [-0.254, -0.086] | 46.3% | -0.22 | +0.054 [-0.011, +0.120] | 0.374 | -0.293 / -0.099 | +0.039 / +0.064 | **PROMISING** |
| `F17_LEADER_ALL_E2_X5` | F17 | 1470 | 0 | 1470 | 1469 | 99.9% | 230 | -0.162 [-0.288, -0.045] | 47.3% | -0.22 | +0.030 [-0.081, +0.137] | 0.728 | -0.206 / -0.115 | +0.024 / +0.037 | **PROMISING** |
| `F11_INSIDER_E2_HOLD10` | F11 | 217 | 0 | 217 | 217 | 100.0% | 100 | -0.073 [-0.692, +0.328] | 43.8% | -0.07 | +0.015 [-0.553, +0.389] | 0.908 | +0.198 / -0.287 | +0.173 / -0.111 | **NO EDGE SEEN** |
| `F11_INSIDER_E2_HOLD15` | F11 | 217 | 0 | 217 | 216 | 99.5% | 99 | -0.057 [-0.633, +0.469] | 38.0% | -0.06 | +0.015 [-0.558, +0.496] | 0.908 | +0.197 / -0.260 | +0.134 / -0.080 | **NO EDGE SEEN** |
| `F11_INSIDER_E2_HOLD20` | F11 | 217 | 0 | 217 | 215 | 99.1% | 98 | -0.077 [-0.695, +0.515] | 34.4% | -0.08 | -0.047 [-0.640, +0.488] | 0.908 | +0.186 / -0.290 | +0.067 / -0.139 | **NO EDGE SEEN** |
| `F11_INSIDER_E2_X5` | F11 | 217 | 0 | 217 | 217 | 100.0% | 100 | -0.003 [-0.286, +0.257] | 55.8% | +0.01 | +0.069 [-0.164, +0.291] | 0.728 | +0.098 / -0.084 | +0.078 / +0.062 | **PROMISING** |
| `F11_INSIDER_E2_X4` | F11 | 217 | 0 | 217 | 217 | 100.0% | 100 | -0.030 [-0.190, +0.148] | 48.9% | -0.04 | +0.088 [-0.059, +0.245] | 0.546 | -0.068 / +0.001 | +0.016 / +0.145 | **PROMISING** |
| `F11_INSIDER_E2_X6` | F11 | 217 | 0 | 217 | 215 | 99.1% | 98 | +0.053 [-0.244, +0.352] | 57.7% | +0.08 | +0.123 [-0.118, +0.373] | 0.631 | +0.097 / +0.018 | +0.056 / +0.177 | **PROMISING** |
| `F12_DEALS_E2_HOLD5` | F12 | 63 | 0 | 63 | 63 | 100.0% | 48 | +0.060 [-0.364, +0.549] | 41.3% | +0.08 | +0.182 [-0.282, +0.710] | 0.728 | +0.126 / +0.029 | +0.206 / +0.172 | **PROMISING** |
| `F12_DEALS_E2_HOLD10` | F12 | 63 | 0 | 63 | 63 | 100.0% | 48 | +0.043 [-0.440, +0.626] | 46.0% | +0.06 | +0.176 [-0.344, +0.727] | 0.728 | +0.036 / +0.046 | +0.225 / +0.153 | **PROMISING** |
| `F12_DEALS_E2_HOLD15` | F12 | 63 | 0 | 63 | 63 | 100.0% | 48 | -0.274 [-1.256, +0.580] | 28.6% | -0.39 | -0.057 [-1.033, +0.794] | 0.915 | -0.262 / -0.279 | -0.000 / -0.083 | **NO EDGE SEEN** |
| `F12_DEALS_E2_HOLD20` | F12 | 63 | 0 | 63 | 63 | 100.0% | 48 | -0.350 [-1.340, +0.485] | 31.8% | -0.49 | -0.105 [-1.012, +0.657] | 0.893 | -0.287 / -0.379 | -0.065 / -0.124 | **NO EDGE SEEN** |
| `F12_DEALS_E2_X5` | F12 | 63 | 0 | 63 | 63 | 100.0% | 48 | +0.113 [-0.337, +0.553] | 58.7% | +0.14 | +0.233 [-0.226, +0.724] | 0.620 | +0.040 / +0.147 | +0.171 / +0.262 | **PROMISING** |
| `F12_DEALS_E2_X4` | F12 | 63 | 0 | 63 | 63 | 100.0% | 48 | -0.075 [-0.290, +0.145] | 47.6% | -0.11 | +0.042 [-0.207, +0.275] | 0.843 | +0.118 / -0.164 | +0.225 / -0.043 | **NO EDGE SEEN** |
| `F12_DEALS_E2_X6` | F12 | 63 | 0 | 63 | 63 | 100.0% | 48 | +0.048 [-0.410, +0.528] | 55.6% | +0.05 | +0.231 [-0.240, +0.717] | 0.620 | -0.024 / +0.081 | +0.211 / +0.241 | **PROMISING** |
| `F04_PULLBACK_E2_X5` | F04 | 768 | 0 | 768 | 768 | 100.0% | 165 | -0.043 [-0.202, +0.129] | 49.4% | -0.05 | +0.126 [-0.025, +0.269] | 0.374 | -0.194 / +0.032 | +0.033 / +0.173 | **PROMISING** |
| `F04_PULLBACK_E2_X4` | F04 | 768 | 0 | 768 | 768 | 100.0% | 165 | -0.098 [-0.203, +0.001] | 53.0% | -0.12 | +0.028 [-0.060, +0.110] | 0.728 | -0.113 / -0.091 | +0.021 / +0.032 | **PROMISING** |
| `F04_PULLBACK_E2_HOLD10` | F04 | 768 | 0 | 768 | 768 | 100.0% | 165 | -0.035 [-0.255, +0.189] | 37.6% | -0.04 | +0.153 [-0.062, +0.355] | 0.374 | -0.269 / +0.082 | -0.016 / +0.238 | **NO EDGE SEEN** |
| `F04_PULLBACK_E2_HOLD15` | F04 | 768 | 0 | 768 | 768 | 100.0% | 165 | +0.007 [-0.254, +0.289] | 35.4% | +0.01 | +0.255 [+0.015, +0.498] | 0.304 | -0.312 / +0.168 | +0.103 / +0.331 | **NO EDGE SEEN** |
| `F04_PULLBACK_E2_HOLD20` | F04 | 768 | 0 | 768 | 768 | 100.0% | 165 | -0.032 [-0.316, +0.257] | 31.9% | -0.04 | +0.213 [-0.056, +0.459] | 0.374 | -0.312 / +0.109 | +0.089 / +0.276 | **PROMISING** |
| `F04_PULLBACK_E2_X6` | F04 | 768 | 0 | 768 | 768 | 100.0% | 165 | -0.028 [-0.203, +0.160] | 51.2% | -0.03 | +0.144 [-0.008, +0.305] | 0.351 | -0.207 / +0.062 | +0.033 / +0.199 | **PROMISING** |
| `F04_PULLBACK_E3_X5` | F04 | 768 | 0 | 768 | 250 | 32.6% | 106 | +0.083 [-0.175, +0.342] | 55.6% | +0.11 | +0.156 [-0.079, +0.397] | 0.482 | -0.057 / +0.168 | +0.043 / +0.223 | **PROMISING** |
| `F04_PULLBACK_E3_X4` | F04 | 768 | 0 | 768 | 250 | 32.6% | 106 | -0.011 [-0.199, +0.165] | 61.2% | -0.01 | +0.066 [-0.102, +0.225] | 0.708 | -0.069 / +0.024 | -0.007 / +0.111 | **NO EDGE SEEN** |
| `F04_PULLBACK_E3_HOLD10` | F04 | 768 | 0 | 768 | 250 | 32.6% | 106 | +0.110 [-0.219, +0.530] | 42.4% | +0.14 | +0.234 [-0.054, +0.577] | 0.374 | -0.028 / +0.193 | +0.109 / +0.307 | **PROMISING** |
| `F04_PULLBACK_E3_HOLD15` | F04 | 768 | 0 | 768 | 250 | 32.6% | 106 | +0.177 [-0.257, +0.634] | 36.0% | +0.22 | +0.336 [-0.053, +0.801] | 0.374 | -0.079 / +0.332 | +0.069 / +0.496 | **PROMISING** |
| `F04_PULLBACK_E3_HOLD20` | F04 | 768 | 0 | 768 | 250 | 32.6% | 106 | +0.125 [-0.364, +0.708] | 32.8% | +0.15 | +0.280 [-0.232, +0.819] | 0.620 | -0.059 / +0.236 | +0.123 / +0.374 | **PROMISING** |
| `F04_PULLBACK_E3_X6` | F04 | 768 | 0 | 768 | 250 | 32.6% | 106 | +0.115 [-0.175, +0.405] | 56.0% | +0.14 | +0.203 [-0.053, +0.479] | 0.374 | -0.058 / +0.220 | +0.063 / +0.287 | **PROMISING** |

## 2. Stop-width distribution after the fix (ADR units, valid signals)

| Family | Arm | Entry | Signals (valid) | p05 | Median | p95 | Min | Max | Share < 1.25 ADR | Share > 1.5 ADR |
|---|---|---|---|---|---|---|---|---|---|---|
| F17 | LAGGARD_N10 | E2 | 1735 | 1.25 | 1.25 | 1.50 | 1.25 | 1.50 | 0.0% | 0.0% |
| F17 | LAGGARD_N10 | E1 | 1735 | 1.25 | 1.37 | 1.50 | 1.25 | 1.50 | 0.0% | 0.0% |
| F17 | LEADER_N10 | E2 | 553 | 1.25 | 1.43 | 1.50 | 1.25 | 1.50 | 0.0% | 0.0% |
| F17 | LAGGARD_ALL | E2 | 2916 | 1.25 | 1.25 | 1.50 | 1.25 | 1.50 | 0.0% | 0.0% |
| F17 | LEADER_ALL | E2 | 1470 | 1.25 | 1.32 | 1.50 | 1.25 | 1.50 | 0.0% | 0.0% |
| F11 | CLUSTER_BUY | E2 | 217 | 1.25 | 1.39 | 1.50 | 1.25 | 1.50 | 0.0% | 0.0% |
| F12 | INST_BUY | E2 | 63 | 1.25 | 1.25 | 1.50 | 1.25 | 1.50 | 0.0% | 0.0% |
| F04 | NEXT_OPEN | E2 | 768 | 1.25 | 1.25 | 1.25 | 1.25 | 2.27 | 0.0% | 1.0% |
| F04 | LIMIT_TT | E3 | 768 | 1.25 | 1.25 | 1.25 | 1.25 | 1.77 | 0.0% | 0.1% |

F04 has no upper bound in its text, so its share above 1.5 ADR is a result of its formula, not a cap.

## 3. Invalid setups and true fill rates (E3 and E2)

| Cell | Signals | Invalid (stop >= entry) | Valid | Filled | Fill rate on valid setups |
|---|---|---|---|---|---|
| `F04_PULLBACK_E2_X5` | 768 | 0 | 768 | 768 | 100.0% |
| `F04_PULLBACK_E2_X4` | 768 | 0 | 768 | 768 | 100.0% |
| `F04_PULLBACK_E2_HOLD10` | 768 | 0 | 768 | 768 | 100.0% |
| `F04_PULLBACK_E2_HOLD15` | 768 | 0 | 768 | 768 | 100.0% |
| `F04_PULLBACK_E2_HOLD20` | 768 | 0 | 768 | 768 | 100.0% |
| `F04_PULLBACK_E2_X6` | 768 | 0 | 768 | 768 | 100.0% |
| `F04_PULLBACK_E3_X5` | 768 | 0 | 768 | 250 | 32.6% |
| `F04_PULLBACK_E3_X4` | 768 | 0 | 768 | 250 | 32.6% |
| `F04_PULLBACK_E3_HOLD10` | 768 | 0 | 768 | 250 | 32.6% |
| `F04_PULLBACK_E3_HOLD15` | 768 | 0 | 768 | 250 | 32.6% |
| `F04_PULLBACK_E3_HOLD20` | 768 | 0 | 768 | 250 | 32.6% |
| `F04_PULLBACK_E3_X6` | 768 | 0 | 768 | 250 | 32.6% |

## 4. v1 vs v2 verdicts

Same cell ID is not the same test in every case: stops changed in all four families, and F17 leader and laggard definitions changed. Compare the labels as a record of what changed, not as a like-for-like replication.

| Cell | v1 verdict (as published) | v2 verdict | v1 net R | v2 net R | v1 lift [CI] | v2 lift [CI] | Status |
|---|---|---|---|---|---|---|---|
| `F17_LAGGARD_N10_E2_X5` | `PROMISING` | `PROMISING` | -0.235 | -0.150 | +0.099 [+0.028, +0.174] | +0.076 [-0.003, +0.160] | label unchanged |
| `F17_LAGGARD_N10_E2_X4` | `PROMISING` | `NO EDGE SEEN` | -0.242 | -0.104 | +0.061 [-0.019, +0.142] | +0.062 [+0.011, +0.118] | label changed |
| `F17_LAGGARD_N10_E2_HOLD10` | `LIFT ONLY` | `NO EDGE SEEN` | -0.167 | -0.141 | +0.180 [+0.039, +0.340] | +0.142 [+0.034, +0.258] | label changed |
| `F17_LAGGARD_N10_E2_HOLD15` | not declared in v1 | `NO EDGE SEEN` | N/A | -0.1219 | N/A | [+0.008, +0.289] | new cell |
| `F17_LAGGARD_N10_E2_HOLD20` | not declared in v1 | `PROMISING` | N/A | -0.1334 | N/A | [-0.011, +0.314] | new cell |
| `F17_LAGGARD_N10_E2_X6` | not declared in v1 | `NO EDGE SEEN` | N/A | -0.1423 | N/A | [+0.011, +0.193] | new cell |
| `F17_LAGGARD_N10_E1_X5` | `PROMISING` | `PROMISING` | -0.153 | -0.199 | +0.091 [+0.001, +0.182] | +0.055 [-0.069, +0.182] | label unchanged |
| `F17_LEADER_N10_E2_X5` | `LIFT ONLY` | `NO EDGE SEEN` | -0.035 | -0.202 | +0.169 [+0.103, +0.235] | +0.017 [-0.175, +0.176] | label changed |
| `F17_LEADER_N10_E2_HOLD10` | `LIFT ONLY` | `NO EDGE SEEN` | +0.036 | -0.217 | +0.230 [+0.117, +0.346] | +0.030 [-0.204, +0.248] | label changed |
| `F17_LEADER_N10_E2_HOLD15` | not declared in v1 | `PROMISING` | N/A | -0.1798 | N/A | [-0.202, +0.368] | new cell |
| `F17_LEADER_N10_E2_HOLD20` | not declared in v1 | `PROMISING` | N/A | -0.1591 | N/A | [-0.190, +0.459] | new cell |
| `F17_LEADER_N10_E2_X6` | not declared in v1 | `PROMISING` | N/A | -0.1709 | N/A | [-0.169, +0.271] | new cell |
| `F17_LAGGARD_ALL_E2_X5` | `PROMISING` | `PROMISING` | -0.250 | -0.173 | +0.076 [+0.006, +0.149] | +0.054 [-0.011, +0.120] | label unchanged |
| `F17_LEADER_ALL_E2_X5` | `LIFT ONLY` | `PROMISING` | -0.050 | -0.162 | +0.161 [+0.095, +0.220] | +0.030 [-0.081, +0.137] | label changed |
| `F11_INSIDER_E2_HOLD10` | `NO EDGE SEEN` | `NO EDGE SEEN` | +0.004 | -0.073 | +0.230 [-0.059, +0.544] | +0.015 [-0.553, +0.389] | label unchanged |
| `F11_INSIDER_E2_HOLD15` | not declared in v1 | `NO EDGE SEEN` | N/A | -0.0572 | N/A | [-0.558, +0.496] | new cell |
| `F11_INSIDER_E2_HOLD20` | not declared in v1 | `NO EDGE SEEN` | N/A | -0.0774 | N/A | [-0.640, +0.488] | new cell |
| `F11_INSIDER_E2_X5` | `PROMISING` | `PROMISING` | -0.103 | -0.003 | +0.133 [-0.011, +0.266] | +0.069 [-0.164, +0.291] | label unchanged |
| `F11_INSIDER_E2_X4` | `PROMISING` | `PROMISING` | -0.061 | -0.030 | +0.158 [-0.012, +0.343] | +0.088 [-0.059, +0.245] | label unchanged |
| `F11_INSIDER_E2_X6` | not declared in v1 | `PROMISING` | N/A | 0.0529 | N/A | [-0.118, +0.373] | new cell |
| `F12_DEALS_E2_HOLD5` | `NO EDGE SEEN` | `PROMISING` | -0.053 | +0.060 | +0.177 [-0.140, +0.525] | +0.182 [-0.282, +0.710] | label changed |
| `F12_DEALS_E2_HOLD10` | `NO EDGE SEEN` | `PROMISING` | -0.258 | +0.043 | +0.019 [-0.335, +0.405] | +0.176 [-0.344, +0.727] | label changed |
| `F12_DEALS_E2_HOLD15` | not declared in v1 | `NO EDGE SEEN` | N/A | -0.2735 | N/A | [-1.033, +0.794] | new cell |
| `F12_DEALS_E2_HOLD20` | not declared in v1 | `NO EDGE SEEN` | N/A | -0.3497 | N/A | [-1.012, +0.657] | new cell |
| `F12_DEALS_E2_X5` | `PROMISING` | `PROMISING` | -0.011 | +0.113 | +0.230 [-0.023, +0.491] | +0.233 [-0.226, +0.724] | label unchanged |
| `F12_DEALS_E2_X4` | `NO EDGE SEEN` | `NO EDGE SEEN` | -0.270 | -0.075 | -0.032 [-0.202, +0.145] | +0.042 [-0.207, +0.275] | label unchanged |
| `F12_DEALS_E2_X6` | not declared in v1 | `PROMISING` | N/A | 0.0478 | N/A | [-0.240, +0.717] | new cell |
| `F04_PULLBACK_E2_X5` | `NO EDGE SEEN` | `PROMISING` | -0.406 | -0.043 | +0.100 [-0.029, +0.222] | +0.126 [-0.025, +0.269] | label changed |
| `F04_PULLBACK_E2_X4` | `NO EDGE SEEN` | `PROMISING` | -0.349 | -0.098 | +0.048 [-0.073, +0.162] | +0.028 [-0.060, +0.110] | label changed |
| `F04_PULLBACK_E2_HOLD10` | `NO EDGE SEEN` | `NO EDGE SEEN` | -0.404 | -0.035 | +0.159 [-0.055, +0.363] | +0.153 [-0.062, +0.355] | label unchanged |
| `F04_PULLBACK_E2_HOLD15` | not declared in v1 | `NO EDGE SEEN` | N/A | 0.0073 | N/A | [+0.015, +0.498] | new cell |
| `F04_PULLBACK_E2_HOLD20` | not declared in v1 | `PROMISING` | N/A | -0.0322 | N/A | [-0.056, +0.459] | new cell |
| `F04_PULLBACK_E2_X6` | not declared in v1 | `PROMISING` | N/A | -0.0283 | N/A | [-0.008, +0.305] | new cell |
| `F04_PULLBACK_E3_X5` | `NO EDGE SEEN` | `PROMISING` | -1.269 | +0.083 | +0.067 [-0.200, +0.324] | +0.156 [-0.079, +0.397] | label changed |
| `F04_PULLBACK_E3_X4` | `NO EDGE SEEN` | `NO EDGE SEEN` | -1.389 | -0.011 | +0.189 [-0.147, +0.594] | +0.066 [-0.102, +0.225] | label unchanged |
| `F04_PULLBACK_E3_HOLD10` | `NO EDGE SEEN` | `PROMISING` | -1.235 | +0.110 | +0.247 [-0.540, +1.356] | +0.234 [-0.054, +0.577] | label changed |
| `F04_PULLBACK_E3_HOLD15` | not declared in v1 | `PROMISING` | N/A | 0.1773 | N/A | [-0.053, +0.801] | new cell |
| `F04_PULLBACK_E3_HOLD20` | not declared in v1 | `PROMISING` | N/A | 0.1248 | N/A | [-0.232, +0.819] | new cell |
| `F04_PULLBACK_E3_X6` | not declared in v1 | `PROMISING` | N/A | 0.1152 | N/A | [-0.053, +0.479] | new cell |

v1 counts (as published, with the unregistered slack): PROFITABLE AFTER COSTS 0, LIFT ONLY 4, PROMISING 7, NO EDGE SEEN 10, UNDERPOWERED 0.

## 5. Sub-splits (no verdict labels)

### F18 in-family smooth momentum ranker (Q1 = top 25% of the family's filled trades)

| Family target | N total | Unranked mean net R | Q1 mean (n) | Q1 lift vs unranked [95% CI] | Q4 mean (n) | Q1 - Q4 |
|---|---|---|---|---|---|---|
| `F17_LAGGARD_N10` | 1735 | -0.150 | -0.145 (n=433) | +0.005 [-0.156, +0.171] | -0.116 (n=434) | -0.029 |
| `F17_LEADER_N10` | 553 | -0.202 | -0.220 (n=138) | -0.018 [-0.324, +0.334] | -0.243 (n=139) | +0.023 |
| `F11_INSIDER` | 217 | -0.003 | -0.161 (n=54) | -0.157 [-0.750, +0.423] | +0.072 (n=55) | -0.233 |
| `F12_DEALS` | 63 | +0.113 | +0.347 (n=15) | +0.234 [-0.766, +1.236] | +0.367 (n=16) | -0.020 |
| `F04_PULLBACK_E2` | 768 | -0.043 | -0.087 (n=192) | -0.044 [-0.407, +0.286] | -0.223 (n=193) | +0.136 |
| `F04_PULLBACK_E3` | 250 | +0.083 | +0.222 (n=62) | +0.139 [-0.384, +0.686] | -0.169 (n=63) | +0.392 |

### Paired leader minus laggard (same theme-session, same entry, exit and stop rule)

| Exit | Pairs (dates) | Mean diff net R [95% CI] | p | Mean diff net ADR [95% CI] |
|---|---|---|---|---|
| X5 | 365 (179) | +0.038 [-0.237, +0.300] | 0.7706 | +0.070 [-0.293, +0.430] |
| HOLD10 | 365 (179) | +0.084 [-0.255, +0.414] | 0.5867 | +0.130 [-0.343, +0.562] |

## 6. Method (v2)

- Protocol hash and script hash are checked before the run; each run start and end is appended to `runs.log`.
- Stops: F04 `min(S0, entry - 1.25 ADR)`; F11, F12, F17 `entry - clamp(entry - S0, 1.25, 1.5 ADR)`. Same function for the LAGGARD and LEADER arms.
- Invalid setups (stop >= entry) are counted apart and excluded from fill-rate denominators.
- Controls: same session and liquidity tier, excluding every signal of any family on that session; the event's ADR stop distance is reused.
- Two-way cluster bootstrap over signal dates and stocks, 2000 resamples, seed 20261102. BH-FDR q <= 0.10 over the 39 verdict cells.
- Verdict rule as in `prereg_v2.json`, first match wins: UNDERPOWERED (n < 30), PROFITABLE AFTER COSTS, LIFT ONLY, PROMISING, NO EDGE SEEN.
- The full list of v1 to v2 changes is `prereg_v2.json` field `changelog`.

## 7. Not done (audit items still open)

- Payoff-model ranker (audit 1.13). The F18 ranker remains the smooth-momentum sub-split.
- Swing-low trail (audit 1.11). Only the EMA21 trail X6 was added.
- Section M 1.8 ADR upper bound. The prereg text caps F11, F12, F17 at 1.5 ADR and gives F04 no upper bound.
- Lower-circuit fill exclusion stated in the v1 fills text. Not implemented: the E3 check does not exclude lower-circuit days, and I did not verify whether the data carries circuit bands.

## Risks

- v2 is post-hoc. v1 outcomes were read before v2 was registered, so every v2 verdict carries that selection.
- Changing the stop rule changes the trade set. v1 and v2 cells with the same ID are different tests.
- The 1.5 ADR cap on F11, F12, F17 and the unbounded F04 stop are taken from the prereg text. If the owner intends 1.8 ADR as the upper bound, these cells need a v3.
- Multiple comparisons: 39 verdict cells with BH-FDR, plus sub-splits that carry no verdict.
- Sample sizes: F12 has 63 filled trades; F17 N10 has 1,735 laggard and 553 leader trades; F11 has 217. F12 and F11 CIs are very wide.
- PROMISING does not require positive net R (14 of 24 PROMISING cells have negative net R). Changing that needs a v3 with a registered rule.


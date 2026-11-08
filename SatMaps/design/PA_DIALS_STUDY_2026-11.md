# PA-DIALS study: Phase B (discovery funnel) and Phase C (locked final year)

## Phase C: the locked final year (2025-11-01 to 2026-10-27), answer first

- **Candidates held:** 1 of 41 on universe A and 1 of 41 on universe B (0 on both). Held = made money after costs with Sharpe >= 0.5 in the final window.
- **What chance predicts:** of the 3841 (A) and 4031 (B) versions with at least 30 trades in the final window, 7.5% held on A and 6.4% on B, so 3.1 (A) and 2.6 (B) of 41 candidates would hold by luck alone; P(at least 1 on A) = 0.959, P(at least 1 on B) = 0.933. Candidate-sized persistence check: 11.9% of the 770 discovery stage-3 passers held on A.
- **Expected false survivors:** about 8.9 of the 41 discovery candidates are expected to be false (stage-3 passers 770 x 5% twin pass x 23.2% that also clear universe B and both eras among stage-3 versions that FAIL the twin test); of those, about 0.7 would hold on A by luck - Assumption: the twin p-values are independent across versions; tell me if wrong.
- **Verdict:** the held count is WITHIN what chance predicts (P >= 0.05); universe B is also within chance. Setups held as a whole on A: none; on B: none.
- **Quality of the candidates:** only 22 of the 41 had 30 or more universe-A trades in the final window; those 22 averaged -0.257 R per trade after costs and 2 of them were positive. The one candidate held on A had 3 trades, so it is not evidence of anything (Likely: noise).

### The 41 candidates in the final window

| version | setup | chart | A trades | A mean R | A Sharpe | held A | B trades | B Sharpe | held B | twin p | excess R/trade vs twins |
|---|---|---|---:|---:|---:|---|---:|---:|---|---:|---:|
| v946de8d22d7b | fair_value_gap | D/same | 3 | 0.756 | 1.40 | yes | 6 | -1.03 | no | 0.0145 | 0.926 |
| v0a0cb4b588d3 | sweep_reclaim | D/same | 6 | 0.281 | 0.38 | no | 14 | -1.09 | no | 0.1879 | 0.563 |
| va7fed1673549 | sweep_reclaim | D/same | 3 | 0.302 | 0.28 | no | 6 | 1.34 | yes | 0.2184 | 0.506 |
| vdee3a1f7251d | fair_value_gap | W/same | 457 | 0.026 | 0.26 | no | 513 | -0.76 | no | 0.6752 | -0.023 |
| v91a1e7d83fb9 | trend_line | D/same | 2 | 0.165 | 0.19 | no | 4 | -1.61 | no | 0.0480 | 0.941 |
| v5cba299332e3 | demand_zone | D/same | 27 | -0.001 | 0.15 | no | 34 | -0.50 | no | 0.4123 | 0.048 |
| v1bc70891e6ac | sweep_reclaim | D/same | 5 | 0.071 | 0.10 | no | 8 | -2.48 | no | 0.1119 | 0.496 |
| vfe614e6b27b2 | fair_value_gap | W/same | 423 | 0.007 | 0.07 | no | 474 | -0.59 | no | 0.5677 | -0.006 |
| v21a51e7e2d6a | demand_zone | D/same | 16 | -0.002 | -0.01 | no | 19 | -1.51 | no | 0.2759 | 0.136 |
| ve02ac68d4cfa | fair_value_gap | W/same | 7 | -0.199 | -0.22 | no | 6 | -1.02 | no | 0.2569 | 0.228 |
| vebbf1383aa0e | breakout | W/lower | 23 | -0.045 | -0.29 | no | 22 | 0.03 | no | 0.5832 | -0.028 |
| v26ac4b88063f | fair_value_gap | W/same | 28 | -0.058 | -0.32 | no | 35 | -0.98 | no | 0.4438 | 0.015 |
| ve90e878c5afc | demand_zone | D/same | 92 | -0.051 | -0.62 | no | 118 | -2.58 | no | 0.6637 | -0.029 |
| v9c9514ae32bd | demand_zone | D/same | 41 | -0.167 | -0.68 | no | 63 | -3.49 | no | 0.4898 | 0.009 |
| v5dd8dee66462 | sweep_reclaim | D/same | 46 | -0.088 | -0.69 | no | 46 | 0.11 | no | 0.5282 | -0.012 |
| vb8ee7f4fad62 | demand_zone | D/same | 175 | -0.127 | -0.95 | no | 188 | -2.19 | no | 0.4858 | 0.007 |
| vdcefe2168211 | demand_zone | D/same | 258 | -0.078 | -1.02 | no | 274 | -2.03 | no | 0.1684 | 0.053 |
| v67faebc3f58e | fair_value_gap | W/lower | 122 | -0.051 | -1.02 | no | 124 | -0.55 | no | 0.6037 | -0.010 |
| vbabbccb0c107 | demand_zone | W/lower | 11 | -0.067 | -1.10 | no | 16 | -1.10 | no | 0.3523 | 0.029 |
| v90c50897a239 | trend_line | W/same | 23 | -0.316 | -1.19 | no | 22 | 0.21 | no | 0.5782 | -0.057 |
| v6cff9ee9ae02 | fair_value_gap | D/same | 17 | -0.396 | -1.22 | no | 24 | -2.18 | no | 0.2319 | 0.219 |
| ve3ae55643cf4 | demand_zone | D/same | 31 | -0.273 | -1.26 | no | 41 | 0.28 | no | 0.8516 | -0.166 |
| v1b5004ad95b8 | sweep_reclaim | D/same | 98 | -0.285 | -1.29 | no | 95 | -2.24 | no | 0.8261 | -0.081 |
| v3de0d3cd0b55 | sweep_reclaim | W/same | 77 | -0.286 | -1.33 | no | 100 | -1.54 | no | 0.8186 | -0.105 |
| vbf04fd7c07f2 | fair_value_gap | D/same | 71 | -0.215 | -1.43 | no | 80 | -0.33 | no | 0.7981 | -0.108 |
| vdc1247426d71 | demand_zone | W/lower | 19 | -0.397 | -1.50 | no | 13 | -0.29 | no | 0.7751 | -0.129 |
| vf21557f6e42e | sweep_reclaim | D/same | 90 | -0.370 | -1.58 | no | 96 | -2.05 | no | 0.9835 | -0.215 |
| v6b8c8880ddb3 | fair_value_gap | W/lower | 60 | -0.290 | -1.60 | no | 59 | -2.20 | no | 0.5327 | -0.003 |
| v25a605f8fb2a | fair_value_gap | W/lower | 246 | -0.147 | -1.64 | no | 299 | -1.95 | no | 0.8266 | -0.058 |
| vdc38dff29533 | trend_pullback | W/same | 3 | -1.409 | -1.67 | no | 7 | -0.49 | no | 0.9820 | -1.257 |
| vb3456323e391 | sweep_reclaim | D/same | 105 | -0.400 | -1.69 | no | 150 | -2.04 | no | 0.9645 | -0.218 |
| v968cee944410 | fair_value_gap | W/same | 46 | -0.434 | -1.74 | no | 60 | -1.20 | no | 0.9840 | -0.277 |
| v1fea202fa4c9 | fair_value_gap | D/same | 3 | -0.790 | -1.75 | no | 8 | -0.86 | no | 0.8816 | -0.761 |
| vac8c3504408a | trend_line | W/same | 414 | -0.267 | -1.95 | no | 418 | -2.55 | no | 0.4423 | 0.011 |
| v4e8caa6ab1fb | fair_value_gap | D/same | 9 | -0.822 | -1.97 | no | 9 | -1.49 | no | 0.9775 | -0.584 |
| v3791ea9a9f53 | fair_value_gap | W/same | 55 | -0.224 | -1.98 | no | 61 | -2.09 | no | 0.7256 | -0.039 |
| vf94af5bea7b0 | level_bounce | W/same | 124 | -0.542 | -2.11 | no | 111 | -2.02 | no | 0.8466 | -0.137 |
| vc9db6d30aa71 | demand_zone | D/same | 27 | -0.416 | -2.14 | no | 35 | -2.80 | no | 0.8526 | -0.135 |
| v35379c25a0c1 | sweep_reclaim | W/same | 37 | -0.899 | -2.44 | no | 44 | -2.03 | no | 0.9970 | -0.309 |
| v83d14787a789 | sweep_reclaim | D/same | 103 | -0.502 | -2.48 | no | 123 | -2.23 | no | 0.5112 | 0.005 |
| v6ef5b1b30260 | sweep_reclaim | D/same | 13 | -1.222 | -2.58 | no | 19 | -3.14 | no | 0.9325 | -0.391 |

### Best usual-settings version of each setup (picked by its discovery result)

| version | setup | chart | A trades | A mean R | A Sharpe | held A | B trades | B Sharpe | held B | twin p | excess R/trade vs twins |
|---|---|---|---:|---:|---:|---|---:|---:|---|---:|---:|
| vb844364436cc | bos_continuation | W/same | 63 | 0.135 | 1.03 | yes | 70 | -1.85 | no | 0.1984 | 0.090 |
| v049d20be291a | breakout | W/same | 214 | -0.000 | -0.00 | no | 182 | 0.55 | yes | 0.4868 | 0.001 |
| v92d2b898933e | choch_reversal | W/same | 71 | 0.134 | 0.80 | yes | 90 | -0.35 | no | 0.2124 | 0.085 |
| v171f46777708 | demand_zone | W/same | 397 | 0.093 | 0.79 | yes | 432 | 0.78 | yes | 0.6147 | -0.018 |
| vdee3a1f7251d | fair_value_gap | W/same | 457 | 0.026 | 0.26 | no | 513 | -0.76 | no | 0.6752 | -0.023 |
| v75d64514586b | flip_zone | W/same | 57 | -0.069 | -0.53 | no | 57 | 0.52 | yes | 0.9030 | -0.158 |
| v2d5be5a54c06 | level_bounce | W/same | 16 | -1.000 | -2.61 | no | 16 | -0.45 | no | 0.9960 | -0.615 |
| vac570a7778fd | sweep_reclaim | W/same | 561 | 0.126 | 0.68 | yes | 671 | 0.35 | no | 0.5717 | -0.009 |
| ve6d6f994c8d9 | trend_line | W/same | 356 | -0.072 | -0.58 | no | 364 | -1.54 | no | 0.3708 | 0.020 |
| vc51183c88aee | trend_pullback | W/same | 163 | 0.164 | 1.09 | yes | 179 | -0.09 | no | 0.0100 | 0.189 |

### Named versions (incl. BO100_CONFIRM and its ADR twin)

| version | setup | chart | A trades | A mean R | A Sharpe | held A | B trades | B Sharpe | held B | twin p | excess R/trade vs twins |
|---|---|---|---:|---:|---:|---|---:|---:|---|---:|---:|
| named_bo100_confirm | breakout | D/same | 37 | -0.161 | -0.76 | no | 31 | -1.82 | no | 0.5012 | -0.004 |
| named_bo100_confirm_adr_stop | breakout | D/same | 37 | -0.119 | -0.40 | no | 31 | -1.73 | no | 0.4358 | 0.035 |
| named_daily_version | level_bounce | D/same | 156 | -0.618 | -2.12 | no | 152 | -0.57 | no | 0.9950 | -0.366 |
| named_fvg_midpoint | fair_value_gap | D/same | 3446 | -0.379 | -6.22 | no | 3692 | -5.60 | no | 1.0000 | -0.164 |
| named_mets_flip_confluence | flip_zone | D/same | 247 | -0.320 | -2.92 | no | 291 | -3.29 | no | 0.3953 | 0.019 |
| named_mets_weekly_layer | flip_zone | W/lower | 24 | 0.307 | 1.35 | yes | 34 | 0.04 | no | 0.0745 | 0.311 |
| named_minervini_pivot_breakout | breakout | D/same | 67 | -0.045 | -0.29 | no | 87 | -1.27 | no | 0.3333 | 0.037 |
| named_qullamagi_flag_breakout | breakout | D/same | 40 | -0.421 | -1.81 | no | 51 | -2.49 | no | 0.8931 | -0.187 |
| named_smc_sweep_system | sweep_reclaim | D/same | 2260 | -0.486 | -6.46 | no | 2257 | -5.27 | no | 0.9975 | -0.070 |
| named_smc_zone_system | demand_zone | D/same | 2053 | -0.321 | -4.50 | no | 2212 | -4.61 | no | 1.0000 | -0.143 |

### Each setup as a whole (equal-weight average of all its kept versions) and vs matched random

| setup | versions | A total R | A Sharpe | held A | B total R | B Sharpe | held B | share of its versions held on A |
|---|---:|---:|---:|---|---:|---:|---|---:|
| bos_continuation | 345 | -24.819 | -5.80 | no | -27.784 | -5.30 | no | 10.4% |
| breakout | 202 | -108.219 | -7.23 | no | -114.449 | -7.05 | no | 12.9% |
| choch_reversal | 234 | -19.278 | -2.68 | no | -27.225 | -3.58 | no | 21.8% |
| demand_zone | 1473 | -33.722 | -5.04 | no | -38.755 | -4.96 | no | 9.4% |
| fair_value_gap | 1801 | -42.319 | -5.80 | no | -46.810 | -5.64 | no | 8.6% |
| flip_zone | 645 | -17.194 | -5.73 | no | -17.788 | -5.41 | no | 9.6% |
| level_bounce | 697 | -35.648 | -5.73 | no | -37.874 | -5.61 | no | 5.3% |
| sweep_reclaim | 1121 | -61.466 | -5.47 | no | -62.679 | -5.09 | no | 8.7% |
| trend_line | 953 | -79.949 | -7.57 | no | -81.551 | -6.71 | no | 4.9% |
| trend_pullback | 896 | -12.679 | -4.42 | no | -14.943 | -4.67 | no | 10.8% |

Matched random over the same window (pooled trades of the setup's common-bucket versions, universe A, 300 twin sets, per chart):

| setup / chart | versions | pooled trades | real total R | twin mean | p | excess R per trade |
|---|---:|---:|---:|---:|---:|---:|
| bos_continuation|D | 64 | 40640 | -5747.833 | -4048.013 | 1.0000 | -0.088 |
| bos_continuation|W | 64 | 7338 | -444.731 | -88.293 | 1.0000 | -0.104 |
| breakout|D | 64 | 146183 | -20908.255 | -17024.389 | 1.0000 | -0.055 |
| breakout|W | 64 | 21525 | -547.748 | -517.525 | 0.6213 | -0.003 |
| choch_reversal|D | 48 | 39655 | -3269.050 | -2636.301 | 1.0000 | -0.033 |
| choch_reversal|W | 48 | 7157 | 281.640 | -74.147 | 0.0033 | 0.107 |
| demand_zone|D | 64 | 230717 | -31326.195 | -22471.429 | 1.0000 | -0.080 |
| demand_zone|W | 64 | 46733 | -445.467 | 950.477 | 1.0000 | -0.063 |
| fair_value_gap|D | 64 | 331883 | -48803.557 | -34264.838 | 1.0000 | -0.091 |
| fair_value_gap|W | 64 | 59251 | -2878.184 | -1365.114 | 1.0000 | -0.054 |
| flip_zone|D | 64 | 32856 | -4929.781 | -3650.088 | 1.0000 | -0.083 |
| flip_zone|W | 64 | 5172 | -78.831 | 61.830 | 1.0000 | -0.055 |
| level_bounce|D | 64 | 58304 | -12951.530 | -10426.056 | 1.0000 | -0.089 |
| level_bounce|W | 64 | 9806 | -874.113 | -589.059 | 1.0000 | -0.063 |
| sweep_reclaim|D | 64 | 233198 | -48379.567 | -37884.925 | 1.0000 | -0.090 |
| sweep_reclaim|W | 64 | 38388 | 457.404 | 991.900 | 1.0000 | -0.030 |
| trend_line|D | 64 | 272787 | -59376.938 | -48424.520 | 1.0000 | -0.083 |
| trend_line|W | 64 | 40183 | -3910.665 | -3063.603 | 1.0000 | -0.043 |
| trend_pullback|D | 32 | 55776 | -5414.118 | -4095.417 | 1.0000 | -0.050 |
| trend_pullback|W | 32 | 8557 | 418.321 | -40.044 | 0.0033 | 0.112 |

Notes: (1) the final-window universe has fewer stocks than discovery (1253 vs 1420, from the same liquidity and 250-bar rules, ETFs excluded) and ~half are in universe A by the same hash split; (2) signals whose fill and holding window would run past 2026-10-27 are not scored; (3) the results feed has a Dec-2025 to Jun-2026 gap, which the results filters treat as unknown, never as clean; (4) the pooled matched-random test pools many versions that share the same signals, so its p-values overstate independence (Likely: a small p there needs a stricter bar than 0.05; 20 setup/chart cells were tested); (5) the 'held' count is a count of versions, not of independent strategies: many versions of one setup move together; (6) no threshold, version or list was changed after the seal opened; the best usual-settings version per setup was picked from discovery Sharpe on universe A before the unlock (eval_plan.json, hashed).

### Risks

- One year only, one market regime: a version that failed here may work in other years, and one that held here may not. Unverified: how the final year compares with discovery in breadth and trend.
- Low power: 19 of the 41 candidates traded fewer than 30 times in universe A, so their held / not-held status is mostly noise either way.
- The result is a count of versions, not of independent strategies; the true number of independent trials is smaller than 8,367 (the false-survivor estimate treats twin p-values as independent).
- Setup-as-a-whole results average ALL kept versions, including bad dial settings; they say how the setup does across its dial space, not how its best settings do.
- Two weekly cells (choch_reversal W, trend_pullback W) beat their matched random twins (p = 0.0033, +0.11 R per trade) while losing as a whole on the daily P&L Sharpe test; with 20 cells tested and overlapping versions this is a lead to re-test, not a result.


## Funnel

| set | versions | 1 trades>=30 | 2 profitable | 3 Sharpe>=0.5 | 4 beats twins | 5 holds on B | candidate (both eras) |
|---|---:|---:|---:|---:|---:|---:|---:|
| all | 8367 | 7177 | 1704 | 770 | 326 | 93 | 41 |
| spread | 5925 | 5077 | 1300 | 621 | 279 | 71 | 34 |
| common | 1184 | 994 | 151 | 47 | 13 | 9 | 2 |
| as_traded | 1248 | 1096 | 253 | 102 | 34 | 13 | 5 |
| named | 10 | 10 | 0 | 0 | 0 | 0 | 0 |

Stages: 1 >= 30 trades; 2 net profitable after costs; 3 Sharpe >= 0.5 (daily P&L, universe A); 4 beats matched random twins (< 5% of sets make as much); 5 Sharpe >= 0.3 on universe B. Candidate = 1-4 plus profitable in both eras and 5.

## By setup

| set | versions | 1 trades>=30 | 2 profitable | 3 Sharpe>=0.5 | 4 beats twins | 5 holds on B | candidate (both eras) |
|---|---:|---:|---:|---:|---:|---:|---:|
| bos_continuation | 345 | 261 | 75 | 34 | 7 | 3 | 0 |
| breakout | 202 | 146 | 31 | 7 | 6 | 5 | 1 |
| choch_reversal | 234 | 183 | 55 | 19 | 7 | 1 | 0 |
| demand_zone | 1473 | 1295 | 386 | 186 | 112 | 30 | 10 |
| fair_value_gap | 1801 | 1593 | 434 | 232 | 90 | 28 | 14 |
| flip_zone | 645 | 507 | 121 | 44 | 22 | 2 | 0 |
| level_bounce | 697 | 591 | 107 | 43 | 13 | 2 | 1 |
| sweep_reclaim | 1121 | 965 | 231 | 102 | 37 | 13 | 11 |
| trend_line | 953 | 796 | 141 | 62 | 21 | 5 | 3 |
| trend_pullback | 896 | 840 | 123 | 41 | 11 | 4 | 1 |

## Setups judged as a whole (equal-weight average of the universe-A daily P&L of ALL the setup's kept versions)

| setup | versions | total R | era 1 R | era 2 R | Sharpe | works |
|---|---:|---:|---:|---:|---:|---|
| bos_continuation | 345 | -51.811 | -25.841 | -25.970 | -3.929 | no |
| breakout | 202 | -178.539 | -81.425 | -97.114 | -4.904 | no |
| choch_reversal | 234 | -44.416 | -10.152 | -34.264 | -3.815 | no |
| demand_zone | 1473 | -36.283 | -3.873 | -32.410 | -1.945 | no |
| fair_value_gap | 1801 | -70.633 | -21.100 | -49.533 | -3.351 | no |
| flip_zone | 645 | -35.011 | -14.409 | -20.602 | -3.991 | no |
| level_bounce | 697 | -44.622 | -18.874 | -25.748 | -3.127 | no |
| sweep_reclaim | 1121 | -58.830 | -18.051 | -40.779 | -2.528 | no |
| trend_line | 953 | -115.673 | -50.298 | -65.375 | -4.068 | no |
| trend_pullback | 896 | -26.979 | -7.706 | -19.273 | -2.513 | no |

Same judgement restricted to the common-settings bucket:

| setup | versions | total R | era 1 R | era 2 R | Sharpe | works |
|---|---:|---:|---:|---:|---:|---|
| bos_continuation | 128 | -96.496 | -50.803 | -45.694 | -4.308 | no |
| breakout | 128 | -272.086 | -124.461 | -147.625 | -5.033 | no |
| choch_reversal | 96 | -75.191 | -18.808 | -56.383 | -4.120 | no |
| demand_zone | 128 | -294.851 | -53.348 | -241.504 | -2.248 | no |
| fair_value_gap | 128 | -642.556 | -212.863 | -429.693 | -3.898 | no |
| flip_zone | 128 | -60.317 | -18.640 | -41.677 | -3.923 | no |
| level_bounce | 128 | -117.324 | -45.131 | -72.193 | -3.498 | no |
| sweep_reclaim | 128 | -372.966 | -126.596 | -246.370 | -3.289 | no |
| trend_line | 128 | -713.226 | -317.313 | -395.913 | -4.449 | no |
| trend_pullback | 64 | -126.728 | -14.726 | -112.002 | -1.786 | no |

Working setups (money in each era, Sharpe >= 0.5, positive overall): none.

## Candidates (passed stages 1-5 and both eras)

| id | setup | chart | A trades | A mean R | A Sharpe | twin p | excess R/trade vs twins | B Sharpe |
|---|---|---|---:|---:|---:|---:|---:|---:|
| vb8ee7f4fad62 | demand_zone | D/same | 319 | 0.327 | 2.63 | 0.0025 | 0.178 | 0.39 |
| v6cff9ee9ae02 | fair_value_gap | D/same | 161 | 0.569 | 2.29 | 0.0015 | 0.450 | 0.40 |
| v968cee944410 | fair_value_gap | W/same | 176 | 0.427 | 1.96 | 0.0115 | 0.180 | 0.88 |
| v946de8d22d7b | fair_value_gap | D/same | 67 | 0.438 | 1.96 | 0.0020 | 0.382 | 0.34 |
| v1fea202fa4c9 | fair_value_gap | D/same | 33 | 0.673 | 1.93 | 0.0005 | 0.557 | 1.31 |
| vebbf1383aa0e | breakout | W/lower | 52 | 0.348 | 1.84 | 0.0065 | 0.250 | 1.09 |
| v5cba299332e3 | demand_zone | D/same | 44 | 0.713 | 1.81 | 0.0005 | 0.772 | 0.62 |
| vdc38dff29533 | trend_pullback | W/same | 49 | 0.931 | 1.69 | 0.0365 | 0.397 | 0.99 |
| va7fed1673549 | sweep_reclaim | D/same | 48 | 0.624 | 1.63 | 0.0055 | 0.495 | 1.46 |
| vdcefe2168211 | demand_zone | D/same | 1369 | 0.098 | 1.63 | 0.0005 | 0.120 | 0.70 |
| v26ac4b88063f | fair_value_gap | W/same | 57 | 0.400 | 1.59 | 0.0320 | 0.235 | 1.33 |
| v4e8caa6ab1fb | fair_value_gap | D/same | 51 | 0.360 | 1.57 | 0.0010 | 0.419 | 0.44 |
| ve3ae55643cf4 | demand_zone | D/same | 161 | 0.207 | 1.55 | 0.0255 | 0.148 | 0.58 |
| v67faebc3f58e | fair_value_gap | W/lower | 278 | 0.079 | 1.55 | 0.0280 | 0.053 | 0.37 |
| vf94af5bea7b0 | level_bounce | W/same | 71 | 0.755 | 1.54 | 0.0290 | 0.373 | 0.57 |
| v6b8c8880ddb3 | fair_value_gap | W/lower | 90 | 0.216 | 1.44 | 0.0270 | 0.177 | 0.58 |
| ve02ac68d4cfa | fair_value_gap | W/same | 77 | 0.935 | 1.42 | 0.0025 | 0.565 | 0.87 |
| v90c50897a239 | trend_line | W/same | 51 | 0.608 | 1.42 | 0.0300 | 0.385 | 1.51 |
| vbf04fd7c07f2 | fair_value_gap | D/same | 303 | 0.195 | 1.34 | 0.0045 | 0.173 | 1.06 |
| v9c9514ae32bd | demand_zone | D/same | 220 | 0.278 | 1.31 | 0.0150 | 0.216 | 1.02 |
| v3de0d3cd0b55 | sweep_reclaim | W/same | 151 | 0.312 | 1.27 | 0.0360 | 0.183 | 0.75 |
| vdee3a1f7251d | fair_value_gap | W/same | 942 | 0.197 | 1.25 | 0.0050 | 0.085 | 1.04 |
| v5dd8dee66462 | sweep_reclaim | D/same | 106 | 0.176 | 1.24 | 0.0490 | 0.140 | 0.56 |
| vdc1247426d71 | demand_zone | W/lower | 44 | 0.389 | 1.20 | 0.0235 | 0.296 | 0.72 |
| vc9db6d30aa71 | demand_zone | D/same | 123 | 0.181 | 1.20 | 0.0145 | 0.169 | 0.72 |
| v3791ea9a9f53 | fair_value_gap | W/same | 446 | 0.121 | 1.13 | 0.0225 | 0.063 | 0.59 |
| v21a51e7e2d6a | demand_zone | D/same | 90 | 0.134 | 1.12 | 0.0085 | 0.178 | 0.98 |
| v1b5004ad95b8 | sweep_reclaim | D/same | 344 | 0.165 | 1.11 | 0.0115 | 0.153 | 1.21 |
| v35379c25a0c1 | sweep_reclaim | W/same | 228 | 0.418 | 1.04 | 0.0030 | 0.207 | 0.96 |
| v83d14787a789 | sweep_reclaim | D/same | 731 | 0.118 | 0.93 | 0.0135 | 0.101 | 1.25 |
| vac8c3504408a | trend_line | W/same | 1153 | 0.205 | 0.91 | 0.0340 | 0.084 | 0.71 |
| v25a605f8fb2a | fair_value_gap | W/lower | 537 | 0.090 | 0.85 | 0.0450 | 0.077 | 0.96 |
| ve90e878c5afc | demand_zone | D/same | 400 | 0.092 | 0.83 | 0.0265 | 0.096 | 1.03 |
| vbabbccb0c107 | demand_zone | W/lower | 35 | 0.073 | 0.79 | 0.0070 | 0.148 | 0.84 |
| v1bc70891e6ac | sweep_reclaim | D/same | 42 | 0.157 | 0.69 | 0.0315 | 0.230 | 0.81 |
| vfe614e6b27b2 | fair_value_gap | W/same | 777 | 0.086 | 0.69 | 0.0310 | 0.057 | 0.57 |
| vb3456323e391 | sweep_reclaim | D/same | 530 | 0.071 | 0.66 | 0.0115 | 0.077 | 0.47 |
| v0a0cb4b588d3 | sweep_reclaim | D/same | 49 | 0.291 | 0.62 | 0.0160 | 0.487 | 0.77 |
| v6ef5b1b30260 | sweep_reclaim | D/same | 74 | 0.216 | 0.61 | 0.0345 | 0.295 | 0.74 |
| vf21557f6e42e | sweep_reclaim | D/same | 262 | 0.046 | 0.58 | 0.0270 | 0.115 | 0.82 |
| v91a1e7d83fb9 | trend_line | D/same | 31 | 0.174 | 0.51 | 0.0245 | 0.347 | 0.82 |

## Named versions (from our research)

| name | kept | A trades | A mean R | A Sharpe | B Sharpe | twin p | excess R/trade vs twins | stage reached |
|---|---|---:|---:|---:|---:|---:|---:|---|
| named_bo100_confirm | True | 110 | -0.113 | -0.65 | -0.25 | 0.3138 | 0.051 | s1 |
| named_bo100_confirm_adr_stop | True | 104 | -0.125 | -0.63 | -0.84 | 0.3333 | 0.049 | s1 |
| named_daily_version | True | 340 | -0.180 | -1.31 | -1.04 | 0.8526 | -0.061 | s1 |
| named_fvg_midpoint | True | 7777 | -0.261 | -3.51 | -4.15 | 1.0000 | -0.057 | s1 |
| named_mets_flip_confluence | True | 920 | -0.314 | -3.74 | -3.37 | 0.4018 | 0.009 | s1 |
| named_mets_weekly_layer | True | 86 | -0.061 | -0.29 | 0.46 | 0.5092 | -0.001 | s1 |
| named_minervini_pivot_breakout | True | 165 | -0.148 | -0.69 | -0.88 | 0.6377 | -0.019 | s1 |
| named_qullamagi_flag_breakout | True | 113 | -0.403 | -1.92 | -2.46 | 0.9925 | -0.215 | s1 |
| named_smc_sweep_system | True | 3287 | -0.333 | -3.76 | -3.36 | 0.0300 | 0.035 | s1 |
| named_smc_zone_system | True | 4202 | -0.290 | -3.27 | -2.98 | 1.0000 | -0.132 | s1 |

## Win rate vs profit

Correlation between win rate and mean net R across 7177 graded versions: 0.492 (the source video reported 0.27).

## The effect of each rule with everything else equal (matched pairs, universe-A mean net R per trade)

| comparison | pairs | mean difference (second minus first) | share where the second is better |
|---|---:|---:|---:|
| hard vs close stop (mean net R, A) | 0 | n/a | n/a |
| daily vs weekly setup chart | 384 | 0.144 | 0.98 |
| confirmation none vs rejection | 0 | n/a | n/a |
| confirmation none vs engulfing | 0 | n/a | n/a |
| next open vs limit entry | 371 | -0.133 | 0.18 |
| hold vs exit on opposite CHoCH | 0 | n/a | n/a |
| min_stop_pct 0 vs 1.5 | 0 | n/a | n/a |
| min_stop_pct 0 vs 2.5 | 0 | n/a | n/a |
| results days trade vs skip | 256 | -0.018 | 0.34 |
| regime off vs not_flush | 256 | -0.015 | 0.35 |
| pocket off vs sma50 | 0 | n/a | n/a |
| trend filter off vs setup | 226 | 0.001 | 0.63 |

## Share passing each stage, by dial and filter

| confirm value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| engulfing | 328 | 246 | 43 | 13 | 5 | 2 | 1 |
| none | 4227 | 3781 | 808 | 350 | 130 | 52 | 24 |
| either | 1259 | 1074 | 262 | 122 | 56 | 9 | 3 |
| rejection | 934 | 783 | 209 | 103 | 46 | 8 | 3 |
| hammer_after_bo | 6 | 3 | 1 | 0 | 0 | 0 | 0 |
| ma_reclaim_after_failed_bo_at | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| gap_up_hold | 7 | 2 | 0 | 0 | 0 | 0 | 0 |
| ma_bounce_post_bo | 5 | 3 | 3 | 2 | 1 | 1 | 1 |
| close_back | 1482 | 1234 | 367 | 179 | 88 | 21 | 9 |
| any_after_bo | 9 | 5 | 1 | 0 | 0 | 0 | 0 |
| lower_bos | 108 | 46 | 10 | 1 | 0 | 0 | 0 |

| entry value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| limit | 3788 | 2798 | 591 | 252 | 136 | 34 | 14 |
| next_open | 4579 | 4379 | 1113 | 518 | 190 | 59 | 27 |

| stop_ref value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| wick | 1191 | 1037 | 292 | 133 | 67 | 14 | 6 |
| level | 1697 | 1379 | 301 | 119 | 43 | 15 | 6 |
| swing | 1729 | 1475 | 385 | 175 | 53 | 19 | 6 |
| wick_cap | 1174 | 890 | 175 | 78 | 33 | 7 | 4 |
| pct4.5 | 1180 | 1110 | 229 | 97 | 61 | 21 | 13 |
| atr1.0 | 1166 | 1079 | 248 | 122 | 58 | 14 | 5 |
| fvg_mid | 230 | 207 | 74 | 46 | 11 | 3 | 1 |

| stop_mode value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| close | 3555 | 3048 | 926 | 459 | 193 | 48 | 27 |
| hard | 4812 | 4129 | 778 | 311 | 133 | 45 | 14 |

| stop_buf value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.0 | 3948 | 3487 | 838 | 396 | 183 | 50 | 24 |
| 0.25 | 1590 | 1351 | 355 | 168 | 73 | 19 | 8 |
| 0.1 | 2829 | 2339 | 511 | 206 | 70 | 24 | 9 |

| target value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| next_swing | 1180 | 948 | 181 | 80 | 41 | 11 | 7 |
| R4 | 907 | 779 | 229 | 98 | 34 | 12 | 3 |
| R1.5 | 930 | 796 | 187 | 79 | 31 | 14 | 8 |
| R1 | 1189 | 1040 | 157 | 71 | 26 | 5 | 0 |
| R2 | 1217 | 1044 | 247 | 116 | 49 | 17 | 7 |
| pct12 | 877 | 772 | 206 | 93 | 42 | 7 | 2 |
| R3 | 1174 | 1015 | 281 | 118 | 53 | 16 | 7 |
| R5 | 893 | 783 | 216 | 115 | 50 | 11 | 7 |

| exit_choch value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| hold | 4764 | 4073 | 930 | 410 | 168 | 52 | 24 |
| exit | 3603 | 3104 | 774 | 360 | 158 | 41 | 17 |

| time_exit value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| np3 | 1022 | 891 | 243 | 111 | 50 | 9 | 4 |
| 15 | 997 | 872 | 205 | 92 | 33 | 8 | 5 |
| 5 | 1015 | 868 | 197 | 80 | 37 | 11 | 6 |
| none | 1044 | 884 | 230 | 106 | 42 | 10 | 4 |
| 10 | 2216 | 1881 | 354 | 160 | 65 | 27 | 6 |
| np4 | 1044 | 908 | 259 | 121 | 49 | 11 | 6 |
| 20 | 1029 | 873 | 216 | 100 | 50 | 17 | 10 |

| partial value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| 4 | 1813 | 1557 | 417 | 188 | 74 | 20 | 8 |
| off | 2947 | 2531 | 532 | 224 | 106 | 31 | 11 |
| 5 | 1816 | 1569 | 388 | 194 | 82 | 21 | 10 |
| 3 | 1791 | 1520 | 367 | 164 | 64 | 21 | 12 |

| trail value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| ema20 | 1473 | 1255 | 340 | 154 | 74 | 24 | 10 |
| swing_low | 1460 | 1263 | 325 | 144 | 52 | 13 | 6 |
| off | 2608 | 2218 | 463 | 189 | 78 | 23 | 10 |
| ema10 | 1416 | 1220 | 268 | 143 | 59 | 20 | 7 |
| ema21 | 1410 | 1221 | 308 | 140 | 63 | 13 | 8 |

| min_stop_pct value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2.5 | 2404 | 1994 | 528 | 236 | 104 | 31 | 13 |
| 0 | 3566 | 3105 | 684 | 299 | 117 | 33 | 13 |
| 1.5 | 2397 | 2078 | 492 | 235 | 105 | 29 | 15 |

| tf value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| D | 5274 | 4649 | 855 | 400 | 226 | 55 | 23 |
| W | 3093 | 2528 | 849 | 370 | 100 | 38 | 18 |

| trigger value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| same | 7058 | 6171 | 1438 | 644 | 291 | 82 | 35 |
| lower | 1309 | 1006 | 266 | 126 | 35 | 11 | 6 |

| k value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2 | 1421 | 1248 | 258 | 98 | 40 | 7 | 5 |
| 3 | 2146 | 1777 | 358 | 141 | 41 | 16 | 6 |
| None | 3274 | 2888 | 820 | 418 | 202 | 58 | 24 |
| 5 | 889 | 746 | 176 | 70 | 29 | 8 | 4 |
| 8 | 637 | 518 | 92 | 43 | 14 | 4 | 2 |

| tol value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 5870 | 5137 | 1304 | 614 | 264 | 79 | 36 |
| 0.1 | 521 | 427 | 115 | 42 | 20 | 2 | 1 |
| 0.25 | 1189 | 956 | 165 | 62 | 24 | 8 | 3 |
| 0.5 | 787 | 657 | 120 | 52 | 18 | 4 | 1 |

| touches value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 5870 | 5137 | 1304 | 614 | 264 | 79 | 36 |
| 2 | 1523 | 1236 | 227 | 89 | 36 | 9 | 4 |
| 1 | 628 | 523 | 133 | 52 | 20 | 4 | 1 |
| 4 | 82 | 69 | 5 | 3 | 1 | 0 | 0 |
| 3 | 264 | 212 | 35 | 12 | 5 | 1 | 0 |

| shape value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 6823 | 5933 | 1445 | 676 | 285 | 84 | 39 |
| line | 851 | 654 | 159 | 55 | 26 | 7 | 2 |
| box | 693 | 590 | 100 | 39 | 15 | 2 | 0 |

| age value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| 20 | 2156 | 1896 | 478 | 232 | 91 | 30 | 14 |
| 60 | 3301 | 2818 | 597 | 262 | 111 | 37 | 19 |
| 120 | 2265 | 1956 | 508 | 232 | 102 | 24 | 8 |
| None | 645 | 507 | 121 | 44 | 22 | 2 | 0 |

| window value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 7722 | 6670 | 1583 | 726 | 304 | 91 | 41 |
| 10 | 317 | 244 | 58 | 23 | 11 | 1 | 0 |
| 5 | 110 | 83 | 21 | 5 | 4 | 0 | 0 |
| 20 | 218 | 180 | 42 | 16 | 7 | 1 | 0 |

| flip_mode value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 7722 | 6670 | 1583 | 726 | 304 | 91 | 41 |
| first | 293 | 213 | 47 | 19 | 9 | 1 | 0 |
| any | 352 | 294 | 74 | 25 | 13 | 1 | 0 |

| pb_depth value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 7471 | 6337 | 1581 | 729 | 315 | 89 | 40 |
| 0.5 | 294 | 279 | 37 | 10 | 2 | 1 | 0 |
| 2.0 | 261 | 240 | 44 | 12 | 2 | 2 | 1 |
| 1.0 | 341 | 321 | 42 | 19 | 7 | 1 | 0 |

| sweep_depth value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 7246 | 6212 | 1473 | 668 | 289 | 80 | 30 |
| 0.15 | 460 | 389 | 76 | 36 | 15 | 6 | 6 |
| 0.05 | 384 | 329 | 84 | 31 | 13 | 5 | 4 |
| 0.3 | 277 | 247 | 71 | 35 | 9 | 2 | 1 |

| reclaim_bars value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 7246 | 6212 | 1473 | 668 | 289 | 80 | 30 |
| 1 | 446 | 370 | 88 | 40 | 16 | 5 | 5 |
| 3 | 328 | 286 | 64 | 32 | 14 | 4 | 2 |
| 2 | 347 | 309 | 79 | 30 | 7 | 4 | 4 |

| fvg_min value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 6566 | 5584 | 1270 | 538 | 236 | 65 | 27 |
| 0.25 | 691 | 622 | 150 | 77 | 26 | 10 | 6 |
| 0.1 | 643 | 579 | 168 | 91 | 32 | 8 | 4 |
| 0.5 | 467 | 392 | 116 | 64 | 32 | 10 | 4 |

| prior_move value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 8165 | 7031 | 1673 | 763 | 320 | 88 | 40 |
| atr3_63 | 28 | 21 | 5 | 1 | 1 | 0 | 0 |
| off | 156 | 113 | 25 | 6 | 5 | 5 | 1 |
| pct30_63 | 18 | 12 | 1 | 0 | 0 | 0 | 0 |

| bo_candle value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 8165 | 7031 | 1673 | 763 | 320 | 88 | 40 |
| 0.7 | 29 | 18 | 3 | 2 | 2 | 1 | 1 |
| 0.85 | 8 | 5 | 2 | 0 | 0 | 0 | 0 |
| off | 165 | 123 | 26 | 5 | 4 | 4 | 0 |

| bo_volz value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 8165 | 7031 | 1673 | 763 | 320 | 88 | 40 |
| 1.0 | 15 | 10 | 3 | 1 | 1 | 1 | 1 |
| 1.5 | 19 | 11 | 1 | 0 | 0 | 0 | 0 |
| off | 159 | 122 | 26 | 6 | 5 | 4 | 0 |
| 2.0 | 9 | 3 | 1 | 0 | 0 | 0 | 0 |

| confirm_window value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| None | 8338 | 7164 | 1699 | 768 | 325 | 92 | 40 |
| 2 | 9 | 6 | 3 | 2 | 1 | 1 | 1 |
| 3 | 15 | 7 | 2 | 0 | 0 | 0 | 0 |
| 1 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |

| f_trend value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 5004 | 4308 | 1007 | 448 | 175 | 61 | 25 |
| setup | 2186 | 1834 | 495 | 240 | 111 | 25 | 14 |
| higher | 1177 | 1035 | 202 | 82 | 40 | 7 | 2 |

| f_chop value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 6061 | 5220 | 1125 | 464 | 203 | 53 | 23 |
| skip | 2306 | 1957 | 579 | 306 | 123 | 40 | 18 |

| f_run value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 5269 | 4485 | 994 | 427 | 166 | 48 | 22 |
| 3 | 1575 | 1366 | 359 | 174 | 79 | 20 | 8 |
| 5 | 1523 | 1326 | 351 | 169 | 81 | 25 | 11 |

| f_fresh value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 8358 | 7171 | 1703 | 770 | 326 | 93 | 41 |
| on | 9 | 6 | 1 | 0 | 0 | 0 | 0 |

| f_results value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| trade | 4033 | 3482 | 812 | 354 | 131 | 45 | 20 |
| half | 2092 | 1800 | 428 | 213 | 97 | 21 | 10 |
| skip | 2242 | 1895 | 464 | 203 | 98 | 27 | 11 |

| f_pbdepth value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 4593 | 3962 | 836 | 352 | 126 | 37 | 16 |
| 2 | 1653 | 1412 | 376 | 192 | 91 | 24 | 11 |
| 1 | 2121 | 1803 | 492 | 226 | 109 | 32 | 14 |

| f_gap value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 6296 | 5391 | 1281 | 572 | 229 | 70 | 29 |
| on | 2071 | 1786 | 423 | 198 | 97 | 23 | 12 |

| f_tier value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 5115 | 4435 | 943 | 409 | 164 | 53 | 21 |
| ge50 | 1581 | 1286 | 380 | 185 | 76 | 25 | 12 |
| 10to50 | 1671 | 1456 | 381 | 176 | 86 | 15 | 8 |

| f_regime value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 4426 | 3817 | 994 | 464 | 201 | 62 | 22 |
| not_flush | 2448 | 2078 | 441 | 183 | 67 | 22 | 13 |
| normal_only | 1493 | 1282 | 269 | 123 | 58 | 9 | 6 |

| f_pocket value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 3742 | 3249 | 668 | 271 | 103 | 34 | 13 |
| ema21_ema50r | 1087 | 928 | 209 | 91 | 37 | 6 | 4 |
| sma50 | 1212 | 1029 | 295 | 153 | 76 | 22 | 9 |
| sma200r | 1211 | 1016 | 319 | 159 | 65 | 24 | 9 |
| ema21 | 1115 | 955 | 213 | 96 | 45 | 7 | 6 |

| f_bofail value | versions | 1 | 2 | 3 | 4 | 5 | cand |
|---|---:|---:|---:|---:|---:|---:|---:|
| off | 4022 | 3471 | 824 | 353 | 121 | 37 | 18 |
| w5 | 1306 | 1098 | 240 | 95 | 53 | 10 | 4 |
| w20 | 1581 | 1358 | 350 | 165 | 78 | 27 | 16 |
| w10 | 1458 | 1250 | 290 | 157 | 74 | 19 | 3 |

## Risks

- Stage 4 twins exist only for stage-3 passers and the named versions. Costs: snipe_ledger.tier_costs is the whole cost; ETFs / index funds are out of the universe and the twin pool.
- 43k versions were tested: expect a few stage-1-3 passes by chance. The twin stage, universe B, both eras and the sealed final window are the filters; a candidate here is a hypothesis for Phase C, nothing more.
- Disclosed simplifications are listed in design/data/pa_dials/rulebook.md (pre-open risk band, locked-bar stops, twins enter at the open, censored tail, fund exclusion rule).
## Phase A review status (verified line by line at prereg v5)

Another session re-froze v4 (83ce98d) while I was away. I re-read every file it touched and re-checked each item of PA_DIALS_PHASE_A_REVIEW_2026-11.md against the code and the 74 tests. Two defects were still open and EGE plan section M was missing, so the registration moved to v5 (`935de9c6...`).

| item | status | evidence |
|---|---|---|
| B1 funnel driver, hash re-check, strict regime | fixed | `phaseb.py`; `test_versions_hash_is_rechecked_against_the_prereg`, `test_phase_b_driver_end_to_end_on_synthetic_data` |
| B2 ETFs / funds out of universe and twin pool | fixed | `engine.etf_flags` plus a 120-session median range < 0.4% rule; `test_etf_rule_*`, `test_twin_pool_excludes_funds` |
| M1 twins use the setup-chart ATR | fixed | `test_twin_atr_is_the_weekly_atr_...` |
| M2 twin IndexError at the censor boundary | fixed | fill window 1 for twins plus a bounds guard; `test_twin_gather_stays_inside_the_data_...` |
| M3 look-ahead test strength | fixed | replace-the-future at 12 real signal bars x 17 configs (every output column incl. tgt; weekly + lower trigger; every filter) and four mutation probes (candles, levels, flip / breakout, sweep) that must fail it |
| M4 BO100 ADR twin | fixed in v5 | stop_ref wick_cap (confirmation low - 0.1 ATR, at most 1.5 ATR); the re-freeze had dropped its day-4 partial, restored so the twin differs from the main version only in the stop (`test_bo100_adr_twin_is_identical_...`) |
| M5 MA reclaim | fixed | needs a close above the MA AND the failed pivot |
| m1, m11, m12 | disclosed | rulebook DISCLOSED SIMPLIFICATIONS |
| m2 stops on locked bars | fixed | the stop rolls to the next unlocked bar (the carried-breach logic from the re-freeze was reviewed and accepted) |
| m3 raw-close MIN_CLOSE, m4 results-feed seal, m6 prior-move order, m7 trail after the partial + unmapped arms, m8 citation, m9 named twin runs, m10 strict regime | fixed | each has a test in the suite |
| m5 null / controls | code fixed; behaviour re-run pending | sign-flip null, controls with their own death rule, "away" scored from t+1; the null chunks are being recomputed for the final 1,420-stock universe, so behaviour_results.json is still the v3 version until that finishes |
| New in v5: twin totals | fixed | the real total now covers the same trades as the twin totals (rows without a twin pool were counted on the real side only) |
| New in v5: EGE plan section M | added | stop_floor {0, 1.25, 1.5, 1.8} ADR; trail ema21 and swing_low (no prior-bar-low ratchet, no day-2 choke); time_exit 15 |

Disclosure: an earlier complete Phase B run under prereg v4 (`e4492a2a...`, 63 minutes) is archived in `design/data/pa_dials/phaseb_v4a_e4492a2a/`. Its counts were seen before v5 was registered, so this v5 run is a corrected re-run of the same funnel, not an outcome-blind first look.

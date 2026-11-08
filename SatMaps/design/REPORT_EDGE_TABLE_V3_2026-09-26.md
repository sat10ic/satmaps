# Edge Table V2 — 16-Year Outcome Study (Post-Fix)

Attribution-ID: attr-satmaps-engine-partd-20260926-001

- **Configuration:** #9 (append-only counter)
- **Keep Rule (master spec §4.6 / §11.1):** Validation mean Net R with two-sided 90% block-bootstrap CI (by calendar month) lower bound > 0 AND n_episodes >= 250.
- **Split:** Frozen discovery (2010-06-10 → 2019-12-31, 2,333 sessions) vs Validation (2020-01-01 → cutoff 2026-09-18, 1,598 sessions).
- **Simulation Spine:** Deduplicated 16-year signal tape (`history/signals_16y.parquet`, 4,140,828 signals scanned, 3,087,035 dropped via 10-session episode cooldown, 1,053,793 simulated across E1–E3 × P1–P7).
- **Regime Source:** Read-only join of `regime_fc` from `history/regime_16y.parquet` on signal date session.
- **Total Validation Trades:** 2,971,234 filled trades across 630 distinct family × regime × style × policy cells.

---

## 1. Summary of Main Cells (Family × Regime × Style × Policy)

- **KEEP (Statistically Confirmed Edge):** **172** cells
- **REJECT (Measured, No Edge):** **360** cells
- **INSUFFICIENT (Under 250 validation episodes):** **98** cells

### KEEP — Validation ciLo > 0 (n >= 250)

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| UNDERCUT_RALLY | BEAR | E2 | P6 | 2,222 | +0.8444 | [+0.476, +1.239] | 50.8% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P6 | 285 | +0.8269 | [+0.340, +1.413] | 52.3% | **KEEP** |
| EP | BEAR | E2 | P6 | 643 | +0.8086 | [+0.460, +1.155] | 49.8% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P6 | 1,486 | +0.7673 | [+0.474, +1.123] | 43.3% | **KEEP** |
| EP | BEAR | E2 | P4 | 646 | +0.6930 | [+0.266, +1.169] | 37.0% | **KEEP** |
| EP | BEAR | E2 | P5 | 646 | +0.6930 | [+0.266, +1.169] | 37.0% | **KEEP** |
| EP | BEAR | E2 | P2 | 645 | +0.6858 | [+0.266, +1.151] | 34.1% | **KEEP** |
| EP | BEAR | E2 | P3 | 645 | +0.6858 | [+0.266, +1.151] | 34.1% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P6 | 856 | +0.6252 | [+0.357, +0.871] | 59.1% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P2 | 286 | +0.5965 | [+0.234, +1.006] | 40.9% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P3 | 286 | +0.5965 | [+0.234, +1.006] | 40.9% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P6 | 416 | +0.5667 | [+0.368, +0.777] | 52.4% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P6 | 2,227 | +0.5596 | [+0.406, +0.702] | 56.4% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P1 | 2,219 | +0.5230 | [+0.312, +0.748] | 47.0% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P4 | 287 | +0.5151 | [+0.175, +0.925] | 50.5% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P5 | 287 | +0.5151 | [+0.175, +0.925] | 50.5% | **KEEP** |
| FLAT_BASE_CHEAT | BEAR | E1 | P6 | 2,344 | +0.5051 | [+0.098, +1.135] | 49.5% | **KEEP** |
| FLAT_BASE_CHEAT | BEAR | E1 | P2 | 2,360 | +0.4925 | [+0.072, +1.117] | 34.4% | **KEEP** |
| FLAT_BASE_CHEAT | BEAR | E1 | P3 | 2,360 | +0.4925 | [+0.072, +1.117] | 34.4% | **KEEP** |
| EP | CHOP | E2 | P6 | 1,008 | +0.4905 | [+0.247, +0.751] | 48.3% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P2 | 2,238 | +0.4718 | [+0.300, +0.664] | 43.2% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P3 | 2,238 | +0.4718 | [+0.300, +0.664] | 43.2% | **KEEP** |
| EP | BULL | E2 | P6 | 2,276 | +0.4574 | [+0.275, +0.624] | 48.2% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P6 | 1,293 | +0.4563 | [+0.299, +0.601] | 56.6% | **KEEP** |
| EP | BEAR | E2 | P1 | 644 | +0.4506 | [+0.226, +0.676] | 42.2% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P2 | 1,489 | +0.4484 | [+0.306, +0.625] | 48.9% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P3 | 1,489 | +0.4484 | [+0.306, +0.625] | 48.9% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P4 | 1,489 | +0.4478 | [+0.306, +0.623] | 49.5% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P5 | 1,489 | +0.4478 | [+0.306, +0.623] | 49.5% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P6 | 512 | +0.4418 | [+0.225, +0.670] | 55.1% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P6 | 1,514 | +0.4367 | [+0.224, +0.682] | 42.7% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P4 | 2,233 | +0.4359 | [+0.272, +0.661] | 55.0% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P5 | 2,233 | +0.4359 | [+0.272, +0.661] | 55.0% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P2 | 2,233 | +0.4345 | [+0.272, +0.660] | 54.3% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P3 | 2,233 | +0.4345 | [+0.272, +0.660] | 54.3% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 8,151 | +0.4257 | [+0.249, +0.641] | 57.6% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P2 | 1,298 | +0.4204 | [+0.201, +0.704] | 42.3% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P3 | 1,298 | +0.4204 | [+0.201, +0.704] | 42.3% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P4 | 1,539 | +0.4068 | [+0.276, +0.564] | 51.1% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P5 | 1,539 | +0.4068 | [+0.276, +0.564] | 51.1% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P2 | 1,539 | +0.4065 | [+0.275, +0.565] | 50.5% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P3 | 1,539 | +0.4065 | [+0.275, +0.565] | 50.5% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P1 | 1,488 | +0.4056 | [+0.184, +0.675] | 37.6% | **KEEP** |
| EP | BULL | E2 | P4 | 2,277 | +0.3742 | [+0.217, +0.522] | 33.2% | **KEEP** |
| EP | BULL | E2 | P5 | 2,277 | +0.3742 | [+0.217, +0.522] | 33.2% | **KEEP** |
| EP | CHOP | E2 | P4 | 1,029 | +0.3608 | [+0.185, +0.562] | 35.2% | **KEEP** |
| EP | CHOP | E2 | P5 | 1,029 | +0.3608 | [+0.185, +0.562] | 35.2% | **KEEP** |
| EP | BULL | E2 | P2 | 2,277 | +0.3588 | [+0.185, +0.518] | 30.7% | **KEEP** |
| EP | BULL | E2 | P3 | 2,277 | +0.3588 | [+0.185, +0.518] | 30.7% | **KEEP** |
| EP | CHOP | E2 | P2 | 1,024 | +0.3402 | [+0.153, +0.544] | 32.8% | **KEEP** |
| EP | CHOP | E2 | P3 | 1,024 | +0.3402 | [+0.153, +0.544] | 32.8% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P4 | 1,298 | +0.3335 | [+0.194, +0.494] | 49.4% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P5 | 1,298 | +0.3335 | [+0.194, +0.494] | 49.4% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P4 | 2,244 | +0.3316 | [+0.236, +0.438] | 51.1% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P5 | 2,244 | +0.3316 | [+0.236, +0.438] | 51.1% | **KEEP** |
| EP | CHOP | E2 | P1 | 1,028 | +0.3286 | [+0.142, +0.513] | 42.1% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P2 | 895 | +0.3212 | [+0.175, +0.462] | 41.1% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P3 | 895 | +0.3212 | [+0.175, +0.462] | 41.1% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P2 | 513 | +0.3200 | [+0.163, +0.484] | 40.7% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P3 | 513 | +0.3200 | [+0.163, +0.484] | 40.7% | **KEEP** |
| EP | BULL | E2 | P1 | 2,278 | +0.3147 | [+0.195, +0.426] | 41.9% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P4 | 513 | +0.3049 | [+0.170, +0.448] | 45.2% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P5 | 513 | +0.3049 | [+0.170, +0.448] | 45.2% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P1 | 1,534 | +0.3013 | [+0.128, +0.502] | 37.4% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P1 | 285 | +0.2981 | [+0.134, +0.473] | 51.9% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P7 | 2,228 | +0.2891 | [+0.199, +0.397] | 54.2% | **KEEP** |
| BASE_ON_BASE | BEAR | E1 | P2 | 5,872 | +0.2883 | [+0.053, +0.642] | 33.3% | **KEEP** |
| BASE_ON_BASE | BEAR | E1 | P3 | 5,872 | +0.2883 | [+0.053, +0.642] | 33.3% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P1 | 512 | +0.2836 | [+0.144, +0.428] | 49.4% | **KEEP** |
| BASE_ON_BASE | BEAR | E1 | P6 | 5,849 | +0.2764 | [+0.025, +0.640] | 47.2% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 21,186 | +0.2753 | [+0.170, +0.386] | 53.2% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P4 | 907 | +0.2697 | [+0.168, +0.373] | 48.6% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P5 | 907 | +0.2697 | [+0.168, +0.373] | 48.6% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P1 | 900 | +0.2686 | [+0.154, +0.381] | 50.6% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P1 | 2,239 | +0.2667 | [+0.184, +0.344] | 50.9% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P2 | 416 | +0.2576 | [+0.087, +0.430] | 41.1% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P3 | 416 | +0.2576 | [+0.087, +0.430] | 41.1% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 5,176 | +0.2575 | [+0.144, +0.368] | 52.8% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 9,411 | +0.2557 | [+0.142, +0.359] | 54.1% | **KEEP** |
| EP | BEAR | E2 | P7 | 645 | +0.2487 | [+0.155, +0.337] | 52.4% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 3,895 | +0.2443 | [+0.145, +0.341] | 57.4% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P7 | 2,241 | +0.2433 | [+0.166, +0.311] | 53.4% | **KEEP** |
| AVWAP_PP | BULL | E3 | P6 | 962 | +0.2392 | [+0.080, +0.400] | 39.7% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E1 | P6 | 3,952 | +0.2390 | [+0.093, +0.384] | 53.0% | **KEEP** |
| EP | BULL | E2 | P7 | 2,279 | +0.2381 | [+0.170, +0.297] | 51.2% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 12,135 | +0.2377 | [+0.121, +0.346] | 50.9% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P7 | 512 | +0.2366 | [+0.122, +0.353] | 51.4% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 29,144 | +0.2358 | [+0.136, +0.327] | 52.5% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P1 | 1,297 | +0.2349 | [+0.141, +0.317] | 49.8% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 13,515 | +0.2273 | [+0.125, +0.330] | 53.0% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P7 | 902 | +0.2238 | [+0.136, +0.314] | 52.4% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P7 | 1,297 | +0.2234 | [+0.150, +0.290] | 51.6% | **KEEP** |
| AVWAP_PP | CHOP | E3 | P1 | 542 | +0.2138 | [+0.037, +0.403] | 42.6% | **KEEP** |
| EP | CHOP | E2 | P7 | 1,031 | +0.2104 | [+0.136, +0.283] | 50.3% | **KEEP** |
| SQUEEZE | BEAR | E1 | P2 | 1,497 | +0.2098 | [+0.000, +0.465] | 31.0% | **KEEP** |
| SQUEEZE | BEAR | E1 | P3 | 1,497 | +0.2098 | [+0.000, +0.465] | 31.0% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E3 | P6 | 1,949 | +0.2065 | [+0.063, +0.350] | 53.0% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P2 | 8,235 | +0.2055 | [+0.088, +0.363] | 37.6% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P3 | 8,235 | +0.2055 | [+0.088, +0.363] | 37.6% | **KEEP** |
| SQUEEZE | BULL | E1 | P6 | 7,608 | +0.1968 | [+0.083, +0.312] | 48.6% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P7 | 287 | +0.1956 | [+0.082, +0.303] | 54.4% | **KEEP** |
| UNDERCUT_RALLY | BULL | E3 | P6 | 6,908 | +0.1944 | [+0.033, +0.351] | 38.4% | **KEEP** |
| AVWAP_PP | CHOP | E3 | P4 | 545 | +0.1897 | [+0.034, +0.377] | 35.0% | **KEEP** |
| AVWAP_PP | CHOP | E3 | P5 | 545 | +0.1897 | [+0.034, +0.377] | 35.0% | **KEEP** |
| AVWAP_PP | BULL | E3 | P2 | 964 | +0.1856 | [+0.047, +0.339] | 27.4% | **KEEP** |
| AVWAP_PP | BULL | E3 | P3 | 964 | +0.1856 | [+0.047, +0.339] | 27.4% | **KEEP** |
| IPO | BULL | E3 | P6 | 853 | +0.1840 | [+0.072, +0.316] | 52.6% | **KEEP** |
| MA_PULLBACK | BULL | E2 | P6 | 1,700 | +0.1794 | [+0.018, +0.347] | 40.8% | **KEEP** |
| HVC_RECLAIM | CHOP | E2 | P2 | 570 | +0.1775 | [+0.047, +0.304] | 39.3% | **KEEP** |
| HVC_RECLAIM | CHOP | E2 | P3 | 570 | +0.1775 | [+0.047, +0.304] | 39.3% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P4 | 418 | +0.1739 | [+0.019, +0.356] | 50.5% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P5 | 418 | +0.1739 | [+0.019, +0.356] | 50.5% | **KEEP** |
| MA_PULLBACK | BULL | E3 | P6 | 14,398 | +0.1728 | [+0.026, +0.314] | 35.3% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P1 | 417 | +0.1691 | [+0.001, +0.346] | 48.0% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P7 | 417 | +0.1689 | [+0.056, +0.279] | 50.6% | **KEEP** |
| AVWAP_PP | BULL | E3 | P1 | 963 | +0.1572 | [+0.012, +0.310] | 38.3% | **KEEP** |
| HVC_RECLAIM | CHOP | E2 | P4 | 575 | +0.1555 | [+0.052, +0.251] | 50.8% | **KEEP** |
| HVC_RECLAIM | CHOP | E2 | P5 | 575 | +0.1555 | [+0.052, +0.251] | 50.8% | **KEEP** |
| SQUEEZE | BULL | E3 | P6 | 3,263 | +0.1544 | [+0.022, +0.300] | 48.4% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P1 | 8,249 | +0.1526 | [+0.029, +0.343] | 50.7% | **KEEP** |
| HVC_RECLAIM | CHOP | E2 | P1 | 573 | +0.1523 | [+0.024, +0.276] | 48.2% | **KEEP** |
| IPO | BULL | E1 | P6 | 1,731 | +0.1478 | [+0.050, +0.247] | 50.7% | **KEEP** |
| SQUEEZE | CHOP | E1 | P2 | 3,174 | +0.1417 | [+0.017, +0.302] | 30.2% | **KEEP** |
| SQUEEZE | CHOP | E1 | P3 | 3,174 | +0.1417 | [+0.017, +0.302] | 30.2% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P7 | 1,539 | +0.1350 | [+0.019, +0.257] | 46.3% | **KEEP** |
| HVC_RECLAIM | CHOP | E2 | P7 | 575 | +0.1350 | [+0.026, +0.229] | 49.4% | **KEEP** |
| SQUEEZE | BULL | E1 | P2 | 7,621 | +0.1258 | [+0.056, +0.202] | 32.0% | **KEEP** |
| SQUEEZE | BULL | E1 | P3 | 7,621 | +0.1258 | [+0.056, +0.202] | 32.0% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P1 | 5,190 | +0.1230 | [+0.050, +0.194] | 48.5% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E1 | P2 | 4,306 | +0.1190 | [+0.053, +0.193] | 35.4% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E1 | P3 | 4,306 | +0.1190 | [+0.053, +0.193] | 35.4% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P7 | 1,491 | +0.1119 | [+0.012, +0.228] | 45.5% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P7 | 5,190 | +0.1031 | [+0.037, +0.167] | 49.5% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P2 | 5,188 | +0.1021 | [+0.032, +0.170] | 34.0% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P3 | 5,188 | +0.1021 | [+0.032, +0.170] | 34.0% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P1 | 9,469 | +0.1015 | [+0.042, +0.157] | 49.7% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P2 | 12,165 | +0.0994 | [+0.027, +0.162] | 33.7% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P3 | 12,165 | +0.0994 | [+0.027, +0.162] | 33.7% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P1 | 12,174 | +0.0960 | [+0.018, +0.159] | 46.3% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P7 | 9,469 | +0.0886 | [+0.034, +0.137] | 50.2% | **KEEP** |
| IPO | BULL | E1 | P2 | 1,737 | +0.0881 | [+0.008, +0.179] | 35.1% | **KEEP** |
| IPO | BULL | E1 | P3 | 1,737 | +0.0881 | [+0.008, +0.179] | 35.1% | **KEEP** |
| IPO | BULL | E3 | P1 | 860 | +0.0865 | [+0.012, +0.161] | 48.3% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P7 | 12,175 | +0.0841 | [+0.018, +0.138] | 47.5% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P2 | 21,267 | +0.0832 | [+0.021, +0.147] | 34.9% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P3 | 21,267 | +0.0832 | [+0.021, +0.147] | 34.9% | **KEEP** |
| IPO | BULL | E3 | P7 | 860 | +0.0799 | [+0.014, +0.144] | 48.6% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P2 | 29,266 | +0.0795 | [+0.026, +0.133] | 34.3% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P3 | 29,266 | +0.0795 | [+0.026, +0.133] | 34.3% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P1 | 21,287 | +0.0786 | [+0.022, +0.132] | 46.9% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E3 | P1 | 2,111 | +0.0690 | [+0.015, +0.120] | 52.5% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P7 | 21,288 | +0.0664 | [+0.015, +0.114] | 47.4% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E3 | P7 | 2,112 | +0.0646 | [+0.015, +0.113] | 52.5% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P2 | 9,463 | +0.0638 | [+0.014, +0.111] | 35.1% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P3 | 9,463 | +0.0638 | [+0.014, +0.111] | 35.1% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P1 | 13,608 | +0.0603 | [+0.010, +0.107] | 47.9% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P7 | 8,249 | +0.0602 | [+0.024, +0.093] | 51.0% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E3 | P2 | 2,125 | +0.0578 | [+0.008, +0.114] | 32.7% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E3 | P3 | 2,125 | +0.0578 | [+0.008, +0.114] | 32.7% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P7 | 13,609 | +0.0524 | [+0.007, +0.094] | 48.7% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P7 | 3,941 | +0.0516 | [+0.006, +0.091] | 52.2% | **KEEP** |
| SQUEEZE | BULL | E1 | P4 | 7,632 | +0.0508 | [+0.010, +0.092] | 37.5% | **KEEP** |
| SQUEEZE | BULL | E1 | P5 | 7,632 | +0.0508 | [+0.010, +0.092] | 37.5% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P1 | 3,941 | +0.0495 | [+0.002, +0.090] | 51.9% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P2 | 13,597 | +0.0461 | [+0.001, +0.090] | 33.1% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P3 | 13,597 | +0.0461 | [+0.001, +0.090] | 33.1% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P2 | 3,936 | +0.0459 | [+0.013, +0.077] | 35.5% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P3 | 3,936 | +0.0459 | [+0.013, +0.077] | 35.5% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P4 | 5,196 | +0.0431 | [+0.003, +0.083] | 41.9% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P5 | 5,196 | +0.0431 | [+0.003, +0.083] | 41.9% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P4 | 9,478 | +0.0274 | [+0.001, +0.053] | 43.6% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P5 | 9,478 | +0.0274 | [+0.001, +0.053] | 43.6% | **KEEP** |


### Top 25 REJECT Cells (Highest Mean Net R that failed ciLo > 0)

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| HVC_RECLAIM | CHOP | E2 | P6 | 551 | +0.2655 | [-0.092, +0.563] | 55.9% | **REJECT** |
| AVWAP_PP | CHOP | E3 | P6 | 533 | +0.2372 | [-0.011, +0.501] | 42.0% | **REJECT** |
| AVWAP_PP | CHOP | E3 | P2 | 542 | +0.1716 | [-0.039, +0.416] | 30.6% | **REJECT** |
| AVWAP_PP | CHOP | E3 | P3 | 542 | +0.1716 | [-0.039, +0.416] | 30.6% | **REJECT** |
| FLAT_BASE_CHEAT | BEAR | E1 | P4 | 2,383 | +0.1681 | [-0.008, +0.468] | 43.8% | **REJECT** |
| FLAT_BASE_CHEAT | BEAR | E1 | P5 | 2,383 | +0.1681 | [-0.008, +0.468] | 43.8% | **REJECT** |
| BASE_ON_BASE | BEAR | E1 | P4 | 5,912 | +0.1590 | [-0.034, +0.493] | 41.4% | **REJECT** |
| BASE_ON_BASE | BEAR | E1 | P5 | 5,912 | +0.1590 | [-0.034, +0.493] | 41.4% | **REJECT** |
| SQUEEZE | BEAR | E1 | P6 | 1,495 | +0.1572 | [-0.106, +0.512] | 42.7% | **REJECT** |
| AVWAP_PP | BULL | E1 | P6 | 1,979 | +0.1429 | [-0.008, +0.297] | 36.5% | **REJECT** |
| SQUEEZE | CHOP | E1 | P6 | 3,071 | +0.1226 | [-0.036, +0.310] | 43.5% | **REJECT** |
| UNDERCUT_RALLY | BEAR | E3 | P6 | 15,130 | +0.1225 | [-0.057, +0.329] | 39.0% | **REJECT** |
| HVC_RECLAIM | CHOP | E3 | P6 | 4,628 | +0.1222 | [-0.023, +0.268] | 49.2% | **REJECT** |
| FLAT_BASE_CHEAT | BEAR | E3 | P6 | 1,135 | +0.1219 | [-0.056, +0.324] | 50.0% | **REJECT** |
| MA_PULLBACK | BULL | E3 | P1 | 14,412 | +0.1207 | [-0.006, +0.238] | 34.7% | **REJECT** |
| HVC_RECLAIM | CHOP | E1 | P6 | 10,346 | +0.1200 | [-0.018, +0.267] | 48.0% | **REJECT** |
| UNDERCUT_RALLY | BULL | E3 | P1 | 6,923 | +0.1146 | [-0.029, +0.264] | 37.8% | **REJECT** |
| EP | BULL | E3 | P6 | 5,070 | +0.1141 | [-0.000, +0.225] | 45.6% | **REJECT** |
| BASE_ON_BASE | CHOP | E1 | P6 | 11,176 | +0.1071 | [-0.010, +0.227] | 48.2% | **REJECT** |
| MA_PULLBACK | BULL | E2 | P2 | 1,701 | +0.1070 | [-0.008, +0.222] | 29.6% | **REJECT** |
| MA_PULLBACK | BULL | E2 | P3 | 1,701 | +0.1070 | [-0.008, +0.222] | 29.6% | **REJECT** |
| MA_PULLBACK | CHOP | E2 | P6 | 1,611 | +0.1068 | [-0.072, +0.312] | 36.8% | **REJECT** |
| AVWAP_PP | BEAR | E3 | P1 | 398 | +0.1032 | [-0.095, +0.331] | 39.2% | **REJECT** |
| MA_PULLBACK | BEAR | E2 | P6 | 1,401 | +0.0998 | [-0.086, +0.298] | 43.3% | **REJECT** |
| IPO | BEAR | E3 | P6 | 384 | +0.0990 | [-0.096, +0.311] | 48.4% | **REJECT** |


### INSUFFICIENT Cells (< 250 episodes)

Total insufficient cells: 98.

---

## 2. Subset: High Relative Strength (rs63_pctile >= 90)

Total trades in subset: 411,309.
KEEP cells: 61, REJECT: 310, INSUFFICIENT: 259.

### Top rs63_pctile >= 90 Cells

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| EP | BULL | E2 | P6 | 645 | +0.7150 | [+0.355, +1.101] | 46.8% | **KEEP** |
| EP | CHOP | E2 | P6 | 304 | +0.6780 | [+0.272, +1.170] | 48.0% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P6 | 312 | +0.5610 | [+0.306, +0.816] | 58.3% | **KEEP** |
| EP | BULL | E2 | P4 | 644 | +0.5350 | [+0.227, +0.876] | 32.1% | **KEEP** |
| EP | BULL | E2 | P5 | 644 | +0.5350 | [+0.227, +0.876] | 32.1% | **KEEP** |
| EP | CHOP | E2 | P1 | 312 | +0.5320 | [+0.172, +0.960] | 38.5% | **KEEP** |
| EP | BULL | E2 | P2 | 644 | +0.5113 | [+0.193, +0.854] | 31.4% | **KEEP** |
| EP | BULL | E2 | P3 | 644 | +0.5113 | [+0.193, +0.854] | 31.4% | **KEEP** |
| EP | CHOP | E2 | P2 | 311 | +0.4855 | [+0.178, +0.840] | 33.4% | **KEEP** |
| EP | CHOP | E2 | P3 | 311 | +0.4855 | [+0.178, +0.840] | 33.4% | **KEEP** |
| EP | CHOP | E2 | P4 | 314 | +0.4793 | [+0.175, +0.835] | 32.8% | **KEEP** |
| EP | CHOP | E2 | P5 | 314 | +0.4793 | [+0.175, +0.835] | 32.8% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P6 | 312 | +0.4495 | [+0.284, +0.626] | 54.5% | **KEEP** |
| EP | BULL | E2 | P1 | 645 | +0.4030 | [+0.194, +0.618] | 40.0% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 2,412 | +0.3952 | [+0.141, +0.753] | 53.1% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P6 | 618 | +0.3782 | [+0.223, +0.513] | 55.0% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P2 | 326 | +0.3445 | [+0.176, +0.534] | 43.3% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P3 | 326 | +0.3445 | [+0.176, +0.534] | 43.3% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P2 | 313 | +0.3097 | [+0.164, +0.475] | 43.8% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P3 | 313 | +0.3097 | [+0.164, +0.475] | 43.8% | **KEEP** |


---

## 3. Subset: Liquid Names (ADTV >= ₹5 Cr)

Total trades in subset: 1,270,085.
KEEP cells: 33, REJECT: 394, INSUFFICIENT: 182.

### Top ADTV >= ₹5 Cr Cells

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| EP | BULL | E2 | P1 | 298 | +0.5373 | [+0.321, +0.744] | 50.7% | **KEEP** |
| EP | BULL | E2 | P6 | 298 | +0.4827 | [+0.268, +0.710] | 54.0% | **KEEP** |
| EP | BULL | E2 | P2 | 298 | +0.4403 | [+0.182, +0.709] | 37.9% | **KEEP** |
| EP | BULL | E2 | P3 | 298 | +0.4403 | [+0.182, +0.709] | 37.9% | **KEEP** |
| EP | BULL | E2 | P4 | 298 | +0.4390 | [+0.186, +0.709] | 41.3% | **KEEP** |
| EP | BULL | E2 | P5 | 298 | +0.4390 | [+0.186, +0.709] | 41.3% | **KEEP** |
| EP | BULL | E2 | P7 | 298 | +0.3644 | [+0.224, +0.497] | 57.4% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 4,667 | +0.2333 | [+0.139, +0.319] | 57.3% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 6,047 | +0.2319 | [+0.130, +0.325] | 54.4% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 2,201 | +0.2229 | [+0.136, +0.302] | 57.2% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 13,477 | +0.2102 | [+0.113, +0.300] | 53.3% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 3,425 | +0.2083 | [+0.108, +0.303] | 53.5% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 4,425 | +0.2034 | [+0.087, +0.303] | 50.8% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 7,737 | +0.1995 | [+0.097, +0.292] | 53.2% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 1,935 | +0.1882 | [+0.095, +0.277] | 50.6% | **KEEP** |
| SQUEEZE | BULL | E1 | P6 | 3,765 | +0.1622 | [+0.030, +0.296] | 49.6% | **KEEP** |
| EP | BULL | E3 | P6 | 2,081 | +0.1601 | [+0.046, +0.274] | 49.4% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P1 | 4,432 | +0.0906 | [+0.011, +0.157] | 48.8% | **KEEP** |
| SQUEEZE | BULL | E1 | P2 | 3,765 | +0.0849 | [+0.016, +0.157] | 33.2% | **KEEP** |
| SQUEEZE | BULL | E1 | P3 | 3,765 | +0.0849 | [+0.016, +0.157] | 33.2% | **KEEP** |


---

## 4. Subset: Liquidity Buckets (Master Spec §11.3 Pillar C)

### Bucket ₹0.5–2 Cr (Small/Microcap illiquid) (n = 476,120)
- KEEP: 60 · Measured cells: 616
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| UNDERCUT_RALLY | BEAR | E2 | P6 | 288 | +0.6008 | [+0.326, +0.876] | 59.0% | **KEEP** |
| EP | BULL | E2 | P6 | 556 | +0.5274 | [+0.278, +0.794] | 49.5% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P1 | 286 | +0.5002 | [+0.223, +0.797] | 52.4% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P4 | 289 | +0.4759 | [+0.358, +0.604] | 69.9% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P5 | 289 | +0.4759 | [+0.358, +0.604] | 69.9% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P2 | 289 | +0.4715 | [+0.355, +0.599] | 69.2% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P3 | 289 | +0.4715 | [+0.355, +0.599] | 69.2% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P7 | 288 | +0.4614 | [+0.302, +0.615] | 62.2% | **KEEP** |
| EP | BULL | E2 | P1 | 556 | +0.4239 | [+0.229, +0.628] | 44.2% | **KEEP** |
| EP | BULL | E2 | P4 | 555 | +0.3999 | [+0.218, +0.618] | 36.0% | **KEEP** |


### Bucket ₹2–5 Cr (Lower midcap) (n = 380,475)
- KEEP: 17 · Measured cells: 623
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 942 | +0.2896 | [+0.129, +0.435] | 55.6% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 428 | +0.2426 | [+0.088, +0.387] | 56.1% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 2,999 | +0.2420 | [+0.110, +0.366] | 53.1% | **KEEP** |
| SQUEEZE | BULL | E1 | P6 | 950 | +0.2342 | [+0.098, +0.378] | 49.5% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 1,307 | +0.2306 | [+0.075, +0.377] | 52.2% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E1 | P6 | 448 | +0.2269 | [+0.005, +0.424] | 57.4% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 3,793 | +0.2214 | [+0.095, +0.342] | 52.9% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 1,592 | +0.2088 | [+0.073, +0.324] | 50.5% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 1,652 | +0.1837 | [+0.042, +0.326] | 51.5% | **KEEP** |
| SQUEEZE | BULL | E3 | P6 | 416 | +0.1805 | [+0.005, +0.376] | 47.4% | **KEEP** |


### Bucket ₹5–10 Cr (Liquid midcap) (n = 302,746)
- KEEP: 25 · Measured cells: 602
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| UNDERCUT_RALLY | BULL | E3 | P6 | 656 | +0.3513 | [+0.090, +0.592] | 43.8% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 1,386 | +0.2530 | [+0.128, +0.379] | 53.7% | **KEEP** |
| UNDERCUT_RALLY | BULL | E3 | P1 | 656 | +0.2422 | [+0.023, +0.448] | 42.1% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 884 | +0.2384 | [+0.126, +0.339] | 58.1% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 397 | +0.2353 | [+0.112, +0.352] | 55.9% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 1,186 | +0.2334 | [+0.080, +0.371] | 51.7% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E1 | P6 | 405 | +0.2243 | [+0.038, +0.406] | 52.1% | **KEEP** |
| MA_PULLBACK | BULL | E3 | P6 | 1,583 | +0.2124 | [+0.015, +0.392] | 36.7% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 3,215 | +0.2018 | [+0.083, +0.305] | 51.8% | **KEEP** |
| SQUEEZE | BULL | E1 | P6 | 810 | +0.1877 | [+0.010, +0.368] | 48.6% | **KEEP** |


### Bucket ₹10–50 Cr (Large/Midcap liquid) (n = 536,501)
- KEEP: 24 · Measured cells: 609
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 797 | +0.2703 | [+0.174, +0.366] | 58.7% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 1,734 | +0.2512 | [+0.147, +0.364] | 57.2% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 2,423 | +0.2242 | [+0.105, +0.339] | 54.6% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 1,815 | +0.2144 | [+0.098, +0.330] | 50.9% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 1,482 | +0.2093 | [+0.103, +0.321] | 53.0% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 5,554 | +0.2085 | [+0.098, +0.320] | 53.0% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 3,465 | +0.1963 | [+0.099, +0.293] | 53.1% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 800 | +0.1961 | [+0.080, +0.311] | 51.0% | **KEEP** |
| SQUEEZE | BULL | E1 | P6 | 1,490 | +0.1486 | [+0.020, +0.289] | 49.6% | **KEEP** |
| SQUEEZE | BULL | E1 | P2 | 1,490 | +0.1030 | [+0.017, +0.192] | 33.5% | **KEEP** |


### Bucket ₹50+ Cr (Mega/Large cap highly liquid) (n = 430,838)
- KEEP: 27 · Measured cells: 581
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| MA_PULLBACK | BEAR | E2 | P6 | 254 | +0.2449 | [+0.016, +0.496] | 46.5% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 959 | +0.2289 | [+0.121, +0.327] | 54.6% | **KEEP** |
| EP | BULL | E3 | P6 | 530 | +0.2288 | [+0.080, +0.371] | 50.9% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 2,238 | +0.2271 | [+0.124, +0.327] | 54.7% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 1,975 | +0.2250 | [+0.109, +0.328] | 54.5% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 4,708 | +0.2179 | [+0.115, +0.312] | 54.6% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 2,049 | +0.2158 | [+0.118, +0.314] | 57.1% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 660 | +0.1849 | [+0.070, +0.301] | 50.9% | **KEEP** |
| MA_PULLBACK | BULL | E3 | P1 | 2,346 | +0.1814 | [+0.027, +0.328] | 37.6% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 1,007 | +0.1806 | [+0.079, +0.281] | 56.6% | **KEEP** |


---

## 5. Aggregated Family × Regime Leadership (Validation)

| family | regime | n trades | mean Net R | 90% Block-CI | hit rate |
|---|---|---:|---:|---:|---:|
| FLAT_BASE_CHEAT | BEAR | 24,660 | +0.1813 | [+0.026, +0.441] | 43.1% |
| FLAT_BASE_CHEAT | BULL | 85,472 | +0.1259 | [+0.065, +0.199] | 46.3% |
| AVWAP_PP | BULL | 22,112 | +0.1248 | [+0.015, +0.230] | 31.8% |
| BASE_ON_BASE | BEAR | 63,210 | +0.1138 | [-0.003, +0.277] | 41.3% |
| MA_RECLAIM | BULL | 125,092 | +0.1069 | [+0.041, +0.163] | 42.0% |
| HVC_RECLAIM | BULL | 224,211 | +0.1006 | [+0.048, +0.152] | 43.1% |
| BASE_ON_BASE | BULL | 315,764 | +0.0837 | [+0.038, +0.130] | 42.6% |
| IPO | BULL | 19,271 | +0.0813 | [+0.023, +0.144] | 43.4% |
| SQUEEZE | BULL | 76,751 | +0.0791 | [+0.019, +0.143] | 40.2% |
| AVWAP_PP | CHOP | 12,490 | +0.0760 | [-0.042, +0.209] | 32.4% |
| FLAT_BASE_CHEAT | CHOP | 44,661 | +0.0740 | [+0.024, +0.125] | 44.5% |
| SQUEEZE | CHOP | 32,423 | +0.0722 | [-0.008, +0.174] | 38.8% |
| BASE_ON_BASE | CHOP | 126,973 | +0.0389 | [-0.014, +0.094] | 41.2% |
| HVC_RECLAIM | CHOP | 114,281 | +0.0381 | [-0.024, +0.103] | 41.4% |
| MA_RECLAIM | BEAR | 34,295 | +0.0317 | [-0.044, +0.114] | 41.9% |
| SQUEEZE | BEAR | 15,223 | +0.0293 | [-0.094, +0.172] | 38.6% |
| EP | BULL | 117,536 | +0.0218 | [-0.040, +0.076] | 36.8% |
| EP | CHOP | 58,980 | +0.0195 | [-0.051, +0.095] | 37.6% |
| MA_RECLAIM | CHOP | 57,514 | +0.0181 | [-0.045, +0.081] | 39.4% |
| EP | BEAR | 42,081 | +0.0096 | [-0.070, +0.103] | 36.4% |
| HVC_RECLAIM | BEAR | 68,502 | +0.0063 | [-0.052, +0.070] | 40.2% |
| IPO | CHOP | 13,189 | +0.0011 | [-0.065, +0.067] | 39.7% |
| UNDERCUT_RALLY | BULL | 164,447 | -0.0212 | [-0.105, +0.066] | 34.2% |
| MA_PULLBACK | BULL | 283,185 | -0.0247 | [-0.109, +0.058] | 30.6% |
| IPO | BEAR | 8,232 | -0.0378 | [-0.123, +0.046] | 39.6% |
| MA_PULLBACK | BEAR | 105,547 | -0.0384 | [-0.145, +0.070] | 33.4% |
| UNDERCUT_RALLY | BEAR | 349,558 | -0.0473 | [-0.129, +0.049] | 37.4% |
| AVWAP_PP | BEAR | 8,996 | -0.0968 | [-0.202, +0.011] | 30.4% |
| MA_PULLBACK | CHOP | 168,011 | -0.1058 | [-0.188, -0.019] | 29.3% |
| UNDERCUT_RALLY | CHOP | 188,567 | -0.1440 | [-0.213, -0.069] | 31.6% |

---

## 6. What this licenses and next steps

- **Statistically verified edge:** Cells under KEEP with ciLo > 0 and n >= 250 constitute the true positive-expectancy core of the SatMaps tactical setups under house execution rules (P1-P7 x E1-E3).
- **Regime dependency:** Noticeable edge divergence across BULL vs CHOP vs BEAR validates the necessity of the regime filter (Grok/SatMaps §4).
- **Owner Gate:** No automated UI changes or gate flips occur without owner sign-off per PART D §5.

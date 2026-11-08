# Edge Table V2 — 16-Year Outcome Study (Post-Fix)

Attribution-ID: attr-satmaps-engine-partd-20260926-001

- **Configuration:** #7 (append-only counter)
- **Keep Rule (master spec §4.6 / §11.1):** Validation mean Net R with two-sided 90% block-bootstrap CI (by calendar month) lower bound > 0 AND n_episodes >= 250.
- **Split:** Frozen discovery (2010-06-10 → 2019-12-31, 2,333 sessions) vs Validation (2020-01-01 → cutoff 2026-09-18, 1,598 sessions).
- **Simulation Spine:** Deduplicated 16-year signal tape (`history/signals_16y.parquet`, 4,140,828 signals scanned, 3,087,035 dropped via 10-session episode cooldown, 1,053,793 simulated across E1–E3 × P1–P7).
- **Regime Source:** Read-only join of `regime_fc` from `history/regime_16y.parquet` on signal date session.
- **Total Validation Trades:** 2,971,234 filled trades across 630 distinct family × regime × style × policy cells.

---

## 1. Summary of Main Cells (Family × Regime × Style × Policy)

- **KEEP (Statistically Confirmed Edge):** **74** cells
- **REJECT (Measured, No Edge):** **458** cells
- **INSUFFICIENT (Under 250 validation episodes):** **98** cells

### KEEP — Validation ciLo > 0 (n >= 250)

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| HVC_RECLAIM | BEAR | E2 | P6 | 285 | +0.7349 | [+0.256, +1.313] | 51.9% | **KEEP** |
| EP | BEAR | E2 | P6 | 643 | +0.6561 | [+0.302, +1.001] | 48.1% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P6 | 2,222 | +0.6541 | [+0.280, +1.051] | 48.4% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P6 | 856 | +0.5485 | [+0.278, +0.795] | 58.3% | **KEEP** |
| EP | BEAR | E2 | P4 | 646 | +0.5406 | [+0.111, +1.016] | 32.4% | **KEEP** |
| EP | BEAR | E2 | P2 | 645 | +0.5335 | [+0.110, +1.001] | 31.5% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P6 | 1,486 | +0.5092 | [+0.225, +0.846] | 41.1% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P2 | 286 | +0.5047 | [+0.145, +0.906] | 37.8% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P6 | 2,227 | +0.4784 | [+0.322, +0.622] | 54.9% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P6 | 416 | +0.4603 | [+0.254, +0.676] | 50.7% | **KEEP** |
| FLAT_BASE_CHEAT | BEAR | E1 | P6 | 2,344 | +0.4278 | [+0.023, +1.049] | 48.3% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P4 | 287 | +0.4234 | [+0.090, +0.818] | 43.6% | **KEEP** |
| EP | BEAR | E2 | P5 | 646 | +0.3937 | [+0.085, +0.731] | 37.6% | **KEEP** |
| EP | BEAR | E2 | P3 | 645 | +0.3909 | [+0.083, +0.724] | 36.9% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P2 | 2,238 | +0.3904 | [+0.217, +0.583] | 40.1% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P3 | 286 | +0.3733 | [+0.118, +0.641] | 38.5% | **KEEP** |
| EP | CHOP | E2 | P6 | 1,008 | +0.3491 | [+0.109, +0.608] | 46.5% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P6 | 512 | +0.3482 | [+0.130, +0.580] | 53.5% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P1 | 2,219 | +0.3326 | [+0.117, +0.559] | 44.9% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P3 | 2,238 | +0.3236 | [+0.192, +0.463] | 41.8% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P5 | 287 | +0.3100 | [+0.075, +0.580] | 44.3% | **KEEP** |
| EP | BULL | E2 | P6 | 2,276 | +0.3040 | [+0.120, +0.474] | 45.4% | **KEEP** |
| EP | BEAR | E2 | P1 | 644 | +0.2981 | [+0.077, +0.525] | 40.1% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 8,151 | +0.2680 | [+0.064, +0.504] | 56.3% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P4 | 2,244 | +0.2503 | [+0.153, +0.357] | 46.9% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P4 | 2,233 | +0.2457 | [+0.085, +0.465] | 50.2% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P2 | 895 | +0.2446 | [+0.099, +0.384] | 38.8% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P2 | 2,233 | +0.2443 | [+0.084, +0.466] | 49.7% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P6 | 1,514 | +0.2273 | [+0.019, +0.474] | 40.5% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P2 | 513 | +0.2252 | [+0.063, +0.391] | 38.4% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P5 | 2,244 | +0.2229 | [+0.147, +0.300] | 48.5% | **KEEP** |
| EP | BULL | E2 | P4 | 2,277 | +0.2208 | [+0.061, +0.370] | 29.8% | **KEEP** |
| EP | CHOP | E2 | P4 | 1,029 | +0.2206 | [+0.048, +0.414] | 31.7% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P4 | 513 | +0.2101 | [+0.074, +0.352] | 40.2% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P3 | 895 | +0.2077 | [+0.090, +0.321] | 39.1% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P1 | 285 | +0.2061 | [+0.041, +0.378] | 48.4% | **KEEP** |
| EP | BULL | E2 | P2 | 2,277 | +0.2053 | [+0.030, +0.369] | 29.3% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P3 | 513 | +0.2004 | [+0.064, +0.346] | 39.4% | **KEEP** |
| EP | CHOP | E2 | P2 | 1,024 | +0.1997 | [+0.015, +0.399] | 31.0% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P5 | 2,233 | +0.1986 | [+0.074, +0.359] | 51.3% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P4 | 1,539 | +0.1986 | [+0.070, +0.351] | 45.0% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P2 | 1,539 | +0.1982 | [+0.069, +0.353] | 44.7% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P3 | 2,233 | +0.1976 | [+0.072, +0.357] | 50.8% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P4 | 907 | +0.1932 | [+0.091, +0.297] | 43.6% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P1 | 900 | +0.1919 | [+0.076, +0.304] | 48.1% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P2 | 1,489 | +0.1905 | [+0.056, +0.352] | 43.6% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P1 | 512 | +0.1901 | [+0.049, +0.339] | 46.1% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P4 | 1,489 | +0.1899 | [+0.055, +0.351] | 43.9% | **KEEP** |
| EP | CHOP | E2 | P1 | 1,028 | +0.1886 | [+0.005, +0.373] | 39.3% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 21,186 | +0.1874 | [+0.082, +0.298] | 52.2% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P1 | 2,239 | +0.1856 | [+0.100, +0.265] | 47.7% | **KEEP** |
| EP | CHOP | E2 | P5 | 1,029 | +0.1839 | [+0.053, +0.327] | 38.2% | **KEEP** |
| EP | BULL | E2 | P5 | 2,277 | +0.1834 | [+0.061, +0.297] | 37.2% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P5 | 513 | +0.1799 | [+0.065, +0.301] | 41.1% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E1 | P6 | 3,952 | +0.1719 | [+0.026, +0.317] | 51.8% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P5 | 907 | +0.1706 | [+0.087, +0.254] | 43.9% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 9,411 | +0.1705 | [+0.057, +0.274] | 53.0% | **KEEP** |
| EP | BULL | E2 | P3 | 2,277 | +0.1700 | [+0.033, +0.298] | 37.2% | **KEEP** |
| EP | CHOP | E2 | P3 | 1,024 | +0.1653 | [+0.022, +0.318] | 37.7% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P7 | 2,241 | +0.1622 | [+0.084, +0.233] | 50.2% | **KEEP** |
| EP | BULL | E2 | P1 | 2,278 | +0.1613 | [+0.038, +0.275] | 39.2% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P5 | 1,539 | +0.1587 | [+0.054, +0.284] | 46.5% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P3 | 1,539 | +0.1582 | [+0.053, +0.284] | 46.3% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 5,176 | +0.1545 | [+0.042, +0.263] | 51.8% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P7 | 902 | +0.1472 | [+0.059, +0.237] | 50.2% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P7 | 512 | +0.1431 | [+0.026, +0.262] | 48.2% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 12,135 | +0.1348 | [+0.018, +0.242] | 50.0% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 13,515 | +0.1305 | [+0.032, +0.231] | 52.0% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P3 | 1,489 | +0.1215 | [+0.017, +0.246] | 45.1% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P5 | 1,489 | +0.1214 | [+0.019, +0.246] | 45.3% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 29,144 | +0.1208 | [+0.017, +0.216] | 51.5% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P7 | 2,228 | +0.0990 | [+0.009, +0.205] | 52.7% | **KEEP** |
| EP | BEAR | E2 | P7 | 645 | +0.0963 | [+0.002, +0.185] | 50.1% | **KEEP** |
| EP | BULL | E2 | P7 | 2,279 | +0.0847 | [+0.015, +0.145] | 49.1% | **KEEP** |


### Top 25 REJECT Cells (Highest Mean Net R that failed ciLo > 0)

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| FLAT_BASE_CHEAT | BEAR | E1 | P2 | 2,360 | +0.4144 | [-0.009, +1.037] | 30.5% | **REJECT** |
| FLAT_BASE_CHEAT | BEAR | E1 | P3 | 2,360 | +0.2550 | [-0.029, +0.672] | 30.6% | **REJECT** |
| BASE_ON_BASE | BEAR | E1 | P2 | 5,872 | +0.1959 | [-0.040, +0.550] | 30.2% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P6 | 551 | +0.1865 | [-0.181, +0.489] | 54.8% | **REJECT** |
| BASE_ON_BASE | BEAR | E1 | P6 | 5,849 | +0.1843 | [-0.065, +0.548] | 46.1% | **REJECT** |
| BASE_ON_BASE | BEAR | E2 | P2 | 416 | +0.1513 | [-0.025, +0.329] | 37.5% | **REJECT** |
| UNDERCUT_RALLY | BULL | E2 | P1 | 1,488 | +0.1477 | [-0.069, +0.413] | 35.4% | **REJECT** |
| FLAT_BASE_CHEAT | CHOP | E3 | P6 | 1,949 | +0.1403 | [-0.005, +0.285] | 52.1% | **REJECT** |
| BASE_ON_BASE | BEAR | E2 | P3 | 416 | +0.1327 | [-0.020, +0.286] | 38.7% | **REJECT** |
| SQUEEZE | BEAR | E1 | P2 | 1,497 | +0.1073 | [-0.101, +0.360] | 27.7% | **REJECT** |
| IPO | BULL | E3 | P6 | 853 | +0.1068 | [-0.004, +0.238] | 52.1% | **REJECT** |
| HVC_RECLAIM | BEAR | E2 | P7 | 287 | +0.1038 | [-0.014, +0.215] | 50.5% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P2 | 570 | +0.0990 | [-0.035, +0.229] | 34.6% | **REJECT** |
| BASE_ON_BASE | BEAR | E1 | P3 | 5,872 | +0.0979 | [-0.071, +0.336] | 30.5% | **REJECT** |
| UNDERCUT_RALLY | CHOP | E2 | P1 | 1,534 | +0.0927 | [-0.084, +0.292] | 35.3% | **REJECT** |
| FLAT_BASE_CHEAT | BEAR | E1 | P4 | 2,383 | +0.0893 | [-0.088, +0.388] | 36.3% | **REJECT** |
| SQUEEZE | BULL | E1 | P6 | 7,608 | +0.0881 | [-0.024, +0.200] | 47.6% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P3 | 570 | +0.0797 | [-0.041, +0.193] | 35.6% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P4 | 575 | +0.0769 | [-0.029, +0.173] | 43.8% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P1 | 573 | +0.0736 | [-0.059, +0.197] | 45.4% | **REJECT** |
| EP | CHOP | E2 | P7 | 1,031 | +0.0705 | [-0.006, +0.143] | 48.1% | **REJECT** |
| BASE_ON_BASE | BEAR | E2 | P5 | 418 | +0.0688 | [-0.073, +0.232] | 47.1% | **REJECT** |
| IPO | BULL | E1 | P6 | 1,731 | +0.0680 | [-0.029, +0.167] | 50.1% | **REJECT** |
| BASE_ON_BASE | BEAR | E2 | P4 | 418 | +0.0680 | [-0.094, +0.254] | 45.9% | **REJECT** |
| BASE_ON_BASE | BEAR | E1 | P4 | 5,912 | +0.0665 | [-0.128, +0.403] | 34.4% | **REJECT** |


### INSUFFICIENT Cells (< 250 episodes)

Total insufficient cells: 98.

---

## 2. Subset: High Relative Strength (rs63_pctile >= 90)

Total trades in subset: 411,309.
KEEP cells: 39, REJECT: 332, INSUFFICIENT: 259.

### Top rs63_pctile >= 90 Cells

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| EP | BULL | E2 | P6 | 645 | +0.5471 | [+0.188, +0.937] | 44.2% | **KEEP** |
| EP | CHOP | E2 | P6 | 304 | +0.5255 | [+0.128, +1.005] | 46.1% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P6 | 312 | +0.4901 | [+0.233, +0.745] | 58.0% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P6 | 312 | +0.3885 | [+0.223, +0.564] | 53.2% | **KEEP** |
| EP | CHOP | E2 | P1 | 312 | +0.3818 | [+0.023, +0.799] | 37.2% | **KEEP** |
| EP | BULL | E2 | P4 | 644 | +0.3671 | [+0.055, +0.710] | 29.7% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 2,412 | +0.3453 | [+0.091, +0.702] | 52.5% | **KEEP** |
| EP | BULL | E2 | P2 | 644 | +0.3434 | [+0.026, +0.686] | 30.4% | **KEEP** |
| EP | CHOP | E2 | P2 | 311 | +0.3350 | [+0.032, +0.679] | 32.2% | **KEEP** |
| EP | CHOP | E2 | P4 | 314 | +0.3296 | [+0.034, +0.675] | 30.6% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P6 | 618 | +0.3100 | [+0.154, +0.446] | 53.4% | **KEEP** |
| EP | BULL | E2 | P5 | 644 | +0.2849 | [+0.047, +0.538] | 39.0% | **KEEP** |
| EP | CHOP | E2 | P3 | 311 | +0.2803 | [+0.058, +0.525] | 41.5% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P2 | 326 | +0.2750 | [+0.105, +0.464] | 40.8% | **KEEP** |
| EP | CHOP | E2 | P5 | 314 | +0.2740 | [+0.058, +0.523] | 39.5% | **KEEP** |
| EP | BULL | E2 | P3 | 644 | +0.2653 | [+0.022, +0.526] | 40.4% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P2 | 313 | +0.2487 | [+0.103, +0.413] | 40.9% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P2 | 618 | +0.2408 | [+0.098, +0.373] | 40.0% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P3 | 326 | +0.2396 | [+0.105, +0.385] | 41.7% | **KEEP** |
| EP | BULL | E2 | P1 | 645 | +0.2352 | [+0.022, +0.451] | 38.0% | **KEEP** |


---

## 3. Subset: Liquid Names (ADTV >= ₹5 Cr)

Total trades in subset: 1,270,085.
KEEP cells: 15, REJECT: 412, INSUFFICIENT: 182.

### Top ADTV >= ₹5 Cr Cells

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| EP | BULL | E2 | P1 | 298 | +0.4729 | [+0.258, +0.678] | 48.3% | **KEEP** |
| EP | BULL | E2 | P6 | 298 | +0.4184 | [+0.205, +0.644] | 52.3% | **KEEP** |
| EP | BULL | E2 | P2 | 298 | +0.3759 | [+0.114, +0.643] | 36.9% | **KEEP** |
| EP | BULL | E2 | P4 | 298 | +0.3746 | [+0.123, +0.643] | 37.6% | **KEEP** |
| EP | BULL | E2 | P3 | 298 | +0.3525 | [+0.141, +0.569] | 43.6% | **KEEP** |
| EP | BULL | E2 | P5 | 298 | +0.3419 | [+0.135, +0.563] | 43.3% | **KEEP** |
| EP | BULL | E2 | P7 | 298 | +0.3001 | [+0.161, +0.431] | 55.0% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 4,667 | +0.1996 | [+0.106, +0.284] | 56.7% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 2,201 | +0.1896 | [+0.102, +0.268] | 56.6% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 6,047 | +0.1825 | [+0.081, +0.275] | 53.8% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 3,425 | +0.1632 | [+0.064, +0.257] | 53.1% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 13,477 | +0.1609 | [+0.064, +0.250] | 52.8% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 7,737 | +0.1543 | [+0.053, +0.246] | 52.8% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 4,425 | +0.1450 | [+0.028, +0.243] | 50.4% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 1,935 | +0.1289 | [+0.036, +0.217] | 50.2% | **KEEP** |
| SQUEEZE | BULL | E1 | P6 | 3,765 | +0.1022 | [-0.029, +0.235] | 49.2% | **REJECT** |
| EP | BULL | E3 | P6 | 2,081 | +0.1007 | [-0.013, +0.215] | 49.2% | **REJECT** |
| MA_PULLBACK | BEAR | E2 | P6 | 703 | +0.0810 | [-0.095, +0.259] | 45.5% | **REJECT** |
| FLAT_BASE_CHEAT | CHOP | E3 | P6 | 1,170 | +0.0661 | [-0.066, +0.204] | 50.5% | **REJECT** |
| FLAT_BASE_CHEAT | CHOP | E1 | P6 | 2,311 | +0.0524 | [-0.082, +0.186] | 50.9% | **REJECT** |


---

## 4. Subset: Liquidity Buckets (Master Spec §11.3 Pillar C)

### Bucket ₹0.5–2 Cr (Small/Microcap illiquid) (n = 476,120)
- KEEP: 21 · Measured cells: 616
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| UNDERCUT_RALLY | BEAR | E2 | P6 | 288 | +0.4141 | [+0.133, +0.695] | 56.6% | **KEEP** |
| EP | BULL | E2 | P6 | 556 | +0.3508 | [+0.098, +0.618] | 45.9% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P1 | 286 | +0.3137 | [+0.029, +0.620] | 48.6% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P4 | 289 | +0.2891 | [+0.171, +0.421] | 60.9% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P5 | 289 | +0.2873 | [+0.177, +0.408] | 62.3% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P2 | 289 | +0.2847 | [+0.167, +0.414] | 60.9% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P3 | 289 | +0.2829 | [+0.171, +0.401] | 62.3% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P7 | 288 | +0.2746 | [+0.113, +0.431] | 58.3% | **KEEP** |
| EP | BULL | E2 | P1 | 556 | +0.2474 | [+0.050, +0.453] | 41.4% | **KEEP** |
| EP | BULL | E2 | P4 | 555 | +0.2233 | [+0.037, +0.443] | 31.0% | **KEEP** |


### Bucket ₹2–5 Cr (Lower midcap) (n = 380,475)
- KEEP: 4 · Measured cells: 623
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 942 | +0.2200 | [+0.061, +0.364] | 54.4% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 428 | +0.1754 | [+0.021, +0.319] | 54.9% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 2,999 | +0.1582 | [+0.028, +0.281] | 52.2% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 3,793 | +0.1270 | [+0.000, +0.246] | 51.8% | **KEEP** |


### Bucket ₹5–10 Cr (Liquid midcap) (n = 302,746)
- KEEP: 6 · Measured cells: 602
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 884 | +0.1926 | [+0.081, +0.293] | 56.2% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 397 | +0.1904 | [+0.067, +0.306] | 54.9% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 1,386 | +0.1900 | [+0.066, +0.314] | 52.9% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 1,186 | +0.1604 | [+0.008, +0.299] | 51.1% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 3,215 | +0.1391 | [+0.020, +0.242] | 51.0% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 2,297 | +0.1250 | [+0.002, +0.237] | 51.5% | **KEEP** |


### Bucket ₹10–50 Cr (Large/Midcap liquid) (n = 536,501)
- KEEP: 8 · Measured cells: 609
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 797 | +0.2398 | [+0.144, +0.335] | 57.8% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 1,734 | +0.2206 | [+0.117, +0.334] | 57.0% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 2,423 | +0.1794 | [+0.061, +0.293] | 53.9% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 1,482 | +0.1695 | [+0.063, +0.281] | 52.8% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 5,554 | +0.1640 | [+0.054, +0.277] | 52.7% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 1,815 | +0.1625 | [+0.046, +0.278] | 50.5% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 3,465 | +0.1555 | [+0.059, +0.252] | 52.8% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 800 | +0.1432 | [+0.027, +0.258] | 50.7% | **KEEP** |


### Bucket ₹50+ Cr (Mega/Large cap highly liquid) (n = 430,838)
- KEEP: 8 · Measured cells: 581
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| HVC_RECLAIM | BULL | E3 | P6 | 959 | +0.1888 | [+0.083, +0.286] | 54.3% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 1,975 | +0.1863 | [+0.071, +0.289] | 54.3% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 2,049 | +0.1848 | [+0.087, +0.282] | 56.6% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 2,238 | +0.1813 | [+0.079, +0.282] | 54.4% | **KEEP** |
| EP | BULL | E3 | P6 | 530 | +0.1759 | [+0.028, +0.318] | 50.6% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 4,708 | +0.1722 | [+0.070, +0.266] | 54.2% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 1,007 | +0.1495 | [+0.048, +0.250] | 56.2% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 660 | +0.1286 | [+0.016, +0.244] | 50.6% | **KEEP** |


---

## 5. Aggregated Family × Regime Leadership (Validation)

| family | regime | n trades | mean Net R | 90% Block-CI | hit rate |
|---|---|---:|---:|---:|---:|
| FLAT_BASE_CHEAT | BEAR | 24,660 | +0.0849 | [-0.055, +0.313] | 38.0% |
| FLAT_BASE_CHEAT | CHOP | 44,661 | +0.0057 | [-0.044, +0.056] | 39.1% |
| BASE_ON_BASE | BEAR | 63,210 | +0.0037 | [-0.103, +0.146] | 36.9% |
| MA_RECLAIM | BULL | 125,092 | +0.0025 | [-0.063, +0.057] | 37.6% |
| IPO | BULL | 19,271 | +0.0009 | [-0.055, +0.062] | 39.4% |
| HVC_RECLAIM | BULL | 224,211 | -0.0092 | [-0.077, +0.049] | 38.6% |
| BASE_ON_BASE | BULL | 315,764 | -0.0268 | [-0.075, +0.022] | 38.4% |
| SQUEEZE | BULL | 76,751 | -0.0335 | [-0.091, +0.028] | 35.7% |
| SQUEEZE | CHOP | 32,423 | -0.0405 | [-0.115, +0.054] | 34.1% |
| BASE_ON_BASE | CHOP | 126,973 | -0.0467 | [-0.100, +0.010] | 37.2% |
| HVC_RECLAIM | CHOP | 114,281 | -0.0474 | [-0.109, +0.015] | 37.0% |
| MA_RECLAIM | BEAR | 34,295 | -0.0618 | [-0.137, +0.020] | 37.6% |
| IPO | CHOP | 13,189 | -0.0745 | [-0.141, -0.008] | 35.3% |
| MA_RECLAIM | CHOP | 57,514 | -0.0754 | [-0.137, -0.013] | 35.5% |
| EP | CHOP | 58,980 | -0.0792 | [-0.149, -0.006] | 35.0% |
| HVC_RECLAIM | BEAR | 68,502 | -0.0807 | [-0.138, -0.017] | 35.5% |
| EP | BULL | 117,536 | -0.0839 | [-0.144, -0.031] | 34.2% |
| SQUEEZE | BEAR | 15,223 | -0.0844 | [-0.198, +0.048] | 34.3% |
| EP | BEAR | 42,081 | -0.0914 | [-0.168, -0.002] | 33.4% |
| IPO | BEAR | 8,232 | -0.1104 | [-0.194, -0.028] | 35.7% |
| FLAT_BASE_CHEAT | BULL | 85,472 | -0.1170 | [-0.424, +0.087] | 40.6% |
| UNDERCUT_RALLY | BEAR | 349,558 | -0.2418 | [-0.324, -0.145] | 30.7% |
| MA_PULLBACK | BULL | 283,185 | -0.2422 | [-0.324, -0.163] | 27.4% |
| MA_PULLBACK | BEAR | 105,547 | -0.2488 | [-0.352, -0.142] | 29.2% |
| UNDERCUT_RALLY | BULL | 164,447 | -0.2611 | [-0.344, -0.176] | 27.7% |
| AVWAP_PP | BEAR | 8,996 | -0.3076 | [-0.402, -0.209] | 27.1% |
| MA_PULLBACK | CHOP | 168,011 | -0.3169 | [-0.398, -0.233] | 25.6% |
| UNDERCUT_RALLY | CHOP | 188,567 | -0.3654 | [-0.434, -0.289] | 25.0% |
| AVWAP_PP | BULL | 22,112 | -1.4111 | [-3.948, -0.079] | 29.3% |
| AVWAP_PP | CHOP | 12,490 | -1.6771 | [-4.801, -0.097] | 28.7% |

---

## 6. What this licenses and next steps

- **Statistically verified edge:** Cells under KEEP with ciLo > 0 and n >= 250 constitute the true positive-expectancy core of the SatMaps tactical setups under house execution rules (P1-P7 x E1-E3).
- **Regime dependency:** Noticeable edge divergence across BULL vs CHOP vs BEAR validates the necessity of the regime filter (Grok/SatMaps §4).
- **Owner Gate:** No automated UI changes or gate flips occur without owner sign-off per PART D §5.

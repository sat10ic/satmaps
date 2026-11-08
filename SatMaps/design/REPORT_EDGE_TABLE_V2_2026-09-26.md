# Edge Table V2 — 16-Year Outcome Study (Post-Fix)

Attribution-ID: attr-satmaps-engine-partd-20260926-001

- **Configuration:** #4 (append-only counter)
- **Keep Rule (master spec §4.6 / §11.1):** Validation mean Net R with two-sided 90% block-bootstrap CI (by calendar month) lower bound > 0 AND n_episodes >= 250.
- **Split:** Frozen discovery (2010-06-10 → 2019-12-31, 2,343 sessions) vs Validation (2020-01-01 → cutoff 2026-09-18, 1,598 sessions).
- **Simulation Spine:** Deduplicated 16-year signal tape (`history/signals_16y.parquet`, 4,140,828 signals scanned, 3,087,035 dropped via 10-session episode cooldown, 1,053,793 simulated across E1–E3 × P1–P7).
- **Regime Source:** Read-only join of `regime_fc` from `history/regime_16y.parquet` on signal date session.
- **Total Validation Trades:** 2,976,058 filled trades across 630 distinct family × regime × style × policy cells.

---

## 1. Summary of Main Cells (Family × Regime × Style × Policy)

- **KEEP (Statistically Confirmed Edge):** **64** cells
- **REJECT (Measured, No Edge):** **468** cells
- **INSUFFICIENT (Under 250 validation episodes):** **98** cells

### KEEP — Validation ciLo > 0 (n >= 250)

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| BASE_ON_BASE | BEAR | E2 | P6 | 418 | +56.0553 | [+0.357, +145.553] | 51.0% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P2 | 417 | +49.5588 | [+0.053, +128.291] | 37.6% | **KEEP** |
| EP | BEAR | E2 | P6 | 645 | +36.7032 | [+0.432, +98.038] | 48.2% | **KEEP** |
| BASE_ON_BASE | BEAR | E2 | P3 | 417 | +32.9582 | [+0.045, +85.252] | 38.8% | **KEEP** |
| EP | BEAR | E2 | P2 | 647 | +32.3855 | [+0.239, +86.397] | 31.7% | **KEEP** |
| EP | BEAR | E2 | P4 | 648 | +32.3435 | [+0.257, +86.251] | 32.6% | **KEEP** |
| EP | BEAR | E2 | P3 | 647 | +21.5536 | [+0.183, +57.447] | 37.1% | **KEEP** |
| EP | BEAR | E2 | P5 | 648 | +21.5237 | [+0.195, +57.337] | 37.8% | **KEEP** |
| EP | BEAR | E2 | P1 | 646 | +10.4026 | [+0.168, +27.533] | 40.2% | **KEEP** |
| EP | CHOP | E2 | P1 | 1,035 | +0.9175 | [+0.065, +1.888] | 39.3% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P6 | 286 | +0.7282 | [+0.251, +1.303] | 51.7% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P6 | 2,223 | +0.6538 | [+0.282, +1.053] | 48.4% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P6 | 857 | +0.5516 | [+0.287, +0.791] | 58.3% | **KEEP** |
| FLAT_BASE_CHEAT | BEAR | E1 | P6 | 2,369 | +0.5490 | [+0.093, +1.220] | 48.6% | **KEEP** |
| FLAT_BASE_CHEAT | BEAR | E1 | P2 | 2,385 | +0.5276 | [+0.048, +1.192] | 31.0% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P6 | 1,488 | +0.5097 | [+0.226, +0.847] | 41.1% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P2 | 287 | +0.4988 | [+0.142, +0.893] | 37.6% | **KEEP** |
| EP | BULL | E2 | P6 | 2,282 | +0.4642 | [+0.214, +0.719] | 45.5% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P4 | 288 | +0.4178 | [+0.086, +0.815] | 43.4% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P3 | 287 | +0.3679 | [+0.113, +0.632] | 38.3% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P6 | 512 | +0.3482 | [+0.130, +0.580] | 53.5% | **KEEP** |
| FLAT_BASE_CHEAT | BEAR | E1 | P3 | 2,385 | +0.3350 | [+0.013, +0.788] | 31.2% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P1 | 2,220 | +0.3333 | [+0.120, +0.556] | 44.9% | **KEEP** |
| BASE_ON_BASE | BEAR | E1 | P2 | 5,906 | +0.3227 | [+0.059, +0.715] | 30.4% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P5 | 288 | +0.3048 | [+0.071, +0.572] | 44.1% | **KEEP** |
| BASE_ON_BASE | BEAR | E1 | P6 | 5,884 | +0.2972 | [+0.030, +0.694] | 46.3% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 8,169 | +0.2796 | [+0.077, +0.514] | 56.3% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P2 | 896 | +0.2462 | [+0.104, +0.389] | 38.8% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P4 | 2,234 | +0.2455 | [+0.084, +0.465] | 50.1% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P2 | 2,234 | +0.2441 | [+0.083, +0.462] | 49.6% | **KEEP** |
| EP | BULL | E2 | P4 | 2,283 | +0.2307 | [+0.050, +0.408] | 29.8% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P6 | 1,515 | +0.2272 | [+0.019, +0.474] | 40.5% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P2 | 513 | +0.2252 | [+0.063, +0.391] | 38.4% | **KEEP** |
| EP | BULL | E2 | P2 | 2,283 | +0.2152 | [+0.020, +0.405] | 29.4% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P4 | 513 | +0.2101 | [+0.074, +0.352] | 40.2% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P3 | 896 | +0.2094 | [+0.091, +0.322] | 39.2% | **KEEP** |
| HVC_RECLAIM | BEAR | E2 | P1 | 286 | +0.2013 | [+0.039, +0.367] | 48.3% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P3 | 513 | +0.2004 | [+0.064, +0.346] | 39.4% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P4 | 1,540 | +0.1989 | [+0.071, +0.351] | 45.0% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P2 | 1,540 | +0.1986 | [+0.069, +0.353] | 44.7% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P5 | 2,234 | +0.1984 | [+0.072, +0.366] | 51.3% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P3 | 2,234 | +0.1973 | [+0.071, +0.364] | 50.8% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P4 | 908 | +0.1948 | [+0.091, +0.302] | 43.6% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P1 | 901 | +0.1944 | [+0.082, +0.307] | 48.2% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P4 | 1,491 | +0.1911 | [+0.055, +0.352] | 43.9% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P2 | 1,491 | +0.1908 | [+0.055, +0.353] | 43.6% | **KEEP** |
| FLAT_BASE_CHEAT | CHOP | E1 | P6 | 3,957 | +0.1904 | [+0.041, +0.342] | 51.8% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P1 | 512 | +0.1901 | [+0.049, +0.339] | 46.1% | **KEEP** |
| EP | BULL | E2 | P5 | 2,283 | +0.1850 | [+0.049, +0.316] | 37.3% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P5 | 513 | +0.1799 | [+0.065, +0.301] | 41.1% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P5 | 908 | +0.1723 | [+0.087, +0.256] | 43.9% | **KEEP** |
| EP | BULL | E2 | P3 | 2,283 | +0.1716 | [+0.020, +0.311] | 37.2% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 9,411 | +0.1705 | [+0.057, +0.274] | 53.0% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P5 | 1,540 | +0.1591 | [+0.055, +0.284] | 46.6% | **KEEP** |
| UNDERCUT_RALLY | CHOP | E2 | P3 | 1,540 | +0.1586 | [+0.054, +0.284] | 46.3% | **KEEP** |
| EP | BULL | E2 | P1 | 2,284 | +0.1568 | [+0.021, +0.285] | 39.3% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 5,176 | +0.1545 | [+0.042, +0.263] | 51.8% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P7 | 903 | +0.1485 | [+0.062, +0.237] | 50.3% | **KEEP** |
| MA_RECLAIM | BULL | E2 | P7 | 512 | +0.1431 | [+0.026, +0.262] | 48.2% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 12,135 | +0.1348 | [+0.018, +0.242] | 50.0% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P5 | 1,491 | +0.1227 | [+0.019, +0.248] | 45.4% | **KEEP** |
| UNDERCUT_RALLY | BULL | E2 | P3 | 1,491 | +0.1218 | [+0.016, +0.248] | 45.1% | **KEEP** |
| IPO | BULL | E3 | P6 | 922 | +0.1046 | [+0.003, +0.225] | 51.7% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P7 | 2,229 | +0.0995 | [+0.008, +0.206] | 52.8% | **KEEP** |


### Top 25 REJECT Cells (Highest Mean Net R that failed ciLo > 0)

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| BASE_ON_BASE | BEAR | E2 | P4 | 420 | +49.1222 | [-0.041, +127.625] | 46.0% | **REJECT** |
| BASE_ON_BASE | BEAR | E2 | P5 | 420 | +32.6594 | [-0.029, +84.792] | 47.1% | **REJECT** |
| BASE_ON_BASE | BEAR | E2 | P1 | 419 | +15.6067 | [-0.055, +40.550] | 44.6% | **REJECT** |
| EP | CHOP | E2 | P6 | 1,015 | +0.3119 | [-0.799, +1.158] | 46.7% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P6 | 552 | +0.1920 | [-0.158, +0.496] | 54.9% | **REJECT** |
| BASE_ON_BASE | BEAR | E1 | P3 | 5,906 | +0.1825 | [-0.003, +0.446] | 30.7% | **REJECT** |
| UNDERCUT_RALLY | BULL | E2 | P1 | 1,490 | +0.1490 | [-0.069, +0.415] | 35.4% | **REJECT** |
| SQUEEZE | BEAR | E1 | P2 | 1,500 | +0.1438 | [-0.065, +0.407] | 27.9% | **REJECT** |
| FLAT_BASE_CHEAT | CHOP | E3 | P6 | 1,949 | +0.1403 | [-0.005, +0.285] | 52.1% | **REJECT** |
| BASE_ON_BASE | BEAR | E1 | P4 | 5,948 | +0.1269 | [-0.091, +0.467] | 34.4% | **REJECT** |
| FLAT_BASE_CHEAT | BEAR | E1 | P4 | 2,409 | +0.1232 | [-0.073, +0.421] | 36.3% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P2 | 571 | +0.1017 | [-0.030, +0.225] | 34.7% | **REJECT** |
| BASE_ON_BASE | BULL | E3 | P6 | 13,536 | +0.1009 | [-0.005, +0.206] | 51.9% | **REJECT** |
| HVC_RECLAIM | BEAR | E2 | P7 | 288 | +0.0994 | [-0.020, +0.210] | 50.3% | **REJECT** |
| UNDERCUT_RALLY | CHOP | E2 | P1 | 1,535 | +0.0929 | [-0.083, +0.292] | 35.4% | **REJECT** |
| HVC_RECLAIM | BULL | E1 | P6 | 21,188 | +0.0918 | [-0.089, +0.244] | 52.2% | **REJECT** |
| SQUEEZE | BULL | E1 | P6 | 7,608 | +0.0881 | [-0.024, +0.200] | 47.6% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P3 | 571 | +0.0825 | [-0.035, +0.191] | 35.7% | **REJECT** |
| SQUEEZE | BEAR | E1 | P6 | 1,498 | +0.0814 | [-0.182, +0.436] | 42.3% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P4 | 576 | +0.0795 | [-0.022, +0.174] | 43.9% | **REJECT** |
| BASE_ON_BASE | BULL | E1 | P6 | 29,188 | +0.0788 | [-0.040, +0.187] | 51.5% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P1 | 574 | +0.0777 | [-0.047, +0.202] | 45.5% | **REJECT** |
| FLAT_BASE_CHEAT | CHOP | E1 | P2 | 4,311 | +0.0716 | [-0.002, +0.161] | 31.2% | **REJECT** |
| EP | BULL | E2 | P7 | 2,285 | +0.0704 | [-0.001, +0.131] | 49.2% | **REJECT** |
| HVC_RECLAIM | CHOP | E2 | P5 | 576 | +0.0663 | [-0.022, +0.147] | 44.8% | **REJECT** |


### INSUFFICIENT Cells (< 250 episodes)

Total insufficient cells: 98.

---

## 2. Subset: High Relative Strength (rs63_pctile >= 90)

Total trades in subset: 411,904.
KEEP cells: 27, REJECT: 344, INSUFFICIENT: 259.

### Top rs63_pctile >= 90 Cells

| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| EP | BULL | E2 | P6 | 649 | +0.9228 | [+0.318, +1.624] | 44.4% | **KEEP** |
| BASE_ON_BASE | BULL | E2 | P6 | 621 | +0.6988 | [+0.191, +1.447] | 53.5% | **KEEP** |
| EP | CHOP | E2 | P6 | 305 | +0.6119 | [+0.190, +1.119] | 46.2% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P6 | 312 | +0.4901 | [+0.233, +0.745] | 58.0% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P6 | 313 | +0.3886 | [+0.224, +0.564] | 53.4% | **KEEP** |
| EP | CHOP | E2 | P2 | 312 | +0.3790 | [+0.071, +0.742] | 32.4% | **KEEP** |
| EP | CHOP | E2 | P4 | 315 | +0.3731 | [+0.071, +0.726] | 30.8% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 2,412 | +0.3453 | [+0.091, +0.702] | 52.5% | **KEEP** |
| EP | CHOP | E2 | P3 | 312 | +0.3009 | [+0.074, +0.550] | 41.7% | **KEEP** |
| EP | CHOP | E2 | P5 | 315 | +0.2944 | [+0.076, +0.546] | 39.7% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P2 | 326 | +0.2750 | [+0.105, +0.464] | 40.8% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P2 | 314 | +0.2487 | [+0.104, +0.413] | 41.1% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P3 | 326 | +0.2396 | [+0.105, +0.385] | 41.7% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P3 | 314 | +0.2312 | [+0.111, +0.364] | 41.7% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 498 | +0.2200 | [+0.102, +0.332] | 53.4% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 945 | +0.2114 | [+0.107, +0.322] | 54.4% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P1 | 329 | +0.1979 | [+0.068, +0.323] | 48.3% | **KEEP** |
| BASE_ON_BASE | CHOP | E2 | P4 | 333 | +0.1973 | [+0.082, +0.343] | 48.0% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P5 | 314 | +0.1968 | [+0.118, +0.280] | 51.0% | **KEEP** |
| HVC_RECLAIM | BULL | E2 | P4 | 314 | +0.1919 | [+0.108, +0.288] | 50.3% | **KEEP** |


---

## 3. Subset: Liquid Names (ADTV >= ₹5 Cr)

Total trades in subset: 1,270,260.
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
| BASE_ON_BASE | BULL | E3 | P6 | 6,053 | +0.1769 | [+0.077, +0.269] | 53.8% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 3,425 | +0.1632 | [+0.064, +0.257] | 53.1% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 13,482 | +0.1597 | [+0.063, +0.249] | 52.8% | **KEEP** |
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

### Bucket ₹0.5–2 Cr (Small/Microcap illiquid) (n = 476,302)
- KEEP: 21 · Measured cells: 616
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| UNDERCUT_RALLY | BEAR | E2 | P6 | 288 | +0.4141 | [+0.133, +0.695] | 56.6% | **KEEP** |
| EP | BULL | E2 | P6 | 557 | +0.3498 | [+0.098, +0.615] | 45.8% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P1 | 286 | +0.3137 | [+0.029, +0.620] | 48.6% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P4 | 289 | +0.2891 | [+0.171, +0.421] | 60.9% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P5 | 289 | +0.2873 | [+0.177, +0.408] | 62.3% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P2 | 289 | +0.2847 | [+0.167, +0.414] | 60.9% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P3 | 289 | +0.2829 | [+0.171, +0.401] | 62.3% | **KEEP** |
| UNDERCUT_RALLY | BEAR | E2 | P7 | 288 | +0.2746 | [+0.113, +0.431] | 58.3% | **KEEP** |
| EP | BULL | E2 | P1 | 557 | +0.2445 | [+0.049, +0.446] | 41.3% | **KEEP** |
| EP | BULL | E2 | P4 | 556 | +0.2225 | [+0.037, +0.440] | 30.9% | **KEEP** |


### Bucket ₹2–5 Cr (Lower midcap) (n = 380,566)
- KEEP: 3 · Measured cells: 623
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 942 | +0.2200 | [+0.061, +0.364] | 54.4% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 428 | +0.1754 | [+0.021, +0.319] | 54.9% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 2,999 | +0.1582 | [+0.028, +0.281] | 52.2% | **KEEP** |


### Bucket ₹5–10 Cr (Liquid midcap) (n = 302,816)
- KEEP: 6 · Measured cells: 602
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 884 | +0.1926 | [+0.081, +0.293] | 56.2% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 397 | +0.1904 | [+0.067, +0.306] | 54.9% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 1,388 | +0.1828 | [+0.061, +0.309] | 52.8% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 1,186 | +0.1604 | [+0.008, +0.299] | 51.1% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 3,217 | +0.1371 | [+0.018, +0.239] | 50.9% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 2,297 | +0.1250 | [+0.002, +0.237] | 51.5% | **KEEP** |


### Bucket ₹10–50 Cr (Large/Midcap liquid) (n = 536,536)
- KEEP: 8 · Measured cells: 609
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 797 | +0.2398 | [+0.144, +0.335] | 57.8% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 1,734 | +0.2206 | [+0.117, +0.334] | 57.0% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 2,423 | +0.1794 | [+0.061, +0.293] | 53.9% | **KEEP** |
| HVC_RECLAIM | BULL | E3 | P6 | 1,482 | +0.1695 | [+0.063, +0.281] | 52.8% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 5,555 | +0.1632 | [+0.054, +0.275] | 52.7% | **KEEP** |
| MA_RECLAIM | BULL | E1 | P6 | 1,815 | +0.1625 | [+0.046, +0.278] | 50.5% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 3,465 | +0.1555 | [+0.059, +0.252] | 52.8% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 800 | +0.1432 | [+0.027, +0.258] | 50.7% | **KEEP** |


### Bucket ₹50+ Cr (Mega/Large cap highly liquid) (n = 430,908)
- KEEP: 8 · Measured cells: 581
| family | regime | style | pol | n val | mean Net R | 90% CI [lo, hi] | hit rate | verdict |
|---|---|---|---|---:|---:|---:|---:|:---:|
| HVC_RECLAIM | BULL | E3 | P6 | 959 | +0.1888 | [+0.083, +0.286] | 54.3% | **KEEP** |
| HVC_RECLAIM | BULL | E1 | P6 | 1,975 | +0.1863 | [+0.071, +0.289] | 54.3% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E1 | P6 | 2,049 | +0.1848 | [+0.087, +0.282] | 56.6% | **KEEP** |
| EP | BULL | E3 | P6 | 530 | +0.1759 | [+0.028, +0.318] | 50.6% | **KEEP** |
| BASE_ON_BASE | BULL | E1 | P6 | 4,710 | +0.1711 | [+0.069, +0.265] | 54.2% | **KEEP** |
| BASE_ON_BASE | BULL | E3 | P6 | 2,242 | +0.1705 | [+0.069, +0.271] | 54.3% | **KEEP** |
| FLAT_BASE_CHEAT | BULL | E3 | P6 | 1,007 | +0.1495 | [+0.048, +0.250] | 56.2% | **KEEP** |
| MA_RECLAIM | BULL | E3 | P6 | 660 | +0.1286 | [+0.016, +0.244] | 50.6% | **KEEP** |


---

## 5. Aggregated Family × Regime Leadership (Validation)

| family | regime | n trades | mean Net R | 90% Block-CI | hit rate |
|---|---|---:|---:|---:|---:|
| EP | BEAR | 42,102 | +2.2588 | [-0.134, +6.676] | 33.4% |
| BASE_ON_BASE | BEAR | 63,532 | +1.5762 | [-0.066, +4.298] | 36.9% |
| FLAT_BASE_CHEAT | BEAR | 24,846 | +0.1220 | [-0.030, +0.365] | 38.2% |
| FLAT_BASE_CHEAT | CHOP | 44,698 | +0.0105 | [-0.040, +0.062] | 39.1% |
| MA_RECLAIM | BULL | 125,092 | +0.0025 | [-0.063, +0.057] | 37.6% |
| IPO | BULL | 20,342 | -0.0045 | [-0.059, +0.057] | 39.0% |
| SQUEEZE | BULL | 76,751 | -0.0335 | [-0.091, +0.028] | 35.7% |
| SQUEEZE | CHOP | 32,430 | -0.0400 | [-0.115, +0.054] | 34.1% |
| HVC_RECLAIM | CHOP | 114,295 | -0.0474 | [-0.109, +0.015] | 37.0% |
| BASE_ON_BASE | CHOP | 127,089 | -0.0504 | [-0.104, +0.005] | 37.2% |
| MA_RECLAIM | BEAR | 34,295 | -0.0618 | [-0.137, +0.020] | 37.6% |
| SQUEEZE | BEAR | 15,244 | -0.0735 | [-0.189, +0.056] | 34.4% |
| MA_RECLAIM | CHOP | 57,514 | -0.0754 | [-0.137, -0.013] | 35.5% |
| EP | CHOP | 59,043 | -0.0798 | [-0.174, +0.018] | 35.0% |
| EP | BULL | 117,578 | -0.0806 | [-0.141, -0.026] | 34.2% |
| HVC_RECLAIM | BEAR | 68,523 | -0.0810 | [-0.138, -0.017] | 35.5% |
| IPO | CHOP | 13,872 | -0.0874 | [-0.150, -0.021] | 34.7% |
| HVC_RECLAIM | BULL | 224,246 | -0.0935 | [-0.224, +0.010] | 38.6% |
| BASE_ON_BASE | BULL | 316,269 | -0.0956 | [-0.190, -0.012] | 38.4% |
| IPO | BEAR | 8,607 | -0.1103 | [-0.190, -0.032] | 35.9% |
| FLAT_BASE_CHEAT | BULL | 85,615 | -0.1132 | [-0.419, +0.091] | 40.7% |
| UNDERCUT_RALLY | BEAR | 349,572 | -0.2422 | [-0.324, -0.145] | 30.7% |
| UNDERCUT_RALLY | BULL | 164,482 | -0.2611 | [-0.344, -0.175] | 27.7% |
| MA_PULLBACK | BEAR | 105,701 | -0.2629 | [-0.368, -0.156] | 29.2% |
| MA_PULLBACK | BULL | 283,500 | -0.2689 | [-0.350, -0.189] | 27.4% |
| MA_PULLBACK | CHOP | 168,242 | -0.3453 | [-0.432, -0.256] | 25.6% |
| UNDERCUT_RALLY | CHOP | 188,574 | -0.3654 | [-0.434, -0.289] | 25.0% |
| AVWAP_PP | BEAR | 9,157 | -0.7539 | [-1.582, -0.177] | 26.9% |
| AVWAP_PP | CHOP | 12,553 | -1.6683 | [-4.742, -0.090] | 28.7% |
| AVWAP_PP | BULL | 22,294 | -2.2518 | [-5.108, -0.122] | 29.2% |

---

## 6. What this licenses and next steps

- **Statistically verified edge:** Cells under KEEP with ciLo > 0 and n >= 250 constitute the true positive-expectancy core of the SatMaps tactical setups under house execution rules (P1-P7 x E1-E3).
- **Regime dependency:** Noticeable edge divergence across BULL vs CHOP vs BEAR validates the necessity of the regime filter (Grok/SatMaps §4).
- **Owner Gate:** No automated UI changes or gate flips occur without owner sign-off per PART D §5.

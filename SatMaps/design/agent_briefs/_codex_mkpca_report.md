Certain: corrected rounding discrepancies in 68 as-of rows, completed the [plausibility report](C:/Users/satta/Downloads/koreanguy/SatMaps/design/research/REGIME_DYNAMICS_2026-11-07.md), and appended the single required work-log record. **All findings remain PROVISIONAL; never a gate.**

Full-history transition matrix, **percentages**, from 3,594 transitions. E = EXPANDING; C = CHOPPY; F = FLUSH; B = BOUNCE; X = FAILED_RALLY; T = TREND; R = ROTATION. Medians count sessions.

| From → To | E-F | E-B | E-X | E-T | C-F | C-B | C-X | C-R | Run median |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E-F | 45.59 | 32.35 | 4.41 | 0 | 16.18 | 0 | 1.47 | 0 | 1 |
| E-B | 2.02 | 84.89 | 5.42 | 3.90 | 0.13 | 2.77 | 0.88 | 0 | 4 |
| E-X | 1.54 | 26.15 | 29.23 | 1.54 | 13.85 | 0 | 27.69 | 0 | 1 |
| E-T | 2.43 | 0 | 0 | 92.97 | 1.41 | 0 | 0.77 | 2.43 | 9 |
| C-F | 0.34 | 3.02 | 0 | 0 | 56.71 | 1.34 | 38.59 | 0 | 2 |
| C-B | 0 | 7.46 | 0 | 0 | 1.02 | 73.22 | 16.61 | 1.69 | 2 |
| C-X | 0 | 5.49 | 0 | 0.90 | 8.97 | 5.94 | 77.80 | 0.90 | 3 |
| C-R | 0 | 0 | 0 | 3.75 | 3.25 | 0 | 1.00 | 92.00 | 4.5 |

E-R and C-T are unobserved: incoming counts zero; outgoing probabilities and run medians undefined.

| PCA spot-check session | PC1 share |
|---|---:|
| 2020-03-23 | 62.1356% |
| 2026-10-30 | 28.9579% |
| 2018-01-31 | 27.2051% |
| 2022-06-16 | 39.3434% |

All four agree with independent SVD calculations. PC1 versus mean correlation has Pearson correlation **0.9870**; the largest gap is **16.12 percentage points**, on 2014-05-19.

Five hypotheses registered before future R3 outcome tests, **axes only**:

1. CHOPPY pullback reclaims perform better when as-of 10-session persistence ≥60%.
2. Breakouts fail more often when PC1 >55%.
3. Higher rolling FLUSH→BOUNCE probability predicts better five-session recovery.
4. With PC1 <35%, high PC2 concentration favors breakout names in the absolute-PC2 top ten.
5. PC1-minus-mean-correlation gaps >10 points add information beyond PC1 alone.

**Verification:** 11 tests passed in **130.53 seconds**. Full transition payload matches a canonical rebuild. Peak test-process memory: **716 MB**. Rebuild/refresh verification: **19.572 seconds**. Verified PCA retained; original full-generation runtime is unverified.

**Risks:** 21 PCA sessions are null; 298 history rows lack valid states. Estimates inherit ETF-list, missing-data, censoring and short-window PCA limitations. No R3 outcome validation or production integration was performed.
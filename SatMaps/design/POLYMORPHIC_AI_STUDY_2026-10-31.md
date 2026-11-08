# Walk-Forward Polymorphic Swing Study — Corrected & Pre-Registered Report

Attribution-ID: attr-satmaps-polymorphic-ai-20261031-001
Attribution-ID: attr-satmaps-polymorphic-ai-orchestrator-audit-20261031-003
Attribution-ID: attr-satmaps-polymorphic-ai-defect-fixes-20261031-004
Status: **EXPLORATORY** (not a production registry input; the word PROVEN is not used). Protocol sha256: `54ee971ec4111e24f35e3ed80d66dfd9c847e3f8880edaec96539e0a29361a8e`; prereg file sha256: `b675c7f84d075c1d9e1c1266a0f57a5265f10b44936cba825950e89f82acdd05` (`Certain`: runner refuses to execute without verified pre-registration).

## 1. Summary of Methodological Corrections (`NOTE_TO_POLYMORPHIC_AI_STUDY_2026-10-31.md`)

This report replaces the earlier un-preregistered run and fixes all five methodological and framing defects:
1. **Stop-Width Dial (Not a Bug Fix):** `study_candidates.py:266` (`min(L5 * 0.998, close - 1.5 ADR)`) deliberately takes the wider of the 5-day low and `1.5 ADR` (`Certain`). Below we publish the exact empirical distribution of stop distances in ADR units and evaluate the tighter `[0.65, 1.25] ADR` stop strictly as a **stop-width dial** on identical entry/exit pairs in both **R units** and **ADR units**.
2. **F&O Closing-Auction Break (`2026-08-03`, `Certain` from bhavcopy):** For `210` F&O symbols, `CLOSE_PRICE == LAST_PRICE` jumped from `2.09%` (July 2026) to `98.76%` on/after `2026-08-03` (cash stocks stayed at `9.13%` -> `10.43%`). All close-vs-VWAP (`ls`), `ls_5d_pos_days`, `last_sweep_adr` (`LAST - CLOSE`), and `kyle_inverse` features are set to `NaN` on `auction_close` rows (`237` candidate events), excluded from `theme_ls_breadth`, and never pooled with `0.0`.
3. **Walk-Forward Only Routing & Train-Only Quantiles (`PURGE_GAP = 10` sessions):** All conviction cutoffs (`Q75`–`Q95`) are computed strictly from training-fold predictions (`train_preds`) at each refit. We evaluate **Fixed Mode `E2_X5` (chosen in advance)** alongside **Walk-Forward Routed Exit (`E2_X5` vs `E2_X6`)** and **Walk-Forward All-4 Action Router**, reporting the exact OOS P&L delta from routing.
4. **Two-Way Clustered CIs, Halves, ADR Units & Baselines:** Every cell reports the wider of date-clustered and stock-clustered 95% bootstrap CIs (`2,000` resamples), both OOS halves, ADR-unit expectancy, paired lift against **Matched Random Controls**, and comparison against a **Simple 3-Factor Baseline Ranker (`rs63`, `dvz`, `ddr20`)**.

---

## 2. Stop-Width Dial Analysis & Empirical ADR Distance Distribution (`Certain`)

### A. Stop Distance Distribution in ADR Units (`(Close - Stop) / ADR_rs`)

| Population & Stop Rule | N | Mean ADR | Median (p50) | p10 | p25 | p75 | p90 | p95 | Share > 2 ADR | Share > 3 ADR | Share > 4 ADR |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **Liquid Pool — Wide Stop (`min(L5*0.998, c - 1.5 ADR)`)** | 204,379 | `1.77` | `1.50` | `1.50` | `1.50` | `1.63` | `2.47` | `3.10` | `16.9%` | `5.6%` | `1.9%` |
| **OOS Candidates — Wide Stop (`min(L5*0.998, c - 1.5 ADR)`)** | 6,462 | `1.99` | `1.50` | `1.50` | `1.50` | `2.12` | `3.32` | `4.01` | `27.4%` | `13.1%` | `5.1%` |
| **OOS Candidates — Tight Stop Dial (`[0.65, 1.25] ADR`)** | 6,462 | `0.86` | `0.74` | `0.65` | `0.65` | `1.09` | `1.25` | `1.25` | `0.0%` | `0.0%` | `0.0%` |

### B. Paired Stop-Width Dial on Identical Entry/Exit Modes (R Units vs. ADR Units)

| Execution Mode | N Paired | Wide Stop Mean R | Tight Stop Mean R | Tight − Wide R `[Two-Way CI95]` | Wide Stop Mean ADR | Tight Stop Mean ADR | Tight − Wide ADR `[Two-Way CI95]` |
|---|---|---|---|---|---|---|---|
| **`E2_X5`** | 6,460 | `-0.0489R` | `-0.1338R` | **`-0.0848R`** `[-0.1243, -0.0472]` | `-0.0822` | `-0.1205` | **`-0.0383`** `[-0.1050, +0.0272]` |
| **`E2_X6`** | 6,462 | `-0.0583R` | `-0.1379R` | **`-0.0797R`** `[-0.1191, -0.0419]` | `-0.1035` | `-0.1258` | **`-0.0223`** `[-0.0551, +0.0108]` |

---

## 3. Primary Evaluation: Fixed Mode `E2_X5` (Chosen in Advance, Train-Only Quantiles)

| Conviction Tier (Train-Fold Cutoff) | N | Pace | Win % | Mean Net R `[Two-Way CI95]` | Mean ADR Units `[Two-Way CI95]` | H1 / H2 Mean R | Lift vs Random R `[CI95]` | BH q | Verdict (`All` / `Excl-Auc`) |
|---|---|---|---|---|---|---|---|---|---|
| **All Unfiltered (Baseline)** | 6,462 | 40.4/d | 46.6% | **`-0.1335R`** `[-0.2121, -0.0556]` | `-0.1201` `[-0.1932, -0.0446]` | `-0.0454` / `-0.2035` | `+0.0628R` `[+0.0252, +0.1013]` | `0.010` | **LIFT ONLY** (`LIFT ONLY` / `LIFT ONLY`) |
| **Top 25% (`Q75_train`)** | 1,044 | 10.6/d | 44.8% | **`-0.1424R`** `[-0.2850, -0.0075]` | `-0.1169` `[-0.2619, +0.0265]` | `-0.0919` / `-0.1699` | `+0.0214R` `[-0.0485, +0.0881]` | `0.102` | **NO EDGE SEEN** (`NO EDGE SEEN` / `NO EDGE SEEN`) |
| **Top 15% (`Q85_train`)** | 460 | 7.0/d | 47.2% | **`-0.0759R`** `[-0.2902, +0.0950]` | `-0.0742` `[-0.2812, +0.0929]` | `-0.1130` / `-0.0458` | `+0.0061R` `[-0.0998, +0.0993]` | `0.488` | **NO EDGE SEEN** (`NO EDGE SEEN` / `NO EDGE SEEN`) |
| **Top 10% (`Q90_train`)** | 245 | 5.1/d | 47.4% | **`-0.0683R`** `[-0.3324, +0.1404]` | `-0.0528` `[-0.2993, +0.1607]` | `-0.0820` / `-0.0516` | `-0.0428R` `[-0.1864, +0.0927]` | `0.521` | **NO EDGE SEEN** (`NO EDGE SEEN` / `NO EDGE SEEN`) |
| **Top 5% (`Q95_train`)** | 76 | 3.6/d | 42.1% | **`-0.1223R`** `[-0.3964, +0.1309]` | `-0.1272` `[-0.3966, +0.1549]` | `-0.1236` / `-0.1190` | `-0.1733R` `[-0.4024, +0.0553]` | `0.475` | **NO EDGE SEEN** (`NO EDGE SEEN` / `NO EDGE SEEN`) |

---

## 4. Walk-Forward Exit Routing vs. Fixed Mode `E2_X5` (Note #3 Attribution)

Does walk-forward routing (chosen strictly from training folds) add out-of-sample expectancy over locking every trade to `E2_X5` in advance?

| Tier (Fixed `E2_X5` Sample) | N | Fixed `E2_X5` Mean R (Total R) | Routed `E2_X5/X6` Mean R (Total R) | Routing Delta `E2` `[Two-Way CI95]` | Routed All-4 Signal Mean R (Total R) | Routing Delta All-4 `[Two-Way CI95]` | % Switched (`E2` / `All-4`) |
|---|---|---|---|---|---|---|---|
| **All Unfiltered (Baseline)** | 6,462 | `-0.1335R` (`-862.7R`) | `-0.1433R` (`-926.2R`) | **`-0.0098R`** `[-0.0282, +0.0058]` | `-0.0333R` (`-215.3R`) | **`+0.1002R`** `[+0.0394, +0.1593]` | `50.8%` / `96.3%` |
| **Top 25% (`Q75_train`)** | 1,044 | `-0.1424R` (`-148.7R`) | `-0.1621R` (`-169.2R`) | **`-0.0197R`** `[-0.0509, +0.0118]` | `-0.0900R` (`-94.0R`) | **`+0.0524R`** `[-0.0285, +0.1374]` | `39.0%` / `77.4%` |
| **Top 15% (`Q85_train`)** | 460 | `-0.0759R` (`-34.9R`) | `-0.1179R` (`-54.2R`) | **`-0.0420R`** `[-0.0804, -0.0027]` | `-0.1039R` (`-47.8R`) | **`-0.0279R`** `[-0.1218, +0.0746]` | `28.0%` / `57.8%` |
| **Top 10% (`Q90_train`)** | 245 | `-0.0683R` (`-16.8R`) | `-0.1696R` (`-41.6R`) | **`-0.1013R`** `[-0.1725, -0.0442]` | `-0.1945R` (`-47.6R`) | **`-0.1262R`** `[-0.2365, -0.0170]` | `28.2%` / `53.1%` |
| **Top 5% (`Q95_train`)** | 76 | `-0.1223R` (`-9.3R`) | `-0.1503R` (`-11.4R`) | **`-0.0280R`** `[-0.0997, +0.0192]` | `-0.0740R` (`-5.6R`) | **`+0.0483R`** `[-0.0873, +0.1830]` | `23.7%` / `35.5%` |

---

## 5. Polymorphic AI Ranker vs. Simple 3-Factor Baseline Ranker (`rs63`, `dvz`, `ddr20`) on `E2_X5`

| Conviction Tier (Train-Fold Cutoff) | AI Ranker N | AI Mean Net R `[CI95]` | Simple Ranker N | Simple Mean Net R `[CI95]` | AI − Simple Net R | AI − Simple ADR Units |
|---|---|---|---|---|---|---|
| **All Unfiltered (Baseline)** | 6,462 | `-0.1335R` `[-0.2121, -0.0556]` | 6,462 | `-0.1335R` `[-0.2075, -0.0557]` | **`+0.0000R`** | `+0.0000` |
| **Top 25% (`Q75_train`)** | 1,044 | `-0.1424R` `[-0.2850, -0.0075]` | 1,566 | `-0.1233R` `[-0.2069, -0.0400]` | **`-0.0191R`** | `-0.0022` |
| **Top 15% (`Q85_train`)** | 460 | `-0.0759R` `[-0.2902, +0.0950]` | 1,004 | `-0.1578R` `[-0.2463, -0.0648]` | **`+0.0819R`** | `+0.0901` |
| **Top 10% (`Q90_train`)** | 245 | `-0.0683R` `[-0.3324, +0.1404]` | 679 | `-0.1701R` `[-0.2715, -0.0641]` | **`+0.1018R`** | `+0.1282` |
| **Top 5% (`Q95_train`)** | 76 | `-0.1223R` `[-0.3964, +0.1309]` | 372 | `-0.1642R` `[-0.2848, -0.0379]` | **`+0.0419R`** | `+0.0555` |

---

## 6. Exclude-Auction Sensitivity Run (`auction_close == 0` in Train and Test)

| Conviction Tier (`FIXED_E2_X5`) | All-Rows N | All-Rows Mean R `[CI95]` | Excl-Auction N | Excl-Auction Mean R `[CI95]` | Excl-Auction Mean ADR `[CI95]` | Excl-Auction Lift vs Random `[CI95]` |
|---|---|---|---|---|---|---|
| **All Unfiltered (Baseline)** | 6,462 | `-0.1335R` `[-0.2121, -0.0556]` | 6,225 | **`-0.1248R`** `[-0.2034, -0.0459]` | `-0.1113` `[-0.1863, -0.0372]` | `+0.0661R` `[+0.0283, +0.1053]` |
| **Top 25% (`Q75_train`)** | 1,044 | `-0.1424R` `[-0.2850, -0.0075]` | 1,015 | **`-0.1446R`** `[-0.2976, -0.0074]` | `-0.1183` `[-0.2611, +0.0168]` | `+0.0122R` `[-0.0614, +0.0842]` |
| **Top 15% (`Q85_train`)** | 460 | `-0.0759R` `[-0.2902, +0.0950]` | 462 | **`-0.0835R`** `[-0.2955, +0.0846]` | `-0.0787` `[-0.2726, +0.0774]` | `-0.0005R` `[-0.1076, +0.0926]` |
| **Top 10% (`Q90_train`)** | 245 | `-0.0683R` `[-0.3324, +0.1404]` | 243 | **`-0.0601R`** `[-0.3228, +0.1626]` | `-0.0470` `[-0.3099, +0.1579]` | `-0.0408R` `[-0.1832, +0.0907]` |
| **Top 5% (`Q95_train`)** | 76 | `-0.1223R` `[-0.3964, +0.1309]` | 74 | **`-0.1179R`** `[-0.3975, +0.1482]` | `-0.1319` `[-0.4145, +0.1553]` | `-0.1991R` `[-0.4295, +0.0394]` |

---

## 7. Top 15 Feature Importances (Descriptive Only)

| Rank | Feature | Importance |
|---|---|---|
| 1 | **`breadth_sma50`** | `153.0` |
| 2 | **`breadth_ema21`** | `125.0` |
| 3 | **`breadth_thrust_5d`** | `119.0` |
| 4 | **`mkt_dispersion`** | `115.0` |
| 5 | **`mkt_ret_5d`** | `99.0` |
| 6 | **`ls`** | `97.0` |
| 7 | **`dist_sma200_adr`** | `86.0` |
| 8 | **`nh_nl_20d`** | `83.0` |
| 9 | **`mkt_er15`** | `77.0` |
| 10 | **`fip63`** | `76.0` |
| 11 | **`theme_ret21_rank`** | `70.0` |
| 12 | **`theme_ls_breadth`** | `56.0` |
| 13 | **`last_sweep_adr`** | `53.0` |
| 14 | **`mkt_ret_1d`** | `49.0` |
| 15 | **`tz_5d_mean`** | `49.0` |

---

## 8. Risks & Limitations

- **Retrospective Single Window (`Certain`):** Evaluated over one 250-session window (`160` OOS test sessions after warmup and walk-forward burn-in); regime splits and archetype breakdowns are descriptive and carry small sample sizes in upper quantiles.
- **Static F&O List (`Certain`):** `fno_symbols.json` is the current 210-symbol F&O list applied across the window.
- **No Production Promotion Without Forward Paper Evidence (`Certain`):** Per EGE proof protocol §G, historical walk-forward cells remain `EXPLORATORY` / `HISTORICALLY_STUDIED` until verified on frozen forward paper decisions.

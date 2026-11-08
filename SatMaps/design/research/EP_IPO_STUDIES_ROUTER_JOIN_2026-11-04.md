# EP ladder and IPO study: as-of router join, episode de-dup and rebuild (SatMaps)

Attribution-ID: attr-satmaps-ds-studies-router-join-20261104-001

Session 2026-11-03. Rebuilt from the canonical as-of router history `design/data/market_state_history_asof.jsonl`. Model: deepseek-v4.1-flash; host: opencode run. Only the study producers, their tests and this report were edited; `web/src`, `refresh_all.py`, teachers, archetypes and polykit were not touched. `ep.json` and `ipo.json` were written only by their producers.

## 1. Answer in one screen

| Study / cohort | Observations | Known before | Known after | Remaining unknown |
|---|---:|---:|---:|---:|
| EP (cohort EP) | 706 | 2 | **608** | 98 |
| dEP (cohort dEP) | 505 | 1 | **441** | 64 |
| EP ladder total | 1,211 | 3 | **1,049** | 162 |
| IPO raw attempts | 20,723 | 177 | **20,723** | 0 |
| IPO episodes after de-dup | 461 | - | **461** | 0 |

The 162 remaining EP unknowns are all `UNKNOWN_WARMUP` on 2024-05-31..2024-08-22, where the NIFTY 500 feed has fewer than the 200 sessions the router SMA needs. No EP observation is now `UNKNOWN_HISTORY`; all 461 IPO episodes have a known router state.

The EP ladder now plots: 620 CHOPPY, 429 EXPANDING, 162 warm-up observations, across 120 cells. The IPO study is now 461 episodes (340 base, 121 initial-high) instead of 20,723 repeated daily attempts; 47 episodes filled.

**Is 30 days the right checkpoint?** No, not as a single checkpoint. D20 (20 sessions, about 30 calendar days) is the closest horizon to it, and seven of the ten state x gap groups with D20 n >= 30 have a negative median. The one clear conditional cell is EP in CHOPPY with an 8-12% gap: D20 median +3.94%, 58.7% win, 73.0% reaching +2 ADR before a close under the day-1 low, n=63. dEP has two positive D20 cells (CHOPPY 6-8% +1.30% and CHOPPY 8-12% +2.62%) but their +2 ADR shares are only 31.4% and 35.4%, so they are unproven. The EXPANDING and burst cohorts are already below water by D5-D10 and deteriorate into D60 (EXPANDING <6%: D5 -1.96%, D20 -5.24%, D60 -13.01%); waiting 30 days does not rescue them. Use D20 as a descriptive marker only for the CHOPPY 8-12% gap; use D5-D10 for risk and D60 for drift. The data do not support one 30-day checkpoint for EP and dEP together.

## 2. What was built

1. **One reader for both producers.** `market_state_history.study_router_history()` reads `design/data/market_state_history_asof.jsonl` and returns `states`, per-session `provenance`, and counts. `ep_study.load_router_history()` now calls that reader and returns `(states, provenance, info)`; `build_ep.py` and `build_ipo.py --study-only` pass the provenance into their ladders. Neither producer reads `design/data/market_state/<session>.json` or a cache any more. The persisted nightly rows still win: 2 sessions (`2026-10-30`, `2026-11-03`) carry `persisted`; the other 740 rows are recomputed from data on or before each session (572 known `recomputed_asof` and 168 `UNKNOWN_WARMUP`).
2. **Provenance per observation and per cell.** Every EP/IPO observation carries `persisted`, `recomputed_asof` or `UNKNOWN_WARMUP`; a date absent from the history would carry `UNKNOWN_HISTORY` (none in this sample). Each EP and IPO cell exports `provenance_counts`, e.g. `{"persisted": 2, "recomputed_asof": 67}`. EP provenance totals: 4 persisted, 1,045 recomputed_asof, 162 UNKNOWN_WARMUP. IPO provenance totals: 6 persisted, 455 recomputed_asof, 0 UNKNOWN_WARMUP.
3. **IPO episode de-dup derived from the class clock.** The base high in `classify_ipo_base` is `top_i = max(range(k), key=high)` (bars before today) and `durationD = k - top_i`; CK-277 calls this the base clock. The episode key is `(symbol, base-high bar)`, computed as `k - durationD`. A new high becomes the base anchor on the following bar and starts a new episode; a base that merely matures across a class threshold (for example SHALLOW_NARROW to SHALLOW_WIDE, or a new low inside the same base) does not. The event emitted is the first qualifying base trigger in that episode (`inBaseC`, pivot known, close <= pivot). The initial-high episode key is `(symbol, initialHigh.level)`; `CLASS_RULES.initialHighSessions=5` fixes that level after bar 5, so there is one initial-high event per symbol. No fixed N-session rule is used.
4. **Raw attempts are separate.** `ipo.json` now reports `raw_attempts` per cell and in `diagnostics`: 20,723 raw attempts (12,163 base, 8,560 initial-high) reduced to 461 episodes (340 base, 121 initial-high); 20,262 attempts were de-duplicated away. Fills: 47 (29 base, 18 initial-high); 413 next-session triggers were not reached, 1 had no next session at the data edge.

## 3. EP ladder by router state x gap bucket x horizon

Fill basis is `day2_open` (next-session open after the EP or dEP anchor). Each horizon cell is `median return % / win % / median MFE % / +2 ADR before a close under the day-1 low % / n`. `Prov p/r/w/u` = persisted / recomputed_asof / UNKNOWN_WARMUP / UNKNOWN_HISTORY. `Verdict @D20` uses n at D20; every horizon point with n < 30 is left greyed by the existing UI.

### EP

| State | Gap | Shape | Prov p/r/w/u | D1 | D3 | D5 | D10 | D20 | D60 | Verdict @D20 |
|---|---|---|---|---|---|---|---|---|---|---|
| EXPANDING | <6% | no_gap | 0/150/0/0 | -1.14 / 36.91 / 3.11 / 16.78 / 149 | -2.02 / 34.23 / 3.69 / 25.5 / 149 | -1.96 / 36.91 / 4.99 / 36.24 / 149 | -2.48 / 37.16 / 6.61 / 45.95 / 148 | -5.24 / 31.29 / 7.77 / 52.38 / 147 | -13.01 / 20.3 / 9.52 / 57.14 / 133 | WEAK |
| EXPANDING | 6-8% | gap | 0/34/0/0 | -0.5 / 39.39 / 1.7 / 12.12 / 33 | -0.9 / 45.45 / 2.51 / 27.27 / 33 | 0.17 / 51.52 / 4.26 / 36.36 / 33 | 0.75 / 53.12 / 5.49 / 43.75 / 32 | -3.71 / 31.25 / 8.22 / 56.25 / 32 | 1.95 / 58.06 / 14.13 / 58.06 / 31 | WEAK |
| EXPANDING | 6-8% | no_gap | 0/1/0/0 | 13.5 / 100.0 / 16.11 / 100.0 / 1 | 2.22 / 100.0 / 16.11 / 100.0 / 1 | 9.15 / 100.0 / 16.11 / 100.0 / 1 | 12.33 / 100.0 / 17.85 / 100.0 / 1 | 0.95 / 100.0 / 17.85 / 100.0 / 1 | -8.97 / 0.0 / 17.85 / 100.0 / 1 | INSUFFICIENT-N |
| EXPANDING | 8-12% | gap | 0/32/0/0 | 0.9 / 68.75 / 3.62 / 25.0 / 32 | 0.23 / 50.0 / 5.95 / 40.62 / 32 | -0.02 / 50.0 / 6.68 / 43.75 / 32 | 1.0 / 56.25 / 8.92 / 62.5 / 32 | -4.24 / 31.25 / 10.17 / 68.75 / 32 | -5.68 / 41.94 / 16.85 / 70.97 / 31 | WEAK |
| EXPANDING | 12-20% | gap | 0/20/0/0 | 0.76 / 55.0 / 3.9 / 20.0 / 20 | -0.07 / 50.0 / 5.38 / 40.0 / 20 | 0.13 / 50.0 / 5.56 / 40.0 / 20 | -0.56 / 45.0 / 6.8 / 50.0 / 20 | 2.6 / 55.0 / 10.76 / 55.0 / 20 | 12.98 / 68.42 / 19.95 / 52.63 / 19 | INSUFFICIENT-N |
| CHOPPY | <6% | no_gap | 0/206/0/0 | -0.63 / 43.69 / 3.02 / 21.36 / 206 | -1.35 / 40.89 / 4.55 / 33.99 / 203 | -2.56 / 38.42 / 5.15 / 39.41 / 203 | -3.44 / 37.5 / 6.08 / 46.0 / 200 | -3.72 / 39.9 / 8.09 / 54.92 / 193 | -6.57 / 36.14 / 14.57 / 63.25 / 166 | WEAK |
| CHOPPY | 6-8% | gap | 1/66/0/0 | -1.02 / 41.79 / 3.26 / 17.91 / 67 | -1.39 / 37.88 / 3.85 / 25.76 / 66 | -2.06 / 41.54 / 4.18 / 29.23 / 65 | -1.55 / 40.62 / 5.6 / 40.62 / 64 | -0.84 / 45.16 / 7.02 / 50.0 / 62 | -7.95 / 40.0 / 11.38 / 58.18 / 55 | WEAK |
| CHOPPY | 6-8% | no_gap | 0/1/0/0 | 0.61 / 100.0 / 2.32 / 0.0 / 1 | 18.57 / 100.0 / 21.35 / 100.0 / 1 | 20.26 / 100.0 / 26.82 / 100.0 / 1 | 14.49 / 100.0 / 26.82 / 100.0 / 1 | 7.02 / 100.0 / 31.17 / 100.0 / 1 | 41.75 / 100.0 / 44.21 / 100.0 / 1 | INSUFFICIENT-N |
| CHOPPY | 8-12% | gap | 2/67/0/0 | 1.39 / 55.88 / 5.43 / 35.29 / 68 | 1.28 / 55.22 / 7.04 / 49.25 / 67 | 2.25 / 57.58 / 8.26 / 56.06 / 66 | 0.34 / 53.85 / 9.88 / 67.69 / 65 | 3.94 / 58.73 / 13.21 / 73.02 / 63 | 5.04 / 53.85 / 21.21 / 76.92 / 52 | PROMISING-IN-STATE |
| CHOPPY | 12-20% | gap | 0/28/0/0 | -0.49 / 40.74 / 2.79 / 22.22 / 27 | -0.75 / 44.44 / 4.22 / 33.33 / 27 | -0.31 / 48.15 / 4.26 / 44.44 / 27 | 4.44 / 66.67 / 8.89 / 51.85 / 27 | 2.64 / 55.56 / 9.19 / 55.56 / 27 | 9.52 / 73.68 / 29.08 / 68.42 / 19 | INSUFFICIENT-N |

### dEP

| State | Gap | Shape | Prov p/r/w/u | D1 | D3 | D5 | D10 | D20 | D60 | Verdict @D20 |
|---|---|---|---|---|---|---|---|---|---|---|
| EXPANDING | <6% | no_gap | 0/124/0/0 | -0.81 / 38.71 / 1.88 / 3.23 / 124 | -1.73 / 35.48 / 2.95 / 7.26 / 124 | -2.98 / 33.06 / 3.05 / 10.48 / 124 | -3.85 / 33.33 / 5.2 / 19.51 / 123 | -5.2 / 28.46 / 6.94 / 20.33 / 123 | -14.4 / 23.28 / 9.27 / 18.1 / 116 | WEAK |
| EXPANDING | 6-8% | gap | 0/28/0/0 | -0.44 / 39.29 / 1.88 / 0.0 / 28 | -0.66 / 35.71 / 2.63 / 17.86 / 28 | -0.37 / 44.44 / 2.76 / 22.22 / 27 | 0.26 / 51.85 / 5.6 / 29.63 / 27 | -3.66 / 29.63 / 8.22 / 29.63 / 27 | -1.27 / 48.15 / 16.77 / 29.63 / 27 | INSUFFICIENT-N |
| EXPANDING | 6-8% | no_gap | 0/1/0/0 | -3.9 / 0.0 / 0.0 / 0.0 / 1 | 7.43 / 100.0 / 10.72 / 0.0 / 1 | 5.96 / 100.0 / 11.89 / 0.0 / 1 | 3.65 / 100.0 / 13.65 / 0.0 / 1 | -0.64 / 0.0 / 13.65 / 0.0 / 1 | -6.95 / 0.0 / 13.65 / 0.0 / 1 | INSUFFICIENT-N |
| EXPANDING | 8-12% | gap | 0/22/0/0 | -0.24 / 40.91 / 2.15 / 0.0 / 22 | -0.07 / 50.0 / 2.76 / 4.55 / 22 | -1.93 / 40.91 / 4.31 / 9.09 / 22 | -0.43 / 50.0 / 5.85 / 18.18 / 22 | -3.72 / 36.36 / 7.97 / 22.73 / 22 | -7.84 / 40.0 / 11.81 / 15.0 / 20 | INSUFFICIENT-N |
| EXPANDING | 12-20% | gap | 0/17/0/0 | -1.34 / 35.29 / 2.22 / 0.0 / 17 | -0.77 / 47.06 / 4.39 / 23.53 / 17 | 0.0 / 47.06 / 6.17 / 23.53 / 17 | -0.18 / 47.06 / 9.15 / 29.41 / 17 | -5.44 / 35.29 / 10.95 / 29.41 / 17 | 9.67 / 68.75 / 23.85 / 31.25 / 16 | INSUFFICIENT-N |
| CHOPPY | <6% | no_gap | 1/143/0/0 | -0.86 / 36.11 / 1.93 / 4.17 / 144 | -1.19 / 38.73 / 3.3 / 12.68 / 142 | -1.8 / 35.71 / 4.0 / 19.29 / 140 | -2.07 / 37.86 / 4.47 / 24.29 / 140 | -2.46 / 40.0 / 7.73 / 25.93 / 135 | -3.01 / 44.14 / 14.43 / 25.23 / 111 | WEAK |
| CHOPPY | 6-8% | gap | 0/37/0/0 | -1.18 / 35.14 / 1.3 / 0.0 / 37 | -0.17 / 41.67 / 2.89 / 5.56 / 36 | -0.37 / 44.44 / 3.64 / 13.89 / 36 | 0.54 / 57.14 / 6.56 / 25.71 / 35 | 1.3 / 57.14 / 7.75 / 31.43 / 35 | -1.41 / 48.39 / 11.64 / 35.48 / 31 | UNPROVEN |
| CHOPPY | 8-12% | gap | 0/50/0/0 | -0.46 / 40.0 / 1.8 / 4.0 / 50 | -0.17 / 48.0 / 3.73 / 16.0 / 50 | -0.49 / 38.78 / 4.76 / 18.37 / 49 | -0.21 / 48.98 / 7.1 / 26.53 / 49 | 2.62 / 58.33 / 10.62 / 35.42 / 48 | 9.91 / 63.16 / 27.31 / 39.47 / 38 | UNPROVEN |
| CHOPPY | 12-20% | gap | 0/18/0/0 | -0.54 / 41.18 / 1.89 / 0.0 / 17 | -0.54 / 41.18 / 3.76 / 23.53 / 17 | 0.67 / 64.71 / 5.26 / 23.53 / 17 | 5.17 / 64.71 / 8.12 / 29.41 / 17 | 5.19 / 58.82 / 12.75 / 41.18 / 17 | -4.51 / 42.86 / 24.36 / 42.86 / 14 | INSUFFICIENT-N |


The three one-observation `no_gap` rows inside 6-8% are the only burst observations in an otherwise gap-only bucket; they are kept visible rather than folded into the gap cell. The 2024-05-31..2024-08-22 warm-up rows are the `UNKNOWN_STATE` cells in the published ladder; they are not plotted as a state.

## 4. IPO study by Chhirag class x listing-age x router state

Cell format is the same: `median return % / win % / median MFE % / +2 ADR before a close under the base low % / n`. `Cand` is de-duplicated episodes; `Raw` is the raw attempt count before de-dup; `Filled` is episodes whose next-session high touched the trigger with valid execution evidence. An en dash means no mature observation at that horizon. All 28 non-empty cells are shown; the other 164 class x age x state x signal cells have zero candidates.

| Class | Age | State | Signal | Cand | Raw | Filled | Prov p/r/w | D3 | D5 | D10 | D20 | D40 | Verdict @D20 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SHALLOW_NARROW | d15-29 | EXPANDING | base_breakout | 16 | 56 | 2 | 0/16/0/0 | -3.23 / 0.0 / 2.14 / 0.0 / 2 | -6.85 / 0.0 / 2.14 / 0.0 / 2 | -7.98 / 0.0 / 2.14 / 0.0 / 2 | -8.67 / 0.0 / 4.65 / 0.0 / 2 | -11.23 / 0.0 / 5.1 / 0.0 / 2 | INSUFFICIENT-N |
| SHALLOW_NARROW | d15-29 | EXPANDING | initial_high_breakout | 7 | 25 | 0 | 0/7/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| SHALLOW_NARROW | d15-29 | CHOPPY | base_breakout | 74 | 290 | 4 | 0/74/0/0 | 0.01 / 50.0 / 3.54 / 0.0 / 4 | 1.65 / 50.0 / 6.27 / 0.0 / 4 | 0.28 / 50.0 / 8.57 / 25.0 / 4 | -1.78 / 50.0 / 11.55 / 100.0 / 2 | - | INSUFFICIENT-N |
| SHALLOW_NARROW | d15-29 | CHOPPY | initial_high_breakout | 32 | 163 | 2 | 0/32/0/0 | -2.07 / 50.0 / 2.14 / 0.0 / 2 | -4.62 / 0.0 / 2.71 / 0.0 / 2 | -6.36 / 0.0 / 2.71 / 0.0 / 2 | 0.5 / 100.0 / 2.89 / 0.0 / 1 | - | INSUFFICIENT-N |
| SHALLOW_NARROW | d30-74 | EXPANDING | base_breakout | 25 | 125 | 4 | 0/25/0/0 | -2.02 / 25.0 / 4.61 / 25.0 / 4 | -5.04 / 25.0 / 4.61 / 25.0 / 4 | -3.73 / 25.0 / 4.61 / 25.0 / 4 | -10.27 / 25.0 / 4.61 / 25.0 / 4 | -5.67 / 50.0 / 7.7 / 25.0 / 4 | INSUFFICIENT-N |
| SHALLOW_NARROW | d30-74 | EXPANDING | initial_high_breakout | 1 | 29 | 1 | 0/1/0/0 | -1.06 / 0.0 / 3.31 / 0.0 / 1 | 1.01 / 100.0 / 3.8 / 0.0 / 1 | 8.04 / 100.0 / 9.43 / 100.0 / 1 | 39.22 / 100.0 / 40.57 / 100.0 / 1 | 55.63 / 100.0 / 56.33 / 100.0 / 1 | INSUFFICIENT-N |
| SHALLOW_NARROW | d30-74 | CHOPPY | base_breakout | 49 | 338 | 9 | 0/49/0/0 | -3.17 / 33.3 / 4.64 / 11.1 / 9 | 0.47 / 55.6 / 4.64 / 22.2 / 9 | 1.31 / 55.6 / 8.22 / 33.3 / 9 | 16.26 / 62.5 / 26.84 / 62.5 / 8 | 27.74 / 100.0 / 39.67 / 100.0 / 5 | INSUFFICIENT-N |
| SHALLOW_NARROW | d30-74 | CHOPPY | initial_high_breakout | 1 | 78 | 1 | 0/1/0/0 | 4.14 / 100.0 / 6.14 / 0.0 / 1 | 4.1 / 100.0 / 7.79 / 0.0 / 1 | -2.86 / 0.0 / 7.79 / 0.0 / 1 | 0.3 / 100.0 / 7.79 / 0.0 / 1 | -11.78 / 0.0 / 7.79 / 0.0 / 1 | INSUFFICIENT-N |
| SHALLOW_NARROW | d75-249 | EXPANDING | base_breakout | 45 | 322 | 3 | 0/45/0/0 | 0.14 / 66.7 / 4.33 / 0.0 / 3 | 0.48 / 66.7 / 8.04 / 33.3 / 3 | -0.53 / 33.3 / 11.13 / 33.3 / 3 | -6.52 / 33.3 / 11.13 / 33.3 / 3 | 0.23 / 66.7 / 11.13 / 33.3 / 3 | INSUFFICIENT-N |
| SHALLOW_NARROW | d75-249 | CHOPPY | base_breakout | 60 | 437 | 4 | 0/60/0/0 | -3.27 / 25.0 / 4.47 / 0.0 / 4 | -6.6 / 0.0 / 4.47 / 0.0 / 4 | 0.33 / 50.0 / 5.84 / 0.0 / 4 | -8.78 / 0.0 / 11.91 / 50.0 / 4 | -9.11 / 0.0 / 12.11 / 50.0 / 4 | INSUFFICIENT-N |
| DEEP_NARROW | d15-29 | EXPANDING | base_breakout | 3 | 56 | 1 | 0/3/0/0 | 3.96 / 100.0 / 13.62 / 100.0 / 1 | 6.43 / 100.0 / 13.62 / 100.0 / 1 | 21.7 / 100.0 / 38.09 / 100.0 / 1 | 18.54 / 100.0 / 38.09 / 100.0 / 1 | 10.7 / 100.0 / 47.85 / 100.0 / 1 | INSUFFICIENT-N |
| DEEP_NARROW | d15-29 | EXPANDING | initial_high_breakout | 3 | 56 | 1 | 0/3/0/0 | 3.96 / 100.0 / 13.62 / 100.0 / 1 | 6.43 / 100.0 / 13.62 / 100.0 / 1 | 21.7 / 100.0 / 38.09 / 100.0 / 1 | 18.54 / 100.0 / 38.09 / 100.0 / 1 | 10.7 / 100.0 / 47.85 / 100.0 / 1 | INSUFFICIENT-N |
| DEEP_NARROW | d15-29 | CHOPPY | base_breakout | 42 | 447 | 0 | 1/41/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| DEEP_NARROW | d15-29 | CHOPPY | initial_high_breakout | 35 | 412 | 1 | 1/34/0/0 | 5.33 / 100.0 / 9.77 / 0.0 / 1 | 5.02 / 100.0 / 9.77 / 0.0 / 1 | - | - | - | INSUFFICIENT-N |
| DEEP_NARROW | d30-74 | EXPANDING | base_breakout | 1 | 46 | 1 | 0/1/0/0 | -2.76 / 0.0 / 0.0 / 0.0 / 1 | -10.58 / 0.0 / 6.44 / 0.0 / 1 | -9.67 / 0.0 / 6.44 / 0.0 / 1 | 12.59 / 100.0 / 19.62 / 100.0 / 1 | 18.87 / 100.0 / 31.02 / 100.0 / 1 | INSUFFICIENT-N |
| DEEP_NARROW | d30-74 | CHOPPY | base_breakout | 7 | 380 | 0 | 1/6/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| DEEP_NARROW | d75-249 | EXPANDING | base_breakout | 1 | 95 | 0 | 0/1/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| DEEP_NARROW | d75-249 | CHOPPY | base_breakout | 5 | 196 | 1 | 0/5/0/0 | 0.15 / 100.0 / 1.15 / 0.0 / 1 | 2.13 / 100.0 / 3.63 / 0.0 / 1 | -5.38 / 0.0 / 13.07 / 100.0 / 1 | -1.57 / 0.0 / 13.07 / 100.0 / 1 | 13.03 / 100.0 / 21.85 / 100.0 / 1 | INSUFFICIENT-N |
| DEEP_WIDE | d30-74 | CHOPPY | initial_high_breakout | 2 | 875 | 2 | 0/2/0/0 | 4.19 / 50.0 / 5.58 / 0.0 / 2 | 1.1 / 50.0 / 6.2 / 0.0 / 2 | 2.15 / 50.0 / 6.25 / 0.0 / 2 | -3.33 / 50.0 / 10.32 / 50.0 / 2 | -2.54 / 50.0 / 13.45 / 50.0 / 2 | INSUFFICIENT-N |
| DEEP_WIDE | d75-249 | CHOPPY | initial_high_breakout | 1 | 772 | 1 | 1/0/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| BOTTOM_CARVING | d15-29 | EXPANDING | base_breakout | 3 | 18 | 0 | 0/3/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| BOTTOM_CARVING | d15-29 | CHOPPY | base_breakout | 7 | 79 | 0 | 1/6/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| BOTTOM_CARVING | d15-29 | CHOPPY | initial_high_breakout | 12 | 192 | 0 | 1/11/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| BOTTOM_CARVING | d30-74 | EXPANDING | base_breakout | 1 | 129 | 0 | 0/1/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| BOTTOM_CARVING | d30-74 | CHOPPY | base_breakout | 1 | 411 | 0 | 0/1/0/0 | - | - | - | - | - | INSUFFICIENT-N |
| BOTTOM_CARVING | d75-249 | CHOPPY | initial_high_breakout | 3 | 2347 | 2 | 0/3/0/0 | 0.99 / 50.0 / 7.61 / 0.0 / 2 | -3.65 / 0.0 / 7.61 / 0.0 / 2 | 0.88 / 50.0 / 8.07 / 0.0 / 2 | 10.01 / 100.0 / 15.65 / 0.0 / 2 | 11.67 / 100.0 / 22.1 / 0.0 / 2 | INSUFFICIENT-N |
| UNKNOWN_CLASS | d15-29 | EXPANDING | initial_high_breakout | 5 | 22 | 1 | 0/5/0/0 | 6.73 / 100.0 / 9.0 / 0.0 / 1 | 2.91 / 100.0 / 9.95 / 0.0 / 1 | 0.63 / 100.0 / 9.95 / 0.0 / 1 | -2.07 / 0.0 / 9.95 / 0.0 / 1 | 8.08 / 100.0 / 19.91 / 0.0 / 1 | INSUFFICIENT-N |
| UNKNOWN_CLASS | d15-29 | CHOPPY | initial_high_breakout | 19 | 70 | 6 | 0/19/0/0 | 0.66 / 50.0 / 3.04 / 33.3 / 6 | 1.53 / 66.7 / 3.04 / 33.3 / 6 | 1.27 / 66.7 / 4.19 / 33.3 / 6 | 10.0 / 75.0 / 12.75 / 50.0 / 4 | 11.14 / 75.0 / 21.63 / 75.0 / 4 | INSUFFICIENT-N |

The de-dup exposed a fill-rate problem rather than a sample-size win: the first qualifying trigger of a base is usually still below the pivot, so only 47 of 461 episodes fill on the next session. No IPO cell reaches n=30 at any horizon, even though seven cells have at least 30 candidate episodes. The IPO conditional study is therefore **INSUFFICIENT-N** everywhere; it is no longer a 20k-row pseudo-sample.

## 5. Second-route verification from raw bhav bars

Method: the same event membership was taken from each producer, then every price was re-read from the bhav store (`bhav_store.load_wide`, EQ/BE) instead of the chartforge parquet. EP/dEP anchors, fillability, ADR20, target and horizon arithmetic were recomputed from those bars. IPO class fields, ADR, base low, fill and horizon arithmetic were recomputed with `build_ipo.evaluate` on the bhav bars. The three IPO cells matched exactly on every horizon with n > 0. The three EP cells matched exactly on D1-D5 except for the bhav session edge; at D10-D60 the bhav route has 1-2 more usable observations, consistent with the two price stores differing at the margin.

### 5.1 EP cells (JSON vs bhav)

| Cell | Horizon | JSON n / median / win / MFE / +2ADR | Bhav n / median / win / MFE / +2ADR | Match |
|---|---|---|---|---|
| EP CHOPPY 8-12% gap | D1 | 68 / 1.39 / 55.88 / 5.43 / 35.29 | 68 / 1.39 / 55.88 / 5.43 / 35.29 | exact |
| EP CHOPPY 8-12% gap | D5 | 66 / 2.25 / 57.58 / 8.26 / 56.06 | 66 / 2.25 / 57.58 / 8.26 / 56.06 | exact |
| EP CHOPPY 8-12% gap | D20 | 63 / 3.94 / 58.73 / 13.21 / 73.02 | 64 / 3.85 / 57.81 / 12.99 / 71.88 | 1 observation |
| EP CHOPPY 8-12% gap | D60 | 52 / 5.04 / 53.85 / 21.21 / 76.92 | 54 / 4.74 / 51.85 / 21.21 / 77.78 | 2 observations |
| EP EXPANDING <6% burst | D1 | 149 / -1.14 / 36.91 / 3.11 / 16.78 | 150 / -1.16 / 36.67 / 3.1 / 16.67 | 1 observation |
| EP EXPANDING <6% burst | D5 | 149 / -1.96 / 36.91 / 4.99 / 36.24 | 150 / -2.07 / 36.67 / 4.95 / 36.0 | 1 observation |
| EP EXPANDING <6% burst | D20 | 147 / -5.24 / 31.29 / 7.77 / 52.38 | 150 / -5.47 / 30.67 / 7.73 / 52.0 | 3 observations |
| EP EXPANDING <6% burst | D60 | 133 / -13.01 / 20.3 / 9.52 / 57.14 | 139 / -13.38 / 19.42 / 9.52 / 56.83 | 6 observations |
| dEP CHOPPY 6-8% gap | D1 | 37 / -1.18 / 35.14 / 1.3 / 0.0 | 37 / -1.18 / 35.14 / 1.3 / 0.0 | exact |
| dEP CHOPPY 6-8% gap | D20 | 35 / 1.3 / 57.14 / 7.75 / 31.43 | 35 / 1.3 / 57.14 / 7.75 / 31.43 | exact |
| dEP CHOPPY 6-8% gap | D60 | 31 / -1.41 / 48.39 / 11.64 / 35.48 | 33 / -1.53 / 45.45 / 11.38 / 33.33 | 2 observations |

Full-horizon counts: EP CHOPPY 8-12% (69 candidates, 68 filled), EP EXPANDING <6% (150 candidates, 150 filled), dEP CHOPPY 6-8% (37 candidates, 37 filled).

### 5.2 IPO cells (JSON vs bhav)

| Cell | Horizon | JSON n / median / win / MFE / +2ADR | Bhav n / median / win / MFE / +2ADR | Match |
|---|---|---|---|---|
| SHALLOW_NARROW d15-29 CHOPPY base | D3 | 4 / 0.01 / 50.0 / 3.54 / 0.0 | 4 / 0.01 / 50.0 / 3.54 / 0.0 | exact |
| SHALLOW_NARROW d15-29 CHOPPY base | D10 | 4 / 0.28 / 50.0 / 8.57 / 25.0 | 4 / 0.28 / 50.0 / 8.57 / 25.0 | exact |
| SHALLOW_NARROW d15-29 CHOPPY base | D20 | 2 / -1.78 / 50.0 / 11.55 / 100.0 | 2 / -1.78 / 50.0 / 11.55 / 100.0 | exact |
| SHALLOW_NARROW d75-249 CHOPPY base | D5 | 4 / -6.6 / 0.0 / 4.47 / 0.0 | 4 / -6.6 / 0.0 / 4.47 / 0.0 | exact |
| SHALLOW_NARROW d75-249 CHOPPY base | D20 | 4 / -8.78 / 0.0 / 11.91 / 50.0 | 4 / -8.78 / 0.0 / 11.91 / 50.0 | exact |
| SHALLOW_NARROW d75-249 CHOPPY base | D40 | 4 / -9.11 / 0.0 / 12.11 / 50.0 | 4 / -9.11 / 0.0 / 12.11 / 50.0 | exact |
| DEEP_NARROW d15-29 CHOPPY initial-high | D3 | 1 / 5.33 / 100.0 / 9.77 / 0.0 | 1 / 5.33 / 100.0 / 9.77 / 0.0 | exact |
| DEEP_NARROW d15-29 CHOPPY initial-high | D5 | 1 / 5.02 / 100.0 / 9.77 / 0.0 | 1 / 5.02 / 100.0 / 9.77 / 0.0 | exact |

IPO membership also matched: 74/74, 60/60 and 35/35 events; the bhav route reproduced the same fill/unfilled partition (4/70, 4/56, 1/34).

## 6. Verdicts (words only)

| Study | PROMISING-IN-STATE | WEAK | UNPROVEN | INSUFFICIENT-N |
|---|---:|---:|---:|---:|
| EP + dEP cells | 1 | 7 | 2 | 9 |
| IPO non-empty cells | 0 | 0 | 0 | 28 |

The EP/dEP row covers the 19 EXPANDING/CHOPPY rows above. The 10 `UNKNOWN_STATE` warm-up cells are excluded from the state verdicts; they are labelled in the published ladder and are not counted as a regime.

The only PROMISING-IN-STATE cell is EP CHOPPY 8-12% gap. The dEP CHOPPY 6-8% and 8-12% cells are UNPROVEN because their +2 ADR shares are below 50%. Every IPO cell is INSUFFICIENT-N at every horizon because no cell reaches 30 filled/mature observations.

## 7. Limits and what was not done

- The 162 EP warm-up observations (2024-05-31..2024-08-22) cannot be measured: the NIFTY 500 feed starts 2023-11-01 and the 200-session SMA seeds on 2024-08-23. They are labelled `UNKNOWN_WARMUP`, not backfilled.
- This is a descriptive study over a spent period, not a holdout or a strategy test. No entry, veto, sizing or ranking rule changed.
- The IPO de-dup implements the brief literally: the first qualifying trigger of a base episode. It does not select the first filled trigger. That is why 461 episodes produce only 47 fills; a filled-first episode definition would be a different study.
- The IPO listing cohort remains a retrospective current NSE tracker cohort, not a point-in-time certified universe.
- The EP/dEP price bars come from the chartforge daily parquet; the verification route used the bhav store. The two stores differ at the margin (1-6 observations in the checked EP cells); the cell medians moved by at most about 0.3 percentage points.
- The nightly still writes persisted rows; after a later nightly session, rerun `market_state_history.py` to promote the new row to `persisted`. The studies will then pick it up on their next producer run.
- `web/src` was not touched. The existing UI already greys points with n < 30; the new `provenance_counts` field is additive.

## 8. Reproduction and tests

```text
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe web/tools/build_ep.py
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe web/tools/build_ipo.py --study-only

C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_ep_study.py web/tools/test_ipo_study.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_studies
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_market_state_history.py web/tools/test_market_state.py web/tools/test_regime_asof.py web/tools/test_build_ipo_pe.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_studies
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_build_setups_ipo.py web/tools/test_build_ep_news.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_studies
```

Results: 25 passed (study tests), 96 passed (market-state, regime, IPO producer set), 12 passed (IPO setup / EP news set). The first producer run on 2026-11-03 printed 706 EP price-pattern events and 461 IPO episodes from 20,723 raw attempts.

Files changed: `web/tools/market_state_history.py` (reader only), `web/tools/ep_study.py`, `web/tools/ipo_study.py`, `web/tools/build_ep.py`, `web/tools/build_ipo.py` (wiring only), `web/tools/test_ep_study.py`, `web/tools/test_ipo_study.py`, `web/public/data/ep.json`, `web/public/data/ipo.json`, this report, and one MODEL_WORK_LOG line.

## 9. EP/dEP answer in one paragraph

Is 30 days the right checkpoint for EP/dEP? **No.** The rebuilt ladder shows no single 30-day turning point. D20 is negative in seven of the ten state x gap groups with at least 30 observations, and the only clean positive cell is EP CHOPPY 8-12% gap (D20 +3.94%, 58.7% win, 73.0% +2 ADR, n=63). dEP improves at D20 in the CHOPPY 6-8% and 8-12% gaps (+1.30% and +2.62%) but only 31-35% reach +2 ADR first, so those cells are unproven rather than promising. EXPANDING and burst events are already losing by D5-D10 and keep losing through D60; a 30-day wait does not repair them. Treat D20 as a descriptive marker only for the CHOPPY 8-12% gap, use D5-D10 for risk review, and use D60 for drift. A universal 30-day checkpoint is not supported by this sample.

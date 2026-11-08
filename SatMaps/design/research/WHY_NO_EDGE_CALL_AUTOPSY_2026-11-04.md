# Why does SatMaps build no edge? A call autopsy of every saved call

Attribution-ID: attr-satmaps-ds-call-autopsy-20261104-001

Generated 2026-11-04 from saved calls through **2026-10-28**. Primary cohort: **snipe_ledger** — fresh resolved, non-void, n=3668 resolved calls, 3384 filled, 284 not filled. Input snapshot 2026-11-04T17:48:14+05:30 (sha256 of each input in the JSON artifact; the ledger is being resolved by the nightly, so the hash is the freeze).

Analysis only. No selection, entry, stop, exit, sizing or ranking code was changed. Verdict words used: PROMISING / WEAK / UNPROVEN / INSUFFICIENT-N. Costs are NSE tier costs.

**Source choice:** `snipe_ledger.jsonl` is the only saved source with resolved entry/stop outcomes at scale, so it is the mechanical cohort. `decisions_2026-11-02.json` has the best provenance (pre-session frozen, sha256) but zero resolved outcomes; `track_record` has no entry/stop levels; the candidate archive and the 2026-10-30 decision snapshot are after-session archives. The ledger is a reconstructed replay, not a proven pre-session publication, and its snapshot is pinned by sha256 in the JSON artifact.

## 1. One-screen answer

### 1.1 The R waterfall (snipe_ledger, filled fresh calls)

Each row is an additive layer in R units. Mean with a date-cluster bootstrap 95% CI; median in brackets. Step 1 is a counterfactual (hold from signal close to day-5 close); steps 2-5 turn that into the actual trade.

| Layer | Mean R [95% CI] (median, n) |
|---|---|
| 1. Selection (signal close → day-5 close, unmanaged) | +0.06 [-0.04, +0.17] (med -0.01, n=3381) |
| 2. Entry (fill vs signal close) | -0.09 [-0.10, -0.08] (med -0.05, n=3381) |
| 3. Stop rule (vs day-5 close) | -0.03 [-0.09, +0.02] (med +0.00, n=3381) |
| 4. Exit timing (time3 vs stop-rule) | +0.01 [-0.01, +0.04] (med +0.00, n=3381) |
| 5. Costs (tier model) | -0.10 [-0.10, -0.10] (med -0.09, n=3381) |
| = Net R | -0.16 [-0.22, -0.09] (med -0.35, n=3381) |

Bridge violations (sum of layers vs net R, tolerance 0.002R): **0** of 3381. 3 filled calls have no day-5 close (halt or missing bar) and are excluded from the additive waterfall, not counted as zero.

### 1.2 The same question, measured on the owner's on-screen cohorts

- **SETUPS 'last 15 sessions' (owner's 2026-10-30 build)**: 129 resolved triggers, 88 stopped (68.22%), 19 reached +1R (14.73%), median -1.0R, mean -0.1298R. Recomputed from the stored paths: matches the 88/129 screen exactly. This cohort has **no costs and no time stop**, and its 'stop' is checked from the trigger bar, so it is a stop-policy measurement, not a net-trade measurement.
- **SETUPS current public file at read time (2026-11-03)**: 162 triggers, 105 stopped (64.81%), 33 reached +1R (20.37%), median -1.0R, mean 0.0168R. The nightly moved the 15-session window forward, so this is a different denominator from the owner's 129; the reconciliation below names both.
- **Snipe ledger**: 3668 counted (fresh) resolved trades out of 7461 saved rows; repeats are the same symbol re-entered within 5 sessions. The headline -0.58R over 'last 40 STRIKE' is 40 trades from very few distinct sessions (see 6.2), so it is a small, correlated cohort — **INSUFFICIENT-N** as an edge estimate, but strong evidence of a specific failure mode.

### 1.3 Where the R is actually lost

- **Selection is where R is never made, not where it is lost.** Against 10 seeded, same-date, same-liquidity-tier random controls, the 5-session lift is +0.05 [-0.01, +0.10] (med -0.05, n=3381) ADR units; 10-session lift +0.00 [-0.08, +0.09] (med -0.07, n=3351) ADR; 20-session lift -0.05 [-0.17, +0.08] (med -0.11, n=3227) ADR. The 1-session lift is the only positive one (+0.04 [+0.01, +0.07] (med -0.01, n=3384) ADR), and it is smaller than the entry cost below.
- **Entry / chase:** mean entry delta -0.09 [-0.10, -0.08] (med -0.05, n=3381)R — the gap between the signal close and the actual buy-stop fill. The not-filled rate is 7.74%.
- **Stop:** stop layer -0.03 [-0.09, +0.02] (med +0.00, n=3381)R against a day-5 hold. 471 of 1171 stopped trades later reached +1R, +2R or the prior high within 10 sessions (40.22% of stopped, 13.92% of filled). Across **all** stopped trades, removing the stop and holding to day 5 would change net R by +0.10 [-0.04, +0.24] (med +0.09, n=1171)R — the honest counter-evidence, not the recovered-subset number.
- **Exit timing:** time3 layer +0.01 [-0.01, +0.04] (med +0.00, n=3381)R. Capture when MFE >= +1R: 0.25 [+0.20, +0.29] (med 0.32, n=1126).
- **Costs:** -0.10 [-0.10, -0.10] (med -0.09, n=3381)R, using the by-name liquidity tier rather than the ledger's saved default. Saved cost mean 0.08R vs recomputed 0.1014R (understatement 0.0214R per trade).
- **The saved headline becomes worse, not better, after honest fills and costs:** saved net -0.0687R vs recomputed -0.1551R. The saved figure assumes every trigger fills at the trigger price and costs every name at the cheapest tier; both assumptions are optimistic.

## 2. Part A — call-source inventory and provenance

| Source | Records / grain | Date range | Pre-session? | Entry / fill rule | Costs | Horizon |
|---|---|---|---|---|---|---|
| `snipe_ledger.jsonl` | 7461 rows / per call | ['2025-10-01', '2026-11-03'] | **No verifiable timestamp**; replay ledger | trigger; primary assumes fill at trigger (buy-stop re-score stored) | 0.10/0.15%, but saved rows carry no tier → cheapest tier | 5 |
| `track_record.json` published | 2188 entries / per shortlist row | ['2026-09-16', '2026-11-03'] | Artifact exists; **publication time unverified** | no levels; close-to-close from P0 | none | 1/3/5/10/21/63 |
| `track_record.json` reconstructed | 2010 entries / per shortlist row | 10 sessions | **Reconstructed from snapshots** | same | none | same |
| `track_record_full.json` history | 148 days / 115607 entries | built panel | **Reconstructed** | family forward moves | none | 1-63 |
| `call_scores.jsonl` | 7 aggregate records | ['2026-09-23', '2026-10-06'] | Scored after the session | E1 buy-stop for triggered stats | none stored | next close |
| `decisions_2026-11-02.json` | 57 rows / per call | 2026-11-02 | **Yes — pre-session frozen before 09:15 IST, sha256 recorded** | E2 next open | tier declared | 5 |
| `candidate_archive/*.json` | 6 daily snapshots | 2026-10-23, 2026-10-26, 2026-10-27, 2026-10-28, 2026-10-30, 2026-11-03 | **No — generated after the session** | no entry/stop | none | none |
| `setups.json` `since` block (owner's 129) | 129 resolved lookback rows | ['2026-10-09', '2026-10-30'] | **No — rebuilt at 2026-10-30 from history** | trigger; stop checked from trigger bar | none | 15 sessions or stop |

### 2.1 Metric definitions (kept separate)

- **Positive-return rate** — share of resolved calls whose source-horizon return is > 0. Price basis differs by source and is named in the table below.
- **Target-before-stop rate** — share of filled calls whose high reached entry + 1R before its low touched the stop, bar by bar (a bar that touches both is scored stop-first).
- **Net-profitable filled-trade rate** — share of filled calls with net R > 0 after the declared NSE tier costs.

| Source | Positive-return rate | Target-before-stop | Net-profitable filled |
|---|---|---|---|
| snipe_ledger (fresh) | 35.69% (netR>0) | 32.18% (+1R) | 34.13% |
| track_record published, 5d | 37.67% (n=2100) | unavailable | unavailable |
| track_record published, 10d | 33.62% (n=2097) | unavailable | unavailable |
| track_record published, 21d | 23.74% (n=1647) | unavailable | unavailable |
| setups 'since', owner build 2026-10-30 | 32/129 = 24.81% (path end > 0) | 19/129 reached +1R | unavailable (no costs, no fill) |
| setups 'since', current public file | 43/162 = 26.54% | 33/162 | unavailable |
| decisions 2026-11-02 | unavailable (immature) | unavailable | unavailable |
| candidate archive | unavailable (no outcomes) | unavailable | unavailable |

### 2.2 Reconciliation of the owner's numbers

- **88 of 129 (68%) stopped** — reproduced exactly from the archived owner build (`web/.data_snapshot_archive/20261104-stale-from-0026-run/setups.json`, session 2026-10-30): 88/129 = 68.22%. Denominator is one row per symbol (first trigger in the 15-session window), liquid leaders with a plan-owning setup, reconstructed by re-running detectors on history. It is **not** the snipe ledger's denominator and it is not a net-of-cost rate.
- **Denominator difference on the live file** — the current public build is session 2026-11-03 with 162 triggers and 105 stopped (64.81%). The nightly advanced the 15-session window from ending 2026-10-30 to ending 2026-11-03, so triggers entered and left the window. 88/129 is the owner's screen; it is not a different measurement of the same 129 names.
- **15% of 129 up 1R+** — 19/129 = 14.73%.
- **Median -1.00R** — the stored paths are stop-saturated: median = -1.0R, mean = -0.1298R. The mean is not the tail-adjusted expectancy: the stop-outs at -1R drag the median, while a handful of >5R winners pull the mean toward zero.
- **3,657 trades in `snipe_ledger.jsonl`** — the owner's figure was the 2026-10-30 build's `counted` (fresh) subset. The pinned snapshot used here has 7461 rows with 3694 fresh and 3767 repeats (same symbol re-entered inside 5 sessions); the ledger is still being resolved by the nightly, so the exact count at another read time will differ. This autopsy uses the fresh resolved subset and records the input hash in the JSON.
- **LAB washout lane -0.58R over last 40 strike-window buys** — the owner's saved `ledgerSummary.byState.STRIKE.last40.meanR` was -0.577 over n=40 at that build. The same computation on the pinned snapshot is -0.47 [-0.63, -0.07] (med -0.57, n=40). Those 40 trades span only 3 distinct STRIKE sessions in the fresh ledger (26 on 2026-10-13, 9 on 2026-10-27, 5 on 2026-10-28), so it is a correlated burst, not 40 independent events.
- **Track-record publication timing** — 10 of 12 published artifacts have a filesystem mtime on a date after the session they are named for. No artifact carries an embedded publication timestamp, so the published tier is 'artifact exists', not 'proven pre-session'. The reconstructed tier is explicitly after the fact.

### 2.3 Five sample outcomes, reproduced by hand from raw bars

Each line is independent arithmetic: `risk = fill - stop`; `grossR = (exit - fill) / risk`; `costR = (cost_buy*fill + cost_sell*exit) / risk`; `netR = grossR - costR`. The raw OHLC path is in the JSON `sample_reproductions` block.

- **OLECTRA 2025-10-01** (tier ge50cr): signal close 1558.0, trigger 1558.0, stop 1530.0; next bar O1559.0 H1563.8 L1537.0 C1545.1 -> fill 1559.0, risk 29.0. Path: d1 O1559.0 H1563.8 L1537.0 C1545.1, d2 O1547.0 H1578.0 L1534.0 C1562.7, d3 O1557.9 H1562.7 L1526.2 C1537.6. Exit stop on bar 3 at 1530.0: gross (1530.0 - 1559.0) / 29.0 = -1.0000R; cost 0.1329R; net -1.1329R.
- **APOLLO 2025-10-01** (tier ge50cr): signal close 329.5, trigger 329.5, stop 316.3; next bar O325.55 H345.5 L325.55 C342.75 -> fill 329.5, risk 13.2. Path: d1 O325.55 H345.5 L325.55 C342.75, d2 O345.8 H345.8 L336.3 C337.8, d3 O338.85 H341.45 L325.0 C330.6. Exit day-3 time stop on bar 3 at 330.6: gross (330.6 - 329.5) / 13.2 = +0.0833R; cost 0.0625R; net +0.0208R.
- **YATRA 2025-10-01** (tier 10to50cr): signal close 143.88, trigger 143.88, stop 137.76; next bar O144.4 H147.0 L141.35 C145.4 -> fill 144.4, risk 6.64. Path: d1 O144.4 H147.0 L141.35 C145.4, d2 O145.4 H156.0 L144.63 C154.25, d3 O154.86 H163.0 L152.82 C160.33, d4 O161.9 H176.66 L158.49 C160.4, d5 O161.68 H166.44 L158.17 C162.1. Exit day-5 close on bar 5 at 162.1: gross (162.1 - 144.4) / 6.64 = +2.6657R; cost 0.1045R; net +2.5612R.
- **SUBROS 2025-10-01** (tier 10to50cr): signal close 1090.7, trigger 1090.7, stop 1062.0; next bar O1095.0 H1100.0 L1041.6 C1066.7 -> fill 1095.0, risk 33.0. Path: d1 O1095.0 H1100.0 L1041.6 C1066.7. Exit stop on bar 1 at 1062.0: gross (1062.0 - 1095.0) / 33.0 = -1.0000R; cost 0.1468R; net -1.1468R.
- **IMFA 2025-10-01** (tier 10to50cr): signal close 1136.3, trigger 1136.3, stop 1097.75; next bar O1159.0 H1183.9 L1136.3 C1170.3 -> fill 1159.0, risk 61.25. Path: d1 O1159.0 H1183.9 L1136.3 C1170.3, d2 O1170.0 H1185.5 L1145.0 C1163.4, d3 O1169.9 H1176.9 L1121.2 C1127.9. Exit day-3 time stop on bar 3 at 1127.9: gross (1127.9 - 1159.0) / 61.25 = -0.5078R; cost 0.0839R; net -0.5917R.

## 3. Part B — stage decomposition

### 3.1 Selection: forward return vs matched random controls (ADR units)

| Horizon | Calls mean lift [95% CI] (median, n) | Calls mean fwd ADR | Control mean ADR | All calls (incl. not filled) |
|---|---|---|---|---|
| 1d | +0.04 [+0.01, +0.07] (med -0.01, n=3384) | 0.0698 | 0.0284 | -0.01 [-0.03, +0.02] (med -0.05, n=3668) |
| 3d | +0.04 [-0.01, +0.08] (med -0.01, n=3384) | 0.0778 | 0.0388 | -0.01 [-0.05, +0.03] (med -0.06, n=3668) |
| 5d | +0.05 [-0.01, +0.10] (med -0.05, n=3381) | 0.0923 | 0.044 | +0.01 [-0.04, +0.06] (med -0.08, n=3663) |
| 10d | +0.00 [-0.08, +0.09] (med -0.07, n=3351) | 0.1002 | 0.0963 | -0.03 [-0.12, +0.05] (med -0.11, n=3624) |
| 20d | -0.05 [-0.17, +0.08] (med -0.11, n=3227) | 0.0999 | 0.1483 | -0.07 [-0.20, +0.06] (med -0.11, n=3488) |

Positive lift here with a losing trade = the pick was fine and the trade mechanics lost it. Negative lift = selection itself is the leak. Controls are 10 seeded names, same date and same trailing-20-session liquidity tier; selection uses only data at or before the signal date.
Converted to R with each call's own stop distance, the 5-session selection lift is +0.05 [-0.01, +0.12] (med -0.05, n=3381)R. Compare that with the entry layer and the cost layer in 1.1: the selection term is not big enough to pay for either.
Calls whose liquidity tier could not supply 10 measured controls are marked unavailable and excluded from lift: 3 filled calls.

### 3.2 Entry

- Filled **3384** of **3668** available calls (92.26%). Not filled: 284 (next session's high never reached the trigger).
- Entry slippage: mean 0.45 [+0.39, +0.52] (med 0.19, n=3384)%. Gap-through fills: 2117 of 3384 (62.56%).
- Fill vs signal close (chase), ADR units: +0.11 [+0.10, +0.13] (med +0.05, n=3384). Fill vs the trigger/pivot, ADR units: +0.11 [+0.10, +0.13] (med +0.05, n=3384). Fill-day close DCR: 0.47 [+0.45, +0.49] (med 0.45, n=3384); fill's position in the day's range: 0.55 [+0.53, +0.56] (med 0.56, n=3384).

### 3.3 Stop

- Stop distance: 1.06 [+1.03, +1.09] (med 0.94, n=3384) ADR. Stops hit: 1171 of 3384 filled (34.6%). Gap-through stops: 65.
- Stopped then recovered: **471** of 1171 (40.22%). +1R recovery: 458; +2R: 250; prior high: 221.
- Stop R cost vs a no-stop day-5 hold: +1.14 [+0.97, +1.31] (med +1.03, n=471)R. Post-stop max favourable excursion: +0.92 [+0.78, +1.08] (med +0.53, n=1171)R.
- MAE-before-MFE ordering: {'MFE_FIRST': 1125, 'MAE_FIRST': 1007}. (MAE_FIRST means the trade was in enough pain to stop before it ever showed +1R.)

### 3.4 Exit

- MFE: +1.01 [+0.96, +1.08] (med +0.60, n=3384)R. Captured R / MFE: median -0.3544 (mean -5.4003; the mean is distorted by small-MFE trades dividing a loss by a small positive MFE).
- Capture when MFE >= +1R: 0.25 [+0.20, +0.29] (med 0.32, n=1126). This is the read that matters for give-back.
- Gave back after +1R: 690 of 3384 filled; mean give-back 1.0661R.
- Exits after a reversal (MFE >= +1R, then exited below entry): 325.

### 3.5 Context tables

**By Lane**

| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |
|---|---|---|---|---|---|---|---|---|
| LEADER_PULLBACK | 3668 | 3384 | -0.16 [-0.22, -0.09] (med -0.35, n=3384) | +0.06 [-0.05, +0.17] (med -0.01, n=3381) | -0.09 [-0.10, -0.08] (med -0.05, n=3381) | -0.03 [-0.09, +0.02] (med +0.00, n=3381) | +0.01 [-0.01, +0.04] (med +0.00, n=3381) | -0.10 [-0.10, -0.10] (med -0.09, n=3381) |

**By Tier**

| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |
|---|---|---|---|---|---|---|---|---|
| 10to50cr | 2014 | 1870 | -0.17 [-0.25, -0.10] (med -0.36, n=1870) | +0.06 [-0.06, +0.17] (med -0.03, n=1869) | -0.09 [-0.10, -0.08] (med -0.05, n=1869) | -0.03 [-0.09, +0.04] (med +0.00, n=1869) | +0.01 [-0.02, +0.04] (med +0.00, n=1869) | -0.12 [-0.12, -0.12] (med -0.11, n=1869) |
| ge50cr | 1654 | 1514 | -0.13 [-0.23, -0.05] (med -0.32, n=1514) | +0.06 [-0.06, +0.18] (med +0.01, n=1512) | -0.09 [-0.11, -0.08] (med -0.05, n=1512) | -0.04 [-0.10, +0.02] (med +0.00, n=1512) | +0.02 [-0.01, +0.04] (med +0.00, n=1512) | -0.08 [-0.08, -0.08] (med -0.07, n=1512) |

**By State**

| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |
|---|---|---|---|---|---|---|---|---|
| CHOPPY | 2473 | 2272 | -0.13 [-0.22, -0.03] (med -0.32, n=2272) | +0.09 [-0.06, +0.22] (med +0.02, n=2269) | -0.10 [-0.11, -0.08] (med -0.05, n=2269) | -0.02 [-0.09, +0.05] (med +0.00, n=2269) | -0.00 [-0.04, +0.03] (med +0.00, n=2269) | -0.10 [-0.11, -0.10] (med -0.09, n=2269) |
| EXPANDING | 1195 | 1112 | -0.21 [-0.30, -0.12] (med -0.41, n=1112) | -0.01 [-0.15, +0.16] (med -0.08, n=1112) | -0.09 [-0.10, -0.07] (med -0.05, n=1112) | -0.06 [-0.15, +0.02] (med +0.00, n=1112) | +0.05 [+0.00, +0.09] (med +0.00, n=1112) | -0.10 [-0.11, -0.10] (med -0.09, n=1112) |

**By Phase**

| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |
|---|---|---|---|---|---|---|---|---|
| BOUNCE | 1328 | 1256 | -0.04 [-0.12, +0.05] (med -0.18, n=1256) | +0.24 [+0.10, +0.37] (med +0.13, n=1256) | -0.10 [-0.11, -0.08] (med -0.06, n=1256) | -0.08 [-0.14, -0.01] (med +0.00, n=1256) | -0.01 [-0.05, +0.02] (med +0.00, n=1256) | -0.09 [-0.10, -0.09] (med -0.08, n=1256) |
| FAILED_RALLY | 908 | 800 | -0.19 [-0.33, -0.04] (med -0.45, n=800) | +0.03 [-0.27, +0.32] (med +0.02, n=797) | -0.10 [-0.12, -0.07] (med -0.04, n=797) | -0.02 [-0.17, +0.14] (med +0.00, n=797) | -0.01 [-0.08, +0.05] (med +0.00, n=797) | -0.09 [-0.10, -0.09] (med -0.08, n=797) |
| FLUSH | 239 | 219 | -0.19 [-0.57, +0.24] (med -0.48, n=219) | +0.15 [-0.38, +0.61] (med +0.07, n=219) | -0.11 [-0.14, -0.07] (med -0.06, n=219) | -0.13 [-0.38, +0.08] (med +0.00, n=219) | -0.01 [-0.10, +0.10] (med +0.00, n=219) | -0.09 [-0.10, -0.09] (med -0.09, n=219) |
| ROTATION | 723 | 666 | -0.18 [-0.31, -0.07] (med -0.43, n=666) | -0.11 [-0.30, +0.08] (med -0.20, n=666) | -0.08 [-0.09, -0.07] (med -0.04, n=666) | +0.07 [-0.04, +0.17] (med +0.00, n=666) | +0.07 [+0.01, +0.12] (med +0.00, n=666) | -0.12 [-0.13, -0.12] (med -0.11, n=666) |
| TREND | 470 | 443 | -0.36 [-0.50, -0.22] (med -0.64, n=443) | -0.19 [-0.39, +0.04] (med -0.35, n=443) | -0.08 [-0.10, -0.07] (med -0.05, n=443) | -0.03 [-0.16, +0.08] (med +0.00, n=443) | +0.06 [-0.01, +0.13] (med +0.00, n=443) | -0.11 [-0.12, -0.10] (med -0.10, n=443) |

**By Ledger State**

| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |
|---|---|---|---|---|---|---|---|---|
| FLUSH | 239 | 219 | -0.19 [-0.57, +0.24] (med -0.48, n=219) | +0.15 [-0.38, +0.61] (med +0.07, n=219) | -0.11 [-0.14, -0.07] (med -0.06, n=219) | -0.13 [-0.38, +0.08] (med +0.00, n=219) | -0.01 [-0.10, +0.10] (med +0.00, n=219) | -0.09 [-0.10, -0.09] (med -0.09, n=219) |
| NORMAL | 2003 | 1883 | -0.17 [-0.24, -0.10] (med -0.38, n=1883) | +0.04 [-0.06, +0.16] (med -0.06, n=1883) | -0.09 [-0.10, -0.08] (med -0.05, n=1883) | -0.04 [-0.11, +0.02] (med +0.00, n=1883) | +0.03 [+0.00, +0.06] (med +0.00, n=1883) | -0.11 [-0.11, -0.11] (med -0.10, n=1883) |
| RECOVERY | 1039 | 942 | -0.14 [-0.27, -0.02] (med -0.29, n=942) | +0.13 [-0.06, +0.28] (med +0.13, n=942) | -0.10 [-0.13, -0.08] (med -0.05, n=942) | -0.06 [-0.15, +0.03] (med +0.00, n=942) | -0.02 [-0.07, +0.03] (med +0.00, n=942) | -0.09 [-0.10, -0.08] (med -0.08, n=942) |
| STRIKE | 387 | 340 | -0.10 [-0.31, +0.13] (med -0.32, n=340) | -0.09 [-0.64, +0.39] (med -0.11, n=337) | -0.08 [-0.11, -0.06] (med -0.04, n=337) | +0.16 [-0.07, +0.47] (med +0.00, n=337) | +0.00 [-0.11, +0.11] (med +0.00, n=337) | -0.09 [-0.09, -0.08] (med -0.08, n=337) |

**By Stop Distance**

| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |
|---|---|---|---|---|---|---|---|---|
| 1-2 ADR | 1337 | 1337 | -0.09 [-0.17, -0.01] (med -0.19, n=1337) | +0.09 [-0.01, +0.20] (med +0.02, n=1334) | -0.10 [-0.12, -0.09] (med -0.07, n=1334) | -0.01 [-0.04, +0.02] (med +0.00, n=1334) | +0.00 [-0.03, +0.04] (med +0.00, n=1334) | -0.07 [-0.07, -0.07] (med -0.07, n=1334) |
| 2-3 ADR | 145 | 145 | +0.03 [-0.08, +0.14] (med -0.02, n=145) | +0.30 [+0.13, +0.44] (med +0.21, n=145) | -0.15 [-0.20, -0.11] (med -0.08, n=145) | -0.01 [-0.03, +0.01] (med +0.00, n=145) | -0.07 [-0.16, +0.02] (med +0.00, n=145) | -0.04 [-0.05, -0.04] (med -0.04, n=145) |
| <1 ADR | 1890 | 1890 | -0.21 [-0.29, -0.14] (med -0.73, n=1890) | +0.02 [-0.12, +0.15] (med -0.09, n=1890) | -0.08 [-0.09, -0.07] (med -0.03, n=1890) | -0.05 [-0.14, +0.05] (med +0.00, n=1890) | +0.02 [-0.00, +0.05] (med +0.00, n=1890) | -0.13 [-0.13, -0.12] (med -0.12, n=1890) |
| >=3 ADR | 12 | 12 | -0.27 [-0.45, -0.06] (med -0.15, n=12) | +0.08 [-0.10, +0.24] (med -0.05, n=12) | -0.25 [-0.45, -0.03] (med -0.08, n=12) | +0.03 [+0.00, +0.06] (med +0.00, n=12) | -0.09 [-0.22, +0.05] (med -0.03, n=12) | -0.03 [-0.04, -0.02] (med -0.03, n=12) |

**By Chase**

| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |
|---|---|---|---|---|---|---|---|---|
| 0-0.5 ADR | 2025 | 2025 | -0.16 [-0.22, -0.09] (med -0.33, n=2025) | +0.07 [-0.03, +0.18] (med -0.01, n=2023) | -0.13 [-0.14, -0.13] (med -0.12, n=2023) | -0.02 [-0.07, +0.03] (med +0.00, n=2023) | +0.01 [-0.02, +0.04] (med +0.00, n=2023) | -0.09 [-0.10, -0.09] (med -0.09, n=2023) |
| 0.5-1 ADR | 76 | 76 | -0.00 [-0.27, +0.20] (med -0.09, n=76) | +0.44 [+0.06, +0.67] (med +0.46, n=75) | -0.38 [-0.41, -0.37] (med -0.37, n=75) | +0.01 [-0.12, +0.17] (med +0.00, n=75) | +0.01 [-0.08, +0.11] (med +0.00, n=75) | -0.06 [-0.07, -0.06] (med -0.06, n=75) |
| <=0 ADR | 1258 | 1258 | -0.15 [-0.25, -0.05] (med -0.39, n=1258) | +0.01 [-0.16, +0.17] (med -0.06, n=1258) | +0.00 [+0.00, +0.00] (med +0.00, n=1258) | -0.06 [-0.15, +0.04] (med +0.00, n=1258) | +0.01 [-0.02, +0.05] (med +0.00, n=1258) | -0.12 [-0.12, -0.11] (med -0.11, n=1258) |
| >1 ADR | 25 | 25 | -0.09 [-0.42, +0.40] (med -0.17, n=25) | +0.60 [+0.18, +1.13] (med +0.51, n=25) | -0.61 [-0.67, -0.57] (med -0.61, n=25) | +0.06 [-0.01, +0.21] (med +0.00, n=25) | -0.10 [-0.24, +0.10] (med +0.00, n=25) | -0.04 [-0.06, -0.03] (med -0.04, n=25) |

**By Days Since Flush**

| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |
|---|---|---|---|---|---|---|---|---|
| 0-3 | 838 | 742 | -0.15 [-0.33, +0.02] (med -0.36, n=742) | -0.02 [-0.29, +0.30] (med -0.11, n=739) | -0.09 [-0.10, -0.07] (med -0.04, n=739) | +0.03 [-0.11, +0.17] (med +0.00, n=739) | +0.02 [-0.05, +0.08] (med +0.00, n=739) | -0.09 [-0.09, -0.09] (med -0.08, n=739) |
| 11-30 | 1274 | 1208 | -0.12 [-0.21, -0.04] (med -0.32, n=1208) | +0.14 [+0.00, +0.26] (med +0.02, n=1208) | -0.09 [-0.11, -0.08] (med -0.06, n=1208) | -0.07 [-0.14, +0.01] (med +0.00, n=1208) | +0.01 [-0.03, +0.05] (med +0.00, n=1208) | -0.10 [-0.11, -0.10] (med -0.09, n=1208) |
| 4-10 | 827 | 759 | -0.13 [-0.27, +0.01] (med -0.26, n=759) | +0.18 [-0.03, +0.37] (med +0.22, n=759) | -0.10 [-0.14, -0.08] (med -0.06, n=759) | -0.07 [-0.18, +0.03] (med +0.00, n=759) | -0.04 [-0.10, +0.01] (med +0.00, n=759) | -0.09 [-0.10, -0.08] (med -0.08, n=759) |
| >30 | 729 | 675 | -0.25 [-0.38, -0.11] (med -0.52, n=675) | -0.12 [-0.32, +0.07] (med -0.30, n=675) | -0.08 [-0.09, -0.07] (med -0.04, n=675) | -0.00 [-0.11, +0.10] (med +0.00, n=675) | +0.08 [+0.03, +0.13] (med +0.00, n=675) | -0.12 [-0.13, -0.12] (med -0.11, n=675) |

**By Results Recent**

| Group | Calls | Filled | Net R (mean [CI], median, n) | Selection R | Entry R | Stop R | Exit R | Costs R |
|---|---|---|---|---|---|---|---|---|
| False | 3309 | 3309 | -0.16 [-0.22, -0.09] (med -0.35, n=3309) | +0.06 [-0.05, +0.17] (med -0.01, n=3306) | -0.09 [-0.10, -0.08] (med -0.05, n=3306) | -0.03 [-0.09, +0.02] (med +0.00, n=3306) | +0.01 [-0.01, +0.04] (med +0.00, n=3306) | -0.10 [-0.11, -0.10] (med -0.09, n=3306) |
| True | 75 | 75 | -0.13 [-0.36, +0.17] (med -0.31, n=75) | +0.17 [-0.17, +0.47] (med -0.05, n=75) | -0.13 [-0.17, -0.09] (med -0.07, n=75) | -0.02 [-0.18, +0.15] (med +0.00, n=75) | -0.06 [-0.15, +0.05] (med +0.00, n=75) | -0.09 [-0.10, -0.08] (med -0.08, n=75) |

**Setup types, owner's 15-session reconstructed window (no costs, no time stop)**

| Setup | n | Stopped | Stopped % | Reached +1R | +1R % | Median path R | Mean path R |
|---|---|---|---|---|---|---|---|
| BASE_ON_BASE | 39 | 33 | 84.62 | 1 | 2.56 | -1.0 | -0.7862 |
| UNDERCUT_RALLY | 31 | 19 | 61.29 | 8 | 25.81 | -1.0 | 0.4603 |
| MA_PULLBACK | 25 | 16 | 64.0 | 5 | 20.0 | -1.0 | 0.066 |
| HVC_RECLAIM | 18 | 11 | 61.11 | 2 | 11.11 | -1.0 | -0.1344 |
| MA_RECLAIM | 15 | 8 | 53.33 | 3 | 20.0 | -1.0 | 0.0947 |
| AVWAP_PP | 1 | 1 | 100.0 | 0 | 0.0 | -1.0 | -1.0 |

Any row with n < 20 is INSUFFICIENT-N. This cohort is the owner's screen, not the primary autopsy cohort: it is reconstructed after the fact, has no fill test, no costs and no time stop.

Router state/phase joined from `design\data\market_state_history_asof.jsonl` (742 as-of rows) on the latest session at or before each call. The `by_state` table uses the joined router state; `by_phase` uses its phase; `by_ledger_state` is the regime label the call itself carried. This file landed while the autopsy was running, so it is a late join and its own provenance (`recomputed_asof` / `persisted`) is carried per row in the source file.

Teacher/setup note: every saved ledger case is lane `LEADER_PULLBACK`; teacher labels are absent from the ledger. The only teacher-labelled decision file (`2026-10-30.jsonl`) is an after-session archive, so it is not joined here. The setup-type breakdown in this section is the reconstructed 129-row cohort, not the mechanical cohort.

## 4. Stopped-then-recovered: share and R cost

- 471 stopped trades later traded at or above +1R, +2R or the prior 20-session high within 10 sessions. That is 40.22% of stopped trades and 13.92% of all filled trades.
- Their actual net R: -1.15 [-1.16, -1.14] (med -1.13, n=471).
- Counterfactual (no stop, day-5 close) minus actual: +1.14 [+0.97, +1.31] (med +1.03, n=471)R. This is the R that the stop policy removed for this selected subset; it is **not** proof that removing the stop is right, because the same stop also truncates the left tail.
- Honest counterfactual across **all** 1171 stopped trades (not only the recovered ones): +0.10 [-0.04, +0.24] (med +0.09, n=1171)R. At the portfolio level that is 0.0354R per filled trade. The recovered-subset figure is conditional on recovery and must not be used as the policy effect.

## 5. Ranked review candidates

### 1. Cost drag (tier costs on every trade) — PROMISING

- Evidence: 3381 calls, mean -0.101 [CI [-0.1047, -0.0982]], median -0.090. Impact score (|mean| x n, R units): 342.8. total tier cost per trade; the saved-default understatement is only 0.0214R of it.
- Examples: RAMCOCEM 2026-01-19: entry 1065.4, stop 1053.0, fill 1065.4, exit stop on bar 1 at 1053.0, gross -1.0R, net -1.3841R, MFE 0.8145R, stop 0.5299 ADR, chase 0.0 ADR, recovered_1R=True, post_stop_max=6.9758R; JBCHEPHARM 2026-01-28: entry 1856.3, stop 1833.8, fill 1856.3, exit stop on bar 2 at 1830.0, gross -1.1689R, net -1.5372R, MFE 1.1911R, stop 0.5592 ADR, chase 0.0 ADR, recovered_1R=True, post_stop_max=3.3511R; TFCILTD 2025-10-16: entry 73.92, stop 73.0, fill 73.92, exit stop on bar 1 at 73.0, gross -1.0R, net -1.3591R, MFE 0.3152R, stop 0.7066 ADR, chase 0.0 ADR, recovered_1R=False, post_stop_max=0.5217R
- Counter-evidence: The saved ledger applies `tier_costs(None)` = 0.10%/0.15% to every name; this recompute applies the name's own trailing-20-session tier. Costs are real either way; the repair is a reporting/expectancy correction, not a way to turn a loss into a win. The total cost drag dominates the understatement.

### 2. Entry chase / gap-through — PROMISING

- Evidence: 3381 calls, mean -0.093 [CI [-0.1026, -0.0834]], median -0.052. Impact score (|mean| x n, R units): 313.4. fill above the signal close (negative entry delta); examples are losing high-chase fills.
- Examples: HCLTECH 2026-02-02: entry 1676.8, stop 1653.6, fill 1780.0, exit stop on bar 2 at 1642.0, gross -1.0918R, net -1.1253R, MFE 0.0008R, stop 3.5344 ADR, chase 3.0633 ADR, recovered_1R=False, post_stop_max=-1.1725R; SBIN 2026-02-02: entry 1028.7, stop 990.0, fill 1087.0, exit day-3 time stop on bar 3 at 1073.5, gross -0.1392R, net -0.167R, MFE 0.0289R, stop 4.6868 ADR, chase 2.9765 ADR; THELEELA 2026-10-14: entry 591.3, stop 573.5, fill 650.4, exit day-3 time stop on bar 3 at 622.75, gross -0.3596R, net -0.3967R, MFE 0.0R, stop 2.7263 ADR, chase 2.3046 ADR
- Counter-evidence: The buy-stop is what prevents a no-fill on strong breakouts; capping the chase converts some filled trades into not-filled trades, whose selection returns are in the all-calls column. The entry delta is measured against the signal close, not against a tradable pre-open price.

### 3. Selection has no reliable lift — UNPROVEN

- Evidence: 3381 calls, mean +0.052 [CI [-0.0106, 0.1172]], median -0.049. Impact score (|mean| x n, R units): 177.5. 5-session lift vs matched controls, converted to R with the call's own stop distance; examples are the worst-lift calls.
- Examples: TRIVENI 2026-07-20: entry 470.35, stop 458.25, fill 470.35, exit stop on bar 1 at 458.25, gross -1.0R, net -1.1724R, MFE 0.2851R, stop 0.6832 ADR, chase 0.0 ADR, recovered_1R=False, post_stop_max=-14.9091R; NATCOPHARM 2026-05-27: entry 1175.8, stop 1149.9, fill 1175.8, exit stop on bar 1 at 1149.9, gross -1.0R, net -1.112R, MFE 1.0077R, stop 0.6597 ADR, chase 0.0 ADR, recovered_1R=False, post_stop_max=-6.2471R; GREAVESCOT 2026-07-28: entry 238.68, stop 231.55, fill 238.68, exit stop on bar 2 at 231.55, gross -1.0R, net -1.1481R, MFE 0.5161R, stop 0.6242 ADR, chase 0.0 ADR, recovered_1R=False, post_stop_max=0.4446R
- Counter-evidence: The 1-session lift is small but positive; a faster entry/exit could monetise it. The 5/10/20-session lifts do not survive their CIs. This is an absence-of-edge finding, not proof that no setup can ever select.

### 4. Stop policy removes recovered winners — UNPROVEN

- Evidence: 1171 calls, mean +0.102 [CI [-0.0396, 0.2392]], median +0.093. Impact score (|mean| x n, R units): 119.8. all stopped trades re-held to the day-5 close with no stop.
- Examples: OFSS 2026-06-18: entry 9399.5, stop 9226.5, fill 9399.5, exit stop on bar 1 at 9200.0, gross -1.1532R, net -1.2873R, MFE 1.7081R, stop 0.5683 ADR, chase 0.0 ADR, recovered_1R=True, post_stop_max=10.8642R; SANSERA 2026-05-14: entry 2398.6, stop 2331.1, fill 2400.0, exit stop on bar 2 at 2331.1, gross -1.0R, net -1.1542R, MFE 0.1597R, stop 0.6718 ADR, chase 0.0137 ADR, recovered_1R=True, post_stop_max=8.5951R; BALKRISIND 2026-01-28: entry 2410.3, stop 2382.0, fill 2419.5, exit stop on bar 1 at 2382.0, gross -1.0R, net -1.2878R, MFE 0.1253R, stop 0.7598 ADR, chase 0.1871 ADR, recovered_1R=True, post_stop_max=9.48R
- Counter-evidence: Conditional subset: 471 stopped trades later reached +1R/+2R/prior high; their no-stop-minus-actual is +1.14 [+0.97, +1.31] (med +1.03, n=471)R. Removing the stop also removes the left-tail protection; the all-stopped effect is the honest portfolio counterfactual, and its CI is the test. A stopped-then-rallied path alone does not prove the stop policy is wrong.

### 5. Exit timing gives back MFE — UNPROVEN

- Evidence: 3381 calls, mean +0.012 [CI [-0.0123, 0.0382]], median +0.000. Impact score (|mean| x n, R units): 41.2. time3 exit minus the stop-rule counterfactual; examples are time/day5 exits that gave back a >= +1R MFE.
- Examples: ANTELOPUS 2026-10-22: entry 1005.7, stop 962.0, fill 1005.7, exit day-5 close on bar 5 at 1027.6, gross 0.5011R, net 0.3963R, MFE 5.0183R, stop 0.669 ADR, chase 0.0 ADR; TATVA 2026-10-13: entry 1841.3, stop 1782.1, fill 1841.3, exit day-5 close on bar 5 at 1890.1, gross 0.8243R, net 0.6823R, MFE 4.5997R, stop 0.5845 ADR, chase 0.0 ADR; RICOAUTO 2026-08-03: entry 142.07, stop 137.83, fill 142.07, exit day-5 close on bar 5 at 142.52, gross 0.1061R, net -0.0449R, MFE 3.7547R, stop 0.6022 ADR, chase 0.0 ADR
- Counter-evidence: The time3 rule also cuts trades that would have kept falling after day 3; the mean exit layer is positive (+0.01R), so the exit rule is not a net drag in this cohort. The give-back is concentrated in the subset that MFE'd >= +1R and then reversed.

**Observations vs hypotheses:** the numbers above are observations. The causal claims in 6.2 are hypotheses with named tests; none is a rule change.

**Insufficient cohorts:** any table cell with n < 20 is INSUFFICIENT-N and must not be read as an edge. The 'last 40 STRIKE' cohort and the 15-session SETUPS window are explicitly small/correlated.

## 6. Observations vs hypotheses, and what would have to be true

### 6.1 Observations (deterministic from this artifact)

1. The median saved ledger trade is a stop-out; the mean is negative but closer to zero because a small right tail pays for the many -1R stops. That shape is consistent with a breakout entry that is right occasionally and is cut at 1R.
2. Selection lift is statistically indistinguishable from zero at 5/10/20 sessions and slightly positive only at 1 session. The tool is not picking names that beat a random same-liquidity name by enough to pay for the entry and the costs.
3. Entry chase and stop distance are measurable per call; the tables separate their R contributions. Entry delta and true-tier costs are the two largest measured drags; the stop/exit rules roughly wash out in aggregate.
4. The saved ledger under-costs every row: `liquidityTier` is absent from all 7461 rows, so `tier_costs(None)` applies the cheapest tier. The recomputed costs use the name's own trailing turnover tier and are higher for small caps.
5. The 'last 40 STRIKE' window spans very few distinct sessions, so its -0.58R is a correlated burst, not an independent 40-trade sample; recomputing on the pinned snapshot gives a different mean because the ledger has advanced.
6. Router phase is not neutral: `TREND` is the worst phase (net -0.36R, n=443) and `BOUNCE` the best (net -0.04R, n=1256). Entry and cost drags are similar across phases, so the phase difference is carried by selection and stop outcomes, not by costs. Cohorts under n=100 are left out of this sentence.

### 6.2 Hypotheses (causal, testable; not established)

- **H1 (stop too tight relative to ADR):** stopped-then-recovered share and the stop-distance bucket table. The <1 ADR bucket is the worst net-R bucket; the all-stopped counterfactual is small. Test: widen the stop by a predeclared ADR multiple on a frozen baseline, same entries/exit, later sessions only.
- **H2 (entry too late):** entry delta is a measured -0.09R drag and gap-through fills are common. Test: predeclared entry cap at the pivot (no chase) vs current fill, including the not-filled opportunity cost.
- **H3 (exit gives back):** capture when MFE >= +1R and gave-back-after-1R counts. The aggregate exit layer is +0.01R, so the current evidence does **not** show a net exit drag. Test: predeclared partial at +1R or a trailing rule, same stops and entries, and report both the winners it keeps and the losers it carries.
- **H4 (cost drag):** cost R by tier. Test: re-cost the same trades with the true tier (done here) and compare with the saved summary; the difference is the understatement.

### 6.3 What would have to be true for an edge to show (plain words)

The tool would have to pick names whose forward move is better than a random same-liquidity name by more than the entry slippage plus costs, and it would have to keep enough of that move. Concretely: selection lift > 0 after controls; fill close enough to the signal that entry delta is small; stops wide enough that normal ADR noise does not remove the trade; an exit that captures a meaningful share of MFE; and costs that are computed on the real tier. If any one of those is negative enough to eat the others, the net R is negative even when the pick was good. This artifact measures each term separately so a proposed repair can be tested against a frozen baseline rather than argued from the headline hit rate.

## 7. Method, provenance and limits

- Bars: local NSE bhavcopy via `web/tools/bhav_store.py` (EQ preferred over BE, duplicates dropped by DATE1). No other price source.
- Fill rule: E1 buy-stop on the next session (high >= trigger, fill = max(trigger, next open)). The ledger's primary rule assumes fill at the trigger; this autopsy reports both the fill test and the assumed-fill source outcome.
- Exit rule: source rule `time3`: stop checked on every bar (stop-first on an ambiguous bar), day-3 close below entry + 0.5R exits at that close, else day-5 close.
- Costs: `snipe_ledger.tier_costs` on the name's trailing 20-session median turnover tier; unknown turnover is costed as `lt10cr` (the costly tier).
- Controls: seeded random draw of 10 names from the same date and trailing-20-session liquidity tier, call symbol excluded. Membership uses only data at or before the signal date. Seed = 0 plus a stable hash of date|symbol|tier|horizon.
- Confidence intervals: date-cluster bootstrap (resamples whole sessions, not individual trades), 2,000 draws for headline, 500 for tables.
- Split/bonus bars inside the holding window void the trade (0.55x / 1.80x close ratio), matching the source.
- **Unavailable, not filled in:** per-row publication timestamps for the ledger and track record; teacher labels for ledger rows; target prices in the ledger; actual intraday execution order (daily OHLC cannot prove tick order).
- **Not done:** no rule was changed or proposed as a change; no live/paper adoption; no data from after 2026-11-03; no `.env` read; no nightly run; no port touched.


# Regime history 2010–2026: index backfill, router extension and the equal-weight breadth lens

Attribution-ID: attr-satmaps-ds-r0-regime-2010-20261104-001

Generated 2026-11-04 for R0 of `design/research/ALPHA_RESEARCH_PLAN_2026-11-04.md`. Model: deepseek-v4.1-flash;
host: opencode run. Production is limited to the feed data file, the two history JSONL files, the new
`web/tools/breadth_regime.py`, the extension of `web/tools/market_state_history.py`, tests and this report. The router
definition (`web/tools/market_state.py`), the nightly path, `web/public/data`, the existing caches and the EP/IPO
studies were not changed. No git command was run; no environment file was read; the nightly was not executed and no
port process was touched.

## 1. Answer in one screen

| Item | Result |
|---|---|
| Index feed rows | **2,983 → 12,021** (9,038 fetched this run; every pre-run row kept byte-for-byte: 0 missing, 0 OHLC changes, 2,983/2,983 `first_seen_at` preserved) |
| NIFTY 500 history | **2010-06-01 → 2026-11-04**, 4,076 rows, no duplicate dates, no non-positive closes |
| NIFTY 50 history | **2010-06-01 → 2026-11-04**, 4,076 rows |
| MIDCAP 150 / SMALLCAP 250 | **2019-01-14 → 2026-11-04**, 1,934 / 1,935 rows; NSE serves nothing usable earlier |
| Router history | **3,900 rows, 2011-01-03 → 2026-11-03**; 3,158 new `recomputed_asof` rows prepended, 742 existing rows kept unchanged (2 `persisted`, 740 `recomputed_asof`) |
| Router known coverage | first known row **2011-07-06**; 126 warm-up sessions in 2011, 168 warm-up rows inherited in 2023–24, 4 `UNKNOWN` rows from a bhav-store gap (2022-05-04..09) |
| Breadth history | **4,045 rows, 2010-06-10 → 2026-11-04**; first label **2011-03-24** (199 warm-up sessions), exactly 1 `UNKNOWN_DATA` (2022-05-04) |
| Breadth label split (all rows) | EXPANDING 1,623 (40.1%), NEUTRAL 1,598 (39.5%), CONTRACTING 624 (15.4%), UNKNOWN_WARMUP 199, UNKNOWN_DATA 1 |
| Episodes | 2014, 2017, 2020-21, 2023-24 read right in both lenses; 2015-16, Mar-2020 and 2025 are flagged below (breadth label lag / grind-down) |
| Tests | **13 new passed** (breadth + feed); existing router/state suites **16 + 34 passed**; index-history feed subset **11 passed** |

One deliberate, documented deviation from the brief's wording: the brief says “equal-weight universe index (median
daily return chained)”. A median-chained level is not an equal-weight index and declines 25–60% every calendar year,
including booms (2014 mean chain **+89.5%** vs median chain **−13.8%**; 2021 **+60.9%** vs **−29.6%**). The row's
`eq_index` is therefore the true equal-weight (mean) chain; the median chain is stored as `median_eq_index` for
audit, and both daily inputs (`mean_return_pct`, `median_return_pct`) are in every row. Section 5.2 gives the
evidence; this is the only place where the implementation departs from the brief's literal wording.

## 2. Index history backfill (item 1)

Command (exactly the brief's range; the feed merges rather than replaces):

```text
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/feeds/index_history.py --since 2010-06-01 --until 2023-10-31
```

Backup before the run: `design/agent_briefs/_index_history_pre_r0.jsonl` (2,983 rows) and
`design/agent_briefs/_index_history_pre_r0.meta.json`.

| Index | Rows | First | Last |
|---|---:|---|---|
| NIFTY 50 | 4,076 | 2010-06-01 | 2026-11-04 |
| NIFTY 500 | 4,076 | 2010-06-01 | 2026-11-04 |
| NIFTY MIDCAP 150 | 1,934 | 2019-01-14 | 2026-11-03 |
| NIFTY SMALLCAP 250 | 1,935 | 2019-01-14 | 2026-11-04 |

Feed status is **PARTIAL**, not OK, because the union of index dates includes the two smaller indices' 2019+ sessions
and neither exists before 2019-01-14: 2,142 MIDCAP and 2,141 SMALLCAP dates are missing versus the union. NIFTY 50
and NIFTY 500 have **zero** missing dates versus the union. The run made 56 requests (14 yearly chunks × 4 indices)
through the polite client; 4,282 response rows were rejected by the validator (missing/zero close, high below low, or
close outside the high-low range) — per the feed contract they were dropped and counted, never repaired. The effect
is that the two smaller indices start at their usable 2019 history; the NIFTY 50 and 500 series, which the router
uses, are complete from 2010-06-01. (`Likely:` the rejected pre-2019 rows are placeholders the endpoint returns for
indices that did not exist; the feed only reports the rejection counts, not the reason.)

Spot values for NIFTY 500 (a second-route plausibility check, not a statistical test): 4,149.10 on 2010-06-01;
9,490.65 on 2017-12-29; 6,243.00 on 2020-03-23; 14,996.20 on 2021-12-31. The served names switch between the old
`CNX NIFTY` / `S&P CNX NIFTY` spellings and the current `NIFTY 50` over the 16 years; the stored `index` key is the
requested display name, and the row-level `served_name` keeps the source spelling.

Merge-only verification against the backup: 2,983/2,983 keys still present, 0 changed OHLC values, 2,983/2,983
`first_seen_at` stamps preserved, total row count 12,021. The registry's declared `coverage_start` for this feed is
still 2023-11-01 (`tools/feeds/feed_registry.py`); it is outside this brief's edit allowlist, so it was not changed
and now understates the actual coverage.

## 3. Router history 2011–2026 (item 2)

### 3.1 Method

`web/tools/market_state_history.py` was extended, not redefined:

- `compute_history` still calls `market_state.compute_series(inp, upto=chunk_end)` in 400-session chunks. Each chunk
  now loads **1,100 sessions** ending at that chunk's last session (400 + the 700-row `regime.LOAD_SESSIONS` base).
  The extra overlap is load-bearing: the W3 flush rule cannot judge its first 260 panel rows, so the old 700-row
  window with 400-session chunks missed a flush just inside the overlap and reset `days_since_flush` at the chunk
  boundary (the first 2011–2023 build showed `dsf` 115 on 2012-08-10, then `null` on 2012-08-13; the corrected build
  gives 116). With 1,100 rows the first returned row has 700 prior rows, 440 of them judgeable; the longest true
  `days_since_flush` in the final 2011–2026 result is **216**, inside that margin. Every row still reads only bars
  dated on or before its own session. The no-look-ahead contract is unchanged.
- `bhav_sessions` / `all_bhav_sessions` now read the **CSV store calendar** (2010-06-10 onward) instead of the wide
  memmap calendar (2015-01-01 onward). The memmap is a cache; the CSVs are the store.
- New `_inputs_with_window` keeps the wide memmap path when it covers the requested window, and otherwise builds
  the window from the bhav CSVs (`breadth_regime.window_frames`, EQ preferred over BE, same turnover units). Without
  this, every 2011–2014 row would have been reported as warm-up for the wrong reason (no frame rows), and a chunk
  ending in early 2015 would have had fewer than 271 rows behind its early sessions.
- New `extend_history` implements the brief's “existing rows unchanged” rule: it loads the current file, computes
  only sessions strictly before the current first session, and re-writes the existing rows verbatim. The run
  reported `existing_rows_unchanged: true`.
- Warm-up is still `UNKNOWN_WARMUP` with the short input named in `warmup_inputs`. A new distinction was added: if
  the bhav store has more than the 271-session minimum but the W3 inputs are non-finite on a session (no measurable
  liquid universe), the row is `UNKNOWN` with an `input_gaps` reason, not warm-up. This reclassified the four
  2022-05-04..09 rows created by the truncated bhav file (section 6.2).

Command:

```text
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe web/tools/market_state_history.py --extend --start 2011-01-01 --end 2023-10-31
```

Output: **3,158 rows added, 742 existing rows kept, 3,900 total, 2011-01-03 → 2026-11-03**; 126 new rows are
`UNKNOWN_WARMUP`, 4 are `UNKNOWN`, the rest are known. The run reported no persisted/recomputed mismatches.

### 3.2 Consistency with the existing rows

The 742 rows dated 2023-11-01..2026-11-03 were not recomputed. A second-route check against the published tables in
`design/research/ROUTER_HISTORY_DISAGREEMENT_2026-11-04.md` reproduces them exactly:

| Field | This file (2023-11-01..2026-11-03) | Published |
|---|---|---|
| Router | CHOPPY 390, EXPANDING 184, UNKNOWN_WARMUP 168 | same |
| Phase | BOUNCE 267, FAILED_RALLY 167, FLUSH 88, ROTATION 117, TREND 60, UNKNOWN 43 | same |
| Provenance | persisted 2, recomputed_asof 740 | same |
| 2026-10-30 | CHOPPY / FAILED_RALLY / dsf 4 / persisted | same |
| 2026-11-03 | CHOPPY / BOUNCE / dsf 6 / persisted | same |

The 168 inherited warm-up rows (40 in 2023, 128 in 2024) are now measurable in principle — the backfilled index has
more than 200 sessions before them — but promoting them would rewrite existing rows, which the brief forbids. They
stay labelled and must not be pooled with known sessions. A future full rebuild can promote them.

### 3.3 Router by year

Percentages are of known sessions (EXPANDING + CHOPPY); warm-up and `UNKNOWN` rows are shown separately.

| Year | Sessions | EXPANDING | CHOPPY | UNKNOWN_WARMUP | UNKNOWN | EXPANDING share of known |
|---|---:|---:|---:|---:|---:|---:|
| 2011 | 246 | 17 | 103 | 126 | 0 | 14.2% |
| 2012 | 247 | 102 | 145 | 0 | 0 | 41.3% |
| 2013 | 246 | 94 | 152 | 0 | 0 | 38.2% |
| 2014 | 243 | 190 | 53 | 0 | 0 | 78.2% |
| 2015 | 247 | 86 | 161 | 0 | 0 | 34.8% |
| 2016 | 244 | 148 | 96 | 0 | 0 | 60.7% |
| 2017 | 248 | 217 | 31 | 0 | 0 | 87.5% |
| 2018 | 244 | 87 | 157 | 0 | 0 | 35.7% |
| 2019 | 244 | 121 | 123 | 0 | 0 | 49.6% |
| 2020 | 250 | 80 | 170 | 0 | 0 | 32.0% |
| 2021 | 248 | 212 | 36 | 0 | 0 | 85.5% |
| 2022 | 246 | 58 | 184 | 0 | 4 | 24.0% |
| 2023 | 245 | 118 | 87 | 40 | 0 | 57.6% |
| 2024 | 248 | 79 | 41 | 128 | 0 | 65.8% |
| 2025 | 248 | 39 | 209 | 0 | 0 | 15.7% |
| 2026 | 206 | 66 | 140 | 0 | 0 | 32.0% |

The router's shape matches the owner's premise and the known macro story: 2014, 2017 and 2021 are expansion years
(78%, 88%, 86% of known sessions); 2015, 2018, 2022 and 2025 are chop/correction years (65%, 64%, 75%, 84% CHOPPY);
2020 is only 32% EXPANDING because the index stayed below its 200-session mean through the COVID crash and much of
the recovery; 2023–24 expands again. 2011 is a half-year measurement (first known row 2011-07-06) and reads 86%
CHOPPY in its measurable part, consistent with a bear year.

## 4. Breadth regime (item 3)

### 4.1 Definitions

`web/tools/breadth_regime.py` writes one row per bhav session to
`design/data/breadth_regime_history.jsonl` and exposes `load_history`, `breadth_map`, `window_frames`,
`session_metrics`, `label_at`, `compute_history` and `write_history`.

- **Universe:** `regime.liquid_row` — 20-session median turnover ≥ ₹10 Cr, close ≥ ₹20, non-ETF with a trailing
  250-session median daily range ≥ 0.4%. This is the same liquid universe as the W3 breadth context, so the two
  lenses are comparable. The bhav store keeps delisted names (survivorship-complete by construction); the ETF list
  is current, the same caveat as the router.
- **`pct_above_50d` / `pct_above_200d`:** percent of the liquid universe closing above its own 50/200-session simple
  mean (45/180 minimum observations, the same rule as `market_state._breadth`).
- **`eq_index`:** daily cross-sectional **mean** return of the liquid universe, each return clipped to ±20%
  (`regime.CLIP`), chained from 100.0 on 2010-06-10. **`median_eq_index`:** the same chain built from the median
  return (the brief's literal parenthetical), stored for audit.
- **`new_52w_highs` / `new_52w_lows`:** liquid members whose close is above the highest / below the lowest close of
  the prior 250 sessions (200 minimum observations). `hilo_universe` is the number with a measurable 52-week range.
- **`label` (PROVISIONAL):** EXPANDING when `eq_index` > its 50-session mean, that mean > its 200-session mean and
  `pct_above_50d` ≥ 50; CONTRACTING when `eq_index` < its 50-session mean, that mean < its 200-session mean and
  `pct_above_50d` < 50; NEUTRAL otherwise. `UNKNOWN_WARMUP` until the eq index has a 200-session mean, and
  `UNKNOWN_DATA` when the trend inputs exist but the session's breadth input is unmeasurable (fewer than the
  PROVISIONAL floor of 100 members).
- **As-of:** every value at session t uses bars dated on or before t. The per-stock 50/200/250-session windows are
  trailing; the eq chain is a forward prefix; the label uses only the prefix's own means. The tests prove that
  removing future bars or appending 60 later bars does not change a row.

The anchor date is 2010-06-10 (first bhav session). The builder walks 400-session chunks and loads 700 sessions per
chunk, so every emitted row has at least 300 prior rows behind it.

### 4.2 Why the label uses the mean chain, not the median chain

The brief's wording was “equal-weight universe index (median daily return chained)”. The data show why a
median-chained level cannot serve as the equal-weight index: the cross-sectional mean is above the median nearly
every day, so chaining the median compounds a persistent negative drift. Calendar-year changes from this build:

| Year | Mean chain (`eq_index`) | Median chain (`median_eq_index`) |
|---|---:|---:|
| 2014 | **+89.5%** | −13.8% |
| 2017 | **+61.1%** | −23.7% |
| 2021 | **+60.9%** | −29.6% |
| 2025 | **−3.4%** | −32.2% |

A level that falls 14–37% in every year, including the strongest small-cap booms, is a skew artifact, not a regime
lens; its own 50/200-session means would classify nearly every year as CONTRACTING. The mean chain is the actual
equal-weight portfolio return and is used for the label. `median_eq_index`, `mean_return_pct` and
`median_return_pct` remain in every row so a future study can test the literal variant. This is a documented
judgment call, not a silent change.

### 4.3 Breadth by year

Percentages are of labelled sessions.

| Year | Sessions | EXPANDING | NEUTRAL | CONTRACTING | UNKNOWN_WARMUP | UNKNOWN_DATA | EXPANDING share of known |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2010 | 144 | 0 | 0 | 0 | 144 | 0 | — |
| 2011 | 246 | 0 | 61 | 130 | 55 | 0 | 0.0% |
| 2012 | 247 | 96 | 144 | 7 | 0 | 0 | 38.9% |
| 2013 | 246 | 39 | 116 | 91 | 0 | 0 | 15.9% |
| 2014 | 243 | 193 | 50 | 0 | 0 | 0 | 79.4% |
| 2015 | 247 | 131 | 116 | 0 | 0 | 0 | 53.0% |
| 2016 | 244 | 126 | 116 | 2 | 0 | 0 | 51.6% |
| 2017 | 248 | 187 | 61 | 0 | 0 | 0 | 75.4% |
| 2018 | 244 | 31 | 109 | 104 | 0 | 0 | 12.7% |
| 2019 | 244 | 0 | 115 | 129 | 0 | 0 | 0.0% |
| 2020 | 250 | 88 | 125 | 37 | 0 | 0 | 35.2% |
| 2021 | 248 | 192 | 56 | 0 | 0 | 0 | 77.4% |
| 2022 | 246 | 83 | 119 | 43 | 0 | 1 | 33.9% |
| 2023 | 245 | 142 | 100 | 3 | 0 | 0 | 58.0% |
| 2024 | 248 | 188 | 60 | 0 | 0 | 0 | 75.8% |
| 2025 | 248 | 55 | 159 | 34 | 0 | 0 | 22.2% |
| 2026 | 207 | 72 | 91 | 44 | 0 | 0 | 34.8% |

The equal-weight index annual change and average breadth give the context the label alone hides:

| Year | `eq_index` change | Avg `pct_above_50d` | Avg net new 52w highs |
|---|---:|---:|---:|
| 2011 | −35.4% | 31.5 | −66 |
| 2012 | +43.2% | 55.7 | +13 |
| 2013 | −3.7% | 42.4 | −36 |
| 2014 | +89.5% | 65.0 | +72 |
| 2015 | +31.4% | 49.7 | +15 |
| 2016 | +10.2% | 51.1 | +14 |
| 2017 | +61.1% | 61.0 | +51 |
| 2018 | −26.5% | 34.8 | −48 |
| 2019 | −13.8% | 41.1 | −55 |
| 2020 | +40.1% | 59.3 | −1 |
| 2021 | +60.9% | 64.7 | +65 |
| 2022 | +5.7% | 52.7 | +7 |
| 2023 | +51.2% | 66.5 | +36 |
| 2024 | +28.2% | 60.5 | +45 |
| 2025 | −3.4% | 49.5 | +1 |
| 2026 | +5.6% | 50.8 | +5 |

## 5. Episode plausibility (item 4)

The windows below are the tight episode windows, not calendar years where the episode straddles a year boundary.

| Episode | Window | Router | Breadth | Verdict |
|---|---|---|---|---|
| 2014 rally | 2014 | 78.2% EXPANDING of known | 79.4% EXPANDING; eq +89.5%; avg 65.0% above 50d; avg +72 net highs; max DD −8.5% | **Reads right** in both lenses |
| 2015-16 correction | 2015-12-01..2016-03-31 | 14.8% EXPANDING (85% CHOPPY) | eq DD −23.7%; avg 37.3% above 50d; avg −25 net highs; labels 33.3% EXP / 64.2% NEU / 2.5% CON | **Right drawdown, label lag:** only 2 CONTRACTING sessions because the rule requires a confirmed 50/200 death cross |
| 2017 small-cap boom | 2017 | 87.5% EXPANDING | 75.4% EXPANDING; eq +61.1%; avg 61.0% above 50d; avg +51 net highs | **Reads right** |
| 2018 small-cap crash | 2018 | 35.7% EXPANDING (64.3% CHOPPY) | 12.7% EXPANDING / 44.7% NEUTRAL / 42.6% CONTRACTING; eq −26.5%, max DD −36.4%; avg −48 net highs | **Reads right** |
| Mar-2020 crash | 2020-02-01..2020-04-30 | 17.2% EXPANDING (82.8% CHOPPY) | eq DD −42.4%; avg 22.0% above 50d; avg −129 net highs; labels 13.8% EXP / 43.1% NEU / 43.1% CON | **Right drawdown, label lag** (fast crash: death cross arrives late) |
| 2020-21 boom | 2020-05..2021-12 | 2021: 85.5% EXPANDING | 2020 May-Dec: 47.3% EXPANDING, avg 70.2% above 50d; 2021: 77.4% EXPANDING, eq +60.9%, avg +65 net highs | **Reads right** |
| 2022 chop | 2022 | 24.0% EXPANDING (75.6% CHOPPY of known) | 33.9% EXP / 48.6% NEU / 17.6% CON; eq +5.7% but max DD −9.6%; avg +7 net highs | **Reads right** (chop, no trend) |
| 2023-24 boom | 2023-01..2024-12 | 60.6% EXPANDING of known (168 inherited warm-up rows) | 66.9% EXPANDING; eq +51.2% (2023) and +28.2% (2024); avg +41 net highs | **Reads right**, with the warm-up caveat |
| 2025 correction | 2025 | 15.7% EXPANDING (84.3% CHOPPY) | 22.2% EXP / 64.1% NEU / 13.7% CON; eq −3.4%, max DD −8.1%; avg 49.5% above 50d; median stock buy-and-hold −17.0% | **Partially right / flagged:** the grind-down is visible in the median stock and in Jan-Mar CONTRACTING, but the rebalanced equal-weight index finished near flat and the annual label is NEUTRAL-heavy |
| 2026 YTD | 2026-01-01..2026-11-04 | 32.0% EXPANDING | 34.8% EXP / 44.0% NEU / 21.3% CON; eq +5.6%, max DD −10.9% | Consistent with chop and the Feb/Jul bursts |

### 5.1 Flags

1. **2015-16 and Mar-2020: the breadth label lags a fast drawdown.** The CONTRACTING rule needs both the index
   below its 50-day mean and the 50-day mean below the 200-day mean. A V-shaped crash spends most of its price
   decline in NEUTRAL before the death cross confirms. The raw inputs (`pct_above_50d`, net new highs) show the
   stress immediately; the 3-state label does not. This is a definitional limitation of the PROVISIONAL rule, not
   a data fault. Do not use the label alone as a risk gate.
2. **2025 reads NEUTRAL, not CONTRACTING, for most of the year.** The router was 84.3% CHOPPY and the median stock
   fell 17.0% buy-and-hold, but the daily-rebalanced equal-weight index lost only 3.4% and repeatedly reclaimed
   its 50-day mean, so 64.1% of sessions are NEUTRAL and only 13.7% CONTRACTING. The correction is in the breadth
   *inputs*, not the annual label share. This is the clearest case where the two lenses disagree and both are
   describable: the index chop is a router fact; the typical-stock drawdown is a breadth-input fact.
3. **2019 has zero EXPANDING days** despite a positive large-cap year. The equal-weight, small/mid-heavy universe
   was still in the post-2018 bear: eq −13.8%, avg `pct_above_50d` 41.1, avg −55 net new highs. This is by design
   (the lens measures the stock universe, not the cap-weighted Nifty), not a bug.
4. **2011 is a half-year router measurement.** 126 sessions are warm-up; the first known row is 2011-07-06. The
   14.2% EXPANDING share is Jul-Dec only and should not be read as a full-year rate. The breadth lens starts
   earlier (first label 2011-03-24) but 2010 is entirely warm-up (144 sessions).
5. **2023-24 router coverage is inherited, not re-measured.** 168 rows (40 in 2023, 128 in 2024) stay
   UNKNOWN_WARMUP because the brief required existing rows unchanged. The backfilled feed would now support most of
   them; a future rebuild can promote them. Until then, the 57.6%/65.8% EXPANDING shares are of the measurable
   subset only.
6. **2022-05-04 is a bhav-store defect, not a regime reading.** The file
   `data/bhavcopy/sec_bhavdata_full_04052022.csv` holds only 10 symbols (the wide store's median session has 1,690).
   The router therefore has 4 `UNKNOWN` sessions (2022-05-04..09; the W3 three-day sum needs three valid days) and
   the breadth file has 1 `UNKNOWN_DATA` (2022-05-04). The equal-weight chain carries the level forward on the
   missing day so one truncated file does not poison 200 sessions of its own 50/200-day means. Repairing the bhav
   file is outside this brief's allowlist.

## 6. Tests (item 5)

New file `web/tools/test_breadth_regime.py`:

- `test_no_look_ahead_breadth_metrics` — five real sessions (2011-08-18 and 2014-05-16 from the CSV-only era;
  2018-10-26, 2020-03-23 and 2025-02-28 from the wide store). Each row is computed from one 700-session window
  ending t+60, then from the same frames truncated at t; all metric fields are identical.
- `test_append_does_not_change_earlier_breadth_rows` — finalizing the first 300 synthetic sessions and all 400
  gives identical `eq_index`, `median_eq_index` and `label` for the first 300.
- `test_reader_round_trip_and_breadth_map`, `test_label_rule_is_the_documented_three_state_rule`,
  `test_history_file_covers_2010_and_marks_the_2022_data_gap` — readers and the PROVISIONAL rule.
- `test_router_extend_preserves_existing_rows` — the append-only extension stops before the current first row and
  keeps existing row dicts byte-equivalent.
- `test_router_window_uses_csvs_before_the_wide_store` — a 2014 session gets a CSV window longer than the 700-row
  base ending on that session, so pre-2015 router rows are not warm-up for the wrong reason.

New file `tools/feeds/test_index_history_r0.py`:

- `test_row_count_never_shrinks_and_old_rows_survive` — an incremental run keeps every old key and grows the file;
  a following failed run leaves the data file untouched.
- `test_real_index_history_reaches_2010` — the real NIFTY 500 series starts at or before 2010-06-01 and has more
  than 4,000 rows.

Runs (from `SatMaps/`, with the brief's `--basetemp` convention):

| Command | Result |
|---|---|
| `pytest web/tools/test_breadth_regime.py tools/feeds/test_index_history_r0.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r0` | **13 passed** in 190.8 s |
| `pytest web/tools/test_market_state_history.py tools/testlab/polykit/test_state_history_source.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r0_router` | **16 passed** in 444.2 s |
| `pytest web/tools/test_market_state.py web/tools/test_regime_asof.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r0_state` | **34 passed** in 80.3 s |
| `pytest tools/feeds/test_feeds.py tools/feeds/test_feeds_w2.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r0_feeds -k index_history` | **11 passed**, 164 deselected in 6.7 s |

## 7. Limits

- **Point-in-time provenance of the index feed is still not proven.** The backfilled rows carry
  `first_seen_at >= 2026-10-31`; the as-of claim is about the dates on the bars, not about what a subscriber could
  have seen on each afternoon. The same limit was stated for the 2023-11+ history and is unchanged by the backfill.
- **The ETF exclusion and the bhav store membership are current, not dated.** The router inherits that assumption;
  the breadth lens inherits it too. The store keeps delisted names, so survivorship is handled at the symbol level,
  but an ETF that existed only in 2012 is not in today's ETF list.
- **The breadth label is a trend-alignment label, not a drawdown or risk label.** It requires a confirmed 50/200
  cross, so fast corrections read NEUTRAL. The raw inputs (breadth %, net new highs, median return) are in the rows
  precisely so a study can use them without the label.
- **The breadth index is a daily-rebalanced equal-weight portfolio** of the liquid universe, not a buy-and-hold
  index. Rebalancing adds return in choppy, mean-reverting markets (2025: chain −3.4% vs median stock −17.0%) and
  can differ from a buy-and-hold equal-weight portfolio. The brief asked for a chained daily index; this is one.
- **No definition change to the router.** The extension uses the current R81 default through the same
  `compute_series` path. The two known definition properties (the reclaim bridge can override a missing trend test;
  `FAILED_RALLY` outside the post-flush window is an explicit assumption) are unchanged.
- **The feed registry still declares 2023-11-01 coverage** and `tools/feeds/index_history.py` still describes the
  feed as “from 2023-11-01”. Both files are outside the brief's allowlist and were left untouched; only the data
  file and meta reflect the backfill.

## 8. Reproduction

```text
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/feeds/index_history.py --since 2010-06-01 --until 2023-10-31
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe web/tools/market_state_history.py --extend --start 2011-01-01 --end 2023-10-31
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe web/tools/breadth_regime.py --start 2010-06-10
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_breadth_regime.py tools/feeds/test_index_history_r0.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r0
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_market_state_history.py tools/testlab/polykit/test_state_history_source.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r0_router
C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe -m pytest web/tools/test_market_state.py web/tools/test_regime_asof.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r0_state
```

Outputs:

- `design/data/feeds/index_history.jsonl` — 12,021 rows, 2010-06-01 → 2026-11-04 (NIFTY 50/500 from 2010-06-01;
  MIDCAP/SMALLCAP from 2019-01-14).
- `design/data/market_state_history_asof.jsonl` — 3,900 rows, 2011-01-03 → 2026-11-03.
- `design/data/breadth_regime_history.jsonl` — 4,045 rows, 2010-06-10 → 2026-11-04.

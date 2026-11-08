# Setup Analytics — Methodology and Parquet Data Review

Attribution-ID: attr-satmaps-setup-analytics-review-20260922-001

Date: 2026-09-22  
Decision status: **Needs revision before S1/S2 execution**  
Reviewed plan: `design/SETUP_ANALYTICS_PLAN_2026-09-22.md`

## Answer

The proposed analytics architecture and HTML visualization are worth building, but the historical shortlist is not yet methodologically or data-valid. Keep the family × horizon matrix, condition split, trend view and evidence shortlist. Before calculating or ranking setup performance, fix market-calendar outcomes, corporate-action and identity continuity, the 2025 source gap, regime-field semantics, event-data availability and the definition of R.

This review combines:

1. the methodology review of the proposed plan; and
2. direct inspection and validation of `history/panel_16y.parquet`, `history/breadth_16y.parquet` and `history/regime_16y.parquet`.

No analytics code, ranking rule, detector, risk input or runtime HTML was changed.

## 1. Intended question

The desired layer should answer:

- How did each setup family behave over short, medium and long holding horizons?
- How did the result change across Indian market conditions?
- Is the observed result persistent, decaying, era-specific or based on too little evidence?
- Which setups deserve further research?

It must not silently change those questions into:

- Which cell has the highest in-sample result?
- Which holding horizon happened to win after all horizons were inspected?
- What would a trade have earned when only forward price movement was measured?
- Which setup should automatically alter the live Radar?

## 2. What is good in the plan

Retain these decisions:

- Reuse existing detector implementations rather than create a second definition.
- Separate family, horizon and market condition.
- Show sample size and distributions rather than a bare average.
- Keep raw signal rows in parquet and embed aggregates only.
- Keep the analytics Lab read-only and separate from the live Radar ranking.
- Use a matrix → condition comparison → historical trend → evidence shortlist workflow.
- Disclose thin cells and unclassified history instead of hiding them.
- Require deterministic builds, as-of tests, independent recomputation and final rendered-browser review.

## 3. Methodology corrections required

### 3.1 Separate a signal study from a trade simulation

The plan defines `R = forward return / stop_pct`. That is **risk-normalized forward movement**, not realized trade R.

A trade simulation additionally requires:

- entry rule and entry timestamp;
- proof the entry was reached and fillable;
- gap-through handling;
- stop priority when target and stop occur within the same daily bar;
- suspension and missing-session handling;
- exit rule;
- transaction costs, taxes and slippage;
- liquidity/participation constraints.

Recommended two-mode contract:

| Mode | Measures | Allowed claim |
|---|---|---|
| Signal study | forward return, benchmark-relative return, risk-normalized movement, MFE and MAE | “What happened after the setup?” |
| Trade simulation | explicit entry, fill, stop, exit, cost and suspension path | “What would this declared strategy have returned?” |

Build the signal study first. Do not call median risk-normalized movement “expectancy”; expectancy is a mean outcome under a specified execution policy.

### 3.2 Predeclare horizons and prevent winner selection

The shortlist rule accepts a positive median at 21D **or** 63D. Selecting whichever horizon wins after inspecting all horizons creates a multiple-selection problem.

Required:

- define one primary horizon per family before reading results;
- mark other horizons exploratory;
- retain a chronological held-out period;
- disclose the number of families, horizons, regimes and sub-buckets tested;
- apply an explicit multiple-testing policy to confirmatory claims.

### 3.3 Replace the universal shortlist with evidence classes

The proposed “positive overall, never negative in a sufficiently populated regime, stable across halves” rule can reject useful condition-specific setups and accept weak bull-market exposure.

Use four evidence classes:

1. **Broadly consistent** — clears the predeclared horizon and uncertainty gates across relevant conditions.
2. **Condition-specific** — evidence exists only in named regimes or liquidity/volatility states.
3. **Insufficient evidence** — sample, history, independence or data coverage is inadequate.
4. **Historically weak** — the predeclared evaluation is adverse with adequate evidence.

The shortlist should rank **strength of evidence**, not only the highest median.

### 3.4 Add a baseline

Report:

- raw setup return;
- return versus a broad Indian benchmark;
- return versus its sector/theme benchmark where available;
- return versus a matched eligible-stock cohort with similar date, liquidity, price and regime.

A positive raw return in a broad bull market is not setup-specific evidence.

### 3.5 Deduplicate setup episodes

“Every symbol-session where a family fires” can count a multi-day setup repeatedly.

The signal tape should carry:

- `signal_id`;
- `episode_id`;
- first detection date;
- last active date;
- detector ID and detector version;
- re-entry/cooldown rule;
- overlapping family memberships.

Display signal rows, distinct episodes, symbols and independent market dates separately. Statistical resampling should cluster by episode and market-time block, not treat every row as independent.

### 3.6 Mature outcomes only

Each family × horizon cell needs:

- its own eligible denominator;
- outcome maturity date;
- number still open;
- number unavailable because the stock was not tradable/observed;
- selected-session cutoff.

Recent rows cannot contribute to 63D or 126D outcomes. A historical playback must distinguish signal date from the later date on which the outcome became knowable.

### 3.7 Preserve individual detector identities

EP, IPO, PULLBACK and SQUEEZE are useful summary families, but they are too broad for diagnosis.

Keep `detector_id`, version, source evidence and family memberships. Drill down from family to detector. Do not merge:

- confirmed earnings events;
- price/volume-only episodic proxies;
- delayed EP;
- unverified catalyst labels.

### 3.8 Use point-in-time event data

The panel alone cannot reconstruct genuine EP history because it contains no earnings filing, catalyst timestamp or known-at field. IPO identity also cannot be established from observation count alone.

Required event joins:

- authoritative original listing identity/date;
- symbol/company identity through changes and relistings;
- filing date/time and effective reacting session;
- event source and `available_at`;
- explicit unavailable reason.

### 3.9 Chronological and robustness validation

Minimum promotion checks:

- earlier-period development and untouched later-period evaluation;
- rolling-origin or walk-forward reporting;
- block bootstrap or another dependence-aware uncertainty method;
- result with extreme/corporate-action rows removed;
- result by liquidity, price, series and listing-age cohort;
- worst year and recent held-out period;
- simple baseline comparison;
- shuffled-date/placebo test where appropriate.

Backtest selection across many configurations is vulnerable to false discovery; see Bailey et al., [The Probability of Backtest Overfitting](https://www.davidhbailey.com/dhbpapers/backtest-prob.pdf).

## 4. Direct parquet inspection

### 4.1 Dataset and grain

| File | Grain | Rows | Coverage |
|---|---|---:|---|
| `panel_16y.parquet` | symbol-session | 6,920,537 | 2010-06-10 → 2026-09-21 |
| `breadth_16y.parquet` | market session | 3,952 | 2010-06-10 → 2026-09-21 |
| `regime_16y.parquet` | market session | 3,952 | 2010-06-10 → 2026-09-21 |

Panel population:

- 4,317 distinct symbols;
- 6,317,081 EQ rows;
- 538,135 BE rows;
- 65,321 BZ rows;
- 1,459 rights-entitlement rows across 218 symbols matching the inspected `-RE` naming pattern.

### 4.2 Checks that passed

- Zero duplicate `(date, sym)` keys.
- Zero invalid OHLC relationships.
- Zero non-positive prices.
- Zero negative volume values.
- Every breadth row satisfies `universe = adv + dec + unch`.
- Zero observed cross-field violations where `MFE < forward return`, `MAE > forward return`, or `MFE < MAE` at 21D/63D.
- Independent literal recomputation over 52,816 sampled rows × 36 fields produced zero value or NaN-pattern mismatches.
- Fifty-one random as-of truncation tests changed no indicator at time t; the sensitivity leg verified that dropping t+1 removes `fwd1`.
- V1 JavaScript parity passed for RS rank/percentile, EMA10/20/50, ADR20, RMV, squeeze and stage windows.

The shipped verifier returned 9 pass / 1 fail. Its only current failure is that the mutable corpus now includes 2026-09-22 while the panel is pinned through 2026-09-21.

### 4.3 Critical: horizons use symbol appearances, not market sessions

The stored forward calculations move h rows ahead within each symbol. If a security disappears, the next observed row can be weeks or years later and is still called “1D”.

Measured evidence:

| Stored horizon | Eligible rows | Outcome gap anomaly |
|---|---:|---|
| 1 row | 6,916,220 | 10,488 exceed 7 calendar days; 3,283 exceed 30 days; 56 exceed one year |
| 21 rows | 6,833,659 | 100,573 exceed 60 calendar days; 1,849 exceed one year |
| 63 rows | 6,670,904 | 50,793 exceed 180 calendar days; 11,400 exceed one year |

All 12 `fwd1` values above +500% occur after gaps longer than seven calendar days. Of the 34 `fwd1` values above ±100%, 32 follow gaps longer than seven days.

Examples:

| Symbol/date | Stored “1D” path | Result |
|---|---|---:|
| KAUSHALYA, 2024-01-11 | ₹9.85 → ₹988.30 on 2024-02-06 | +9,933.50% |
| MBECL, 2025-02-20 | ₹3.27 → ₹223.65 on 2026-09-01 | +6,739.45% |
| WINSOME, 2020-07-20 | ₹0.15 → ₹8.55 on 2023-09-26 | +5,600.00% |
| ARIHANT, 2022-02-03 | ₹39.65 → ₹907.55 on 2026-04-20 | +2,188.90% |

Required correction:

- map every signal to the global trading-session calendar;
- define the exact target session for h;
- if the symbol has no valid row on that session, mark the outcome unavailable/suspended;
- never skip forward to the next appearance;
- separately test a tradable-exit policy for a strategy simulation.

### 4.4 Critical: corporate-action, relisting and reference-price discontinuities

Direct close-to-close forward returns disagree materially with the next row’s `close / prev_close` return:

- 96,465 rows differ by more than 0.01 percentage points;
- 92,986 differ by more than 0.1 percentage points;
- 61,241 differ by more than 1 percentage point;
- 10,894 differ by more than 5 percentage points;
- 34 differ by more than 100 percentage points.

Using `prev_close` alone is not enough: resumptions/relistings can also carry unusual reference prices. Required:

- authoritative corporate-action table;
- stable company/security identity;
- split/bonus/reduction/relisting handling;
- explicit rights-entitlement exclusion or separate cohort;
- continuity flag on every outcome window;
- a before/after diagnostic that proves adjusted returns no longer contain the identified cliffs.

NSE’s own methodology treats corporate actions as explicit value-preserving adjustments; see [NSE corporate-action adjustments](https://www.nseindia.com/static/products-services/equity-derivatives-corporate-actions-adjustments).

### 4.5 Critical: a market-session gap exists in 2025

`breadth_16y.parquet` jumps from 2025-05-05 to 2025-06-20: a 46-calendar-day hole.

- 2024 contains 247 sessions.
- 2025 contains 214 sessions.
- May 2025 contains 2 sessions.
- June 2025 contains 7 sessions.

This hole affects rolling indicators, horizon measurement, detector states, breadth, regimes and annual trend charts. Backfill it or exclude every outcome/detector window touched by it. Do not merely label the affected cells thin.

### 4.6 High: the 126-session horizon is absent

The panel includes:

`fwd1, fwd3, fwd5, fwd10, fwd21, fwd63, mfe21, mae21, mfe63, mae63`

It does not contain `fwd126`, `mfe126` or `mae126`. Add and validate them or remove 126D from the HTML/plan.

### 4.7 High: regime columns have two different meanings

Primary columns:

- populated only for 130 sessions from 2026-03-09;
- 3,822 historical rows are null;
- represent the as-built snapshot-era behavior.

`*_fc` columns:

- populated for all 3,952 sessions;
- represent a full-corpus causal replay;
- contain 1,454 BEAR, 1,315 BULL and 1,183 CHOP rows.

Required contract:

- use primary columns only for exact as-built live-history statements;
- use `regime_fc` and companion `*_fc` fields for the full historical counterfactual;
- never blend the two silently;
- show regime source/method in the analytics payload.

### 4.8 High: historical volume-ratio units are discontinuous

The breadth builder documents that `turnover_inr` is normalized per input file, but historical `vol_ratio` reproduces the producer by summing raw as-read turnover. The source unit changed across file generations.

Evidence:

- `vol_ratio_fc` reaches 86.54 on 2021-07-09;
- nearby values include 18.78 and 10.54;
- this ratio feeds substate classification and would corrupt any proposed volatility tercile.

Recalculate the research-only historical volume ratio from normalized INR values. Preserve the as-built field for parity, but do not use it for historical condition comparisons.

### 4.9 High: event and identity fields are missing

The panel has no:

- earnings filing/catalyst record;
- known-at timestamp;
- authoritative listing date;
- company/security identity;
- ETF/security-type flag;
- corporate-action identity;
- benchmark return.

Consequences:

- genuine EP cannot be replayed from this panel alone;
- `listed_sessions` is not sufficient to identify an IPO or relisting;
- current symbol text can join unrelated historical identities;
- ETF/security-type contamination cannot be ruled out point-in-time;
- raw returns cannot prove setup-specific value.

### 4.10 Medium: missing values are NaN rather than Parquet nulls

Parquet null counts are zero for the panel, but float NaNs encode missing values.

Measured missingness:

- `trades`: 4,208,868 rows, 60.82%;
- `deliv_pct`: 4,508,204 rows, 65.14%;
- `adr20_pct` and `rvol20`: 82,842 rows each, 1.20%;
- `fwd63`: 249,633 rows, 3.61%.

Trades are entirely unavailable through 2020 and partially unavailable in 2021. Delivery is entirely unavailable through 2020 and remains partially missing afterward.

Every check/aggregation must use finite-value logic, not only database-style null checks. The UI must expose the eligible denominator for delivery/trade-derived metrics.

### 4.11 Medium: execution-universe mismatch

BE/BZ and rights entitlements are present in the panel. The published family membership path also does not apply all live safe-execution filters.

Produce separate results:

- all observed securities;
- current-rule detector population;
- historically executable cohort under declared series, liquidity, price and hazard rules.

Do not label the all-security result as evidence for the live shortlist.

### 4.12 Medium: warm-up and population drift

- `above50dma` first becomes available on 2010-08-18.
- `above200dma` first becomes available on 2011-03-24.
- Early new-high/new-low values are startup artifacts; the first session marks all 1,353 names as both a new high and new low.
- Daily universe grows from roughly 1,350 names near corpus start to 2,942 by 2026-09-21.
- 2010 is a partial year beginning June 10.

Required:

- classify warm-up dates as unavailable until the relevant denominator is mature;
- emit denominators for each breadth measure;
- label partial years;
- show composition drift by price, liquidity, series, listing age and security type.

### 4.13 Freshness and reproducibility

The corpus now contains 2026-09-22, while the inspected panel ends 2026-09-21. That is not automatically corruption if the analysis intentionally freezes at September 21.

Required:

- embed `analysis_as_of`;
- pin the source-session manifest and hashes;
- make the verifier compare against the pinned cutoff rather than an unbounded mutable corpus;
- rebuild deliberately when advancing the cutoff.

## 5. Revised analytics contract

### 5.1 Signal tape

Each row should contain:

- signal and episode IDs;
- detector ID/version and family memberships;
- signal date and known-at timestamp;
- target market-session dates for each horizon;
- security/company identity and series;
- event/listing provenance;
- continuity/corporate-action flags;
- eligibility and exclusion reasons;
- raw and benchmark-relative forward outcomes;
- MFE/MAE;
- stop basis only when that stop existed as-of the signal date;
- outcome maturity and availability status.

### 5.2 Analytics cell

Recommended cell payload:

```text
family × detector × primary_horizon × condition
  n_signals
  n_episodes
  n_symbols
  n_market_dates
  n_mature
  n_unavailable
  median_raw_return
  median_benchmark_relative_return
  mean_risk_normalized_movement
  uncertainty_interval
  p10 / p90
  median_MFE / median_MAE
  continuity_exclusions
  thin / unstable / exploratory
```

Do not serialize NaN; emit `null` plus a reason.

### 5.3 Evidence shortlist

A row may enter the shortlist only when:

1. its detector and primary horizon were predeclared;
2. event/security identity is adequate for the family;
3. the source interval is complete;
4. target-session continuity is valid;
5. the outcome is mature;
6. the episode-level sample clears the declared minimum;
7. the held-out result and uncertainty gate are visible;
8. a benchmark/matched baseline is shown;
9. the result survives the declared robustness exclusions.

The UI then labels it broadly consistent, condition-specific, insufficient or historically weak.

## 6. Visualization refinement

Retain the proposed four-instrument screen with these changes:

| Instrument | Revised treatment |
|---|---|
| Family × horizon matrix | Fixed zero-centred scale; distinguish missing, immature, thin and negative cells; show episodes and eligible denominator |
| Condition split | Dot-and-interval chart, not only bars; condition result, uncertainty and n share the same scale |
| Trend | Aligned 5D/21D/63D small multiples; distinguish holding horizon from rolling evaluation window; show source gaps |
| Shortlist | Evidence table grouped by broadly consistent / condition-specific / insufficient / weak, with detector drill-down |

Additional display rules:

- never use color alone;
- keep zero lines and comparable scales;
- flag 2010 as partial;
- visibly break the trend at missing-source intervals;
- disclose all-security versus executable-cohort results;
- label historical replay as counterfactual current-rule research;
- avoid “worked” when the evidence only shows a positive in-sample median.

## 7. Required execution order

### Gate A — repair data substrate

1. Backfill or exclude the 2025-05-06 → 2025-06-19 source hole.
2. Pin the analysis cutoff and source manifest.
3. Add market-calendar target-session joins.
4. Add corporate-action and security-identity handling.
5. Add or remove 126D.
6. Correct research historical volume ratio.

Pass: no outcome silently skips a missing target session; identified return cliffs are resolved or excluded with reasons.

### Gate B — establish reconstructable families

1. Join PIT earnings events for EP.
2. Join authoritative listing identity for IPO.
3. Version all detector definitions.
4. Decide the executable cohort.

Pass: each family has the inputs needed to reconstruct it without proxies being silently promoted to facts.

### Gate C — build and validate the signal tape

1. Add episode deduplication.
2. Reconcile recent signals against V1.
3. Hand-check examples across early, middle, 2021-unit-boundary, 2025-gap and recent eras.
4. Run future-data deletion invariance tests.

Pass: signal membership and as-of inputs are reproducible, with discrepancies named.

### Gate D — analytics and HTML

1. Compute cells from mature, eligible episodes.
2. Add baselines and uncertainty.
3. Freeze development/held-out policy.
4. Render and browser-test the four instruments.

Pass: every visible claim can be reconstructed from saved numerators, denominators, cohort rules and source hashes.

## 8. Automated checks to add

- uniqueness of `(date, sym)`;
- exact session-calendar completeness against a pinned manifest;
- no horizon target outside the global market calendar;
- no skip-forward outcome when the symbol is absent;
- corporate-action/continuity flag required for material reference-price discontinuity;
- no rights entitlement in the default equity cohort;
- finite-value checks for required columns;
- per-year and per-source missingness;
- event `available_at <= signal_known_at`;
- detector version present;
- episode uniqueness;
- outcome maturity;
- benchmark join coverage;
- regime source field present;
- warm-up denominators;
- cell totals reconcile to the signal tape;
- aggregate payload contains no NaN/Infinity;
- chronological held-out partition cannot influence rule selection.

## 9. Final verdict

The parquet is a strong technical-feature substrate, especially for price/volume families such as pullback and squeeze research. It is not yet a defensible substrate for a universal “what worked in India” ranking across EP, IPO, PULLBACK and SQUEEZE.

Proceed after Gates A and B. Until then, the analytics layer can be prototyped visually against synthetic/clearly labelled aggregates, but it must not publish a historical shortlist.

## Limitations

- The files were inspected directly and selected calculations were independently recomputed.
- The missing 2025 source interval was not backfilled.
- Corporate-action and company-identity sources were not joined.
- EP/IPO point-in-time source coverage was not audited in this review.
- No signal tape or setup-performance cells were generated.
- No financial efficacy claim is made.

Risks: incomplete identity/event history, corporate-action discontinuities, suspension/relisting gaps, overlapping observations, multiple testing and changing market composition can all make a polished shortlist look more reliable than it is.

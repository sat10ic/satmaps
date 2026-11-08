# Alpha engine smoke test — Leaders breakout vs matched random twin

Attribution-ID: attr-satmaps-ds-r2-alpha-engine-20261104-001

**SMOKE TEST — not a finding, not a study, not a verdict.** The parameters are illustrative, the thresholds were not fitted, there is no walk-forward holdout and no FDR control. One random twin per signal, seed 0.

Generated 2026-11-05T02:08:51+05:30. Config hash `6943be3d03940b89`. Trial log target: `design/data/alpha_cache/trials.jsonl` (this smoke is not a grid trial).

## 1. Panel

7,078,665 rows, 4,401 symbols, 4,045 sessions, 2010-06-10 → 2026-11-04 (17 calendar years). EQ+BE, delisted names included, exact duplicate rows dropped. 40,361 corporate-action events detected.

Every row is as-of: features read bars at or before the session. The no-look-ahead test rebuilds the panel on truncated bars and compares five random symbol-sessions, including one delisted name.

## 2. Strategy (illustrative parameters)

* universe: EQ/BE with bars, ETF/fund-like symbols excluded from the strategy and its twin;
* filter: median 20-session turnover ≥ ₹5 Cr; RS 6m ≥ 90th percentile; trend template ≥ 7/8; R²(50) ≥ 0.70; ADR contraction ≤ 0.75; within 1.5 ADR of the 20-session high;
* entry: buy-stop 0.05% above the 20-session high, next session;
* stop: low of the last 5 sessions, capped at 2 ADR;
* exit: partial 1/3 at +3R, the rest on a close below the 21-EMA;
* portfolio: ₹1.5 lakh, 1% risk, 8 positions, 8% heat, 5% ADV cap, no leverage.

## 3. Per-year results

| Year | Strat CAGR | Strat max DD | Strat top-5% (net / gross) | Twin CAGR | Twin max DD | Twin top-5% (net / gross) | Strat trades | Twin trades |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2011 | +3.9% | 6.0% | 98% / 39% | -2.2% | 2.1% | n/a | 6 | 2 |
| 2012 | -8.9% | 11.0% | n/a | -3.4% | 3.3% | n/a | 11 | 4 |
| 2013 | -2.3% | 2.2% | n/a | -2.5% | 2.4% | n/a | 2 | 3 |
| 2014 | +15.8% | 5.4% | 35% / 27% | +9.7% | 5.2% | 74% / 47% | 8 | 9 |
| 2015 | +13.7% | 10.1% | 18% / 15% | +0.9% | 1.6% | 203% / 96% | 14 | 4 |
| 2016 | -8.6% | 9.5% | n/a | +0.0% | 0.0% | n/a | 9 | 0 |
| 2017 | +18.7% | 11.6% | 93% / 64% | -4.5% | 5.1% | n/a | 18 | 7 |
| 2018 | -8.1% | 14.2% | n/a | -5.6% | 8.4% | n/a | 22 | 11 |
| 2019 | -13.7% | 16.0% | n/a | -0.8% | 3.8% | n/a | 19 | 4 |
| 2020 | +68.2% | 6.4% | 29% / 26% | +14.6% | 4.4% | 62% / 40% | 19 | 22 |
| 2021 | +206.1% | 45.0% | 55% / 44% | -6.0% | 6.1% | n/a | 33 | 9 |
| 2022 | +18.7% | 6.8% | 34% / 28% | +8.6% | 4.4% | 48% / 40% | 10 | 6 |
| 2023 | +26.7% | 5.3% | 44% / 35% | +17.8% | 3.7% | 59% / 42% | 12 | 10 |
| 2024 | -12.5% | 17.7% | n/a | +1.9% | 4.5% | 73% / 50% | 19 | 12 |
| 2025 | +0.1% | 5.0% | n/a | -0.3% | 3.1% | n/a | 13 | 6 |
| 2026 | +0.1% | 15.7% | n/m / 35% | -2.7% | 3.1% | n/a | 24 | 3 |

Top-5% = net P&L of that year's best 5% of trades ÷ total net P&L (`net`), and the same numerator ÷ gross profit (`gross`). The net denominator is unstable when a year's total P&L is near zero; `n/m` means |total net P&L| < 5% of gross profit, and `n/a` means total net P&L is zero or negative.

## 4. Overall

| Metric | Leaders breakout | Matched random twin |
|---|---:|---:|
| CAGR | +13.1% | +1.4% |
| Max drawdown | 46.1% | 16.3% |
| MAR | 0.3 | 0.1 |
| Sharpe (daily) | 1.0 | 0.3 |
| Sortino (daily) | 1.0 | 0.2 |
| Trades | 239 | 112 |
| Win rate | 36.8% | 32.1% |
| Payoff ratio | 7.4 | 2.9 |
| Expectancy (R) | +2.2 | +0.2 |
| Top-5% share (net / gross profit) | 128% / 64% | 145% / 42% |
| Longest losing streak | 14 | 12 |
| Average exposure | 16.4% | 7.0% |

Signals: 860 strategy, 860 matched controls. All controls share the session, liquidity tier and an ADR20 within 0.5–2.0× the signal's; they run through the same entry, stop, exit, cost, heat and sizing code.

The twin's total net P&L is ₹36,256 on ₹1.5 lakh; when that total is small its net-denominator top-5% share is unstable. The gross-profit shares are the stable reading: strategy 63.8%, twin 42.2%.

The strategy's net share above 100% means its best 5% of trades made more than the whole net result because the rest of the book lost money.

## 5. Tests

`python -m pytest tools/research/alpha/tests -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r2`

11 passed: six hand-computed trade fixtures (gap-through stop, partial + trail, circuit-locked entry, EMA trail, breakeven, signal-basis rebasing after a future split), no-look-ahead panel test (5 symbol-sessions including a delisted name and a split), deterministic portfolio tie-break, heat-cap enforcement, pyramiding arithmetic, and seeded matched-control determinism.

## 6. Runtime

Cold panel build 809s; this smoke run loads the cached panel in 8s, market data in 113s, the strategy in 8.3s and the random twin in 43.4s: 172s for the smoke on top of the cache (cold end-to-end about 16 minutes).

## 7. Data issues and corporate actions

* **Bars used:** chartforge `daily-<year>.parquet` (2010-06-10 → 2026-11-04). It is the only single daily store with the full 16-year history and delisted names. Raw OHLCV matched the local bhavcopy on 76,295/76,295 field comparisons across 8 sampled sessions (2011, 2014, 2016, 2017, 2023, 2024, 2025, 2026). Bhavcopy was the audit source, not the primary loader.
* **Adjustment:** chartforge prices are raw and `PREV_CLOSE` is often the raw prior close on split dates (verified on MAJESCO, GRAVITA, INFY, AARTIDRUGS). The panel therefore adjusts backward from raw close-to-close breaks outside [0.55, 1.80] and from exchange `PREV_CLOSE` deviations when the day's move is plausible. Volume is rescaled inversely. This catches splits, bonuses, consolidations and demergers; it deliberately keeps the price chain continuous rather than reconstructing the economic value of demerged entities.
* **Turnover unit break:** chartforge's `turnover_lacs` column is in rupees through 2020 and in lakhs from 2021. The panel ignores it and derives `turnover20MedCr = median(volume × close / 1e7)` over 20 sessions.
* **Delivery:** available only from 2021 (`DELIV_PER`); 0% before, 53% in 2021, 86–93% in 2022-2026. The delivery fields are null before coverage.
* **Results-day flag:** `design/data/feeds/results_backfill.jsonl` covers filing days 2021-2026 only; `resultsCoverage` marks the covered years.
* **IPO fields:** listing date is the first session in the store. Names already present on 2010-06-10 have an unknown true listing date; their age is measured from the store start.
* **RS line:** NIFTY 500 / CNX 500 index history starts 2012-02-21 in the chartforge index parquet; the RS line is null before that.
* **Sectors:** the sector cap uses the current `web/public/data/today_slice.json` taxonomy, not a point-in-time membership history. The smoke run does not bind the sector cap (100%).
* **Duplicates:** exact duplicate chartforge rows are dropped; where EQ and BE both print, EQ wins.
* **Survivorship:** no survivorship filter is applied; symbols are included to their last bar.

## 8. What this smoke proves, and what it does not

It proves the engine runs end to end on the full 2010–2026 panel: as-of features, fillable entries, stops, partials, EMA trails, tier costs, portfolio heat, ADV cap, and a matched random twin through the identical code path. It does **not** establish edge: one parameter set, one random draw per signal, no threshold fitting, no walk-forward, no FDR, and no forward paper. The numbers are a plumbing check, not a recommendation.


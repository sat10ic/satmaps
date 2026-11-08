# Conditional payoff model study, 2026-10-31

Status: exploratory ranker test, not a registry input. Protocol sha256 `6885805f95f2f227633be03a752d1b4b4bc2760f522d64b364bddb51e63b07b3`; prereg file sha256 `8207feee36f28900a0d856ccda0117eeec64a817bc8d00801cd2fd7d2ebde822`. Written before any label or model existed (the runner refuses otherwise). Single prereg: the breadth, catalyst, persistence and auction-close additions were folded in before it was written, so there is no v1 or v2.

Script drift after pre-registration: Unverified (the prereg records no script hash; the script was modified at 21:03, after the 21:01 prereg, per the final audit; current sha256 `0c89131141f5`). The 2026-11-01 M3 guard now refuses runs until a new registered version records a script hash.

## 1. Window and data
- 250 sessions to 2026-10-27; labelled signal days 2025-10-21 to 2026-10-14 (last 8 censored). Pool 205,610 liquid stock-days; 204,404 scored (1,069 dropped for a corporate action in the next 8 sessions, 137 other void). 92 features, LightGBM.
- Label: next open, stop 1.0 ADR, target 1.5 ADR (T15, primary; timeout close of fill-day+3) or 2.0 ADR (T20, secondary; day+5); costs by tier. T15 test-set outcome shares TARGET 23% / STOP 41% / TIMEOUT 36%.
- Walk-forward by month, first 4 calendar months train-only (Oct 2025 is partial), 8 test months Feb to Sep 2026 (164 sessions, 139,956 test rows). Purge 7 sessions, not 5: a T20 label reaches t+6.
- **Auction close (Certain, bhavcopy):** from 2026-08-03 F&O closes equal LAST_PRICE in 99% of rows (1-3% before). `auction_close` added; LS, the LS flag, Presence count, footprint classes, persistence counts and sas10 are NaN there. Affected: 10,275 pool rows (5.0%), 8,415 test-month rows (6.0%). Every table below is the all-rows run unless stated; an exclude-auction rerun is in section 3. No LS z-score exists in this feature set, so none needed recomputing.

## 2. Walk-forward (T15; mean net R of the chosen rows)
| month | pool mean | model K5 (n) | model K10 (n) | logit K10 | count K10 | washout K10 | random K10 |
|---|---|---|---|---|---|---|---|
| 2026-02 | -0.35 | -0.24 (100) | -0.26 (200) | -0.27 | -0.12 | -0.37 | -0.33 |
| 2026-03 | -0.43 | -0.37 (95) | -0.37 (190) | -0.39 | -0.50 | -0.39 | -0.63 |
| 2026-04 | +0.32 | +0.42 (100) | +0.43 (200) | +0.17 | +0.12 | +0.19 | +0.29 |
| 2026-05 | -0.22 | -0.16 (95) | -0.17 (190) | -0.22 | -0.20 | -0.02 | -0.22 |
| 2026-06 | +0.01 | +0.24 (105) | +0.07 (210) | -0.14 | -0.08 | +0.06 | +0.16 |
| 2026-07 | -0.15 | -0.01 (115) | -0.04 (230) | -0.09 | -0.11 | -0.16 | -0.09 |
| 2026-08 | -0.23 | -0.11 (105) | -0.05 (210) | -0.07 | -0.27 | -0.27 | -0.23 |
| 2026-09 | -0.33 | +0.00 (105) | -0.06 (210) | -0.21 | -0.37 | -0.19 | -0.41 |

## 3. Top-K versus baselines (pooled, CI = wider of date- and stock-clustered bootstrap)
| strategy | n | mean net R [CI95] | months + | model minus it [CI95, date bootstrap] |
|---|---|---|---|---|
| MODEL K5 | 820 | -0.023 [-0.113, +0.067] | 3/8 | |
| a logit K5 | 820 | -0.149 [-0.223, -0.071] | 1/8 | +0.126 [+0.025, +0.224] |
| b count K5 | 820 | -0.212 [-0.297, -0.129] | 1/8 | +0.190 [+0.088, +0.292] |
| c washout K5 | 803 | -0.141 [-0.229, -0.053] | 2/8 | +0.118 [+0.026, +0.211] |
| d random K5 | 820 | -0.128 [-0.214, -0.035] | 2/8 | +0.105 [+0.005, +0.209] |
| MODEL K10 | 1640 | -0.051 [-0.127, +0.024] | 2/8 | |
| a logit K10 | 1640 | -0.150 [-0.213, -0.087] | 1/8 | +0.099 [+0.035, +0.164] |
| b count K10 | 1640 | -0.190 [-0.259, -0.123] | 1/8 | +0.139 [+0.060, +0.217] |
| c washout K10 | 1530 | -0.148 [-0.226, -0.076] | 2/8 | +0.097 [+0.025, +0.169] |
| d random K10 | 1640 | -0.176 [-0.253, -0.093] | 2/8 | +0.125 [+0.050, +0.202] |

All rows: the model beats all four baselines at both K, but its own CI includes 0 and only 3/8 (K5) and 2/8 (K10) months are positive. **Excluding auction-close rows** (train and test): K5 -0.021 [-0.108, +0.067], K10 -0.049 [-0.122, +0.024]; the difference to random K5 falls to CI-low -0.028 (random improves to -0.089), so "beats every baseline" fails there. Descriptive variants: "EV > 0.10" fired on 1,364 trades but on only 3 sessions (May, June, September), mean -0.395, CI unreadable; nominal-formula EV K5/K10 -0.040 / -0.074; T20 label K5/K10 +0.002 [-0.105, +0.111] / +0.021 [-0.061, +0.104] versus random -0.125 / -0.165 (no verdict). Not pre-registered, post-hoc: the plain rule "highest ADR% each day" gives K5 -0.070 [-0.154, +0.018], K10 -0.115 [-0.181, -0.047] on the same rows.

## 4. Calibration and log-loss
Pooled log-loss: logit 1.0631, model 1.0658, count-only 1.0789, washout 1.0789, class prior 1.0796. The boosted model does not beat the 10-feature logit on probability quality; in 5 of 8 folds early stopping hit the 20-tree floor (the minimum).

| P(T) decile | mean predicted P(T) | realised P(T) | realised stop | predicted EV | realised net R |
|---|---|---|---|---|---|
| 1 | 0.127 | 0.178 | 0.448 | -0.478 | -0.278 |
| 5 | 0.194 | 0.227 | 0.371 | -0.303 | -0.132 |
| 8 | 0.220 | 0.278 | 0.380 | -0.243 | -0.050 |
| 10 | 0.276 | 0.231 | 0.529 | -0.132 | -0.293 |

Probabilities run low (test months paid more targets than the training months) and the top P(T) decile is the worst on net R: it holds the high-volatility names that also stop out most. Largest P(T) gap 0.059. Correlation of predicted EV with realised R: 0.042. Full deciles are in `results.json`.

## 5. What it leans on (descriptive, not new rules)
Permutation cost in log-loss (x1e4, mean over 8 test folds): `adr_pct` 53.9, `res_due13` 47.3, `coil3` 30.0, `ivol20` 19.0, `days_since_flush` 16.3, `mkt_ret1` 15.5, `dist_ema21_adr` 13.3. By group: price/footprint 133, results catalyst 50, stock quant 25, regime 10, Presence flags 2, persistence 0.5.
- In plain words: it prefers wide-range, volatile names (a 1-ADR stop is looser relative to noise and costs are smaller in R: pool net R by ADR quartile runs -0.33, -0.25, -0.18, -0.10) and names about to report results (post-hoc: 6,484 rows due in 1-3 sessions had 37% TARGET and 54% STOP versus 22% and 43% otherwise, mean R -0.11 versus -0.20).
- **Catalysts:** only `res_due13` carries weight (`res_last5` +2.2, small). Results-today, order-win, bulk/block-deal (MF, FPI, insurer), insider-buy and futures features are between -0.07 and +0.43. Coverage limits that: order-win exists only from 2026-09-12 (38% of September, 100% of October rows), futures OI from 2026-08-05 (4-21% of rows), deals and insider from January 2026.
- **Breadth and themes:** none. Market breadth50 and its 10-session slope, theme and sub-theme breadth, RS21, thrust, leader and rank are all at or below zero (breadth group -7.8, theme -1.9, sub-theme -0.9; ad_ratio +2.8, 5/8 folds, is the only one above 1). The factor_ic positive IC for breadth did not turn into held-out payoff here.
- Top interactions: `adr_pct x ivol20` 13.8, `breadth50 x coil3` 6.8, `ad_z x mkt_ret5` 6.3; the last two are small and sit on a noisy base.

## 6. Coverage (share of rows non-missing, by month)
Price, regime, breadth, liquidity and theme (industry) 0.95-1.00 all months; sub-industry themes 0.77-0.91 (unmapped names). LS-derived 1.00 to July, 0.79 from August. `res_due13` 0.00 to Nov, 0.04 Dec, 1.00 from Jan. `deal_*` 0.19 in Jan, 1.00 from Feb; `ins_*` 0.24 in Jan, 1.00 from Feb. `order5` 0.38 Sep, 1.00 Oct. `fo_oichg_z` 0.04 Aug, 0.21 Sep-Oct; `fo_basis_pct` 0.19-0.21. Per-feature monthly table: `results.json` key `coverage`.

## 7. Answer
1. **Verdict: NO CONDITIONAL EDGE SEEN** (all-rows run alone reads BEATS BASELINES, NOT PROFITABLE; the exclude-auction rerun fails the random baseline, and the rule takes the weaker). Top-K lost money in both runs (K5 -0.023, K10 -0.051).
2. Does a conditional model find tradable situations a simple rule misses: **no**. It ranks better than the pre-registered rules, but mostly by rediscovering volatility, and a plain highest-ADR rule is within about 0.05 R of it with overlapping CIs (Unverified: significance of that gap).
3. Not yet for catalysts and breadth: their feeds are too short to test.

Certain: all figures above come from this run. Likely: the ADR effect is part cost-drag per R. Unverified: stability across seeds (one seed), out-of-sample beyond Feb-Sep 2026.

Deviations: purge 7 not 5; EV uses train-fold class means of net R (nominal formula reported); `sas10_lite` omits the VDU gate; breadth computed from the liquid universe, not read from regime.py; theme taxonomy is today's snapshot (static); `idx_below200` is almost always 1 (inherited from the regime loader).

Risks: one 8-month window with strong month-to-month swings (pool mean -0.43 to +0.32); the verdict hinges on a CI-low of -0.028 in the exclude run; the F&O flag uses today's list; feeds start at different dates so catalyst features are mostly untested.

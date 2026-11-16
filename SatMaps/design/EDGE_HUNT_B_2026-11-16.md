# Edge hunt B: trading the market's reaction to results (16 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-b-20261116-115. Status: **EXPLORATORY**. Registration `design/EDGE_HUNT_B_PREREG_2026-11-16.md` (md5 `2a6ffc014ef695faf0a4b70c4ee9b804`), data `design/data/edge_results_reaction.json`, code `tools/research/edge_results_reaction.py`, `web/tools/results_reaction_core.py`. Every number below is read from the JSON.

## The plain answer

**An edge in trading results reactions is not shown here; that is not the same as no edge.** None of the 12 fixed trade rules passed every registered test on the design period.

1. **The reaction carries information.** Results that the market greeted with a 6-10% gap kept beating the average stock: +2.89 (+0.54 to +5.08) points over 20 sessions and +5.21 (+1.96 to +10.36) over 60, but on only 86 events in one 15-month window. With a close in the top third: +8.28 (+3.99 to +13.67) (31 events).
2. **As traded, it was small.** With the stop at the reaction day's low, the best rule (E-B, buy the day-one high, with HALF3_LOW10) made +0.17R (-0.22 to +0.57) a trade after costs: the range includes zero. It failed conditions 1,3,4,6 of the rules section.
3. **The results label was not what made the money here.** The same big day without results (control b) did better in this window: +0.84R a trade against the rule's +0.17R (difference -0.68R (-1.38 to +0.39)). Not registered: 106 of its 222 trades fall in one rebound (2026-03-24 to 2026-04-10); outside it control (b) made +0.09R, about the same as the rule.
4. **Nothing is confirmed.** What would settle it: more history (2010 onward) and the results' content (sales, operating profit and net profit growth), both on the local machine, plus forward paper through the next results season (mid-Jan to mid-Feb 2027).

## What a beginner needs to know

1. **The idea.** Results filed outside market hours are judged at the next open (gap, close in the day's range, volume). **How often:** 2,536 results events in seasoned liquid stocks on the design period (filings 2025-04-16 to 2026-05-31), 80 of them strong (gap 4%+, close in the top third, volume 2x+). They come in seasons (mid-Jan to mid-Feb, mid-Apr to May, mid-Jul to mid-Aug, mid-Oct to mid-Nov).
2. **The average results day** moved -0.87 (-1.38 to -0.55) points against the same-day average stock over 20 sessions (2,534 events).
3. **E-B with HALF3_LOW10** (buy the day-one high; half at 3x risk, then trail the 10-session low (up to 60 sessions)): 72 trades, 34.72% winners, average win +21.22%, loss -8.15%; net +0.17R (-0.22 to +0.57) a trade after costs.
4. **How it loses.** Median risk 7.89% of the price; losers average -1.06R; one trade in 72.00 went above +5R; long losing runs are normal.
5. **Later months, never tuned on** (filings 2026-06-11 to 2026-11-05): 23 trades, net -0.26R (-0.60 to +0.39) a trade, 6 still open.
6. **On Rs 1.5 lakh at 1% risk** (E-B / HALF3_LOW10, design period, 10 start dates): median +9.44% (worst +6.20%), worst drawdown 10.94%. Holding every seasoned stock made +19.92% over the same dates; the recipe on random stocks, median -5.67%.

## Coverage (measured before any outcome)

Feed rows 44,384; during market hours 4,558 (excluded). Kept (out-of-hours, seasoned liquid): 3,586 (design 2,536, holdout 1,050). Dropped: evening before not scored 1,472; not in the liquid universe the evening before 6,133; newly liquid (liquid age under 20) 110 (2.98%). 2025Q2 is partial (the liquid list starts in March 2025). 84 filings touching the 8 Nov special session are excluded.

Per quarter, 33.87% to 55.74% of seasoned stocks had an event (table in the JSON).

**Correction (2026-11-16).** Found by the independent audit (attr-satmaps-cloud-edge-hunt-b-audit-20261116-116), after the holdout had been read: a gap of exactly zero was stored as -2e-16 (the previous close rebuilt from the file return), so it fell in the -3..0% bucket instead of 0..3% and outside the QUIET filter (0 <= gap < 4%) (7,481 stock-days). Changed: E-C fills 206 to 210 (holdout 90 to 92), its control (b) 4,196 to 4,238 trades, drift row -3..0% 762 to 756 events, drift row 0..3% 984 to 990 events. Not changed: E-A, E-B and E-D cells, every headline number, the support verdicts (0 of 12) and the account. Fix: results_reaction_core.reaction_arrays rounds the gap to 10 decimals; the rules themselves were not altered. Original JSON md5 `30f26da5126d9f1eda7e16b87713a5fc` (runs started `2026-11-16T16:17`, `2026-11-16T16:24:26`); this JSON md5 `25a232eaa0eb46e8c11ace2238ddff1f` (run started `2026-11-16T17:03:56`).

## The drift map (design period; move from the reaction day's close)

Excess = points over the same-day average seasoned stock (90% range, 10-session block bootstrap); last column over same-volatility stocks. Under 30 events = too few.

| Reaction | n | 20 sessions | 60 sessions | 20, same-volatility |
|---|---|---|---|---|
| down 3%+ | 366 | -2.05 (-3.16 to -1.68) | -4.20 (-5.24 to -2.43) | -2.18 |
| -3..0% | 756 | -1.42 (-2.26 to -0.79) | -2.91 (-4.01 to -2.13) | -1.33 |
| 0..3% | 990 | -0.57 (-1.07 to -0.09) | -0.63 (-1.84 to +0.37) | -0.49 |
| 3..6% | 307 | -0.61 (-1.52 to +0.47) | +0.17 (-1.70 to +2.37) | -0.73 |
| 6..10% | 86 | +2.89 (+0.54 to +5.08) | +5.21 (+1.96 to +10.36) | +2.51 |
| 10%+ | 29 | +3.95 (+0.66 to +9.02) | +4.35 (-0.03 to +10.96) | +3.48 |
| close: bottom third | 1,141 | -1.58 (-2.37 to -1.14) | -2.39 | -1.60 |
| close: middle | 737 | -0.70 (-1.80 to +0.04) | -1.34 | -0.66 |
| close: top third | 656 | +0.16 (-0.36 to +0.79) | -0.03 | +0.17 |
| volume: under 2x | 704 | -1.09 (-1.71 to -0.46) | -2.50 | -0.99 |
| volume: 2-4x | 768 | -0.80 (-1.57 to -0.42) | -1.48 | -0.73 |
| volume: 4x+ | 1,062 | -0.78 (-1.43 to -0.27) | -0.79 | -0.89 |

Gap x close, 20-session excess (n; range for the top third):

| Gap | Bottom third | Middle | Top third |
|---|---|---|---|
| down 3%+ | -2.28 (156) | -1.68 (114) | -2.10 (-3.47 to -0.98) (96) |
| -3..0% | -1.76 (332) | -1.73 (227) | -0.48 (-1.18 to +0.31) (197) |
| 0..3% | -1.27 (466) | -0.01 (288) | +0.12 (-0.82 to +1.14) (236) |
| 3..6% | -2.16 (139) | +0.87 (82) | +0.48 (-1.25 to +2.49) (86) |
| 6..10% | +0.85 (35) | too few | +8.28 (+3.99 to +13.67) (31) |
| 10%+ | too few | too few | too few |

*Not registered:* the same reaction without results (gap 6-10%, top third, no filing within 5 sessions; 99 stock-days) made +2.10 (-1.90 to +4.74) over 20 sessions and -0.95 (-3.42 to +1.11) over 60, against +8.28 (+3.99 to +13.67) and +14.50 (+9.18 to +24.89) with results.

**Reported growth** (earningspulse rows matched to 601 events, all filed from Jun 2026, i.e. holdout period; describe only): revenue yoy: rank correlation with the gap +0.26; 20-session excess by tercile low / middle / high -1.95 (-2.83 to -1.08) / +0.42 (-0.37 to +2.41) / +2.45 (-2.42 to +4.91); eps yoy: rank correlation with the gap +0.56; 20-session excess by tercile low / middle / high -1.02 (-2.23 to +0.39) / +0.38 (-1.78 to +1.73) / +1.59 (-1.19 to +3.25).

**After the strongest reactions** (gap 6%+, top third, 3x+ volume; 39 events): 71.79% (57.88-83.33) were higher 20 sessions later; median worst pullback before the 20-session best -2.54%; the reaction day's low broke within 5 sessions in 25.64% (11.11-33.33) and within 20 in 38.46% (28.00-47.37).

## The 12 fixed rules

Conditions (design period): 1 own range above zero; 2 beats control (a); 3 beats control (b); 4 positive without the best stock per quarter; 5 60+ fills; 6 FDR q <= 0.10. Holdout: filings from 1 Jun 2026, frozen rules, open trades marked at the 16 Nov close. Net % and control (c): in the JSON.

| Rule | Fills | Net R a trade (90% range) | Over (a), R | Over (b), R | Without best stock/qtr | FDR q | Failed | Holdout fills (open) | Holdout net R |
|---|---|---|---|---|---|---|---|---|---|
| E-A / TRAIL3 | 80 | +0.31 (-0.37 to +1.14) | +0.79 | -1.49 (-3.00 to +0.55) | -0.02 | 0.60 | 1,3,4,6 | 30 (7) | -0.19 |
| E-A / HOLD20 | 80 | +0.07 (-0.23 to +0.48) | +0.51 | -1.70 (-2.98 to +0.40) | -0.14 | 0.60 | 1,3,4,6 | 30 (7) | +0.15 |
| E-A / HALF3_LOW10 | 80 | +0.04 (-0.29 to +0.42) | +0.45 | -1.40 (-2.43 to +0.24) | -0.18 | 0.60 | 1,3,4,6 | 30 (7) | -0.16 |
| E-B / TRAIL3 | 72 | +0.22 (-0.37 to +0.87) | +0.58 | -0.75 (-1.60 to +0.36) | -0.06 | 0.60 | 1,3,4,6 | 23 (6) | -0.29 |
| E-B / HOLD20 | 72 | +0.05 (-0.24 to +0.38) | +0.36 | -0.89 (-1.56 to +0.31) | -0.15 | 0.60 | 1,3,4,6 | 23 (6) | +0.02 |
| E-B / HALF3_LOW10 | 72 | +0.17 (-0.22 to +0.57) | +0.46 | -0.68 (-1.38 to +0.39) | -0.08 | 0.60 | 1,3,4,6 | 23 (6) | -0.26 |
| E-C / TRAIL3 | 210 | -0.18 (-0.45 to +0.12) | +0.29 | -0.04 (-0.36 to +0.30) | -0.37 | 0.94 | 1,3,4,6 | 92 (31) | -0.06 |
| E-C / HOLD20 | 210 | -0.25 (-0.45 to -0.03) | +0.19 | -0.11 (-0.38 to +0.13) | -0.43 | 0.98 | 1,3,4,6 | 92 (30) | +0.17 |
| E-C / HALF3_LOW10 | 210 | -0.14 (-0.42 to +0.13) | +0.27 | +0.03 (-0.27 to +0.33) | -0.29 | 0.94 | 1,3,4,6 | 92 (32) | +0.12 |
| E-D / TRAIL3 | 53 | +0.42 (-0.41 to +1.77) | +0.91 | -0.39 (-1.62 to +1.57) | -0.37 | 0.60 | 1,3,4,5,6 | 20 (5) | -0.43 |
| E-D / HOLD20 | 53 | +0.13 (-0.45 to +0.82) | +0.53 | -0.49 (-1.39 to +0.98) | -0.63 | 0.60 | 1,3,4,5,6 | 20 (5) | -0.19 |
| E-D / HALF3_LOW10 | 53 | +0.09 (-0.36 to +0.55) | +0.48 | -0.56 (-1.29 to +0.65) | -0.33 | 0.60 | 1,3,4,5,6 | 20 (6) | -0.53 |

*Not registered, a check after the run:* control (b)'s rebound window, see the plain answer, point 3.

**E-B / HALF3_LOW10 in detail.** By quarter (n, net R): 2025Q2 7, -0.13; 2025Q3 15, -0.22; 2025Q4 17, -0.47; 2026Q1 13, +0.81; 2026Q2 20, +0.69. Best trade +5.04R.

## The account (Rs 1,50,000; 1% risk; at most 6 open; 25% cap; 0.20% a side)

| Period | Pool | Starts | Worst | Median | Worst drawdown | Hold every stock | Random picks: median, real's percentile |
|---|---|---|---|---|---|---|---|
| design | E-B / HALF3_LOW10 | 10 | +6.20% | +9.44% | 10.94% | +19.92% | -5.67%, 93.60 |
| design | E-A / HOLD20 | 10 | +6.91% | +11.22% | 7.00% | +15.02% | -5.76%, 95.60 |
| holdout | E-B / HALF3_LOW10 | 4 | -2.10% | -0.41% | 6.71% | -1.05% | +0.17%, 37.20 |
| holdout | E-A / HOLD20 | 4 | +1.33% | +4.15% | 6.10% | -1.05% | +2.23%, 54.80 |

Control (a) accounts, median: design E-B / HALF3_LOW10 -4.45%; design E-A / HOLD20 -8.24%; holdout E-B / HALF3_LOW10 +7.98%; holdout E-A / HOLD20 +5.15%.

Design, E-B / HALF3_LOW10, first start 2025-05-02: 37 trades in 16 months (2.31 a month).

**Proposed forward-paper lane (a proposal, not built; it needs its own registration).** Results filed out of hours; stock in the liquid list; gap 6% or more, close in the top third, volume 2x+. Buy the next open; stop at the reaction day's low; exit trailing 3 usual daily moves under the highest close, or at session 20. Comparison lane: the same day without results. First read at 30 closed trades, on all trades and on seasoned stocks only: the net R range and the 20-session excess range above zero, and at least the comparison lane.

**Next results season.** Past season: Jan-Mar 2026: 10% of events by 2026-01-20, half by 2026-02-04, 90% by 2026-02-12 (520 events). Expect mid-Jan to mid-Feb 2027.

## How this fits what the tool already has

- The EP ladder (`ep.json`; price-pattern EP days, no cost or control): all 707 days, 20-session average +0.09%. 'With results/news' (73 days): +6.27%. 'No news found' (149 days): +0.41%.
- No frozen file or ledger is edited; the correction above touched only the gap's rounding.

## Limits

- One 15-month window (five design seasons), looked at before; exploratory. The results' content is missing for most events; a filing the feed missed counts as a 'non-results' day in control (b).
- Filings during market hours were excluded by the registration. *Not registered:* 1,091 seasoned design events; 20-session excess +0.17 (-0.40 to +0.65); day return 6-10% with a top-third close +2.53 (-0.52 to +5.53) (46 events). Usable from the next open; a later registration can add them.
- Entry is the next open or later: nothing uses future prices. Stops fill at the stop (an open under it, at the open); no slippage beyond the 0.40% cost. The holdout is short; forward paper and the local 2010 re-run decide.

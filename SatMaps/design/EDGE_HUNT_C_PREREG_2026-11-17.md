# Edge hunt C: a high-win-rate rule, and the leader rule on smaller stocks (pre-registration, 17 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-c-20261117-117

Owner, 17 Nov 2026: "I still am not find any edge, high win rate for swing trading? If nothing works for a small account figure out what would, for me?"

Written before any run. Code: `tools/research/edge_hunt_c.py` (refuses to run if this file's md5 changes), test `tools/research/test_edge_hunt_c.py`, output `design/data/edge_hunt_c.json`, report `design/EDGE_HUNT_C_2026-11-17.md` (generated from the JSON). Binding beside `design/STUDY_METHOD_ADDENDUM_2026-11-16.md`. Built and checked by the main session alone (owner, 17 Nov: no hand-off to other models); the check is a second route inside the test file, not an independent auditor.

## Plain statements, before any result

1. **One 15-month stretch.** Store `$BHAV` cut at 2026-11-13 (2024-12-11..2026-11-13, 476 sessions), corrected loader `web/tools/panel_fixed.load_panel`. Signal evenings 2025-06-17..2026-09-15 (the evenings of edge hunt A). Every result is **EXPLORATORY**. The 2010 re-run on the local machine and forward paper decide.
2. **Part 1's family has not been run on this window before.** Part 2 reuses the leader rule that was chosen on this window (edge hunt A), on stocks that study never traded.
3. **Seasoned only.** Part 1: liquid age 20+ (`web/tools/liquid_age.py`). Part 2: 20+ earlier evenings in the wide list defined below.
4. **Not done here:** no 2010 data, no intraday data, no results or insider feeds.

## Part 1. Buy the dip, sell the bounce (18 cells)

Universe on evening t: the seasoned names of edge hunt A's evening arrays (`asym_core.universe`: 20-session median turnover Rs 5 crore+, fund screens out). Usual daily move (ADR) = mean daily range in % over t-19..t.

**Dip (3):**
- D3: three lower closes in a row (AC[t] < AC[t-1] < AC[t-2] < AC[t-3]).
- DROP2: the close is at least 2 usual daily moves under the highest close of t-4..t.
- RSI2: the 2-session RSI is 10 or less. Smoothed averages of gains and of losses start at t-19 with that day's change and update as avg = (avg + change) / 2 through t; RSI = 100 x gain / (gain + loss); undefined when both are zero.

**Trend filter (3):**
- LEAD: 63-session strength rank 80+ and the close above its 50-session average.
- UP: the close above its 50-session average.
- ANY: no filter.

**Exit (2), entry at the next session's open (e = t+1):**
- BOUNCE: the first session whose close is above the previous session's high; sold at the next session's open (that close if there is no open). Limit: the close of the 10th session.
- T5: the close of the 5th session.

Both: protective stop 3 usual daily moves under the entry (an open under it sells at the open; a touch sells at the stop). No entry without a print or on a locked bar (high == low) on e. One trade at a time per stock per cell: a signal while that cell's trade in the stock is open is skipped.

**Result of a trade:** net % = (exit / entry - 1) x 100 - 0.40 (0.20% a side). Win = net above zero.

**Control:** for every trade, the mean net % of the same exit applied that evening to every seasoned stock that passes the same trend filter and sits in the same third of usual daily move among them (no dip needed, no one-at-a-time rule). Excess = trade net - its control. This is the same-strength and same-volatility control in one.

**Statistics:** signal evenings resampled in blocks of 10 consecutive evenings, 2,000 resamples, seed 7. Reported per cell: trades, trades a month, win rate, average win and loss in %, mean net % with its 90% range, share stopped, median sessions held, worst trade, mean excess with its 90% range and one-sided p (share of resamples at or under zero), Benjamini-Hochberg q across the 18 cells, mean net by market state of the signal evening (rising / choppy / falling as edge hunt A), mean net without the five best signal evenings (by summed net).

**Support rule: "a high-win-rate candidate, exploratory" only if ALL hold:**
- H1 win rate 60% or more;
- H2 the 90% range of mean net % is above zero;
- H3 the excess over the control has q at or under 0.10;
- H4 mean net stays above zero without the five best signal evenings;
- H5 mean net is above zero in at least two of the three market states among states with 30+ trades (and at least two states have 30+).

**Account:** primary cell, named now: **LEAD x RSI2 x BOUNCE**. Rs 1,50,000, edge hunt A's account arithmetic (risk 1% of equity on the 3-move stop, value cap 25%, open risk cap 12%, max 2 new a day, 8 open, 0.20% a side, whole shares), candidates walked lowest RSI first, ties by 20-session median turnover high to low. Ten staggered starts as edge hunt A, against holding every seasoned stock. If the primary fails the support rule and another cell passes, the account is also run for the passing cell with the highest win rate, labelled "picked after seeing the results". The study's own account engine must reproduce edge hunt A's baseline account exactly (test) before it is used.

**Unseen stretch:** the primary cell on signal evenings 2026-09-16 to the 12th session before the store's end: trades, win rate, mean net %, however few.

## Part 2. The leader rule on smaller stocks

**Wide list on evening t:** 20-session median turnover Rs 0.5 crore or more, 15+ of the last 20 sessions printed, prices at t and t-62, raw close Rs 20+, minus `asym_core.fund_like(P, t)` and `asym_core.fund_symbol_mask(P)`. **Smaller band:** wide-list names with median turnover under Rs 5 crore. **Seasoned:** in the wide list on 20+ evenings before t. **Strength rank:** percentile of the 62-session-back return (AC[t] / AC[t-62] - 1, as `score_day`) among the wide list.

**Rule:** edge hunt A's frozen baseline, unchanged, on the smaller band: rank 95+, walked rank high to low (ties by turnover), next open, stop under the 3-session low with the 0.5 / 2.5 usual-move bounds, risk 1%, cap 25%, open risk 12%, 2 new a day, 8 open, half sold at 3x risk then the 5-session-low trail, 40-session limit. Market state per evening from edge hunt A (reported, not used).

**Harder trading conditions, registered as the main run:**
- cost 0.50% a side (0.20% shown beside it);
- **no selling on a bar locked under the previous close** (high == low and close under the previous printed close): that bar is skipped, the stop then sells at the next tradable bar (its open if under the stop). The count of such delayed exits is reported. Entries on a locked bar are already skipped.

**Reported:** ten starts (worst / median / best, worst drawdown), first-start summary (win rate, average win and loss, losing run), against holding every seasoned smaller-band stock from the same start (equal weight, no costs); the same account on the liquid band (Rs 5 crore+, wide-list ranks, same 0.50% cost and lock rule) as a like-for-like row; the smaller band with newly-listed-in-the-list names included; 200 random-order accounts (seeds 1..200) from the seasoned smaller band at the median start (the start with the 5th lowest of ten returns), same rules and costs; position = share ending lower. Jackknife: the most profitable stock of the median-start run removed from all signals, ten starts re-run. Capacity: share of entries whose value is over 1% and over 5% of the stock's 20-session median turnover; entries skipped as locked; trades with +5R or more.

**Support rule: "worth a forward-paper lane, exploratory" only if ALL hold (main run: 0.50% cost, lock rule):**
- B1 the worst of ten starts is above zero and above holding every seasoned smaller-band stock from that start;
- B2 the median-start account ends above 95% of the 200 random accounts;
- B3 the median of ten starts stays above zero without the single most profitable stock.

Otherwise the report names each condition that failed, with its number. Nothing here creates a paper lane; the report may propose one.

## Wording

Whatever the outcome: "not shown here", never "no edge". A failed cell is a starved or mis-specified test until the long history says otherwise.

# Edge hunt R: the TradingView "ML composite" indicator, and the X-post checklists, on NSE daily data (23 Nov 2026)

Owner's question (22-23 Nov 2026): "You have all this bhavcopy data, you can run the ML part, right? Also tuned to some of these photos I shared?"

Registration `design/EDGE_HUNT_R_PREREG_2026-11-23.md` (md5 3fbe97868a63883780ca8501ccd9f63f), committed in 68d0158 before any run. Part R1: `tools/research/edge_hunt_r1.py` -> `design/data/edge_hunt_r1.json` (main session). Part R2: `tools/research/edge_hunt_r2.py` -> `design/data/edge_hunt_r2.json`, full write-up `design/EDGE_HUNT_R2_2026-11-23.md` (built by a delegated agent; headline figures checked by the main session against the JSON). Paper study on past prices; nothing traded; not a buy or sell call.

## The answer

1. **The indicator, rebuilt and run on every liquid NSE stock's daily bars, 2011 to 2026: both registered readings "not shown here".** Its "learning" did not change the result (the weights stayed within 0.197 to 0.204 of the starting 0.20). Traded on its own Buy/Sell signals it lost about half a percent per trade against the average liquid stock after cost, in both 2011-2018 and 2019-2026, with the whole range below zero.
2. **Its "accuracy" on daily NSE stocks is a coin toss: 49.3% to 50.6%** for each vote and the composite (the indicator's own panels show 60% to 77% on the Nifty chart). Direction 10 sessions ahead is not predicted by these five votes on this data.
3. **The X-post checklists, as extra measures in the combination model: "not shown here".** They did not raise the share of runners in its 20 a night (pooled -0.2 in 100, range -0.9 to 0.7). Two small leads: slightly fewer early falls and a slightly better 20-session result after cost.
4. **The checklists as written:** Haseeb's 3Q rule fired 256 times in 2021-2026 with runners like any stock's (25.8 against 26.1 in 100) and more early falls (45.3 against 41.9). The quality checklist fired only 22 times in six years. Yash's small-account recipe fired 2,469 times with runners and early falls about the same as any stock's.
5. **Nothing here beat the slow strength list on money:** over 60 sessions its 20 a night were 5.1% ahead of the average stock, against 2.4% for the model with the checklists.

## R1. The indicator itself

**What was run.** Five votes per stock per session: SuperTrend (10, 3); close above its 20-session EMA; close above the day's average traded price (VWAP on a daily bar); 14-session regression slope above zero; close above the previous day's central pivot range. Each vote's accuracy is the share of its calls right about the direction h sessions later over its last N judged calls; weights move toward accuracy at a learning rate of 0.1 with a floor of 0.05. Primary setting: the indicator's own daily ("swing") setting, N = 200, h = 10; its default N = 100, h = 5 beside it. Buy when the composite reaches 0.60, sell at 0.40; strong version 0.75 / 0.25. Long only, next open to next open, 0.40% cost a round trip, every stock in the liquid universe (Rs 5 crore a day). Compared with the same five votes at equal weights, the 20-session EMA alone and SuperTrend alone.

**Readings (registered).**
- R1a "the learning adds something": **not shown here.** ML minus equal weights, per trade against the average stock: -0.006% (-0.051 to +0.054) in 2011-2018, +0.012% (-0.028 to +0.057) in 2019-2026.
- R1b "the composite pays after cost": **not shown here.** The whole range is below zero in both periods: -0.508% (-0.577 to -0.409) per trade in 2011-2018, -0.459% (-0.523 to -0.380) in 2019-2026.

**Per trade, after 0.40% cost** (net = the trade's own result; against average = minus the average liquid stock over the same days):

| 2011-2018 | Trades | Net | Against average (90% range) | Made money, in 100 | Days held | Trades per stock a year |
|---|---|---|---|---|---|---|
| ML (200, 10) | 29,454 | +0.005% | -0.508% (-0.577 to -0.409) | 28.7 | 8.2 | 15.1 |
| Equal weights | 44,114 | -0.146% | -0.502% (-0.538 to -0.453) | 29.8 | 5.0 | 22.6 |
| 20-session EMA alone | 29,849 | -0.055% | -0.598% (-0.650 to -0.520) | 25.6 | 7.8 | 15.3 |
| SuperTrend alone | 5,399 | +0.314% | -1.262% (-1.634 to -0.849) | 34.6 | 39.7 | 2.8 |
| ML strong (0.75 / 0.25) | 18,375 | +0.275% | -0.541% (-0.645 to -0.387) | 29.1 | 14.3 | 9.4 |

| 2019-2026 | Trades | Net | Against average (90% range) | Made money, in 100 | Days held | Trades per stock a year |
|---|---|---|---|---|---|---|
| ML (200, 10) | 69,730 | +0.334% | -0.459% (-0.523 to -0.380) | 28.6 | 8.5 | 14.8 |
| Equal weights | 105,840 | +0.041% | -0.472% (-0.511 to -0.423) | 29.2 | 5.2 | 22.5 |
| 20-session EMA alone | 72,031 | +0.269% | -0.522% (-0.582 to -0.449) | 25.8 | 7.9 | 15.3 |
| SuperTrend alone | 13,430 | +2.724% | -0.774% (-1.144 to -0.387) | 37.5 | 40.3 | 2.9 |
| ML strong (0.75 / 0.25) | 43,056 | +0.889% | -0.427% (-0.549 to -0.281) | 29.5 | 14.6 | 9.1 |

The indicator's default setting (100, 5) gave the same picture: -0.531% and -0.470% against the average. ML was a little better than the 20-session EMA alone in both periods (+0.090% and +0.062% per trade, ranges above zero) and than SuperTrend in 2011-2018, but that is "less bad", not money.

**Accuracy, the indicator's own way** (share of stock-sessions where the vote's direction matched the close 10 sessions later; 487,874 and 1,168,424 stock-sessions):

| Vote | 2011-2018 | 2019-2026 |
|---|---|---|
| SuperTrend | 49.33% | 49.98% |
| close above 20-session EMA | 49.48% | 49.99% |
| close above the day's VWAP | 50.53% | 50.21% |
| regression slope above zero | 49.47% | 50.11% |
| close above previous day's CPR | 49.76% | 49.98% |
| composite, learned weights | 49.58% | 50.10% |
| composite, equal weights | 49.57% | 50.11% |

**Why it loses, in plain words.** The five votes carry almost no information about where a stock goes over the next two weeks on daily bars (about 50% right). Trading their flips means about 15 round trips per stock a year; each one pays 0.40%, and fewer than 3 trades in 10 made money. The learned weights cannot help when every vote is equally close to a coin toss.

**Check after the run (not registered, labelled).** The average-stock line here is rebalanced every session. Over 2019-2026 it grew 21.2% a year, against 17.6% for the same stocks bought and held in 8-session windows (242 windows). So the line runs about 3.6 points a year ahead of buying and holding; over a trade of 8.5 sessions that is about 0.12%. On a buy-and-hold yardstick the ML trade would be about -0.34% instead of -0.46% against the average: still below zero, so the reading does not change. The comparisons between systems (ML against equal weights, against EMA, against SuperTrend) use the same line on both sides and are not affected.

**Checked by a second route.** Plain per-stock loops recomputed all five votes and the ML composite (weights by plain Python) on 6 stocks over 11,604 stock-sessions of 2019-2026: 0 mismatches in SuperTrend, EMA, VWAP, CPR and the composite; 1 in the regression slope (a slope within rounding of zero). The 2011-2018 slice was not checked this way. The dry run on 2024-2026 also gave 0 mismatches.

**Limits.** Daily bars only: the indicator is promoted for intraday use, which this cannot test. A reconstruction from the published text, not the closed script (no accuracy smoothing; floor 0.05; CPR with no neutral zone). The 2019-2026 slice could count entries only from 2019-01-10 (the liquid list needs 252 sessions of history and the slice started 246 sessions before 1 January); entries of the first six sessions of 2019 are missing. Trades still open when a slice ended were closed at its last open (25 in 2011-2018, 597 in 2019-2026). Long only.

## R2. The X-post checklists

Full write-up, tables and every build-time choice: `design/EDGE_HUNT_R2_2026-11-23.md`.

- **BASE reproduces edge hunt O2 exactly**: 299,134 rows on 421 evenings, all 52 per-year figures identical.
- **R2a reading: not shown here.** PLUS (O2's 38 measures plus 14 from the posts) was ahead of BASE in 3 of 4 years, but the pooled difference was -0.2 runners in 100 (-0.9 to 0.7); its 60-session result against the average stock was 2.36% against 2.07%.
- **Leads:** PLUS had fewer early falls (-1.0 in 100, range -2.1 to -0.3) and a better 20-session result after cost (+0.19 points, range 0.02 to 0.38). Small.
- **What the model used from the posts:** the depth of the base (rank 10 or 11 of 52 every year) and the size of the first leg (rank 8 to 19 in three of the years). The market-permission flag rose from rank 40 in 2023 to rank 6 in 2026. The breakout bar and the EMA stack ranked 30 or lower every year.
- **Money, pooled over 299 test evenings** (60-session result against the average stock; 20-session after cost): BASE +2.07% / +0.10%; PLUS +2.36% / +0.29%; slow strength list +5.11% / +1.28%.
- **The rules as written, 2021 to 2026** (descriptions, not tests):

| Rule | Signals | Runners in 100 (any stock) | Early falls in 100 (any stock) | 60 sessions against average | 20 sessions after cost |
|---|---|---|---|---|---|
| Haseeb's 3Q with market permission | 256 | 25.8 (26.1) | 45.3 (41.9) | +0.69% (-2.03 to 3.42) | -0.49% (-1.95 to 0.95) |
| Quality checklist (Kaushal, Hiren, Siddharth) | 22 | too few | | | |
| Yash's small-account recipe | 2,469 | 24.6 (25.4) | 42.5 (42.0) | +1.22% (0.14 to 2.07) | -0.14% (-0.78 to 0.37) |

  On helping-market evenings Haseeb's rule had 5.8 more early falls in 100 than any stock (1.3 to 11.0), a lead.

## What this means

- The indicator is a display of where price has been. On daily NSE stocks its votes are right about half the time, and trading its flips loses the cost on most trades. Whether it does better on 5-minute Nifty bars cannot be told from this data; its own table's "accuracy" counts each bar of one trend many times (the fault explained in `design/COMBO_FORWARD_LANE_READ_AMENDMENT_2026-11-22.md`).
- The posts' checklists describe stocks that are no more likely to run than other liquid stocks on the same evening. The base's depth and the first leg carry a little information that the model used; the rules as written did not pick better stocks.
- Where the model and the checklists both fall short is the same place as edge hunts O2, P and Q: they can sort stocks a little, but the slow strength list makes more money over 60 sessions.

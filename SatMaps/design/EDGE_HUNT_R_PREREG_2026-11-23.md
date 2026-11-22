# Edge hunt R: the "ML composite" indicator, and the X-post checklists, on NSE daily data (registration, 23 Nov 2026)

Owner, 22-23 Nov 2026, after sharing a TradingView indicator ("ML-Enhanced Multi-Indicator Composite Signal") and screenshots of X posts with setup checklists: "You have all this bhavcopy data, you can run the ML part, right? Also tuned to some of these photos I shared?"

Written before any number of this study exists. The code that runs it checks this file's md5 first. Paper study on past prices only; nothing is traded.

Standing method (owner, 22 Nov): no new idea gets its own averaged pass/fail as the only read; each part below is also read by situation (market state, year), and outcomes include the tail in each stock's own units, not only an average. Things found by looking are leads. A pooled result near zero is "unproven", never "no edge".

## Part R1: the indicator itself, rebuilt from its published description, on daily bars

The indicator's script is closed. This is a reconstruction from its own published text (versions 2.2 to 2.5) and the owner's screenshot (five votes, "20% Each" baseline, a CPR row). Where the text does not say, the choice is made here and stated.

**Data.** The joined NSE store (`BHAV` = joined 2010-2026 daily files, loader `web/tools/panel_ca.load_panel`), read in two slices so the machine's memory is enough: slice A from 2010-01-01 to 2019-06-30, slice B from 2018-01-01 to 2026-11-17. Entries counted from slice A are those made from 2011-03-01 to 2018-12-31; from slice B, 2019-01-01 to the last session that can still be followed. Each slice starts at least 250 sessions before its first counted entry, so every running state (averages, SuperTrend, weights) is warm.

**Stocks.** On each signal evening, `patterns_core.universe` (Rs 5 crore a day median over 20 sessions, price Rs 20 or more, 240 of the last 252 sessions traded, not a fund, not a flat-range stock), funds from `asym_core.fund_symbol_mask` or, if that fails on a long slice, edge hunt F's fund list.

**The five votes, each stock, each session** (adjusted prices unless stated; +1 bull, -1 bear):
1. SuperTrend, period 10, multiplier 3.0 (TradingView's standard: ATR as Wilder's average of true range; bands on (high + low) / 2; direction flips when the close crosses the previous band).
2. Moving average: close above its 20-session exponential average.
3. VWAP: on a daily bar the session VWAP is the day's average traded price, which the daily file carries; vote = raw close above the day's average traded price.
4. Linear regression: slope of the least-squares line through the last 14 closes above zero.
5. CPR (central pivot range) from the previous session: pivot = (H + L + C) / 3, bottom = (H + L) / 2, top = 2 x pivot - bottom; vote = today's close above the higher of top and bottom ("Above TC" in the owner's screenshot). Below it counts as bear (the text names no neutral state).

**The "ML" weighting, as the text describes it.** Each vote's prediction at session s is judged at session s + h: right if its sign equals the sign of (close at s + h minus close at s). At session t only predictions made at t - h or earlier are judged (no look-ahead). Accuracy of a vote = share right over its last N judged predictions. Once 20 or more are judged, weights move toward accuracy / sum of accuracies at the learning rate (w = w + 0.1 x (target - w)), each weight is floored at 0.05 and the weights are rescaled to sum to 1. Before that the weights are equal (0.20). The text's "performance smoothing" is not specified; none is applied (stated). Composite = sum of weights over the bull votes, between 0 and 1.

**Settings.** Primary: the text's own setting for daily charts, "Swing Trading (4h-1D): Learning Period: 200, Prediction Horizon: 10". Second, reported beside it: the text's default, N = 100, h = 5. Learning rate 0.1. Thresholds as published: Strong Buy 0.75, Buy 0.60, Sell 0.40, Strong Sell 0.25.

**The trade, long only (overnight short selling of cash shares is not open to a retail trader).**
- Entry: on an evening where the composite first reaches 0.60 or more after being under it (a "Buy" fires on change), and the stock is in the universe that evening and not already held: buy at the next session's open. Not entered if that next bar is locked (high equals low) or missing.
- Exit: on the first later evening where the composite is 0.40 or less ("Sell"): sell at the next session's open. If the stock stops trading, sell at its last close (counted). An entry still open when the slice's data ends is closed at the last open and counted (reported how many).
- Strong version, reported beside it: enter at 0.75, exit at 0.25.
- Cost 0.40% per round trip.
- Result of a trade: net return, and **net excess** = net return minus the average liquid stock's return over the same open-to-open window (an equal-weight line of the universe, members fixed by the evening before each session, built from opens).

**What is compared, on the same stocks and days, same entry and exit timing, same cost.**
- ML: the weighted composite (primary).
- EQUAL: the same five votes at 0.20 each (the "EQUAL WT" baseline row of the indicator's own table).
- EMA20: close above / below the 20-session exponential average alone (enter on the close crossing above, exit on the close crossing below).
- SUPERTREND: SuperTrend alone (enter on its flip to bull, exit on its flip to bear).

**Also reported, the indicator's own way:** each vote's accuracy and the composite's accuracy (composite 0.5 or more = bull) over all universe stock-sessions, ML against EQUAL, as the indicator's table shows them. This is set beside the money result: its table measures direction, not money.

**Readings, fixed now (primary setting; the second setting and the strong version are reported, not read).** Ranges: 90%, by a moving-block bootstrap over entry sessions (blocks of 60 consecutive sessions, 2,000 draws, seed 20261123); for a difference between two systems the same blocks are drawn for both.
- R1a "the learning adds something": ML's mean net excess per trade above EQUAL's with the range of the difference above zero, in both periods (2011-2018 and 2019-2026). Otherwise "not shown here".
- R1b "the composite pays after cost": ML's mean net excess per trade above zero with its range above zero in both periods. Otherwise "not shown here".
- R1c, reported with no verdict: ML against EMA20 and against SUPERTREND; trades per stock-year, share of trades that made money, average days held, the largest losing trades, time in the market; all of it by year and by market state on the entry evening (share of universe stocks above their 50-session average: 60 or more helping, 40 or less hurting, else mixed).

**Limits, stated now.** Daily bars only: the indicator is promoted for intraday use, which this cannot test. The reconstruction may differ from the closed script in detail (smoothing, floor, CPR neutral zone). Long only.

## Part R2: the X-post checklists, given to the combination model and read as written

**R2a. The checklists as measures in the combination model.** Edge hunt O2 exactly (`tools/research/edge_hunt_o.py` with `own=True`, run unchanged in setting: store 2020-04-01 to 2026-11-17, every third evening, patterns_core universe, own-unit runner = a close 6 usual daily moves above the next open before a close 3 below, within 60 sessions; HistGradientBoosting depth 4, learning rate 0.05, 300 rounds, at least 200 rows a leaf, L2 1.0, seed 20261122; walk-forward test years 2023, 2024, 2025, 2026; training only on rows whose 60 sessions end before the test year starts; a year scored only with 50,000 training rows). Two models on identical rows:
- BASE: O2's 38 measures. It must reproduce O2's per-year figures; if it does not, that is reported first and the comparison still runs.
- PLUS: the 38 and these checklist measures (my reading of the posts; definitions fixed now):
  1. `m_perm`: the market line (equal-weight universe line; the daily file has no index series) is NOT below both its 10- and 20-session averages (Haseeb rule 1).
  2. `stage2`: close above the 150-session average and the 200-session average higher than 20 sessions ago.
  3. `leg`: the rise from the lowest close of the 60 sessions before the highest close of the last 60 sessions, up to that highest close (Q1 strong first leg).
  4. `leg_big`: up days of 2 or more usual daily moves on volume 1.5 times or more the 50-session average, inside that leg.
  5. `base_depth`: fall from that highest close to the lowest low since it (%) (Q2: under 20% deep).
  6. `base_len`: sessions since that highest close.
  7. `vol_dry10`: volume of the last 10 sessions against the 50 before (Q2: volume drying up).
  8. `bo_q3`: today's close above that highest close, closing in the top quarter of the day's range, on volume 1.5 times the 50-session average (Q3).
  9. `to_spike`: today's money traded against its 50-session median (the "Rs 3 crore to Rs 100 crore" rush).
  10. `undercut`: in the last 5 sessions a low went under the 20-session exponential average and today's close is back above it (Yash, MA undercut).
  11. `lin_r2`: R-squared of a straight line through the log closes of the last 60 sessions (linear, smooth movers).
  12. `wick20`: average upper wick over 20 sessions, as a share of the day's range ("not too many upper wicks").
  13. `ema20_share`: share of the last 20 closes above the 20-session exponential average ("follows the 10/20 average").
  14. `above_emas`: close above its 10-, 20- and 50-session exponential averages (key EMA levels).
  The posts' other items are already in O2's 38 (near the 250-session high, money traded and its change, usual daily move = ADR, contraction, group rank, market breadth) or cannot be measured from the daily file (company size / free float, intraday "room left", a trader's first-glance judgement).
- **Reading R2a, fixed now: "the posts' measures add something"** if PLUS's 20 a night hold more own-unit runners than BASE's 20 in 3 or more of the 4 test years, AND the pooled difference has its 90% range above zero (moving-block bootstrap over test evenings, blocks of 20 evenings, 2,000 draws, seed 20261123), AND PLUS's 60-session result against the average stock is not below BASE's. Otherwise "not shown here".
- Reported beside it: PLUS's and BASE's 20 against the slow strength list's 20 and against any stock: runners and early falls in 100, the 60-session result against the average stock, and the 20-session result against the average stock after 0.40% cost; by year and by market state. Permutation weights of all 52 measures in each test year (where the 14 rank).

**R2b. The checklists as written, read by situation (descriptive; leads).** Three rules, my reading of the posts, thresholds fixed now. A stock counts again for a rule only after 20 sessions without it. Every evening of the store from 2021 (not every third), universe stocks.
- HASEEB_3Q: `m_perm` true; close within 15% of its 250-session high; close above the 50-session average and the 50 above the 200; `leg` 30% or more with `leg_big` 2 or more; `base_depth` 20% or less with `base_len` 5 or more; `vol_dry10` 0.8 or less on the evening before today; `bo_q3` true.
- QUALITY (Kaushal Thapa, Hiren Gabani, Siddharth Porwal posts): `m_perm` true; group's 63-session rank 80 or more; `stage2`; `lin_r2` 0.8 or more with a rising line; `wick20` under that evening's universe median; contraction (last 5 sessions' range against the last 60) 0.8 or less; `above_emas`; today's volume 1.5 times its 50-session average with the close within 3% of its 20-session high.
- YASH_SMALL_ACCOUNT: usual daily move in the top third of that evening's universe (high ADR); liquidity rush (`to_spike` 3 or more, or 20-session median money traded 2 times the 100 before); `undercut` true within the last 10 sessions; contraction 0.7 or less within the last 10 sessions; today's close above its 20-session highest close (the entry on the right-hand side).
- For each rule: signals, runners and early falls in 100 (own units, as O2), the 60-session result against the average stock, the 20-session result against the average stock after 0.40% cost, and the same for any universe stock on the same evenings; by year and by market state (situation-map cuts: 60+ helping, 40 or less hurting, else mixed). Cells under 100 signals are printed as counts only. No pass/fail: these are descriptions of what the posts' rules did on 2021-2026.

## What is not done

No setting is tuned to the outcome. No intraday data. No company size or free float. The posts' authors' own trade management (stops, size, scaling) is not modelled beyond what is written above.

## Files

Code: `tools/research/edge_hunt_r1.py` (part R1), `tools/research/edge_hunt_r2.py` (part R2). Numbers: `design/data/edge_hunt_r1.json`, `design/data/edge_hunt_r2.json`. Report: `design/EDGE_HUNT_R_2026-11-23.md`.

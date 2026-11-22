# Edge hunt O: combinations. A model free to combine liquidity, gaps, market situation, footprints, strength and group, scored on years it has not seen. Registration (22 Nov 2026)

Owner, 22 Nov: "evaluate non mechanical ways ... different permutation and combinations ... liquidity, gaps, market situational awareness, institutional footprints ... which you keep testing in mechanical unidimensional ways only".

## What is different from edge hunts J to N

Those took one hand-written sign at a time and averaged it over every evening. Here no rule is written. A tree model is given every measure at once and is free to find which combinations go with a big runner (trees split on one measure inside the branch of another, so "this footprint, in this kind of market, at this liquidity" is exactly what it can find). The only things fixed in advance are what it is given, what it is asked to predict, and how it is scored. That fixing is what makes a flexible model's result believable; it is not a rule about stocks.

## Data

Prices and the daily file's columns through `panel_ca` (joined NSE store), sessions from 1 Apr 2020. Rows: every stock in `patterns_core.universe` on every third evening. Nothing is downloaded. Named-buyer feeds are left out (they exist for 2026 only and would stand in for the calendar).

## What the model is given (every measure uses data up to that evening only)

- **Liquidity**: money traded (20-session middle value, log); the same against the 100 sessions before; price (log).
- **Gaps**: today's open against yesterday's close, in the stock's usual daily moves; the largest such gap in 20 sessions; how many gaps over 3% in 20 sessions; did today close above its open.
- **Today's bar**: today's move in usual moves; where it closed in the day's range; volume against its 50-session mean; close against the day's average traded price.
- **Footprints**: delivery over 10 sessions against the 50 before; volume on up days against down days over 20; trade size over 10 sessions against the 50 before; today's delivery against 20 sessions; delivered share of volume; the share of the last 10 sessions closing above the day's average price.
- **Strength**: rise over 21, 63 and 126 sessions and over the year to a month ago, each as a rank among the universe that evening; distance under the 250-session high; distance from the 20-, 50- and 200-session averages.
- **Character**: the usual daily move; the last 5 sessions' range against the last 60 (contraction); the last 3 sessions' high-to-low span in usual moves.
- **Group**: the group's 63-session rise as a rank among groups; the share of its stocks above their 50-session average; is the group's ratio to the market at a 63-session high.
- **Market situation** (the same for every stock that evening): the share of stocks above their 50-session average; its change over 5 and 20 sessions; sessions since it was last under 20 (capped at 60); the market line's 20-session move; the share of stocks at a 250-session high; how spread out stocks' 20-session moves are.

## What it is asked to predict

**A runner**: from the next open, a close 30% or more above the entry comes before a close 15% or more below it, within 60 sessions. (Second outcome, reported only: the 60-session result against the average stock.)

## Model and folds, fixed now

`sklearn` HistGradientBoostingClassifier, depth 4, learning rate 0.05, 300 rounds, at least 200 rows a leaf, L2 1.0, seed 20261122. No tuning, no feature selection, one run. Test years 2023, 2024, 2025 and 2026 (to the last evening with 60 sessions after it); for each, the model is trained only on evenings whose 60-session outcome was complete before the test year began.

## Scoring, fixed now

On each test evening the model's 20 highest-scored stocks are compared with (a) every stock that evening, (b) the 20 strongest by 63-session rise, (c) the 20 strongest by the year-to-a-month-ago rise. Measures: runners in 100; the share that fell 15% first; the mean 60-session result against the average stock. Ranges by bootstrap over evenings (2,000 draws, 90%).

- **"The combination adds something"**: in 3 or more of the 4 test years the model's 20 hold more runners than both (b) and (c), and over the four years together its runner rate is above each of them with the 90% range of the difference clear of zero.
- Otherwise: "not shown that combining adds to plain strength". Either way the report says where the model looks (below), because that is the answer to "which combinations".
- Nothing is called proven. A pass earns a nightly "combination score" shown beside the shortlist with its out-of-year record, and a forward paper lane of its top names. No verdict word and no frozen rule changes.

## Reading the model (reported whatever the score)

Which measures it leans on most (by shuffling one at a time on the last test year); and the model's own favourite situations in plain words: a three-level tree fitted to its scores, each leaf printed with how many runners it actually held in the test years.

## Limits, stated before the run

Five and a half years, of which the model first sees two. Outcomes of nearby evenings overlap (hence every third evening and the gap before each test year). Today's group map applied to past dates. No intraday data, no results numbers, no named buyers. A model can find a pattern of one period; the test years are the guard, and 2025-26 behaved differently from 2021-24 in every earlier study.

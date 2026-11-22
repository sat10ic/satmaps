# Edge hunt Q: the tells before a short burst (2 to 5 sessions). A model free to combine every measure, scored on years it has not seen. Registration (22 Nov 2026)

Owner, 22 Nov: "study other such situations which also showed some pattern in short burst type sessions 2-3 days, or other shorter timeframes ... Do the dynamic testing now to find some tells." Method as edge hunts O and O2: no rule is written; a tree model is given every measure at once; only what it is given, what it predicts and how it is scored are fixed here, before any outcome is computed. A pooled result near zero is written "unproven", never "no edge". Anything found by looking (importance, situations, pairs, market-state reads, the 2026 named-buyer description) is labelled a lead with its count.

## What earlier studies already showed (not repeated here)

Explosion signs (14 Nov): one-day explosions are 0.46 in 100 stock-days; the strongest single signs were a 10%+ day today (11x) and results filed after the close (9x), but half the results explosions gapped 5%+ at the open. High movers section 11: buying an ignition day at the next open gave 11.9 in 100 a 10% close within 5 sessions against 5.2 for any stock, and also 8.5 crashes against 3.2, and lost to the average stock over 10 sessions. Edge hunt O2: with outcomes in each stock's own units, the market's state is what the model leans on first. This study asks the short-horizon question in own units, with all of those measures and new short ones together, from the next open, after cost.

## Data

Prices and the daily file's columns through `panel_ca.load_panel()` (joined NSE store, `STALK_SINCE=2020-04-01`, `STALK_UNTIL=2026-11-20`; the store's last session is 17 Nov 2026). Rows: every stock in `patterns_core.universe` on **every evening** (not every third: the outcomes are 2 to 5 sessions long) from edge hunt O's first evening (the store's 319th session, mid-2021) to the last evening with 5 sessions after it. A row needs a usable entry: the next session's open exists and that session was not locked at one price (high equal to low: it could not be bought), and a close 5 sessions on exists. Fund screen: `asym_core.fund_symbol_mask(P)`, falling back to edge hunt F's fund list as edge hunt O does. Results filings: `design/data/feeds/ep_earnings_merged.jsonl`, rows with source `nse_announcements` and an `nse_filed_at` time (2021-2026), timed as edge hunt J does. Bulk/block deals and insider filings (2026 only) are NOT given to the model. Nothing is downloaded.

## What the model is given (every measure uses data up to that evening only, except the results flag, which uses filings public before the next open)

**Edge hunt O's 38 measures, code copied unchanged**: liquidity (money traded, its change, price), gaps (today's gap in usual moves, the largest gap and the count of 3%+ gaps in 20 sessions, closed above its open), today's bar (move in usual moves, close in the range, volume against 50 sessions, close against the day's average price), footprints (10-session delivery, up-day against down-day volume, trade size, today's delivery, delivered share, closes above the day's average price), strength (21/63/126-session and year-to-a-month-ago rise ranks, distance under the 250-session high, distance from the 20/50/200-session averages), character (usual daily move, 5-session range against 60, 3-session span), group (63-session rank, breadth, ratio at a high) and market (breadth, its 5- and 20-session change, sessions since a washout, the market line's 20-session move, share at a 250-session high, spread of 20-session moves).

**28 new short-horizon measures**:
- Shape of the last 1-3 sessions: today is an inside day (high at or under yesterday's high, low at or over yesterday's low); how many of the last 3 sessions were inside days; today's range is the smallest of the last 7 (narrow-range 7); today's range in usual moves; the last 3 sessions' mean range against the 10 before them; the mean close position in the day's range over the last 3 sessions; yesterday's move and the day before's, in usual moves; yesterday's range against today's (a quiet day after a big day); today's close against today's open in usual moves (what happened after the gap); the gap held (today's low at or above yesterday's close); today's close against yesterday's high, in usual moves.
- Pivots and run: the close against the highest high of the 5, 10 and 20 sessions before today, in usual moves (above zero = closed through it); how many of the last 5 sessions closed higher; the 5-session move in usual moves.
- Volume: the mean volume of the 5 sessions before today against the 50 before those (drying up); the mean volume of the last 3 sessions against the 50 before them (expanding).
- Calendar and own history: weekday of the next session; sessions since the stock's own last close-to-close 10% up day (0 = today, capped at 250); how many 10% up days in the last 60 sessions.
- Catalysts with exact times: a results filing became public between today's open and the next open (2 = after today's close, on a holiday before the next session or before 09:15 of the next session; 1 = during today's session; 0 = none); a results filing became public in the 3 sessions before today; sessions since the last results filing became public (capped at 130).
- Market and group, short: the market line's move today and over 5 sessions; its group's 5-session move as a rank among groups.

Usual daily move = the mean high-to-low range in percent over the 20 sessions to the evening (as edge hunt O2). 66 measures in all.

## What it is asked to predict (four outcomes, each its own model, each reported separately)

Entry = the next session's open. Closes only, so no session can touch both levels; nothing on the entry session is credited except its close.

1. **Burst in 3 (the main outcome)**: within the next 3 sessions (the entry session's close counts as the first), a close 3 or more usual daily moves above the entry comes before any close 1.5 usual daily moves below it. "Early fall" = a close 1.5 usual moves below the entry comes first.
2. **Burst in 2**: the same within 2 sessions.
3. **Burst in 5**: the same within 5 sessions.
4. **A 10% day in 3 (the plain outcome)**: within the next 3 sessions, a session closing 10% or more above the previous close, where for the entry session the rise is counted from the entry open (no credit for the gap that came before the entry). Early fall for this outcome is the same own-unit fall within 3 sessions.

Plain results reported beside every outcome: from the entry open to the close 3 sessions on, and 5 sessions on, against the average row that evening, and after a 0.40% round-trip cost.

## Model and folds, fixed now

`sklearn` HistGradientBoostingClassifier with edge hunt O's settings unchanged: depth 4, learning rate 0.05, 300 rounds, at least 200 rows a leaf, L2 1.0, seed 20261122, every other setting the library default (so its automatic early stopping on a 10% internal split applies, as it did in O and O2). No tuning, no feature selection, one run. Test years 2023, 2024, 2025, 2026 (by the entry session's year); for each, the model is trained only on evenings whose 5-session outcome was complete before the test year's first session.

## Scoring, fixed now

On each test evening, for each outcome: the model's 20 highest-scored stocks against (a) every row that evening, (b) today's 20 biggest gainers (close to close), (c) the 20 strongest by 63-session rise. Reported for each, by year and pooled: bursts in 100, early falls in 100, the plain 3- and 5-session result against the average row before cost and after the 0.40% cost, and the list's own 3- and 5-session result after cost. Ranges: 90%, block bootstrap over test evenings (blocks of 10 consecutive test evenings, 2,000 draws, seed 20261122), because neighbouring evenings' outcomes overlap.

**Reading 1, "the model finds bursts"** (read for each of the four outcomes; outcome 1 is the headline): in 3 or more of the 4 test years the model's 20 hold more of that outcome than both (b) and (c), and over the four years together its rate is above each with the 90% range of the difference clear of zero. Otherwise: "not shown that the model finds bursts better than the simple lists" (and whether it beats any stock is stated beside it).

**Reading 2, "worth trading after cost"** (read for the main model's 3-session hold; the same rule is also reported for each other model at its own horizon, 3 sessions for outcomes 2 and 4, 5 for outcome 3): the model's 20 beat the average row by more than the 0.40% cost, i.e. the pooled net result against the average has its 90% range above zero, that net figure is above zero in 3 or more of the 4 years, and the list's own pooled result after cost is above zero. Otherwise "not shown to pay after cost". A pass is a lead for a forward paper lane, not a rule.

## The tells (reported whatever the score; all leads found by looking)

- **Measures leaned on**: permutation importance (average precision, 3 repeats, 40,000 test rows) of each year's model on its own test year, averaged over the four years; the first 15 with their weight in each year.
- **Favourite situations in plain words**: a three-level tree fitted to the out-of-year scores of all test rows (at least 6,000 rows a leaf), each leaf with its rows, evenings, actual burst and early-fall rates in the test years, and the same per year.
- **By market state**: the same scoring of the model's 20 against the lists inside each market state (helping = 60+ in 100 stocks above their 50-session average, hurting = 40 or fewer, else mixed; and the market line's 20-session move above or at-or-under 2.76%), and a two-level tree on the scores inside each state (at least 3,000 rows a leaf).
- **What the picked stocks look like**: the middle value of the leaned-on measures among the model's 20 against all rows.
- **Interaction pairs**: Friedman's H on the model's log-odds for pairs among the 8 most leaned-on measures (each year's model, 1,000 test rows, an 8-point quantile grid), averaged over years; the top 5 pairs, each shown as a three-by-three table of actual burst rates in the test years with counts.
- **The gap**: the mean next-open gap of each list; the share of the model's 20 (and of its bursts) that opened more than 3% above tonight's close; of the move from tonight's close to the close 3 sessions on, the share that was in the gap, for the model's bursts.
- **Named buyers, 2026 only, described, not modelled**: rows on an evening when a promoter market purchase became public (edge hunt J's timing) or an institution was a net bulk/block buyer, with their burst rate against any row on the same evenings.

## Limits, stated before the run

Five and a half years, the model first sees about a year and a half. The test years were already used by edge hunts O and O2 for other outcomes: a further look at the same years. Evenings' 3-session outcomes overlap and the same stocks recur night after night (hence the block bootstrap). Daily closes only: no intraday path, so a buy at the open cannot be stopped inside the day here. Locked opens are dropped (could not be bought), which flatters nothing but removes some of the biggest bursts. Today's group map applied to past dates. The results feed has the time of a filing, not its numbers, and its coverage before mid-2021 is thin. 0.40% is a flat cost; small stocks and gap-up opens cost more in practice. Four outcomes are read; one passing by chance is possible.

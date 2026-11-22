# Edge hunt P: the market-state lead and the combination model on 2011-2020 (22 Nov 2026)

Registration: `design/EDGE_HUNT_P_PREREG_2026-11-22.md` (md5 d686c211ebd9fdfa8aa8a936b70fc549, committed before any outcome was computed: f04c289). Numbers: `design/data/edge_hunt_p.json`. Script: `tools/research/edge_hunt_p.py`. Prices: the joined NSE daily files from 4 Jan 2010, read in three overlapping slices; 605 evenings with entries from 2011 to 2020, 177,546 stock-evenings.

**Part 1 reading: not shown here.** The market-state lead does not repeat on 2011-2020. Early falls were, if anything, more common after a strong market month.

**Part 2 reading: not shown here.**
- Only 4 of the 7 test years had enough training rows to score; 5 were needed.
- In all 4 the model's 20 held more own-unit runners than both strength lists, and the pooled ranges are clear of zero.
- It leaned first on how much the stock usually moves (calm stocks), not on the market's state; breadth came second.

## Part 1. Registered reading: not shown here, for any stock and for the slow strength list

The lead from edge hunt O2 was: when the market line was up more than 2.76% over 20 sessions, a stock had more runners and fewer early falls. On 2011-2020 neither half held.

- **Runners**: a little higher after a strong market month, but not clearly. Any stock: +1.70 in 100 (range -0.31 to +3.81). Slow list: +1.15 (-1.07 to +3.35).
- **Early falls**: the opposite of the lead. They were also a little higher after a strong market month: any stock +1.74 in 100 (-1.58 to +5.08), slow list +2.03 (-1.48 to +5.49).
- **Year by year**:
  - Any stock: more runners in 3 of 10 years and fewer early falls in only 1 of 10. The reading needed 7 of 10 for each.
  - Slow list: 4 and 4.
- **Bad years for the lead**: in 2015, 2017 and 2018 the strong-month evenings had clearly more early falls (ranges clear of zero), and for the slow list also clearly fewer runners in 2017-2019.
- **The one year that looked like O2**: 2020, where the slow list after a strong market month had 39.6 runners in 100 against 30.3.

So the 2.76% rule is a 2023-2026 pattern that this decade does not repeat. Following O2's rule, this is written "not shown here", not "no edge". Any stock had 22.4 runners and 42.1 early falls in 100 over all ten years.

### Any stock

| Entry year | Evenings above / other | Runners in 100: above / other | Difference (90% range) | Early falls in 100: above / other | Difference (90% range) |
|---|---|---|---|---|---|
| 2011 | 6 / 14 | 4.9 / 7.0 | -2.09 (-3.61 to -0.52) | 71.4 / 56.1 | +15.28 (+7.12 to +23.35) |
| 2012 | 16 / 6 | 12.3 / 12.8 | -0.49 (-9.44 to +7.58) | 50.6 / 48.5 | +2.07 (-14.15 to +18.67) |
| 2013 | 4 / 4 | 5.6 / 5.9 | -0.26 (-2.03 to +1.43) | 84.6 / 80.3 | +4.24 (+1.53 to +6.66) |
| 2014 | 35 / 26 | 33.4 / 33.2 | +0.17 (-6.38 to +6.90) | 31.6 / 26.5 | +5.10 (+0.41 to +9.90) |
| 2015 | 31 / 51 | 11.7 / 14.2 | -2.52 (-5.30 to +0.17) | 59.2 / 47.2 | +11.98 (+4.90 to +19.30) |
| 2016 | 42 / 40 | 26.2 / 24.2 | +2.01 (-3.17 to +7.26) | 40.0 / 31.5 | +8.50 (-1.33 to +18.02) |
| 2017 | 43 / 40 | 30.1 / 31.8 | -1.70 (-5.42 to +2.29) | 34.6 / 29.2 | +5.34 (+0.68 to +9.67) |
| 2018 | 23 / 59 | 6.9 / 12.8 | -5.88 (-7.94 to -3.95) | 69.1 / 51.7 | +17.34 (+9.15 to +24.75) |
| 2019 | 24 / 58 | 15.3 / 22.8 | -7.53 (-11.09 to -3.83) | 46.4 / 45.5 | +0.94 (-7.03 to +8.97) |
| 2020 | 49 / 34 | 33.7 / 31.0 | +2.68 (-4.56 to +9.98) | 27.5 / 31.8 | -4.29 (-17.10 to +7.86) |
| **all ten** | 273 / 332 | **23.3 / 21.6** | **+1.70 (-0.31 to +3.81)** | **43.0 / 41.3** | **+1.74 (-1.58 to +5.08)** |

### The 20 strongest over the year to a month ago (slow list)

| Entry year | Evenings above / other | Runners in 100: above / other | Difference (90% range) | Early falls in 100: above / other | Difference (90% range) |
|---|---|---|---|---|---|
| 2011 | 6 / 14 | 15.8 / 15.0 | +0.83 (-5.00 to +6.79) | 43.3 / 44.3 | -0.95 (-11.43 to +10.12) |
| 2012 | 16 / 6 | 19.1 / 16.7 | +2.40 (-4.38 to +9.17) | 33.4 / 29.2 | +4.27 (-5.94 to +15.32) |
| 2013 | 4 / 4 | 6.2 / 6.2 | +0.00 (-2.50 to +2.50) | 83.7 / 78.8 | +5.00 (-3.75 to +12.50) |
| 2014 | 35 / 26 | 40.1 / 38.7 | +1.49 (-5.36 to +7.96) | 23.3 / 24.8 | -1.52 (-7.15 to +3.88) |
| 2015 | 31 / 51 | 14.5 / 16.6 | -2.05 (-6.47 to +2.22) | 61.9 / 43.1 | +18.80 (+10.58 to +27.16) |
| 2016 | 42 / 40 | 15.0 / 19.0 | -4.00 (-8.96 to +0.77) | 51.2 / 36.4 | +14.82 (+5.10 to +24.11) |
| 2017 | 43 / 40 | 31.6 / 41.0 | -9.37 (-13.61 to -5.08) | 32.4 / 23.0 | +9.44 (+4.52 to +14.12) |
| 2018 | 23 / 59 | 9.8 / 16.0 | -6.23 (-9.64 to -2.72) | 70.0 / 54.9 | +15.08 (+5.35 to +24.27) |
| 2019 | 24 / 58 | 17.3 / 24.0 | -6.67 (-11.34 to -2.16) | 36.2 / 37.2 | -0.91 (-7.52 to +5.58) |
| 2020 | 49 / 34 | 39.6 / 30.3 | +9.30 (+2.52 to +16.42) | 23.8 / 30.7 | -6.96 (-19.36 to +4.48) |
| **all ten** | 273 / 332 | **25.1 / 23.9** | **+1.15 (-1.07 to +3.35)** | **40.5 / 38.5** | **+2.03 (-1.48 to +5.49)** |

Years 2011-2013 have very few evenings (20, 22 and 8; see Data problems), so their ranges mean little.

### By breadth (share of stocks above their 50-session average), all ten years

| Breadth on the evening | Evenings | Any stock: runners / early falls in 100 (90% ranges) | Slow list: runners / early falls in 100 (90% ranges) |
|---|---|---|---|
| 60 or more | 333 | 23.8 (22.3 to 25.2) / 44.6 (42.3 to 46.8) | 26.0 (24.5 to 27.4) / 41.7 (39.4 to 43.9) |
| 40 or less | 145 | 18.9 (17.3 to 20.6) / 34.6 (31.5 to 37.8) | 20.3 (18.3 to 22.3) / 33.4 (30.1 to 36.9) |
| between | 127 | 22.4 (20.0 to 24.8) / 43.8 (40.0 to 47.6) | 25.2 (22.7 to 27.7) / 40.1 (36.3 to 44.2) |

- **Weak breadth (40 or less)**: the fewest runners (18.9 in 100 for any stock) and also the fewest early falls (34.6). Quiet markets are quiet both ways.
- **Strong breadth (60 or more)**: the most of both (23.8 and 44.6).
- **The lead does not show here either.** No breadth state has more runners and fewer falls at once, which is what the market-state lead would need.

### Secondary look, labelled: inside O2's own branch

O2's branch was a market where stocks' 20-session moves are spread between 10.72 and 12.30. Within it, 58 evenings were above 2.76% and 109 were not:

| Stocks | Runners in 100: difference (90% range) | Early falls in 100: difference (90% range) |
|---|---|---|
| Any stock | +2.76 (-1.52 to +6.87) | +6.18 (-0.52 to +12.58) |
| Slow list | +0.34 (-3.93 to +4.90) | +6.41 (+0.02 to +13.03) |

Early falls went the wrong way again, so the lead does not hold inside its own branch either.

### After the run, not registered: evenings with 100 or more usable stocks

Edge hunt O skips any evening with fewer than 200 usable stocks. With the Rs 5 crore a day money-traded floor fixed in rupees, that skip removes most evenings of 2011-2013. With the floor at 100 there are 800 evenings, and the result is the same reading:

| Stocks | Runners in 100: difference (90% range) | Early falls in 100: difference (90% range) | Years with more runners / fewer early falls |
|---|---|---|---|
| Any stock | +1.50 (-0.32 to +3.41) | +0.34 (-2.48 to +3.34) | 3 / 2 |
| Slow list | +2.08 (+0.10 to +4.07) | +1.41 (-1.53 to +4.32) | 3 / 3 |

## Data problems (measured)

- **Delivery**: the delivered-quantity column is empty in the daily files until late 2019. Delivery measures are present on 0% of rows in 2011-2018, about 20-24% in 2019 and 100% in 2020 (`coverage_by_entry_year`). So for any model trained on these years, the three delivery measures are effectively absent.
- **Trade size**: present on 53% of 2011 rows (trade counts start mid-2011), and fully from 2012.
- **Small universe in 2011-2013**: under O's 200-usable-stock rule, 195 of 368 evenings in the first slice were skipped. 2011, 2012 and 2013 keep only 20, 22 and 8 evenings. The reason is the liquidity floor, which is fixed in rupees and so is stricter in early years.
- **Groups**: today's group map is applied to the past. 50-64% of stock-evenings fall in the "unknown" group (stocks no longer listed or not mapped), and the group's rank is present on only 64-75% of rows. Group measures are therefore weak in this decade.

## Checks by a second route

- **The copied feature code matches O's own code**: run from edge_hunt_o.py's own source text on the same panel (1 Apr 2020 - 31 Dec 2021) on the evening of 13 Jul 2021, it gives identical values for all 605 rows × 38 measures, and identical runner and fall labels.
- **The slices agree where they overlap**: on the evenings two slices both cover, the two computations agree on every row, every measure and every label. Those were 3 evenings in Sept 2015 (695 rows) and 2 in Feb 2020 (635 rows).
- **Part 1 and Part 2 were not computed by separate code.** Part 1 came out identical on two runs; Part 2 has one run.

## Part 2. Registered reading: not shown here. Only 4 of the 7 test years could be scored, and the model was ahead of both strength lists in all 4

The registered bar was "ahead of both strength lists in 5 or more of 7 years, and pooled ranges clear of zero".

- **Three folds were not scored.** 2014, 2015 and 2016 had 10,614, 21,080 and 42,710 training rows. Edge hunt O's rule needs 50,000, and it was not changed. The rows are short because O's 200-usable-stock floor removes most evenings of 2011-2013 (see Data problems).
- **So 5 of 7 could not be reached.** In the 4 scored years (2017-2020) the model's 20 had more own-unit runners than both lists every year.
- **The pooled ranges are clear of zero** (scored years, 330 evenings):
  - against the 63-session list: +9.92 (+8.45 to +11.35)
  - against the slow list: +6.33 (+5.03 to +7.56)
  - against any stock: +9.58 (+8.59 to +10.54)
- **Net: the combination did better in every year that could be tested, but on too few years for the bar set beforehand.** That makes it a lead that held on unseen years, not a pass.

| Year | Training rows | Any stock: runners in 100 | Model's 20 | 20 strongest over 63 sessions | 20 strongest over the year to a month ago | Model ahead of both? |
|---|---|---|---|---|---|---|
| 2014 | 10,614 | not scored: under 50,000 training rows | | | | |
| 2015 | 21,080 | not scored: under 50,000 training rows | | | | |
| 2016 | 42,710 | not scored: under 50,000 training rows | | | | |
| 2017 | 63,536 | 30.9 | 39.0 | 28.5 | 36.1 | yes |
| 2018 | 89,420 | 11.1 | 20.8 | 16.3 | 14.3 | yes |
| 2019 | 120,117 | 20.6 | 30.8 | 21.5 | 22.0 | yes |
| 2020 | 143,330 | 32.6 | 43.0 | 27.7 | 35.8 | yes |
| **scored years** | | **23.9** | **33.4** | **23.5** | **27.1** | |

The same story as O2 shows in the other measures:

- **Early falls**: the model's 20 had more than either list (pooled 40.1 in 100, against 34.9 for the 63-session list, 37.6 for the slow list and 40.8 for any stock).
- **60-session result**: less on average than either list (+2.81% against the average stock, against +3.84% and +4.51%).
- **So**: more runners, about as many early falls as any stock, a lower average. It picks a different kind of stock, not a better one on average.

| Year | Early falls in 100: any stock / model / 63-session / slow | 60 sessions against the average stock, %: model / 63-session / slow |
|---|---|---|
| 2017 | 32.0 / 29.4 / 23.6 / 27.9 | -0.08 / +9.07 / +9.58 |
| 2018 | 56.6 / 54.6 / 45.0 / 59.1 | +2.48 / +3.24 / -0.99 |
| 2019 | 45.7 / 43.5 / 40.6 / 36.9 | +2.90 / +1.38 / +3.81 |
| 2020 | 29.3 / 33.2 / 30.5 / 26.6 | +5.96 / +1.62 / +5.57 |

### What the model leans on (last fold, 2020): not the market's state first

1. usual daily move (%) (0.042)
2. market: share of stocks above their 50-session average (0.0113)
3. money traded against the 100 sessions before (0.0036)
4. distance from its 200-session average (%) (0.0033)
5. last 5 sessions' range against the last 60 (0.0033)
6. distance under its 250-session high (%) (0.0022)
7. largest opening gap in 20 sessions (%) (0.0018)
8. price (log) (0.001)
9. trade size over 10 sessions against the 50 before (0.0008)
10. closed above its open today (0.0001)
11. close against the day's average traded price (%) (0.0001)
12. volume on up days against down days (20 sessions) (0.0)

- **Registered question, "does it again lean on the market's state first?": no.**
  - The largest weight, by far, is the stock's own usual daily move (0.042).
  - The market's breadth comes second (0.0113). The first market measure ranks 2nd.
- **Every earlier fold has the same order**: usual daily move first, then a market measure.
- 2017: usual daily move (%) (0.031); market: share of stocks above their 50-session average (0.0108); market: that share's change over 20 sessions (0.0049)
- 2018: usual daily move (%) (0.0354); rise over the year to a month ago, rank (0.0053); market: 20-session move (%) (0.005)
- 2019: usual daily move (%) (0.0295); market: how spread out stocks' 20-session moves are (0.011); market: share of stocks at a 250-session high (0.0075)
- **In O2 on 2021-2026**, the market's 20-session move came first and usual daily move was not in the first twelve.

The runner here is measured in the stock's own usual moves, which was meant to make jumpiness neutral, yet on this decade the model still sorts by it. Its favourite situations, below, say which way: **calm stocks** (usual daily move 3.01% or less), in a broad market. One possible reading, not tested: over 60 sessions a steady trend is worth more of a calm stock's small daily range than of a jumpy one's. If so, "6 usual moves up" is easier for calm stocks in a rising decade. This is the opposite of edge hunt O, where the %-based runner rewarded jumpy stocks.

### Its situations in plain words (test years 2017-2020)

| Situation | Stock-evenings | Runners in 100 | Fell 3 usual moves first, in 100 | 60 sessions v average |
|---|---|---|---|---|
| usual daily move (%) at or under 3.01 and market: share of stocks above their 50-session average over 77.85 and market: sessions since a washout (capped at 60) over 59.00 | 4,927 | 30.5 | 49.6 | +0.67% |
| usual daily move (%) at or under 3.01 and market: share of stocks above their 50-session average at or under 77.85 and market: that share's change over 20 sessions at or under -8.60 | 8,909 | 28.7 | 46.1 | +1.02% |
| usual daily move (%) at or under 3.01 and market: share of stocks above their 50-session average over 77.85 and market: sessions since a washout (capped at 60) at or under 59.00 | 3,320 | 37.6 | 31.4 | +0.04% |
| usual daily move (%) at or under 3.01 and market: share of stocks above their 50-session average at or under 77.85 and market: that share's change over 20 sessions over -8.60 | 15,828 | 26.0 | 50.2 | +1.23% |
| usual daily move (%) over 3.01 and usual daily move (%) at or under 4.58 and distance from its 200-session average (%) over 7.07 | 20,537 | 27.3 | 37.3 | +1.29% |
| usual daily move (%) over 3.01 and usual daily move (%) over 4.58 and distance from its 200-session average (%) over 28.29 | 8,160 | 22.6 | 28.9 | +3.26% |
| usual daily move (%) over 3.01 and usual daily move (%) at or under 4.58 and distance from its 200-session average (%) at or under 7.07 | 25,426 | 20.7 | 46.9 | -1.32% |
| usual daily move (%) over 3.01 and usual daily move (%) over 4.58 and distance from its 200-session average (%) at or under 28.29 | 21,020 | 16.9 | 32.9 | -2.45% |

- Any stock in the scored test years: 23.7 runners in 100.
- **The first split is on the stock's usual daily move**; then, for calm stocks, on the market's breadth.
- **Best cell (a lead found by looking)**: calm stocks, breadth above 77.85%, and a washout within the last 59 sessions. 3,320 stock-evenings: 37.6 runners and 31.4 early falls in 100.

### Reported only (registered as such): delivery measures blanked on every row

Identical to the registered run in every number. That follows from the data:

- **Every scored fold had already left the three delivery measures out.** In every fold's training rows they had fewer than two distinct values (`measures_left_out_of_fit_by_fold`).
- **That includes 2020**: its training rows end before the delivery column fills in late 2019.
- **So on this decade the delivery footprints were never available to the model at all.**

### After the run, not registered (added when the pause ended): the unscored folds scored anyway

**Folds scored down to 10,000 training rows**, same rows as the registered run:

- Ahead of both lists in **7 of 7** years.
- Pooled: model 32.5, 63-session list 22.1, slow list 25.3, any stock 23.5 runners in 100.
- Model minus the 63-session list: +10.40 (+9.27 to +11.52).
- Model minus the slow list: +7.21 (+6.18 to +8.14).
- First weight: usual daily move, then breadth.

| Year | Training rows | Any stock | Model's 20 | 63-session list | Slow list |
|---|---|---|---|---|---|
| 2014 | 10,614 | 33.3 | 45.2 | 29.9 | 39.5 |
| 2015 | 21,080 | 13.3 | 20.5 | 14.3 | 15.8 |
| 2016 | 42,710 | 25.2 | 31.2 | 18.5 | 17.0 |
| 2017 | 63,536 | 30.9 | 39.0 | 28.5 | 36.1 |
| 2018 | 89,420 | 11.1 | 20.8 | 16.3 | 14.3 |
| 2019 | 120,117 | 20.6 | 30.8 | 21.5 | 22.0 |
| 2020 | 143,330 | 32.6 | 43.0 | 27.7 | 35.8 |
| **all scored** | | **23.5** | **32.5** | **22.1** | **25.3** |

**Evenings with 100 or more usable stocks** (more evenings in 2011-2014; 2014 still under 50,000 training rows):

- Ahead of both in **6 of 6** scored years.
- Model 30.9 against 21.1 and 23.5.
- Ranges: +9.73 (+8.59 to +10.84) and +7.33 (+6.24 to +8.47).
- First weight: usual daily move again.

These are looks after the run: they say the registered result was not held back by an unlucky early fold. They cannot turn "not shown here" into a pass.

## Run notes

- **The first full run stopped after 18 minutes** with no output and no error. Its log and exit status were not captured, so the cause is unknown.
- **The second run finished normally** (exit status 0). Available memory never fell below 8.6 GB, and the script itself used about 0.35 GB. It took about 1 h 45 min on a shared machine.
- **Part 1 matches**: its numbers from the second run are identical to the Part 1 committed earlier (1596298).
- **One forced change from O's model code**: sklearn 1.9.1 refuses a column with fewer than two distinct values in training. Such a column (the delivery measures, every fold) is left out of that fold's fit and given weight 0. A tree cannot split on such a column, and with every column usable the fit is O's exactly. Checked on synthetic data: same predictions and weights as a fit without the column.
- **Not run**: `--reproduce-o2` (this script rerun on O2's own 2020-2026 setting). The full pipeline is checked against O's code at the feature level only.

## Limits

- The 2.76% threshold was found by looking on 2023-2026. Here it is applied to every evening.
- Evenings overlap; no cost is taken off; the daily file only.
- Earlier single-rule hunts used this long store, so these years are new only to these two questions.

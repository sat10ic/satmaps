# Edge hunt P: the market-state lead on 2011-2020 (22 Nov 2026). Part 1 done, Part 2 not yet run

Registration: `design/EDGE_HUNT_P_PREREG_2026-11-22.md` (md5 d686c211ebd9fdfa8aa8a936b70fc549, committed before any outcome was computed: f04c289). Numbers: `design/data/edge_hunt_p.json`. Script: `tools/research/edge_hunt_p.py`. Prices: the joined NSE daily files from 4 Jan 2010, read in three overlapping slices; 605 evenings with entries from 2011 to 2020, 177,546 stock-evenings.

**Part 2 (the combination model on 2014-2020) has not run yet.** The first full run was ended from outside after 18 minutes. It printed nothing and left no error, and the cause is not known. The owner then paused heavy jobs on the machine. Part 1 needs no model and was computed from the saved feature rows. A later `--eval` recomputes Part 1 with the same seed and adds Part 2.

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
- **Part 1 was not computed a second way.** Its numbers come from one code path.

## Still to run (Part 2, heavy, paused)

`python3 tools/research/edge_hunt_p.py --eval` will produce the rest. It needs an idle machine for about 20 minutes or more.

- **What it produces**: test years 2014-2020, the model's 20 against both strength lists and any stock, pooled differences, what the model leans on in the last fold (and in each fold), its situations, and a run with the delivery measures blanked (reported only).
- **What to expect**:
  - The 2014 and probably the 2015 and 2016 folds may have under 50,000 training rows and go unscored under O's rule, because 2011-2013 lost most evenings to the 200-stock floor. The registered 5-of-7 bar may then be unreachable.
  - A column with no values in a fold's training rows (delivery before late 2019) is left out of that fold's fit, because the installed sklearn (1.9.1) refuses such a column. A tree could not split on it anyway; with every column usable the fit is O's exactly.
- **Not run either**: `--reproduce-o2`, which would rerun O2 in its own 2020-2026 setting with this script as a third check.

## Limits

- The 2.76% threshold was found by looking on 2023-2026. Here it is applied to every evening.
- Evenings overlap; no cost is taken off; the daily file only.
- Earlier single-rule hunts used this long store, so these years are new only to these two questions.

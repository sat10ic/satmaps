# Edge hunt P: the market-state lead and the combination model on 2011-2020, years they have never seen. Registration (22 Nov 2026)

A follow-up to edge hunt O2 (`design/EDGE_HUNT_O2_PREREG_2026-11-22.md`, results `design/EDGE_HUNT_O2_2026-11-22.md`), written after its result was seen and before any outcome on 2011-2020 is computed. O2 used 2021-2026 only. Its two things to check here:

1. A lead found by looking: when the market line had risen more than 2.76% over 20 sessions there were 31.0 own-unit runners to 34.5 early falls in 100; otherwise 23.8 to 45.7 (inside a "moderately spread market" branch, test years 2023-2026).
2. The combination model's 20 a night held 33.9 runners in 100 against 31.1 for the slow strength list and 25.5 for the 63-session list, ahead of both in only 2 of 4 test years, and it leaned first on the market's state.

## Data

Prices and the daily file's columns through `panel_ca.load_panel()` (joined NSE store, 1 Jan 2010 onward; read-only; nothing downloaded). The machine allows about 6 years of sessions per load, so the store is read in three overlapping slices (1 Jan 2010 - 31 Dec 2015, 1 Jun 2014 - 31 May 2020, 1 Nov 2018 - 30 Apr 2021); each slice keeps edge hunt O's 318 sessions of warm-up, features are computed inside each slice and the rows are stitched by evening (each evening is taken from the earliest slice in which it and its 60 sessions after are complete). Evenings: every third session on one grid counted from the store's first session. Entries in 2021 are not used; 2021 prices are used only to finish the 60-session outcomes of late-2020 evenings.

Known before the run (from the raw files, not from outcomes): the delivered-quantity column is empty until late 2019 (about 23% of 2019 rows, 89% of 2020 rows), and the trade-count column is empty in 2010 and about half of 2011. So the three delivery measures (delivery over 10 sessions against the 50 before; today's delivery against 20 sessions; delivered share of volume) are absent for all training rows before late 2019 and the trade-size measure for the first months. The tree model accepts missing values; nothing is filled in. Coverage of every measure by year is reported.

## Definitions (copied from edge hunt O2, unchanged)

- Universe, the 38 measures and their exact computation: `tools/research/edge_hunt_o.py` (copied unchanged into `tools/research/edge_hunt_p.py`; the copy is checked to give the same feature matrix as edge hunt O's own code on a 2021 evening).
- **Own-unit runner**: from the next open, a close 6 usual daily moves or more above the entry comes before a close 3 usual daily moves or more below it, within 60 sessions (usual daily move = the stock's mean high-to-low range over the 20 sessions to the evening). **Own-unit early fall**: the 3-usual-move fall comes first.
- **Market line's 20-session move**: edge hunt O's equal-weight line of liquid, non-fund stocks, its rise over 20 sessions in %. **Breadth**: share of universe stocks above their 50-session average.
- **Slow strength list**: the 20 strongest by rise over the year to a month ago (rank among the universe that evening). **63-session list**: the 20 strongest by 63-session rise. **Any stock**: every universe stock that evening.
- Ranges: 90%, bootstrap over evenings, 2,000 draws.

## Part 1: the market-state lead, threshold fixed at 2.76%

On every evening with entry in 2011-2020, for (a) any stock and (b) the slow strength list: own-unit runners in 100 and own-unit early falls in 100, on evenings when the market line's 20-session move is above 2.76% against all other evenings. Pooled over the ten years, and by entry year. Evenings within each group are resampled for the range of the difference. Also reported: the same by breadth state (60 or more / 40 or less / between), and, labelled as a secondary look only, the lead inside O2's own branch (how spread out stocks' 20-session moves are: over 10.72 and at or under 12.30).

**Reading, fixed now, for (a) and (b) separately: "holds on unseen years"** if above-threshold evenings have more runners and fewer early falls than the rest, both 90% ranges of the pooled differences clear of zero, and the runner difference is above zero in 7 or more of the 10 years and the early-fall difference below zero in 7 or more of the 10 years (a year with no above-threshold evening counts as not agreeing). Otherwise **"not shown here"**. A failure is never written "no edge".

## Part 2: edge hunt O2 on 2011-2020

Same 38 measures, same model (`HistGradientBoostingClassifier`, depth 4, learning rate 0.05, 300 rounds, at least 200 rows a leaf, L2 1.0, seed 20261122), same own-unit runner, same scoring (the model's 20 highest-scored a night against any stock and the two strength lists; runners in 100, early falls in 100, 60-session result against the average stock). Walk-forward: test years 2014, 2015, 2016, 2017, 2018, 2019, 2020 (by entry year); each trained only on evenings from 2011 on whose 60-session outcome was complete before the test year began (a fold with under 50,000 training rows is not scored, as in O). No tuning, one run.

**Reading, fixed now: "the combination adds something"** if the model's 20 hold more own-unit runners than both strength lists in 5 or more of the 7 test years, and over the seven years its runner rate is above each list with the 90% range of the difference clear of zero. Otherwise **"not shown here"**, never "no edge".

**Registered question, reported whatever the score: does it lean on the market's state first?** "Yes" if the measure with the largest weight (permutation importance, average precision, on the last test year 2020, 60,000 rows, 3 repeats, as in O) is one of the seven market measures. Also reported: its first twelve measures, and its favourite situations in plain words (a three-level tree fitted to its out-of-year scores, as in O).

**Reported only, not a reading** (because the delivery column is empty before late 2019): the same Part 2 with the three delivery measures set to missing on every row, and the measures' weights in every fold.

## Checks by a second route

- The copied feature code against edge hunt O's own code (run from its source text) on the same panel and evening in 2021: every value equal.
- The evenings that two slices both cover: the features computed in each slice compared.
- Run in the 2020-2026 setting, the script reproduces edge hunt O2's published numbers (`design/data/edge_hunt_o2.json`), if the machine allows the load.

## Limits, stated before the run

2011-2020 have not been used by edge hunt O, O2 or the situation map, but earlier single-rule hunts (A to F2 and others) used the long store, so these years are not untouched by the project, only by these two questions. The 2.76% threshold was found by looking, inside one branch of a tree on 2023-2026; here it is applied to all evenings. Today's group map is applied to past dates; stocks no longer listed fall into one "unknown" group. Footprint measures are mostly absent before late 2019. Overlapping evenings; the same stocks picked night after night. No cost taken off. The daily file only.

# Edge hunt Q: the tells before a short burst (22 Nov 2026)

Registration: `design/EDGE_HUNT_Q_PREREG_2026-11-22.md` (md5 11dffe817eaf8983937d86b4d5f7faad), committed before the run (fc37d1d). Script: `tools/research/edge_hunt_q.py`. Every number here is in `design/data/edge_hunt_q.json` (the year tables can be printed from it with `python3 tools/research/edge_hunt_q.py --render`). One registered run, no follow-up.

Data: 951,223 stock-evenings on 1,317 evenings (13 Jul 2021 to 9 Nov 2026), every liquid stock every evening, 66 measures given to the model together (edge hunt O's 38, plus 28 short ones: the last 1-3 sessions' shape, pivots, volume drying up and expanding, weekday, the stock's own 10% days, results filings with their exact times). The model learned only from earlier years and was scored on 2023, 2024, 2025 and 2026. Everything is measured from the next session's open, with closes only.

**A burst** = within 3 sessions, a close 3 of the stock's usual daily moves above the entry, before any close 1.5 usual moves below it. The usual daily move is the stock's average high-to-low range over the last 20 sessions (about 3.6% for the middle stock). So for a typical stock a burst is roughly +10% in 3 days before a -5% close. **An early fall** = the -1.5 close comes first.

## The answer in four lines

1. **The model finds bursts (registered reading met, for all four outcomes).** Its 20 stocks a night held 4.65 bursts in 100 against 1.74 for any stock, 2.69 for today's 20 biggest gainers and 1.36 for the 20 strongest over 63 sessions, ahead of both lists in all 4 test years.
2. **It does not pay after cost (registered reading not met, for all four outcomes).** Held 3 sessions, its 20 did 0.30% worse than the average stock after the 0.40% cost (range -0.41 to -0.20), and the list's own result after cost was -0.29%. The best figure was the 5-session hold of the 5-session model: -0.06% against the average (-0.22 to +0.10), +0.10% own (-0.23 to +0.42). That is unproven, not a loss and not a gain.
3. **It finds early falls too.** The same 20 held 15.8 early falls in 100 against 8.9 for any stock. It picks stocks where something has just started to happen, in both directions, with more of it upward than usual (about 29 bursts for every 100 early falls, against 19 for any stock).
4. **The burst is not mostly in the opening gap.** Only 4.3 in 100 of the model's picks opened more than 3% above the evening close, 7.8 in 100 of its bursts did, and for its bursts only 2.0% of the move from the evening close to the close 3 sessions on was in the gap.

## Year by year (bursts in 100, early falls in brackets)

### Burst within 3 sessions (the main outcome)

| Year | Any stock | Model's 20 | Today's 20 gainers | 20 strongest over 63 | Model, 3 sessions, after cost, against the average | Model, 3 sessions, own result after cost |
|---|---|---|---|---|---|---|
| 2023 | 2.1 (7.4) | 5.5 (12.7) | 3.0 (10.3) | 1.5 (7.0) | -0.14% | +0.07% |
| 2024 | 1.7 (8.8) | 4.8 (18.0) | 3.2 (12.3) | 1.4 (9.3) | -0.39% | -0.38% |
| 2025 | 1.5 (9.6) | 4.0 (15.3) | 2.0 (12.1) | 1.1 (9.6) | -0.21% | -0.37% |
| 2026 | 1.7 (10.1) | 4.2 (17.5) | 2.5 (12.1) | 1.5 (9.1) | -0.50% | -0.53% |
| **all four** | 1.74 (8.94) | **4.65 (15.82)** | 2.69 (11.69) | 1.36 (8.74) | -0.30 (-0.41 to -0.20) | -0.29 (-0.49 to -0.11) |

Model minus gainers +2.0 in 100 (+1.6 to +2.4); minus the strongest-63 list +3.3 (+2.9 to +3.7); minus any stock +2.9 (+2.6 to +3.3). Both simple lists also lose after cost: gainers -0.72% against the average (-0.80 to -0.62), strongest-63 -0.59% (-0.73 to -0.45). Buying yesterday's biggest gainers for 3 days is the worst of the three.

### Burst within 2 sessions

| Year | Any stock | Model's 20 | Gainers | Strongest 63 | Model, 3 sessions, after cost, against the average | own |
|---|---|---|---|---|---|---|
| 2023 | 0.9 (4.2) | 3.1 (8.0) | 1.6 (6.3) | 0.4 (3.9) | -0.23% | -0.02% |
| 2024 | 0.7 (4.6) | 2.7 (11.4) | 1.8 (7.2) | 0.5 (4.7) | -0.41% | -0.40% |
| 2025 | 0.7 (4.8) | 2.7 (9.5) | 1.3 (6.9) | 0.5 (4.9) | -0.23% | -0.38% |
| 2026 | 0.7 (5.1) | 2.5 (11.7) | 1.2 (6.8) | 0.5 (4.7) | -0.73% | -0.76% |
| **all four** | 0.79 (4.67) | **2.74 (10.07)** | 1.48 (6.81) | 0.50 (4.55) | -0.39 (-0.48 to -0.29) | -0.38 (-0.57 to -0.19) |

### Burst within 5 sessions

| Year | Any stock | Model's 20 | Gainers | Strongest 63 | Model, 5 sessions, after cost, against the average | own |
|---|---|---|---|---|---|---|
| 2023 | 5.1 (13.6) | 11.4 (18.6) | 6.1 (16.8) | 4.8 (12.9) | +0.16% | +0.71% |
| 2024 | 4.2 (17.3) | 10.2 (27.1) | 6.5 (21.1) | 4.5 (18.0) | -0.23% | -0.04% |
| 2025 | 3.9 (19.0) | 9.6 (25.1) | 4.8 (21.1) | 3.2 (19.5) | +0.15% | -0.01% |
| 2026 | 4.4 (19.5) | 8.2 (27.8) | 5.4 (21.4) | 4.6 (17.2) | -0.37% | -0.34% |
| **all four** | 4.42 (17.28) | **9.88 (24.55)** | 5.69 (20.04) | 4.27 (16.92) | -0.06 (-0.22 to +0.10) | +0.10 (-0.23 to +0.42) |

Above zero against the average in 2 of 4 years, where 3 were required. Unproven.

### A 10% day within 3 sessions (the plain outcome; the entry day counts only from the open)

| Year | Any stock | Model's 20 | Gainers | Strongest 63 | Model, 3 sessions, after cost, against the average | own |
|---|---|---|---|---|---|---|
| 2023 | 1.0 (7.4) | 4.3 (7.0) | 2.7 (10.3) | 2.4 (7.0) | -0.37% | -0.16% |
| 2024 | 1.6 (8.8) | 7.6 (9.8) | 5.0 (12.3) | 3.4 (9.3) | -0.47% | -0.46% |
| 2025 | 1.1 (9.6) | 4.9 (9.5) | 2.9 (12.1) | 2.2 (9.6) | -0.61% | -0.76% |
| 2026 | 1.3 (10.1) | 5.6 (10.9) | 3.5 (12.1) | 2.5 (9.1) | -0.65% | -0.68% |
| **all four** | 1.23 (8.94) | **5.61 (9.25)** | 3.53 (11.69) | 2.60 (8.74) | -0.52 (-0.65 to -0.38) | -0.51 (-0.77 to -0.26) |

This one is the most striking and the most disappointing. The model's 20 had a 10% day four and a half times as often as any stock (5.61 against 1.23 in 100) with almost no extra early falls (9.25 against 8.94). Yet held to the third close they still lost 0.52% to the average after cost. So the 10% days happened and were given back by the third close. Holding to a fixed close does not capture them. Capturing them would take an exit on the day itself, which closes alone cannot test.

Ranges are 90%, from a block bootstrap over test evenings (blocks of 10 evenings). Differences between lists are printed to one decimal in the numbers file.

## The tells (all found by looking at the test years: leads, not results)

### What the model leaned on (burst in 3; average over the four years' models, shuffling one measure at a time)

1. usual daily move (0.0060; it prefers the calmer stocks: its picks' middle usual move was 3.07% against 3.56% for all)
2. today's delivery against its 20-session average (0.0027; picks' middle 1.49 times, all 0.76)
3. price (0.0017; picks' middle about Rs 320 against Rs 585)
4. the market's move today (0.0017)
5. money traded a day (0.0014)
6. distance under the 250-session high (0.0011; picks' middle 17% under, all 15%)
7. the last 3 sessions' high-to-low span, in usual moves (0.0011; picks 2.26 against 1.61)
8. sessions since results were last public (0.0011)
9. the market's 5-session move (0.0010)
10. market breadth (0.0010)
11. rise over the year to a month ago, rank (0.0008; picks slightly weaker, 42nd against 50th)
12. sessions since its own last 10% day (0.0008; picks 185 against 223)
13. results public since today's open (0.0005)
14. the 5-session move, in usual moves (0.0005; picks +0.55 against 0)
15. today's range, in usual moves (0.0005; picks 1.29 against 0.89)

Put in plain words, the model's typical pick is **a cheaper, calmer stock that has just woken up**. Today's delivery is about double its recent normal, the last three days and today were wider than usual, it is up a little over five days, it is somewhat under its yearly high, and it has had a 10% day sometime in the past year. Of the 28 new short measures, only the 3-session span, today's range, the 5-session move, the own-10%-day count and the two results measures made the first 15. Inside days, narrow-range-7, closes in the top of the range, volume drying up, pivots and the weekday did not. For the 10% outcome the list was similar: usual move, today's delivery, delivered share of volume, price, distance under the high, sessions since its last 10% day. The picks covered 1,215 different stocks over 19,060 stock-evenings.

### The model's favourite situations (a three-level tree fitted to its scores; any stock: 1.7 bursts and 8.9 early falls in 100)

| Situation | Stock-evenings (evenings) | Bursts in 100 | Early falls in 100 | Bursts by year 2023 / 24 / 25 / 26 |
|---|---|---|---|---|
| market up more than 4.29% over 20 sessions, today's delivery over 0.65 of normal, price under about Rs 138 | 21,303 (311) | 3.6 | 8.4 | 4.6 / 3.4 / 2.4 / 1.5 |
| market up 4.29% or less, today's delivery over 0.76 of normal, last 3 sessions' span over 3.07 usual moves | 25,818 (642) | 3.0 | 12.6 | 3.4 / 4.0 / 2.9 / 2.1 |
| market up more than 4.29%, delivery over 0.65, price over Rs 138 | 123,555 (311) | 2.2 | 8.3 | 3.0 / 1.8 / 1.7 / 1.8 |
| market up 4.29% or less, delivery over 0.76, span 3.07 or less | 223,002 (642) | 1.9 | 10.9 | 1.6 / 1.9 / 1.8 / 2.1 |
| market up more than 4.29%, delivery 0.65 or less, usual move 4.30% or less | 65,030 (311) | 1.7 | 6.6 | 2.2 / 1.5 / 1.0 / 1.4 |
| market up 4.29% or less, delivery 0.76 or less, usual move 3.55% or less | 121,855 (642) | 1.4 | 10.6 | 1.2 / 1.5 / 1.3 / 1.5 |
| market up more than 4.29%, delivery 0.65 or less, usual move over 4.30% | 32,883 (311) | 1.1 | 4.2 | 1.2 / 1.1 / 0.6 / 1.3 |
| market up 4.29% or less, delivery 0.76 or less, usual move over 3.55% | 136,897 (642) | 1.0 | 6.6 | 0.8 / 0.9 / 1.0 / 1.3 |

- The first split is the market. The second is always today's delivery against normal, in every branch. The best corner is **a cheap stock taking unusual delivery in a market up more than 4% over a month**. It burst twice as often as any stock (3.6 in 100) with no more early falls (8.4), but it faded every year, from 4.6 in 2023 to 1.5 in 2026.
- In a flat or falling market the best corner was a stock with heavy delivery after a wide three days. It burst at 3.0 in 100 but fell early 12.6 times, so more happens in both directions.
- Stocks with low delivery today and a high usual move were the quietest corner in every market (about 1 burst in 100).

### By market state (the model's 20 against the lists, burst in 3; evening counts in brackets)

| Market | Any stock | Model's 20 | Gainers | Strongest 63 | Model, after cost, against the average |
|---|---|---|---|---|---|
| helping, breadth 60+ (448) | 1.9 (7.3) | 4.9 (14.6) | 3.1 (11.2) | 1.4 (8.0) | -0.40 (-0.57 to -0.25) |
| mixed (260) | 1.5 (10.2) | 3.9 (17.0) | 2.6 (12.1) | 1.6 (9.0) | -0.35 (-0.50 to -0.22) |
| hurting, breadth 40 or under (245) | 1.6 (10.7) | 5.0 (16.9) | 2.0 (12.3) | 0.9 (9.9) | **-0.08 (-0.24 to +0.11)** |
| market up more than 2.76% over 20 sessions (407) | 2.0 (7.6) | 4.7 (13.8) | 3.1 (10.9) | 1.4 (7.7) | -0.35 (-0.54 to -0.18) |
| market up 2.76% or less (546) | 1.5 (10.0) | 4.6 (17.3) | 2.4 (12.3) | 1.3 (9.5) | -0.27 (-0.39 to -0.16) |

- The model kept its lead over both lists in every market state, and its lead over today's gainers was largest in a hurting market: +2.9 in 100 (+2.2 to +3.5). In a hurting market, buying the day's biggest gainers was worst (-0.84% after cost against the average).
- **The only place the model's 3-day hold came near even after cost was a hurting market** (-0.08%, range -0.24 to +0.11, 245 evenings). The 5-session model was the same there (-0.08%, -0.30 to +0.17). That is unproven, and it is the one market-state lead worth a forward look.
- Inside a hurting market, the tree's top corner was **a stock whose last 3 sessions spanned over 3 usual moves and that closed more than 5.3 usual moves under its 20-session high**, meaning a sharp drop. It had 5.8 bursts and 14.6 early falls in 100, on 3,024 stock-evenings over 230 evenings. Its burst rate fell every year (9.9, 7.4, 6.7, 3.1). This is a snap-back after a flush: twice as many falls as bursts, and fading.
- In helping markets and in markets up over 2.76% the top corner was the same cheap, heavy-delivery stock as above (3.5 and 3.6 bursts in 100, about 9 early falls), fading from about 4.7 in 2023 to about 1.8 in 2026.

### Pairs the model combines (Friedman's H on its log-odds; 0 = no interaction, 1 = all interaction)

The strongest pairs were weak (H 0.09 to 0.21). The model mostly adds measures together, not crosses them. Actual test-year burst rates in thirds of each measure:

- **Price × distance under the 250-session high (H 0.21)**: the cheapest third that was also within 8.8% of its high burst 2.4 times in 100 (8.3 early falls; 66,310 stock-evenings). The dearest third near its high burst 1.5 times. Cheap stocks near their highs are the corner.
- **Today's delivery × sessions since results (H 0.10)**: delivery over its normal more than 48 sessions after the last results (the stretch before the next results) burst 2.6 times in 100 but fell early 12.0 times (76,690). Low delivery soon after results burst 1.0 time and fell 5.6 times (83,279). Both bursts and falls rise as the next results come nearer.
- **Usual move × today's delivery (H 0.09)**: calm stocks (usual move 3.03% or less) with delivery over normal burst 2.6 times in 100 against 0.9 for jumpy stocks with low delivery (88,151 and 89,516 stock-evenings).
- **Usual move × distance under the high (H 0.12)** and **price × sessions since results (H 0.11)**: rates move by under 1 in 100 across the cells.

### Results filings with exact times (test years, burst in 3)

| Catalyst | Stock-evenings | Bursts in 100 | Early falls in 100 | 10% day in 100 | Opened over 3% higher, in 100 | 3 sessions after cost, against the average | Share in the model's 20, in 100 |
|---|---|---|---|---|---|---|---|
| results public after today's close, before the next open | 6,741 | 4.7 | 23.5 | 2.7 | 16.8 | -0.91% | 27.9 |
| results public during today's session | 3,660 | 3.4 | 18.3 | 2.6 | 4.0 | -0.73% | 8.5 |
| results public in the 3 sessions before today | 31,736 | 1.4 | 9.8 | 1.4 | 1.6 | -0.64% | 2.6 |

A fresh results filing nearly triples the chance of a burst (4.7 against 1.7) and also nearly triples early falls (23.5 against 8.9). One in six of those stocks opens over 3% higher, and buying them all at the open lost 0.91% to the average after cost. The filing time tells you something big will happen, not which way. Separating good results from bad needs the numbers in the filings (the results-documents task in TASKS.md). A filing from earlier in the week tells nothing about the next 3 sessions.

### Named buyers, 2026 only (described, not given to the model)

- Promoter market purchase made public: 319 stock-evenings, 1.3 bursts in 100 against 1.6 for any stock on the same evenings, 4.4 early falls, +0.39% after cost against the average over 3 sessions. The model scored these stocks at its middle (47th in 100). Consistent with edge hunt J: a quiet, slow tell, not a burst tell.
- Institution a net bulk/block buyer that day: 98 stock-evenings, 2.0 bursts in 100 against 1.9, 10.2 early falls, -0.67% after cost. Too few to read.

## How much of the burst was in the gap

| List | Average next-open gap | Opened over 3% higher, in 100 | Bursts that opened over 3% higher, in 100 | Share of the evening-close-to-third-close move that was gap (bursts) |
|---|---|---|---|---|
| Model's 20 (burst in 3) | +0.28% | 4.3 | 7.8 (of 887 bursts) | 2.0% |
| Today's 20 gainers | +0.53% | 5.8 | 10.0 (of 512) | 4.6% |
| 20 strongest over 63 | +0.39% | 5.1 | 6.5 (of 260) | -1.1% |
| any stock | +0.22% | | | |

The fear that the burst happens before a person can buy did not hold for the model's picks. Nearly all of its bursts started from an ordinary open, and almost all of the move came after it. The exception is a fresh results filing (16.8 in 100 opened over 3% higher). The other models were the same: bursts that opened over 3% higher were 6.9 in 100 for the 2-session model, 7.2 for the 5-session and 8.9 for the 10% model, and the gap share of the move was 0.3% to 3.3%. Locked opens (a stock that could not be bought at all) were removed before scoring.

## What this means

- **There are short-burst tells, and a model can read them.** The clearest are today's delivery against normal, a cheap price, a calm stock that has just widened its range, the market's recent move, and a fresh results filing. Together they find bursts at 2.7 times the rate of any stock in every test year, and at 1.7 times the rate of today's gainers list.
- **They do not make money held for a fixed 2, 3 or 5 sessions after a 0.40% round trip**, in any year, for any of the four outcomes. The tells mark stocks that are about to move, and they move down early as well as up. For a small account that pays the cost on every short trade, this matches the over-trading leak in the owner's profile: a nightly list of burst candidates held for three days would have paid the broker more than it earned.
- **The most promising lead** is the 10%-day model. It found 10% days at 4.6 times the normal rate without adding early falls, but the gains were given back by the third close. Whether an exit on the day of the jump keeps them is a question for intraday data (on the local machine), not something closes can answer.
- **Second lead:** in a hurting market the burst model's picks came near even after cost. Unproven, and worth a forward paper look only beside the existing lanes.
- **Not earned:** any burst score, tag or verdict word on the screens. This goes to LAB as "the model finds bursts; not shown to pay after cost".

## A fault in my own question, stated plainly

The usual daily move is measured over the last 20 sessions, so it trails a stock that has just woken up. A stock whose range has just doubled reaches "3 usual moves up" and "1.5 usual moves down" more easily, so part of what the burst outcome rewards is fresh movement in either direction. That is why the model's early falls rose with its bursts. The registered money reading, the plain 3-session result after cost, does not use these units and is not affected. So no corrected run was needed to answer "does it pay", and none was run. The burst-to-fall ratio is the fairer read of the tells: 29 bursts per 100 early falls for the model, against 23 for today's gainers, 19 for any stock and 16 for the strongest-63 list.

## What was checked by a second route, and what was not

- The burst label was recomputed by a plain loop from the price arrays for 400 random stock-evenings: 0 differed.
- The any-stock burst rate weighted by stock-evening (1.73 in 100) and averaged by evening (1.74) agree.
- Not checked a second way: the interaction H figures (one implementation), the named-buyer counts (built with edge hunt J's parsing, not re-derived), and the bootstrap ranges (one method).

## Limits

- The test years were already used by edge hunts O and O2 for other outcomes.
- Neighbouring evenings' 3-day outcomes overlap, and the same stocks recur night after night (hence the block bootstrap). The model's 19,060 picks are 1,215 stocks.
- Closes only: no intraday path, so no stop inside the day and no exit on the day of the jump.
- 0.40% is a flat cost, and cheap stocks and gap-up opens cost more in practice, so the after-cost figures are, if anything, too kind.
- Today's group map is applied to past dates.
- The results feed has filing times, not numbers.
- Four outcomes were read, and every leads table was found by looking.
- The model learned from about 18 months before its first test year.
- The situations fade by year, which the market-state leads also show. 2026 was the weakest year for most of them.

# Edge hunt J: who is buying, why now, and the footprint (21 Nov 2026)

Registration: `design/EDGE_HUNT_J_PREREG_2026-11-21.md` (md5 baf0312f5f8a825aa8249cad18809940), committed before the run (fc8ac4b). Numbers: `design/data/edge_hunt_j.json`. Prices 2020-04-01 .. 2026-11-17 (1640 sessions). The first attempt stopped on a date format before any outcome was computed; the run reported here is the first to produce numbers.

**Nothing here is proven. One named signal earned a forward paper lane; one calibration passed; the rest is not shown here or too few to read.**

All returns are 20 sessions from the first open after the information was public, against the average liquid stock bought at the same open. "Net" takes off 0.40% for the round trip. Ranges are 90%, resampling evenings.

| Test | What | Events | Result | Range | Reading |
|---|---|---|---|---|---|
| R0 | every results filing, net (context) | 8,779 / 4,198 | -0.75% / -0.94% | -0.96 to -0.55 / -1.19 to -0.69 | **context** |
| R1 | results with the footprint the evening before, against without | 2,451 / 1,000 with | +0.85% / -0.08% | +0.40 to +1.28 / -0.75 to +0.66 | **not shown here** |
| R2 | results with the footprint the evening before, net | 2,451 / 1,000 | -0.14% / -1.00% | -0.53 to +0.28 / -1.59 to -0.40 | **not shown here** |
| N1 | an institution was a net bulk or block buyer, net | 82 | -1.83% | -3.70 to +0.17 | **not shown here** |
| N2 | a promoter market purchase was filed, net | 127 | +2.10% | +0.75 to +3.43 | **worth a forward lane** |
| N3 | institution buy with the footprint, against without | 29 with | +4.85% | +0.51 to +9.65 | **too few to read** |
| N4 | promoter purchase with the footprint, against without | 23 with | +2.37% | -1.13 to +6.08 | **too few to read** |
| C1 | footprint the evening before an institution's deal, against any stock | 97 | 37.1 against 24.2 in 100 (lift 1.53) | 1.16 to 1.91 | **the footprint is a tell** |
| C2 | footprint the evening before a promoter began buying, against any stock | 381 | 23.6 against 20.4 in 100 (lift 1.16) | 0.99 to 1.32 | **not shown here** |

For R0, R1 and R2 the two figures are the design period (entries to 31 Dec 2024) and the holdout (from 1 Jan 2025).

## What each line means

- **Buying every results filing at the next open lost to the average stock** in both periods (-0.75% and -0.94% net). A results filing by itself is not a reason to buy.
- **The footprint before results looked real to 2024 and vanished after.** With the footprint a results stock did +0.85% better than one without in the design period (+0.40 to +1.28); in the holdout -0.08% (-0.75 to +0.66). This is the pattern the holdout exists to catch.
- **A named institution buying in bulk did not help** (-1.83% net over 82 events; in the second half of 2026 -4.19%, range -6.80 to -1.71). By the time a deal is in the evening file the price has often moved.
- **A promoter buying in the market is the one that held**: +2.10% net over 127 events (+0.75 to +3.43), above zero in both halves (+2.54% on 88, +1.09% on 39); 42.5 in 100 closed 10% up at some point against 22.8 that closed 10% down. Ten months of one year, 127 events: a forward lane, not a rule.
- **The footprint does pick up institutions before the deal is public** (it showed 37.1 times in 100 the evening before, against 24.2 for any stock; the lift of 1.53 only just clears the 1.5 set beforehand). It does not pick up promoters (1.16).
- **Institution deal plus footprint**: +4.85% better than a deal without it (+0.51 to +9.65), on 29 events where 30 were required: too few to read by one event. Recorded as the thing to watch when the feed is fresh, not as a result.

## What goes into the tool

- Earned by the rules set beforehand: **a frozen forward paper lane for promoter market purchases** (enter at the first open after the filing, hold 20 sessions, measure against the average liquid stock, a stock counts again after 20 sessions, read at 60 finished trades). It can only run once the insider-filing feed is fresh; that feed ends 7 Nov and is refreshed by the local nightly.
- Earned as a description: the patterns card may say that the accumulation footprint showed more often than usual the evening before a named institutional deal, with its numbers, and must say in the same breath that following those deals did not beat the average stock.
- Not earned: any tag, score or verdict word from a results filing, an institutional deal, or the footprint before results. They go to LAB as not shown here.

## After the run (not registered, so labelled)

The promoter-purchase result was recomputed with separate code on the nightly price store (the entry session found directly from the filing time): 127 events, +2.10% net, halves +2.54% and +1.09%: the same figures. Looking inside it: the middle event beat the average stock by only 0.47% before cost, 53 in 100 events were above zero, and without its five best events the net figure is +0.97%. So it is a few large winners over a slightly better than even base, the same shape as every other positive result in this project. That is a reason for the forward lane to read at 60 finished trades and not sooner.

## Limits

Named data is 1 Jan to 8 Nov 2026 only, and its first half holds the March to April rebound. Deals carry no publication time. Promoter filings arrive after the trade. The results feed has no numbers (sales, profit), only the fact and time of filing: a test of strong numbers still needs the results documents. Seven pass tests were run; one pass can happen by chance, though this one is not at the edge of its range. Events dropped and why: `_meta.dropped` in the numbers file (most results rows are stocks outside the liquid universe).

# Edge hunt K: how stretched a leader is when it is bought, and what the overnight gap costs (21 Nov 2026)

Registration: `design/EDGE_HUNT_K_PREREG_2026-11-21.md` (md5 09ec24a126de967f6495635b5d20414c), committed before the run (2b58d06). Numbers: `design/data/edge_hunt_k.json`. Prices 2020-04-01 .. 2026-11-17 (1640 sessions); 2,575 leader signals, 2,504 with 20 sessions after them. Design = entries to 31 Dec 2024, holdout = from 1 Jan 2025. Not recomputed by a second route; no positive finding rests on it.

**Neither idea from the supplied documents is shown here. The overnight gap is real but about a tenth of a usual daily move, not half.**

## K1. The overnight gap (a measurement)

| | to 2024 | from 2025 |
|---|---|---|
| Leader signals | 1,599 | 976 |
| Next open against the signal close | +0.70% (+0.62 to +0.79) | +0.34% (+0.22 to +0.46) |
| The same, over the average stock's gap that evening | +0.43% | +0.21% |
| In usual daily moves | 0.13 | 0.06 |
| Opened higher, in 100 | 70.5 | 59.7 |
| 20 sessions against the average stock, from the signal close | +0.74% | -0.24% |
| The same from the next open | +0.35% (-0.30 to +1.04) | -0.42% (-1.11 to +0.30) |

A leader does open higher the next morning more often than not, and that costs 0.39 and 0.18 points of the 20-session result in the two periods. In the stock's own usual daily moves it is 0.13 and 0.06: far from the half a move the documents quote (that figure came from three dates of buy-above orders in this project's own track-record audit, a different thing). An evening decision cannot buy at the close it has just seen, so this is a cost to know, not one to avoid. Either way the leader signal by itself does not beat the average stock from the next open (the ranges include zero in both periods), as found before.

## K2. Near its average against stretched (the reading shown on the plan step)

| | to 2024 | from 2025 |
|---|---|---|
| Near its average (under 1.5) | 322 signals, +1.35% | 231 signals, -1.14% |
| Stretched (3.0 or more) | 766 signals, +0.38% | 365 signals, +1.15% |
| Near minus stretched | +0.98% (-0.75 to +2.69) | -2.30% (-4.20 to -0.40) |

**Reading: not shown here.** To 2024 the less stretched leaders did a little better, inside the noise. From 2025 the stretched ones did better, and clearly. The sign flipped, so there is no rule here in either direction.

## K3. The documents' rule: more than 20% above the 10-session exponential average

| | to 2024 | from 2025 |
|---|---|---|
| Not extended | 1,427 signals, +0.62% | 874 signals, -0.49% |
| Extended | 156 signals, -2.08% | 47 signals, +0.79% |
| Not extended minus extended | +2.69% (+0.20 to +5.14) | -1.28% (-6.28 to +3.25) |

**Reading: too few to read.** The rule fires on 156 leader signals in four and a half years and 47 in the two after, where 200 were required in each. To 2024 the extended ones did do worse; from 2025 the sign is the other way on 47 cases.

## What this changes in the tool

- The plan step's line "price: N usual daily moves above its 20-day average" stays a description. It is not a warning with evidence behind it: by this test it does not sort leaders into better and worse buys. When the LAB card for these studies is built it says so.
- No maximum-stretch rule is added. The item PLAN_ROOM_AND_MAX_FILL (room to the nearest earlier high) is a different measure and is still to be tested.
- The overnight gap is recorded as a cost of about a tenth of a usual daily move on leader signals.

## Limits

A stretched stock is also a stronger stock; the comparison does not separate the two. Signals of nearby evenings overlap. One window, 2021 to 2026. This is about the signal evening's next open; it says nothing about a person who buys several days after the signal.

# Edge hunt M: exit rules on daily bars, each against the plain exit on the same trades (21 Nov 2026)

Registration: `design/EDGE_HUNT_M_PREREG_2026-11-21.md` (md5 a42e8e0b2ebcba280533242df85e2955), committed before the run (c069dc5). Numbers: `design/data/edge_hunt_m.json`. Prices 2020-04-01 .. 2026-11-17 (1640 sessions). 2,431 leader-signal trades bought at the next open (1,587 to 31 Dec 2024, 844 from 1 Jan 2025). Exit price if wrong: 2.0 usual daily moves under the entry; results in R (one R = that distance), after 0.40% cost. The trade simulator was checked on seven hand-made price paths before the run; the results were not recomputed on market data by a second route.

**No extra reason to leave improved these trades. Leaving on two closes under the 20-session average did worse than simply holding, in both periods.**

| Rule | The extra reason to leave | Against | Difference to 2024 | Difference from 2025 | Reading |
|---|---|---|---|---|---|
| M1 | leave if a close is under the entry day's low in the first 4 sessions | P20 | -0.064R (-0.098 to -0.033) | +0.037R (-0.005 to +0.074) | **not shown here** |
| M2 | leave after 3 lower lows in a row, under the entry price and the 20-session average | P20 | -0.011R (-0.024 to +0.002) | -0.002R (-0.020 to +0.014) | **not shown here** |
| M3 | leave at the 8th session if under the entry price and the 20-session average | P20 | -0.001R (-0.009 to +0.006) | +0.003R (-0.011 to +0.017) | **not shown here** |
| M4 | leave after the widest down day on the heaviest volume since entry | P20 | -0.001R (-0.016 to +0.013) | -0.009R (-0.035 to +0.015) | **not shown here** |
| M5 | leave after 2 closes in a row under the 20-session average (60-session horizon) | P60 | -0.147R (-0.217 to -0.079) | -0.106R (-0.187 to -0.022) | **the opposite is shown on history** |
| M6 | the same, plus sell a fifth at +3R and move the exit price to the entry price | M5 | -0.005R (-0.018 to +0.005) | -0.000R (-0.011 to +0.009) | **not shown here** |

## What the plain exits did (a measurement)

| Held to session | Mean result to 2024 | Left at the exit price, in 100 | Mean result from 2025 | Left at the exit price, in 100 |
|---|---|---|---|---|
| 5 | -0.029R | 15.1 | -0.086R | 16.9 |
| 10 | +0.026R | 26.9 | -0.096R | 32.9 |
| 20 | +0.091R | 40.4 | -0.081R | 46.7 |
| 40 | +0.170R | 53.8 | -0.032R | 59.0 |
| 60 | +0.259R | 60.2 | -0.006R | 66.1 |

- To 2024 the longer the hold, the better the average: -0.029R at 5 sessions, +0.091R at 20, +0.259R at 60. From 2025 every holding time is at or under zero (-0.081R at 20, -0.006R at 60). The leader signal with a wide exit made a little to 2024 and nothing after, as found before.
- The middle trade loses at every holding time (-0.244R and -0.623R at 20 sessions; about one full R at 60). The average is carried by a few: to 2024 the best 5 in 100 trades made 216% of the 20-session total (more than all of it; the rest lost).
- The leader signals' usual daily move: mean 5.55%, middle 5.36%. So the exit price sat about 11% under the entry.

## Rule by rule

- **M1, cut early failures**: it does what it says (trades reaching the exit price fall from 40.4 to 16.7 in 100) but it also throws out trades that recover: -0.064R worse to 2024, +0.037R better from 2025 with a range that includes zero. The sign flipped.
- **M2 lower lows, M3 dead after 8 sessions, M4 climax day**: each within about a hundredth of an R of the plain exit in both periods. They change which day a loser leaves, not the result.
- **M5, two closes under the 20-session average**: -0.147R and -0.106R against holding to 60 sessions, both ranges clear below zero, and both neighbours (1 close, 3 closes) the same sign. It holds for 17.1 sessions on average where the plain rule holds 34.3: it mostly acts as a shorter hold, and against a plain hold of similar length (20 sessions) it is about level to 2024 (+0.111R against +0.091R) and worse from 2025 (-0.111R against -0.081R).
- **M6, sell a fifth at +3R and move the exit to the entry price**: no difference from M5 (-0.005R, -0.000R).

## What this changes in the tool

- No danger note is added to held stocks: none of the six reasons to leave earned one.
- The plan step's exit rules stay as they are. The earlier finding stands and is sharper: on these trades the exit distance and the patience to hold mattered; clever reasons to leave early did not.
- Result goes on the LAB card with edge hunts J, K and L.

## Limits

These are the tool's leader signals bought at the next open with one exit distance (2.0 usual moves), not the owner's trades. One window, 2021 to 2026, shared with edge hunts J, K and L. Daily bars only: when a day touched the exit price the loss was taken first. A rule that does nothing here could still matter on a different set of entries.

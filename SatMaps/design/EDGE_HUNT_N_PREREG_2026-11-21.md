# Edge hunt N: ratio charts (a stock's price divided by the market's, and its group's divided by the market's). Registration (21 Nov 2026)

Written before any run. Owner, 21 Nov: "Do ratio charts have any edge". Already measured here: strength ranked over a year and held monthly (the slow rule) worked on the 2011-2026 replay; strength ranked over 63 sessions and bought the next morning did not beat the average stock; a strong group added 1.07 times. Not measured: the ratio line's own new highs, read the way a chart reader reads them.

## Data and definitions fixed now

- Prices through `panel_ca` (joined NSE store), sessions from 1 Apr 2020. Universe for signals: `patterns_core.universe`. Nothing is downloaded.
- **Market line**: each day, the plain average of the day's return over every stock that traded that day and the day before, is not a fund, is priced Rs 20 or more and has a 20-session middle turnover of Rs 5 crore or more; chained from the first day.
- **Ratio** = the stock's adjusted close divided by the market line.
- **Group line**: the same average over the stocks of one industry group (the panel's group map as it stands today; 5 or more members that day), and its ratio to the market line.
- **Ratio at a new high**: the ratio on evening t is the highest of its last 250 sessions (240 or more of them with a price). **Price at a new high**: the same for the adjusted close.
- A stock counts again for the same sign only after 20 sessions without it.
- Entry, outcome, excess, ranges and periods exactly as edge hunts J to M: first open after the evening; `patterns_core.forward` 20 sessions (5 and 10 for context); excess over the universe's mean that evening; bootstrap over evenings, 2,000 draws, 90%; design = entries to 31 Dec 2024, holdout = from 1 Jan 2025. Net = excess minus 0.40%.

## Tests (the whole family)

| Code | Events | Measure | What would count |
|---|---|---|---|
| N1 | the ratio at a new high | net excess | above zero, range clear, both periods |
| N2 | the ratio at a new high while the price is 3% or more under its own 250-session high ("the line leads the price") | net excess | the same |
| N3 | N2 against: the price at a new high while the ratio is not | difference in excess (N2 minus the other) | above zero, range clear, both periods |
| N4 | N1 events whose group's ratio is at a 63-session high that evening, against N1 events whose group's is not | difference in excess | the same |

## Readings fixed now

- 200 or more events on each side in each period, else "too few to read". Passing = "shown on history"; the opposite sign clear in both periods = "the opposite is shown on history"; otherwise "not shown here".
- Nothing is called proven. "Shown on history" earns the sign a graded line on the patterns card and a ratio line under the plan step's candle chart, with its numbers and period, and a forward count. No verdict word and no frozen rule changes.
- Four tests: one narrow pass (a range edge within 0.25 points of zero) is reported as narrow and unconfirmed.

## Limits, stated before the run

The group map is today's, not the map as it stood on each past date. The market line is this study's own equal-weight line, not an index a fund tracks. The same 2021-2026 window as edge hunts J to M. A ratio at a new high is close kin to the leader signal already tested; this asks whether the chart reading adds anything to it. Signals of nearby evenings overlap.

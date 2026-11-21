# Edge hunt L: absorption days and distribution days (the close against the day's average traded price). Registration (21 Nov 2026)

Written before any run. Source: the owner-supplied document saved as `design/reviews/INDIAN_INSTITUTIONAL_FLOW_DETECTION_TOOL_2026-11-21.md`, section 3 ("Constructive Absorption" and "Distribution/Churning"). The seven graded daily patterns never used the daily file's average traded price; this does. The document's free-float normalisation is left out (no share counts on file): delivery is read against the stock's own recent delivery, which is the same thing while the share count is unchanged.

## Data and definitions fixed now

- Prices and the daily file's columns through `panel_ca` (joined NSE store), sessions from 1 Apr 2020. Universe each evening: `patterns_core.universe`. Nothing is downloaded.
- **Heavy delivery** on day t: shares delivered at least 1.5 times the middle value of the stock's previous 60 sessions (40 or more of them with a figure).
- **Where it closed in the day's range** = (close - low) / (high - low); a day with no range is not used.
- **Absorption day**: heavy delivery, close above the day's average traded price, and a close in the top 30% of the day's range (0.70 or more).
- **Distribution day**: heavy delivery, close below the day's average traded price, and a close in the bottom 35% of the range (0.35 or less).
- **Cluster**: three or more such days in the last 10 sessions.
- A stock counts again for the same sign only after 20 sessions without it.
- Entry, outcome, excess, ranges and periods exactly as edge hunts J and K: first open after the evening; `patterns_core.forward` 20 sessions (5 and 10 for context); excess over the universe's mean that evening; bootstrap over evenings, 2,000 draws, 90%; design = entries to 31 Dec 2024, holdout = from 1 Jan 2025. Net = excess minus 0.40%.

## Tests (the whole family)

| Code | Events | Measure | What would count |
|---|---|---|---|
| L1 | a new absorption day | net excess | above zero, range clear, both periods |
| L2 | a new absorption cluster | net excess | the same |
| L3 | a new distribution day | excess (no cost: a warning to a holder) | below zero, range clear, both periods |
| L4 | a new distribution cluster | excess | the same |
| L5 | named institutional net buy days of 2026 (as in edge hunt J) | how often the stock had an absorption day in the 10 sessions to the evening before, against any universe stock that evening | lift 1.5 or more with its range above 1.0, 60 or more events |

## Readings fixed now

- L1 to L4 need 200 or more events in each period, else "too few to read". Passing = "shown on history"; the opposite sign clear in both periods = "the opposite is shown on history"; otherwise "not shown here".
- Nothing here is called proven. "Shown on history" earns a graded line on the patterns card (L1, L2) or a danger note for a held stock (L3, L4), each with its numbers and period, and a forward count. No verdict word and no frozen rule changes.
- Five tests: one narrow pass (range edge within 0.25 points of zero) is reported as narrow and treated as unconfirmed.

## Limits, stated before the run

The same 2021-2026 window as edge hunts J and K (used there for other questions). Heavy delivery on a day can be one negotiated transfer. The average traded price is the whole day's; the close is the last half hour's, so "close above the average" partly restates "closed strong". Signals of nearby evenings overlap.

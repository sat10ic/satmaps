# Edge hunt K: how stretched a leader is when it is bought, and what the overnight gap costs. Registration (21 Nov 2026)

Written before any run. Source of the question: two owner-supplied documents (text saved in `design/reviews/`, items in `design/reviews/TWO_DOCUMENTS_ITEM_LEDGER_2026-11-21.md`): "reject any entry extended >20% above its 10-day EMA", and the claim that buying at the next open gives away about half a usual daily move. Both bear on the owner's late entries. Neither has been measured here.

## Data and definitions fixed now

- Prices: the joined NSE daily store through `panel_ca`, sessions from 1 Apr 2020 to the store's end. Universe each evening: `patterns_core.universe` (liquid, funds removed, a year of prices). Nothing is downloaded.
- **Leader signal**: on evening t the stock's 63-session rise ranks in the top 5 in 100 of the universe, and it had no such signal in its previous 20 sessions.
- **Usual daily move**: the mean of the stock's daily high-to-low range, in percent, over the 20 sessions to t.
- **Stretch**: (close on t minus the 20-session average close) as a percent of that average, divided by the usual daily move. This is the reading the plan step already shows. Fixed cuts: **near its average** = under 1.5; **stretched** = 3.0 or more; between the two is not used.
- **The documents' own rule**: extended = close on t more than 20% above the 10-session exponential average.
- **Overnight gap**: open of t+1 against the close of t, in percent.
- **Outcome**: `patterns_core.forward`: return from the open of t+1 to the close 20 sessions on; an entry bar with no range is skipped. Excess = that minus the universe's mean the same evening. Ranges: bootstrap over evenings, 2,000 draws, 90%.
- Periods: design = entries to 31 Dec 2024; holdout = from 1 Jan 2025.

## Tests (the whole family)

| Code | Measure | Kind |
|---|---|---|
| K1 | the leader signal's overnight gap, in percent and in usual daily moves, against the universe's mean gap that evening; and the same 20 sessions measured from the signal close against from the next open | a measurement, no pass rule |
| K2 | 20-session excess of near-its-average signals minus stretched signals | pass test |
| K3 | 20-session excess of not-extended minus extended signals (the documents' rule) | pass test |

## Readings fixed now

- **K2, K3 "shown on history"**: 200 or more signals on each side in each period; the difference above zero with its 90% range clear of zero in the design period and in the holdout. Under the counts: "too few to read". Otherwise "not shown here". A difference clearly below zero in both periods is reported as "the opposite is shown on history".
- Nothing here is called proven; "shown on history" earns a sentence beside the stretch reading on the plan step, with its numbers and period. No verdict word and no frozen rule changes.
- K1 is reported as measured, with the caveat that an evening decision cannot buy at the close it has just seen.

## Limits, stated before the run

Leader signals of nearby evenings overlap. The 2020-2026 window has been used before for other questions (daily patterns, edge hunt J), not for these. A stretched stock is also a stronger stock: the comparison does not separate the two.

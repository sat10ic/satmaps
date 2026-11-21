# Edge hunt M: exit rules on daily bars, each tested as "the plain exit plus one more reason to leave". Registration (21 Nov 2026)

Written before any run. Sources of the rules: the owner-supplied document `design/reviews/ASYMMETRIC_INDIAN_EQUITY_BREAKOUT_FRAMEWORKS_2026-11-21.md` (its exit and danger sections) and the same author's notes pasted by the owner on 21 Nov (early-failure cuts, time stop, climax exit, financing trim, neighbour stability, a control of matching holding time). The question is the owner's late exits: does any of these reasons to leave improve the result of the same trades?

## Trades (the same for every rule)

- Prices through `panel_ca` (joined NSE store), sessions from 1 Apr 2020. Universe: `patterns_core.universe`. Nothing is downloaded.
- **Entry**: a leader signal exactly as in edge hunt K (63-session rise in the top 5 in 100 of the universe, none in the stock's previous 20 sessions), bought at the next session's open; an entry bar with no range is skipped.
- **Usual daily move**: the mean daily high-to-low range, in percent, over the 20 sessions to the signal.
- **Exit price if wrong (the same in every rule)**: 2.0 usual daily moves under the entry price. **1R** = that distance. Results are in R per trade, so every trade risks the same rupees whatever its exit distance.
- **Order of events inside a day** (a daily bar cannot tell): if a day opens at or under the exit price the trade leaves at that open; else if its low touches the exit price it leaves at the exit price, and that is taken to have happened **before** any gain that day. An extra reason to leave is judged on the close and acted on at the next open.
- **Cost**: 0.40% of the entry value for the round trip, charged in R.

## Rules

| Code | Rule | Compared with |
|---|---|---|
| P20 | plain: exit price if wrong, else the close of the 20th session | (the control) |
| P60 | plain: exit price if wrong, else the close of the 60th session | (the control for the long rules) |
| M1 | P20 plus: leave if, in the first 4 sessions after the entry day, a close is under the entry day's low | P20 |
| M2 | P20 plus: leave after 3 lower lows in a row with the close under the entry price and under the 20-session average | P20 |
| M3 | P20 plus: leave at the 8th session if the close is under the entry price and under the 20-session average | P20 |
| M4 | P20 plus: leave after the widest down day since entry on the heaviest volume since entry (from the 3rd session on) | P20 |
| M5 | P60 plus: leave after 2 closes in a row under the 20-session average | P60 |
| M6 | M5 plus: sell a fifth at +3R and move the exit price for the rest to the entry price | M5 |

Neighbours, fixed now: M1 first 3 and 5 sessions; M2 2 and 4 lower lows; M3 6th and 10th session; M5 1 and 3 closes; M6 trim at +2.5R and +3.5R. M4 has no number to move.

## Readings fixed now

- Measure: the paired difference in net R per trade between a rule and its control on the same trades; 90% range by bootstrap over entry evenings (2,000 draws). Periods: design = entries to 31 Dec 2024; holdout = from 1 Jan 2025.
- **"Shown on history"**: 300 or more trades in each period; the difference above zero with its range clear of zero in both periods; both neighbours with the same sign in both periods; and the rule's mean R above the plain exit whose fixed holding time is nearest to the rule's own average holding time, in both periods (so that it is not just "hold for less time").
- The same with the sign reversed in both periods: "the opposite is shown on history". Anything else: "not shown here".
- Nothing is called proven. "Shown on history" earns the rule a place as a danger note on a held stock, with its numbers, and a forward count on the paper ledgers' open trades. No frozen ledger rule changes.
- Six pass tests: one narrow pass (a range edge within 0.02R of zero) is reported as narrow and unconfirmed.

## Also reported (measurements, no pass rule)

The leader signals' usual daily move (mean and middle value); for each rule the share of trades that hit the exit price, the average holding time, the mean and middle R, and the share of the total R that comes from the best 5 in 100 trades.

## Limits, stated before the run

The 2021-2026 window was used by edge hunts J, K and L for other questions. These are the tool's leader signals bought at the next open, not the owner's own trades or his own entry days. Trades of nearby evenings overlap. No intraday data: the order-of-events rule above is the adverse one.

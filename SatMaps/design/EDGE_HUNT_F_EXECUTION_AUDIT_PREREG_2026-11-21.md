# Edge hunt F, execution audit: registration (21 Nov 2026)

Written before any run. Source of the question: the outside review saved at `design/reviews/SWING_EDGE_REVIEW_GPT_SOL_2026-11-20.md`, section 1 ("correct an execution asymmetry").

## The fault being checked (read from the code, not from results)

`tools/research/edge_hunt_f.py`, `run_portfolio`: at a monthly change the price used for a holding is the day's open, or, when the stock has no opening price that day, its last close (`px_o = np.where(np.isfinite(AO[u]), AO[u], last)`). A holding that must be sold is then sold at that last close. A stock that did not trade cannot be sold; a last close is a mark, not a fill. `run_all_liquid` (holding every liquid stock) keeps such a holding frozen. So the rule and the benchmark were not run on the same terms. The random portfolios use `run_portfolio`, so rule against random was like for like.

## What will be run, once

Everything on the same stitched 2010-2026 store, the same inputs (`build_inputs`), the same primary rule (MOM12_1: top 15, buffer 30, monthly, no stop, locked-day rule on, cost 0.20% a side).

1. **Count**, on the existing run: how many sales were made on a day with no opening price, their share of all sales and of the rupees sold, and for each the first later opening price against the last close used.
2. **Parity run**: one change only: a holding with no opening price on the change day is not sold; it is carried at its last close and sold at the first later monthly change on which it has an opening price and the rule still wants it gone. Nothing else changes. Purchases already need an opening price.
3. **Controls on the same terms**: 100 random portfolios (seeds 1 to 100) under the parity rule, replacing as many holdings each month as the parity run did. The holding-everything benchmark is unchanged (it already freezes).
4. **Copy check**: the audit's own copy of the run function, with the change switched off, must reproduce the frozen function's end value to the rupee; if not, nothing is reported.

## Readings fixed now

- **Stands**: the parity run's yearly return is within 1.0 point of the published +28.9%, it is 5 points or more a year above holding every liquid stock, and it ends above 95 or more of the 100 random portfolios.
- **Changed**: the yearly return moves by more than 1.0 point but the other two conditions hold. The published figure is then replaced by the parity figure everywhere it is quoted.
- **Does not stand**: either of the other two conditions fails.

Also reported whatever the reading: worst fall, end value, years ahead of 15, number of carried (unsold) holdings.

## What this does not settle

Delistings and suspensions are still valued at the last close on both sides; taxes and market impact are not modelled; one history. The paper account MOMENTUM_15 uses the same run function: if the count in step 1 is above zero, its rule is re-registered with the parity change before its first monthly change (the first month-end after 17 Nov 2026).

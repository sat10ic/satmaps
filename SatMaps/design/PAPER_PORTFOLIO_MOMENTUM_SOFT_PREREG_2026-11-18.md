# Two softer versions of MOMENTUM_15, tracked forward (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-paper-portfolio-momentum-soft-20261118-133

Written before any forward row exists (MOMENTUM_15 has not started; its first monthly change is the first month-end after the 17 Nov 2026 close). PAPER ONLY. Code `web/tools/paper_portfolio_momentum_soft.py` (md5 guard on this file; fingerprint over its constants and rule functions). Output `web/public/data/paper_portfolio_momentum_soft.json` and a `design/data/` copy.

## Why

Edge hunt H (`design/EDGE_HUNT_H_2026-11-18.md`) registered that a softener passing its four tests becomes a paper account. The fall brake passed, narrowly: 1 of 10 nearby settings pass and a second calculation puts its worst fall at -40.3%. The honest reading is that it is not shown to beat simply keeping part of the account in cash. So it is tracked with that plain version beside it as its control.

## The two accounts

Both are computed from MOMENTUM_15's own daily results (the account column of `paper_portfolio_momentum.json`, final as first written), as two pots: in the rule, and in cash earning nothing. A change of the share costs 0.20% of the value moved; the first buys' cost is already inside MOMENTUM_15's first-day result. Each starts with Rs 1,50,000 on MOMENTUM_15's first session. A month-end is the last session of a calendar month in MOMENTUM_15's line; a change applies from the next session.

1. **MOMENTUM_15_BRAKE**: all of the account in the rule; at a month-end, half goes to cash once MOMENTUM_15 is more than 20% under its highest value since its start; back to all of it at the first month-end when MOMENTUM_15 is within 10% of that high.
2. **MOMENTUM_15_CASH70**: 70% in the rule and 30% in cash, reset to 70/30 at each month-end.

Limit, stated now: whole shares are not modelled; a Rs 1,50,000 account at half size cannot buy every share MOMENTUM_15 holds.

## Reading rule

Read once, at the first run after either (a) MOMENTUM_15 has fallen 20% or more from a high and then regained half of that fall, or (b) 36 monthly changes:

- "the brake did its job" if MOMENTUM_15_BRAKE's worst fall is at least 5.0 points shallower than MOMENTUM_15's and its return is at least MOMENTUM_15_CASH70's;
- otherwise "no better than a steady 70/30".

Until then the status is "recording". Nothing here is called proven or a recommendation.

## Finality

Equity points before the latest session are kept as first written; the accounts are replayed from the start each run and differences are counted in `_meta.replay_conflicts`.

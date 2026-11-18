# Edge hunt H: can the momentum rule's 55% fall be softened? (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-h-20261118-132

Written before any run. Main session alone; no independent auditor. Code `tools/research/edge_hunt_h.py` (md5 guard on this file). Output `design/data/edge_hunt_h.json`, `design/EDGE_HUNT_H_2026-11-18.md`.

## Why

Edge hunt F's rule (strongest 15 liquid stocks, monthly, no stop-loss, lock rule) made +28.9% a year on 2011-2026 prices against +10.9% for every liquid stock, and fell 54.9% from its high (August 2018 to March 2020). A rule that cannot be sat through is not usable. Known before this registration and not to be re-discovered here: the all-or-nothing market filter of edge hunt F (out when few stocks are above their 200-session average) made the fall deeper (-62.1%) and the return lower (+16.4%); in edge hunt F2 the 9-month ranking fell 43.4% and the Rs 20 crore+ pool 46.9%.

## What is fixed

- Data, engine, costs, start: edge hunt F's (`edge_hunt_f.stitch`, `build_inputs`, `run_portfolio` with the lock rule, `run_all_liquid`), 0.20% a side, Rs 1,50,000, February 2011 to 17 November 2026. The primary rule is not changed by this study.
- Cash earns nothing in the main reading. A second table repeats every row with cash at 6% a year (an assumption: a liquid fund), for information only.
- A softener that changes how much of the account is in the rule is applied to the account's daily results as two pots (in the rule, in cash), reset to the target at each month-end, 0.20% of the value moved. Whole shares are not modelled for these rows (a Rs 1,50,000 account at half size cannot buy every share); stated as a limit.

## The control: simply keep part in cash

`CASH w`: a fixed share w of the account in the rule, the rest in cash, reset monthly; w = 0.30, 0.35, ... 1.00. This gives the line every softener is read against: the yearly return that plain dilution gives for each worst fall.

## The softeners (one setting each; no search)

1. **CALM-SIZE**: at each month-end, the share in the rule = min(1, usual swing / current swing), where current swing is the standard deviation of the rule's own daily results over the last 126 sessions and usual swing is the median of that reading at all earlier month-ends (at least 12 readings; 100% before that).
2. **OWN-TREND**: a stock is bought or kept at a month-end only if its close is above its own 200-session average; a place with no such stock stays in cash. Run through the engine (real trades, whole shares).
3. **MARKET-DOWN HALF**: at a month-end, half in the rule if the every-liquid-stock line is below its level 252 sessions earlier; otherwise all of it.
4. **FALL-BRAKE**: at a month-end, half in the rule once the unsoftened rule is more than 20% under its high; back to all of it when it is within 10% of its high.
5. **NINE-MONTH**: the ranking window 189 sessions instead of 252 (engine). Flagged: chosen after edge hunt F2 showed its smaller fall, so it is the row most likely to flatter.
6. **BIGGER-STOCKS**: only stocks trading Rs 20 crore+ a day (engine). Flagged the same way.
7. **CALM-SIZE + OWN-TREND** together (exploratory; read only if both parts are useful alone).

Not tested, with the reason: a cap per industry (no dated industry map for 2011-2026 in this store); weights by each stock's swing (the engine buys equal parts and is frozen under the paper account).

## Measures, every row

Yearly return; worst fall from a high, with its dates; longest stretch under an earlier high (sessions); worst calendar year; yearly return ahead of every liquid stock; the worst fall inside 2011-2018 and inside 2019-2026 of the same run; the fall of the row over each of the primary rule's own falls of 20% or more (same dates); average share of the account in the rule; trades a year where the engine ran.

## Reading rule (pre-set)

A softener is **useful** only if all four hold, cash at 0%:
1. its worst fall is no deeper than -40.0%;
2. its yearly return is at least 2.0 points above the `CASH w` control at the same worst fall (straight-line between the two nearest w);
3. it is still 5.0 or more points a year ahead of every liquid stock;
4. inside each half (2011-2018, 2019-2026) its worst fall is shallower than the primary rule's.

Otherwise: **no better than keeping part in cash** (within 2.0 points of the control either way, or failing 1, 3 or 4), or **worse than keeping part in cash** (2.0 or more points under the control).

## Plain limits, stated now

- The deep falls are few (the 2018-2020 one dominates), so "useful" here rests on one or two episodes, far less than the 15 years behind the return. A softener that passes is a candidate, not a finding.
- Rows 5 and 6 were seen before this registration.
- One history. Nothing here is called proven.

## What follows

If one or more softeners are useful, the one with the highest yearly return among them is registered as a further paper account beside MOMENTUM_15 (its own registration). If none is, MOMENTUM_15 stays as it is and the screens say plainly that the fall is the price of this rule, with the `CASH w` line as the honest way to make it smaller.

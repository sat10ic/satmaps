# Study method addendum: first entries and newly-liquid stocks (16 Nov 2026)

Attribution-ID: attr-satmaps-cloud-newly-liquid-corrections-20261116-097

Binding on every study from today, beside `design/RS_GROUP_STRENGTH_PREREG_2026-11-16.md` and the earlier registrations.

## Why

A "first entry" (the first evening a stock is in a pool after 20 evenings out of it) very often falls on the evening a stock joins the liquid list, because it was out of every pool before. Such stocks have usually already run and then lose. The group-strength audit (`design/data/rs_group_audit_extra.json`) measured it: first-time turnover crossers rose a median 21.3% in the 20 sessions before joining and moved -0.7% after; 49% had an explosion in those 20 sessions, against 9.5% of all liquid stock-evenings. Part of the insider lead, and the registered group-strength candidates, rested on them.

## Rules

1. **Report the newly-liquid share.** Every first-entry study reports how many of its entries had a liquid age under 20 (evenings in the liquid list before the signal evening), from `web/tools/liquid_age.py` (`liquid_list`, `liquid_age`, `seasoned`), and its headline numbers with those entries removed.
2. **Seasoned against seasoned.** Every lift or excess against a control is also given with newly-liquid rows removed from BOTH the pool and the control.
3. **Same-strength controls must also match volatility.** A control matched on strength alone is not enough: newly-liquid stocks are more volatile than stocks of the same strength. Report the same-volatility control beside it, or match on both.
4. **Forward paper.** A lane counts as supported only if its registered read and its seasoned-cohort read both pass (`design/PAPER_READ_COHORTS_PREREG_2026-11-16.md`, `web/tools/paper_read_cohorts.py`).
5. **Write these into the registration** before the run, as part of the rule, not as a check added after the results.

**Not yet checked:** study 1 (asymmetry map) and study 2 (explosion signs) have NOT been checked for this effect; that check is queued in `TASKS.md`.

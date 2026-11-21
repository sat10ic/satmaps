# Edge hunt J: who is buying, why now, and the footprint. Registration (21 Nov 2026)

Written before any run. Owner, 21 Nov: "Test and see how to integrate into the tool, if actually edge/alpha is proven."

## Question

Does a named buyer, a results filing, or the daily-file accumulation footprint, alone or together, beat the average liquid stock from the first price a person could get? And is the footprint a tell for a named buyer?

## Data (all already on file; nothing is downloaded)

- Prices: the joined NSE daily store 2010-2026 through `panel_ca` (bonus and split days adjusted), sessions from 1 Apr 2020.
- Results filings: `design/data/feeds/ep_earnings_merged.jsonl`, rows with source `nse_announcements` and a filing time (`nse_filed_at`), 2021 to 8 Nov 2026.
- Bulk and block deals: `design/data/feeds/deals.jsonl`, 1 Jan to 8 Nov 2026. Institution = client class FPI, MF or INSURANCE; rows marked as same-day round trips are dropped.
- Insider filings: `design/data/feeds/insider.jsonl`, 1 Jan to 7 Nov 2026. Promoter purchase = `is_promoter`, acquisition, mode "Market Purchase".
- Footprint: `web/tools/patterns_core.py` as frozen (md5 pinned by the daily-patterns study). **Accumulation footprint = any of A1 (quiet accumulation), A2 (more volume on up days), A3 (bigger tickets) showing that evening.** One definition; no choosing among the three.

## Definitions fixed now

- Universe on an evening: `patterns_core.universe` (liquid, funds removed, a year of prices).
- **Entry**: the first session open after the information is public. A filing timed before 09:15 on a session day enters at that day's open; during the session, at the next session's open; after 15:30 or on a non-session day, at the next session's open. A deal dated d is taken as public that evening: entry at the next open.
- **Evening before**: the last session close before the information was public (for a deal, the close of the session before the deal date). The footprint is read there, so it never contains the event itself.
- **Outcome**: `patterns_core.forward`: return from the entry open to the close 20 sessions on (5 and 10 reported for context); an entry bar with no range is skipped. **Excess** = that return minus the mean of the same return over the whole universe that evening. **Net excess** = excess minus 0.40% (a round trip).
- One event per stock per evening; a stock counts again for the same event type only after 20 sessions without it.
- Ranges: bootstrap over evenings, 2,000 draws, 90%.
- Periods for results: design = entries to 31 Dec 2024; holdout = entries from 1 Jan 2025. Named buyers exist for 2026 only: halves = entries to 30 Jun 2026, and after.

## Tests (the whole family; nothing else is read as a result)

| Code | Events | Measure |
|---|---|---|
| R0 | every results filing | net excess (context only, not a pass test) |
| R1 | results filings with the footprint the evening before, against those without | difference in excess |
| R2 | results filings with the footprint the evening before | net excess |
| N1 | an institution was a net bulk or block buyer | net excess |
| N2 | a promoter market purchase was filed | net excess |
| N3 | N1 events with the footprint the evening before, against those without | difference in excess |
| N4 | N2 events with the footprint the evening before, against those without | difference in excess |
| C1 | N1 events | how often the footprint showed the evening before, against how often it shows for any universe stock that evening (lift) |
| C2 | promoter purchases, at the evening before the first trade date in the filing | the same lift |

## Readings fixed now

- **R1, R2 "shown on history"**: 200 or more footprint events in each period; the measure above zero with its 90% range clear of zero in the design period **and** in the holdout. Anything less: "not shown here".
- **N1 to N4 "worth a forward lane"**: 60 or more events (for N3 and N4, 30 or more on the footprint side); the measure above zero with its 90% range clear of zero; the same sign in both halves. Under the counts: "too few to read".
- **C1, C2 "the footprint is a tell"**: 60 or more events; lift 1.5 or more with its 90% range above 1.0.
- **Nothing in this run can be called proven.** The named data is ten months of one year. The most a named test can earn is a frozen forward paper lane; the most a results test can earn is "shown on history", then a forward lane. Proven means the forward lane then passes its own read.
- With seven pass tests, one narrow pass can happen by chance: a single pass with a range edge within 0.25 points of zero is reported as "narrow" and treated as unconfirmed.

## What happens to the tool

- A test that passes: its stocks get a plain tag on Tonight's read and the plan step that states the measured number and its period, and a frozen forward paper lane is registered. No verdict word changes.
- A test that does not pass: nothing is added to the daily screens; the result goes to LAB as "not shown here".
- No rule in `engine_rules.py`, `patterns_core.py` or any frozen ledger is changed by this study.

## Known limits, stated before the run

Deals carry no publication time. A deal is 0.5% or more of a company in one day, so quiet buying below that is invisible by name. Promoter filings can arrive days after the trade. The results feed has no numbers (sales, profit), only the fact and time of filing. The 2021-2026 results window has been looked at before only in its last 15 months and for a different question (the size of the reaction). Outcomes of nearby evenings overlap, which the bootstrap over evenings only partly allows for.

# Presence + earnings: retrospective validation protocol

Attribution-ID: attr-satmaps-presence-validation-20261028-001

Frozen before computing this study's outcomes, 2026-10-28. This is a retrospective test of the measurable discovery analytics discussed with the owner. It does not test a tool-using LLM, and none of the period is represented as a sealed, previously unseen holdout. The owner-discussed 26/27-Oct winners have no mature primary five-session outcome and cannot drive the result.

## Goal and pass/fail checks

1. Establish trustworthy coverage. Check historical stock-date uniqueness, OHLC/previous-close consistency, delivery/trades availability, calendar/filing publication times, corporate actions and point-in-time eligibility. Fail affected claims when data is missing; do not infer an upcoming meeting from its subsequently observed result date.
2. Reconstruct signals using only observations available by each signal date. Check canonical formula parity on the latest source session and a sample of past dates; test invariance to appending future bars. Never reuse current feature JSON values on historical dates.
3. Measure executable returns. Next-session open entries, explicit costs, complete future paths only; independently reconcile sampled winning and losing observations. Do not use signal-day closes as fills.
4. Compare with relevant baselines and report uncertainty. Independently recompute key aggregates, show monthly results and adverse outcomes, and assess dependence by resampling dates rather than pretending every stock-date is independent.

## Period and available population

Target signal dates: 2026-07-01 through the latest completed NSE session no later than 2026-10-27. Use earlier bars for warm-up. Each horizon includes only observations with a complete path through the last available session. Report the actual mature end date separately by horizon and month.

The population is reconstructed separately for each signal date from historical security records, using the existing liquid-universe definition: prior-20-session median turnover at least Rs1Cr, required valid prior prints, fund/ETF exclusions and a valid same-day bar. Preserve source series; use normal EQ for the executable primary sample. Do not restrict historical stocks to today's ticker list or today's market-cap/float fields. Disclose instrument-classification or delisting limitations of the source.

Use canonical corporate-action-aware return/ADR machinery. Verify entry and exit OHLC adjustment compatibility; quarantine unresolved scale changes and show exclusion counts rather than accepting mechanical split/bonus profits. Do not drop ordinary large moves solely because they are large.

## Frozen signals

Exception count **k** is the unweighted ten checks already discussed: delivery-value z >=2, average trade-value/ticket-size z >=1.5, closing lift >=0.5, closing range >=0.85, volume z >=2, pocket pivot, daily return >=1.5 ADR, RS21 percentile >=90, NR7 OR inside day, and three-session span <=1.1 ADR. Use canonical lookbacks, missing-value treatment and units. No revised weights or optimized thresholds. Formula clarification before outcome computation: the canonical `tz` is z(log(turnover / number of trades)), not z(number of trades); total-volume z is z(log(total traded quantity)), distinct from footprint's non-delivery-volume z.

The participation subset consists of delivery z, ticket-size z, total-volume z and pocket pivot. These correlated measurements are not independent votes.

- **Primary hypothesis: pre-results participation.** A results board meeting is scheduled for the next exchange session, its intimation was public by the signal date's 23:59:59 IST cutoff, k>=3, and at least one participation-subset flag is true. Include all qualifying rows; no handpicked names or top-N cap. Baselines: all known next-session results names and the remaining nonqualifying names, compared on common signal dates. If the source has no usable historical intimation evidence, label this hypothesis untestable over that part of the period.
- **Secondary: general participation.** k>=3 with at least one participation flag; top20 per date, ranked by k descending, delivery z descending, trade-count z descending, then symbol. Baselines are the full point-in-time liquid universe and its top20 by volume z. Same costs, entries and horizons.
- **Secondary: post-results participation.** The most recent publicly filed result falls on the signal session or within its previous three exchange sessions, was public by the cutoff, and the same k/participation condition holds. Baseline is the corresponding post-results population. Preserve exact timing; date-only evidence is labelled and conservatively available only after that filing date ends.

Report exception-count buckets and capacity bands descriptively. Do not choose a winning bucket or month and present it as the prespecified strategy. Existing newly added production Presence weights/gates are a different policy unless explicitly reproduced and labelled.

## Outcomes and costs

Primary outcome: buy at the next exchange session's observed open, exit at the close of the fifth holding session, gross percentage return minus **0.30 percentage points round trip**. This is a declared combined friction assumption, not a broker-specific charge estimate. Also show 0 and 1.00 percentage-point friction sensitivities. Report thin-capacity results separately; no account size, leverage or position sizing is inferred.

Secondary horizons: 1, 3 and 10 holding sessions, all displayed without selecting the best. Show median return, win rate, loss tail, maximum adverse/favourable excursion and the share reaching +5% from entry within five sessions. A future intraday high is an opportunity diagnostic, never the assumed exit.

Skip unfillable entry bars (missing/invalid open, zero volume, completely locked range); retain and count the exclusions. Do not assume a suspended/missing exit is a harmless zero; report incomplete paths and bounds where possible. Analyze signal-close-to-next-open gaps separately to distinguish a correct overnight alert from a move already paid for at entry.

Return summaries are event/cohort observations, not a compounded account equity curve. Overlapping holdings and repeat signals must be disclosed; report a symbol cooldown/deduplicated sensitivity where feasible. No CAGR or account-profit claim follows from adding overlapping trade returns.

## Inference and decision

Aggregate comparisons by signal date on common dates. Compute mean selection return, benchmark return and excess; use a date-block bootstrap (seed 20261028, five consecutive signal dates per block, at least 2,000 resamples) for uncertainty. Show date/trade counts and monthly stability. A positive average with an interval spanning zero is inconclusive evidence, not proven edge. Report every prespecified family, including failures or unavailable cells. Since several comparisons are displayed, secondary positive cells remain exploratory. The all-results baseline includes the selected names; the nonqualifying-results complement is the distinct comparator and must be shown separately.

The practical question is whether next-open returns remain positive after friction and exceed the appropriate baseline with useful stability. A signal that spots many subsequent highs but loses after entry is not demonstrated to pay. An unavailable earnings-calendar history is a source gap, not evidence against earnings discovery. Do not replace an unfavourable outcome with a fresh parameter search in this study.

## Scope

Research outputs only. No production rules, model/provider calls, live risk parameters, notifications or orders are changed. Save source hashes, code, signal rows, outcomes, summaries, quality checks and a concise plain-language verdict in this study directory. Parent independently verifies consequential figures and appends the project ledger when complete.

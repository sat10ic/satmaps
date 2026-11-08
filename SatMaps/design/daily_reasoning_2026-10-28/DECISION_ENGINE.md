# Daily research and decision layer: assessment

Attribution-ID: attr-satmaps-daily-reasoning-review-20261028-001

Status: architectural recommendation and correction of the manual research process. No production selection changes, paid model runs, schedules, orders, or new entry/stop calculations were applied in this assessment.

## What needs to become repeatable

The manual next-session sheet combined participation, event timing, price/volume sequences, relative strength, supply, and conditional execution. It also made a material error: a convenient formed pause led the attention list, while the candidate extraction omitted parts of the results-calendar/presence intersection and continuation universe. Automating that sheet unchanged would automate the error.

The owner correction is permanent in [DISCOVERY_PRIORITY_CONTRACT.md](../DISCOVERY_PRIORITY_CONTRACT.md). Attention is presence/catalyst-led. Formation and execution are separate judgments. Thin capacity remains explicit. Weak-RS absorption remains a reclaim hypothesis.

The concrete extraction defect was premature truncation: `design/trade_plan_2026-10-28/build_candidate_extract.py:89` selected only five qualifying upcoming-results rows after sorting by median turnover. Its continuation pool was the previously discussed five runners (`:69-70`), not a universe-wide participation scan. This explains why a stronger reasoner receiving that packet could still miss the owner's examples. The first-issue PLAN now carries a superseding priority notice; its original price references have not been recalculated.

The [whole-universe exception/calendar audit](PRESENCE_PRIORITY.md) confirms the named omissions. One material qualification: TVSHLTD's source RS63 is 15.5, below HINDUNILVR 30.1 and UNITDSPR 35.1. Its stronger pre-event footprint, not stronger medium-term RS, differentiates it. A participation-led agent must show that weakness rather than describe all of the new candidates as trend leaders. Exception-count ties are retained; the current feature universe contains 1,536 rows, distinct from the earlier 1,533-row historical replay.

## Verified current limitation

Source trace: [ADVISOR_TRACE.md](ADVISOR_TRACE.md).

- `web/tools/advisor_analysis.py:41-45,145-153` admits shared READY/eligible and WATCH/quality-eligible stocks, plus two fixed examples. The prompt prohibits promoting a non-READY shared decision (`:187-192`).
- The response validator rejects entities outside the request and requires an analysis for every requested entity (`:204-248`). It validates schema and evidence references, not the economic truth of a thesis.
- The saved request is for 2026-10-27: 398 stocks, 175 selected themes, no chart attachments. Of the 11 symbols in the manual call sheet, only HINDUNILVR is included. DRREDDY, GANDHAR, LTTS, HINDPETRO, GICRE, ATHERENERG, ONESOURCE, PVRINOX, EMKAY and UNITDSPR are absent. Parent recomputed the intersection independently in Python and PowerShell; Luna also checked it.
- `web/tools/refresh_all.py:338-344` invokes only `--prepare`. The saved advisor output is pending, with no imported model analysis.
- The optional `--run` invokes Pi with tools, MCP, extensions and sessions disabled (`advisor_analysis.py:338-351`). It cannot query additional bars, recruit another symbol, read a fresh filing, or request another chart during its review.

This is an optional post-selection commentary system. A more capable model behind the same contract would still inherit its coverage restrictions.

## Recommended flow

`fresh as-of data → exhaustive discovery → evidence dossiers → tool-using comparison → countercase + plan validation → published decisions → outcome ledger`

### 1. Exhaustive discovery before expensive reasoning

Reuse features, footprint history, results calendar, archetypes, theme tells and liquidity data. Build separate streams for exceptional participation, pre-event participation, fresh event reactions, continuation, compression and reclaim. Preserve the source families and exclusion reasons. Join the complete known results calendar to the complete available feature universe before top-N limits.

Exception counts are useful retrieval signals, not a demonstrated edge. Group correlated volume/delivery measures and preserve their underlying values. Include candidates with unusual changes over time, not only the largest current snapshot. A quiet second day can matter after a strong first day.

Every calendar row and unusual-participation row needs a disposition: reviewed, queued, missing evidence, or excluded with a named reason. Runtime budgets may limit deep analysis; they must not silently turn an unreviewed name into an absent one.

### 2. Give the model a research workspace

Provide read-only tools to search/rank the entire measured universe, retrieve daily and intraday bars where available, request Chartforge images, compare peers/themes, and read dated exchange filings. Let it recruit a name outside the legacy READY/WATCH lists. Resolve each new entity to a source-backed dossier before accepting claims about it.

Dossiers need trajectories and event chronology, not only scalar scores: participation before/after the event, trend and range changes, relative strength, delivery and turnover, nearby supply, event publication/first-seen timestamps, and relevant missing data. Chartforge and intraday adapters require implementation/availability verification; the current request contains no charts.

A cheap worker such as Luna can assemble and normalize dossiers. Use one stronger reasoner for comparative decisions and a bounded countercase review for the proposed shortlist. Reuse the existing request/provenance/import machinery and UI slots rather than creating a new agent platform. The harness choice does not itself supply universe coverage, tools, memory or validation.

### 3. Ask decision questions, not indicator summaries

For each proposed row: Why this name now? What changed? Which competing hypothesis fits? How does it compare with other names in the same event/presence group? What would disprove the thesis? What observation would upgrade or downgrade it? What is still missing?

Theme reasoning must inspect constituent breadth, new participation, persistence, leaders versus laggards, and concentration. A strong theme claim must identify the actual constituents supplying evidence; one large constituent does not establish broad participation.

The agent may propose experimental candidates and challenge legacy exclusions. Preserve the original deterministic state beside its research verdict. Experimental status permits discovery; it does not manufacture a historical win rate.

### 4. Produce a sparse, comparable decision contract

Each row needs `symbol/theme`, `attentionPriority`, `setupState`, `setupFamily`, `whyNow`, `evidenceRefs`, `countercase`, `nextConfirmation`, `invalidationBasis`, `capacity`, `missingInputs`, `asOf`, `expiresAt`, and policy/model/input versions. If a valid execution plan exists, reference its structured plan ID; otherwise publish a formation/event watch with a named missing condition.

Price levels and risk arithmetic come from source-backed calculation tools. Keep discovery priority distinct from execution readiness. Do not force a fabricated entry into every interesting stock. Do not let an old READY gate suppress a new research thesis.

### 5. Run and publish as an actual product path

Run after a successful, freshness-checked nightly data build; add premarket and filing-triggered updates where the necessary feed is available. Reanalyse changed dossiers and dependent themes. Freeze the pre-session packet, publish the ranked calls in the dashboard and matching stock/theme detail sections, and record every material revision.

Stage states must distinguish pending, failed, stale, complete-with-watches, and complete-with-no-candidates. A model/provider failure must never appear as a successful empty scan. Validate source timestamps, referenced facts, plan arithmetic and output lineage before publication; use bounded retries and expose unrepaired failures.

### 6. Measure whether reasoning adds utility

Archive the full candidate pool, exclusions, rank and decision before the outcome. Compare deterministic-only and reasoned rankings on the same as-of candidate pool with predeclared horizons and common entry/exit assumptions. Record misses and false alerts, coverage, ranking usefulness, time to detection, and executable outcomes after costs where the data supports them.

Past winner examples are coverage regression tests, not proof that the agent predicts winners. Establish utility prospectively; keep descriptive model conviction separate from empirically calibrated probabilities. Store the first thesis, revisions and failed hypotheses so the next run can assess what changed rather than rewrite history.

## Minimum coherent implementation slice

One nightly vertical slice: whole-universe calendar/presence discovery; dossier lookup that can recruit an excluded stock; comparative reasoning with a countercase; source/plan validation; a ranked decision file consumed by the real dashboard and stock/theme cards; and an immutable pre-session archive. An export-only report or a new score without that publication path does not meet the user's requirement.

The corrected presence audit accompanying this assessment evaluates the previously omitted names. Product implementation remains open. There is no claim that the model improves returns yet.

## Verification performed

The parent reran `presence_priority_audit.py`, then independently recalculated all ten flags for every one of the 1,536 source rows without importing executor functions. All counts matched. A separate join by exact meeting date found 79 calendar rows for 28-Oct, with 53 having at least one exception flag. This includes compression/momentum exceptions and is not a count of confirmed buying signals. The 15 named comparisons matched the source data. Advisor coverage was independently checked in Python and PowerShell. Results are saved in [VERIFICATION.json](VERIFICATION.json).

**Risks:** Presence does not establish the identity of buyers or future direction. Correlated signals, missing event-quality data, noisy calendars, stale charts, capacity and opening gaps can defeat a plausible thesis. The manual sheet itself was incomplete. The results-calendar dates are checked against the saved exchange-intimation feed; attempted online retrieval of the TVSHLTD/FORCEMOT XML attachments was unavailable through the browser tool. A prospective comparison is needed to determine whether this reasoning layer improves on exhaustive deterministic discovery.

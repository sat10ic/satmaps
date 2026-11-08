# Track Record: recent calls, weakness diagnosis and patch validation

Attribution-ID: attr-satmaps-parent-track-feedback-plan-20261104-001

## Request and goal

Owner, 2026-11-04: add the discussed Track Record feedback loop to the build graph. The desktop tool should make its recent calls reviewable, identify specific weaknesses and support evidence-based tests of proposed repairs. A headline hit rate is one view of that evidence, not an automatic rule tuner.

The bhavcopy refresh remains the immediate execution priority. These nodes are planned work; adding them does not claim implementation or authorize changing trading policy.

## Existing implementation to reuse

- Legacy `ui/html/shell.html` has the Track Record tab (`data-view="track"`, `#trackwrap`). `ui/js/app.js` renders stored per-family/horizon outcomes, entry rows and Published/Reconstructed/Snapshot tiers. `trackAggCells` exposes stored `pct_pos` as "% up", alongside sample count, median and MFE/MAE. An unclosed horizon is open/missing rather than zero.
- `tools/build_track_record.py` produces the existing track-record artifacts; `tools/score_calls.py` writes `design/data/call_scores.jsonl` and dated call reports. The latter's next-session fill-relative close result is distinct from the legacy forward-move "% up" statistic.
- Current React LAB has studies and a live ledger, without the equivalent recent-call Track Record view in the inspected surfaces. Integrate with that evidence architecture and the existing stock-card door; do not create a second scoring implementation or another isolated dashboard.

Primary spot-checks: `ui/js/app.js:11993` and `tools/score_calls.py:119`. Legacy E3 scoring uses a touch test, while the newer lane contract specifies trade-through; reconcile and version this discrepancy before displaying a unified execution success rate. Existing archived results must retain their original rule/version and must not be silently rewritten.

## Four graph slices and completion checks

### TR_CALL_AUDIT — provenance and metric contract

Trace the existing producers and frozen records through current data. For each reported metric, define the numerator, denominator, horizon, price basis, fill convention, fees/slippage and missingness. Distinguish positive forward return, target-before-stop, and net-profitable filled trade; they are separate measures.

Published calls must have verifiable availability/publication time and source/code/plan version. A filename alone does not prove a pre-outcome call. Retrospective reconstruction, validated replay and snapshots stay explicitly separated; unverifiable timing remains unverified. Preserve source-less frozen records and label the gap instead of backfilling provenance.

Keep not-triggered, unavailable execution evidence, ambiguous same-bar order, locked markets, open/immature horizons and resolved outcomes distinct. Daily OHLC does not prove actual execution or tick ordering. Reconcile legacy touch fills with current trade-through contracts; do not merge incompatible versions.

**Done:** a source-backed contract and coverage reconciliation, independently checked sample calls and denominator arithmetic, with explicit unavailable fields. No invented fees, fills or publication times.

### TR_REVIEW — desktop recent-call review

Restore an integrated Track Record section within the current desktop evidence workflow, reusing the legacy history and canonical scorers. Make it reachable from LAB and relevant call/list/card context. Provide a configurable recent-session window and filters for provenance tier, family/setup/teacher, market state, call version and outcome maturity where those fields exist.

Show the exact metric name, rate/count denominator, observation window and freshness. Allow drill-through to each original call, its contemporaneous rationale/trigger/stop, source record and subsequent outcome. Include outcome returns/MFE/MAE and stop/target order where supported; show unavailable rather than substitute incompatible data. Keep sample size, average win/loss, expectancy, costs and drawdown with their definitions and coverage. A strategy equity/drawdown calculation needs a declared portfolio/capital model; per-call returns alone do not establish account drawdown.

**Done:** metrics reconcile to the audited source; keyboard and filter/card/back links work; the parent personally inspects complete1280/1600 light/dark desktop screens. Preserve native brutalist newsprint, twelve tabs and blue's ACT-only meaning. Existing tooltips must not be the only way to read evidence.

### TR_WEAKNESS_DIAGNOSTICS — explain observed failure patterns

Break down outcomes by supported setup/teacher/state/entry-style/liquidity and evidence-quality fields. Separate input/data faults, eligibility/selection, entry timing, fill feasibility, follow-through and exit timing. Keep deterministic observations separate from causal hypotheses; a stopped-then-rallied path alone does not prove a stop policy is wrong.

Rank review candidates by supported net impact, evidence quality and uncertainty. Report sample counts, correlated/repeated observations, independent event/effective sample considerations and appropriate intervals; empty or weak cohorts remain insufficient. Comparisons need declared matched controls and consistent costs/horizons. Do not invent thresholds, imply small groups establish an edge, or optimize headline hit rate while worsening losses.

**Done:** a reproducible source-backed diagnostic artifact and linked desktop breakdown; at least one independently recomputed example; hypotheses have source-call links, counterevidence and testable proposed changes. No automatic veto, sizing adjustment or promotion.

### TR_PATCH_VALIDATION — controlled repair and monitoring workflow

Turn a supported diagnostic into a versioned hypothesis: failure addressed, one intended change, frozen baseline, controls, affected call cohort, code/data/source versions, metric, costs and predeclared acceptance/rollback criteria. Reuse the existing experiment ledger and relevant test harness; add no competing registry.

Run available deterministic regressions and appropriate chronological validation without treating an already-used year as an untouched holdout. Purge overlapping outcome windows where applicable. Required missing inputs produce explicit unavailable/insufficient results. PE-specific experiments retain the PE_TESTKIT/PE_SPRINTS/PE_FORWARD_PAPER gates; this workstream does not bypass their blockers.

Compare current and candidate behavior on later sessions or predeclared forward paper before any authorized production adoption. Track regression, sample maturity and performance decay. Record accepted/rejected/insufficient/pending outcomes in the existing registry's vocabulary. No rule, risk cap, sizing policy or live action changes automatically from a rate.

**Done:** the workflow demonstrably produces a traceable, independently checked comparison and a guarded decision/monitoring record, including an honest pending/insufficient path. Completion of the workflow is distinct from any candidate patch earning approval.

## Integration and release gates

The new review and diagnostic surfaces join the desktop Impeccable recheck. The overall final audit depends on all four slices. RB_UI_LAB_EVIDENCE reuses their metrics and source links; RB_OPS keeps their scoring/freshness in the existing nightly order. This graph update does not reactivate parked mobile repairs.

## Verification limits

This task records the requested plan and executable graph dependencies only. No hit-rate figure, trading edge, completed UI, scoring repair or production policy change is claimed. The current refresh and unaccepted desktop UI edits have separate verification records.

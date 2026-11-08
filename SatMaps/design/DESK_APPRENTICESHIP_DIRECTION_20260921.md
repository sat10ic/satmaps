# SatMaps Desk Apprenticeship — proposed direction

Attribution-ID: attr-satmaps-desk-apprenticeship-20260921-207

## Decision boundary

This is an assessment, not an owner-approved product decision and not a UI or
graph change. Keep the data, provenance, offline, accessibility, no-future-leak,
and honest-state contracts. Replace the interaction model, information
architecture, and typography only after one complete-session prototype passes
the acceptance below.

## Evidence

**Certain:** the overview calls V00E DONE and reports `verify_rts_game` 192/0,
but those checks cover deterministic routes, semantics, visual constraints and
smoke, not unaided beginner comprehension (`BUILD_OVERVIEW_20260921.md` §§7–9).
V00E itself requires a three-second recognizable primary action and a
matched-session playtest measuring task time and decision error
(`V00E_HONEST_STATE_CONTRACT_2026-09-19.md` §§Honest-state rendering,
Matched-session playtest protocol). No human beginner result was cited in the
overview or UX audit.

**Certain, capture evidence:** `ux_audit/14_beginner.png` shows the same dense
Desk chrome, three candidate cards, comparison panel, abbreviations and metric
grammar as the professional capture; it does not supply a beginner learning
path. `ux_audit/01_brief.png` shows an almost empty BRIEF with ACK. The chart in
`ux_audit/32_candles.png` begins underneath sticky chrome. The captured
`ux_audit/07_quadrant.png` puts Footprint under QUIET and Coiling under LOUD
while their captions describe loud and quiet tape respectively.

**Unverified:** those captures may not equal the latest runtime; no fresh
browser test was run for this assessment. The existing audit already records an
8px body face on 1,503 of 1,612 text nodes and says it is the practical
legibility risk (`UX_AUDIT_20260921.md` A5).

## Proposed product loop

### Desk — working mode, never gated

Use top-level Desk modes, each with one question and a compact source-state
banner:

| Mode | Question | Required output |
|---|---|---|
| EOD Desk | What is the next disciplined action for this candidate? | `WATCH`, `ACT` (hypothetical plan), or `SKIP` (reason) |
| Live Monitor | Did a predeclared EOD plan trigger, invalidate, gap through, or become unavailable? | observed data state; never an order or claimed fill |
| Weekend Review | What do the evidence, frozen decisions, calibration and process show? | review; never a retrospective decision rewrite |

EOD opens one selected candidate and one explicit question. The central object is
a readable price chart. Its decision rail has exactly: **evidence for**,
**evidence against**, and **unknown / unavailable**. It renders the public
commands as `WATCH — keep under observation`, `ACT — record a hypothetical
plan`, and `SKIP — record why no action`. A contextual glossary/coach explains
terms at the decision point; GURU is supporting reading, not the learning wall.

The Research map, Quadrant and ranked bars/heatmap are optional context. Every
axis, unit, source date and unavailable state must be visible before a user acts.
No hidden universe, ranking-as-buy cue, or approved-rule-as-buy implication.

### Practice — historical apprenticeship

Practice uses blind historical sessions only: one candidate, one question,
one decision, then an evidence-labelled reveal. It teaches why the decision was
sound or unsound through the same for/against/unknown rail. Daily OHLC reveals
remain `MODELED` or `FILL_UNKNOWN`, never `ACTUAL`; the reveal attaches to, and
never rewrites, the pre-reveal decision.

Career scenarios may progress by responsibilities: Analyst (classify evidence),
Trader (plan, trigger, invalidation), Desk Lead (priority, theme exposure, risk
review), PM (regime allocation, review, experiments), Founder (operating model,
compliance, research pipeline). The scorecard is a process rubric: evidence
handling, correct state labelling, invalidation awareness, traceability and
decision quality. Never reward P&L, speed, activity, streaks, or pressure to
return. Never unlock or restrict Desk analysis, risk, or trading capability.

## Non-negotiable constraints

- Only approved, versioned rules may rank or filter; raw evidence stays visible.
- `ACT` remains a hypothetical plan, and `SKIP` keeps its reason requirement.
- Supply/heat remains unavailable until owner-approved policy exists; do not add
  artificial daily scarcity, forced card resolution, forced reveal, or tool
  locks. The earlier game-mechanics proposal labels supply/heat constants as
  policy/calibration placeholders (`DESIGN_GAME_MECHANICS_2026-09-19.md` §8).
- Keep real terms. No fictional trading vocabulary, casino effects, P&L dopamine,
  urgency, or visual authority for unsupported values.
- Body copy is sentence-case and at least 16px; retain pixel type for the
  wordmark and compact timestamps/status labels only.

## First prototype and acceptance

Prototype one complete EOD session before multiplying routes. It must cover
candidate selection, evidence reading, a `WATCH`/`ACT`/`SKIP` result, an
unavailable/ambiguous state, and the hand-off to Live Monitor or Weekend Review.

Pass with unaided beginners when each can:

1. explain the current source mode and what is known versus unavailable;
2. identify evidence for, evidence against and the invalidation condition;
3. choose and explain an action or no-action using the expanded W/A/S labels;
4. distinguish `MODELED` / `FILL_UNKNOWN` from an actual fill; and
5. complete the task without hidden-universe, future-leak, or approved-as-buy
   confusion.

Run a capture regression for chart/chrome occlusion, a semantic mapping test for
Quadrant labels, keyboard/reduced-motion checks, and the V00E matched-session
task-time/decision-error protocol before calling the overhaul done.

## Addendum — owner correction, 2026-09-21

Attribution-ID: attr-satmaps-desk-apprenticeship-hero-heat-20260921-208

This addendum supersedes the earlier statement that the Research map is optional
context. The industry/theme heatmap is the EOD Desk hero. Its drill path is
market → industry/theme → constituent → candidate workspace/decision; it never
forces a name. Flat tiles are the readable default, with pixel, isometric, and
list lenses rendering the same values. Strength, change, breadth, participation,
tightness, catalysts, and coverage are selectable descriptive lenses.

Hot and Emerging are proposed, display-only research detectors, not approved
decision rules. Their inputs, coverage, point-in-time matched membership,
missing/contradictory state, and calibration path are specified in
`SPEC_DESK_APPRENTICESHIP_20260921.md`. They do not rank, filter, roster, size,
or imply institutional intent.

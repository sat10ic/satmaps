# V12 slice 2 — five distinct no-trade explanations (acceptance 2 complete)

Attribution-ID: attr-satmaps-v12-no-trade-kinds-20260920-138
Date: 2026-09-20 · Node: V12 (slice 2 of 3) · Executor: GLM (ZCode)

## What shipped

`noTradeExplanation(ctx)` — a pure classifier in `rts_game.js` with a **declared
priority**: stale data → missing evidence → empty store → calibration-pending
(policy-gated) → restrictive filters → zero opportunities. The empty-roster
render now names WHICH situation this is via `data-empty="<kind>"` instead of
two generic strings. The five acceptance kinds, each with its own text:

- **stale-data** — "tonight cannot be evaluated at all; rebuild first."
- **missing-evidence** — two sub-cases, one kind: missing inputs ("missing is
  not zero: absent evidence is never read as a pass or a fail") and an empty
  store ("nothing exists to evaluate — an empty universe, not an empty
  shortlist").
- **restrictive-filters** — "the base-depth ≤ 30% filter admits 0 of 32; names
  exist, none passes the declared rule. The roster stays empty rather than
  relaxing a rule you were not shown."
- **calibration-pending** — gated by a `requireCalibration` policy flag that is
  currently **false and disclosed**: tonight the desk ranks with declared
  uncalibrated thresholds; flipping the flag changes the explanation instead of
  silently continuing to rank.
- **zero-opportunities** — "filters admit some, none passed readiness; cash is
  the position; nothing falls through to an arbitrary top pick."

No path substitutes an arbitrary top candidate for a missing roster — the
roster-empty branch never renders a rank-ordered fallback.

## Disclosed check amendment

The pre-existing `fixture.no_trade` assertion expected `data-empty="no-trade"`;
acceptance 2's work deliberately renames that kind to the classifier's
`zero-opportunities` (the fixture's meaning — candidates exist, none passed
readiness — is exactly that explanation). Same screen behaviour, now named by
kind. Amended in place with the rationale as a code comment.

## Harness (161 → 163 checks)

- `v12.no_trade_explanations_distinct` — exercises the pure classifier through
  the exposed API across seven synthetic contexts; asserts the five kinds all
  appear (empty-store shares missing-evidence by design), each specific mapping,
  and the priority rule (stale beats everything).
- `v12.roster_empty_names_its_kind` — the live no_trade fixture's empty-roster
  DOM carries `data-empty="zero-opportunities"`.

## Verification

`node tools/verify_rts_game.cjs` → **163 checks, 0 failed** ·
`node tools/verify_rts_states.cjs` → 8/8 · `node tools/build_desk.cjs`
deterministic, smoke 0 network / 0 errors.

## Not done (slice 3)

Acceptance 3 (approved/raw/unavailable visual evidence classes; strongest
contrary fact + invalidation visible at T1, raw provenance at T2) and
acceptance 4's intentional no-trade completion acknowledgment in REVIEW.

## Honesty

Certain: classifier outputs, fixture kind, harness counts (reproducible).
Judgment call, flagged: calibration-pending is implemented as a policy-gated
kind that is currently off — if the owner would rather the desk refuse to rank
until calibration lands, flipping `requireCalibration` is the one-line policy
change, and the desk will say CALIBRATION PENDING instead of ranking.

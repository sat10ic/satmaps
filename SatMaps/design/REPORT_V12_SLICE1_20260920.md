# V12 slice 1 — the cohort trail: reconciling counts from store to roster

Attribution-ID: attr-satmaps-v12-cohort-trail-20260920-137
Date: 2026-09-20 · Node: V12 (slice 1 of 3) · Executor: GLM (ZCode)

## What shipped

**Builder** (`tools/build_rts_data.py`): the payload now carries `cohort_trail` —
the universe-and-filter ladder with counts that reconcile at each branch, verified
fail-closed in the builder itself (any identity mismatch aborts the build, so the
sheet the desk renders can never disagree with the payload that feeds it):

```
universe_stored 3077 → cohort 32 → families_union 10 (fresh 7 + proven 3 − overlap 0)
                     ↘ neither 22 → coiled 25 → roster 3
identities: stored = cohort + omitted · cohort = union + neither ·
            union = fresh + proven − overlap · roster ≤ coiled ≤ cohort
```

The roster step is honest about its pool: the top-3 draw comes from the coiled
subset (base depth ≤ 30%), which is shown as its own step rather than folded
into the family union.

**Desk** (`rts_game.js` + `rts_app.css`): pillar 4's family panel now opens with
the cohort sheet — a diegetic ruled strip reading `3077 → 32 → 10 → 22 → 25 → 3`
with each step's label, the identity line printed beneath like a mimeograph
footer. Concise (beginner) density shows the count line only; pro density adds
each step's note. The counts reconcile at each candidate-family branch and the
zero overlap is disclosed where it happens (acceptance 1's branch clause).

**Schema**: `cohort_trail` registered in `payload_schema.json` `blocks.top` —
the V00D contract check caught the unregistered field on the first harness run
and passed only after registration, which is the contract working as built.

**Harness** (159 → 161 checks): `v12.cohort_trail_reconciles` re-derives every
identity independently of the builder (double-verification of the critical
component) and `v12.deck_trail_renders_reconciled_counts` checks the DOM counts
against the payload at both densities, including notes-present-in-pro /
notes-absent-in-beginner.

## Verification

- `node tools/verify_rts_game.cjs` → **checks: 161, failed: 0**
- `node tools/verify_rts_states.cjs` → 8/8
- `node tools/build_desk.cjs` → deterministic rebuild, smoke 0 network/0 errors

## Not done (V12 slice 2+)

Acceptance 2 (distinct explanations for zero-opportunities / restrictive
filters / stale data / missing evidence / calibration-pending), acceptance 3
(visual distinctness classes for approved/raw/unavailable evidence + strongest
contrary fact at T1), and the no-trade completion acknowledgment in REVIEW
(acceptance 4). Acceptance 5's W/A/S + phase machinery exists from V00A/V00E
and will be re-verified rather than rebuilt.

## Honesty

Certain: trail numbers, identity arithmetic, harness counts (all reproducible).
Assumption: the trail's step semantics (what "coiled" pools) match the roster
rule text — both cite the same rule. Unverified: nothing in-slice left
unchecked; the sheet's visual look has not been owner-reviewed.

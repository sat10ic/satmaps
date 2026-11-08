# V12 slice 3 — evidence classes, contrary fact at T1, no-trade completion (node complete)

Attribution-ID: attr-satmaps-v12-evidence-classes-20260920-139
Date: 2026-09-20 · Node: V12 (slice 3 of 3 — acceptance complete) · Executor: GLM (ZCode)

## Acceptance 3 — evidence classes, contrary fact, provenance

- **Builder**: the payload now carries `approved_evidence` — read-only from the
  experiment ledger, APPROVED entries only, each with its exact version hash and
  metrics. Currently exactly one: `EXP-H2-V1@42c237fd` (the frozen-protocol H2
  result). This list is the desk's ONLY source for the "approved" class.
- **Card T1** (before drill-down): an evidence strip with three visually distinct
  classes — **approved** (solid action-coloured stamp naming EXP-H2-V1 + version +
  metrics; renders "none yet" honestly when the ledger has no APPROVED entry),
  **raw** (thin border: declared formulas, uncalibrated by construction),
  **unavailable** (dashed: supply & heat — no source, no policy, no size derived).
  Beside it, the **strongest contrary fact** (first unlit pillar with provenance,
  e.g. "CONTRARY: Environment unlit — CHOP · balanced") and the **invalidation
  level** ("INVALIDATES below 295.6 (stored base low)"), both as data attributes.
- **T2**: the raw per-field provenance grid already carries `data-prov` tags —
  verified rather than rebuilt.

## Acceptance 4 — intentional no-trade completion

A night with decisions recorded and zero armed plans now ends in REVIEW with a
stamped block: "NO TRADE — INTENTIONAL. N decisions recorded, 0 plans armed.
Sitting in cash is the position; this night is complete." (`data-notrade=
"intentional"`). A no-trade night is an outcome, not an omission. The W/A/S
command panel, hypothetical-plans-only, and decision-preservation machinery are
V00E/V00A carry-overs, re-verified by their standing checks.

## Acceptance 5 — re-verified plus a claim guard

Phase machinery and supply/heat UNAVAILABLE were already checked (vocab frozen,
phase ladder, pillar 6 unavailable, risk policy note). New standing guard:
`v12.payload_makes_no_size_or_fill_claims` scans every payload key (top-level
and per-unit) against a banned-claims pattern (qty/size/shares/fill/order/
broker/…) — currently 0 hits, and any future claim-creep field fails the harness.

## Harness (163 → 167 checks, all green)

`v12.evidence_classes_distinct_t1` · `v12.contrary_invalidation_at_t1_rawprov_at_t2`
· `v12.payload_makes_no_size_or_fill_claims` · `v12.review_marks_intentional_no_trade`
(mutating check runs LAST after a fresh open, the harness's established pattern).

## Verification

`node tools/verify_rts_game.cjs` → **checks: 167, failed: 0** ·
`node tools/verify_rts_states.cjs` → 8/8 · `node tools/build_desk.cjs`
deterministic, smoke 0 network / 0 errors · schema registered `approved_evidence`.

## Honesty

Certain: chip classes, contrary/invalidation values, ledger hash equality,
no-trade stamp text, harness counts — all reproducible. Likely: that pillar-1
(environment) being the most common contrary fact will read as obvious to
traders; the contrary selector may deserve a smarter rule later (e.g. skip the
environment pillar when it is desk-wide constant) — declared as a possible
refinement, not built. Unverified: visual distinctness is enforced by class +
border weight/colour tokens, not yet by a contrast check between the three
classes; owner review of the look still outstanding.

## Node status

V12 acceptance 1–5 all have verified coverage → marked DONE.

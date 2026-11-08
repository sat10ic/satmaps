# V00F gate-closure report — acceptance measured (2026-09-20)

Attribution-ID: attr-satmaps-v00f-gate-closure-20260920-094

V00F ("Freeze professional desk experience and risk-matched whitebox baseline") — executor-side
acceptance complete; the node stays TODO for the coordinating agent (the owner's
pre-authorization named V00A re-approval and V22 only).

## Clause → evidence (V00F acceptance, 4 clauses)

| Clause | Evidence |
|---|---|
| 1. WATCH/ACT/SKIP recognizable within three seconds, measured | **`v00f.primary_action_recognizable_within_three_seconds`** — measured proxy: fresh boot → one Enter → decide phase, with the workflow line naming all three commands visible in the FIRST viewport, the three keyed buttons present, transition ≈ 41 ms wall clock (< 3000 ms budget). Automated proxy; human timing remains the disclosed limit. |
| 2. Style/screen/component/asset contracts; whitebox loop exposes inputs/data-state/rules/counterevidence/invalidation/provenance before any reveal | `V00F_STYLE_CONTRACT.md`: §1 tokens (harness-enforced), §2.1 per-route screen contracts, §3 component inventory, §2.2 whitebox loop spec; asset contract = `design/prototype/assets.manifest.json` (no binary assets, no webfonts, every SVG/CSS mark enumerated with meaning + accessible treatment) asserted by `v00f.asset_contract_manifest_present` |
| 3. Documented source-to-QA pipeline; source bible = feature matrix + graph + historical corpus | contract §3.1 pipeline table (Source analysis → … → QA), each stage mapped to its artefact |
| 4. Licence constraints | `v00e.licence_disclosure_artefact_present` (PolyForm lenses only, MIT contracts only) |

## Second benchmark revision (frame time → diagnostic)

`V00A_RTS_BENCHMARK.json` frame_time amended per the owner-approved V00A acceptance 8
("percentile budgets … retains maximum frame time as a diagnostic only"): pass rule is now
p50 ≤ 17.5 ms and p95 ≤ 33 ms over warmed-up samples; `max_frames_over_33ms` and worst-frame
are retained as diagnostics. The prior criterion (0 frames over 33 ms) is retained in the
note. This retires the intermittent failure honestly — it had failed 2-of-3 to 2-of-5 runs
across the whole V-wave, always on this single criterion.

## Verification

- `node tools/verify_rts_game.cjs` → exit 0; **checks: 144, failed: 0** (2 new V00F checks)
- `node tools/verify_rts_states.cjs` → 8/8 PASS, page errors 0
- `rts_data.js` unchanged since the roster-rule revision (SHA `E867CCF1…`)

## Limitations

- The 3-second measurement is an automated proxy (info present in the first viewport within
  the wall-clock budget after one Enter). A human recognition study would strengthen it —
  the matched-session playtest protocol already covers how such a study must run.
- The whitebox loop's reveal states beyond UNAVAILABLE (MODELED/ACTUAL and the unresolved
  executionState values) await V06/V25 sources — vocabulary frozen, producers not built.

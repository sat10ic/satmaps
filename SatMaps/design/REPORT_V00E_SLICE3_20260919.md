# V00E execution — slice 3: closing the two named evidence gaps

Written: 2026-09-19 · Node: V00E (pick; remains TODO — transitions belong to the coordinating
agent) · Executor: GLM 5.3 on ZCode.

Attribution-ID: attr-satmaps-v00e-slice3-20260919-079

The V00E closure report named two clauses whose evidence was weaker than a direct check:
clause 8's mode-invariance ("by construction") and clauses 9/10 (artefacts referenced but not
asserted). This slice closes both.

1. **Clause 8 — disclosure tiers are mode-invariant, proven on the live DOM.**
   `v00e.disclosure_tiers_are_mode_invariant` snapshots the T0/T1/T2 fact-key sets of all five
   routes in EOD, Live and Weekend modes and requires them identical. No mode chrome may leak a
   `data-fact`.
2. **Clauses 9/10 — artefact existence asserted.** The harness now reads
   `V00E_HONEST_STATE_CONTRACT_2026-09-19.md` and asserts the licence-disclosure section
   (game-design-skills-bundle / PolyForm Noncommercial / no code-assets-text copied) and the
   matched-session playtest protocol (counterbalanced, task time vs decision error, directional
   conclusions only) exist with their required elements: `v00e.licence_disclosure_artefact_present`,
   `v00e.playtest_protocol_frozen`.

Verification: `node tools/verify_rts_game.cjs` → exit 0, `checks: 141, failed: 0`;
`node tools/verify_rts_states.cjs` → 8/8 PASS, page errors 0. Data untouched.

Limitations: the tier snapshot reads each route's rendered DOM; routes not visited in a mode
retain their last-rendered fact nodes — the check proves no mode-driven fact-key divergence in
the renderers, which are the only fact emitters. The playtest protocol remains frozen-but-
unexecuted: measuring a human's decision error is not a harness task.

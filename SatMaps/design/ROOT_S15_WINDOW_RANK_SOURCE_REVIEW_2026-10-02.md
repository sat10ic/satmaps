# S15 cross-window rank source review — bounded, runtime pending

Attribution-ID: attr-satmaps-root-s15-window-rank-source-review-20261002-001

Certain: the same executor is implementing S15 after recording bounded S14f acceptance. This review does not accept S15 or close the visual guide or graph.

## Scope reconciliation

The consolidated specification requests current-session theme ranks across 1D/5D/1M/3M. Existing `medianRel1d`, `medianRel5d`, `medianRel20d`, and `medianRel63d` permit a separately labelled cross-sectional display vector. The 20/63-session windows are approximate month/quarter labels, not calendar months or historical rank movement. Per-window observed-member coverage, same-grain eligible-theme counts and competition ties must be explicit. No legacy rank/state/delta/order input changes are authorized.

DEC-038/039/040 additionally require dated RS63 history with current-source provenance, exact-byte malformed-source quarantine, missing-session gaps, legacy-unverified raw points and no fabricated persistence. That requirement survives this extra vector; current graph prose alone must not replace it. PC-only scope supersedes historical mobile clauses. Root sent this acceptance carry-forward to the executor before recording.

## Findings and corrections verified in source

1. The initial rank helper appended four entries onto existing `windowRanks`; its repeat test cleared the vector first. Root required replacement of the helper-owned output and a direct second invocation. The corrected test now invokes twice without clearing.
2. The initial tie fixture lacked a third eligible same-grain value. Root required an actual 1,1,3 competition-rank assertion; the fixture now includes it.
3. That fixture extension exposed a positional test bug: selecting `rows[-1]` chose the new eligible row rather than malformed D. Root independently ran the suite and preserved the observed failure: `AssertionError: 3 is not None`; three passed, one failed. Executor corrected the selection.
4. The first coverage implementation changed the existing market benchmark's median to use finite-only values. Root required retaining the original non-None benchmark calculation and deriving finite rank-only coverage separately. Current builder lines6814–6819 explicitly preserve the legacy calculation and separate the metadata. Root also required finite 5D member counts rather than `len(rel_5d_vals)`; current source independently filters the compounded member values without replacing the existing median.

## Independent evidence

Standard `python -m unittest tools.test_theme_window_ranks -v` failed before loading tests with `ModuleNotFoundError: No module named 'tools'` in this host runtime. Root used the explicit repository import path:

```text
python -c "import sys, unittest; sys.path.insert(0, '.'); suite=unittest.defaultTestLoader.loadTestsFromName('tools.test_theme_window_ranks'); result=unittest.TextTestRunner(verbosity=2).run(suite); sys.exit(not result.wasSuccessful())"
```

After corrections, root reran four tests: all four pass. They cover competition ties/grain/eligible denominator, malformed values, legacy-input/order preservation and direct repeat assignment. This is helper evidence, not built-payload or browser evidence.

Root independently extracted the unchanged Fix6 embedded DATA without executing product code. Current2026-10-01 Iron & Steel Products rank is51 and Sugar rank30; their current history point has185 observed/expected names and complete current coverage. 24/25Sep are exact-source quarantined gaps;28/30Sep missing snapshots are gaps; other legacy points retain unverified coverage and no universe/quartile certification. This source inventory is not a new cold-browser acceptance of S15.

## Remaining acceptance

Review emitted vectors against an independent numeric oracle, per-window coverage and existing-field/order parity on the new immutable cold build. Exercise actual Theme drawer and Explore view controls, focus/highlight, member/back/Escape, and inspect desktop/laptop Day/Night screenshots. Retain dated-history and missing-source disclosures. No additional writer, build or browser was launched by root during this source review. Source and browser review skills influenced boundary checks and the explicit separation of unit proof from runtime proof.

Risks: S15 runtime remains unverified; legacy benchmark defects remain legacy debt, not silently repaired; relative-window ranks are observed descriptive data, not validated edge. Model: exact-model-unavailable; host Codex desktop; identity_basis unknown, following prior host inspection.

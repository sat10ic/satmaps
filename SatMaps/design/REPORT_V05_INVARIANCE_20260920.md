# V05 invariance fixtures — report (2026-09-20)

Attribution-ID: attr-satmaps-v05-invariance-fixtures-20260920-111

`tools/v05_invariance_fixtures.py` proves V05 clause 2's build-time invariance set on temp
copies (real inputs untouched):

- **Future-input invariance**: a synthetic regime row dated 2026-10-01 added to the store
  changes nothing in the built payload. First run FAILED — the future row leaked into
  `regime_series`; fixed in the builder (availability-time filter: regime rows dated after
  the frozen session are excluded, ISO string compare). Real payload unchanged: the store's
  last regime row is the frozen session itself (129 rows, max 2026-09-18).
- **Delisting**: removing a cohort symbol from the frozen input builds cleanly with 31 units
  and the symbol renders nowhere.
- **Taxonomy change**: renaming an industry re-labels; counts and per-symbol values are
  unchanged.

Emitted `design/data/v05_invariance_report.json`. Wire-up miss during bring-up
(`fixtureBanner` not injected into the chrome module) was caught by the boot probe and fixed
before commit. Also made the live-watch harness check roster-agnostic (attr -097's
trigger-distance roster changed the acted card; the stale VIJIFIN hardcode was removed).

## Verification

- `py tools/v05_invariance_fixtures.py` → exit 0; all three fixtures hold
- `node tools/verify_rts_game.cjs` → exit 0; `checks: 154, failed: 0`
- `node tools/verify_rts_states.cjs` → 8/8 PASS, page errors 0
- `node tools/semantic_fingerprint.cjs --check design/V04_SEMANTIC_BASELINE.json` →
  SEMANTICALLY IDENTICAL

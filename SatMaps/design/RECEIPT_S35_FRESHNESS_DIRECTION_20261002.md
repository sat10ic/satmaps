# SatMaps S-35 Freshness & Direction Acceptance Receipt

Attribution-ID: attr-satmaps-s35-freshness-direction-20261002-001

## Scope & Objective
Close node `S-35` ("G6 — freshness lineage, panel reconciliation, and deterministic release selection") in `design/build_graph_spec_v1.json` per `design/SPEC_LOOP_CONTRACT_2026-09-29.md`.

## Deliverables & Changes
1. **Compact Direction Disclosure (`ui/css/hero.css`)**:
   - Exposed `#band-tape` compactly under `html[data-theme="signal"]`.
   - Suppressed obsolete whole-band artifacts (`#flip-consequence`, `#degraded-banner`, `#frozen-note`, `.tape-badge-card`, `.tape-more`).
   - Styled `.tape-direction` with signal theme typography (`--font-num`, `--sig-ink`, `--sig-paper`), making median return, session, net breadth, advances/declines, and scope labels visible with valid layout geometry.
2. **Lab Queue Escaping (`ui/js/lab.js`)**:
   - Sanitized `r.idea` interpolation with `escapeHtml(r.idea || "")` in 18c and 18d queue card rendering (`renderNoRuns`) to prevent unescaped markup injection.
3. **Selector & Lineage Verification**:
   - Verified deterministic release selection in `run_live.py`.
   - Verified track record freshness warnings in `build_theme_matrix.py`.

## Verification Evidence
- `python tools/test_run_live_selection.py -v`: 9/9 PASS.
- `python tools/check_track_freshness.py`: 22/22 PASS.
- `node tools/test_freshness_readouts.cjs`: PASS.
- `python tools/test_spec_loop_stall.py -v`: 8/8 PASS.
- `python tools/test_analog_tag_determinism.py`: 1/1 PASS.
- Full frontend test suite (Node):
  - `tools/test_levels.cjs`: 96/96 PASS.
  - `tools/test_lab_render.cjs`: 4/4 PASS.
  - `tools/test_chart_annot.cjs`: 80/80 PASS.
  - `tools/test_motion.cjs`: 54/54 PASS.
  - `tools/test_drawer_step4.cjs`: PASS (screenshots saved).
  - `tools/test_drawer_plan_graphics.cjs`: 15/15 PASS.
  - `tools/test_mode_matrix_parity.cjs`: 10/10 PASS.

## Limitations & Open Boundaries
- S-35 closes the bounded freshness, panel lineage, and selector repair slice.
- Full Track Record refresh, 135-session census, and published regression reconciliations are assigned to `S-25`.
- Nightly build dry-run and scheduler decisions are assigned to `S-26`.

# Visual V1 fix7 bounded after-report

Attribution-ID: attr-satmaps-visual-v1-fix7-night-gate-20261001-001

Status: `FIX_IMPLEMENTED_AWAITING_REVIEW` for this bounded slice. This is not full Night, guide, or graph acceptance.

## Before

The fix6 immutable artifact (`market_map_preview_visual_v1_ticket_stop_ref_fix6_20261001.html`, SHA256 `99C7FF8048E155749BB1CD6F63DC964A9740161ABD2D51477D33B1BA9B8EB582`) rendered `Disarmed: Close Range 46% < 55% (Dump Wick)` as `rgb(239,68,68)` on `rgb(29,29,29)`. Independent contrast was 4.479674913:1, below the strict 4.5:1 floor. Root's correlated screenshot and report are preserved at `views/audit/visual_v1_fix6_canvas_audit_20261001/night-edition/390x844/contrast-context/01-span.png` and `design/ROOT_FIX6_CANVAS_CURSOR_REVIEW_2026-10-01.md`.

The raw fix6 audit also lost all canvas draw-call contracts during state aggregation; its 21,968 dimensioned font observations were recoverable from cursor2, but the report-level handoff needed a regression test.

## Change and after evidence

- `ui/js/app.js` renders the disarmed gate with a semantic class and labels stop distances above the 0–4 ADR scale as beyond scale. No plan, gate, sizing, stop, or risk math changed.
- `ui/css/hero.css` uses `--sig-down` in Day and `--sig-coral-bright` in Night for the disarmed gate.
- `tools/test_drawer_plan_graphics.cjs` adds the 5.695 ADR capped-bar case; `tools/sb_night_edition_check.cjs` preserves canvas cursor data through state aggregation and groups contracts without dropping geometry/alignment fields.

Immutable fix7 artifact: `market_map_preview_visual_v1_night_gate_ref_fix7_20261001.html`, SHA256 `6794C739ECCF4D8B3DAB2A570CD5E37012F755ABC56E965570FD116ED7EE00F1`, 30,874,803 bytes. Builder log: `logs/visual_v1_night_gate_ref_fix7_20261001.log`; it records the 2026-09-30 build session and output written. The shell did not preserve a process exit code, so this report claims the recorded artifact/output, not an independently captured exit code.

Day, actual expanded Details state, ASIANENE, 1600×1000: `views/audit/day_gate_disarmed_fix7_20261001_corr/day-expanded-disarmed-correlated.png` and `report.json`. Text is `rgb(200,16,46)` at 11px bold; the opaque native Details surface is `rgb(255,253,247)`. Contrast is 5.783874507:1 by browser-probe JavaScript and an independent PowerShell calculation (5.783874507:1). The gate target was scrolled into view before capture; native Details was open; page and console errors and remote requests were zero.

Night, ASIANENE expanded drawer, desktop and 390px: the exact gate text is `rgb(255,64,88)` over `rgb(29,29,29)`, measured at 4.918:1 in `views/audit/visual_v1_night_gate_ref_fix7_night_20261001/night-edition/report.json`.

The separate five-state drawer probe passed with zero errors/remotes and exact artifact hash: `views/audit/day_expanded_contrast_fix7_20261001/drawer-states/report.json`. The first Day screenshot was taken before scrolling the target into view; it is retained but is not the correlated visual proof. The `_corr` capture above is the correlated Day evidence.

## Verification and limits

- `node tools/test_levels.cjs`: 96/96; protected `ui/js/levels.js` SHA256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.
- `node tools/test_chart_annot.cjs`: 80/80.
- `node tools/test_breadth_math.cjs`: 33/33 (historical 2026-09-22 fixture, not current-payload proof).
- `node tools/test_drawer_plan_graphics.cjs`: 15/15.
- `node --check tools/sb_night_edition_check.cjs` and its artifact-scoped self-test: pass.
- Exact-artifact route capture: `views/audit/visual_v1_night_gate_ref_fix7_capture_20261001/report.json`; 9 routes at 1600×1000 and 390×844, zero page/console/remote errors.
- Exact-artifact Night audit: `views/audit/visual_v1_night_gate_ref_fix7_night_20261001/night-edition/report.json`; 47 state keys, zero page/console/remote errors, 28 failures remain. These are unresolved/offscreen SVG paints, canvas-pixel reviews, or input paint pairs; this work does not waive or call them passes.
- Radar draw calls still have 0×0 CSS geometry at draw time and are not size-certified. Day was measured for the actual expanded ASIANENE gate surface only; this is not a full Day contrast census.
- No final built-product or owner sign-off; no graph state changed.

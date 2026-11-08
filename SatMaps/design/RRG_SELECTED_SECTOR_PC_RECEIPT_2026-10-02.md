# RRG selected-sector desktop slice

Attribution-ID: attr-satmaps-rrg-selected-sector-pc-20261002-001

## Result

Added a native sector-table selection control. Selecting a sector highlights its current plotted tail and endpoint with the existing semantic blue token; the button exposes its pressed state, supports keyboard activation, and keeps focus after repaint. Sector order, raw values, row values, quadrants, and legend identity colors remain unchanged.

## Source and artifact

- Source: `ui/js/app.js`, `ui/css/app.css`.
- Tests and browser probe: `tools/test_rrg_paint_contract.cjs`, `tools/sb_rrg_play_check.cjs`.
- Artifact: `market_map_preview_visual_v1_rrg_select_pc_20261002.html`.
- Artifact SHA-256: `93668047C4A6CB3AE6F049D9F16411548E37287F0AA21FEF4E60E871B1CF856F`; 30,885,213 bytes.
- Build log: `design/build_rrg_select_pc_20261002.log`. Python 3.12.10, `build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_01102026.csv --no-history`; exit 0. Source CSV yields the latest available payload session 2026-10-01: 2,934 traded, 2,553 mapped, 348 ETFs, 33 unclassified.

## Verification

- `node --check ui/js/app.js` and `node --check tools/sb_rrg_play_check.cjs`: pass.
- `node tools/test_rrg_paint_contract.cjs`: pass; selected and unselected path colors, selected endpoint, accessible pressed states, valid/invalid selection, existing Day/Night paint, and tail/arrow invariants checked.
- `node tools/test_rrg_playback_controller.cjs`: pass; strict point/sector inputs, history depth, reduced motion, route-away, hidden document, and unit-level offscreen cancellation checked.
- `tools/sb_rrg_play_check.cjs`: 4/4 actual browser cases pass at desktop 1600×1000 and laptop 1280×800, Day and Night. Real pointer selection and keyboard Enter selection changed `aria-pressed`, moved focus to the selected button, and repainted the chart. Playback still passed; console errors, page errors, and remote requests: zero. Full report: `views/audit/visual_v1_rrg_select_pc_20261002/report.json`.
- Selected-sector captures: `views/audit/visual_v1_rrg_select_pc_20261002/desktop-1600x1000-day-selected-pointer.png` and `views/audit/visual_v1_rrg_select_pc_20261002/desktop-1600x1000-day-selected-keyboard.png`.
- Protected `ui/js/levels.js` SHA-256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

## Limits

This is a bounded Step 12 visual/interaction slice, not full guide acceptance. PC/laptop only per owner scope. Browser offscreen cancellation remains NOT EXERCISED because the chart still intersects the viewport at maximum scroll; unit fixture covers that branch. No broad payload-parity, Night census, financial-math, or graph-completion claim is made. Builder warnings and earlier immutable failure reports remain preserved in their original logs/directories.

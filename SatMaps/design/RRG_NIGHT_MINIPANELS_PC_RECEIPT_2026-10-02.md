# RRG Night mini-panel contrast correction

Attribution-ID: attr-satmaps-rrg-night-minipanels-pc-20261002-001

## Result

Fixed a visible Night-edition contrast defect in the RRG small multiples. The RRG cards retained cream backgrounds in Night while endpoint labels used pale Night ink. Night small multiples now use the existing dark `--sig-paper` surface with matching `--sig-ink` borders and captions; endpoint labels use the same semantic ink. Day styling is unchanged. No RRG values, sectors, ranking, or playback data changed in this correction.

## Source and artifact

- Changed source: `ui/css/hero.css` and `tools/test_rrg_paint_contract.cjs`.
- Builder: `python build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_01102026.csv --out market_map_preview_visual_v1_rrg_night_panels_pc_20261002.html --no-history`; exit 0. `python --version` reports Python 3.12.10. Build session is 2026-10-01: 2,934 traded, 2,553 mapped, 348 ETFs, 33 unclassified.
- Build log: `design/build_rrg_night_panels_pc_20261002.log`.
- Artifact: `market_map_preview_visual_v1_rrg_night_panels_pc_20261002.html`, 30,885,810 bytes.
- Artifact SHA-256: `AEFCC59EBA817FEB4BF9BC3D203E97CC9C3FE3F915D7E050015FE4F7619400D7`.

## Verification

- `node tools/test_rrg_paint_contract.cjs`: pass (Day/Night RRG canvas and mini-panel contracts).
- `node tools/test_rrg_playback_controller.cjs`: pass (available-history depth, malformed input guards, route-away, hidden-document, reduced-motion and unit offscreen branch).
- Exact-artifact browser probe: `tools/sb_rrg_play_check.cjs market_map_preview_visual_v1_rrg_night_panels_pc_20261002.html views/audit/visual_v1_rrg_night_panels_pc_20261002`.
- Four of four actual browser cases passed: desktop 1600×1000 and laptop 1280×800, Day and Night. Each retained 12 sectors in table and small multiples; no console/page errors or remote requests. Pointer and keyboard selection, chart visibility, playback milestones, reduced-motion completion, and route-away static restoration passed.
- Directly viewed the Day and Night small-multiples screenshots. Night panels are dark and their endpoint values/captions are visibly legible. Full captures and JSON report are in `views/audit/visual_v1_rrg_night_panels_pc_20261002/`.
- Protected `ui/js/levels.js` SHA-256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

## Limits

This closes only the measured RRG mini-panel contrast defect for desktop/laptop Day and Night. The browser route's tall RRG chart remains intersecting the viewport at maximum document scroll, so the browser offscreen-cancellation event was not exercised; only its unit fixture passed. The artifact build emitted existing stale Track Record and IPO source warnings. No full Night census, whole-guide acceptance, full payload-parity claim, or graph completion is made. Earlier red artifact and screenshot reports remain preserved.

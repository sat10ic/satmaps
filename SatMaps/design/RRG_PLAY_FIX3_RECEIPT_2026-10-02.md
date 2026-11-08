# RRG Play fix3 receipt

Attribution-ID: attr-satmaps-rrg-play-fix3-20261002-001
Attribution-ID: attr-satmaps-rrg-heading-arrow-test-20261002-001

## Result

The cold-built artifact includes a shared strict validator for RRG points/sectors. Playback frame count and the painter now use the same validator; null, blank, missing, and non-finite coordinates cannot be coerced into synthetic points. The RRG Play probe now navigates through the visible More menu rather than waiting for a legacy relocated button. A real More → Today transition verifies route-away cancellation.

## Source and artifact

- Product source: `ui/js/app.js`, `ui/html/shell.html`, `ui/css/app.css`.
- Tests/probe: `tools/test_rrg_playback_controller.cjs`, `tools/test_rrg_paint_contract.cjs`, `tools/sb_rrg_play_check.cjs`.
- Artifact: `market_map_preview_visual_v1_rrg_play_pc_fix3_20261002.html`.
- Artifact SHA-256: `72C862227E316BE1839E73E800D5774E6F302F1F4A8DB00D04326B1F43982C84`; 30,883,174 bytes.
- Build log: `design/build_rrg_play_pc_fix3_retry1_20261002.log`; Python 3.12.10 at `C:\Users\satta\AppData\Local\Programs\Python\PortablePython312\python.exe`, input `..\data\bhavcopy\sec_bhavdata_full_01102026.csv`, `--no-history`; build exit 0. The payload session is 2026-10-01; it is the latest CSV currently present, not an October 2 session.

## Verification

- `node --check ui/js/app.js` and `node --check tools/sb_rrg_play_check.cjs`: pass.
- `node tools/test_rrg_playback_controller.cjs`: pass, including invalid point/sector, actual frame count, reduced motion, route exit, hidden document and offscreen controller fixtures.
- `node tools/test_rrg_paint_contract.cjs`: pass for Day/Night paint, static default, dated depth, missing history and invalid coordinates.
- Heading-arrow regression also passes: the full tail’s arrow tip points forward along its last segment, while the one-point reveal has no arrow.
- `tools/sb_rrg_play_check.cjs` cold run: 4/4 Day/Night cases at desktop 1600×1000 and laptop 1280×800; each showed 10 valid sessions and 12 table rows, completed playback, reduced-motion snap and real route-away stop; zero console/page errors or remote requests. Report: `views/audit/visual_v1_rrg_play_pc_fix3_20261002/report.json`.
- `ui/js/levels.js` remains unchanged; SHA-256 `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

## Limits and retained failures

Browser offscreen cancellation was not exercised: at maximum page scroll the RRG canvas still intersects the viewport. The offscreen branch is covered by a controller fixture only. No claim is made for the full visual guide, complete Night contrast census, or original build graph. Earlier failed probes remain immutable under `views/audit/visual_v1_rrg_play_pc_fix2_retry2_20261002` through `retry4`; the retry reports identify the obsolete nav selector and the impossible fully-offscreen geometry. The failed first build command log `design/build_rrg_play_pc_fix3_20261002.log` is also preserved; it invoked a nonexistent `tools/build_theme_matrix.py`, before the corrected root-level script ran.

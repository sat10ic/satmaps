# Track cold-boot hydration fix4 — 2026-10-01

Attribution-ID: attr-satmaps-track-boot-fix4-20261001-001

## Before

The fix3 artifact had a populated embedded Track payload (`schema=3`, 131 days, session end `2026-09-22`) but a cold reload directly into saved Record/Track left the cache idle and the table header-only. A normal click into Track worked. Root traced this to `renderBootScreen()` running before lexical `TRACK_CACHE` / `TRACK_UI` initialization; the boot catch hid the temporal-dead-zone exception. The fix3 failure receipt is retained at `views/audit/visual_v1_fix3_track_boot_20261001/track-boot/report.json`.

## Change and evidence

Moved the boot render invocation to the module tail, after Track cache/UI initialization and other boot dependencies. No Track data, ranking, or financial calculations changed.

- Immutable artifact: `market_map_preview_visual_v1_track_boot_fix4_20261001.html`, SHA256 `555047AF212253477AFCDED82C8E3D2D9B90D9512050A0BDD547E6D5544060F1`; built successfully from the 2026-09-30 source session. Build log: `logs/visual_track_boot_fix4_20261001.log`.
- Cold Track check: ordinary visible navigation and persisted cold reload both reached cache `ok`, decoded 131 days through `2026-09-22`, displayed 209 rows, and showed the same dated headline/freshness. Errors: 0; remote requests: 0. Receipt and screenshots: `views/audit/visual_v1_fix4_track_boot_20261001/track-boot/report.json`.
- Root independently decoded the embedded record payload: 209 rows partition as 33 EP, 18 IPO, 151 PULLBACK, 7 SQUEEZE; all 1,254 forward cells remain open. This is a source-payload oracle, not a claim that open outcomes are returns of zero.
- Strengthened cold navigation/reload matrix: 12/12 passed (four desktop routes immediate/settled and four 390px immediate routes), zero errors. Receipt/screens: `views/audit/visual_v1_primary_route_matrix_fix4_20261001/report.json`.
- Protected `ui/js/levels.js` was not edited.

## Status and limits

Status: `FIX_IMPLEMENTED_AWAITING_REVIEW`. These checks cover Track cold hydration and route shell only. Full Night contrast/canvas/SVG census, remaining visual guide items, and graph acceptance remain open. Root's independent fix4 browser review is pending. Known payload/build metadata and analog setup-list-order variation remain disclosed in root's immutable payload comparison; no broad payload-parity claim is made.

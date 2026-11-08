# DEC044 PC/laptop-only cleanup

Attribution-ID: attr-satmaps-pc-only-cleanup-20261002-001

## Decision applied

DEC044 cancels DEC043 and supersedes mobile/tablet-only implementation and acceptance. This cleanup removes the DEC043 numbered Flow key, its mobile label switch, mobile-only styles and unit assertions, and mobile execution paths from the active mixed viewport runners. Shared Flow rendering, full sector-name accessibility metadata, general responsive sizing, desktop interactions, and historical audit evidence remain intact.

## Source and runner changes

- `ui/js/breadth_flow.js`: removed the numbered key DOM, lifecycle update, and width-based numeric label branch. Existing full-name sector labels and the canvas accessible name remain.
- `ui/css/app.css`: removed only the sector-key rules.
- `tools/breadth_flow_test.cjs`: removed the DEC043 mobile-key test section; desktop Flow and accessible-name assertions remain.
- `tools/sb_flow_flags_check.cjs`: removed mobile key assertions and now captures desktop 1600×1000 and laptop 1280×800.
- Active mixed runners now exclude phone/tablet viewports: `sb_night_edition_check.cjs`, `sb_night_family_probe.cjs`, `sb_theme_member_access_check.cjs`, `sb_theme_scope_check.cjs`, `sb_radar_canvas_identity_check.cjs`, `lab_render_check.cjs`, `sb_capture_supplement.cjs`, `sb_move_labels_check.cjs`, `sb_primary_route_diagnose.cjs`, and `sb_verify_css.cjs`.
- Deleted the mobile-only `tools/sb_mobile_rail_check.cjs` runner. Its prior evidence was not deleted.

## Verification

- `node tools/breadth_flow_test.cjs`: 180 passed, 0 failed.
- `node --check`: all 11 retained active browser runners passed syntax checks.
- Targeted source scan of changed Flow files/runners: no mobile, tablet, 390/844, numbered-key, or `bf-sector-key` references remain.
- Desktop/laptop compatibility capture on the preserved pre-cleanup artifact `market_map_preview_visual_v1_flow_mobile_key_20261001.html` (SHA256 `76579B3B6D5AA611F1EDBFDD71E5B4B05D2BDF8480CC385BB6C291AC1B3EF4DD`): 4 captures, 16/16 checks, 0 failures, 0 page errors, 0 console errors, 0 remote requests. Receipt: `views/audit/visual_v1_pc_cleanup_20261002/flow-flags/report.json`.

## Limitations and preserved history

The browser capture used the immutable pre-cleanup artifact; it demonstrates desktop/laptop compatibility only and does not prove that the mobile branch is absent from a built artifact. No cleanup-only rebuild was started; the source removals will be included in the next coherent desktop build, where artifact absence can be checked. No mobile viewport was opened or tested. The old artifact, screenshots, failed/retry reports, DEC043 record, and prior work-log entries remain unchanged as historical evidence. Mobile-only graph criteria are owner-superseded/N/A under DEC044, not marked DONE by this cleanup. The broader visual guide and original build graph remain open.

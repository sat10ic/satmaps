# S-14f effects Fix5 report

Attribution-ID: attr-satmaps-executor-s14f-effects-fix5-20261002-001

Scope: PC/laptop S-14f E10/E11/E12 correction and measurement packet. S-14f remains RUNNING; this report does not close the visual guide or the graph node.

## Fix and immutable artifact

- `ui/js/heatmap.js` narrows rows copied into the asynchronous paint snapshot while retaining every field read by current map painters, including `adr20` and `adtvCr` used by tier-D tiles.
- `tools/heatmap_test.cjs` now checks the projection fields and exercises the tier-D painter for ADR and turnover text. No rank, source values, layout geometry, sizing math, or financial logic changed.
- `tools/_s14f_effects_check.cjs` adds a diagnostic-only `--profile-stage` switch, real Flow hover/bus observation helpers, visible More-menu navigation for Flow, and `report_partial.json` persistence on unexpected failures. The Flow interaction additions have not yet been exercised in a browser after the navigation fix.
- Builder: Python 3.12.10 at `C:/Users/satta/AppData/Local/Programs/Python/PortablePython312/python.exe`; source `../data/bhavcopy/sec_bhavdata_full_01102026.csv`, `--no-history`; output `market_map_preview_visual_v1_s14f_effects_fix5_pc_20261002.html`. Builder completed for content session 2026-10-01: 2,934 traded, 2,553 mapped, 348 ETFs, 33 unclassified.
- Immutable artifact: 30,914,267 bytes; SHA-256 `6AB6C9AD387B77DFAF35E8A9A290890CBB0787BDD74A5987F616ED0827DD83EC`.
- Protected `ui/js/levels.js` SHA-256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

## Cause and performance evidence

Fix4 failed the guide’s existing `<16 ms/frame` target. Clean executor captures on the same current dataset changed as follows:

| Viewport | Fix4 setup / max aggregate frame | Fix5 setup / max aggregate frame |
|---|---:|---:|
| 1600 px | 25.6 ms / 41.8 ms | 3.2 ms / 11.1 ms |
| 1280 px | 30.0 ms / 43.3 ms | 2.8 ms / 9.9 ms |

Receipts: `views/audit/spec_s14f/fix4_clean1600_comparison_20261002/report_after.json`, `fix4_clean1280_comparison_20261002/report_after.json`, `fix5_clean1600_20261002/report_after.json`, and `fix5_clean1280_20261002/report_after.json`.

Profiling-only evidence attributes a material part of Fix4 setup cost to projecting 1,348 leaves (`inst.leaves.map` measured 24.4 ms under instrumentation); computed-style reads were at most 0.2 ms in those samples. Profiling wrappers add overhead, so those times are attribution diagnostics, not acceptance timings. The clean before/after setup and same-frame measurements do meet the performance target on the two tested widths; the exact share of the improvement attributable to projection versus other setup work is not isolated.

Earlier Fix4 performance failures and instrumented/profile runs remain preserved. Correcting the projection does not erase those receipts. A Fix3 report said there was no explicit frame budget; that statement is superseded: guide §15 specifies `<16 ms per frame`.

## Checks and remaining limits

- `node --check tools/_s14f_effects_check.cjs` and `node --check ui/js/heatmap.js`: pass.
- `node tools/heatmap_test.cjs`: 131/131 pass, including the tier-D ADR/turnover paint check.
- `node tools/breadth_flow_test.cjs`: 184/184 pass.
- `node tools/test_cross_highlight_bus.cjs`: 16 assertions pass.
- `node tools/test_masthead_ticker_visibility.cjs`: pass.
- Prior clean Fix5 E11 runs recorded zero browser/console errors and zero remote requests. Those runs predate the new Flow routing/harness-failure persistence change.
- Root’s latest rerun stopped before Map/performance because the old Flow locator was not visible (`#satmaps-view-nav button[data-view="bubbles"]:visible`, timeout at 30 seconds); it produced only ticker/partial screenshots and no final JSON. This is a harness route-precondition failure, not evidence of an E11 regression. The harness now follows the real More menu via visible user clicks; rerun is pending.
- E10 native hidden-document transition remains unexercised in headless Chromium; source handler coverage is not browser proof.
- E12 actual Flow-to-other-surface cross-highlight interaction is pending the fresh browser rerun. No S-14f acceptance or graph status change is claimed.
- The existing tier-D hardcoded money-line/comment inconsistency remains an engine review item; this presentation slice did not alter its formula.

## Identity and evidence limits

Host environment and system prompt were checked; no exact backend model identifier is exposed here. Record model as `exact-model-unavailable`, identity basis `unknown` rather than infer one from the executor lane name. Desktop browser review is currently running under root’s browser lease; no browser was launched by this report update.

## Fix6 follow-up — measured Flow tooltip and completed Map generation

Attribution-ID: attr-satmaps-executor-s14f-effects-fix6-20261002-001

Certain: The stale Fix5 harness note above is superseded for Flow route navigation and Map wait behavior by this follow-up. The More-menu Flow path now uses visible pointer clicks. The Map harness distinguishes a complete flat paint (whose shade tile/dot counts are correctly zero) from a complete halftone paint; it records final state on timeout and requires current-generation completion, idle job, and no pending repaint before collecting the performance sample. An early diagnostic failure at `views/audit/spec_s14f/fix5_diagnostic_1600_20261002/report_partial.json` is preserved; it exposed the invalid flat-mode nonzero-count requirement. A later pre-CSS-fix run is preserved at `views/audit/spec_s14f/fix5_flowtooltip_red_1600_20261002/report_after.json`.

The same pre-fix artifact’s actual Flow hover measured 1.136:1 for dark primary text, 2.848:1 for muted labels, and 2.456:1 for blue period labels on a composited dark panel. The signal theme now gives the tooltip the existing semantic paper/ink surface; no renderer data, ranking, or trade rules changed. The browser probe measures actual hovered Flow text and the panel/background chain, including Day and Night surfaces.

Fix6 artifact: `market_map_preview_visual_v1_s14f_effects_fix6_pc_20261002.html`, 30,914,411 bytes, SHA-256 `65415FA21D087D24EF39A5C000F473EE3B9A84DE0DA43788DE0F6EC77FD7D6E5`. It was built with Python 3.12.10 from `../data/bhavcopy/sec_bhavdata_full_01102026.csv`, `--no-history`; embedded session is 2026-10-01, 2,934 traded / 2,553 mapped / 348 ETFs / 33 unclassified. Input CSV SHA-256: `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336`. Build log: `design/build_s14f_effects_fix6_pc_20261002.log`.

Cold desktop/laptop evidence is in `views/audit/spec_s14f/fix6_day_night_1600_20261002/` and `views/audit/spec_s14f/fix6_day_night_1280_20261002/`. Each run recorded 34/35 checks, with zero console/page errors and zero remote requests. The sole unverified check is the natural `document.hidden` transition, which headless Chromium did not exercise; it is not marked passed. Real Day/Night Flow hover tooltips and Map complete-paint toggle/reload parity passed at both widths. There were 21 measured tooltip text runs per edition and width; minimum ratios were 5.69:1 Day and 8.84:1 Night. The complete Map paints were 425 tiles / 16,910 dots at 1600 and 352 / 12,024 at 1280. Executor-measured same-frame aggregate maxima were 10.3 ms and 11.3 ms (p95 9.7 ms at both); root’s separate run is recorded in `design/ROOT_S14F_FIX6_ACCEPTANCE_2026-10-02.md`. These are sampled paint-callback measurements, not a claim of global compositor 60fps.

Fix5→Fix6 payload comparison: `rows`, `etfRows`, `themes`, `breadth`, `regime`, `ipoRadar`, `trackRecord`, and `replay` are unchanged. Candle buffers differ as compressed bytes but decode identically (6,552,700 bytes; SHA-256 `b3414168dead79d2458fbcbe0d6f3693118d9b9378aa5ec3b5e4cb3c769c01d6`). `ipoIdentity` differs only in `ingestedAt` (`2026-10-02T06:04:09` → `06:51:19`); its build log says `firstIngest False`. Analogs differ under five sub-industry keys: four setup-list ordering differences and one KREBSBIO index-2 membership difference (`[UNVERIFIED, BASE_ON_BASE]` → `[UNVERIFIED, HVC_RECLAIM]`). Do not claim complete analytics/payload parity. Existing cause at `build_theme_matrix.py:2724` is truncation of unordered set iteration (`list(tags & set(row.setups_list))[:2]`); carry this and the legacy tier-D hardcoded money-line issue into engine review, not this visual slice.

Verification: `node --check tools/_s14f_effects_check.cjs`, `node --check ui/js/heatmap.js`, `node tools/heatmap_test.cjs` (131/131), `node tools/breadth_flow_test.cjs` (184/184), `node tools/test_cross_highlight_bus.cjs` (16), and `node tools/test_masthead_ticker_visibility.cjs` all passed before Fix6 build. Protected `ui/js/levels.js` SHA-256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

Root bounded acceptance and DEC-053 are in `design/ROOT_S14F_FIX6_ACCEPTANCE_2026-10-02.md`; this does not close the full guide, native hidden-tab browser proof, analytics/build nondeterminism, engine debt, or original graph. Model signature: exact backend model unavailable after checking the system prompt and host environment; `exact-model-unavailable`, `identity_basis: unknown`, `host_tool: Codex desktop`.

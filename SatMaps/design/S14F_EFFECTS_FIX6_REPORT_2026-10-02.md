# S-14f E10/E11/E12 Fix6 executor report

Attribution-ID: attr-satmaps-executor-s14f-effects-fix6-final-20261002-001

## Result

Certain: The immutable Fix6 artifact is `market_map_preview_visual_v1_s14f_effects_fix6_pc_20261002.html` (SHA-256 `65415FA21D087D24EF39A5C000F473EE3B9A84DE0DA43788DE0F6EC77FD7D6E5`, 30,914,411 bytes). Its embedded session is 2026-10-01. It was built with Python 3.12.10 from `../data/bhavcopy/sec_bhavdata_full_01102026.csv`, using `--no-history`; the source CSV SHA-256 is `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336`. The build log is `design/build_s14f_effects_fix6_pc_20261002.log`.

## Verification

The cold desktop/laptop captures are `views/audit/spec_s14f/fix6_day_night_1600_20261002/report_after.json` and `views/audit/spec_s14f/fix6_day_night_1280_20261002/report_after.json`. Each records 34/35 checks, zero console/page errors, and zero remote requests. The only unverified check is the natural browser `document.hidden` transition; headless Chromium did not exercise it. This is not a pass.

The actual Flow hover tooltip was measured in Day and Night at both viewports: 21 text runs per case, with minimum contrast ratios of 5.69:1 in Day and 8.84:1 in Night. Screenshots: `views/audit/spec_s14f/fix6_day_night_1600_20261002/night_flow_tooltip_1600.png` and `views/audit/spec_s14f/fix6_day_night_1280_20261002/night_flow_tooltip_1280.png`.

The Map harness waited for a complete current-generation paint. Counts were 425 tiles / 16,910 dots at 1600 px and 352 / 12,024 at 1280 px. Executor-measured aggregate paint callback maxima were 10.3 ms and 11.3 ms, with p95 9.7 ms at both widths. These are sampled callback measurements, not a whole-compositor frame guarantee. The protected `ui/js/levels.js` hash remained `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

Source checks before the build: `node --check tools/_s14f_effects_check.cjs`; `node --check ui/js/heatmap.js`; `node tools/heatmap_test.cjs` (131/131); `node tools/breadth_flow_test.cjs` (184/184); `node tools/test_cross_highlight_bus.cjs` (16 assertions); and `node tools/test_masthead_ticker_visibility.cjs`.

## Payload comparison and limitations

Fix5→Fix6 `rows`, `etfRows`, `themes`, `breadth`, `regime`, `ipoRadar`, `trackRecord`, and `replay` are unchanged. Candle buffers differ as compressed bytes but decode identically (6,552,700 bytes; SHA-256 `b3414168dead79d2458fbcbe0d6f3693118d9b9378aa5ec3b5e4cb3c769c01d6`). `ipoIdentity` differs only in `ingestedAt` (`2026-10-02T06:04:09` → `06:51:19`); the log reports `firstIngest False`. Analogs differ under five sub-industry keys: four setup-list order changes and one KREBSBIO membership change at index 2 (`[UNVERIFIED, BASE_ON_BASE]` → `[UNVERIFIED, HVC_RECLAIM]`). Therefore this is not full payload parity. The unordered-set truncation at `build_theme_matrix.py:2724` and legacy tier-D money-line inconsistency remain engine-review debt; neither was changed here.

Root's immutable independent acceptance is in `design/ROOT_S14F_FIX6_ACCEPTANCE_2026-10-02.md` (DEC-053, Attribution-ID `attr-satmaps-root-fix6-effects-acceptance-20261002-001`). It accepts the bounded desktop/laptop scope and explicitly leaves natural hidden-tab behavior unverified. This report does not close the full visual guide, remaining engine/data work, or the original graph.

Model signature: `exact-model-unavailable`; host `Codex desktop`; identity basis `unknown`. The exact backend model identifier was not exposed by the system prompt or host environment.

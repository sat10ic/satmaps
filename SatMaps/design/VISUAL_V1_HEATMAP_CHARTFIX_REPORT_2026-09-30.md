# Visual V1 — Heatmap and chart-label correction

Attribution-ID: attr-satmaps-visual-v1-heatmap-chartfix-20260930-001

Status: implementation and focused source tests complete; fresh build complete; cold capture and state/canvas browser review running.

## Changes

- `ui/js/heatmap.js`: null-return tiles choose readable ink against their neutral fill, preserving the em-dash label; legend swatches sample the rounded value actually printed in the legend, using the same `colourFor` ramp as tiles.
- `ui/js/chart_tv.js`: R-rail labels keep 11px type and the full original price in the tooltip when the visible label must abbreviate.
- `ui/js/app.js`: card metadata labels theme median relative strength as `20D RS` and its tooltip names the 20-session basis. Value, scale and analytics are unchanged.
- `tools/heatmap_test.cjs`: independently checks the nine-stop fallback, canonical signal-theme token injection, legend label/color agreement across all eight windows, null tile labeling, viewport-derived canvas dimensions, hero-band geometry, hover restoration and current heatmap wiring.

## Verification

- `node tools/heatmap_test.cjs`: 111 passed, 0 failed.
- `node tools/test_chart_annot.cjs`: 78 checks, 0 failed, including refused/missing/layer-off plan-band cases and plot clipping.
- `node tools/breadth_flow_test.cjs`: 170 passed, 0 failed.
- `node --check ui/js/heatmap.js`, `ui/js/chart_tv.js`, `ui/js/app.js`: passed.
- Protected `ui/js/levels.js` hash remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

The revised heatmap harness corrects demonstrated expectation errors: the actual 900px viewport gives a 720px map; stratified tiles paint a 72%-height hero band; legend includes a note before the scale; the hover operation is a band, not a full-tile fill. The prior untracked test had no recorded pre-change run. Retrospective baseline extraction confirmed its bundled no-token ramp mapped neutral to green, but the old module lacks current test hooks, so that attempt is not a complete historical suite receipt.

## Build and visual review

Build exited 0 using `../data/bhavcopy/sec_bhavdata_full_29092026.csv` with `--no-history`. Artifact: `market_map_preview_visual_v1_heatmap_chartfix_20260930.html`, SHA256 `8C6EB77BD2DDCF662A705D1613DF0EF5ED11EEDF5ADA9B95F55F9B10613EB994`, 29,933,253 bytes. It contains 2,929 traded rows / 2,555 industry-mapped. Builder warnings remain: historical crosscheck files lack `CLOSE_PRICE`; `trackRecord` and `trackRecordGz` are stale since 2026-09-22; IPO listing source is stale behind build session; one issue/listing price is unavailable; these claims remain provisional. Main cold screenshots and report are being written to `views/audit/visual_v1_heatmap_chartfix_20260930/`; drawer state, canvas text contrast, price-gutter and root visual checks are pending.

This slice does not close the visual guide. It does not change risk/stop/target math, `levels.js`, rankings, filters, or gates. Canvas and screenshot acceptance remains unverified until root inspection.

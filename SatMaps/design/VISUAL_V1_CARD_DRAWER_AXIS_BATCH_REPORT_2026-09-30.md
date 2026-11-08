# Visual V1 — card metrics, setup disclosure, and drawer axes

Attribution-ID: attr-satmaps-visual-v1-card-drawer-axis-20260930-001

Status: source implementation and source regressions complete; fresh HTML build running as session 61908; component screenshot review pending.

## Before evidence

- Immutable reference build: `market_map_preview_visual_v1_heatmap_chartfix_20260930.html`, SHA256 `8C6EB77BD2DDCF662A705D1613DF0EF5ED11EEDF5ADA9B95F55F9B10613EB994`.
- Cold render/screens: `views/audit/visual_v1_heatmap_chartfix_20260930/1600x1000/` and `.../drawer.png`; root visually reviewed them.
- Root found mini-bars hollow because metric fills referenced missing `--sig-*` composite aliases. A CSS-only diagnostic render shows visible fills and three columns at `views/audit/visual_v1_card_mini_css_probe_20260930/1600x1000/today.png`; this is not a rebuilt product receipt.
- Root's real drawer probe at `views/audit/visual_v1_heatmap_chartfix_20260930/drawer-states/report.json` failed the hazard assertion for VENUSREM. Packed payload inspection established `hazards=[CIRCUIT_5PCT]`; drawer source had no matching branch. The prior probe also displayed duplicate gated sizing copy. Root found the custom Last tag overlapped native axis price labels; native axis has no DOM label nodes.

## Exact changes

- `ui/js/app.js`: separate RVOL label/value from turnover detail; gated sizing now says withheld without a computed zero-share amount; missing-plan state says unavailable even if an unrelated gate is closed. Drawer now renders source-backed `CIRCUIT_5PCT` and a generic escaped, non-interpretive line for other unrendered payload flags. Setup tags use readable display names in the drawer; historical family/regime outcome text is explicitly reference-only, not a validated edge. No data, rank, gate, or calculation changes.
- `ui/css/hero.css`: full-width three-column metric row; Activity score occupies the next line. Canonical signal aliases back metric fills. Chip labels wrap rather than ellipsize and remain at least 11px. Setup shortlist toolbar is paper/ink.
- `ui/css/app.css`: signal hazard text uses ink over a light semantic coral tint.
- `ui/js/chart_tv.js`: right price scale reserves a 112px minimum; Lightweight Charts' native labels start at the axis' inner edge, so they keep the inner 56px while custom tags occupy the outer lane. Tags too wide even after label fallback are omitted and counted. Tag rectangles expose the native-axis-lane boundary for assertions.
- `tools/test_chart_annot.cjs`: tests tag geometry, fallback of long labels, axis reserve, and plan-band clipping.
- `tools/sb_drawer_step5_check.cjs`: records candidate hazard tags, visible warning-container state, verifies withheld plans do not claim a computed zero-share position, and rejects tags extending into the native-axis lane.

## Verification

- `node --check ui/js/app.js`, `ui/js/heatmap.js`, `ui/js/chart_tv.js`: passed.
- `node tools/heatmap_test.cjs`: 111 passed, 0 failed.
- `node tools/test_chart_annot.cjs`: 80 checks, 0 failed.
- `node tools/test_levels.cjs`: 96 passed, 0 failed; protected source `ui/js/levels.js` remains unedited.
- `node tools/breadth_flow_test.cjs`: 170 passed, 0 failed.
- Fresh artifact `market_map_preview_visual_v1_card_drawer_axis_20260930.html` is building from the same 29Sep source. Its immutable hash/counts will be appended after successful exit. All source and screenshot improvements in this report remain awaiting cold capture and root's independent rendered review. The 8C drawer FAIL remains preserved; it is not reclassified as pass by source edits.

## Open limits

Canvas axis-label clearance is source/unit-tested but not yet screenshot-verified, especially for long prices and narrow charts. The 56px native-label reserve is a provisional geometry boundary; review crowded labels on the actual rendered artifact. Drawer warning contrast, ticker wrapping, size refusal, and reactor/metric fills need the fresh built capture. Root owns verification/status changes. No `levels.js`, math, filter, risk, target, ranking, or gate logic changed.

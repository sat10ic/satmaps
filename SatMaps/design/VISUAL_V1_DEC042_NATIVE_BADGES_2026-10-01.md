# DEC042 native-axis badge correction

Attribution-ID: attr-satmaps-night-native-badge-dec042-20261001-001

## Before

The immutable fix7 artifact (`market_map_preview_visual_v1_night_gate_ref_fix7_20261001.html`, SHA256 `6794C739ECCF4D8B3DAB2A570CD5E37012F755ABC56E965570FD116ED7EE00F1`) rendered native price-axis values in coral backgrounds. Correlated samples showed `471.85` in white on `rgb(255,64,88)` (3.427858:1) and `211.57K` in white on `rgb(255,77,106)` (3.220033:1), below the 4.5:1 target. Before crops and full source-families report: `views/audit/visual_v1_night_families_fix7_final_20261001/stock-1600-canvas-003.png`, `stock-390-canvas-003.png`, and `views/audit/visual_v1_night_families_fix7_final_20261001/report.json` (report SHA256 `8D1F7960B9483EE43F31E3F684E012DCB545C57B7E71036B32DA689CAE7C5053`).

## Change

DEC042 authorizes `CHART_INK` as the native last-value badge background for the candle and volume series only. `ui/js/chart_tv.js` now sets `priceLineColor: CHART_INK` on those two series. The chart constructor has no other visible native last-value badges: EMA10, EMA20, and AVWAP explicitly set `lastValueVisible: false`. Candlestick up/down fill, border and wick colors, volume data/colors, labels, custom tags, and chart calculations are unchanged.

The browser family probe now captures both Day and Night using the actual Settings toggle: `tools/sb_night_family_probe.cjs`. It is still a sampled evidence harness, not a general all-pixel Night certification.

## After

- Immutable Sept. 30 artifact: `market_map_preview_visual_v1_night_native_badges_dec042_20261001.html`; SHA256 `C14892A426A172E09D937DE5E24BED628B0C7583977006E17D25F4E2A06EAB4A`; 30,875,099 bytes.
- Exact-artifact capture: `views/audit/visual_v1_night_dec042_daynight_20261001/report.json`; SHA256 `7B7180E545209F8FCC545F5AFC44DD85CF396199950BAAA6DE1156615AFAFD92`; 28 states, zero harness failures, page errors, console errors, or remote requests.
- Day, desktop and 390px: `471.85` and `211.57K` remain present, painted white (`#fff`) on `#121212`; both labels are 11px. Crops: `stock-day-1600-canvas-003.png`, `stock-day-390-canvas-003.png` in that wave folder. Recomputed contrast: 18.733664:1.
- Night, desktop and 390px: the same labels remain present, painted black (`#000`) on `#f4f1ea`; both labels are 11px. Crops: `stock-1600-canvas-003.png`, `stock-390-canvas-003.png` in that wave folder. Recomputed contrast: 18.616841:1.
- `node tools/test_chart_annot.cjs`: 80 checks, 0 failed. Protected `ui/js/levels.js` SHA256 remains `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`.

The build emitted existing historical crosscheck warnings for files missing `CLOSE_PRICE`, plus stale TrackRecord and IPO-source diagnostics; these are not hidden by this presentation result. Root independent review is pending. This closes only the tested native-axis badge colors and widths; the full Night census, remaining guide requirements, and original graph remain open.

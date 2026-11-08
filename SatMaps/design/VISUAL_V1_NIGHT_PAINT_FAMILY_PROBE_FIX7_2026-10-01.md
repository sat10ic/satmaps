# Night paint-family probe — fix7 artifact

Attribution-ID: attr-satmaps-night-paint-family-probe-fix7-20261001-001

## Scope

Focused real-control inspection of native select, Theme/Breadth/Track SVG, and canvas renderer families at desktop and true 390×844 CSS viewport. This is not an all-surface Night acceptance. Browser diagnostics used immutable `market_map_preview_visual_v1_night_gate_ref_fix7_20261001.html`, SHA256 `6794C739ECCF4D8B3DAB2A570CD5E37012F755ABC56E965570FD116ED7EE00F1`.

The focused capture is `views/audit/visual_v1_night_families_fix7_final_20261001/report.json`, SHA256 `8D1F7960B9483EE43F31E3F684E012DCB545C57B7E71036B32DA689CAE7C5053` (16,968,703 bytes). It contains 26 desktop/mobile states and per-canvas correlated screenshots. Browser finished with zero page errors, console errors, remote requests, or harness route failures. Earlier partial probe `views/audit/visual_v1_night_families_fix7_20261001/report.json` is preserved; it stopped at the missing Today alias. It is not merged into the final capture.

## Measured pairs and findings

| Surface | Actual rendered paint | Evidence / measured result | Classification |
|---|---|---|---|
| Display & Risk native select | Selected text “Rank (3M RS)”; white on `rgb(59,59,59)`, 13.33px | `matrix-1600` and `matrix-390`; computed contrast independently recomputed in Node and PowerShell as **11.2018:1**. Existing Night census stored 9.668 for the same CSS colors; that stored ratio is inconsistent with the WCAG calculation, while the actual pair still passes 4.5:1. | Bounded pass for this selected option only. |
| Theme RRG axis labels | `rgb(244,241,234)`, 12.86px screen size; actual background `rgb(29,29,29)` with quadrant overlays | Four labels in each viewport: LEADING/LAGGING/RS-Ratio/RS-Momentum. Source-over calculation for the three sampled quadrant fills gives minimum **13.3579:1** (LAGGING), with the other two at 13.7208:1 and 13.8058:1. Correlated crops are `1600x1000-theme-svg-01..04.png` and `390x844-theme-svg-01..04.png`. | Bounded pass for these four labels, not every Theme SVG paint. |
| Breadth McClellan edge labels | `rgb(211,205,191)`, 11px on the actual `rgb(29,29,29)` block | `+100` and `−100`, both viewports; recomputed **10.6400:1**. Scrolled crop and geometry are included in the final report. | Bounded pass for these two labels. |
| Track record SVG | Axis values `rgb(107,101,88)` and titles `rgb(24,20,12)` on actual `rgb(255,253,247)` paper | 20 labels across five SVGs; effective sizes 12.03px desktop and 11px for the narrowest mobile labels. Ratios are **5.6912:1** and **18.0432:1** respectively. Targets were scrolled into view and captured; this is not a claim about every other Track surface. | Bounded pass for these sampled labels. |
| Stock drawer native chart price/volume badges | White glyphs on bright semantic red fills | Correlated right-axis crops `stock-1600-canvas-003.png` and `stock-390-canvas-003.png` show `471.85` on `rgb(255,64,88)` and `211.57K` on `rgb(255,77,106)`. Pixel samples confirm the flat fill colors in both captures. Independent Node/PowerShell calculations: **3.4279:1** and **3.2200:1**, both below 4.5:1. These are Lightweight Charts native axis badges, separate from custom outer-gutter `Last`/plan labels. Source path: `ui/js/chart_tv.js` `CHART_DOWN_COLOR` and candlestick `downColor`/`borderDownColor`/`wickDownColor`; Night `--down` resolves to `#FF4058`. | **Confirmed contrast failure; OPEN.** No product color or chart behavior changed in this probe. |

The Day/Night disarmed-gate samples and beyond-scale stop label were independently accepted by root in `design/ROOT_FIX7_GATE_SCALE_REVIEW_2026-10-01.md`; that review does not accept the stock badges or the full Night census.

## Canvas family coverage limits

- Breadth: seven attached canvases per viewport; all seven received correlated crops and current draw calls were captured. Calls use seven paint colors. The pairwise pixel/background audit across every text call is not complete.
- Flow: one attached canvas per viewport; 918 desktop and 1,044 mobile draw calls captured. Sampled labels use `#f4f1ea`; screenshots retained. No blanket pixel-contrast claim.
- RRG: one attached canvas per viewport; 18 draw calls captured at each width, using `#f4f1ea`; screenshots retained. No blanket pixel-contrast claim.
- Map: one attached canvas per viewport; 654 desktop and 162 mobile draw calls captured. Text uses `#f4f1ea` and `#121212`, consistent with the tile-dependent contrast selector; samples/screenshots are retained. This probe did not exhaustively verify each rendered glyph against its tile pixels.
- Radar: 12 attached desktop canvases and 211 mobile canvases were captured, with first/middle/last canvas crops at each width. Six captured text calls use 11px but were made on `canvas-9` through `canvas-11` while their CSS rects were 0×0; these identities do not match the later mounted Radar canvases. Therefore text paint/attachment correlation remains **unknown**, not pass.
- Stock drawer: eight attached canvases per viewport were captured. The right-axis sample established the two badge failures above; all other chart text/background combinations remain unmeasured in this packet.

Canvas crops live under `views/audit/visual_v1_night_families_fix7_final_20261001/`. This probe does not close the 28 earlier Night audit entries wholesale: it resolves only named samples, confirms two new stock-axis failures, and leaves remaining SVG/canvas/input/scroll coverage open. No source, ranking, data, or trade-plan math changed. Protected `ui/js/levels.js` was not edited.

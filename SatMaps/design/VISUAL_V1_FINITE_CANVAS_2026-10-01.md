Attribution-ID: attr-satmaps-finite-canvas-build-review-20261001-001

# Finite canvas slice — 2026-10-01

## Bounded changes

- `ui/js/card.js`: raised the existing off-range stop-label branch in `paintCandSpark` from 10px to 11px. The geometry, values, and stop color remain unchanged.
- `ui/js/breadth_command.js`: routed the >200 DMA stroke and legend through the existing `CAUTION` semantic token; no instrument math or data changed.
- Added/extended renderer fixtures for the stop-label boundary and Map, Flow, RRG, and Breadth paint contracts.

## Verification

- Radar spark stop-label source fixture: 4/4.
- Map: 113 checks, 0 failed. Flow: 177 checks, 0 failed. Breadth: 118 checks, 0 failed. RRG Day and Night contracts passed.
- These source fixtures do not constitute browser contrast acceptance.
- Built with Python 3.12.10 from `../data/bhavcopy/sec_bhavdata_full_01102026.csv` (input SHA-256 `A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336`). Build exited 0. The builder logged legacy content-date collision warnings for old files missing `CLOSE_PRICE` and stale `trackRecord` / `trackRecordGz` warnings; it preferred the official bhavcopy and did not refresh those record stores.
- Immutable output: `market_map_preview_visual_v1_finite_canvas_20261001.html`, SHA-256 `5EA7DD365EB666F188FE4DDBBD7D85FB7DD6237A95962E0798D3207CEB6C26C0`.
- Focused cold Setups capture: `views/audit/visual_v1_finite_canvas_sparks_retry_20261001/report.json`; desktop and 390px checks passed, 0 page errors and 0 remote requests. Visible `.cr-spark` canvases had nonzero backing and CSS dimensions and unique DOM identities.
- A broader focused paint-family capture is preserved at `views/audit/visual_v1_finite_canvas_runtime_20261001/report.json`: 30 route/viewport states, 0 page errors, 0 console errors, 0 remote requests. It reports two failed `.rc-candles-cv` mount assertions; review traced these to a mistaken harness expectation. Those canvases were zero-rect retained descendants; actual Setups paint uses visible `.cr-spark` canvases. The false expectation is retained in that original receipt, and the corrected focused capture is separate.

## Limits

The visible `.cr-spark` route produced no `stop ↓` / `stop ↑` text calls in this payload. The 11px source branch passes its unit fixture but remains unexercised by current visible data. The three captured `stop ₹…` calls belonged to zero-rect `.rc-candles-cv` descendants and are not visible-paint evidence. Night canvas contrast and the full guide remain open; the grouped source fixtures are not a whole-product Night certification. No ranking, financial math, gating, `levels.js`, or canonical graph state changed.

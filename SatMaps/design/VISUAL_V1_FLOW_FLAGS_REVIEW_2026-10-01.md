# Flow sector flags — bounded visual slice

Attribution-ID: attr-satmaps-flow-flags-20261001-001

## Before / change / after

- Before: the prior 2026-10-01 Flow capture at `views/audit/visual_v1_breadth_axis_mbi_20261001/1600x1000/flow.png` (artifact SHA `4783A0D4EE3C6646D37BDD731A10EFC6377D6AAF589CF1FFEAB303ACF5D2FDE5`) shows sector names as plain text over the canvas, without the ink flags shown in `design/previews/screens/06_Flow.png`.
- Change: `ui/js/breadth_flow.js` now paints compact dark sector flags with paper-ink labels, retaining each column's current order, width, label fitting, hover state, particles, density, data, and interactions. Essential canvas labels are 12px in Signal; the legacy branch now uses 11px rather than 10px. `tools/breadth_flow_test.cjs` asserts flag bounds, fill, label ink, and font in Day and Night.
- After: cold browser capture of the exact built artifact produced four screenshots across Day/Night and 1600×1000/390×844. Report: `views/audit/visual_v1_flow_flags_final_20261001/flow-flags/report.json`; screenshots are `desktop-day.png`, `desktop-night.png`, `mobile-day.png`, and `mobile-night.png` in the same directory. The desktop flags visibly match the reference direction. On 390px, twelve columns necessarily truncate their visual labels to short fitted text; the underlying names/order remain unchanged. This is a mobile label-density limitation, not a claim that full sector names fit in each flag.

## Verification

- `node tools/breadth_flow_test.cjs`: 179 passed, 0 failed.
- `node tools/sb_flow_flags_check.cjs market_map_preview_visual_v1_flow_flags_20261001.html visual_v1_flow_flags_final_20261001`: 16/16 checks passed across four real More-menu Flow routes/captures; zero page errors, console errors, or remote requests.
- Built artifact: `market_map_preview_visual_v1_flow_flags_20261001.html`, SHA-256 `DC20AC31995D464B71A06B690F3887E10235BFD4453541E336416C2184E5542A`, 30,875,292 bytes. Input was `../data/bhavcopy/sec_bhavdata_full_01102026.csv`; embedded session is 2026-10-01, 2,934 traded (2,553 industry-mapped, 348 ETFs, 33 unclassified). Build log: `views/audit/build_visual_v1_flow_flags_20261001.log`.
- Two earlier cold-harness attempts are preserved in `visual_v1_flow_flags_20261001` and `visual_v1_flow_flags_retry2_20261001`; they failed because the harness targeted hidden/nonexistent navigation controls. The final harness uses the visible More → Flow route. These were harness failures, not product failures.

## Limitations

The builder emitted existing stale IPO/ASM and Track Record warnings, and historical CSV collision warnings for source files lacking `CLOSE_PRICE`; see the build log. This slice does not accept the remaining visual guide, Night contrast census, mobile full-name legibility, or the original Hermes/DeepSeek graph. No financial/ranking math, payload values, or `levels.js` changed.

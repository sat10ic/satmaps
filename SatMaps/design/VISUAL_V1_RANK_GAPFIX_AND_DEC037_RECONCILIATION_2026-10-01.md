# Rank-history gap-paint correction and visual-guide continuation

Attribution-ID: attr-satmaps-rank-gapfix-20261001-001

## Bounded correction

Root's BF39 review identified two reproducible presentation defects in the dated Theme rank-history panel: SVG coverage-gap strokes resolved to `none` because `--sig-warn` was undeclared, and the block date-range endpoints rendered as adjacent text because the range had no layout rule. BF39 and its original screenshots/reports remain preserved as before evidence.

The SVG gap lines and legend now use the existing `--sig-amber-bright` theme token. The date range now uses a flex row with `space-between` and a 12px minimum gap. No ranks, coverage states, plan data, or ranking inputs changed.

## Verification

- Regression-first: `node tools/test_rank_history_paint_contract.cjs` failed before the source correction because `--sig-warn` had no declaration. It passes after the correction.
- `node --check ui/js/app.js` and `node --check tools/sb_theme_scope_check.cjs`: passed.
- One fresh, unique newest-session build, Python 3.12.10 (`C:\Users\satta\AppData\Local\Programs\Python\Python314\python.exe --version` reports Python 3.12.10), input `../data/bhavcopy/sec_bhavdata_full_30092026.csv`, `--no-history`: exit 0. Artifact `market_map_preview_visual_v1_s15_rank_gapfix_20261001.html`, 30,867,416 bytes, SHA256 `192E354E9B68382B5DB15451EC30CB25C61DAE5245E0B82FE90D7702B9CDA09D`; log `logs/visual_v1_s15_rank_gapfix_20261001.log`.
- Exact-artifact browser check: `views/audit/visual_v1_rank_gapfix_20261001/theme-scope/report.json`, 5/5 checks, 0 page/console errors, 0 remote requests. It measured three gap strokes as `rgb(255, 176, 32)`, the dashed legend border in the same color, and endpoint positions `1115–1181` and `1502–1568` in a 453px date row. Screenshot: `views/audit/visual_v1_rank_gapfix_20261001/theme-scope/theme-rank-history.png`.
- Additional exact-artifact CSS viewport check: `views/audit/visual_v1_rank_gapfix_mobile_scrolled_20261001/theme-scope/report.json`, 6/6 checks, 0 page/console errors, 0 remote requests. At 390×844, document width was 390, all three gap strokes remained `rgb(255, 176, 32)`, and date endpoints fitted the 323px range at x=35–101 and x=292–358. The scrolled screenshot `.../theme-rank-history-390.png` shows the actual chart, gap marks, legend, and separated dates together. An earlier unscrolled mobile screenshot is preserved separately; it shows only the upper portion because the chart is below the fold.
- Scope limitation: executor receipts cover settled 1600×1000 Day and 390×844 Day viewport states. New artifact Night gap rendering and all other guide surfaces still need independent review; no full guide, S-15, or graph node is marked complete here.

## Guide and original-graph continuation

The next visual work remains the guide's open Theme/Night and other surface requirements, not a source-only completion claim. Existing missing data must remain named unknown; source fixes do not promote engine validation.

Under DEC-037, before the original graph resumes its normal PICK loop, reconcile historical DONE scopes without deleting or overwriting their receipts:

| Node | Historical receipt limitation | Required reconciliation |
|---|---|---|
| S-08 | Old receipt is limited to two artboard captures and an artboard contrast table; it has no live product Night-controller evidence. | Preserve that receipt, reopen current Night acceptance, then require real Settings toggle persistence, current product routes, measured text contrast ≥4.5:1, and canvas/SVG paint review. |
| S-10 | Historical Checkpoint A pack contains exclusions superseded by the current guide (notably Night/mobile and full visual surfaces). | Retain the old checkpoint as historical; renew it only after the current guide's full route, mobile, contrast, and interaction evidence is independently checked. |
| S-14c | Historical parity table labels Night N/A and mobile excluded; guide §2 includes them. | Preserve the old table, add current reference-vs-built captures and resolved deviations per route, and reopen on any remaining mismatch. |
| S-28 | Still TODO; dependent on S-10 and S-21; its full-parity sweep is not satisfied by this narrow rank-history repair. | Keep TODO and require its complete current-artifact parity/interaction acceptance after prerequisites. |

Executor has made no graph mutation. Root owns reconciliation and graph transitions. Once current visual evidence is ready, use only `SatMaps/design/build_graph_spec_v1.json` under `SatMaps/design/SPEC_LOOP_CONTRACT_2026-09-29.md` and `spec_loop.py`; preserve prior status/evidence history, and do not infer DONE from file presence or a source/unit pass.

## Open guide gaps carried forward

- Night: prior runtime review found real Settings persistence but incomplete strict contrast coverage; inspect active/visible DOM, input and pseudo text, SVG fill/stroke, canvas paint, opacity compositing, and actual mobile states. Do not reuse the old artboard-only contrast receipt.
- Theme: real member/back/Escape flows and all-theme scope bindings passed sampled checks; remaining state-age/PIN/checklist and missing source-backed graphics remain open. Dated ranks are raw/provisional where coverage is unverified; exact-source quarantines and missing dates remain chart gaps.
- Flow/RRG/Map/Breadth/Setups/Record: retain real renderers/data; remaining ink-flag, label/arrow/tail, per-canvas contrast, instrument/readout and honest provenance requirements remain open per the issue ledger and guide. No mock values may become live data.
- Mobile/effects: prior pulse/tab checks cover bounded cases only; review remaining clipped controls, actual 390×844 states, reduced-motion behavior, and settled transitions.
- Lab: UI displays actual queue/report/run data with explicit provisional/insufficient states; these visuals do not constitute engine validation or promotion.

## Limitations and review status

Attribution-ID: attr-satmaps-rank-gapfix-mobile-check-20261001-001
Attribution-ID: attr-satmaps-rank-gapfix-record-correction-20261001-001

Source/test and executor-owned exact-artifact checks passed for this correction. Root's independent review of the new artifact is pending. Known stale Track Record/Gz and IPO-source warnings in the build log remain disclosed. No current whole-guide acceptance, engine-validation claim, or canonical graph transition is made.

# Visual V1 — Moves rail labels and current-session build report

Attribution-ID: attr-satmaps-visual-v1-moves-labels-20260930-001

## Scope

Guide §4 rail readability only. Known constraint enums now display compact plain-language labels with source tags retained in tooltips; unknown tags use “Other constraint” while preserving the exact raw token. Plan lifecycle/family copy uses readable words while exact lifecycle and family tags remain in the facts tooltip. Moves row selection, ordering, ranks, gates, data, and all plan/risk math remain unchanged. This is a bounded implementation receipt, not whole-guide acceptance.

## Build recovery and data endpoint

The first build attempt targeted `sec_bhavdata_full_29092026.csv` after a 30Sep file had arrived. It exited 0 but was not a valid UI artifact: `market_map_preview_visual_v1_moves_labels_20260930.html`, 7,402,849 bytes, SHA256 `04478CD0530F31A966C962B83612B5500031713D7E2F2E318E60D6AF16ADC87F`, session 2026-09-29, only 8 packed stock rows, and the capture showed zero cards/chips. Preserve this artifact and its reports; do not use them as acceptance.

Cause is confirmed in source: `session_files(253)` selected through 2026-09-30, while the explicit file fixed `session_day` at 2026-09-29. `build_payload_full()` keeps a symbol only when its last loaded date equals `session_day` (builder lines 6849–6851). This is a global-window/as-of mismatch, not CSV corruption. Before retry, the 29Sep CSV was checked at 399,760 bytes / 3,522 lines. The default `load_ipo_identity(..., persist=True)` writes ingest state and the identity table even with `--no-history`; the first attempt updated `design/data/ipo_identity_ingest_state.json` and `design/data/ipo_identity.parquet` around 19:21–19:22. Those expected build side effects are preserved, not rolled back. Preventive fail-fast / minimum-coverage work is deferred to original graph S26; no builder source change is included here.

The corrected build used the new latest input, `../data/bhavcopy/sec_bhavdata_full_30092026.csv`, and completed with exit 0. Artifact: `market_map_preview_visual_v1_moves_labels_20260930_current.html`, 29,988,445 bytes, SHA256 `FF04059A4991387F930CADEDB45B49B194C1E594C07EAF552681A9B4EC00BF63`, session 2026-09-30. Payload has 2,582 stock rows + 348 ETF rows = 2,930 traded rows, 2,552 mapped and 30 unclassified. Root independently checked the full 2,930-symbol set and prices against the latest CSV: no missing/extra/duplicate symbols and zero close-price mismatches. `ui/js/levels.js` remains unchanged (root-protected hash `553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E`).

Build warnings remain: same-date CLOSE_PRICE cross-check failures, G20 history field-name mismatch despite `--no-history`, stale IPO identity by listing-date age, and stale track-record data. They are reported limitations, not UI test failures or data-validity passes. The first failed capture and corrected rebuild are preserved at unique paths.

## Runtime evidence

- Main capture: `views/audit/visual_v1_moves_labels_20260930_current/report.json`; 9 routes, 0 console errors, 0 page errors, 0 remote requests. TODAY rendered 169 cards / 942 chips for this 30Sep payload. Screenshot: `views/audit/visual_v1_moves_labels_20260930_current/1600x1000/today.png`.
- Focused Moves probe: `views/audit/visual_v1_moves_labels_20260930_current_probe3/moves-labels/report.json`; 4/4 checks, 0 page errors, 0 remote requests, matching artifact SHA. It compared the five rendered row identities and order with `discoveryModel().top`, required each top-row stock hazard to remain represented by its raw-tag tooltip, checked readable known/fallback labels, and verified readable lifecycle/family text with raw facts tooltips. Probe screenshot: `views/audit/visual_v1_moves_labels_20260930_current_probe3/moves-labels/today-moves-labels.png`.
- Earlier probe reports in `visual_v1_moves_labels_20260930_probe` and `..._probe2` are preserved as test-harness correction history, not product regressions. The first omitted evidence fields; the second used an overbroad assertion for IPO stage tags. Final probe is dynamic to the actual current payload.

Root's independent visual/runtime review is pending. Screenshot still shows the existing warning badge grammar; this patch improves their wording, not full rail styling. Night, 390×844 mobile, long-price drawer lane, Flow, Breadth, RRG, full theme/Lab fidelity, and full-guide sign-off remain open. No browser was left running after the probe.

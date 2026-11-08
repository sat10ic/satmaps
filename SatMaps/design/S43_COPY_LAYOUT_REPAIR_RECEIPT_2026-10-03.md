# S43 copy and Lab card layout repair — source checkpoint

Attribution-ID: attr-satmaps-s43-copy-layout-repair-20261003-001

Status: source and focused tests stable; waiting for root review and one staging-build clearance. No build, graph edit, work-log write, or promotion was performed for this repair.

## Before / change / after

- Before: root's cold review of the preserved S43 candidate found row 85's expanded card clipped. At 1600 px, `.qc` measured 41 px high with `overflow: hidden`, while its content measured 476 px; at laptop width, content measured 647 px. The source/status/open requirements were not readable.
- Change: queue cards in the Lab overview now expand to fit their content; the idea line wraps. The cold harness now fails when an expanded card has `overflowY: hidden` and `scrollHeight > clientHeight`, and checks that the open disclosure retains the question, requirements, and source details.
- After: the source-level clipping regression passes. The queue card now labels its disclosure “What we know and what is missing,” with plain “Question,” “Before any test,” “Still needed,” and “Source details” fields. Row 85 remains “Definition needed / Not tested.” The exact source quote is preserved in the source details, not represented as a result.

## Plain-language scope

- S43: the question and required definitions now use short direct wording. No detector, signal, result, or alert was added.
- S41: the existing selected-group drawer says what the map shows, what position means, and when a measure is unavailable. Session, source, bands, and limitations remain visible. No calculation, member population, or ranking changed.
- S42: setup explanations use shorter descriptions. Source labels, snapshot dates, “Not evaluated” status, and missing-candle/rule-version warning remain. No rule or setup status changed.

## Changed files

- `design/lab/queue.json`
- `ui/css/lab.css`
- `ui/js/lab.js`
- `ui/js/app.js`
- `ui/js/setup_explanations.js`
- `tools/test_lab_display_payload.py`
- `tools/test_lab_render.cjs`
- `tools/lab_render_check.cjs`
- `tools/test_setup_explanations.cjs`
- `tools/test_theme_analytics.cjs`

## Verification

- Regression-first: `node tools/test_lab_render.cjs` failed before the layout fix at “expanded queue card content must not be clipped by the compact card height.” It passes after the fix.
- `node tools/test_lab_render.cjs`: PASS.
- `node tools/test_setup_explanations.cjs`: PASS, 5 fixtures.
- `node tools/test_theme_analytics.cjs`: PASS.
- Python 3.14 `tools/test_lab_display_payload.py`: PASS, 7 tests.
- `node --check` passed for `ui/js/lab.js`, `ui/js/app.js`, `ui/js/setup_explanations.js`, and `tools/lab_render_check.cjs`.
- The cold Playwright check is now explicit in `tools/lab_render_check.cjs`. It was not run against the updated sources because the preserved HTML artifact embeds the prior source revision and root has not cleared a renewal build. Updated 1600/1280 visual acceptance is therefore pending.

## Preservation / limits

The rejected candidate `views/staging/s43_hypothesis_registration_20261003_luna01.html` remains unchanged at SHA-256 `6D98EAC7919F0422FFEBEBB8396A4B003B1F2280571E12D9C1DB82643368B9A7`. Prior `output/playwright/s43-hypothesis/full-*` evidence was not touched. No current-page rendering claim is made for the updated source. Root's original cold measurements remain the before evidence. No math, ranks, dates, missing-data states, source warnings, rules, or provider actions were changed.

## Current source SHA-256

- `design/lab/queue.json`: `7B7A3D6967FD6E40B5EF8DE28270140E4DDD61ACBEABB9CF250D652763741624`
- `ui/css/lab.css`: `50D0CC13E4230D7F9337C7AAD020EC9C6D8613FB40C1D5A4853E7BE96816F662`
- `ui/js/lab.js`: `78A488AD8AABC375E93C92FA89415E8266432047A7C5FE1043639872AEE8D8E9`
- `ui/js/app.js`: `ABFD188FA9B959EC50C63FC4A3B60900321CB5A791ADABFBDD82469CF6009C0D`
- `ui/js/setup_explanations.js`: `AEF84D6B09A9C558913C598338752C11297F778C4DA6B6BB53ECB42A988C6346`
- `tools/test_lab_display_payload.py`: `B8FF25CFCAFFBF1D7A88551973DB61AB34BFED91E1BAB880F5253D10AC05AFF0`
- `tools/test_lab_render.cjs`: `B96D9508F6BB27B821D5023CD7D1B3A8E1558D25855EA7180B520DF70F14CE67`
- `tools/lab_render_check.cjs`: `AC327A36615CD5A63F0CFF2B88A9E4568E9D0FEC1769B205A9DDD09FF70B3675`
- `tools/test_setup_explanations.cjs`: `A81D34F0A41D11D6B6C3171124824012D1EE1B31803264638779A85B22D6919C`
- `tools/test_theme_analytics.cjs`: `AC9E2A2DD946507A3112994E1BF20A54C43660F926945494FEB60268636902F7`

No model work-log entry is appended here; root owns the project graph and ledger serialization.

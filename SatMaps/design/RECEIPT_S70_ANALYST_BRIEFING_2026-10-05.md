# RECEIPT — S-70 Analyst briefing proposal and journal UI (2026-10-05)

Attribution-ID: `attr-satmaps-s70-analyst-briefing-20261005-orch01`
Model: `space-bunny-free` · host_tool: Hermes desktop (orchestrator-executed lane) · identity_basis: host_verified
Node: S-70 (G7) · spec: `design/LLM_ANALYST_DESIGN_2026-10-04.md` §§3, 7–9 · preview: `design/previews/newsprint_analyst.html`

## 1. What was built

| File | Role |
|---|---|
| `ui/js/analyst.js` | `window.SatMapsAnalyst` — states, posture gauge, engine plan bar, size bar, proposal cards, risk-budget meter, confidence meter, positions block, append-only journal, four surfaces, boot |
| `ui/css/analyst.css` | family `an-*` on shared newsprint tokens |
| `build_theme_matrix.py` | embeds `analyst_js` + `analyst.css` (both optional by construction) |
| `tools/s70_analyst_service.py` | labeled fixture documents built through the real S-69 module path |
| `tools/test_s70_briefing.py` | service + document-shape tests (161 checks) |
| `tools/test_s70_briefing_ui.cjs` | DOM tests over the real module (100 checks) |
| `tools/s70_cold_review.cjs` | browser cold review, 1600/1280 true-viewport shots + paired reference captures |
| `design/S70_ANALYST_BRIEFING_2026-10-05.md` | the node's contract doc |

## 2. Where it lives (design §7 — no new TODAY panel)

| Surface | Element |
|---|---|
| Masthead | `Briefing` button inserted before Settings; freshness dot only when a report exists for THIS build hash |
| Briefing sheet | posture banner, market read, ranked proposal cards (≤5), positions, risk budget, confidence, footer |
| TODAY Moves strip | ONE line `Assistant: N proposals · posture X →` (verified exactly one node in the DOM) |
| Stock drawer | `Assistant` row under the **unchanged** PLAN section: verdict, engine reason, invalidation, conflict, Accept/Dismiss |
| Health | model / prompt / tokens / spend / last run / validator rejections / the frozen C4+C5 refusals / last journal entries |

## 3. Honesty invariants (each one is asserted in a test)

1. `PROPOSAL · NOT AN ORDER` stamped in the sheet header on EVERY state.
2. Accept is not a fill, not an order, arms no alert — asserted on the journal row itself (`is_fill:false, is_order:false, arms_alert:false`) and in the tooltip text.
3. Accept/Dismiss append-only in `localStorage` (`satmaps_analyst_journal_v1`) with an immutable `plan_snapshot`; a second Accept leaves earlier rows intact.
4. Engine vs generated quantities printed separately: `engine 375 sh` vs `assistant ×0.60 = 225 sh`, with `▼ down-only · ceiling ×1.00`.
5. Generated prose on the hatched `GENERATED TEXT` block; a withheld plan draws `NO ADMITTED PLAN · NOTHING TO DRAW` and can only be WATCH/SKIP.
6. Rank conflict is its own dashed block.
7. `UNCALIBRATED · n=0` hatched; no rate while C4 is unresolved (asserted by regex that a rate is absent).
8. Unknown prints `unavailable`; the withheld budget block names its reason and substitutes no zero; Health names measured zeros with their reason (`spend: ₹0 · no provider is admitted…`) instead of a bare 0.
9. Cash with no proposals states "Nothing is missing" — a valid answer, not a failure.
10. No preview dummy data in production; product OFF renders the S-66 recorded-default refusal.
11. Module contains no `fetch`, `XMLHttpRequest`, `WebSocket`, `sendBeacon`, `setInterval`, `setTimeout`, `eval`, or `new Function` (static scan, asserted).
12. CSS text floor ≥ 9.5px (asserted by scanning every `font:` declaration) and no raw hex — newsprint tokens only.

## 4. Defects the tests caught in MY OWN work (fixed at source, not in the test)

- budget segments in the fixture did not sum to the cap → the meter could show a contradiction (fixed the fixture).
- `resolveState` probed the pack before the override, so `unavailable`/`generating` could never be reached while OFF (override now resolves first).
- SVG ticks/labels were built with `svg.namespaceURI`, which is undefined on a programmatically created `<svg>` in some hosts → ticks could be unstyled/invisible (now uses the literal SVG NS + an explicit `className`).
- Health printed a bare `0` for tokens/spend (the exact defect class this audit pass exists to catch) → now `0 · no model call was made` / `₹0 · no provider is admitted…`.
- plan-bar labels were 8px, below the node's own floor → raised to 10px.
- Three harness defects (not product): the DOM stub did not proxy `.title`; the tick assertion assumed one bar; the override was not threaded into the sheet. Fixed in the harness, and the source was NOT relaxed to satisfy them.

## 5. Evidence

- `python tools/test_s70_briefing.py` → `RECEIPT: 161 passed, 0 failed`
- `node tools/test_s70_briefing_ui.cjs tools/s70_fixtures.json` → `100/100 checks pass`
- `node tools/s70_cold_review.cjs <staging artifact>` → console/report in `views/audit/s70/`
- Protection: `views/audit/s70/preflight_hashes_before.txt` (25 files) vs `postflight_hashes_after.txt`; canonical `market_map_2026-10-01.html` must stay byte-identical `61eee998…`
- Staging artifact: `views/staging/s70_analyst_briefing_20261005_orch01.html` (`--no-history --no-persist`, unique name)

## 6. Limitations (recorded, not smoothed)

- Product OFF: no pack is written into the artifact, so the real page shows the refusal. Every live-looking capture is a **labeled fixture injected in-page**.
- The paper-outcome ledger and the calibration screen are **S-71's** node. This node only renders `UNCALIBRATED · n` from the report.
- Positions render whatever the report declares under the existing exit policy; that policy engine is unchanged product code.
- The readiness dot keys off the pack hash matching the current build; with no build hash in the document it stays hidden (fail-closed).
- Rate-limit/spend use is not measured (no provider admitted); Health prints the recorded C5 refusal.

## 7. Reversal

Remove the `analyst.js` / `analyst.css` blocks from `build_theme_matrix.py` (two `try:` reads, one bundle line, one `_ANALYST_CSS_PATH` block). The surfaces are additive and own no engine code; the journal key is namespaced, so nothing else has to be unwound.
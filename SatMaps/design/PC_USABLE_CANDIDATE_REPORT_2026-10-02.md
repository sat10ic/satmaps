# PC-usable candidate report — 2026-10-02

Attribution-ID: attr-satmaps-pc-usable-candidate-20261002-001

## Scope and result

This report covers one PC/laptop candidate for consolidated navigation and one plain-language default. It does not claim full guide completion or ASD-STE100 compliance. Root review of this immutable candidate is pending.

## Before / fix / after

| Issue | Before | Fix | After evidence |
|---|---|---|---|
| More menu clipping | The 79D7 baseline menu was inside the horizontally scrolling primary navigation. Its usable portion was clipped at 1600px and 1280px in Day and Night. Root independently viewed the baseline screenshots. | Move the single menu to `document.body`, position it against the More control within the viewport, and provide pointer, keyboard, Escape, outside-click, focus-return, resize, and scroll handling. | Candidate probe passes all four Day/Night × 1600/1280 cases. All six menu items are hit-testable, the menu is body-owned and fixed, resize preserves viewport fit/alignment, Flow/Lab routes work, Tab closes, Escape returns focus, and outside click returns Today. |
| Words / Numbers split | The header and Settings exposed a density-like mode that also hid routes and exact values. | Remove the user-facing switch and mode-dependent hiding. Migrate legacy `beginner`/`pro` storage values once to `plain`; retain the internal beginner-copy token as the existing plain explanation path. Preserve exact values, metrics, filters, selected window, route and plans. | Browser probe confirms both legacy values migrate to the same renderer, period 5 and other storage remain stable over reload, old controls/classes are absent, and 674 visible card metric/value elements remain. Source parity suite passes 10/10. |

## Candidate and build

- Artifact: `views/staging/market_map_pc_usable_consolidated_20261002.html`
- SHA-256: `1B65D34C6A06B63E1116027A08D88CC1795C002EF3845CF26C1AB9ECC9108DB8`
- Size: 31,093,074 bytes
- Build command: `python build_theme_matrix.py --file ..\data\bhavcopy\sec_bhavdata_full_01102026.csv --out views/staging/market_map_pc_usable_consolidated_20261002.html --no-history`
- Build log: `design/build_pc_usable_consolidated_20261002.log`
- Input/session: 2026-10-01; 2,934 traded, 2,553 industry-mapped, 348 ETFs, 33 unclassified.
- Build emitted existing content-date collision warnings for several archived cross-check files missing `CLOSE_PRICE`; it completed and wrote the candidate. This report does not treat those warnings as proof of data parity.
- Builder updated `design/data/ipo_identity_ingest_state.json`, `design/data/ipo_identity.parquet`, and `design/data/focus_zone_log.jsonl` during `--no-history`; their post-build lengths and times are retained in the execution log/tool transcript. No rollback was attempted. `ipo_identity.json` was unchanged by time/length at the recorded check.

## Verification

- `node --check` passed for `ui/js/app.js`, `ui/js/explore.js`, `ui/js/card.js`, `ui/js/chart_tv.js`, and `tools/sb_more_menu_clip_check.cjs`.
- `node tools/test_mode_matrix_parity.cjs`: 10/10 passed.
- Focused exact-artifact browser probe: `views/audit/more_after_usable_20261002_03/report.json`, with four screenshots and no page errors or remote requests.
- The first focused probe (`more_after_usable_20261002_01`) failed because its stale selector asked for menu key `bubbles`; the real menu key is `flow` and its legacy view is `bubbles`. The second (`more_after_usable_20261002_02`) exposed a stale exact-value selector. Both receipts remain immutable. The corrected third probe passes.

## Files changed for this slice

- Product: `ui/js/explore.js`, `ui/html/shell.html`, `ui/js/app.js`, `ui/css/hero.css`, `ui/css/app.css`, `ui/js/copy.js`, `ui/js/card.js`, `ui/js/chart_tv.js`, `ui/icons.manifest.json`.
- Checks/evidence: `tools/sb_more_menu_clip_check.cjs`, `tools/test_mode_matrix_parity.cjs`, `views/audit/more_after_usable_20261002_01/`, `views/audit/more_after_usable_20261002_02/`, `views/audit/more_after_usable_20261002_03/`, `views/staging/market_map_pc_usable_consolidated_20261002.html`, `design/build_pc_usable_consolidated_20261002.log`.

## Limits and next review

The product source changes are not yet independently reviewed against the candidate. The broader whole-tool plain-language review remains open; these edits do not certify ASD-STE100 compliance. The user-facing copy, explanatory wording, accessibility names, warnings, help, errors, Settings, delayed messages, and risk guidance still require a whole-screen Issue 9 inventory and review. No mobile acceptance, engine/math/ranking change, canonical graph transition, stable release artifact, or root-file archive operation is included.

Model identity check: the system context identifies the assistant only as Codex/GPT-5-based, not an exact model ID. The available process environment exposed Codex host/version/session fields but no model ID. The work-log record therefore uses `exact-model-unavailable` with `identity_basis: unknown`.

## Independent root review — bounded menu pass, unified metric copy not accepted

Attribution-ID: attr-satmaps-root-usable-candidate-review-20261002-001

Root independently reran `tools/test_mode_matrix_parity.cjs` (10/10) and the exact immutable1B65 candidate using `tools/sb_more_menu_clip_check.cjs` with fresh wave `root_more_usable_review_20261002_01`. Its report is PASS: four1600/1280 Day/Night cases, zero errors/remotes, pointer Flow, keyboard Lab, Escape/focus return, outside click, resize/hit checks and both legacy preference migrations pass. Root directly viewed its1600 Day screenshot and the executor1280 Night screenshot: all six More entries are visible outside the header. The menu correction has bounded independent evidence; this is not full accessibility or whole-product acceptance.

Independent JSON-field hashes against the accepted79D7 baseline are equal for rows, etfRows, themes, industryThemes, sectorThemes, themeRanks, breadth, regime and ipoRadar. replay, analogs, candleBuffer and ipoIdentity differ; no full-payload parity claimed. Protected `ui/js/levels.js` remains SHA256553D8F12092610309DC12D4D5169706B92EFE049161E314B51D2DCC8F42AEB5E. Source review used the actual `mountHeader`, `migrateLegacyDisplayMode` and `scStatsHtml` bodies; a single body-owned menu addresses the scroll-container cause rather than a z-index symptom patch.

Required correction before unified-display acceptance: `scStatsHtml` now defaults to the inherited plain branch, where rs63Pctile99.5 displays `top 100%`, and rvol20=1.2 displays `1× volume`. Root executed the production function in a bounded VM fixture with those values and reproduced both outputs. A percentile is not a 'top' share; integer volume rounding discards the previous expert-view precision. The674 visible DOM-value count does not establish accurate detailed metrics. Use an accurate percentile label/definition and at least the existing one-decimal volume precision without changing the inputs. The same function falls back from adr20 to atrp20 but describes either as ADR: label the actual source rather than rename ATR as ADR. Check other newly forced default branches for similar loss of meaning. Whole-tool STE is a later complete rule/dictionary/technical-term review, not permission to blur numerical claims.

Root returned these required findings to the same executor. No canonical overwrite, graph transition or full unified-display acceptance is authorized by this review. Fresh staging correction with source fixtures and independent numerical/browser review is required. Review/browser lease returns to the same Luna after this append-only record; no duplicate writer/build.

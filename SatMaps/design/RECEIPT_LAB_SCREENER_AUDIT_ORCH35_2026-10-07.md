# Receipt — Lab and Screener repairs against the BananaPatterns comparative audit (orch35)

Attribution-ID: attr-satmaps-root-lab-screener-audit-orch35-20261007-001

Date: 2026-10-07. Branch: `emergent`. Owner instruction: compare the tool against
`design/BANANAPATTERNS_COMPARATIVE_AUDIT_2026-10-07.md`, fix the issues it raises,
and clean up the Lab and Screener screens — not just the minimum needed to pass a check.

Evidence artifact: `views/staging/ux_labscreener_20261007_orch35.html`
sha256 `d24320b863299e5957384b0911d877d2056735d26fdec52916c018b9eb4f84e1`,
42,562,732 bytes (41,565 KB), build exit 0, `2942 traded | 2553 industry-mapped | 350 ETFs | 39 unclassified`.

## 1. Discrepancies between the audit's expected behaviour and the delivered tool

Each row was measured on a built artifact before it was changed. "Actual" is a
measurement, not an impression.

| # | Audit expectation (section) | Actual behaviour before this pass | Evidence |
| --- | --- | --- | --- |
| S1 | "Choose rules → see matching stocks → open the same stock drawer → add to shortlist → test only if eligible"; order item 4, "evidence is recoverable, not removed" (§3 Screener, §7) | `#screenerwrap` contained **only** `SECTION.sd-draft`. The S-38 preset card — source, version, universe, timeframe, required fields, data-through, admission, source rule and shortlist note — was destroyed on every route entry: `ui/js/screener_draft.js` called `clear(host)` on the container `ui/js/explore.js` had just mounted the preset into | DOM probe: `hasScPage: false`, `childTags: ["SECTION.sd-draft"]` |
| S2 | "Show the rule in plain English alongside its exact structured definition" (§3 Screener) | Chips were field/operator/value controls only; the user's own rule had no plain reading anywhere | `chipNode()` emitted 7 controls and no sentence |
| S3 | "One selected stock persists through result → detail → shortlist" (§7 order 4) | Matches were a comma-joined string inside one `<p>`; no name could be opened and nothing could be added | `First matches: A, B, C…` with `.sd-matches` a `<p>` |
| S4 | "Prefer direct wording"; no all-caps labels (§7 whole-tool gate; frontend-design skill) | `.sd-k` uppercased a full sentence; the heading repeated the button's own label; the Accept caption said "Fix or remove the red chip" when the tree was empty and **no chip existed** | screenshot + `.sd-k { text-transform: uppercase }` |
| L1 | "On Lab/IPO/EP, purpose, tabs and first result appear together without unrelated market blocks above them" (§7 order 1) | The six-tile market pulse strip and the Briefing button sat **above** the Lab and Screener purpose bar; the earlier work-screen rule hid only `#band-tape`, `#rank-strips`, `#themeribbon` | screenshot of the Lab at 1600 |
| L2 | "A layperson must be able to identify the purpose, read the result, select an item" (§2) | `.lab-board { columns: 7; max-height: 640px; column-fill: auto }` poured the 85 queue cards into about 25 columns and showed 7. Measured scrollWidth **4127px in a 1515px box** — most of the board was behind a horizontal scrollbar | DOM probe; then live CSS injection: 4127 → 1515 |
| L3 | "SatMaps receipt still records coded headers" (§3 Breadth/Lab) | Group headings printed the internal type keys verbatim: `policy`, `overlay`, `cell`, `feature`, `detector`, `regime`, `study`, `process` | DOM probe of `.qg-h` |
| L4 | "Show missing-input impact once" (§3 Lab) | "What we know and what is missing" was the summary of **all 85 cards** | 87 matches of the phrase on the Lab route |
| L5 | "Put source tables, definitions and version strings in Evidence" (§3 Lab) | the tab strip ended with the design-doc reference `Explore › Lab · Newsprint Edition §6.4` | screenshot |
| L6 | "Keep exact dates, units … explain retained technical terms where used" (§7 gate) | the ladder chained five counts with middle dots; the card-state examples showed `R1`, `POST_BREAKOUT_PULLBACK`, `E1/E2/E3` with no meaning anywhere on the screen | screenshot |

## 2. What changed

| File | Change |
| --- | --- |
| `ui/js/screener_draft.js` | The panel now owns **one node** (`state.page`) and removes only that node (`dropPrev`, with a stub-DOM fallback); it no longer clears the shared host. New `plainChip` / `plainLine` / `plainTree` read the chips back in English from the catalogue's own labels and units ("RS percentile (63-session) is at least 0 on a 0 to 100 scale."), per chip and once for the whole rule; the whole-rule line stays empty while any condition is unreadable. New five-step operator workflow (`sd-flow`). Matched names became `sd-open` buttons (`window.openDrawer`) plus `sd-watch` toggles bound to the shared `window.SATMAPS_WATCH` shortlist. Heading renamed "Build a rule" (the button keeps "Draft a rule"). Empty-tree guidance now says "Add a condition first." |
| `ui/css/explain.css` | `text-transform: uppercase` removed from the sentence labels and buttons (`.sd-k`, `.sd-cat-label`, `.sd-draft-btn`, `.sd-add`, `.sd-accept`, `.sd-rm`); styles for `.sd-flow`, `.sd-plain`, `.sd-plain-all` (hidden while empty via `:empty`), `.sd-count-note`, `.sd-matchlist`, `.sd-match`, `.sd-open`, `.sd-watch` |
| `ui/css/app.css` | `#pulse-strip` and `#btn-open-briefing` hidden on `lab`, `screener`, `health`, `watchlist` (still shown on Today — verified) |
| `ui/js/explore.js` | Screener route: purpose now "turns a rule you can read into a list of matching names"; `next` is the operator workflow; decoder gains "Shortlist" |
| `ui/js/lab.js` | Group headings printed in plain words from a `CAT_WORDS` map (internal key kept in the heading's `title`); one board-level key sentence replaces the per-card long summary (cards now say "What is missing"); the design-doc edition string moved into the 18a Evidence disclosure and the strip link reads "Evidence and sources"; the ladder's five-count middle-dot chain became five short sentences; the three card-state examples carry plain `title` text |
| `ui/css/lab.css` | `.lab-board` balanced columns in an auto-height box (no hidden columns) plus 5-column/3-column fallbacks at ≤1400px and ≤1120px; `.lab-sub` wraps and drops uppercase; `.lab-flagtitle` and `.qg-h` lose uppercase; `.lab-boardkey` style |
| `tools/ux_lab_screener_fix_check.cjs` | **New.** 24 artifact-level checks over the Lab and Screener routes in a real browser, on the routes a user clicks |

Presentation only: no engine value, threshold, denominator, ranking, plan level,
unit, source date or money math was touched. Nothing was deleted: every hidden
band is still on Today.

## 3. Verification (all on the artifact above unless stated)

| Command | Result |
| --- | --- |
| `node tools/ux_lab_screener_fix_check.cjs views/staging/ux_labscreener_20261007_orch35.html views/audit/ux_lab_screener_fix_orch35.json` | **24/24 passed, 0 console errors**, exit 0 |
| `node tools/ux_comprehension_artifact_check.cjs <artifact>` | **86 passed, 0 failed** |
| `node tools/s16_lab_artboards.cjs <artifact> views/audit/s16_orch35` | **40/40 checks PASS**, including "Lab has no horizontal overflow at 1600" and "at 1280" |
| `node tools/ux_comprehension_test.cjs` | 460 passed, 0 failed |
| `node tools/test_s68_explain_ui.cjs` | 99 passed, 0 failed |
| `node tools/screener_surface_test.cjs` / `screener_eval_test.cjs` / `screener_results_test.cjs` | 26/26, 12, all PASS |
| `node tools/test_explore_early_route_intent.cjs` | 4/4 + 2/2 |
| `node tools/test_s46_copy_checkpoint.cjs` | 20/20 |
| `node tools/test_ux16_prose_guard.cjs` / `test_ux00_coverage_matrix.cjs` / `test_card04_family_identity.cjs` | fail 0 |
| `node tools/test_lab_ipo_cohort.cjs` | model checks pass; desktop renderer filter/selection and 5-way cohort reconciliation pass |

End-to-end in the built page (not just a unit test): a hand-built rule
`RS percentile (63-session) ≥ 0` accepted over the artifact's own map universe
returned `matched 2326 · not matched 0 · unavailable 266 · error 0 · evaluated 2326 of 2592`
with 12 match controls carrying both the open and the shortlist handoff, and the
page printed "In words: a name is kept when all of these hold: RS percentile
(63-session) is at least 0 on a 0 to 100 scale."

Measured board repair: `.lab-board` scrollWidth **4127px → 1515px** against a
clientWidth of 1515 (page height +860px for a board that is now fully visible).

## 4. What still fails, and what was not done

| Item | Status |
| --- | --- |
| `tools/test_lab_render.cjs` — "IPO map copy explains the display and missing measure" | **Fails, pre-existing and unrelated.** The test wants `source.includes("What you see: one dot per name")`; `ui/js/lab.js` has said "What you see: one dot for each name" since an earlier wave. The assertion in the same file that this pass *did* break ("Lab disclosure uses plain English") now passes. Not repaired here: changing the test expectation or the copy is a separate call. |
| `tools/lab_render_check.cjs` | **Fatal, pre-existing and stale.** It waits on `.lab-page-head`, which the current Lab renderer does not create, so it times out at `lab_render_check.cjs:35`. Proven identical on the previous artifact `ux_comprehension_20261007_orch34.html` and on orch35 (same fatal, `passed: 0`), so this pass changed nothing. Its selectors (`.lab-queue-item`, `.lab-type-column h3`) also predate the current board. |
| The audit's "Lead with a visual cohort/event board and a selected stock" (§3 Lab row) | **Partly done, deliberately not completed.** The board is now fully visible, grouped and labelled, and the Lab opens with purpose → tabs → first result. Making the IPO cohort / EP events artboards the *opening* surface was not done: the tab strip is a set of in-page anchors over one long page, and `lab_render_check.cjs` and `s16_lab_artboards.cjs` both require every artboard to be mounted and sized — turning the anchors into real tabs would fail both. A reorder of the stacked artboards is the honest next step, and it needs its own evidence. |
| The screener counts readout keeps its ` · ` separators | `tools/s68_cold_review.cjs` builds the expected string with those separators and asserts it appears in the rendered text, so the format is pinned by an existing evidence test. Left as is and reported. |
| Known-open from the previous pass | unchanged: the Focus Zone aligned `SIZE    …` readout keeps its dots; `18a`-style ids and row family stamps keep their codes with the meaning in `title` and the screen decoder; `tools/icons_test.cjs` expects `__ICON:` tokens that only exist before the build substitutes them. |

## 5. Evidence files

- `views/staging/ux_labscreener_20261007_orch35.html` — the artifact (sha above)
- `views/audit/ux_lab_screener_fix_orch35.json` — the 24 checks with their measurements
- `views/audit/s16_orch35/` — artboard pairing, overflow at 1600 and 1280, full-page captures
- `views/audit/lab_check_orch34/`, `views/audit/lab_check_orch35/` — the identical stale-fatal proof for `lab_render_check.cjs`
- `tools/ux_lab_screener_fix_check.cjs` — the checker itself

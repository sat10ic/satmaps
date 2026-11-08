# Gemini visual rebuild: required corrections

Date: 2026-10-02
Verdict: **REQUEST CHANGES. Implementation submitted; visual rebuild not accepted.**
Attribution-ID: attr-satmaps-root-gemini-visual-review-20261002-001

## Scope and evidence

This is a repair brief for the aesthetic executor, not permission to change trading logic or promote a release. Read `HANDOFF_AESTHETIC_PREVIEW_PARITY_2026-10-02.md`, `PLATFORM_SCOPE_PC_ONLY_2026-10-01.md`, and consolidated spec sections 14–19 before work. PC/laptop only. Feature/data work remains first; approved major preview fidelity is still required before release. Optional cosmetics remain deferred.

Reviewed source: `ui/js/lab.js`, especially `renderSelfCheck` and `renderEdgeReport`. Line references below describe the source reviewed on this date; locate symbols again if Luna changes nearby code.

Reviewed actual product screenshots: `views/audit/s35_runtime_stable_20261002_luna02/{today,record,new-listings,health,lab,drawer-kmcshil}.png`.

Pinned product: `views/staging/market_map_s35_no_persist_20261002.html`; SHA256 `4767E8AC6007D5635DBDF8704914BE6C1849319E47B12089062C32C10F299618`; embedded session 2026-10-01. This is a staging candidate, not the accepted owner release.

Additional executor evidence now exists in `views/audit/s35_map_breadth_20261002_luna02/` (`runtime.json`, `map.png`, `breadth.png`). Root has not yet visually reviewed that new packet. Do not describe it as root acceptance.

Compare directly against current `design/previews/newsprint_screens.html`, `newsprint_lab.html`, `newsprint_effects.html`, their linked stylesheets, and the current drawer/Lab18a–18g reference images. References govern presentation, not market values. Keep real Flow; do not replace it with an incomplete reference implementation.

Evidence limits: root inspected source and actual PNGs, but did not independently rerun browser interactions in this review. Source defects below are confirmed by inspection; required interaction and visual-state tests are still open. Passing unit tests or the author's receipt does not establish whole-tool acceptance.

## Preserve these improvements

- The drawer is cleaner, with legible candles and right-side level labels.
- Lab overview is closer to the preview's structure.
- IPO, Record and Health expose their separate source dates and stale states. Preserve these warnings.
- Preserve explicit unavailable era comparisons and studies not run. Never draw preview curves as real results.
- Preserve Cards hierarchy, Flow, two Moves/Plans tabs, all five Moves, desktop accessibility, and engine gates.

## Required corrections, in priority order

### G01 — Critical: self-check displays fixed results and invented states

**Certain, source:** `ui/js/lab.js:172`, `renderSelfCheck`.

- Queue status is derived from `r.row === 1`: row 1 becomes KEEP; all other rows become BLOCKED. That is not a source verdict.
- Result identity and row are fixed to HVC_RECLAIM / BEAR / E2 / P6 / row 01.
- The heading always prints n=285, mean R +0.7349 and CI [+0.256, +1.313], including when `lab.selfCheck` is absent.
- Missing CI draws a fallback interval at x=340–540. Missing/invalid mean becomes a dot at zero through `Number(c.meanR) || 0`.
- Fixed 160px SVG height can clip additional rows. Fixed scale can clip valid intervals outside the assumed range.

**Fix:** bind identity, counts, estimates, intervals and raw statuses to the admitted report. Keep historical raw verdict distinct from current engine approval. Missing information must say unavailable, without a substitute number or mark. Derive plot dimensions/domain from valid source rows, or disclose deliberate clipping with an accessible full view. Bind the pooled-scope caption to provenance; it is not a universal constant.

**PASS:** fixtures with missing report, missing/invalid mean, missing CI, valid zero, changed identity/counts and more rows show correct values or explicit unavailable states. No fabricated intervals or verdicts. Every valid plotted interval is visible. Current engine warning remains prominent.

### G02 — High: heatmap overstates data and cost basis

**Certain, source:** `ui/js/lab.js:282`, `renderEdgeReport`.

- Banner hard-codes run #7 and 74 KEEP cells; the renderer then deduplicates by family/regime/style. Parsed records and displayed cells are not the same count.
- Help text hard-codes 458 REJECT and 98 INSUFFICIENT without binding to current report metadata.
- Labels declare mean **net** R despite unresolved engine/cost-basis acceptance. An unsafe-engine warning does not establish that a displayed value is net of costs.
- Invalid/missing mean becomes a filled zero-valued cell. Missing n becomes 0. Numeric hit rate 0 becomes unavailable through `hitRate || "—"`.
- Grid uses a fixed regime/style domain and starts on EP/BEAR/E2 even if that cell does not exist. An absent KEEP record is unknown, not necessarily an untested/rejected cell.

**Fix:** show source/report date and distinct source headline, parsed-row and displayed-cell counts. Use the producer's admitted metric definition; if cost basis is unverified, label it honestly rather than inventing net/gross semantics. Validate finite values explicitly and preserve valid zero. Make domain/selection consistent with the admitted schema; disclose unsupported categories rather than silently dropping them. Do not compute new rankings or research verdicts.

**PASS:** changed report metadata updates labels/counts; duplicates do not inflate displayed-cell count; zero remains zero; missing/invalid stays unavailable; missing initial cell has an honest selection state. Negative values and unknown cells cannot be mistaken for positive validated results. No net-cost claim without source evidence.

### G03 — High: new-listings rows clip real information

**Certain, screenshot:** `new-listings.png` in the pinned runtime packet.

Secondary row copy, mini-chart level labels and the first row's View chart control are clipped/crowded. This is a product defect, not optional polish.

**Fix:** use content-driven row dimensions and a dedicated chart-label gutter. Keep source age, identity warning, pivot/stop information and controls visible. Do not hide facts to obtain cleaner rows. Coordinate DOM changes with Luna's IPO work.

**PASS:** all visible rows have readable secondary copy, non-overlapping labels and fully visible controls at the desktop capture size and a declared laptop viewport. Pointer and keyboard can open the same correct stock. Long names and unavailable levels do not overflow.

### G04 — Required: heatmap controls lack keyboard operation; sync claim is unproved

**Certain, source:** heatmap cells are click-only divs without focusability or keyboard handlers. The UI says hovering an 18b forest row selects the corresponding heatmap cell, but the reviewed renderers do not wire that interaction.

**Fix:** use native controls or a complete accessible grid interaction. Expose selected state and an accessible name with identity/value/status. Verify the advertised cross-panel sync end-to-end; if it is not implemented, remove the false present-tense claim and record the remaining requirement. Do not claim global absence solely from these functions.

**PASS:** keyboard and pointer select identical cells and inspector values, including unknown cells. Focus remains visible after selection/rerender. Any claimed forest-to-heatmap sync works with a recorded actual interaction. Full queue idea text is reachable without mouse-only hover.

### G05 — Required: source-fed strings enter raw HTML/SVG

**Certain, source; exploit not demonstrated:** family/regime/style/policy/idea strings are interpolated into `innerHTML` in the reviewed Lab renderers, including the inspector and SVG labels.

**Fix:** use textContent/native nodes or context-appropriate escaping for all source strings. Do not rely on current report contents being benign. Preserve numerical formatting and whitespace intentionally.

**PASS:** fixtures containing `<`, `>`, `&`, quotes and non-ASCII names render as text, not markup. No executable attributes/elements are created by those values.

### G06 — Required: drawer still needs paired reference acceptance

**Certain, screenshot; state coverage unverified:** KMCSHIL has clean candles and right labels, but the reviewed state does not visibly show the reference's full-width shaded level bands. Its risk/reward bar is thin and crowded, particularly the withheld-sizing text. The last-close marker/caption hierarchy needs a direct comparison. This single image does not prove all chart states are broken.

**Fix:** reconcile actual eligible and gated drawers with the current reference: clean candle field, horizontal level bands where values are admitted, a dedicated right-label gutter, readable risk/reward bar and coherent last-close marker. Investigate conditional rendering before editing. Keep chart scale/date context accessible. Do not restore default overlay clutter.

**PASS:** paired reference/product desktop images show the agreed composition in admitted-level, gated, missing-level and overlay-on states. Long labels do not collide. EMA/AVWAP/volume/base controls still work. Frozen source levels, risk basis, sizing gates and hypothetical-target warnings are unchanged.

The pinned KMCSHIL screenshot shows last close 171.94, trigger 177.79, stop 128.48 and target 215.13. These are baseline observations, not future constants. Do not replace them with the COFORGE preview's values or its 4.1R.

### G07 — Required: whole-pack fidelity and plain wording are not proved

The receipt's D01–D10 PASS and blanket contrast/parity assertions are not independently accepted. A six-screen packet does not establish all Lab18a–18g, heatmap, drawer and interaction states.

**Fix:** compare each implemented screen to its exact current reference at matching viewports. Explain justified departures caused by unavailable data; do not silently replace required designs. Use short STE-based wording throughout touched screens, with technical identifiers/units retained in detail or a glossary. Explain what a number measures, its source date and scope. Do not claim formal ASD-STE100 certification.

**PASS:** before/reference/after pairs and a discrepancy table cover all required screens, not only attractive examples. Essential text/focus contrast is measured; dark-mode polish may defer, accessibility cannot. No unexplained clipped text, overlapping labels or mouse-only details. Words/Numbers retain their real behavior and use understandable labels/help; do not remove functionality based on aesthetics alone.

## Ownership boundaries

| Gemini may repair | Luna/main owns; coordinate, do not change |
| --- | --- |
| Layout, chart composition, text binding, escaping, keyboard/focus, truthful metric labels | Record/IPO source refresh and identity pipeline |
| Presentation of existing admitted data and unavailable states | NSE delayed integration, Screener/pattern/research producers |
| Preview discrepancy evidence and narrow presentation tests | Rankings, detectors, levels, costs, position sizing, engine gates |
| An isolated patch against an agreed source snapshot | Builder execution, canonical data writes, graph records and accepted-release promotion |

Today's detailed Direction strip is currently hidden (0×0). Do not unhide the entire obsolete band and reintroduce clutter merely to pass a probe. Coordinate any compact visible/accessible disclosure with Luna; it must use verified existing values.

Record/IPO stale dates are real producer limitations, not permission to relabel them current. The prior cold review also found analog payload differences. Luna is repairing determinism separately; do not attribute that defect to Gemini or claim whole-payload parity because levels.js was untouched.

## Work and acceptance contract

1. Coordinate a source snapshot and file ownership with the sole live Luna executor. Previous shared-source edits are preserved, but were not an isolated submission. Do not overwrite later Luna changes.
2. Work in an isolated patch/check-out under the agreed handoff. No second writer in the shared product tree, competing build, canonical data mutation, or release promotion. Any shared app.js/builder dependency needs explicit coordination first.
3. Preserve before evidence and original receipt. Add corrections; do not rewrite history into an earlier PASS. Record each issue's before/fix/after evidence.
4. Add bounded renderer fixtures for G01–G05. Cover missing data, valid zero, negative values, changed metadata, duplicates, long text, unsafe characters and absent initial selection. Tests must inspect actual displayed text/marks, not only successful function calls.
5. Coordinate one staging build through the existing safe build lease. Use the protected-state checks and `--no-persist --no-history` contract; do not infer that ordinary `--no-history` alone prevents writes.
6. Record actual desktop pointer/keyboard interactions, console/page errors and screenshots against the exact built hash. Compare references and product at matching sizes. Keep unavailable states honest and visible.
7. Reconcile source financial values and decoded chart data with the agreed baseline. Explicitly separate authorized producer changes from presentation changes. Any unexplained numerical difference fails acceptance.
8. Return a minimal patch, files/base hashes, test commands/results, before/reference/after screenshots, issue table and residual limitations. Main independently reviews before any DONE or stable-release selection.

## Required return receipt

For each G01–G07: status (fixed / pending / not applicable with evidence), exact changed symbol/file, before evidence, fix rationale, after evidence, test result and remaining limitation. Include build hash/session, capture viewport and source/report dates. Separate source-confirmed checks from actual runtime checks.

**Not acceptable:** mock values replacing missing data; source row numbers used as verdicts; untested sync promises; stale facts relabelled live; visual claims based only on unit tests; blanket math-parity claims; or a polished screenshot used as proof of every state.

Review completion means this brief was delivered. It does not mean Gemini's fixes, S17/S45, S35, the full graph or the accepted release are complete.

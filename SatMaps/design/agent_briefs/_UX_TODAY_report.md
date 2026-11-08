# UX overhaul brief 5: TODAY (executor report, Haiku 5.5, 8 Nov 2026)

Attribution-ID: attr-satmaps-ux-today-20261108-001 (work-log line appended to `SatMaps/design/MODEL_WORK_LOG.jsonl`, model `claude-haiku-5-5`).

## What changed (one screen, one viewport at 1600×1000)

- Stat row → one line: shared compact state (`StateCardCompact`, `web/src/components/StateCard.tsx`) plus three facts (`806 more fell than rose · Nifty 500 +1.0% today · 0 open trades`). Legacy verdict and W3 index moved to the state hover.
- Hero (24 px): `13 themes are busier than usual and climbing the ranks. Telecom led today (+3.6%, 4 of 7 up).` Computed in `todayWords.ts heroSentence`. No-theme variant: "No theme is both busier than usual and climbing today. <top> led (…)".
- Explainer line (one line, three terms): money-weighted, busier, climbing.
- Hero visual: theme river of the top six rows, money-weighted daily moves over 20 sessions, stacked by today's move, "today" marker, band colour matches the label swatch.
- Controls on one row: period, Themes/Industries, filter, "More filters" popover (8 sort options, Surging only, Edge engine only, chip-mark legend).
- Emerging: NEW cards only (CLASSIC moved to LAB › Retired). Top rows: NEW only (CLASSIC moved to LAB › Retired). Small groups toggle (68).
- Footer drawers: "What the words mean" (dead BEAR/BULL and health references removed) and "Older views (retired)" (five legacy views, last built date, "Open in LAB › Retired").
- LAB › Retired: `web/src/views/today/RetiredTodayViews.tsx` renders the classic cards, classic tick rows, legacy rail and v1 leaders board (same components, same data). Wired in `web/src/views/lab/LabScreen.tsx`.
- Edge verdict words (shared `VerdictStamp`, `EdgeDrawer.tsx`): EDGE "likes it", NARROW "narrow", WAIT "wait", CHECK "check", NO EDGE "no edge", THIN "thin trading". Raw code in title. Mapping `edgeVerdictWord` added to `plain.ts`, tested.
- Dead code kept, not rendered on TODAY: HealthGauge, LookRow, PlanCard, MiniCandles, SeqBars, Spark, HEALTH constant. `LeadersBoard.tsx` is imported nowhere (dead). `Rail` kept (rendered in LAB only).

## Step 0 inventory

Appended section 3.12 to `design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md` (before "## 4. MAP"): ED.tail.* (stock-drawer tail, theme drawer, 16 rows), ED.strip.* (4), ED.arch.* (6), ED.char.* (7), LD.* (4). Every row has file:line and its "duplicate of" column.

## Coherence (rules on this screen: file:line, window, minimum count, printed word)

| Rule on screen | file:line | window | min count | printed word / fix |
|---|---|---|---|---|
| Hero count | todayWords.ts heroSentence; emerging = todaySlice.ts:186-190 | today | 3 (producer, unchanged) | "N themes are busier than usual and climbing the ranks" |
| Emerging membership | todaySlice.ts:186-190 | today surge; 3M→5D climb | 3 (unchanged) | list unchanged (no before/after needed) |
| Every share bar and words | todayWords.ts SHARE_MIN_N | window in words | 5 | "k of n up today"; under 5 hatched, "n too small" (C-05, rule 3) |
| Top list order | TodayScreen.tsx ordered sort "strength" | today (selected) | 5 (MICRO_MIN) | header "ranked by return weighted by money traded, today" (C-12, rule 4) |
| INFLOW stamp | todaySlice.ts:65-92 | 3M, 1M, 5D, today ranks; 5-session breadth | 3 | hover "at least half of stocks rose over 5 sessions" (C-32) |
| "▲ N places in 3 months" | todaySlice.ts:76-77 | 3M→5D | none | hover states basis: top 3 / 20% leaders' return (C-05) |
| Leading/Gaining/Steady/Fading | todaySlice.ts:56-63 | older 1-month build | LOW_SAMPLE <4 | hover "Older rule (1-month build, not computed on this screen)" (C-31) |
| Reactor sort | TodayScreen.tsx SORTS | today | none | renamed "Most stocks surging first (share of stocks)" (C-21) |
| Surging only | TodayScreen.tsx filter | today | 1 member | label "Surging only (activity 5.0+)" |
| Unusual-activity dial | todaySlice.ts:172-181 | today | none | "UNUSUAL ACTIVITY", "usual day 3.15 · surge 5.0+" (bands unchanged) |
| Weak top-5 row | todayWords.ts reasonLabel | window in words | 5 | "ranked by return today; only k of n up today" (rule 5); fires on one row |
| Edge verdict stamps | EdgeDrawer.tsx VerdictStamp; plain.ts edgeVerdictWord | legacy | none | plain words, raw code in title |
| Market state | StateCard.tsx StateCardCompact; plain.ts stateSentence | today | — | one line; W3 and legacy verdict in hover |
| Breadth word | plain.ts breadthWord | today, above 50-day | — | "43 in 100 above their 50-day average: mixed" (unchanged thresholds) |
| Thin dot | todaySlice.ts THIN_DOT_CR | adtv | — | unchanged (₹50 lakh) |

Coherence rules 1-7 status:
1. One definition: TODAY shows money-weighted return only; market state is the compact StateCard only.
2. Windows: checker `windowless` = 0.
3. n<5 neutral: done on every share (rows, emerging, group stats, group drawer).
4. Rank basis on header: done (top list, emerging list, climb hover).
5. Weak top-5 reason: done; one row fires (#5 Other Financial Services, 10 of 23).
6. Inline explainer: one line under the hero defines money-weighted, busier, climbing. GAP: INFLOW, unusual activity and surge appear on the face without an inline definition (hover and "What the words mean" only).
7. No contradicting markers: stamp and ▲ on the same row each carry words.

OPEN (owner decision): the minimum counts still differ: emerging 3 (producer), share display 5, micro list 5, LOW_SAMPLE 4 (C-22, C-33). Display unified to 5. Changing the emerging rule to 5 changes which names appear, so it needs a before/after list and owner OK. Not produced.

## Visual

- Words on face (outside hovers and drawers, body text under the masthead excluded): 431 (459 including the 28-word masthead). The 180 budget applies to TONIGHT, MARKET, COMMAND, FLOW, IPO, SETUPS (VISUAL_STANDARD); TODAY is not in that list. Reported, not reduced further.
- Visuals on face (hand count, `density probe`): river 1, share bars 12, 10/20-session heat strips 12. Total 25. The state card is now a line (no strip), as the brief specifies.
- Motion: none added.

## Three-second gate (answers written from the captures before reading their text)

- Round 1 (`r1_1600.png`): FAILED. Bands tangled, colours too close, no clear today column. Redesigned: stacked by today's move, "today" marker, distinct palette.
- Round 3 (`r3_1600.png`): partial. Risers visible at the right edge; labels needed.
- Round 6 (`r6_1600.png`): PASS. Which themes moved: six bands rose at today's marker, largest (Telecom) nearest the line, legend colours link to names. Was it broad: yes, all six sit above the zero line.

## Checker (`check_screen.cjs today --round N`)

| check | r0 baseline | r7 final (1600) | r7 final (390) |
|---|---|---|---|
| windowless | 15 FAIL | 0 PASS | — |
| rankBasis / explainers / glyphMeanings / minN / weakReasons | 0 PASS | 0 PASS | — |
| fitsOneViewport | 1000 PASS | 1000 PASS | — |
| jargonHits | 2 FAIL | 0 PASS | — |
| NEW/CLASSIC toggles | 6 FAIL | 0 PASS | — |
| stamps | 1 FAIL | 0 PASS | — |
| min font / <12 / <13 | 10px / 57 / 79 FAIL | 11px / 7 / 74 FAIL | — |
| blueOutsideAct | 0 PASS | 0 PASS | — |
| console / page errors | 0 / 0 | 0 / 0 | — |
| overflow390 | 182 FAIL | — | 32 FAIL |
| duplicates | 0 PASS | 0 PASS | — |

Remaining FAIL reasons (not this screen's content):
- min font: all 7 recorded sub-12px examples are masthead stage labels (shared chrome).
- overflow390: a probe (`satmaps_overflow_probe.cjs`) found only the masthead nav link past 390 px. Page scroll width = 390, so no horizontal page scroll.

## verify_today.cjs (`tools/ux_overhaul/verify_today.cjs`): 16 of 16 PASS

Hero count equals emerging header count; hero leader equals top row; six cards; six rows; n<5 says "n too small" and 5+ does not (12 shares); weak top-5 row carries its reason; header states rank basis; More filters opens with 8 sort options and closes; "What the words mean" opens; "Older views" lists 5 with LAB link; row opens the group drawer; Escape closes; river on the face; 390 no horizontal scroll; controls inside the viewport.

## Tests and types

- `npx tsc --noEmit`: 0 errors (436 files), `_ux_today_tsc.txt`.
- `vitest run src/views/today plain.test.ts`: 3 files, 148 of 148 pass (`_ux_today_vitest.txt`). New: 13 in `todayWords.test.ts`, 2 in `plain.test.ts` (edgeVerdictWord).

## Captures

- Baseline r0: `design/screens/overhaul/today/r0_1600.png`, `r0_390.png`, `r0_1600_full.png`, `r0_1600_half.png`, `r0_check.json`.
- Final r7: `design/screens/overhaul/today/r7_1600.png`, `r7_390.png`, `r7_1600_half.png`, `r7_check.json`. Gate reference r6: `r6_1600.png`.
- Checker and verifier outputs: `design/agent_briefs/_ux_today_check_r0..r7.txt`, `_ux_today_verify_r1.txt`, `_ux_today_verify_r2.txt`.

## Not done / open

1. Masthead sub-12px labels and the masthead link past 390 px are shared chrome, not changed.
2. Words on face 431 (TODAY not in the 180 list); not reduced further.
3. INFLOW, unusual activity and surge have no inline explainer on the face.
4. Emerging minimum count 3 vs display 5: owner decision (before/after list needed).
5. `ARMED_WORD` constant in the Edge READY branch still prints the old word; not verified.
6. LAB › Retired section rendered by code only (tsc clean); not captured in a browser.
7. Hero river labels omit "%" (checker: unit-less numbers are not flagged); units implied by the caption.
8. Legacy `takeLabIntent("legacy-v1")` auto-open on TODAY removed; LAB has no route to it yet.

## Assumptions

- "edge engine: likes / narrow / …" read as EDGE → "likes it".
- "Last date" on Older views = the data date of the block's own file (setups session, monitor verdict "since", today_slice session).

Risks: the river is a 150 px visual; its legend carries the answer when bands are thin. The LAB host and the 390 layout were verified by compile and probe, not by a full visual review.

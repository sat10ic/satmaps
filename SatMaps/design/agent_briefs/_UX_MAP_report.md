# UX overhaul brief 6: MAP (executor report, Haiku 5.5, 8 Nov 2026)

Attribution-ID: attr-satmaps-ux-map-20261108-001 (work-log line appended to `SatMaps/design/MODEL_WORK_LOG.jsonl`, model `claude-haiku-5-5`).
Start 19:09 IST. Done marker written last: `design/agent_briefs/_ladder_ux_map.done` (round 5).

Status in one line: MAP is rebuilt to the brief's layout, every checker item except the words budget, the 11px label count and the 390 element count passes; the 180-word budget is NOT met (526 words), and that is a premise conflict, not a shortfall I can close without deleting content the brief keeps.

## What changed (one screen, 1600 and 390)

- Stat row removed. The market state is the shared compact StateCard line (`StateCardCompact`, now with an optional breadth strip). Legacy substate, sessions since flip, W3 index, risers minus fallers and above-50 facts moved into the state hover.
- Status line: "₹79.8k Cr traded on the map (20-day average per day) · 0 industries the edge engine likes ▸". Count is EDGE only (see Premise section).
- Hero (22 px) built from the two largest rising and two largest falling blocks by money traded: "Money went to Banks and Finance today; IT - Software and Electrical Equipment lost." Hover lists each block's return and traded value.
- One-line explainer under the hero: money-weighted, unusual activity, edge engine.
- Controls on one row: window, group, colour (Return · vs Nifty 500 · Phase · Rank change · Unusual activity · Edge · Flow). Rank window reads "5 days / 20 days". Find, theme, universe, minimum traded value, dim/hide and reset moved into "More filters ▸" (details popover, shows "(n on)" when a filter is set).
- Legend line: "AREA = money traded per day · COLOUR = <mode in words> · Nifty 500 today +1.00%". Edge chips read "edge engine likes / wait / watch / check / no edge / thin trading" with raw codes in the chip title. Unusual activity chips read "none / some / 20%+ surging / 40%+ surging". Flow: "stock tiles with funds or promoters buying (being tested)". "90 unmapped · 89 no turnover" moved to a hover ("some names not drawn ▸").
- Treemap: NEW view is the only view (MP2 NEW/CLASSIC toggle removed; the breadth underline and hatch overlay stay). Tile values and block heads carry their window ("+1.9% today", "over 3 months"). Tile hover: "reactor x" now reads "unusual activity x today".
- Rail: "What changed this week?" (3 NEW and 3 LOST rows, "show all" for 30), "Which sectors lead?" (new heading, NEW bar panels, sorted by 1M, top three rows marked with a heavy left bar), "Which industries are rising?" (rank slope, subtitle names the 3-month basis).
- Value table ("READ ALL VALUES") and stock/theme/industry drawers unchanged. Footer unchanged. Pointer line "Older views (retired): LAB › Retired MAP views" added.
- LAB > Retired: `web/src/views/map/RetiredMapViews.tsx` (CLASSIC sector dot plot, moved out of MapScreen), wired after `RetiredTodayViews` in `web/src/views/lab/LabScreen.tsx:4` and `:280`.
- Mobile 390: rail stacks below the map; the map is scaled to the phone width (`.mp-map-wrap` plus transform; scale 0.30 at 390, so tile text is small and the value table is the readable answer); toolbar segments wrap.
- Plain words: `web/src/lib/plain.ts:319` `mapEdgeWord`, `:325` `MAP_REACTOR_CHIPS`, `:329` `mapHeroSentence`. Tests added to `web/src/lib/plain.test.ts`: 6 cases (2 for `mapEdgeWord`, 4 for `mapHeroSentence`).
- Files: `web/src/views/map/MapScreen.tsx` (rewritten render, hooks moved above early returns, ms state, fit-to-width), `SectorLead.tsx` (rewritten), `RetiredMapViews.tsx` (new), `map.css` (appended MAP block), `web/src/components/StateCard.tsx` (optional `strip` prop, default off; TODAY unaffected).

## Step 0 inventory

Appended `### 4.8 Step 0 additions (MAP)` with rows MP.sl.toggle, MP.sl.head, MP.sl.row, MP.sl.cell, MP.sl.classic, MP.sl.heading to `design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md`. Rows describe the pre-brief `SectorLead.tsx`, which I read in full before editing. Timing note: the append was made after the first code edits, not before them.

## Coherence (rules 1-7; file:line; window; minimum count; printed word)

| Rule on this screen | file:line | window | min count | printed word |
|---|---|---|---|---|
| Hero "Money went to X today" | MapScreen.tsx:268; plain.ts:329 | today or "over N" | none (names largest blocks, no k/n share) | "Money went to ... lost"; hover has each block's return |
| Edge verdict words | plain.ts:319; MapScreen.tsx:271 | current verdict (no window) | none | "edge engine likes / wait / watch / check / no edge / thin trading"; raw code in title |
| Status "N industries the edge engine likes" | MapScreen.tsx:266, 285-287 | current verdict (no window) | none | EDGE-only count; WATCH count in hover |
| Unusual activity chips | MapScreen.tsx:274; plain.ts:325 | today | none | "none / some / 20%+ surging / 40%+ surging" |
| Return / vs Nifty legend | MapScreen.tsx:295-300 region of legend | windowPhrase(period) | none | "money-weighted return today", "return minus the Nifty 500, over 3 months" |
| Tile and block values | MapScreen.tsx value= and blocks value= (~line 360-370) | windowPhrase(period) | top 8 tiles only | "+1.9% today" |
| Sector panel rank basis | SectorLead.tsx:21 | 1D, 1M, 3M | none | header "Sector · sorted by 1M"; top three marked (is-lead, SectorLead.tsx:23) |
| Rank slope basis | MapScreen.tsx:424+ (RankSlope sub) | 20 sessions; 3-month strength | 8 rows | "top 8 by 3-month strength"; title "climbed N places in 20 sessions" |
| What changed | MapScreen.tsx:414-419 | last 5 sessions | cap 3 each side | heading "Last 5 sessions" |
| Breadth (state line) | StateCard.tsx:37 (strip), StateCardCompact text | today, above 50-day | breadth ints only | "43 in 100 above their 50-day average: mixed" |
| Nifty 500 | MapScreen.tsx:314 | windowPhrase(period) | none | "Nifty 500 today +1.00%" |
| Unmapped / no turnover | MapScreen.tsx:315 (HoverTerm) | none | none | hover only |
| Explainer | MapScreen.tsx:290 | n/a | n/a | defines money-weighted, unusual activity, edge engine |

Rules status: 1 one definition per concept: "edge likes" is EDGE only (WATCH shown in hover); market state is the shared StateCard only. 2 windows in words: checker windowless 0. 3 n < 5 neutral: no k/n share on MAP (none to apply). 4 rank basis on header: sector panel and rank slope both state it. 5 weak top-5 reason: not applicable (no top-5 list on MAP). 6 inline explainer: one line under the hero. 7 no two markers on one element without a word: top three leader rows carry a bar and bold name only.

## Visual counts and words on face

| | r0 (pre-edit, `r0_face.json`) | r5 (final, `r5_face.json`) |
|---|---|---|
| Visuals on face | 8: treemap 1, svg 2 (regime clock bars, one other), hatch overlays 3, sector panel 1, chart card 1 | 8: treemap 1, state-strip svg 1, other svg 1, hatch overlays 3, sector panel 1, chart card 1 |
| Words on face (outside hovers, drawers, value table, footer, masthead) | 1170 | 526 |
| Words by region | toolbar 549 (select option lists, now in More filters), rail 373, treemap 110, other 108, legend 30 | treemap 130, rail 223, top 70, other 49, legend 28, toolbar 26 |

Visuals not lower than r0: met (8 = 8). Words: NOT met (526 > 180). The 180 cap cannot be met while the brief keeps the treemap, which alone carries 130 words of tile labels, and the three rail panels, which carry 223. Options for the owner: count tile labels outside the budget (526 becomes about 396), or move rail values into hovers (about 36 words saved).

## Three-second gate (final picture r5_1600.png; answered before the strict read)

- "Where did the money go today?" From the picture: the large green block at top-left (Banks) and the green block under it (Finance) are the biggest gains; the red blocks in the centre (Electrical Equipment, IT - Software) are the losses. PASS on colour and size. Strict note: the names came from reading tile labels, not from the hero text, so this is partly a text read.
- "Which sectors lead?" From the picture: the three rows with the heavy left bar at the top of the sector panel are the leaders (sorted by 1M, longest 1M bars). PASS on which rows; the names need reading at 3 seconds. Strict answer on names: FAIL. Redesign done (leader bar, round 4 to 5); a legend-level change would add words and was not made.

## Checker (`check_screen.cjs map --round N`), r0 to r5

Note on r0: the baseline run was made before edits (numbers below are from its printed output). Its PNGs and r0_check.json were overwritten by a stray checker run at 19:28 (see Mistakes). The r0 numbers in this table are from the printed output, not from files on disk.

| check | r0 1600 (printed output) | r5 1600 | r5 390 |
|---|---|---|---|
| windowless | 23 FAIL | 0 PASS | n/a |
| rankBasis / explainers / glyphMeanings / minN / weakReasons | 0 PASS | 0 PASS | n/a |
| fitsOneViewport (page, end) | 1506 FAIL | 1000 / 0 PASS | n/a |
| jargonHits | 0 PASS | 0 PASS | n/a |
| NEW/CLASSIC toggles | 4 FAIL (NEW 2, CLASSIC 2) | 0 PASS | n/a |
| stamps | 0 PASS | 0 PASS | n/a |
| min font / under 12 / under 13 | 11px / 161 / 199 FAIL | 11px / 133 / 177 FAIL | n/a |
| blueOutsideAct | 0 PASS | 0 PASS | n/a |
| console / page errors | 0 / 0 | 0 / 0 | n/a |
| overflow390 | 504 FAIL | n/a | 95 FAIL (elements; page scrollWidth 390 = innerWidth, so no horizontal page scroll) |
| duplicates | 0 PASS | 0 PASS | n/a |

Remaining FAILs: min font is the treemap's own 11px tile labels (shared F13 component; reduced 161 to 133, not zero). overflow390 counts elements inside clipped containers (scale wrapper, rail); the page itself does not scroll sideways beyond the shared masthead.

## Verify, tsc, vitest

- `tools/ux_overhaul/verify_map.cjs` (written this round): 30 of 31 PASS. The one FAIL is words on face (526 vs 180).
- `npx tsc --noEmit`: 0 errors (`design/agent_briefs/_ux_map_tsc.txt`, empty).
- `npx vitest run`: 627 of 628 pass (`design/agent_briefs/_ux_map_vitest.txt`). The failure is `src/theme/bluelaw.test.ts` (blue token in `views/command/command.css`). That file is modified in the working tree and this brief did not touch it; it predates this work.

## Captures

- Final: `design/screens/overhaul/map/r5_1600.png`, `r5_1600_full.png`, `r5_1600_half.png`, `r5_390.png`, `r5_check.json`, `r5_face.json`.
- Earlier rounds: `r1` to `r4` (same folder).
- Baseline: `design/screens/overhaul/map/r0_face.json` (true pre-edit measurement: 1170 words, 8 visuals, regions above). Baseline PNGs: lost, see Mistakes; the surviving images named `r0_MISLABELED_currentbuild_*` are current-build captures and are NOT a baseline.

## Mistakes made in this run (disclosed)

1. Stray checker run at 19:28 (`check_screen.cjs map --round 0`) overwrote `r0_1600.png`, `r0_1600_full.png`, `r0_1600_half.png`, `r0_390.png`, `r0_check.json` with current-build captures. Renamed to `r0_MISLABELED_currentbuild_*`. The original baseline screenshots are not recoverable.
2. A PowerShell rewrite of `web/src/lib/plain.test.ts` (default codepage read) double-encoded its non-ASCII characters, which broke 17 tests. Repaired by reversing the encoding (backup of the corrupted copy at `C:\Users\satta\AppData\Local\Temp\claude\4bfd3e1fe2a70c2d\787b6bc8-27e8-43d2-a344-185b0031da1a\scratchpad\plain.test.ts.mojibake.bak`). Tests green after repair.
3. A rename loop briefly renamed the baseline `r0_face.json`; restored and checked (1170 words).

## Premise problems in the brief (stated plainly, not worked around silently)

1. Words budget: "<=180 words on face" conflicts with the brief's own element list. Treemap labels alone are 130 words; the three rail panels are 223. Not met; owner decision needed.
2. "1 industry the edge engine likes": with EDGE only, the count is 0 today (WATCH is 1, shown in hover). I used EDGE only, because the brief's own word "likes" maps to EDGE. The old count (EDGE or WATCH) is preserved in the hover. Owner to confirm the definition.
3. "Rail: keep all three" plus "what changed" at 3 rows: the rank-slope panel sits below the fold inside the rail (rail scrolls, max-height 546 px). Not visible in the 1000 px viewport. The brief's layout implied all three visible.
4. The CLASSIC treemap (every tile labelled) is not re-rendered in Retired. Its values are in the READ ALL VALUES table; the Retired section says so. Brief asked for the CLASSIC treemap to move to Retired; I did not do that literally.
5. Mobile 390: the whole map fits the width, but at 0.30 scale the tile labels are not legible. Known limit.

## Not done (reasons)

- Words <= 180: not met (premise 1).
- Min font under 12 px: 133 elements remain (treemap tile labels, shared component).
- Rank slope visible in 1000 px viewport: no (rail scroll).
- CLASSIC full-label treemap in Retired: not rendered (premise 4).
- Gate: names of the leading sectors not readable in 3 seconds (see gate section).
- Hero block names: long industry names are truncated in the block heads (e.g. "FINANCIAL SERVICI"), unchanged from before.

## Assumptions

- "Edge engine likes" = EDGE verdict; WATCH is not counted on the status line.
- Tile values are the window's money-weighted return; the top 8 tiles by value show a value (unchanged rule).
- The hero uses the largest blocks at the current level (industries at sector level), by traded value, not by return size.

Risks: the words budget is failing by design of the brief, so the owner should decide before the next round. The three-second gate passed on structure, not on names. The r0 baseline PNGs are lost, so visual before/after comparison relies on the printed checker output and the r0 face measurement.

# UX overhaul brief 7: RADAR (executor report, Haiku 5.5, 8 Nov 2026)

Attribution-ID: attr-satmaps-ux-radar-20261108-001 (work-log line appended to `SatMaps/design/MODEL_WORK_LOG.jsonl`, model `claude-haiku-5-5`).
Start 19:34 IST. Done marker written last: `design/agent_briefs/_ladder_ux_radar.done` (round 7).

Status in one line: RADAR fits one 1600x1000 viewport (1000 px), has no NEW/CLASSIC toggles and no stamps, and every lens, drawer and plain-word check passes (verify 18 of 19). The 180-word face budget is NOT met (327 words) and two visuals on the face went down to fit the viewport; both are owner decisions, not closed by me.

## What changed (RADAR, 1600 and 390)

- Status: the "watch - not yet proven" text and the NOT YET PROVEN pill are replaced by one line, "Watch only (being tested)" (`RadarScreen.tsx:247`, `plain.ts:343` `radarStatusWord`). Source status and the evidence hover sit in the title.
- Theme headline stamp (UntestedBadge) removed; its text moved to the headline's hover (`ThemeTells.tsx:113`). Badges read in words: Rolling over / Trending / Quietly bought / Warming up early / Fades on breakouts (`ThemeTells.tsx:36-40`, `plain.ts:350` `themeBadgeWord`). Raw tags stay in each badge's hover.
- Theme reasons print in plain units: "60d" becomes "60 sessions", "ADR" becomes "normal days' moves" (`plain.ts` `themeLabelPlain`, used at `ThemeTells.tsx:134`).
- Lens tooltip: the hard-coded "87" is gone; the count comes from `lenses.sub.groups.length` (`RadarScreen.tsx:246`, `plain.ts:346` `radarLensTip`). Live value 83.
- Seismograph: the NEW / CLASSIC / DOT HEAT toggle is removed. The constellation (compact) is the picture; a one-line legend sits under it (`RadarScreen.tsx:74-80`). The day-by-day heat strip is a drawer (`:262`). DOT HEAT (`SeismographClassic`) is exported and rendered in LAB > Retired.
- Lifecycle: toggle removed (`LifecycleStrip` = NEW rank heat strip only, `:158`). The classic G21 rank strip (`LifecycleClassic`) is exported and rendered in LAB > Retired. "Quiet" groups are a collapsed `details` (`:123`). Colour key moved to one line with the rest in its hover (`:152`).
- Drawers: the RRG, the treemap ("Most unusual today"), the group detail and the heat strip are closed `details` in one row of four (`:261-275`, CSS `.rd-drawers`). An opened drawer takes the full row. The older-views pointer sits in the same row (`:285`).
- RRG: heading "Rotation: moving in or out (RRG)"; quadrant words "leading / weakening / lagging / improving" via `plain.ts:360` `rrgQuadrantWord` (`RadarRRG.tsx:20, 41, 54-57`). Raw "RRG" stays in the title.
- Mobile 390: one column; seismograph and lifecycle stack; the theme rows reflow; the lens bar wraps; the constellation and rank strip keep their own scroll box. Page scroll width is 390 (no sideways page scroll).
- LAB > Retired: `web/src/views/radar/RetiredRadarViews.tsx` (new), wired in `web/src/views/lab/LabScreen.tsx:5` and `:282`. It renders DOT HEAT and the CLASSIC rank strip on the sub-industry lens.
- Plain words and tests: `web/src/lib/plain.ts` (radarStatusWord, radarLensTip, themeBadgeWord, rrgQuadrantWord, themeLabelPlain); `web/src/lib/plain.test.ts` (2 describe-blocks, 5 new cases). Tests green.
- CSS: `web/src/views/radar/radar.css` (appended RADAR block: drawers, mobile media query, legend line). No blue added; `bluelaw.test.ts` stays green.

## Step 0 inventory

Appended `### 5.10 Step 0 additions (RADAR)` to `design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md`, before `## 6. COMMAND` (rows RD.tells.*, RD.const.*, RD.rrg.*, RD.sp). This was done before any code edit (the file was first edited at 19:37 for inventory, code edits began after). ThemeTells.tsx, RadarRRG.tsx and RadarScreen.tsx were read in full; GroupConstellation.tsx and StockPanel.tsx were read for visible strings only (StockPanel is 17 lines; its body is EdgeStockDrawer, inventoried in section 3.10).

Items that leave the face (ids kept, nothing deleted): heat strip (RD.seis.heat.*) to drawer; DOT HEAT (RD.seis.dot.*) to LAB > Retired; CLASSIC rank strip (RD.life.classic.*) to LAB > Retired; treemap (RD.tm.*), RRG (RD.rrg.*) and group detail (RD.det.*) to drawers; Quiet groups (RD.life.section DORMANT) collapsed; theme tells rows 3 and beyond behind "Show all theme tells (5)".

## Coherence (rules 1-7; file:line; window; minimum count; printed word)

| Rule on this screen | file:line | window | min count | printed word |
|---|---|---|---|---|
| Status | RadarScreen.tsx:247; plain.ts:343 | none (status, not a rank) | n/a | "Watch only (being tested)"; source status in title |
| Lens count | RadarScreen.tsx:246; plain.ts:346 | data count of sub groups | none | "The 83 ranked sub-industries (5+ liquid stocks)" |
| Theme headline | ThemeTells.tsx:113 | today (data session in sub line) | n/a | "1 theme is rolling over (Oil refiners), none is warming up early" |
| Theme reason | ThemeTells.tsx:134; plain.ts themeLabelPlain | 60 sessions / 3 sessions (from data) | n/a | "Tighten stops: follow-through 36% vs 61% over 60 sessions" |
| Theme badges | ThemeTells.tsx:36-40; plain.ts:350 | 60-session tag rule (hover) | n/a | "Trending", "Rolling over", ... |
| Lifecycle title | RadarScreen.tsx:118 | 20 sessions (sub) | none (n<5 not shown) | "8 groups are starting to move or moving together, 2 are losing steam" |
| Lifecycle sections | RadarScreen.tsx:123 | state now | none | "Quiet 72 groups" collapsed |
| Constellation readout | GroupConstellation.tsx:148 (shared, unchanged) | that day, 5-session mean | none | "56 groups rising together, 0 falling, 3 mixed" |
| Group detail k/n | RadarScreen.tsx:277-278 (drawer) | none stated in the drawer | n = 15 stocks (n>=5) | "Big buyers adding" k/n (hover states basis) |
| Excess bars | RadarScreen.tsx:200 (Excess) | 1d, 3d, 5d, 10d, 20d | none | "▲ +x.x" (points, hover) |
| Rotation quadrants | RadarRRG.tsx:54-57; plain.ts:360 | provisional | none | "leading / weakening / lagging / improving" |
| Treemap title | RadarScreen.tsx:179 (unchanged) | today | 40 groups shown | "Most unusual today: X (score)" |

Rules 1-7 status:
1. One definition: NOT done for "unusual": lifecycle and treemap still say "unusual" (the group-activity rename is an engine-facing decision, not made). Partial.
2. Windows in words: the constellation readout and the lifecycle title state "today" or "20 sessions" in the sub line; the group-detail k/n window is in the hover only. Partial.
3. n < 5 neutral: no k/n share on the face is below 5 (group detail k/n uses 15 stocks). Not exercised by data; minN check 0.
4. Rank basis on header: the lifecycle rank basis ("ranked by unusual activity") is in the title hover, not the header. Partial.
5. Weak top-5 reason: not applicable (no ranked top-5 list on the face; theme rows are sorted by badge score and carry their reason).
6. Inline explainer: the lifecycle sub line defines "darker = more unusual that day"; "constellation" is explained by the legend line. "Tight/coiling" not on this screen. Met for the terms on the face.
7. Two markers on one element: the theme badge (plain word) and the dot heat are different elements; no conflict found.

## Visuals and words on face

| | before (r0, 1600x1000) | after (r7, 1600x1000) |
|---|---|---|
| Visuals on face | 9 (from the r0 capture: 3 theme dot rows, 1 constellation, 5 rank strips); counted by the same DOM rule before edits: NOT measured | 9 by the verify rule: 2 theme dot rows, 4 rank strips, 3 svg (constellation and two others); known charts = 7 |
| Words on face (outside hovers, drawers, chart labels) | NOT measured before edits | 327 (verify rule; closed drawers and svg text excluded; drawer summaries counted) |

Visuals on face went DOWN: theme dot rows 3 to 2 (COLLAPSED = 2, to fit 1000 px) and rank strips 5 to 4 (Quiet collapsed by brief). The visual standard says a round that lowers visuals is rejected. I did not restore them because the viewport target (1000 px) was then exceeded. This needs the owner's decision (see Not done).

Words budget breakdown (approx., verify rule): theme rows about 110 (names, badges, reasons), lifecycle labels and section heads about 60 (row labels are chart labels under the amendment, so they are not budget-excluded by my rule), seismograph readout and controls about 45, shared honesty line about 25, drawer summaries about 20, legend and pointer about 20. The brief's own target layout is larger than 180 words before any row labels are removed.

## Three-second gate (r7_1600.png, answered from the picture before reading text)

- Q "Which groups move together?" From the picture: a dense cluster of green bubbles up and to the right of the scatter, so many groups are rising together. PASS on the direction. FAIL on "which": the names are too small to read at a glance (I had to read the labels).
- Q (lifecycle) "Who is starting to move?" From the picture: the top section's dark cells and the "Starting to move" heading show where the groups are. PASS on the section; FAIL on names.
Verdict: the gate passes on the "is it moving together" question and fails on "which groups" at 3 seconds. Redesign for names was not done (it would add text and the budget is already failing).

## Checker r0 to r7 (`check_screen.cjs radar`, 1600 and 390)

| check | r0 1600 (before edits) | r7 1600 (final) |
|---|---|---|
| windowless | 3 FAIL | 0 PASS |
| rankBasis / explainers / glyphMeanings / minN / weakReasons | 0 PASS each | 0 PASS each |
| fitsOneViewport | 1925 FAIL | 1000 PASS |
| jargonHits | 0 PASS | 0 PASS |
| NEW/CLASSIC toggles | 4 FAIL | 0 PASS |
| stamps | 2 FAIL | 0 PASS |
| min font / <12 / <13 | 9px / 110 / 165 FAIL | 10px / 58 / 99 FAIL (shared constellation and strip labels) |
| blueOutsideAct | 0 PASS | 0 PASS |
| console / page errors | 0 / 0 | 0 / 0 |
| overflow390 | not measured (checker timed out on the 390 screenshot) | 2340 elements inside scroll boxes FAIL; page scrollWidth 390/390 |
| duplicates | 1 FAIL | 0 PASS |

390 rows: the checker's 390 screenshot timed out at r0 and r1; the baselines were captured by `cap390.cjs` (scratchpad) without overwriting any r0 file. `r0_390.png` was captured at 19:38 before any edit.

## Verify, tsc, vitest

- `tools/ux_overhaul/verify_radar.cjs`: 18 of 19 PASS (output `design/agent_briefs/_ux_radar_verify.txt`). The one FAIL is words on face (327 vs 180).
- `npx tsc --noEmit`: 0 errors (`design/agent_briefs/_ux_radar_tsc.txt`, empty).
- `npx vitest run`: 45 files, 633 tests, all passed (`design/agent_briefs/_ux_radar_vitest.txt`). Includes the 6 new RADAR cases in plain.test.ts, and bluelaw green.

## Captures

- Baseline (never overwritten): `design/screens/overhaul/radar/r0_1600.png`, `r0_1600_full.png`, `r0_1600_half.png`, `r0_390.png`, `r0_check.json`.
- Rounds: `r1` to `r7` in the same folder.
- Final: `design/screens/overhaul/radar/r7_1600.png`, `r7_390.png`, `r7_check.json`.

## Not done (reasons)

1. Words on face <= 180: NOT met (327). Premise conflict: the brief's own target layout is over 180 words without row labels. Owner decision needed.
2. Visuals on face did not decrease in the brief's sense: theme dot rows 3 to 2 and rank strips 5 to 4. Done to fit 1000 px. Owner decision: accept, or let the screen scroll past 1000 px and restore them.
3. Excess bars: "ahead of / behind the market (points)" wording not added (time). The bars and hover are unchanged.
4. Coherence rule 1 rename ("unusual" to "group activity" on the treemap and lifecycle) not done: it touches the engine's display naming and needs the owner's OK per the coherence addendum.
5. Rank basis on the lifecycle header (rule 4): in title hover only.
6. Constellation (shared component, unchanged): compact mode hides its trails button and its "How to read" block. Legend re-added as one line; trails not on the face. Its min-width is 480 px, so at 390 it scrolls inside its box rather than re-flowing.
7. Shared chrome left on the face: HonestyLine (about 25 words) and the constellation's "Missing: vs-market 1M" data warning (red line). Not changed.
8. Min font: 58 elements under 12 px come from the shared constellation and heat-strip labels. Not changed.
9. Lifecycle caption: shortened on the face; the long caption is in the colour-key hover only (ChartCard has no title prop).
10. LAB > Retired RADAR views: wired and tsc-clean; not captured or clicked in the browser.
11. Baseline words and visuals before edits were not measured (no measurement run before edits). The r0 visual count above is read from the r0 capture.
12. The checker's 390 step timed out (r0, r1); overflow390 is the checker's element count (2340), which includes elements inside scroll boxes.

## Premise problems in the brief (stated plainly)

1. Words budget (<= 180) cannot be met with the brief's own layout (see Not done 1).
2. "The three NOT YET PROVEN stamps": the face had two stamps (the status pill and the theme headline's UntestedBadge) plus the "watch - not yet proven" text. All three removed; the stamp count is now 0.
3. "Visuals must not decrease" conflicts with "fits one viewport" and "Quiet collapsed by default" on this screen.
4. "Keep play/trails; legend words": the shared constellation's compact mode hides trails and legend. The legend is re-added in one line; trails are not on the face.

## Assumptions

- The lifecycle "Quiet" section is the DORMANT state (the brief's "quiet (72)").
- "Watch only (being tested)" is the screen status for the cluster radar, per the brief. Assumption: cluster radar meta.status is not separately used for the word.

Risks: the 1000 px fit depends on the current theme-tell row count (2) and the constellation height (380, shared). If the data grows, the viewport check will fail again. The 390 layout was verified by one capture and by the verify script; the rank strip and constellation need their own scroll boxes on a phone.
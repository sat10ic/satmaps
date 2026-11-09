# V2 LAB report (overhaul v2 grammar pass), 9 Nov 2026

Designer and executor: claude-opus-5-5 (cloud). Brief: `design/ux_overhaul/briefs/V2_LAB_2026-11.md`, written before the code. Common brief: `_CLOUD_V2_EXECUTOR_COMMON_2026-11-09.md`. Dev server: 5206. Checker rounds: 20 (before) and 21–25.

## Question
"Is the edge working, and how sure are we?"

## Three-second read of v2_r5_1600 (read from the picture before its text)
- (a) The ladder has no green squares. One long block of black squares sits on UNTESTED and one rust square sits on CONTRADICTED. Answer: nothing is proven.
- (b) In the outlined "bumpy · now" column, the only green cell is new listings (PROMISING). EP is a plain cell. Three lanes collapse into one hatched line with no cases. The dip-buy ledger row sits left of zero in every mood.
- (c) The study forest clusters on the dashed zero line, and almost every range crosses it.
- (d) In the dip-buy dumbbells, every solid dot (last 40 trades) sits left of its hollow dot (all history) and below zero, so results are worse lately. The sentence says the brake has too few sessions to judge.
- Accepted at r5. Rejected rounds:
  - r1: green was painted from the interval sign, so EP looked like "works" while its payload word is UNTESTED.
  - r2: evidence words rendered as stamps, and cell labels were truncated.
  - r3: 202 face words.
  - r4: the 390 view overflowed the LAB body.

## What changed
- `#lab` keeps `LabScreen`; the body was rebuilt. The face has four parts:
  - masthead, honesty line and a 40 px StateRibbon band with a two-tier headline (`decision_strip.state.effective_state` large, `state.router` small)
  - the hero sentence
  - four blocks, each a picture:
    1. Evidence ladder: one square per lane on the PROVEN / PROMISING / UNTESTED / CONTRADICTED rungs. Next to it, the paper race: a stacked bar of scored / waiting / unscorable entries plus a 0-of-20 track.
    2. Lane × mood heat strip with the "bumpy · now" column outlined. "In this state" is the default; one click shows "all states".
    3. Study forest: dot plus likely range per study, with family cells as hollow dots.
    4. Live dip-buy dumbbells by day type, the brake sentence and the brake curve.
  - one explainer line, eight closed drawers and the LAB › Retired index.
- Drawers mount only on open. The v1 sections are unchanged inside them: Every lane (with `RungChip`), Every study, Ledger detail (v1 F12/F2 ChartCards), Engine, Feeds and detectors (a status-square strip added), Pullback map, Feature registry, More research.
- LAB › Retired:
  - The seven `<RetiredXViews />` mount lines and their imports are byte-identical, and still direct JSX lines at 8-space indent in `LabScreen.tsx`. Each component's API is untouched.
  - Only the look changed: the views sit in a closed `details[data-el=LB2-RETIRED]` as an index list (rule rows, ▸/▾, moved date) and each opens in place.
  - `RetiredIpoViews` exists but was never mounted. I left that to the IPO executor because it needs IPO props.
- New files:
  - `web/src/views/lab/labV2.ts` (pure data)
  - `labV2.test.ts` (12 tests)
  - `LabV2Face.tsx`
  - `lab-v2.css`
  - `tools/ux_overhaul/verify_lab.cjs`
- Edited: `web/src/views/lab/LabScreen.tsx`.
- Shared files: none edited. The checker does not run on Linux (its playwright and Chromium paths are hard-coded to Windows), so I ran a path-patched copy from my scratchpad (`check_screen_linux.cjs`). The shared `check_screen.cjs` was not changed.

## Kill list applied (v1 `LabScreen.tsx` line refs)
- Boxed answer → type hero (:179-183).
- Black `.cm-h` bars → off the face; restyled to a rule inside the drawers (:187, 214, 258, 266, 275, 305, 330).
- 45-row ladder table and the dashed rung stamps → the ladder (:186-210, :121-138).
- Raw lane ids → plain names in the hover (:200).
- Studies table → forest (:213-254).
- 40-word ChartCard captions → the face draws the same data without captions (:40-41, :51).
- ON/OFF chip → sentence (:266).
- Feed chip wall → a status strip in the drawer (:281-287).
- Door grid → drawer.
- Eight Retired cards → index drawer (:273-280).

## Datapoint ledger
- 37 v1 inventory ids in, 37 placed (face, hover or drawer). 0 dropped. The table is in brief §6.
- New on the face:
  - by-mood strip (`decision_strip.lanes[].by_mood`, `snipe_ledger_summary.byMood.*.last40`)
  - paper race (`lane_ledgers.lanes[*].n_frozen / n_open / n_unresolvable / n_void / net_r.n`)
  - band (`mood_calendar`, `decision_strip.state`)

## Visuals and words
- Visuals on the face:
  - v1 at 1600×1000: 0. Only the table was in view; the full page was 12,382 px.
  - v2: ribbon, 45-square ladder, race bar, need track, 3×3 mood cells with dot and range, 8 forest rows with 6 family dots, 5 dumbbells, brake curve.
- Face words: 169 (budget 180; svg, chart labels, hovers and closed drawers excluded). Per block: band 12, hero 13, block 1 about 20, block 2 about 25, block 3 18, block 4 about 40, explainer 20, drawer row 21.

## Checker (`check_screen lab`, patched copy) r25 = v2_r5
- PASS: windowless, rankBasis, explainers, glyphMeanings, minN and weakReasons all 0; fits one viewport (page 1000); toggles 0; stamps 0; blueOutsideAct 0; console/page errors 0/0; duplicates 0.
- FAIL, but by design or shared:
  - jargonHits 1: the evidence word "UNTESTED" in the block 2 legend. LAB is the screen where evidence words belong.
  - Min font 11 px on 6 elements: the shared masthead stage labels.
  - overflow390 22: all inside `.sm-root`, the shared masthead (TONIGHT has the same).
- Baseline r20 = v2_r0: windowless 12, page 12,382, jargon 75, stamps 204, console 2 (one 404 from PullbackMap candles, one negative rect width), overflow390 1,281, duplicates 5.

## verify_lab.cjs
40 of 40 PASS (`design/screens/overhaul/lab/v2_interaction_checks.json`). The checks cover:
- **Band:** ribbon 120 cells at 1600 / 40 at 390, 40 px tall, today outlined.
- **Ladder and race:** hero counts match provenance; rung counts and square counts are recomputed from the payload, and CONTRADICTED holds live-source lanes only; race totals equal the lane_ledgers sums.
- **Mood strip:** n < 20 cells are hatched with no dot; the today column is the effective mood; the scope button works; every lane is drawn or named.
- **Forest and dumbbells:** one row per study, plus the family dot count; dumbbell rows equal the day types that have trades.
- **Face rules:** scope word on every list header; no black bars, stamps or tables on the face; words ≤ 180; every block has a visual; height ≤ 1000.
- **Drawers:** all 8 are closed, each opens and renders; the lanes drawer has 45 v1 rows.
- **LAB › Retired:** 7 views listed and one opens.
- **390:** no overflow or scroll-overflow in `main.lb2`, minimum font 12 px.
- **Errors:** no page errors.

## Tests
- `npx tsc --noEmit`: 0 errors on the final run. Mid-session, errors from holdings, today and tonight files appeared and cleared; they were other executors' work and I did not touch them.
- `npx vitest run src/views/lab src/theme`: 49 of 50 passed. The one failure is the known baseline: `lab_provenance.test.ts`, because `pa_dials/phaseb/selection.json` is not in the snapshot.
- `labRung.test.tsx`: 3 of 3 pass (`RungChip` unchanged).
- Full `npx vitest run --config ux_verify.config.mts`: 748 of 750 passed. Failures:
  - `lab_provenance.test.ts` (the baseline above)
  - `src/views/today/todayV2.test.ts > dayType thresholds`, in the TODAY executor's folder, not touched by me.

## Captures
- `design/screens/overhaul/lab/v2_r0..v2_r5_{1600,1600_full,1600_half,390}.png` and `v2_rN_check.json`. These are copies of checker rounds r20–r25; no file was overwritten.
- `v2_face_verify_1600.png`, `v2_drawers_1600.png`, `v2_retired_1600.png`.

## Rule notes (display only, nothing re-graded)
- `lab_provenance.json` marks WASHOUT and PRESENCE CONTRADICTED with `maturitySource` = history. Under the standing rule (CONTRADICTED only from live paper), LAB draws them on the UNTESTED rung with a rust ring ("a history study said no"). The payload word stays in the hover and in the drawer (`FAILED · history study`). The local session may want the payload to carry this split itself.
- Block 2 shading follows the payload's evidence word, not the interval. EP in the bumpy mood has its whole range above zero but word UNTESTED (q 0.16), so it is drawn plain.
- `snipe_ledger_summary.byMood.stormy` is numerically identical to `byState.FLUSH`, so stormy is defined as phase FLUSH. Displayed as is.
- Study face words come from the existing `formatStudyVerdict` ("No edge seen", "Not confirmed", "Not yet proven"). The block header carries the pooled rule: "near zero = unproven, not rejected".

## ASK LOCAL
- No study in `lab_provenance.json` is conditioned by mood (`state_used` pooled for all 8). Needed: per-mood cells for each study, so block 3 can show the by-mood split. Until then the block is labelled "all states (studies are pooled)".
- `lab_provenance.lanes[].by_mood` and `lane_ledgers.lanes[].byMood` have n = 0 in every mood (0 scored paper fills). This is not a missing field; it fills when paper trades resolve.
- `design/data/evidence_cells.json` is not served under `web/public/data`. LAB reads the same five cells from `decision_strip.lanes[].by_mood`. Serve the file only if LAB should read its `verdict_by_state`.
- `mood_calendar` history is large-cap basis only. The ribbon is labelled "large-cap mood".

## Not done / unverified
- Owner sign-off: not done.
- The checker's three red rows are the shared masthead and the LAB evidence word, explained above. I did not fix the shared masthead.
- Drawer contents are the v1 sections restyled only (no black bars). They are not redesigned, by intent.
- Dark mode was not captured.

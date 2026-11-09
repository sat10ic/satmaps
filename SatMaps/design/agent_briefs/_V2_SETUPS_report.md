# V2 SETUPS report (overhaul v2 grammar pass), 9 Nov 2026

Designer and executor: claude-opus-5-5 (cloud session). Brief: `design/ux_overhaul/briefs/V2_SETUPS_2026-11.md`, written before any code. Common brief: `design/agent_briefs/_CLOUD_V2_EXECUTOR_COMMON_2026-11-09.md`. Dev server: port 5204 (started and stopped by me). Payload session: 2026-11-08.

## What the capture answers in three seconds (read from `v2_r5_1600.png` before its text)
- (a) The mood is bumpy for small and mid caps, and sunny for large caps. The ribbon shows sunny stretches giving way to bumpy and stormy cells recently.
- (b) 1118 names narrow to 8 on the desk; the funnel bars show this.
- (c) PCJEWELLER is first with a report card of 63. The bars step down to 27.
- (d) The dot swarm shows the 8 desk names sit in the middle of the 128 report cards, not at the top.
- (e) The weak point of most rows is "big buyers: not tracked". Three rows show "base: weak" instead.
- (f) Chhirag is the only coach that works in a bumpy market (one green bar). Umang is being tested. Manas, the coach of all 8 desk names, has no proof yet in a bumpy market.
- (g) Past triggers mostly hit their stop: a tall rust column at −1, labelled 55 in 100. The leader dip-buy paper trades lose money in this mood (a rust bar left of zero).

## Kill list applied (brief §3)
All twelve rows of the brief's kill list are gone from the face. Each is replaced as the brief says.
- The boxed banner and the StateCard became the band.
- The tile funnel became one SVG funnel.
- The black "TONIGHT'S DESK" bar and the strict/near toggles are gone.
- The uppercase 9-column table became ranked rows with visuals.
- The first row no longer opens by default.
- Repeated row text is gone (the checker's duplicates went from 5 to 0).
- The verdict pill, the boxed coach cells and the ✓/✗ gate chips are gone from the face.
- The 11 drawer buttons became 5 drawers.
- The paragraph hero became one sentence plus one action line.

Nothing was deleted. The v1 desk table (with its strict toggle), the v1 funnel tiles and the v1 coach band are all inside "Read all values". `DeskCard` opens under a row when the row is clicked.

## Datapoint ledger result
Brief §6 lists every v1 inventory id (SU.*) plus the r13 additions: 25 rows in, 25 rows placed, 0 missing. Where each kind of datapoint went:
- **Face:** v1 face values are on the face as visuals.
- **Hovers:** row details, old order, legacy verdict, style text.
- **Drawers:** all v1 panels.
- **New on screen:** three items that v1 never showed. They are `deskBoard[].gates` (a five-gate strip in the opened card), the 128-stock report-card distribution, and `ledgerSummary.byMood`.

Datapoint changes to report:
- "First sell" is no longer a face number. It is the ▷ mark on the price ruler; the value is in the ruler hover, the opened card and the Read-all-values table.
- The strict/near filter is no longer a face toggle. Tier is encoded per row (a hollow rank means one gate near) and the toggle is in Read all values. `NEAR_MISS_READY` is 0 tonight.

## Per-mood data (checked before printing any "in this state" figure)
- **Real:**
  - `decision_strip.lanes[].by_mood` (5 lanes).
  - `setups.json ledgerSummary.byMood` for the leader dip-buy paper ledger: bumpy, last 40 trades, 5 sessions, mean −0.35 risk-units, 25 in 100 won.
  - `evidence_cells.json` holds the same lane cells and nothing per setup type.
- **On screen:**
  - Block 3 prints "in this state · studies to 3 Nov" with a one-click "all states" that shows sunny/bumpy/stormy bars per coach.
  - Block 4 prints the ledger "in this state · last 5 sessions (40 trades)" with a one-click switch to all states (3709 trades).
- **Pooled, said so:** the desk list, the trigger strip and the setup-type drawer print "all states (no per-mood data yet)". The reason: `setupTypeEdge[].state_used` is "pooled" for every type and `since.all` has no mood.
- **Assumption:** coach ↔ lane mapping.
  - Manas ↔ A1_PULLBACK_RECLAIM
  - Umang ↔ EP_8_12_GAP
  - Sakata/Homma ↔ WASHOUT
  - Chhirag ↔ IPO_SHALLOW_NARROW

  The lane name is in each coach row's hover. PRESENCE has no coach; it is in Read all values.

## Counts
- **Face words** (svg, chart labels, hovers and the footer disclaimer excluded; the shared honesty line is not counted):
  - v1 r13: 300+ (counted by eye from the table rows and coach cells).
  - v2: 178 (budget 180), from the verifier's counter and `words.cjs`.
- **Visuals on the face:**
  - v1: 3 kinds. Five mini funnel bars, 8 score bars, and one four-bar sub-score set (first row only).
  - v2 (verifier): 45 visible SVGs plus the ribbon, 8 score bars, 4 square counts and 2 hatch tracks. They are:
    - ribbon, funnel, 128-dot swarm
    - 8 score bars, 8 sub-score sets, 8 sketches, 8 price rulers
    - coach lift bars, 4 fired-checks bar charts, square counts
    - 215-dot trigger strip, ledger bar, ruler key

  Every block carries a visual.

## Checker (`check_screen.cjs setups`, rounds 30–35; copies at v2_r0…v2_r5)
- r30 = v2_r0 (v1 before). Fails:
  - jargon 9
  - min font 10 px
  - overflow390 3
  - duplicates 5
- r35 = v2_r5 (final). PASS:
  - windowless, rankBasis, explainers, glyphMeanings, minN, weakReasons: 0
  - fitsOneViewport: page 1000
  - toggles 0, stamps 0, blueOutsideAct 0
  - min font 12 px, 0 below 12
  - console/page errors 0, overflow390 0, duplicates 0
- Still fails: **jargonHits 1**, the phase word "bounce" in the band side line. It is kept on purpose, as on TONIGHT, DESK and the v1 R2 brief.
- Captures: `design/screens/overhaul/setups/v2_r{0..5}_{1600,1600_full,1600_half,390}.png` and `v2_r*_check.json`, plus `v2_card_open_1600.png`. The checker originals `r30`–`r35` are also in that folder; no existing file was overwritten.

## verify_setups.cjs
Rewritten from the brief's §7 manifest. Final run: **52 of 52 PASS**, output in `v2_interaction_checks.json`. The checks cover:
- coherence gates
- two-tier headline = effective_state; ribbon 120/40 cells, 40 px, today outlined; backdrop line
- hero numbers = `tiers.STRICT_READY` / `deskBoard` length
- funnel = payload counts and monotone
- swarm = 128 report cards, 8 inked
- rows in graded order; bar width = `score_0_100`; buy and stop = `plan`
- desk header carries "ranked by" and "all states (no per-mood data yet)"
- coach rows: lift bar exactly when n ≥ 20; verdicts carry the mood; fired totals = `teachers.json`; squares = desk rows per coach; the "all states" click works
- trigger dots = `since.all`; stop dots = `stats.stopped`; share labels match the payload
- ledger = `byMood.bumpy.last40` and all states = `byLane.LEADER_PULLBACK.all`
- no bars, pills, chips or tables on the face; blue law; ≤ 180 words; fits 1000
- five drawers open; Read all values keeps the v1 table, toggle, lanes and day types
- a row opens its card with the five-gate strip and no ✓/✗ chips; a name opens the stock drawer
- 390: 40 ribbon cells, no horizontal overflow; no page errors

One run (after round 34) failed once with a timeout waiting for a drawer. The next two runs passed 52/52; I count that failure as flaky.

Runner note: the checker and verifier `require` a Windows Playwright path. I ran them with the shared preload shim already in the session scratchpad: `NODE_OPTIONS=-r <scratchpad>/pwshim.cjs`. The verifier launches its own browser when `UX_CDP` is not set.

## tsc / vitest
- `npx tsc --noEmit`: 0 errors. Mid-session, errors appeared only in `views/holdings` and `views/today` (other executors); they were gone by the final run.
- `vitest src/views/setups src/theme`: 4 files, 52 of 52 passed. This includes the new `setupsV2Data.test.ts` (10 tests) and the untouched `setupsFace.test.tsx`.
- Full `vitest run --config ux_verify.config.mts`: 57 files, 752 of 753 passed. The 1 failure is the known baseline `src/views/lab/lab_provenance.test.ts` (`pa_dials` not in the snapshot).

## Files
- **New:** in `web/src/views/setups/`:
  - `SetupsV2.tsx` (face components)
  - `setupsV2Data.ts` (pure functions)
  - `setupsV2Data.test.ts`
  - `CheckBars.tsx` (gate chips redrawn as band strips plus the five-gate strip)
  - `sketches.ts` (setup sketch data moved out of SetupsScreen)
  - `setups-v2.css`
- **Edited:**
  - `web/src/views/setups/SetupsScreen.tsx`: v2 face; drawers grouped into 5; Read all values; watch cards use CheckBars; `SK` imported.
  - `web/src/views/setups/EngineBoard.tsx`: `DeskItem.gates`; DeskCard uses CheckBars instead of GateChips.
  - `tools/ux_overhaul/verify_setups.cjs`: rewritten.
- **Shared-file edits:** none (App.tsx, lib, components, theme, check_screen untouched).
- **Not mounted (left in place):**
  - `GateChips.tsx`: nothing imports it now.
  - `web/src/views/SetupsView.tsx`: older code, no import anywhere in `web/src`; `App.tsx:78` mounts `views/setups/SetupsScreen`. Candidate for the dead-code queue.
  - `rowChips.tsx`: not rendered on SETUPS (IPO and EP use it); untouched.

## ASK LOCAL (payload needs; honest fallbacks are on screen)
- `setups.json setupTypeEdge[]`: emit `byMood` per setup type (net R at 15 sessions, n, CI) from the snipe/since ledgers joined to `mood_calendar`. Today every type is "pooled", so the desk and the type drawer say "all states (no per-mood data yet)".
- `setups.json since.all[]`: add the trigger session's effective mood, so the trigger strip can be filtered "in this state".
- `decision_strip.lanes`: name the coach (or teacher) of each lane, so the coach ↔ lane assumption becomes a payload field.
- `A1_PULLBACK_RECLAIM` and `WASHOUT` lanes have 0 resolved fills in every mood. Manas, the coach of all 8 desk names, therefore shows "Not enough proof yet".
- `mood_calendar`: small/mid mood history. The ribbon is large-cap mood only (legend says so).
- `deskBoard[].backdrop.L7` is null for all 8 rows.

## Rules that look wrong (display only; nothing changed)
- The desk is the strict-gate list re-ordered by the report card, not the report card's top. Desk graded ranks are 3…119 of 128, and the top report card (GMMPFAUDLR, 74) is not on the desk. The swarm makes this visible; whether the report card should select and not only re-order is an owner decision.
- The soft "path" gate is FAIL for all 8 desk rows (shown in the opened card's five-gate strip).
- Every desk row is a Manas pullback, while the leader dip-buy paper ledger in a bumpy market is −0.35 per trade (CI −0.53 to −0.09) over the last 40. The decision strip's implication favours pullback reclaims. Flagged, not judged: the ledger rule and the setup type are different definitions.

## Not done / unverified
- Owner sign-off: not requested; this is executor evidence.
- The opened `DeskCard` keeps its v1 boxed grammar (it is the drill-down). Only its gate chips were replaced.
- Drawers keep their v1 panel grammar (black `mk-ph` headers inside the drawers), allowed by the common brief.
- 390: the checker's 390 capture is viewport-only; I checked the full-height 390 render in a scratch capture. The weak-label text fits at 12 px.
- No commit made (orchestrator commits). No `TASKS.md`, work log or spec written.

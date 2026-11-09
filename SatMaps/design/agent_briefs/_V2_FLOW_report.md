# V2 FLOW report (overhaul v2 grammar pass), 9 Nov 2026

Designer and executor: claude-opus-5-5 (Claude Code, cloud executor). Brief: `design/ux_overhaul/briefs/V2_FLOW_2026-11.md` (written before code). Binding brief: `design/agent_briefs/_CLOUD_V2_EXECUTOR_COMMON_2026-11-09.md`. Dev server 5201 and headless Chromium (CDP 9301) were started by me and stopped by me.

## Question
"Which strong stocks are coiling tight, and which groups are coiling together?"

## What the capture answers in three seconds (`design/screens/overhaul/flow/v2_r6_1600.png`, read from the picture before its text)
- Most of the list is not tight. The stacked bar is a long pale "loose" part plus a beige "near" part, then a thin dark tight/ultra slice at the right. Above that slice sits a small rust hatch: the few names that are both tight and strong.
- Groups: the ranked rows show which industries have dot clusters inside the shaded right-hand (tight) zone. Pharma, chemicals, finance, industrial products, auto components and consumer durables carry the dense clusters and the rust dots. Oil and Gas are small groups that are fully coiled. The heat strips show whether each group's stocks rose together over 20 sessions; the vertical stripes line up across rows on market-wide days.
- Edge cases: block 2 lists all 18 tight-and-strong names, each with its rust dot near the right end of the ruler and a long strength bar. ALGOQUANT is the tightest.
- Mood: bumpy for small and mid caps, sunny for large caps.

## What changed
- `#flow` still mounts `FlowScreen` (`web/src/views/flow/FlowScreen.tsx`). The face is rebuilt in the t2 grammar: band, hero, two numbered question blocks and a quiet drawer row. The data logic for the ladder and the scatter is unchanged.
- Band: the two-tier mood headline (effective state for small/mid caps; the large-cap line with phase and sessions since the washout) and a 40 px StateRibbon of 120 sessions (40 at 390). The breadth sentence moved to the headline hover.
- Hero:
  - `coilSentence` (unchanged).
  - A verdict line: "Not enough proof yet in bumpy markets · a coil is a watch signal, not an entry." The hover explains why: there is no coil lane and no by-mood study.
  - A stacked bar: loose 355 · near 193 · tight 44 · ultra 17, tighter to the right, with a rust hatch for the 18 tight and strong names. It replaces the 2×2 number grid.
- Block 1 "Which groups are coiling together?" is a set of ranked small multiples: 37 industries with 5 or more names, in two newspaper columns, ranked by share coiling. Each row has:
  - a share bar with "k/n";
  - a dot strip of every name on a shared tightness axis, tighter to the right. The coiling (≤25) and tight (≤15) zones are shaded, with a dashed line at 25. Filled = strong, hollow = not strong, rust = tight and strong.
  - a 20-session heat strip of the share of the industry's stocks up each session.
  The 17 groups under 5 names fold into one hatched row, "17 small groups · n too small" (`data-unranked`), and every name is still drawn.
- Block 2 "Which names are tight and strong?" is ranked rulers: all 18 names, ranked by tightness. Each row has a tightness ruler (40 → 0, bands at 25/15/10, with a ring when the name is in the tightest zone), the score, and a strength bar with ticks at 75 and 85. The footer line reads "Not on this list: 43 tight names that are not strong yet".
- Five closed drawers:
  - **Coil map by industry**: the whole v1 treemap, rail, zoom and hover, unchanged. Clicking an industry name on the face opens it already zoomed into that industry.
  - **Coil ladder by group**: v1, with its replay.
  - **Tight base vs strength**: v1 scatter, table and controls.
  - **Read all values**: one line per industry with every count, plus the small groups, the breadth sentence and the missing note.
  - **How to read**: the v1 text plus the full v1 explainer.
- A name or dot anywhere on FLOW now opens the shared `StockOverlay` and still calls the app's `selectSymbol`. In v1, a scatter-dot click only set a store selection that the FLOW route never rendered, so the click had no visible effect.
- New files (all in `web/src/views/flow/`):
  - `flowV2.ts`: pure helpers (stack counts, group rows, swarm, axis, heat colour, words).
  - `flowV2.test.ts`: 8 tests.
  - `FlowV2Blocks.tsx`: Band, Block, StackBar, GroupMultiples, EdgeRulers, ValuesList.
  - `flow-v2.css`.
- Edits:
  - `FlowScreen.tsx`: the face, drawers, overlay, and the `HOW_TO_READ` prefix "Coil map by industry:".
  - `CoilMap.tsx`: additive `initialZoom` prop.
  - `tools/ux_overhaul/verify_flow.cjs`: rewritten from the manifest. It writes `v2_interaction_checks.json`; v1 `verify_flow.json` is untouched.
- Untouched: `lib/conceptCoil.ts`, `lib/coilLadder.ts`, `CoilLadder.tsx`, `flow.css`, all payloads, `web/tools`, every other screen.

## Shared-file edits
None. `plain.ts` was not edited: the FLOW words are constants in `flowV2.ts`. `tonight-v2.css` is imported read-only, as MAP v2 does.

## Data per block (file:field)
| block | data |
|---|---|
| Band | `decision_strip.json state.effective_state / small_mid_state / router`, `tonight_mood.mood`; `market_state.json phase.value`, `days_since_flush.value`; `mood_calendar.json sessions` (via `deskData.buildRibbon`); `setups.json regime.breadthPct` (hover) |
| Hero | `setups.json flowCohort[].rmvTrue, rsPct` via `buildCoil` (`counts`, `rows[].tight`); verdict `moodVerdictWord(undefined, MOOD_OF_STATE[effective_state])` |
| 1 | `buildCoil.inds[].{name,n,coiling,tight,prime,edge,share,med,medRs,arr}`; `today_slice.json groups.industry[].up20` (last 20 entries) |
| 2 | `buildCoil.edges[].{s,ind,rmvTrue,tight,rs,prime,rvol,toPivot,tier}` (the last four only in the row hover) |

## Kill list applied (brief §3)
| v1 element | result |
|---|---|
| Boxed StateCard line (`FlowScreen.tsx:217-222`) | replaced by the band |
| 9-term explainer paragraph (`:225`) | one 3-term line; the full text is in How to read |
| "ALL INDUSTRIES" uppercase bar and chip legend (`CoilMap.tsx:70-83`) | moved off the face (inside the map drawer only) |
| Treemap hero (`:84-120`) | moved to a drawer; block 1 small multiples replace it |
| KPI 2×2 grid (`:146-151`) | replaced by the stacked bar |
| Three-line edge sentences, 6 of 18 visible (`:152-163`) | replaced by 18 ruler rows |
| Bordered drawer boxes (`FlowScreen.tsx:228-232`) | one quiet row |

## Datapoint ledger
- Count in = 50: 48 FL.* inventory ids plus the v1 compact state line and the v1 explainer. Count out = 50.
- Every id has a face, hover or drawer place (brief §6). Nothing went to LAB › Retired, because every v1 view stays live in a drawer.
- New on the face: the industry 20-session up share (`up20`). Before, it was only inside the ladder drawer, as 10 cells.

## Counts (before → after; same counter as TONIGHT/MAP v2: svg, `[data-chart-label]`, hovers, closed drawers, shared footer and honesty line excluded)
- Face words: v1 r0 224 → v2 131 (budget 180). Counting chart labels too (industry names, symbols, share labels, axis words): 283.
  - Industry names and symbols carry `data-chart-label` as the row labels of the small multiples and the ruler chart. This is the same rule as the MAP tile names (visual standard amendment 19:50).
- Visuals on the face:
  - v1: 1 (the treemap, with its per-name squares).
  - v2: 150 in total.
    - Band and hero: 1 ribbon; 1 stacked bar with the rust hatch.
    - Block 1: 37 share bars, 38 dot strips and 37 heat strips (20 cells each).
    - Block 2: 18 tightness rulers and 18 strength bars.
  - Every block carries at least one visual. This counts the number of panels, and it rises.

## Rounds (checker round numbers 20+, copied to v2 names)
- v2_r0 (checker r20): v1 before-capture on today's data. 609 names; the treemap face is all rust.
- v2_r1 (r21): first build. Readable. Defects:
  - masthead labels at 11 px
  - 390 overflow (masthead plus the stacked-bar labels)
  - duplicate column header
  - block 2 strength bars clipped at the right
  - two-line headers
- v2_r2 (r22): masthead fixed, rulers narrowed, headers shortened. At 390 the "tight / ultra" labels collided.
- v2_r3 (r23): 390 legend re-flows, the stock overlay is wired, and the strength ticks changed from rust to grey so rust means only "tight and strong" (rule 7). At 390 the dot strips scaled to about 2× and rows were tall.
- v2_r4 (r24): the coiling zone is stronger and has a dashed 25 line; 390 rows use native-size strips. The checker flagged two ellipsised industry names at 390.
- v2_r5 (r25): names wrap at 390. Checker clean.
- v2_r6 (r26, final): added the "tight (15 or less)" zone key. All four answers are visible from the picture. Accepted.

## Checker (`check_screen.cjs flow`, v2_r6 = r26)
- All 15 PASS:
  - windowless, rankBasis, explainers, glyphMeanings, minN and weakReasons: 0
  - fitsOneViewport: page 1000
  - jargon 0, toggles 0, stamps 0
  - min font 12 px, 0 below 12
  - blueOutsideAct 0, console/page errors 0, overflow390 0, duplicates 0
- v2_r0 (v1) also passed 15/15.

## verify_flow.cjs
- 44 of 44 PASS, final run after the r26 build. Output: `design/screens/overhaul/flow/v2_interaction_checks.json`.
- Captures it writes: `v2_verify_face_1600.png`, `v2_overlay_1600.png`, `v2_drawer_map_zoom_1600.png`, `v2_drawer_ladder_1600.png`, `v2_drawer_scatter_1600.png`, `v2_verify_390_full.png`.
- What it covers:
  - coherence gates
  - band mood equals `effective_state`
  - ribbon 120 cells at 40 px, today outlined
  - hero equals the payload; verdict carries the mood with no evidence word
  - stacked bar equals ULTRA/TIGHT/NEAR/LOOSE recomputed from `setups.json`; hatch = 18
  - block 1: 37 ranked rows ordered by share, one dot per name; 609 dots in total; the rust dots are exactly the 18; 20 heat cells per row; small row marked n too small and unranked
  - block 2: 18 names in tightness order, each with a ruler and a strength bar
  - rank and state words on both lists
  - no black bars, no ◆, no blue; fits 1000; 131 face words
  - five drawers closed at load; a block 2 name and a block 1 dot open the overlay
  - an industry name opens the map drawer zoomed into it; Esc returns to 54 treemap blocks
  - ladder rows; scatter plots 609; values drawer has 37 lines; How to read keeps the v1 text
  - at 390: no overflow, 40 cells, stacking order band → hero → bar → block 1 → block 2
  - no page errors

## tsc / vitest
- `npx tsc --noEmit`: exit 0 at my build rounds. Later runs showed errors only in other executors' folders (`views/map/RotationMap.tsx` 1, `views/tonight/TonightV2.tsx` 6; earlier `views/holdings`, `views/today`). There are none in `views/flow`. Not touched.
- `npx vitest run src/views/flow src/theme`: 4 files, 39 tests passed.
- Full `npx vitest run`: 56 files, 738 passed, 2 failed.
  - The failures are the known baseline `src/views/lab/lab_provenance.test.ts` and `src/views/today/todayV2.test.ts > dayType thresholds`. The second is in another executor's folder, mid-edit; I did not touch it.

## ASK LOCAL (payload needs; the screen shows the honest fallback meanwhile)
1. **A coil lane with by-mood evidence.** For example, a tight-base breakout ledger in `decision_strip.lanes[].by_mood`. Without it the verdict stays "Not enough proof yet in bumpy markets", both lists print "all states (no per-mood data yet)", and there is no one-click "all states" toggle.
2. **Tightness history per session.** `rmvTrue` per name, or coiling counts per industry, for at least 20 sessions. With it the screen can draw "is coiling spreading or fading" (a river or heat strip of coiling share) and the visual standard's "play" motion. Only today's `rmvTrue` exists.
3. **Small/mid mood history in `mood_calendar.json`.** The ribbon is large-cap mood only, as on TONIGHT and MAP.
4. **Optional: `up20` for flow-list members only.** The heat strip counts the whole industry (for example 129 pharma stocks); its legend says "of the industry".

## Data observation (not changed)
- `setups.json flowCohort[].rvol20` has a median of 0.17 on the 8 Nov snapshot; 473 of 609 names are below 0.3. `Likely:` this is the short Muhurat session (8 Nov) read as a full day.
- It shows only in hovers ("volume 0.2x its 20-day usual") and on the scatter drawer's Volume axis. The local data side should confirm the special-session masking reached `rvol20`.

## Not done / unverified
- **Owner sign-off.** Not done. This is the executor's gate only.
- **No "all states" one-click toggle.** No FLOW payload has per-mood data (ASK LOCAL 1). Lists are pooled and say so.
- **Pivot distance, setup tier and volume are not on the face.** They are in the row hover and the scatter drawer: "pivot" is on the coherence vocabulary list and would need an explainer, and the face is kept to 3 terms.
- **The tightest-zone ring is not labelled on the face.** The ring (12 names) is defined in the block 2 header hover and the row hovers.
- **One rule question, unchanged (display only).** Industries with 5 names rank above large ones on share (Oil 5/5, Gas 5/7). That is the min-n rule working as written (n ≥ 5). Pharma 28/49 is rank 6. A higher minimum, or ranking by coiling count, would put the big coiling groups first; that is an owner decision.

# V2 MAP report (overhaul v2 grammar pass), 8 Nov 2026 22:09–22:35 +05:30

Designer and executor: claude-opus-5-5 (Claude Code). Brief: `design/ux_overhaul/briefs/V2_MAP_2026-11.md` (written before code). Attribution-ID: attr-satmaps-v2-map-20261108-001.

## Question
"Where did today's money go, which groups are leading or losing, and is that new or continuing?"

## What changed
- `#map` still mounts `MapScreen` (`web/src/views/map/MapScreen.tsx`); its data logic is unchanged, its face is rebuilt to the v2 grammar.
- Layout: the TONIGHT/COMMAND v2 band (two-tier mood headline + 120-cell StateRibbon), a hero sentence plus a status line, then four numbered question blocks:
  1. **Where did the money go?** The treemap stays the hero (area = money traded a day, colour = return ramp). It is laid out at the column's own width (about 964 × 596), never scaled. Tile names are truncated with an ellipsis at 12 px or hidden to the hover. A quiet window row (1D…6M) and one caption line (crumbs, area, drawn ramp) sit above it. Colour-by, grouping, rank window, find, theme, universe and minimum traded value moved into one closed "Colour and grouping ▸" popover.
  2. **Which sectors lead, new or continuing?** 12 sector rows, each with:
     - the running lead over the Nifty 500 for 20 sessions (green above zero, rust below);
     - a zero-centred today bar;
     - a lead word: still leading / leading, fading / new: turning up / still lagging.
     A 20-cell mood strip above the bars shows the market mood each session.
  3. **Which industries are climbing the ranks?** A rank-slope strip on a shared #59…#1 axis. Hollow = 20 sessions ago, tick = 5 ago, solid = now. "new" marks a climb made mostly in the last 5 sessions.
  4. **What changed this week?** Two stacked bars: industries by phase a week ago and now. The two largest moves sit below as swatch → swatch pairs.
- Four closed drawers keep the v1 rail and the table:
  - Read all values (`ValueTable`)
  - Sector returns 1D · 1M · 3M (v1 `SectorPanels`)
  - All moves this week (v1 `NewLost`)
  - Sub-industries climbing (v1 `RankSlope` F12 dumbbell)
  The explainer line (3 terms) and the footer sit under the treemap.
- Removed from the face:
  - the boxed StateCardCompact
  - black rail headers with shadows
  - the black "READ ALL VALUES" bar
  - black crumb chips and the "INDUSTRY EDGE PANEL ▸" chip
  - the four segmented toggle rows
  - the boxed chip legend and "some names not drawn ▸" (now a hover on "money traded a day")
  - the SectorLead numbers table, the NEW/LOST chip lists, the paragraph explainer
  - the 0.30 transform at 390
- 390: band (40 cells), then the hero, then the treemap at phone width with **sector tiles only**, no scale (tap drills into a sector; industries are also in "Read all values"). Blocks 2, 3 and 4 follow at full width, then the drawers.
- New files:
  - `web/src/views/map/mapV2Data.ts` (pure functions)
  - `mapV2Data.test.ts` (5 tests)
  - `MapV2Blocks.tsx` (Band, Block, SectorHeat, IndustrySlope, PhaseShiftBlock)
  - `map-v2.css`
- Edits:
  - `plain.ts`, append-only: `MAP_V2_EXPLAIN`, `mapLeadWord`, `mapPhaseWord`, `mapEdgeStatus`, `mapFlowHero`. Tests added in `plain.test.ts`, 3 cases.
  - `MapScreen.tsx`: render, column-width layout, sector-only 390 level, drawers, the RankSlope window fix, "volume surge" wording.
  - `tools/ux_overhaul/verify_map.cjs`: rewritten from the manifest.
- Untouched: `views/today`, `views/command`, `views/market`, `views/tonight`, `views/desk`, `web/tools`, payloads, `SectorLead.tsx`, `RetiredMapViews.tsx` (LAB › Retired still mounts the CLASSIC dot plot), shared components (`F13NestedTreemap` restyled only by scoped CSS in `map-v2.css`).

## Data per block (file:field)
| block | data |
|---|---|
| Band | `decision_strip.json state.effective_state` (headline), `state.router`, `tonight_mood.mood`; `market_state.json phase.value`, `days_since_flush.value`; `mood_calendar.json sessions` (ribbon via `deskData.buildRibbon`). Hover keeps the v1 state facts (legacy regime/substate/sessions since flip, W3, risers−fallers, above-50) |
| Hero | `today_slice.json rows[].ret[period]`, `adtvCr` grouped at the current level; `mapFlowHero` ranks by return × money a day |
| Status | sum of `adtvCr`; `edge.json industries[].verdict[0]`: EDGE = "likes" (0), WATCH = "watches" (1). Verdict `moodVerdictWord(undefined, mood, 0)` = "Not enough proof yet in bumpy markets": `decision_strip.lanes` has no edge-engine lane |
| 1 | `today_slice` rows/groups, `edge.json` phase + verdicts, `structure.json` (flow mode), `readings.json` (tailwind bar at industry level), `monitor` (Nifty 500 windows) |
| 2 | `edge.json idx.sectors` + `idx.market` (cumulative money-weighted % since `idxDates[0]`, `web/tools/build_edge.py:421-430`); n = mapped stocks per sector from `today_slice`; mood strip from `mood_calendar.sessions` |
| 3 | `edge.json industries[].rank` (61 sessions, `rankDates`); from = `rank[L-21]`, mid = `rank[L-6]`, now = `rank[L-1]` (equals `phase.industries[].rk20`, checked) |
| 4 | `edge.json phase.industries[].ph / phWk` (57 with a phase both times), `phase.sectors` for the moves |

## Coherence
| rule | file:line (function) | window | min count | printed word |
|---|---|---|---|---|
| list states its state | `MapV2Blocks.tsx` SectorHeat, IndustrySlope, PhaseShiftBlock `[data-rank-header]` | 20 sessions / 20 sessions / 5 sessions | — | "… · all states (no per-mood data yet)": no MAP payload is conditioned by mood |
| verdict carries the mood | `MapScreen.tsx` status (`moodVerdictWord`) | — | 20 | "Not enough proof yet in bumpy markets" |
| rank basis | blocks 2-4 headers | — | — | "ranked by lead over Nifty 500" / "ranked by places climbed, 20 sessions" / "sorted by phase" |
| n < 5 neutral | `mapV2Data.sectorStrips` | — | 5 | hatched row, unranked, "n too small" (none today: every sector has ≥ 5 mapped stocks) |
| one word per engine | popover colour mode + tile hover | today | — | reactor = "Volume surge" (was "Unusual activity"); edge "likes" = EDGE only, WATCH printed beside it |
| window on every number | hero, caption, tiles, rows | `windowPhrase(period)`; "20 sessions"; "5 ago" | — | checker windowless 0 |
| **window fix** | `MapScreen.tsx` RankSlope (drawer) and block 3 | v1 used `rank[0]` (60 sessions back) under the label "20 sessions ago" | — | now `rank[L-21]` |
| explainer | `plain.ts MAP_V2_EXPLAIN` | — | — | 3 terms, one line |

Rank-slope list before/after the window fix (top 8, 8 Nov payload; this changes which names appear):
- v1 (60 sessions mislabelled 20): Agricultural Food & other Products 38; Transport Infrastructure 35; Ferrous Metals 34; Telecom - Services 27; Paper, Forest & Jute Products 21; Capital Markets 20; Oil 17; Realty 16.
- v2 (true 20 sessions): Transport Infrastructure 35; Capital Markets 14; Ferrous Metals 14; Leisure Services 14; Finance 13; Food Products 12; Construction 12; Entertainment 11.

Hero rule change (this changes the names in the sentence):
- v1 ranked rising and falling blocks by money traded alone, giving "Money went to Finance (+0.1%) and Pharmaceuticals…".
- v2 ranks by return × money a day, giving "Money went to Industrial Products and Electrical Equipment today; Banks and IT - Software lost."
- The picture agrees with v2: the darkest green tiles are Industrials, and Finance is near-flat.
- `mapHeroSentence` is kept in plain.ts unchanged. Owner to confirm the rule.

## Counts (before → after)
- Face words (same counter as COMMAND/TONIGHT v2: svg, chart labels, treemap tiles, hovers, closed drawers, honesty line and footer excluded): v1 r5 526 (its own counter, tile labels included) → v2 **158**.
- Visuals on the face:
  - v1 r5: 8 (treemap, state strip, svg, 3 hatch overlays, sector panel, chart card).
  - v2:
    - ribbon (120 cells)
    - treemap with breadth underlines and hatch overlays
    - drawn colour ramp
    - 12 running-lead bar charts (20 bars each) + 12 today bars
    - 20-cell mood strip
    - 8 rank slopes
    - 2 stacked phase bars + 2 swatch pairs
  - The count did not decrease.

## Three-second gate (picture read before text)
- v2_r1: treemap names were missing on most tiles (labels hidden by the fit rule), and the sector daily heat cells read as a checkerboard (no lead visible). Page 1139. Redesigned: running-lead bars instead of daily cells, truncated tile names.
- v2_r2–r3: tiles named; leaders readable; the right column overflowed (1089 → 1031); headers wrapped to two lines.
- v2_r4:
  - fits 1,000;
  - the picture showed industrials as the biggest green, but the hero named Finance (+0.1%). Hero rule changed to money moved.
- v2_r5: the hero matches the picture; the mood strip was added over block 2.
- v2_r6–r7: popover restyled, "volume surge" wording, 390 header fix; payloads re-captured at 22:31 (8 Nov close).
- **v2_r7 (final)**, answers from the picture:
  - (a) money went to Industrials (industrial products, electrical equipment), and banks/IT were flat to down;
  - (b) IT is the only sector with a 20-session lead, and it is shrinking; everything else is behind the index;
  - (c) Transport Infrastructure climbed furthest, and Finance and Food Products are new climbers;
  - (d) the "now" phase bar has shifted toward cooling off/falling back (powering up 12 → 8, falling back 15 → 19).
  - Accepted.

## Checker (check_screen map; rounds run as r201–r207, renamed v2_r1–v2_r7; the JSON `outputs` fields still name r20N)
- v2_r7: windowless, rankBasis, explainers, glyphMeanings, minN, weakReasons 0; fitsOneViewport page 1000; jargon 0; toggles 0; stamps 0; blueOutsideAct 0; console/page errors 0; duplicates 0.
- Two FAILs, both shared masthead only (same as accepted COMMAND/DESK/TONIGHT v2): min font 11 px on the six masthead stage labels; overflow390 22, all at `div.sm-root` (masthead). The MAP body has no overflow at 390 (verifier).

## verify_map.cjs
Rewritten from brief §7. Final **53 of 53 PASS** (`design/screens/overhaul/map/v2_interaction_checks.json`). It checks:
- band headline = effective state; ribbon 120/40 with today outlined; no jargon phase word;
- hero ≤ 18 words and names the biggest money mover up and down (recomputed from the value table);
- status EDGE/WATCH counts equal edge.json, with the mood verdict;
- 8 windows; popover closed; tile labels ≥ 12 px; treemap not scaled;
- sectors sorted by 20-session lead, 20 bars each, a lead word each; the top sector's lead recomputed from edge.json idx;
- rank-slope points equal `rank[L-21]`, `rank[L-6]`, `rank[L-1]` and `phase.rk20`, sorted by climb;
- phase bars sum to the same 57 industries as edge.json; 1–4 moves;
- every list prints its state tag; coherence gates; explainer is 3 terms;
- 4 closed drawers, each mounting its v1 component;
- no black bars, no tables or chip rows on the face; 158 words; every block has a visual; fits 1000;
- a sector band drills in, Esc returns; an industry name opens its drawer, Esc closes it;
- 390: 40 cells, sector tiles only, not scaled, no body overflow, blocks stacked 1 → 4;
- LAB › Retired mounts the CLASSIC dot plot; no page errors.

## tsc / vitest
- `npx tsc --noEmit`: exit 0 (`design/agent_briefs/_v2_map_tsc.txt`, empty). Mid-run the TODAY work had two transient errors in `views/today`; they were gone by the final run.
- `npx vitest run --config ux_verify.config.mts`: 52 files, **705 passed** (`design/agent_briefs/_v2_map_vitest.txt`), including the bluelaw test and the new mapV2Data and plain tests.

## Captures
- `design/screens/overhaul/map/v2_r1..v2_r7_{1600,1600_full,1600_half,390}.png` and `v2_rN_check.json`. The v1 r0–r5 files are untouched.
- The `_full` capture is taken after the checker resizes the page, so its treemap is narrower. Judge from `v2_r7_1600.png`.
- Payloads were re-captured at the end. edge, today_slice, decision_strip, market_state and presence were rewritten at 22:30–22:31; mood_calendar at 22:24. v2_r6 and v2_r7 use the 8 Nov close (the honesty line reads "Data as of 8 Nov close").

## Open / risks
- Hero rule (money moved vs money traded) and the rank-slope window fix both change names on the face; owner to confirm.
- Block 2's running-lead bars share one scale across sectors, so sectors with small leads draw short bars. This is honest, but it is quiet next to IT.
- 390 hero is computed at sector level (the tiles shown there), 1600 at industry level, so the two sentences can name different groups. `Likely:` acceptable because each matches its own picture.
- Every list reads "all states (no per-mood data yet)". It switches only when a payload conditions sector/industry returns by mood (data-layer work, not in scope).
- `Unverified:` the treemap's non-default colour modes (phase, rank, volume surge, edge, flow) were opened once (phase) in a scratch capture, not in the verifier.
- Preview ran on bounded ports 5251 (Vite, `ux_verify.config.mts`, no env files) and 9251 (headless browser), both stopped at the end. Ports 5197, 8181 and 4173 were not touched.

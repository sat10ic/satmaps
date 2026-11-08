# V2 TODAY — executor report (overhaul v2 grammar pass)

Model: Opus 5.5 (claude-opus-5-5), designer + executor, 8 Nov 2026 21:46–22:10 IST. Attribution-ID: attr-satmaps-v2-today-20261108-001
Brief: `design/ux_overhaul/briefs/V2_TODAY_2026-11.md` (question, kill list K1–K12 with file:line, encodings, wireframe 1600 + 390 order, ledger, manifest, word budget, coherence; §6a = build changes).
Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.

## The question
"Which themes moved today, was the move broad or narrow, and which are starting to climb?" Gate: from the picture alone, can a beginner say (a) which themes moved most and whether today was unusual for them, (b) broad or narrow, across all themes and for the top ones, (c) which are climbing?

## What changed (Certain, files)
- New: `web/src/views/today/TodayV2Face.tsx` (face), `todayV2Data.ts` (pure data layer), `today-v2.css`, `todayV2.test.ts` (12 tests).
- `web/src/lib/plain.ts`: appended only — `TODAY_V2_EXPLAIN`, `TODAY_V2_STATE_TAG`, `todayV2Headline`. No existing export touched.
- `web/src/views/today/TodayScreen.tsx`: the face is `TodayV2Face`; the v1 river, emerging cards, top-6 rows, small-group chips, full list (rows/cards), glossary and older views moved into five closed "Read more" drawers (code unchanged: `EmergingNew`, `ThemeRow`, `GroupCard`, `Glossary`, `OlderViews`). Controls kept (same behaviour), restyled as text tabs. Footer → one line, disclaimer in hover. Group/stock drawers (`EdgeThemeDrawer`, `EdgeStockDrawer`, `StockCardHero`) unchanged and opened from hero rows, climb rows and scatter dots.
- `tools/ux_overhaul/verify_today.cjs`: rewritten from the manifest (v1 16-check verifier superseded).
- Not touched: `views/command|market|tonight|desk/**`, `web/tools`, payloads, ports 5197/8181/4173. Own preview on 5233 via `bounded_run.py`, stopped (port free). `RetiredTodayViews.tsx` unchanged.

## Data per block (file:field)
| block | picture | data |
|---|---|---|
| T0 band | two-tier mood line + StateRibbon 120 (40 at 390) | decision_strip.json state.effective_state / router, tonight_mood.mood; mood_calendar.json sessions; market_state.json phase |
| T1 answer | headline with mood word + market breadth bar | today_slice groups[grain].win[period].{tw,up,n}; statRow.advances/declines/openRisk; monitor table[0].n500r |
| T2 hero | 8 small multiples: 20-session daily-move ribbon (today solid), return, share strip (one cell per stock, dot = big buyers); one mood strip above | groups.seq20tw (fallback seq20), win[period]; rows[].ret[period]; presence.json rows[].presentSet; mood_calendar |
| T3 climb | rank line 3M → 1M → 1W → today, ▲ places, 10-session heat strip, ▲ inflow | emergingThemes() + computeFlow r3M/r1M/r5D/r1D, climb, rising; up20; surgeShare/reactorTop in hover; market_state groups first_rotation_5d in hover |
| T4 scatter | every group (5+ stocks): return × share up, four named quadrants with counts, hero groups labelled | groups[grain].win[period] |

## Coherence table
| rule | file:line | window | min count | printed word |
|---|---|---|---|---|
| 1 one word per engine: reactor = "volume surge" | TodayV2Face.tsx Climb h2; plain.ts TODAY_V2_EXPLAIN | today | — | "volume surge" ("unusual activity" off the face; dial in drawers) |
| 1 mood two tiers | TodayV2Face.tsx header (tierHeadline ×2); ribbon + mood strip hover "large-cap" | 120 / 20 sessions | — | "for small and mid caps" / "large caps" |
| 2 window on every number | share labels "k of n up today"; breadth labels "today"; returns svg labels; checker windowless 0 | as printed | — | — |
| 3 shares n ≥ 5 | ShareStrip `data-n data-unranked`; Climb rows `is-small` | window | 5 (display); producer 3 unchanged | "n too small" |
| 4 rank basis | Moves / Climb h2 `data-rank-header` | — | — | "ranked by return weighted by money traded" / "ranked by share in a volume surge" (follows the sort choice) |
| 5 weak top-5 | ShareStrip label = reasonLabel ("only k of n up …") | window | 5 | did not fire on 8 Nov data |
| 6 explainer | TodayScreen.tsx `.coherence-explainer` = TODAY_V2_EXPLAIN (money-weighted, volume surge, ▲ inflow); legend line for cells | — | — | — |
| 7 markers | ▲ before name = inflow (title has the rule); "▲ N" = places climbed; both from computeFlow | 3 months → today | — | — |
| state on lists | Moves / Climb h2 | — | — | "all states (no per-mood data yet)" |
| evidence n < 20 | Climb h2 hover | — | 20 | "Not enough proof yet" (emerging rule untested) |

## Counts before → after
- Words on the 1600 face: v1 r7 431 → v2 r5 158 (verify counter; svg, hovers, closed drawers and chart labels excluded). Strict count including row names, share labels and the legend: 308. `Likely:` the orchestrator will want the strict figure lower; the bulk is 8 × "k of n up today" and theme names, which are the data labels of the small multiples.
- Visuals on the face: v1 25 by hand count (river + 12 share bars + 12 cell strips); v2 = 6 picture blocks (ribbon, breadth bar, 8 ribbons + mood strip, 8 share strips, 8 rank lines + 8 heat strips, scatter of 117) = 35 marks-groups. Not lowered.

## Three-second gate per round (picture read before text)
- r1 (v2_r1): payload mid-rewrite (tw absent) → wrong order, climb empty; mood shading per row made the eight rows identical. Redesign.
- r2: data back; every bar saturated (scale bug: min instead of max) → (a) fails. Labels pinned on the scatter edge collide.
- r3/r4: (a) today's solid bar stands above 19 pale bars on every row: yes; (b) 109 of 117 dots in "broad rise", share strips mostly green: yes; (c) climb rows with rising rank lines and ▲ numbers: yes.
- r5 (final, after word trims): same answers; headline "Broad rise in a bumpy market: 110 of 117 themes rose today. Shipping led."

## Checker v2_r1 → v2_r5 (`check_screen.cjs today`, run as r21–r25, renamed v2_r*)
r1: windowless 17, overflow390 23. r2: windowless 1. r3–r5: every rule 0 / PASS (rankBasis, explainers, glyphMeanings, minN, weakReasons, jargon, toggles, stamps, blue, errors, duplicates, overflow390 0, fitsOneViewport page 1000) except min font 11 px: 6 hits, all masthead stage labels (shared chrome). `design/agent_briefs/_v2_today_check_r5.txt` (its "out:" line names r25 paths; files renamed v2_r5_*).

## Verify, tsc, vitest
- `node tools/ux_overhaul/verify_today.cjs --base http://127.0.0.1:5233`: 49/49 PASS (`design/agent_briefs/_v2_today_verify.txt`), incl. row → group drawer, Escape, all 5 drawers open with content, 0 console/page errors at both widths.
- `npx tsc --noEmit`: 0 (`_v2_today_tsc.txt`).
- `npx vitest run`: 50 files, 692 tests pass incl. bluelaw, todayWords, todayV2 (`_v2_today_vitest.txt`).

## Captures
`design/screens/overhaul/today/v2_r1…v2_r5_{1600,1600_full,1600_half,390}.png` + `_check.json`. Final: `v2_r5_1600.png`, `v2_r5_390.png`. v1 r0–r7 untouched.

## Payload re-capture
Start 21:46: today_slice.json for 8 Nov was being rewritten (21:47 export without group_weights fields; enriched 21:59:58). End 22:08: today_slice 21:59:58 (session 2026-11-08, tw/seq20tw/rankTrajectory present), mood_calendar 21:14, decision_strip 20:47, market_state/presence/setups 16:38. Final capture taken on these.

## Not done (with reasons)
- Per-mood conditioning of the lists: no payload conditions theme moves by mood → lists print "all states (no per-mood data yet)".
- Small/mid mood history: the ribbon and the T2 mood strip are large-cap basis (labelled in hover), as on MARKET v2.
- 60-session "play" motion: not built.
- Dark theme of the new face: not captured. `Unverified:`.
- Emerging minimum count 3 (producer) vs 5 (display): owner decision still open; producer untouched; display greys n < 5 with "n too small" (3 of 8 climb rows on 8 Nov).
- Masthead 11 px stage labels: shared chrome, not changed.

## Premises found wrong
- The nightly writes today_slice.json in two steps (export, then group_weights enrichment ~12 min later); a reader between them gets no `tw`, `lead`, `up20`, `surgeShare`. The face falls back to the median for returns, but the climb list is empty in that window.
- The honesty line says "Data is from 6 Nov; the latest close is not available" while today_slice is 8 Nov (Muhurat) and mood_calendar.tonight_session is 6 Nov: freshness and the slice disagree. HonestyLine is shared; not changed.

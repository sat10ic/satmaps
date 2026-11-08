# FLOW screen: UX overhaul report (brief 8, rounds 1-5)

Attribution-ID attr-satmaps-ux-flow-20261108-001. Executor: claude-haiku-5-5 (self-reported).

Risks: the "Of N strong names" sentence in the brief was a premise error (see section 3); the rail still scrolls at 1600x1000 (7 edge names); checker duplicate detector still reports 9 lines (justified in section 4).

## 1. Checker table (round 5, final capture)

| CHECK | desktop 1600x1000 | 390 wide | RESULT |
|---|---|---|---|
| fitsOneViewport | pageHeight 1000px (<=1000) | n/a | PASS |
| jargonHits | 0 | 0 | PASS |
| toggles NEW/CLASSIC | 0 | 0 | PASS |
| stamps | 0 | 0 | PASS |
| min font / <12 / <13 | 12px / 0 / 122 (captions and map labels at 12px, body 13-14px) | same run | PASS |
| blueOutsideAct | 0 | 0 | PASS |
| console / page errors | 0 / 0 | 0 / 0 | PASS |
| overflow390 | n/a | 0 | PASS |
| duplicates (lines) | 9 | - | FAIL, justified (section 4) |

Captures: design/screens/overhaul/flow/r5_1600.png, r5_1600_full.png, r5_1600_half.png, r5_390.png, r5_check.json (rounds 1-4 kept). Drawers: drawer_ladder_1600.png, drawer_scatter_1600.png, drawer_how_1600.png, mobile_390.png. verify_flow.json.

## 2. Tests and verification

- verify_flow.cjs: 26 of 26 pass. Hero equals recomputed payload (402 / 95 / 7), rail count and KPIs equal payload, 53 map blocks equal industries, legend words, missing note on cohort-count hover, block click and Esc, ladder and strength drawers open and render, scatter plots 402 names, zone count 35 equals payload, Volume axis switch, How to read text, no runtime errors, no horizontal scroll at 390.
- tsc --noEmit: exit 0 (design/agent_briefs/_ux_flow_tsc.txt).
- vitest src/views/flow + src/lib/plain.test.ts, 1 worker: 2 files, 132 tests pass (design/agent_briefs/_ux_flow_vitest.txt).

## 3. Premise corrections (fixed, not applied as briefed)

- Hero said "strong names". flowCohort strength runs 0.5 to 100 (median 76.5, p10 14.8). Hero now: "Of 402 names on the list, 95 are coiling and 7 are both tight and strong." Certain.
- Brief maps true RMV to "daily swing (% of price)" and the prime zone to "swing 25 or less". today_slice rows[].rmv is a 0-100 tightness score (median 31, max 66). "Daily swing" applies only to flowCohort.rmv (% ADR, scatter x-axis). True RMV is shown as "tightness score". Zone wording: "strength 85+, tightness score 25 or less". Certain.

## 4. Ledger (old id -> new place, file)

| ids | new place |
|---|---|
| FL.hon | unchanged, FlowScreen.tsx HonestyLine |
| FL.footer | unchanged, FlowScreen.tsx sm-footer |
| FL.tb.sentence | hero h1.fl-hero, conceptCoil.ts coilSentence |
| FL.tb.ind | scatter drawer control row, FlowScreen.tsx scatterDrawer select |
| FL.tb.yaxis | scatter drawer control row (Strength / Volume) |
| FL.tb.lit | scatter drawer checkbox "only the tightest and strongest" |
| FL.tb.pill | scatter drawer control row (EngineFilterPill) |
| FL.tb.view | removed; NEW stays, CLASSIC = drawer "Coil ladder by group", SCATTER = drawer "Tight base vs strength" |
| FL.tb.count | rail heading (CoilMap.tsx), scatter control count |
| FL.cm.* | CoilMap.tsx (legend words, rail, hover, zoom) |
| FL.cm.howto | drawer "How to read" (FlowScreen.tsx) |
| FL.cm.missing | hover on cohort count (CoilMap.tsx rail h3) |
| FL.cl.* | drawer "Coil ladder by group" (CoilLadder.tsx) |
| FL.sc.* / FL.gp.* | drawer "Tight base vs strength" (FlowScreen.tsx) |
| FL.model.* | conceptCoil.ts, coilLadder.ts (unchanged logic) |
| new | compact StateCard line (market_state + breadth) |

Changed place: FL.tb.view, FL.tb.count, FL.cm.howto, FL.cm.missing, FL.tb.ind/yaxis/lit/pill (toolbar to drawer). No data producer or payload file changed. Esc now works in the coil map (the How to read text promised it; no handler existed before).

## 5. Residual hits

- Checker duplicates (9 lines): repeated block labels ("0 / 3 coiling" in several blocks) and the same industry name on each edge row. Distinct data rows, not repeated sentences. Not removed.
- Rail edge list scrolls inside its panel at 1600x1000 (7 edge names). Not all visible at once.
- Scatter GatePillStrip (FL.gp.compact) renders nothing (gates undefined). Kept, no data.
- Block square labels at 12px can truncate in narrow blocks (390 view).

## 6. Not done

- Owner sign-off and Fable gate.
- Ladder drawer and scatter drawer checked by verify and screenshot only, not visually reviewed at full size.
- No work-log line beyond the single one appended to design/MODEL_WORK_LOG.jsonl.

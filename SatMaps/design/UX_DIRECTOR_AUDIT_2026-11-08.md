# UX director audit — SatMaps, 6 Nov EOD data, all 16 routes

Reviewed by the orchestrator (Claude Fable 5.1) from `design/screens/snapshot_2026-11-08/` (viewport and full-page captures). Nothing here is implemented; this is the kill list + fix list for owner approval. Markers: Certain unless marked.

## 1. Verdict in one paragraph

The tool has become a research console wearing a newsprint skin. Every screen now carries two voices: a plain sentence written for a person ("77 stocks jumped sharply in the last 60 days. Watch the ones still holding.") and, around it, the study ledger rendered verbatim ("PROMISING-IN-STATE (+0.68 ADR vs random at D20 (n 183)) (chop)", "CONTRADICTED (live paper −0.58R over the last 40 trades)", "Router state", "95% bootstrap CI", "legacy pooled study context · mixed router history"). The second voice wins by volume. The standing rule "never remove a screen or panel without an explicit OK" was obeyed literally and produced the clutter: nothing was ever removed, only added beside its predecessor with a NEW / CLASSIC toggle or a LEGACY label. Result: MARKET is 2,771 px tall with seven stacked sections, SETUPS 4,918 px with nine numbered sections, LAB 10,967 px. The "one no-scroll daily screen" rule (owner, 26 Sep) is broken on every primary screen. The brutalist identity itself (newsprint, Electric Blue, mono labels) is intact and should stay.

## 2. The six global defects (fix once, every screen benefits)

| # | defect | where it shows | fix |
|---|---|---|---|
| G1 | **Debug bar at the top of every page**: `What: … · Do: … · Producing: yes · 2,643 names (today_slice.json) · built 19:38 7 Nov`. File names and build timestamps are shown to a layman as the first line under the nav. The honesty layer (what is this / what do I do / is it producing) became a developer status line. | all 16 | Keep the three answers as a one-line plain sentence in body type ("Which themes moved today, and whether the move was broad. Built from last night's close."). File names, counts, timestamps move to a hover or to LAB. |
| G2 | **Study-ledger strings rendered verbatim**: PROMISING-IN-STATE, CONTRADICTED, ATTENTION-ONLY, UNDER_TEST, NOT YET PROVEN (dashed stamp, 10+ per screen), STUDIED NOT LIVE, FAILED · HISTORY STUDY, "R81", "R83", "W3", "D60 drift", "snipe costs", "router", "chop", "ADR", "n 183". | TONIGHT lane table, COMMAND header, MARKET gates row, EP study panel, SETUPS, LAB, IPO | One vocabulary for people: **Proven / Being tested / Not working now / Watch only**, each with a hover that opens the evidence sentence. The evidence string stays in the data and in LAB; it does not render in the body of a tool screen. |
| G3 | **NEW / CLASSIC toggles** on ~14 panels (TODAY ×3, MAP ×2, RADAR ×2, MARKET ×2, SETUPS ×2, COMMAND ×2, IPO ×1). Two renderings of the same information kept side by side, version control exposed to the user. | TODAY, MAP, RADAR, MARKET, SETUPS, COMMAND, IPO | Pick one rendering per panel (the NEW one unless the CLASSIC is better; list below). The loser goes to LAB › Retired, not deleted from the repo. Owner OK needed per panel: see §4. |
| G4 | **Legacy panels left on the tool screens**: "OLDER LEADERS LIST (V1) · RETIRED: NO EDGE ON POOLED TESTS", "LEGACY (V1): FOCUS ZONE AND ADVISOR", "LEGACY W3 DIP-BUY: RECOVERY · DAY 9 AFTER FLUSH", "Legacy dip-buy timeline · inferred from last flush", "Legacy market checks · Recovering", "LEGACY POOLED STUDY CONTEXT". A retired model is still narrating the market state on three screens. | TODAY (3 blocks), TONIGHT, MARKET, EP | Move to LAB › Retired with their last date. The live state engine speaks alone. |
| G5 | **The same banner repeated**: "EXPANDING · bounce · day 9 after flush" appears 3–4 times on TONIGHT, TODAY and MARKET; "43 in 100" four times on MARKET. | TONIGHT, TODAY, MARKET, COMMAND | One state card per screen, top-left, same component everywhere; everything else references it, never restates it. |
| G6 | **Scale and density**: 9–10 px mono captions carry the meaning ("Tonight: only names with unusual buying are worth a look" is the best sentence on TONIGHT and it is 11 px grey); hero numbers are state labels, not answers ("43 in 100 rising: mixed (strong is 60+)", "sizes ×0.5: not a strike day"). | all | Hero = the answer in a full sentence at 20–24 px; one hero visual; captions ≥ 12 px; the panel title says what the reader learns, not what the dataset is ("Foreign money is leaning long" not "Foreign futures positioning"). |

## 3. Screen by screen (what a first-time user sees, then the fix)

**TONIGHT** — Routine rail is good (4 steps, ~10 min). Right pane: four stacked hero lines in a row (state banner → "43 in 100 rising: mixed" → legacy dip-buy timeline → "sizes ×0.5: not a strike day" → "Tonight: only names with unusual buying…" → ENGINE TONIGHT bar → MARKET summary → lane table). That is seven headings before the first stock name. Lane table EVIDENCE column is pure study text (G2). Fix: hero sentence + one state card + lane table with four columns (lane in plain words · how many tonight · status word · names). Everything else collapses under "Why".

**MARKET** — Full page is seven sections: flow panel, state card with gauge + lollipop, gates row (nine mini-tiles: INDIA VIX 81st pct, STOCKS MOVING TOGETHER 0.21, THRUST/WASHOUT "no thrust · no washout", TREND PERSISTENCE 0.50), four teacher columns × 10 setup bars with solid/striped/dotted encodings and a legend sentence, a hairline index chart, the breadth river, a 50-day strip, "WHERE THE MOVE IS" drawer, the SEBI disclaimer. Three different breadth visuals (gauge, lollipop, river) answer the same question. Fix: keep **state card + river** as the hero pair (river is the best visual in the app), keep the new flow panel (already plain), move the gates tiles and the teacher setup bars to LAB, delete the duplicate gauge/lollipop from this screen (they live on the TONIGHT state card). Target: one viewport.

**TODAY** — Five KPI tiles with "W3 index ▲ +2.57% vs cut −2.45%" (legacy model text inside a tile), three NEW/CLASSIC toggles, six emerging-theme cards (good), top-6 table (good), then two LEGACY blocks and "SHOW ALL 117 THEMES". Fix: cards + table are the screen; tiles shrink to one line; legacy blocks out (G4); one toggle set removed (G3).

**MAP** — Treemap is strong and readable; "What changed this week" and the sector 1D/1M/3M table are good companions. Defects: six KPI tiles above the map repeat MARKET; control row has two rows of chips + three selects + a search (11 controls) before the map; "90 unmapped · 89 no turnover – not drawn" is a debug note in the header. Fix: one tile row (state + traded value), controls to one row (period, group-by, colour-by), debug note to hover.

**RADAR** — Headline sentence is right ("1 theme is rolling over (Oil refiners), none is warming up early"). Seismograph is a real hero visual. Defects: "NOT YET PROVEN" stamped three times above the fold; the lifecycle board's 20-cell grey strips per group need a legend sentence of 30 words to read; "DOT HEAT" third toggle. Fix: one stamp (in the header word "Watch only"), strips keep but with the rank number first and the strip second; drop the third toggle.

**COMMAND** — Radial "unusual" chart is attractive but the labels overlap (SYMBIOTEC/SAILIFE/ALIVUS stacked at one angle) and the sector arcs are unreadable without hover; "READY TO BUY TONIGHT: 0 … the presence entry was contradicted when tested" is honest but reads as a failure notice at the top of the main action screen; three "NOT YET PROVEN" stamps; two NEW/CLASSIC pairs; the dipped-stocks table is good. Fix: plain line "Nothing is ready to buy tonight; 49 names worth watching" as hero; radial keeps with collision-free labels or becomes the cluster list; one toggle set.

**FLOW** — Rust treemap of coiling by industry: readable, one legend, one HOW TO READ. Best-behaved screen. Defect: footer "Missing: tightness for names outside the flow cohort: not in setups.json" (G1); the "Edge cases" list header is jargon. Fix: minor copy.

**EP** — Hero sentence is right. Below it sits a research table (gap bucket × D1…D60 drift, rows of n=0 dashes) with five selects, a "Coverage: 608 router-known / 99 history-unknown observations" line, and a "LEGACY POOLED STUDY CONTEXT" box. This is a study report embedded in an entry screen. Fix: the table and the legacy box go to LAB › EP study; the entry screen keeps hero + dot waffle + the jump list with Holding / Pulled back / Gave it back filters.

**IPO** — Hero sentence right; the listing strip (signed-log axis) is a good visual; the two lists below are usable. Defects: "NOT YET PROVEN" stamp in the KPI row; "EMPHASIS STRIP · NSE LISTINGS · LATEST SESSION" caption style (dataset name as caption, G6); chip rows with 9 controls. Fix: copy + control reduction only.

**SETUPS** — 4,918 px: verdict card ("16 PASS 4/4 HARD GATES · 8 ON DESK" is not a sentence a layman reads), win-rate table with hatched "too few" rows, R dot strip, an area chart, five "ARMED · UNTESTED" cards each with a mini chart and eight sub-labels, a 12-card watch grid, four scatter panels, a theme × setup heat grid, two more scatters, two bar panels. Nine numbered sections. Fix: one viewport = verdict sentence ("16 setups pass every gate tonight; 8 are on the desk, all untested"), the five desk cards (simplified to name · setup in words · trigger · stop · one chart), and a "More" drawer. Sections 2–9 go to LAB › Setups study.

**HOLDINGS** — Empty state is fine ("You hold nothing on file"). "F&O ban: not served yet" is a debug line. OK otherwise.

**LAB** — 10,967 px single scroll; the maturity ladder lists 45 lanes with raw ids (`CHHIRAG:CHHIRAG_AVWAP_POCKET_TAG`, `MANAS:MANAS_HVC_RECLAIM`) and stamps overflowing their cells ("FAILED · HISTORY STUDY" clipped). LAB is allowed to be dense, but not unreadable. Fix: lane names in words; stamps sized to text; sections as collapsible headers with counts; retired panels from G3/G4 land here under "Retired".

**RECORD / COMPARE** — "Producing: stale since 18 Sep · read as history only". Two frozen screens still reachable as LAB doors. Fix: owner decision — archive (remove from nav, keep code) or refresh.

**IPO COMPARE** — not captured by name in this set (route exists). Unverified.

**LIEFLAT** — A chart-library demo page with fictional data ("How far to the quarter's goal 73%", "Six teams, shipped and counted", "Price against satisfaction, twelve products") is reachable inside the product at `#lieflat`. Fix: owner decision — remove the route from the build (keep in design/).

## 4. Kill list for owner approval (nothing removed until you say yes)

| # | remove from tool screens (moves to LAB › Retired, code kept) | screens |
|---|---|---|
| K1 | All CLASSIC renderings where a NEW one exists (14 toggles) | TODAY, MAP, RADAR, MARKET, SETUPS, COMMAND, IPO |
| K2 | Legacy V1 / W3 blocks and captions (6 blocks) | TODAY ×3, TONIGHT, MARKET, EP |
| K3 | Duplicate breadth visuals on MARKET (gauge + lollipop; river stays) | MARKET |
| K4 | Gates tiles row and teacher setup-bar grid on MARKET → LAB | MARKET |
| K5 | EP study table + legacy pooled box → LAB › EP study | EP |
| K6 | SETUPS sections 2–9 → LAB › Setups study | SETUPS |
| K7 | Debug bar (file names, counts, build time) → hover | all |
| K8 | "NOT YET PROVEN" dashed stamps (keep one status word per panel) | all |
| K9 | LIEFLAT demo route; RECORD and COMPARE doors (stale) | nav |

## 5. What stays and is good (do not touch in the declutter)

Routine rail (TONIGHT), breadth river (MARKET), new flow panel (MARKET), emerging-theme cards + top-6 table (TODAY), treemap + "what changed this week" (MAP), seismograph + headline (RADAR), coil treemap (FLOW), EP hero + dot waffle, IPO listing strip, brutalist palette and type.

## 6. Done-test for the declutter wave

1. Every primary screen (TONIGHT, MARKET, TODAY, MAP, RADAR, COMMAND, FLOW, EP, IPO, SETUPS) fits one 1600×1000 viewport without scrolling for its answer; drawers may scroll.
2. Zero study-ledger strings in body text (grep the rendered DOM for `IN-STATE`, `CONTRADICTED`, `UNDER_TEST`, `NOT YET PROVEN`, `LEGACY`, `(n `, `router`, `chop)`, `.json`): count must be 0 outside LAB.
3. Zero NEW/CLASSIC toggles outside LAB.
4. Each screen's first line is a full sentence a non-trader can read aloud.
5. Screenshot per screen next to the wireframe ASCII, element-for-element (standing rule).
6. Blue only on ACT; no new blue.

## 7. Why it drifted (so it stops)

Every wave added its evidence word to the screen it touched (the rule "research isn't done until it reaches a screen with its evidence word") and the no-removal rule kept every predecessor alive. Both rules are right; what was missing is the third rule they imply: **evidence words render in LAB and on hover; tool screens render the verdict word.** This document is the first application of that rule.

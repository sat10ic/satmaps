# UX stock card (brief P3, 8 Nov 2026): executor report

Status: done for SETUPS desk cards and TODAY theme drawers. Not done: items 2 (5-signal strip stamps to LAB > Retired), 5 (NEAR sentence), and the LAB > Retired move. See Not done.

## Before / after (PTCIL, SETUPS #5 at run time, opened from the desk row)
- Before: "Watch · trigger set · Not yet proven", "no edge · 2/5 signals — momentum, accumulation, catalyst failing", "Scored by the older rules".
- After: hero "43 /100 report card · Ready in a sunny market", four sub-bars (base ok, mover mixed, readiness nearly ready, big buyers not on the presence list), "Desk #5 · ranked by graded score"; then grey "Older edge score (momentum, accumulation, catalyst, …): 2 of 5 — being retired".
- The row and the card read the same numbers (score 43, verdict "Ready in a sunny market"). The 64/100 in the owner's note is from an earlier setups.json; the current file gives 43 and the checker compares against the file that is loaded.

## Verify
- tools/ux_overhaul/verify_stock_card.cjs --round 1: cardAgreesWithRow 8/8 desk rows (score and verdict word); 6/6 theme rows (row "#N" equals card rank). Result in design/screens/overhaul/stock_card/verify_r1.json. Page errors 0.
- tsc --noEmit: exit 0.
- vitest (src/lib, src/views/setups, src/views/today, src/theme, src/components): 570 passed, 2 failed. Both failures are in src/lib/lists.test.tsx (nav/route aliases "Record and Compare", "every original hash"), a file I did not touch. Bluelaw green.

## Captures (design/screens/overhaul/stock_card/)
- Before: r0_setups_ptcil_1600.png, r0_setups_ptcil_390.png, r0_today_theme_1600.png
- After: r1_1600.png (PTCIL card from SETUPS), r1_390.png (same at 390), r1_theme_1600.png (top theme card from TODAY)
- Log: r0_capture_log.json, verify_r1.json

## Changes
- web/src/lib/plain.ts (append): moodPlace, deskVerdictWord, oldEdgeScoreLine. Tests appended in plain.test.ts.
- web/src/views/today/edge/StockCardHero.tsx (new, with .css): ReportCardHero and ThemeCardHero.
- web/src/views/today/edge/EdgeDrawer.tsx: stock drawer takes card; hero replaces the verdict stamp when opened from SETUPS; theme drawer leads with the row's rank and share bars; rowRank prop.
- web/src/components/CandidateContext.tsx: hideScore prop; grey "report card not computed for this name yet" when no score.
- web/src/views/setups/EngineBoard.tsx and SetupsScreen.tsx: row verdict word, data-score and data-verdict on rows and cards, cardHero().
- web/src/views/today/TodayScreen.tsx: row rank passed into the theme drawer (openGroup(name, rank)).
- tools/ux_overhaul/verify_stock_card.cjs and capture_stock_card.cjs (new).
- Not touched: web/src/views/desk/**, components/StateRibbon.tsx, web/tools, payloads, ports 5197/8181/4173. My dev server was on 5299 and is stopped.

## Remaining places the old 5-signal score still renders
1. web/src/views/today/edge/EdgeDrawer.tsx:171 and the Strip of five PASS/FAIL tiles (EdgeDrawer around line 287, Strip checks=e.checks): the tiles still show on the stock card under the hero.
2. EdgeDrawer.tsx:285: the non-SETUPS stock card (TODAY, MAP, MARKET, COMMAND, IPO) still shows the Verdict stamp "no edge" etc.
3. EdgeDrawer.tsx:466 theme drawer: hero replaces the stamp for all openers; the old score is one grey line.
4. EdgeDrawer.tsx:489 Edge top list: VerdictStamp per row.
5. TodayScreen.tsx:395 (VerdictStamp gv), MapScreen.tsx:391 and 448 (VerdictStamp), LeadersBoard.tsx:44-45, IpoScreen/IpoTilesV2.tsx:170, setups/advisor.tsx:260 ("NO EDGE" text).
6. TodayScreen.tsx:936 and RetiredTodayViews.tsx:36 ("retired: no edge on pooled tests").
7. plain.ts:310 and :318 (EDGE/NO EDGE word maps), used by edgeVerdictWord and mapEdgeWord.

## Not done
- Item 2 (stamp components to LAB > Retired): not moved; the tiles and VerdictStamp still render.
- Item 5 ("NEAR / This stock is near" to "0.6% below the buy point (₹24,480)"): the "NEAR" block on the card (from GateChips/AdvTape) is untouched. distToTriggerPct is in setups.json (-0.59).
- "WHY IT FIRED · EXPERIMENTAL · ATTENTION ONLY" (PeLinks.tsx:191-200) and the top "Watch · trigger set · Not yet proven" line are untouched.
- Theme rank basis: the theme hero shows the row's list rank (rank by return on TODAY). The derived-rank wording was replaced with "in the list you opened from". Emerging-card openers pass no rank and show "rank not computed for this group yet".
- Word budget (<=180 words on the card face) not measured.
- Work-log line appended; done marker written.

Risks: the desk and theme values come from files another process may rewrite; the verifier reads the live file at run time. The EdgeDrawer.tsx and StockCardHero.tsx files changed on disk during the run, which I did not investigate further.

## Round 2 (coordinator, 8 Nov): one face per card
Done (verified in r2_1600.png):
1. Top bar: the call-word bar ("Watch · trigger set · Not yet proven", KitRow) and the SelectionSummary line are hidden on the card. The verdict is the hero line "Ready in a bumpy market". Mood now comes from decision_strip.json: tonight_mood.effective_mood ("bumpy"), else state.effective_state, else market_state router. Mood keys BUMPY/SUNNY/STORMY added to moodPlace in plain.ts.
2. Partial: the five PASS/FAIL tiles are off the face. Their five ticks sit on the retired line "Older edge score (…): 2 of 5 — being retired", each tick's hover = its tile text. NOT done: the tile components did not move to LAB > Retired (the tile Strip is still in EdgeDrawer and only hidden on cards; moving it needs a retired registry, not done in the time box).
3. Done: THEME STATE block becomes one line "Its group (Castings & Forgings) is cooling"; the exit sentence is in the hover (ContextTheme, StockCardHero.tsx).
4. Done: "NEAR / This stock is near / Why" (AdvTape) is hidden on cards; the hero shows "0.6% below the buy point (₹24,480) · stop ₹23,455" (from px, pivot, stop of the deskBoard row).
5. Done: WHY IT FIRED block replaced on cards by one body-text line "Manas Pullback to the 10/20-day line: tested across all moods, at the trigger" (coach edge wording not used; EXPERIMENTAL label is not on the face). Kalman line is not in the hover yet.
6. Done (CSS): on .sc-card, the black summary bars and the "Where is the edge?" bar become 15 px titles with a rule above. The Weekly mother block still renders as a box, not a plain title.
7. Measured: visible words in the drawer (innerText) = 227 for PTCIL, over the 180 budget. innerText may include some chart text, so the exact face count is uncertain. Largest blocks: hero 39, trend template panel 19, backdrop line 17, old score line 13, why line 13, distance line 9. Not cut further in this round.

Checks (round 2):
- verify_stock_card.cjs --round 2: desk 8/8 (score and verdict word equal the row; all show "Ready in a bumpy market" tonight), theme 6/6 (row #N = card rank). Page errors 0. verify_r2.json.
- tsc --noEmit: exit 0.
- Full vitest: 46 files, 648 tests passed (includes lists.test.tsx).
- Captures: r2_1600.png, r2_390.png, r2_theme_1600.png (design/screens/overhaul/stock_card/).

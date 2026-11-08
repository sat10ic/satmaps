# IPO screen: UX overhaul report (brief 10, rounds 0-10)

Attribution-ID attr-satmaps-ux-ipo-20261108-001. Executor: claude-haiku-5-5 (self-reported).

Risks: the 390-wide masthead is shared nav and still flags 20 elements (baseline too); the strip tick labels overlap at 390; the BuyPoint volume label sits tight to its neighbour at 1600. Owner sign-off and the Fable gate are not done.

## 1. Checker table (round 10, final desktop capture; 390 measured in round 7)

| CHECK | desktop 1600x1000 | 390 wide | RESULT |
|---|---|---|---|
| fitsOneViewport | 1000px (<=1000) | n/a | PASS (baseline 1734) |
| jargonHits | 0 | n/a | PASS (baseline 16) |
| toggles NEW/CLASSIC | 0 | n/a | PASS (baseline 2) |
| stamps | 0 | 0 | PASS (baseline 2) |
| min font / <12 / <13 | 12px / 0 / 612 | n/a | PASS (baseline 9px / 659 / 754) |
| blueOutsideAct | 0 | n/a | PASS |
| console / page errors | 0 / 0 | 0 / 0 | PASS |
| overflow390 | n/a | 22 flagged, all the shared masthead nav (`nav.sm-nav`) | FAIL, residual (section 5) |
| duplicates | 0 | n/a | PASS (baseline 4) |

Captures: design/screens/overhaul/ipo/r0_1600.png (before), r10_1600.png (final), r10_1600_full.png, r10_1600_half.png, r10_390.png (flagged only by masthead, see r7_390.png), r10_check.json, r0_check.json. Verifier output: design/screens/overhaul/ipo/verify_ipo.json.

## 2. Tests and verification

- tools/ux_overhaul/verify_ipo.cjs: 19 of 19 pass. Hero sentence, action window line, first-day share (or "n too small"), three-fact line, strip dots (= priced IPOs in window), listing rows (= IPOs in window), list header rank basis, top-5 reason labels, three drawers open and render, outcome ladder not mounted while closed, cohort chart renders (ECharts instance) in Learn, no NOT YET PROVEN outside drawers, no NEW/CLASSIC, no runtime errors, no horizontal scroll at 390.
- tsc --noEmit: exit 0 (design/agent_briefs/_ux_ipo_tsc.txt).
- vitest: plain.test.ts + uxAuditFix.test.ts + components/outcomes, 4 files, 145 tests pass (design/agent_briefs/_ux_ipo_vitest.txt). Premise: src/views/ipo has no test files, so the brief's `src/views/ipo` path matched nothing; the IPO word tests live in plain.test.ts.

## 3. Coherence (addendum rules, applied)

| rule | IPO finding (pre-overhaul file:line) | window | min count | printed word / change |
|---|---|---|---|---|
| 2 window | hero "75 trade above" and chips had no as-of date; row "+14% vs IPO price" had none | latest close | n/a | action line "Counts as of the 6 Nov close."; row "vs IPO price, 6 Nov" (IpoScreen.tsx:~176); "Resting now", "Near a buy point now" |
| 2 window | BuyPointTile shape cell "· 10d" and volume "0.5×" had no unit words | sessions | n/a | "listed 10d ago"; "0.5×10d" (IpoTilesV2.tsx:31, :90) |
| 3 min n | first-day share "37 in 100" over grown IPOs with no minimum (IpoScreen.tsx:125 pre) | 5+ sessions old | 5 | "n too small" when under 5 (IpoScreen.tsx:148) |
| 3 min n | cohort months coloured with n<3 threshold (IpoScreen.tsx:194 pre) and verdict used 3+ | listing month | 5 | threshold 5, neutral grey below 5 (IpoScreen.tsx:224, cohortOption) |
| 3 min n | HistoryTable win% shown at any n | breakouts group | 5 | "n too small" (IpoTilesV2.tsx:196-197) |
| 4 rank basis | sort select only; no statement on the board | list | n/a | header "sorted: near a buy point first, then distance to the buy point" (IpoScreen.tsx:171); BuyPoint header "ranked by distance to the buy point, breakouts first" (IpoTilesV2.tsx:~99); RS header "ranked by how far the price sits under its high"; BROKE OUT "sorted by volume on the day" |
| 4 explainers | no inline definition on first use | screen | n/a | one line under hero: resting in a base, buy point, near a buy point (IpoScreen.tsx:152); verdict words line above the board (IpoScreen.tsx:170) |
| 5 contradicting markers | BuyPointTile "is-zone" used breakout or 0-5% and ignored liquidity, so a "can't buy (thin)" row was shaded as near a buy point (IpoTilesV2.tsx:83, pre) | n/a | n/a | zone now uses nearBuy(x), same rule as the chip and the count |
| 5 contradicting markers | row showed chip "Near buy point" next to call word "Watch" with no rule named | IPO_WINDOW lane | n/a | call word prefixed "IPO rules: Watch" with hover naming the lane (IpoScreen.tsx:~177) |
| 6 top-5 check | none | per row | 5 checks | rows with 0-1 of 5 checks in top 5 carry "ranked by ...; passes N of 5 checks" (IpoScreen.tsx:179); verifier checks it (verify_ipo.cjs) |
| 1 one engine | one near-buy rule (nearBuy, ipoPlain.tsx) feeds chips, counts and strip; specialist verdict stays a separate code shown in hover | n/a | n/a | no engine change (UI only) |

Not applied to IPO-owned surfaces: the outcome ladder (shared OutcomeHorizonLadder, also EP) has its own n handling; it sits in a closed drawer.

## 4. Ledger (old id -> new place)

| ids | new place |
|---|---|
| IP.hon | HonestyLine unchanged (IpoScreen.tsx:~119) |
| IP.hero.h2 / IP.hero.say | hero h2 (24px) + action line 18px "Start with those." (IpoScreen.tsx:~145-147) |
| IP.hero.dots | strip, DotStripNew (ipoPlain.tsx), caption a sentence, source line hover |
| IP.hchip.resting / .near / Above first-day | three-fact line with hover (IpoScreen.tsx:148-150); "Being tested" word via EvidenceBadge label |
| IP.tb.listed / .seg / .edge | visible toolbar, three controls |
| IP.tb.kind / .sort / .find / .filt | "More filters" details (IpoScreen.tsx:~160-168) |
| IP.tb.learn | removed; Learn is a drawer |
| IP.list.count / .row.* / IP.row.range / IP.row.base | rows unchanged, re-voiced (sorted header, reason labels, "IPO rules:" call word, "vs IPO price, 6 Nov") |
| IP.list.empty | unchanged |
| IP.tile.buypoint / IP.tv2.buy.* | right column, zone rule fixed (IpoTilesV2.tsx:83) |
| IP.tile.changed / IP.tv2.chg.* | right column, BROKE OUT basis word |
| IP.tile.rs / IP.tv2.rs.* | drawer "IPOs leading before their price" (IpoScreen.tsx:~193) |
| IP.ladder / IP.ladder.* | drawer "What usually happens after an IPO breakout"; footnote "Past IPOs, not live-tested" with hover "retrospective reference cohort" |
| IP.dr.head / .verdict | drawer verdict under "What the IPO rules say"; raw code in hover |
| IP.dr.checks / .tt / .cpbase / .hero / .facts | drawer unchanged data; bottom carving -> "a V-shaped bottom (weak)"; "Stage" with hover "stage (chartforge)"; chart title "Price since listing, with the buy point and the base" |
| IP.learn.history / .funnel / .life / .flow / .shapes / .cases | drawer "Learn", unchanged data; shape names hover |
| IP.learn.cohort (was dead Tiles cohort) | mounted in Learn as "Are IPOs working this year?" |
| IP.diag.* | Learn drawer, unchanged; VerdictFlow stop "WATCH: V-shaped bottom (weak)" |
| IP.cmp.* | route #ipo-compare unchanged |
| IP.plain.* | ipoPlain.tsx (chip words unchanged); plain.ts ipoSpecialistWord, shapeWord |

Changed place: NEW/CLASSIC toggle removed (CLASSIC moved to views/ipo/RetiredIpoViews.tsx, not mounted); RS tile and ladder to drawers; Learn modal to drawer; toolbar filters to More filters. No data producer or payload changed.

## 5. Residual hits

- Masthead nav at 390: `nav.sm-nav` is shared and overflows (flagged 20-22); baseline flagged too. Not fixed here.
- 390 strip: tick labels at +50%/+100%/+150% overlap (shared EmphasisStrip).
- BuyPoint volume "0.5×10d" sits tight to the next column at 1600.
- Inside the closed outcome-ladder drawer, the shared OutcomeHorizonLadder still prints NOT YET PROVEN, "router" and D3-D40 (shared with EP).
- VerdictFlow diagram node still reads "EDGE" (drawer only).
- Rule 6 top-5 check applied to the main list only; BuyPointTile top rows have no reason labels.
- "Are IPOs working this year?" heading kept per brief; the cohort spans the months in the payload, which may be more than one year.
- Checker once printed "session date unknown" (one run); the next run read the session date.
- StageTile and CohortTile (IpoTilesV2.tsx) and the dead Tiles function (IpoScreen.tsx) are unmounted; kept, not deleted.

## 6. Not done

- Owner sign-off and the Fable gate.
- Coherence round for the four signed-off screens (not in this brief).
- RetiredIpoViews is not mounted anywhere; LAB was not touched.
- Visual review of the drawers at full size (checked by verifier and DOM, not by eye).

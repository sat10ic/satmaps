# IPO screen: UX brief 10b (visual v2), report

Attribution-ID attr-satmaps-ux-ipo-v2-20261108-001. Executor: claude-haiku-5-5 (self-reported). Date: 8 Nov 2026.

Risks: the four 390-wide masthead nav flags are shared and unchanged (baseline). Two checker duplicate findings remain (three identical "no base yet" captions; two cards read 4.6%). Four of the five "worth watching" names have no base yet by the payload's own check; the rules are unchanged, so this is an owner decision, not a UI fix. Zero-near state is built but not exercised on live data.

## 1. Question and 3-second gate

Question: "Which new listings are worth watching tonight, and why?"

Round 13 (before the final sort and muting, same layout): three seconds of the hero visual, without reading sentences: seven small charts in two rows, each with a black line and a grey band; the top row is four dark-framed charts, the second row has three charts and the last three are faded grey; a long bar split hatched, black, red; a short table of names. Answer to "which": partly yes (five dark cards against three faded); answer to "why": no, the reason (distance, base, volume) is 12 px caption text.
Redesign applied before this report: cards sorted watch-first, non-watch cards muted (opacity .6), the headline states the count worth watching ("5 are worth watching"). Round 14 gate: "which" yes, "why" still no in three seconds. Not fully met; flagged, not hidden.

## 2. Final checker table (round 14, 1600x1000 and 390)

| CHECK | value | result |
|---|---|---|
| fitsOneViewport | 1000px (<=1000) | PASS |
| jargonHits | 0 | PASS |
| toggles NEW/CLASSIC | 0 | PASS |
| stamps | 0 | PASS |
| min font / <12 / <13 | 12px / 0 / 71 | PASS |
| blueOutsideAct | 0 | PASS |
| console / page errors | 0 / 0 | PASS |
| overflow390 | 30 flagged, all in the shared masthead (
av.sm-nav); outside the masthead nothing overflows (probe at 390) | FAIL, residual (baseline also flagged the masthead) |
| duplicates | 2: "Â· base: no base yet Â· volume too young to read" x3 (BONFIG, TONBO, ZETWERK); "4.6% below the buy point" x2 (ZETWERK, EDELALTS) | FAIL, residual (identical data; not hidden) |

Captures: design/screens/overhaul/ipo/r14_1600.png, r14_390.png (and r14_1600_full.png, r14_1600_half.png, r14_check.json). Earlier rounds: r11 to r13.

## 3. Verifier (tools/ux_overhaul/verify_ipo.cjs, rewritten for this contract)

24 of 24 pass (design/screens/overhaul/ipo/verify_ipo.json). Covers: seven cards = payload nearBuy set (names equal); hero count equals payload and the card verdicts; each card has the IPO-price and buy-point rules, the 5% zone and today's dot; table rows = cards in order; stacked bar sums to 126 and matches the payload split (76 resting, 19 rising, 31 falling); five drawers mount only when open; the resting segment lists exactly the resting names and the list header names the group; drawers render; card click opens the panel, Escape closes it; no runtime errors; no horizontal scroll at 390; cards stack one per row at 390.

## 4. Tests

- tsc --noEmit: exit 0 (after the last source edit).
- vitest (web/ux_verify.config.mts, maxWorkers 1): 590 tests, 587 pass, 3 fail. Failures are outside views/ipo: src/theme/bluelaw.test.ts (blue token in views/command/command.css) and src/components/viz/concepts.test.tsx (coil map edge-case list, presence wheel). Log: design/agent_briefs/_ux_ipo_v2_vitest.txt. Not verified against a pre-change baseline (no git); not caused by files I edited.

## 5. Premise corrections (standing rule 1)

- Buy point is the prior 20-session HIGH (build_ipo.py:495, hi20 = max of highs), not the highest close as the brief's wording said. Explainers say "highest price of the prior 20 sessions". Rule unchanged.
- The brief's explainer said a worth-watching listing "has rested after its listing run". nearBuy (ipoPlain.tsx) does not require a base: it requires liquidity, price above IPO price, and within 5% below the buy point or a breakout. The explainer states the real rule. Rule unchanged.
- Worth watching = IPO_WINDOW call Watch (or Near) or shared Ready. Data today: BONFIG, TONBO, ZETWERK, EDELALTS, SYMBIOTEC are "Watch". Of these, BONFIG, TONBO and ZETWERK fail the payload's "Base formed" check, EDELALTS is in listing week, SYMBIOTEC is already above its buy point ("Wait for a new pause" per its own why). Owner decision needed on whether "Watch" should need a base.
- The brief's stacked-bar example (68 / 40 / 18) is illustrative; the live split is 76 / 19 / 31.
- x-scale: each card spans its own listing to today (0 to today, shared definition). A shared 0-to-103 axis (CMRGREEN is 103 sessions old) would flatten six of seven charts. Deviation, stated here.
- "rust" is not a token in tokens.css; mapped to --down (#c8102e). No blue on the face.

## 6. Element ledger (round 10 -> now)

| round-10 element | now |
|---|---|
| nav, HonestyLine, StateCard compact | unchanged, top of screen |
| IP.hero.h2 (7 near / 126 not) | hero h2 26 px, now also states the worth-watching count |
| IP.hero.say and action line | explainer line under hero (rule, window "As of the 6 Nov close"); action sentence removed |
| IP.hero.dots (133 grey dots, emphasis strip) | drawer "All 133 listings", top (DotStrip, unchanged) |
| IP.hchip.* (above first-day, resting, near buy point + Being tested) | drawer "All 133 listings" (unchanged) |
| IP.explain (resting, buy point, near) | hero explainer (near buy point), RestBar note (resting, rising, falling), WhatToDo note (buy at, wrong below) |
| IP.tb.listed / .seg / .edge | drawer "All 133 listings" toolbar (unchanged) |
| IP.tb.kind / .sort / .find / .filt (More filters) | same drawer toolbar |
| IP.tb.learn | removed as a toolbar item; Learn is a drawer button |
| IP.ip-words (verdict word legend) | drawer board header (unchanged) |
| IP.list.* rows, range bars, 2/0 codes, reason labels | board in drawer "All 133 listings" (unchanged). Range bars and codes are not on the face |
| IP.tile.buypoint (BuyPointTile) | drawer "All 133 listings", right column; the same names lead the face table |
| IP.tile.changed (ChangedTile) | drawer "What changed since last week" (open by default) |
| IP.tile.rs (RsTile) | drawer "IPOs leading before their price" |
| IP.ladder (outcome ladder) | drawer "What usually happens after an IPO breakout" (mounts only when open) |
| IP.dr.* (stock panel) | unchanged; opened by card, table row or board row |
| IP.learn.* / IP.diag.* | drawer "Learn: the record, the steps, the base shapes" (unchanged) |
| IP.cmp.* | route unchanged |
| IP.plain.* | ipoPlain.tsx unchanged; shape words via plain.ts shapeWord |
| new | seven cards (IpoNearCards.tsx: NearCard), RestBar, WhatToDo table, five drawer buttons (ipv2-dbtn) |

## 7. Files

- web/src/views/ipo/IpoNearCards.tsx (new): cards, stacked bar, what-to-do table, verdict and worth-watching helpers.
- web/src/views/ipo/IpoScreen.tsx: new hero and drawer bar; old hero, toolbar, board and drawers re-mounted inside drawers; state filter for the stacked bar; IpoItem gains volTrend and baseLow (types only).
- web/src/views/ipo/IpoTilesV2.tsx: ChangedTile details opens by default (CRLF file, one line).
- web/src/views/ipo/ipo.css: appended ipv2-* block (ink, paper, grey, rust; no blue).
- tools/ux_overhaul/verify_ipo.cjs: rewritten for the v2 contract.

## 8. Not done

- Zero-near state (4 closest, "closest, not there yet") is built but not seen on live data.
- Mood words (sunny, bumpy, stormy) not on this face: the IPO face has no mood word; the shared StateCard carries the engine sentence. Not added to plain.ts.
- Owner sign-off, the Fable gate, and the 3-second "why" are not met (section 1).
- Round 10's hero visual is gone from the face; its data is in the drawer, not redesigned.
- Coherence round on the four signed-off screens: not in this brief.
- Dark-theme capture not taken.

Work log: SatMaps/design/MODEL_WORK_LOG.jsonl (attr-satmaps-ux-ipo-v2-20261108-001). Completed 2026-11-08T15:37:19.6145599+05:30.

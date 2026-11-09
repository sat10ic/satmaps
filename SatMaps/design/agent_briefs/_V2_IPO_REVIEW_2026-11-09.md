FIX

# V2 IPO review: independent reviewer, 9 Nov 2026

Reviewer: claude-opus-5-5 (cloud), reviewing only; no app code changed. Screen built today by an Opus executor and not yet accepted by anyone. Port 5231, checker round 95. Data: payloads as of the 8 Nov close (`ipo.json session` 2026-11-08).

Captures: `design/screens/overhaul/ipo/r95_1600.png`, `r95_390.png`, `r95_1600_full.png`, `r95_check.json`; `review_allstates_1600.png` (block 2 after "all states"); `review_drawer_todo_1600.png`, `review_drawer_all_1600.png`, `review_drawer_changed_1600.png`, `review_drawer_learn_1600.png` (full page with each drawer open).

Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.

## Verdict
**FIX.** The form is right. The small multiples are kept as the owner's template, and they gain a new ruler that is the clearest visual on the face. The band, the blocks and the kill list are applied. Every number I traced matches its payload field.

What fails is the **words that frame the numbers**. Four of them say something the payload does not:
- the definition of "worth watching";
- "near a buy point" for setups the IPO rules call expired or no setup;
- block 2's question about every IPO base when its evidence covers one base class;
- the young-listing sentence.

Add to that tile text density, one datapoint that cannot be reached anywhere, and two numbers on one screen that share a word but have different definitions. All are repairs inside the existing encoding. None needs a new layout.

## Three-second sentences
- **1600 (r95_1600.png, written before reading any text):** "Seven little price charts. Three dark ones sit in front and four are faded. In each, the price line runs up toward a flat ceiling, and a dot sits just short of a diamond on the ruler underneath. Below them are one green bar and a long bar that is mostly hatched."
  - Against the gate question: (a) **yes**, the mood is the headline; (b) **yes**, dark vs faded; (c) **yes**, the ruler shows dot to diamond and the rust tick; (e) **yes**, the mostly-hatched bar.
  - (d) is answered **wrongly**: the picture says "IPO bases work in this mood". The green bar is about shallow-narrow bases, and none of the seven tiles is one (see F3).
- **390 (r95_390.png):** "One listing's price line climbing toward a ceiling with a dot near a diamond; the mood headline above it."
  - (a), (b) and (c) are answered for the first tile only. (d) and (e) are below the fold. The shared masthead takes about 220 px.
  - That is acceptable stacking. It is not a three-second answer for the whole question at 390.

## Orchestrator's doubts: findings

1. **"3 are worth watching" vs the tile labels: the words disagree. Certain.**
   - The explainer says `worth watching = IPO rules: Watch` (`IpoScreen.tsx:150`).
   - The count actually uses `isWorth` (`IpoNearCards.tsx:39`): READY, or a word starting with `watch|near`, taken from the IPO_WINDOW call word, or else from the specialist word.
   - JPL and INDOMIM: `decisions.json` IPO_WINDOW `lifecycle_state FORMING` → glossary `FORMING: "Watch"` (`glossary.ts:44`). These match the explainer.
   - LALITHAA has **no IPO_WINDOW row**. Its only decisions row is `PRESENCE EXPIRED`, and the IPO_WINDOW lookup ignores it. So the word falls back to the specialist word: `items.v = "EDGE"` → `ipoSpecialistWord` → "near a buy point" (`plain.ts:200`).
   - The regex `^near` therefore counts LALITHAA as "worth watching". Its tile verdict "Near a buy point" restates the block title; every tile in the block is near a buy point.
   - Result: 1 of the 3 worth-watching tiles fails the explainer's own definition, and its label says nothing new.
   - The payload meaning of EDGE is "passes all five checks": `checks` 5/5 ✓, `passes` 5.
2. **Expired tiles counted as "near a buy point": true by the price rule, false by the IPO rules. Certain.**
   - BONFIG and ZETWERK: IPO_WINDOW `EXPIRED`, `lifecycle_reason` "horizon over: expiry 2026-11-06 is before 2026-11-08".
   - Both also have `inBase false`, `baseClass null`, `checks[2]` "Base formed" ✕, `breakPermit false` with `permitReason` "no base class yet", and `classNote` "base too young: 2 sessions since the high (minimum 5)".
   - They enter the 7 because `nearBuy` (`ipoPlain.tsx:20`) tests only that the price is within 5% of the prior 20-session high, plus liquidity and being above the IPO price. It has no base condition.
   - So their "buy point ◆" on the ruler and "1.9% / 4.2% below buy point" mark a 20-session high, not a buy the rules would take.
   - CMRGREEN, the third faded tile ("No setup", specialist NO EDGE), is in the same position.
   - Net: the hero count of 7 reads to a beginner as "7 buys are close". By the payload, 3 are worth watching and 4 have no live IPO setup.
3. **Can a beginner read block 2's green bar as applying to the tiles? Yes. Certain.**
   - The question reads "Does buying **IPO bases** work in bumpy markets?" (`IpoV2Face.tsx:268`).
   - The payload lane is `IPO_SHALLOW_NARROW`, label "IPO shallow-narrow base".
   - None of the seven tiles is SHALLOW_NARROW. Their `baseClass` values are SHALLOW_WIDE, IPO_FLAG, DEEP_NARROW, DEEP_WIDE, DEEP_WIDE, null and null. Only 4 of the 150 IPOs are in the class (FUSIONCX, KHERIAAUTO, RFBL, STEAMHOUSE).
   - The tiles never print a base class, only a `shape` ("late base", "ipo base"), so the reader cannot make the link.
   - "0 tonight" has no noun (`:283`).
   - After "all states" the class label disappears and the rows read "sunny markets / bumpy markets / stormy markets" (`:276`, `review_allstates_1600.png`). The block then reads as "IPO buys work in every mood".
4. **Words per tile.**
   - Each tile carries **11 text fragments**: symbol, verdict, 4 corner labels, 2 axis labels, 2 ruler labels and the phrase.
   - Words per tile:

     | tile | with labels | without labels |
     |---|---|---|
     | LALITHAA | 35 | 11 |
     | JPL | 30 | 6 |
     | INDOMIM | 32 | 8 |
     | CREDENT | 30 | 6 |
     | CMRGREEN | 33 | 9 |
     | BONFIG | 28 | 4 |
     | ZETWERK | 28 | 4 |

   - Whole face (main plus the drawer row), visible text only: **416 words with chart labels and 195 without** (numerals counted). Block 1 alone holds 168 label words.
   - The builder's 178 comes from `verify_ipo.cjs:24`, which counts only tokens containing a letter, so "7", "3", "126" and "159" are not counted.
   - The same label template repeats 7 times: "5% zone" ×7, "today" ×14 (once as an axis label, once as "today ₹"), and "buy point ₹", "IPO price ₹ · since", "wrong below ₹", "% below buy point" ×7 each.
   - "See before reading": **partly**. Dark vs faded and the ruler dot-to-diamond read without words. The price-chart area is about 60 of the 228 px tile height, framed by 2 text rows above and 3 below, so each tile looks text-led.
5. **Empty bottom-right and the single bar: honest emptiness, not unfinished.**
   - The empty fourth slot is what 7 tiles leave in a 4-column grid (tile boxes measured at x = 24/415/805/1196).
   - The space under block 3 is there because block 2 is 2 lines taller. Both blocks are 149 px tall, and content ends at 936 of 1000.
   - Block 2 being one bar is honest: the payload has per-mood data for one IPO class only.
   - The problem is what that bar claims (F3), not that it is alone.
6. **Young-listing sentence vs the payload: it does not match. Certain** (read from `web/tools/build_ipo.py`; read-only, not run).
   - "Graded": there is no grade field in `items[]`. Verdicts are categorical (EDGE / WAIT / WATCH / NO EDGE), plus `passes` 0–5.
   - "Never blocked": listings younger than `minAge` 5 sessions are forced to `WATCH` "Listing week … no base yet" (`build_ipo.py:469-470`, `:546-547`).
   - Their breakout flag cannot fire, because `bo` requires `age >= minAge` (`:510`).
   - A base younger than 5 sessions gets `breakPermit false` (BONFIG and ZETWERK, at 11 sessions old, are blocked this way tonight).
   - ADR is `None` under 5 bars, and "rules that need it stay off" (`:499`; 8 listings have `adr` null).
   - "Swing wider" is the only true part: the right-side tightness band is `max(12%, 2.2 × ADR)` (`:383`, `:516`). `nearPct` 5% and `waitPct` 15% are fixed and not scaled by ADR.
7. **RetiredIpoViews: not reachable from anywhere. Certain.**
   - `grep` finds no importer of `RetiredIpoViews` or `DotStripClassic`. LAB › Retired (`LabScreen.tsx:379-389`) mounts the 7 other Retired* components but not this one.
   - Its unique datapoint is the count in the classic strip's title: "N of M IPOs trade above their IPO price" (inventory `IP.hero.say`, first clause). Nothing on the screen prints it.
   - `aboveTxt` and `nAbovePrice` are computed at `IpoScreen.tsx:126-127` and never rendered. They were already unrendered in the v1 code (`cda4ada:125`), so the loss predates this build.
   - The dot strip in "All 133 listings" draws every IPO against the IPO-price rule, so the information is visible, but the count is not.
   - The dashed "unlock watch" rings are covered by `LockChip` on each row of the All-listings drawer.

## Criteria

| # | criterion | result | evidence |
|---|---|---|---|
| 1 | Three-second gate | PASS | r95_1600: dark/faded small multiples answer "which", the ruler answers "how far", the stacked bar answers "the rest". Chart forms match their questions (small multiples, bar with whisker, stacked bar). Block 2's referent is wrong; scored under 10 and 11. |
| 2 | Real redesign | PASS | Kill list applied, checked against the v1 r19 and r30 captures: boxed why-chips, boxed verdict pills, the 5×7 number table on the face, the 2-line explainer, boxed drawer buttons and the StateCard line are all gone. New: band, numbered blocks, per-tile ruler. Tiles kept by owner order (brief §1). |
| 3 | Visuals did not decrease | PASS | r19_1600 (last v1 below 30): 7 tile charts + 1 stacked bar = 8. r95: 1 ribbon + 7 charts + 7 rulers + 1 lift bar + 1 stacked bar = 17. No visual replaced by a sentence. |
| 4 | Text budget | FAIL | 195 words without chart labels, counting numerals (my DOM walk of visible text; the builder's letters-only counter gives 178). The label templates repeat 7× per block ("5% zone" ×7, "today" ×14). Explainer: 1 line, 3 terms (PASS). |
| 5 | Plain words | PASS (notes) | Checker jargon 0. No evidence words on the face; the lane hover holds "PROMISING-IN-STATE". "Works" with n = 159 ≥ 20. Notes: "ipo base" in lower case (`IpoNearCards.tsx:104`); a shape name ("late base") sits on the face while the class name ("Shallow wide") is in the hover, so one base has two names. |
| 6 | Two-tier state | PASS | `I2-HEAD-SMALL` "bumpy for small and mid caps (choppy)" = `decision_strip.state.effective_state` CHOPPY. Side line "large caps sunny (expanding)" = `state.router` EXPANDING. "rebounding" = `market_state.phase` BOUNCE. "10 sessions since the washout" = `days_since_flush` 10. Ribbon: 120 cells at 1600, 40 at 390. Its cells are large-cap mood and say so (known shared gap; ribbon today-cell colour ignored as instructed). |
| 7 | Scope words | PASS | Block 1 "sorted worth watching first, then distance · all states (no per-mood data yet)"; block 2 "in this state · studies to 3 Nov · 20 sessions later" with a one-click "all states"; block 3 "today · all states (no per-mood data yet)". No per-mood number without a `by_mood` field. |
| 8 | Polymorphic direction | FAIL | The payload has graded per-listing data: `passes` 0–5 and `checks[5]`, plus `breakPermit` and `baseClass`. On the face each tile shows only a categorical word; the checks are only in the tile hover. No L0–L7 backdrop beyond the band. Four coach lanes and mother/child: n/a on IPO. |
| 9 | Nothing removed | FAIL (pre-existing) | Spot-checked, all render: All-listings dot strip; chips "Above first-day high 38 in 100", "Resting now 77", "Near 7"; LISTED 3M/6M/8M and All/Mainboard/SME filters; the What-to-do table (7 rows = tiles, same order, `review_drawer_todo_1600.png`); Changed this week (`review_drawer_changed_1600.png`); Learn (`review_drawer_learn_1600.png`); After a breakout and Leading before price (verify opens both); the tile → IPO panel, which Escape closes; the 5 checks in the tile hover; ADR in the tile hover. **Unreachable:** the "N of M trade above their IPO price" count (`IP.hero.say`), because RetiredIpoViews is not mounted. |
| 10 | Values correct | FAIL (words; every number matches) | 12 numbers traced, all equal to the payload: LALITHAA pivot 388.5 → ₹389, close 372.65 → ₹373, issue ₹201 and retI 85.4 → +85%, baseLow 334.2 → ₹334, dist 4.08 → 4.1%, depth 19.29 → 19%; CREDENT dist 0.27 → 0.3%; BONFIG close 664.75 → ₹665 and baseLow 657.65 → ₹658; block 2 n 159, asof 2026-11-03, action PILOT 0.25× → "pilot at quarter size", tonight_count 0; block 3 72 / 24 / 30 = 126 (verify sum PASS). **Words that disagree with the payload:** "worth watching = IPO rules: Watch" (LALITHAA is EDGE with no IPO_WINDOW row); "near a buy point" for IPO_WINDOW EXPIRED tiles with no base; block 2 "IPO bases" (the lane is shallow-narrow only). Two definitions of "near a buy point" on one screen: the face uses `nearBuy` (7), while the "Changed this week" drawer lists CREDENT under **"No longer near a buy point"** although CREDENT is a face tile 0.3% below. That drawer uses specialist EDGE as "near" (inventory IP.tv2.chg.lost). "Resting" is 77 in the All drawer (`inBase`, includes 5 near-buy tiles) and 72 in block 3 (resting and not near). |
| 11 | Honesty | FAIL | Freshness: "Data as of 8 Nov close" = `ipo.json session` 2026-11-08 (PASS). The young-listing line states a rule the payload does not apply (doubt 6). Block 2's green bar invites a reading the data does not support (doubt 3). The empty and loading band states are plain sentences (`IpoV2Face.tsx:209-210`); the zero-near state was not seen live. |
| 12 | 390 | PASS | r95_check `overflow390` 0, minimum font 12 px, 0 below 12. Verify: one tile per row, 40 ribbon cells, nothing below 12 px. |
| 13 | Mechanics | PASS | r95 checker: every row PASS (jargon 0, stamps 0, toggles 0, blueOutsideAct 0, console/page errors 0/0, duplicates 0, fitsOneViewport 1000 with content ending at 936, coherence gates 0). verify_ipo: **53 of 53 PASS**. No Electric Blue on the face; IPO has no ACT. |
| 14 | Not AI slop | PASS | Newsprint plus rules; no card grid of generic boxes; the tiles are data small multiples; no decorative filler. |

## Named repairs (FIX)

- **F1. Definition of "worth watching" and the EDGE verdict word.**
  - Where: `IpoNearCards.tsx:38-39` and `:95`; explainer at `IpoScreen.tsx:150`.
  - Right looks like: the explainer says what `isWorth` does, "worth watching = IPO rules say Watch, or all 5 IPO checks pass". The tile word for specialist EDGE says that ("All checks pass"), not "Near a buy point".
  - Change it locally in `verdictWord`; `plain.ts` is shared.
- **F2. Hero count and the faded tiles.**
  - Where: `IpoScreen.tsx:149`; ruler label at `IpoNearCards.tsx:115-116`.
  - Answer line: "3 new listings are worth watching tonight; 4 more sit near their 20-session high but fail the IPO rules."
  - Ruler: when `inBase` is false, label the diamond "20-session high", not "buy point".
  - Expired tile word: "Window over".
  - The number 7 stays available, because the rule itself does not change.
- **F3. Block 2 referent.**
  - Where: `IpoV2Face.tsx:268`, `:276` and `:283`.
  - Question: "Does the shallow-narrow IPO base work in bumpy markets?"
  - Keep "Shallow narrow IPO bases" as the row group label in the all-states view too.
  - Replace "0 tonight" with "none of the 7 above is this kind of base".
- **F4. Young-listing line.**
  - Where: `IpoV2Face.tsx:285`.
  - Replace with what the payload does: "First 5 sessions: watch only, no breakout. After that, a listing's own daily range widens its tightness band."
  - Or move it into the hover and drop it from the face. Either way, no "graded" and no "never blocked".
- **F5. Tile text.**
  - Where: `IpoNearCards.tsx:84-86`.
  - Print "5% zone", "today" and "IPO price" once, as a legend in the block 1 header.
  - Drop the right-hand "today" axis label (the dot already marks today).
  - Keep only the prices and the gain per tile.
  - Target: ≤ 7 fragments per tile; face ≤ 180 words counting numerals.
- **F6. Lower-case acronym.**
  - Where: `IpoNearCards.tsx:104` (`shapeWord(...).body.toLowerCase()` turns "IPO base" into "ipo base").
  - Keep "IPO".
- **F7. Graded checks visible (criterion 8).**
  - Where: `IpoNearCards.tsx:89`.
  - Add a 5-pip check strip per tile (filled = pass) next to the phrase, from `items.checks`.
  - This also shows at a glance why BONFIG and ZETWERK fail ("base formed" ✕). No new data needed.
- **F8. Unreachable datapoint.**
  - Where: All-listings chips at `IpoScreen.tsx:174-177`, or LAB › Retired at `LabScreen.tsx:389`.
  - Print `aboveTxt` ("86 of N IPOs trade above their IPO price") in the All-listings chips, or mount `RetiredIpoViews` in LAB › Retired. The LAB route would need `ipo.json` loaded, which is likely why it was skipped.
- **F9. One word, one definition.**
  - Where: Changed drawer (`IpoTilesV2.tsx` ChangedTile, groups "Newly near a buy point" and "No longer near a buy point"); All drawer "Resting now: 77".
  - Rename the Changed groups to "Newly passing all checks" and "No longer passing all checks" (they test EDGE).
  - Label 77 as "resting, including 5 near a buy point", or show 72.

## Could not check
- **Dark theme:** not captured (not requested by the checker).
- **Zero-near state:** the "closest, not there yet" branch was not seen; 7 are near on live data.
- **Lift-bar positions:** `liftX` scale is shared code. I confirmed the bumpy bar sits right of the centre rule with a whisker, matching +0.62 (CI +0.16 to +1.11), but did not measure pixel positions.
- **"Works" mapping:** the payload word is PROMISING-IN-STATE with FDR q = 0.08. That mapping is shared `moodVerdictWord` (`plain.ts:416`) and outside this screen. Noted, not scored.
- **tsc and vitest:** not run. Six executors are editing other folders; the checker and verify ran clean with no compile errors.
- **Hover rendering:** checked as `title` strings in the DOM, not as rendered tooltips.

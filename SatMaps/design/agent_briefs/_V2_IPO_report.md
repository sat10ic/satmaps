# V2 IPO report (overhaul v2 grammar pass), 9 Nov 2026

Designer and executor: claude-opus-5-5 (cloud session). Brief: `design/ux_overhaul/briefs/V2_IPO_2026-11.md`, written before the code. Dev server: 5203 (started and stopped by me). Data: payloads as of the 8 Nov close.

## Question
"Which new listings are near a buy point tonight, which are worth watching, and does this kind of buy work in today's mood?"

## What the capture answers in three seconds (written from `v2_r3_1600.png` before re-reading its text)
- The mood is bumpy for small and mid caps. The ribbon shows recent stormy cells after a sunny run.
- Seven small charts. Three are dark (LALITHAA, JPL, INDOMIM): those are worth watching. Four are faded.
- Each chart has a ruler underneath. It shows today's dot sitting just left of the buy-point diamond, inside the shaded zone, with a rust tick at the "wrong" level.
- One green bar: IPO bases work in bumpy markets.
- The other 126 listings: mostly resting (hatched), then rising (black), then falling (red).
- All five answers can be read without reading a sentence.

## What changed
The small multiples stay the hero, in the same form. Each tile keeps its price path since listing, the IPO-price rule, the buy-point rule, the 5% zone and today's dot. The chart area is taller (viewBox 100 → 136).

Around the tiles:
- **Band:** a two-tier mood headline from `decision_strip.state.effective_state` and `state.router`. Below it, a 120-session StateRibbon (40 sessions at 390 px), plus the phase and the days since the washout.
- **Answer line:** a single sentence.
- **Explainer:** one line covering three terms.
- **Three numbered blocks on rules:**
  1. The tiles.
  2. "Does buying IPO bases work in bumpy markets?": a bar with a whisker per mood. The default is this state; one click on "all states" shows sunny, bumpy and stormy.
  3. "What are the other 126 doing?": the stacked bar, with legend keys.
- **Drawers:** six text links. The new one is "What to do", which holds the v1 table unchanged.

Inside each tile:
- The verdict is now a plain word.
- One label phrase of at most 6 words.
- The age moved to the x-axis label and the gain to the IPO-price label.
- A new ruler: wrong below ▪ → 5% zone → buy point ◆ → today ●, with a distance label.
- All the old sentences, the ADR line and the five checks are in the tile hover.

Files:
- New: `web/src/views/ipo/IpoV2Face.tsx` (IpoBand, Block, IpoMoodBlock, moodRows, actionWords).
- Edited: `IpoNearCards.tsx` (NearCard grammar, Ruler, phraseOf, verdictWord, RestBar `legend` prop), `IpoScreen.tsx` (face, drawer list, `adr` type field), `ipo.css` (appended v2 block).
- Rewritten: `tools/ux_overhaul/verify_ipo.cjs`.

## Kill list applied (file:line refers to the v1 code)
- StateCard compact line (`IpoScreen.tsx:143-148`): replaced by the band. The breadth sentence moved to the band hover and the "What to do" drawer.
- Two-line explainer (`:151`): now one line with three terms. The full "near" rule is in its hover.
- Boxed why-chip (`IpoNearCards.tsx:69`): now the label phrase.
- Boxed verdict pill (`:83`): now a plain word. "(IPO rules)" is in the block 1 header hover.
- Tile header sentence and two-line caption (`:68`, `:82`): moved into chart labels, the ruler and the hover.
- What-to-do number table on the face (`IpoScreen.tsx:154`): moved to a drawer. Its numbers are now on the rulers.
- Stacked-bar note (`IpoNearCards.tsx:97`): replaced by legend keys and a hover.
- Boxed and black-filled drawer buttons (`ipo.css:298-299`): now text links.
- The hero's "126 others are not": moved to block 3's question.

## Datapoint ledger
- Count in = count out. Every v1 face element and every IP.* inventory id has a place; the brief §6 lists them, and 0 are missing.
- Renamed drawer labels only; the contents are unchanged:
  - "What changed since last week" → "Changed this week"
  - "IPOs leading before their price" → "Leading before price"
  - "What usually happens after an IPO breakout" → "After a breakout"
  - "Learn: …" → "Learn the bases"
- New on the face: the IPO lane by mood (`decision_strip.lanes[IPO_SHALLOW_NARROW].by_mood.*.{word,number,n,asof}`, `tonight_count`, `action`). The evidence word appears only in the row hover.
- New in each tile's hover: `items[].adr`.

## Counts
- **Visuals on face:** v1 r30 had 8 (7 tile charts and 1 stacked bar; the StateCard line was text). v2 has 17: 1 ribbon, 7 tile charts, 7 rulers, 1 lift bar and 1 stacked bar.
- **Face words:** 178 by the verifier counter (161 in the face plus 17 in the drawer links). The counter excludes svg, `[data-chart-label]`, hovers and the shared honesty line. The budget is 180.
- **v1 face words:** about 500, estimated by hand from `v2_r0_1600.png`. It was not run through the same counter, because the v1 code is replaced.

## Scope words
- Block 1 (tiles) prints "all states (no per-mood data yet)", because `ipo.json items[]` has no mood field.
- Block 2 prints "in this state", with one-click "all states" (payload `by_mood`).
- Block 3 prints "today · all states (no per-mood data yet)".
- No per-mood number was invented.

## Young IPO rule
- Block 2 shows it as a display line: "Young listings swing wider: graded, never blocked." Its hover explains the ADR-from-5-sessions basis.
- Each tile hover shows that listing's own usual daily range.
- No rule or threshold was changed.

## Checker (check_screen ipo; rounds 30–34 → v2_r0…v2_r3)
- **r30 = v2_r0 (before):** all PASS. Page 1000, content end 958.
- **r31 = v2_r1:** all PASS. Content end 863.
- **r32:** discarded. The app bundle failed while another executor was mid-edit (EP/LAB files gave a 500). It was not copied to a v2 name.
- **r33 = v2_r2:** all PASS. Content end 936.
- **r34 = v2_r3 (final):**
  - All PASS: windowless, rankBasis, explainers, glyphMeanings, minN and weakReasons all 0.
  - fitsOneViewport: 1000 / content end 936.
  - jargon 0, toggles 0, stamps 0, blueOutsideAct 0, errors 0/0, overflow390 0, duplicates 0.
  - Min font 12 px.
- The checker and verifier were run on Linux through a scratchpad preload shim (`pwshim.cjs`). It maps the scripts' Windows Playwright require and exe paths to `/usr/local/lib/node_modules_global/playwright` and `/opt/pw-browsers`. No shared file was edited for this.

## verify_ipo.cjs (rewritten from the manifest)
- Final run: **53 of 53 PASS**. Output: `design/screens/overhaul/ipo/v2_verify_ipo.json`, plus `v2_verify_390_full.png`.
- An earlier run had 52 of 53; the only failure was a 500 from another executor's broken module.
- It covers:
  - fit; band = effective state and router; ribbon 120 cells, 40 px, today last
  - three blocks with questions; the answer line equals payload counts
  - tiles = the nearBuy set, worth-watching first; each chart's rules, zone, dot and label collisions
  - each ruler's marks and distance label = payload `dist`
  - no pills or chips; verdict word unboxed; phrase ≤ 6 words
  - scope words and rank basis
  - block 2: this mood by default, n from `by_mood`, verdict carries the mood, bar only when n ≥ 20, green only on Works, the all-states toggle both ways
  - young-rule line
  - stacked bar sum and split; the resting part lists the resting names
  - ≤ 180 words; visuals ≥ v1; no blue on the face; the shared coherence gates
  - six text-link drawers, unmounted while closed, each opens; table rows = tiles
  - tile opens the panel and Escape closes it; no runtime errors
  - at 390: no overflow, one tile per row, 40 ribbon cells, nothing under 12 px

## tsc / vitest
- **tsc --noEmit:**
  - Exit 0 at my earlier rounds.
  - The final run shows 7 errors, all in other executors' folders, which are mid-edit: `views/setups/SetupsScreen.tsx` (DeskItem.gates, ValuesDrawer) and `views/today/edge/MotherChild.tsx` (SPECIAL_SESSIONS).
  - 0 errors in `views/ipo`. Not fixed by me.
- **vitest, targeted** (`src/views/ipo src/theme`, ux_verify config): 3 files, 28 of 28 passed.
- **vitest, full:** 55 files, 727 of 728 passed. The only failure is the known baseline `src/views/lab/lab_provenance.test.ts`.

## Shared-file edits
None. I import read-only from `components/StateRibbon`, `lib/deskData`, `lib/tonightV2` (liftOf, liftX), `lib/plain` (moodVerdictWord, PHASE_WORDS) and `views/tonight/tonight-v2.css` (t2-* classes, as MAP and COMMAND do).

## ASK LOCAL
- `ipo.json items[]` needs a per-mood field before the tiles and the stacked bar can be filtered "in this state". Option A: a `byMood` near-buy outcome per base class. Option B: the session mood at each listing's signal from `market_state_history_asof`. Until then both lists stay pooled and say so.
- `mood_calendar.json` holds large-cap mood history only. The band ribbon is labelled "large-cap mood" (same gap as TONIGHT).

## Not done / unverified
- Owner sign-off: not done; this is the executor's gate only.
- Dark-theme capture: not taken.
- The zero-near state (4 closest, "closest, not there yet") is built, but not seen on live data (7 are near tonight).
- `RetiredIpoViews.tsx` (the CLASSIC strip) is still not mounted in LAB › Retired. It was not mounted in v1 either, and LabScreen is outside my folder.
- Rule observation, not changed: block 2's evidence is for one base class (shallow narrow). Tonight none of the seven near-buy tiles is in that class (`tonight_count` 0), and the block says "0 tonight".
- 390 px: the shared masthead takes about 220 px before the band (shared chrome, unchanged).

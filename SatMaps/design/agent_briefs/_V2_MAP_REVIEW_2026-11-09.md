REDESIGN (block 2 only; blocks 1, 3 and 4 stand with the named FIX items below)

# V2 MAP review, 9 Nov 2026 (independent reviewer, claude-opus-5-5)

Route `#map`, dev server 127.0.0.1:5216, checker round 90 (`design/screens/overhaul/map/r90_*`), payloads of 8 Nov close (`edge.json`, `today_slice.json`, `decision_strip.json`, `market_state.json`, `mood_calendar.json`, all session 2026-11-08). Accepted capture under review: `v2_r7_1600.png`; last v1: `r5_1600.png` (6 Nov data).

## OWNER DECISION items (found in code; not approved or rejected here)

**OD-1. Hero rule: "money went to" now ranks by return × money, not by money alone.**
- Where: `web/src/views/map/MapScreen.tsx:285` calls `mapFlowHero` (`web/src/lib/plain.ts:453-463`). The ranking key is `(b.ret ?? 0) * b.v` at `plain.ts:454`.
- Before: `mapHeroSentence` (`plain.ts:329-340`, still exported, no longer called) sorted rising and falling blocks by `b.v` (`plain.ts:332`).
  - `b.v` is the group's summed `adtvCr`: rupees crore traded a day, a 20-day average.
- Now: the key is `% return in the window × ₹ Cr traded a day` ("money moved").
- Effect on the 8 Nov payload, which I recomputed:
  - 1600 (industry tiles):
    - old rule: "Money went to **Finance and Pharmaceuticals & Biotechnology** today; Banks and IT - Software lost." (Finance +0.07 % on ₹4,874 Cr.)
    - new rule: "Money went to **Industrial Products and Electrical Equipment** today; Banks and IT - Software lost."
    - The fallers are the same under both rules.
  - 390 (sector tiles):
    - old rule: Financial Services and Consumer Discretionary.
    - new rule: Industrials and Healthcare.
- Note for the owner, applying under both rules: only 4 of 58 industries fell today, all within 0.25 %. The hero says "Banks and IT - Software lost".
  - Banks: −0.24 % money-weighted, but 25 of 41 stocks rose.
  - IT - Software: −0.09 %, with 49 of 69 up.
  - Both tiles are beige on the ramp. The sentence names losses the picture does not show.

**OD-2. Rank-slope window: "20 sessions ago" now means 20 sessions, not 60.**
- Where:
  - block 3: `web/src/views/map/mapV2Data.ts:52` (`from = r[L-21]`);
  - drawer "Sub-industries climbing": `MapScreen.tsx:474` (`a = t.rank[Math.max(0, L-21)]`).
- Before: `rank[0]`, the first of 61 `rankDates`, = 2026-08-12. That is 60 sessions back, printed as "20 sessions ago".
- Now: `rank[L-21]` = 2026-10-09. This equals `edge.json phase.industries[].rk20`, the field the treemap hover already prints as "▲N in 20 days".
- "Places climbed" changed meaning from a 60-session climb to a 20-session climb. Recomputed on the 8 Nov payload:

| Industry | Places climbed, old rule | Places climbed, new rule |
|---|---|---|
| Agricultural Food & other Products | 38 | 5 (drops off the list) |
| Ferrous Metals | 34 | 14 |
| Capital Markets | 20 | 14 |
| Leisure Services | −2 | 14 |
| Finance | 4 | 13 |
| Food Products | 2 | 12 |
| Construction | 1 | 12 |
| Transport Infrastructure | 35 | 35 (unchanged) |

## Three-second reads (picture before text)

- **1600 (`r90_1600.png`):**
  - What the picture said: money went into Industrials, where Industrial Products is darkest green. Financials and IT are big but flat beige, and nothing is red today. IT is the only sector with a green lead, and it is shrinking. Every other sector sits under a red hairline that deepens for Telecom, Diversified and Industrials. Transport Infrastructure climbed furthest. This week's phase bar shifted toward rust.
  - Against the gate question:
    - (a) green: yes; red: there is none in the data;
    - (c) yes;
    - (d) yes;
    - (b) **no for "new or continuing"**: the three "new: turning up" sectors (Consumer disc., Financials, FMCG) draw as flat hairlines indistinguishable from "still lagging". Only the word column says "new".
- **390 (`r90_390.png`, `review_full_390.png`):**
  - What the picture said: Industrials and Healthcare are the green sector tiles, Financial Services is the biggest and flat, and nothing is red. Below that, the same block 2, 3 and 4 picture, smaller.
  - Against the gate question: (a), (c) and (d) are answered. (b) fails the same way, and the today bars are 2-4 px.

## Criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Three-second gate | **FAIL (block 2)** | `review` crop of the right column at 2x: block 2's running-lead bars share one scale (`MapV2Blocks.tsx:61`, `cmax` = Telecom −13.97). The rows for Consumer disc. (rel20 −0.31), Financials (−0.90), Energy, Utilities and Healthcare are hairlines. "New: turning up" is defined as rel20 < 0 and rel5 > 0 (`plain.ts:439-443`), but a running lead since 20 sessions ago that stays below zero cannot draw "turning up", so the encoding cannot show the word it prints (addendum rule 7). Blocks 1, 3 and 4 pass. Also treemap sector bands: 5 of 11 show no name (Energy ₹4.0k, FMCG ₹3.5k, Telecom ₹2.9k, Utilities ₹2.2k, Services ₹2.1k), and 3 are clipped mid-word ("INFORM", "COMMODITI", "HEALTHCARI"); this was carried over from v1 r5 (FIX-1) |
| 2 | Real redesign | PASS | Gone from the face: black rail bars, the 4 toggle rows, chip crumbs, the chip legend, the SectorLead table, NEW/LOST chip lists and the 0.30 scale (verify: "No black header bars / table / chip rows" PASS). New grammar: band, numbered blocks, slope strip, stacked phase bars |
| 3 | Visuals did not decrease | **FAIL (one element, FIX)** | v1 r5 face: treemap, ramp, the above-50 dot gauge ("43 in 100 above their 50-day average", with a slider), the 12×3 sector table bars, 3 hatch overlays and breadth underlines. v2: ribbon, treemap + underlines + hatches, ramp, 12 running-lead charts, 12 today bars, 20-cell mood strip, 8 slopes, 2 stacked bars, 2 swatch pairs; net count up. **But the above-50 gauge became hover prose** (`MapScreen.tsx:279` `stateHover`, inside the band headline's HoverTerm). FIX-2 |
| 4 | Text budget | PASS (words) / **FAIL (repeats, folds into the block 2 redesign)** | 158 face words (my rerun of `verify_map.cjs`, `review_r90_verify.json`). Explainer is 1 line with 3 terms. Repeated row text: "still lagging" ×8 and "new: turning up" ×3 in block 2; "all states (no per-mood data yet)" ×3 |
| 5 | Plain words | **FAIL (wording, FIX)** | No evidence words on the face; verdict "Not enough proof yet in bumpy markets" (n = 0, correct). Block 4 move rows print the new phase in rust: "Industrials (sector) **turning up**" for a downgrade (powering up → turning up, `MapV2Blocks.tsx:145`), which a beginner reads as good news in red. FIX-3. The drawer slope prints "▼ 35" for a 35-place climb (FIX-5) |
| 6 | Two-tier state | PASS | Screen: "Mood: bumpy for small and mid caps (choppy)" = `decision_strip.state.effective_state` CHOPPY; "large caps sunny (expanding)" = `state.router` EXPANDING; "rebounding" = `market_state.phase.value` BOUNCE; "10 sessions since the washout" = `days_since_flush.value` 10. Ribbon has 120 cells and today outlined (verify) |
| 7 | Scope words | **FAIL (minor, FIX)** | Blocks 2, 3 and 4 print "all states (no per-mood data yet)", which is correct: no MAP payload has per-mood sector or industry returns. The treemap caption (block 1, `MapScreen.tsx:333-336`) and the status line print no scope word. FIX-4 |
| 8 | Polymorphic visible | PASS (within the data) | The mood is carried in the band, the status verdict and the 20-cell mood strip over block 2. Graded 0-100, L0-L7, coach lanes and mother/child have no MAP payload field. Caveat: block 2's mood strip is large-cap mood (`mood_calendar` router) over sector bars |
| 9 | Nothing removed | PASS with **FIX** | Spot-checked 12, each opened or rendered:<br>• above50 + net breadth + W3 + legacy regime: band hover, `:279`<br>• Nifty 500 window: ramp title, `:336`<br>• traded ₹80.7k: status<br>• EDGE/WATCH: status 0/1<br>• window row: 8 windows<br>• group/colour/rank-window/find/theme/universe/liq/reset: `review_popover_1600.png`<br>• names not drawn: hover `:335`<br>• tile hover with all 8 windows, phase, rank and flags: `review_hover_banks_1600.png`<br>• values table, 58 rows: `review_drawer_values_1600.png`<br>• sector 1D/1M/3M: `review_drawer_sectors_1600.png`<br>• NEW/LOST 18/37: `review_drawer_moves_1600.png`<br>• colour modes phase/rank/surge/edge/flow/vs-N500 render with keys: `review_colour_*_1600.png`<br>• LAB › Retired dot plot (verify)<br>**Defect:** the drawer labelled "Sub-industries climbing" opens on *industries*, a duplicate of block 3 (`MapScreen.tsx:128` default `"industries"`, `:302`). Sub-industries are reachable only by a second click on an in-drawer toggle (`review_drawer_sub_1600.png`). FIX-5 |
| 10 | Values correct | PASS | All 10 traced to their payload fields (table below) |
| 11 | Honesty | **FAIL (FIX)** | Freshness "Data as of 8 Nov close" = payload session 2026-11-08 ✓. A missing `edge.json` gives plain sentences per block ✓. **A missing `today_slice.json` gives a blank page**: a React "Rendered fewer hooks than expected" error, because `if (err) return` at `MapScreen.tsx:271` runs before the `useMemo` hooks at `:272-273` (`review_missing_slice_1600.png`). A missing `mood_calendar.json`: the band says "Mood history not built yet" but its caption still prints "last 0 sessions · today outlined" (`MapV2Blocks.tsx:45`, `review_missing_moodcal_1600.png`). FIX-6 |
| 12 | 390 | **FAIL (shared masthead, not MAP)** | Checker overflow390 = 22, all at `div.sm-root` (masthead). In `r90_390.png` the nav labels overlap. The MAP body itself has scrollWidth 390 and verify "no overflow inside the MAP body" PASS. Min font 11 px on the 6 masthead stage labels. The MAP body re-flows correctly |
| 13 | Mechanics | PASS for MAP | Checker r90: windowless, rankBasis, explainers, glyphMeanings, minN, weakReasons, jargon, toggles, stamps, blueOutsideAct, console/page errors and duplicates all 0; fits at 1000. FAIL only on font and overflow390, both masthead. `verify_map.cjs` 53/53 PASS. Electric Blue sits on the hero row of the F12 dumbbell inside the closed "Sub-industries climbing" drawer (`F12DumbbellQueue.tsx:7`); it is off the face, but MAP has no ACT, so it should go (FIX-5) |
| 14 | Not AI slop | PASS | Newsprint + rules; no cards, gradients or icon rows; green/rust t2 tokens; no blue on the face |

### Values traced (criterion 10)

| On screen | Payload / recomputation | Match |
|---|---|---|
| ₹80.7k Cr a day on the map | Σ `today_slice.rows[].adtvCr`, mapped with turnover, 2,457 rows = 80,749.4 | ✓ |
| FINANCIAL SERVICES ₹19.4k Cr ▲ +0.0 % today | Σ adtvCr 19,387; money-weighted 1D +0.05 | ✓ |
| INDUSTRIALS ₹12.4k Cr +1.6 % today | 12,358; +1.58 | ✓ |
| Banks −0.2 % today | `groups.industry` Banks `win.1D.tw` −0.24 | ✓ |
| Industrial Products +2.0 %, Electrical Equipment +1.4 % | `tw` 1.96, 1.44 | ✓ |
| edge engine likes 0, watches 1 | `edge.industries` verdicts: EDGE 0, WATCH 1 (Transport Infrastructure) | ✓ |
| IT "leading, fading" | `edge.idx`: rel20 +2.01, rel5 −4.59 (Nifty 500 +7.43 % over 20 sessions, +5.61 % over 5) | ✓ |
| Financials "new: turning up" | rel20 −0.90, rel5 +2.16 | ✓ (word right; picture cannot show it) |
| Transport Infrastructure ○46 │15 ●11 ▲35 | `industries.rank` [L-21]=46, [L-6]=15, [L-1]=11; `phase.rk20` 35 | ✓ |
| Phase bars 12/8/22/15 → 8/8/22/19, 57 | `phase.industries` phWk/ph counts (58 incl. one excluded unmapped/few row) | ✓ |

Unit and window check: the block 2 "today" bar is the sector's session return *minus* the Nifty 500 (`mapV2Data.ts:36`), computed from `edge.idx` (cap^0.7×turnover^0.3 weights). The treemap band shows the absolute return from `today_slice` (25 %-capped turnover weights). For Industrials that is +1.08 points vs the index in block 2 against +1.6 % in the treemap: two sector-return definitions on one face. The words are correct in the block 2 hover, but the column header says only "today" (folded into the redesign below).

## REDESIGN: block 2 "Which sectors lead, new or continuing?"

- **Fails:** criterion 1 (new vs continuing is not visible), criterion 4 (8× "still lagging") and coherence rule 7 (the word and the bars disagree).
- **Cause:** the question is two things at once, a 20-session lead and a 5-session lead. The visual standard maps that to a scatter with named quadrants. Running-lead bars on a shared scale flatten every sector but IT and the deep laggards.
- **Encoding I would use:** a sector rotation map (RRG-style) built from the fields the block already computes (`rel20`, `rel5` in `mapV2Data.sectorStrips`). It needs no new data and no rule change.
  - x = lead over Nifty 500 across 20 sessions;
  - y = lead across the last 5 sessions;
  - one dot per sector, sized by money traded a day, with a 5-session tail (rel5 recomputed at each of the last 5 sessions from the same `idx` series);
  - quadrant names printed once: still leading / leading, fading / new: turning up / still lagging;
  - n < 5 drawn hollow and unranked;
  - the 20-cell mood strip stays as a thin top rule.
- **What moves:** the running-lead bars move to the existing drawer "Sector returns 1D · 1M · 3M" (or a new drawer), so nothing is lost. The today-vs-index bar becomes the hover.
- **Result:** "New" becomes a dot crossing upward from the bottom-left. The owner's standing rule "never regress the RRG visuals" points the same way.

```
2 Which sectors lead, new or continuing?   ranked by lead over Nifty 500 · all states (no per-mood data yet)
  ▓░▓▓░░▓▓▓░░▓▓▓░▓░░▓▓  (mood, 20 sessions)
         last 5 sessions ▲
  new: turning up        |        still leading
      Financials ●~~      |
      FMCG ·~             |
      Consumer disc. ●~   |
  ────────────────────────┼──────────────────────▶ 20-session lead
  still lagging           |        leading, fading
   Telecom ●~  Industrials ●~    |      ●~ IT
   Diversified ·          |
  dot size = money traded a day · tail = last 5 sessions
```

## FIX list (each with where and what right looks like)

1. **Unnamed sector bands in the treemap** (`F13NestedTreemap.tsx:28`, fed by `MapScreen.tsx:232` and `:357-359`).
   - Now: the title is clipped first while the ₹ value and % stay.
   - Right: on a narrow band, drop `sub` (₹) and then `value` before the title, and truncate the title with an ellipsis. Every sector band shows at least "ENERGY…", and the numbers move to the band's hover.
2. **Above-50 breadth gauge back on the face.**
   - Now: v1 r5 had a dot gauge; it is now prose in the band hover (`MapScreen.tsx:279`).
   - Right: a one-line 0-100 dot strip in the band (`decision_strip.state.pct_above_50d` = 47.9), with its words in the hover.
3. **Phase move words** (`MapV2Blocks.tsx:142-145`).
   - Right: say the direction, e.g. "slowed: powering up → turning up". Use rust only with a word that means down.
4. **Scope words on block 1.**
   - Right: append "· all states (no per-mood data yet)" to the treemap caption (`MapScreen.tsx:336`).
5. **"Sub-industries climbing" drawer** (`MapScreen.tsx:128`, `:302`, `:483`).
   - Right: the drawer opens on sub-industries (`slopeOf` default `"themes"` when mounted from this drawer).
   - Climbs print "▲35", not "▼ 35": pass a signed delta or `fromWord`/`toWord` to F12.
   - No Electric Blue hero row on MAP.
6. **Missing-file states.**
   - `today_slice.json`: move `breadthBy` and `topKeys` (`MapScreen.tsx:272-273`) above the `if (err)` and `if (!slice)` returns. "Map data did not load (…)" then renders instead of a blank page.
   - `mood_calendar.json`: hide the ribbon caption when `cells.length ≤ 1` (`MapV2Blocks.tsx:45`).
7. **Shared masthead at 390** (`MastNav`, not MAP code).
   - Overlapping nav labels, overflow390 = 22, 11 px stage labels. This belongs to whoever owns the shared masthead, and it is the same on every v2 screen.

## Could not check

- Dark theme. I captured light only.
- Keyboard-only walk through the popover and drawers. Verify covers Esc and Enter on two paths only.
- Every value inside the non-default colour modes. They render with keys (captures), but their tile values were not traced.
- Whether the band ribbon marks the three sessions missing from `mood_calendar.json` (4, 5 and 6 Nov are absent; the sessions jump from 2026-11-03 to 2026-11-08). Block 2's mood strip shows them dashed as "mood not recorded"; the band ribbon cells looked continuous at 1600. `Unverified:`
- `tsc` and `vitest`. They were not in my brief's method and I did not run them.
- The owner's verdict on OD-1 and OD-2. Out of scope by instruction.

## Run notes

- `check_screen.cjs` and `verify_map.cjs` hard-code Windows Playwright paths. I ran them unchanged via a scratch preload shim that maps the paths to `/opt/node22/lib/node_modules/playwright` and redirects the verifier's output to `design/screens/overhaul/map/review_r90_verify.json`, so the builder's `v2_interaction_checks.json` was not overwritten.
- No compile errors from other executors were seen.
- Captures written:
  - `r90_*` (checker);
  - `review_drawer_{values,sectors,moves,sub}_1600.png`;
  - `review_popover_1600.png`;
  - `review_colour_{phase,rankchange,volumesurge,edge,flow,vsnifty500}_1600.png`;
  - `review_hover_banks_1600.png`;
  - `review_window1m_1600.png`;
  - `review_missing_{slice,moodcal,edge}_1600.png`;
  - `review_full_390.png`.

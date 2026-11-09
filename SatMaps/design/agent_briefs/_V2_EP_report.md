# V2 EP report (overhaul v2 grammar pass), 9 Nov 2026

Designer and executor: claude-opus-5-5 (cloud executor). Binding brief: `design/agent_briefs/_CLOUD_V2_EXECUTOR_COMMON_2026-11-09.md`. Screen brief (written before code): `design/ux_overhaul/briefs/V2_EP_2026-11.md`. Dev server: 5202 (started and stopped by me).

## Question
"Of the stocks that jumped on news lately, which are still holding the jump, and which can I still buy?"

## What the capture answers in three seconds (read from `v2_r6_1600.png` before its text)
- Most recent jumps failed. The red crosses are the biggest group (37); 25 solid dots still hold; 13 hollow dots pulled back.
- After a jump in this mood, 8–12% and 12–20% gaps drift up (green). 6–8% gaps and no-gap bursts fade (rust). The 8–12% panel is outlined as the tracked setup.
- FIVESTAR has the shortest bar, so it is closest to its stop. 27 names can still be bought.
- A confirmed next day did worse after 1 month (the longer rust bar).
- Small and mid caps are bumpy; large caps are sunny.

## What changed
- `#ep` renders a band, then five blocks:
  - **Band:** two-tier mood headline and a 40 px StateRibbon of 120 sessions.
  - **1 Which recent jumps still hold?** Grouped waffle, one dot per stock. A ring marks names that can still be bought. Under it: the verdict word with the mood, plus one plain sentence.
  - **2 What usually happens after a jump?** Small multiples: 4 jump sizes × 6 horizons. Shaded green above zero, rust below. Defaults to "in this state", with one click to "all states".
  - **3 Which can I still buy?** Ranked bars of distance to the stop, plus a since-jump bar.
  - **4 How is each jump doing?** Hold-bar list, with filters as selects.
  - **5 Did the next day confirm?** Dot strip plus two history bars.
  - **Drawers** (closed):
    - Full study: the v1 pooled box, the v1 table, and the whole v1 OutcomeHorizonLadder with its five selects.
    - Read all values.
    - Learn link: opens the v1 Learn modal unchanged.
- **Files:**
  - new `web/src/views/ep/EpV2.tsx`, `epV2Data.ts`, `epV2Data.test.ts` (6 tests), `ep-v2.css`
  - `EpScreen.tsx`: v2 layout; FullStudy and ReadAll drawers; EpPanel and Learn kept.
  - new `tools/ux_overhaul/verify_ep.cjs`
- **Shared files:** no edits. EP imports `../tonight/tonight-v2.css`, read only, as COMMAND and MAP do.
- **Correctness fixes (v1 brief §"defects"):**
  - "38 in 100" is now computed from `study.all.brk20/n20`. It reads "37 in 100 gave it all back within a month (study of 680 jumps)" in the waffle hover and in Full study.
  - The hard-coded "Day 2 is not an edge here." is replaced by a computed comparison.
  - "Apr 2026" is now read from `rules.newsFrom`.
- **Coherence C-17/C-18:** the EpPanel first check now reads the `ep.json rules` floors (gapMin AND moveMin, burstMin, each with its ADR alternative), the same floors build_ep.py uses. Display only; no rule changed.

## Kill list applied
| v1 element | fate |
|---|---|
| Hero paragraph with hard-coded "38 in 100" | Answer line plus action line; the share is computed and sits in the hover and the drawer |
| G4 waffle (11 px legend, caption stamp) | Grouped waffle, same dots and clicks |
| Legacy pooled box + NOT YET PROVEN badge | Full study drawer |
| Legacy table | Full study drawer |
| Two toggle chips | Block 3 side count + Show select options + Read all values |
| Ladder panel (black bar, stamp, 5 selects, chart + table) | Face: small multiples; whole v1 ladder in Full study |
| Three segmented chip toolbars | Four selects + a find box |
| HOLDING / PULLED BACK / GAVE IT BACK stamps on rows | One glyph per state everywhere; StateStamp kept in the stock panel |
| Repeated row sentences | Data label + row hover |
| "Worth watching" text tile | Ranked bars |
| Day-2 chip list + hard-coded verdict | Dot strip + two bars + computed sentence |

The verifier confirms none of these remain on the face: 0 black bars, stamps, chip rows or tables.

## Datapoint ledger
- In: 36 ids in inventory §8 (EP.hero ×4, evid ×2, table ×2, chip ×2, outcome, tb ×6, list ×3, actn, d2, dr ×9, learn ×5). The §0 count table says 37; no 37th id is listed in §8.
- Out: 36 placed on the face, in a hover, in a drawer or in the unchanged panel/Learn. 0 missing.
- New on the face: the verdict by mood, for small/mid and large caps.
- Mapping is in the brief §6.

## Visuals on the face (before → after)
- v1 had 3 visual kinds: dot waffle, ladder line chart, hold bars. The ladder table is not counted.
- v2 has 11: ribbon, grouped waffle, 4 small multiples (with zero-shading), stop-distance bars, since-jump bars, hold bars, next-day dot strip, next-day history bars.
- Every block carries an svg (verifier).

## Words on the face
- v2: 178 (budget 180), measured by `verify_ep.cjs faceWords`.
- Excluded: svg text, `[data-chart-label]`, hovers, closed drawers, list rows scrolled out of view. The selected option of each select is counted.
- Stock names are marked as chart labels: they are the category axis of the ranked bars and hold-bar lists (VISUAL_STANDARD amendment 19:50). TONIGHT counted its lane names because they were links in prose, not an axis.
- v1 face: not measured with the same counter (v1 is no longer mounted). Not claimed.

## Per-mood scope (what the payload actually carries)
- **Small multiples:** `study.ladder.cells` is split by router state.
  - Tonight's effective mood is bumpy, which maps to the CHOPPY cell.
  - The scope reads "in this state · bumpy (choppy days) · bought at the next open · Jun 2024–Nov 2026".
  - The hover says that CHOPPY also holds washout days.
  - "all states" draws each router state as its own line (sunny, bumpy, mood not read). Nothing is pooled.
- **Verdict:** `decision_strip lanes[EP_8_12_GAP].by_mood`.
  - Bumpy: UNTESTED, n 56, q 0.16. The face reads "Being tested in bumpy markets: Jump days of 8–12% beat random picks so far, not yet by enough to trust."
  - Large caps: "being tested in sunny markets".
  - UNTESTED and the number appear only in the hover. Read all values lists all three moods; stormy reads "Not enough proof yet in stormy markets" (n 7).
  - The parent named "Not enough proof yet" as an example. `moodVerdictWord` gives "Being tested" for n ≥ 20. That keeps EP consistent with TONIGHT's lane row.
- **Pooled lists** print "all states (no per-mood data yet)". These are blocks 3, 4 and 5's history bars; `recent[]` and `study.rows` carry no mood.

## Checker (check_screen ep, port 5202)
- **r20 → v2_r0 (before v1):** FAIL windowless 122, fit 1497 px, jargon 19, stamps 2, min font 9 px (248 below 12), overflow390 76, duplicates 4.
- **r21:** invalid. The app bundle failed: the LAB executor's `lab-v2.css` was missing at that moment. Not copied.
- **r22 → v2_r1:** windowless 4, fit 1104, stamps 2 (from closed-drawer content), overflow390 24.
- **r23 → v2_r2:** fit 1013; the rest as r22, except windowless and stamps were fixed.
- **r24 → v2_r3, r25 → v2_r4, r26 → v2_r5, r27 → v2_r6 (final):**
  - All PASS: windowless, rankBasis, explainers, glyphMeanings, minN and weakReasons 0; fits (page 1000); jargon 0; toggles 0; stamps 0; blue 0; errors 0/0; duplicates 0.
  - Remaining FAILs are the shared masthead only, the same as accepted TONIGHT v2: min font 11 px (6 masthead stage labels) and overflow390 22 (masthead `div.sm-root`).
- The `v2_rN_*` files are copies of `rN_*`. No existing file was overwritten.

## verify_ep.cjs
- 48 of 48 PASS. Output: `design/screens/overhaul/ep/v2_interaction_checks.json`.
- **Coherence and band:** coherence gates; two-tier headline equals `effective_state` / router; ribbon 120 at 1600 and 40 at 390, 40 px tall, today outlined; five question blocks in order.
- **Block 1 (waffle):** dots = `recent.length`; groups = `counts.recentStates`; rings = `counts.actionable`; answer line from the payload; verdict = moodVerdictWord(by_mood[effective]); no evidence word on the face.
- **Block 2 (multiples):** 4 panels, one line each; "in this state"; hollow exactly when n < 20; "all states" adds lines.
- **Block 3 (buy bars):** rows = actionable, ordered by riskAdr, rank basis printed.
- **Block 4 (list):** 75 rows, each with a hold bar; header "sorted by … all states (no per-mood data yet)"; the Holding filter gives 25; a waffle label filters the list.
- **Block 5 (next day):** strip = jumps aged 1–10 with ft; two bars.
- **Drawers:** two, closed. Full study keeps the computed "37 in 100", 5+ ladder selects and the table; no hard-coded 38.
- **Rules and fit:** no black bars, stamps, chips or tables; no blue; ≤ 180 words; a visual in every block; fits 1000.
- **Interaction:** a name opens the panel (five checks kept); Escape closes it; Learn opens; 390 has no body overflow; multiples are 2 × 2 at 390; no page errors.
- **Environment note:** the checker and verifier hard-code Windows Playwright paths. I ran both with a scratch `--require` shim that maps them to `/opt/node22/lib/node_modules/playwright` and the bundled Chromium. The shim is in my scratchpad; no repo file was changed for it.

## tsc / vitest
- **`npx tsc --noEmit`:** 0 errors in `views/ep`.
  - The final run exits 1, from other executors' in-progress files: `views/map/RotationMap.tsx:19`, `views/tonight/TonightV2.tsx:65-80`.
  - Earlier runs showed `views/holdings/holdingsV2.test.ts` and `views/today/edge/MotherChild.tsx:92`.
  - Not mine; not touched.
- **`npx vitest run src/views/ep src/theme`:** 3 files, 33 tests passed.
- **Full `npx vitest run`:** 56 files; 738 passed, 2 failed.
  - `src/views/lab/lab_provenance.test.ts`: known baseline.
  - `src/views/today/todayV2.test.ts > dayType thresholds`: the TODAY executor's in-progress file, not mine.

## ASK LOCAL
1. `ep.json recent[].mood`: the effective mood on each event day, so block 4 can default to "in this state".
2. `ep.json study.rows[].byMood`: the pooled legacy table split sunny / bumpy / stormy, so block 5's history bars can be in-state.
3. `ep.json study.ladder` cells by mood: FLUSH days split out of CHOPPY, so block 2's "bumpy" is exact instead of "choppy days incl. washout".

## Not done / unverified
- **Owner sign-off:** not done. This is the executor's self-gate only.
- **v1 face word count:** not measured with the same counter.
- **Rule question for the owner (not changed):** EP bumpy passes the brief's PROMISING rule (CI-low +0.39, n 56) but fails the census FDR gate (q 0.16). The face shows "Being tested", which follows the payload word.
- **Row hovers:** 390 was checked at the default view only. Drawer-open layouts at 390 were not captured.
- **Shared masthead:** the 11 px labels and the 390 overflow belong to the masthead, shared by all screens. Not fixed here.

## Round 7 (orchestrator fix list, 9 Nov)

Captures:
- `v2_r7_*` = checker r29.
- `v2_r8_*` = checker r30 (final). It adds two small fixes after r29: the Full study ladder now opens on the face's mood, and the since-jump labels in block 3 keep 12 px at 390.
- `v2_r7_drawer_full_study_1600.png` was taken before the mood fix and shows the ladder on Expanding. `v2_r7_drawer_full_study_b_1600.png` was taken after it and shows CHOPPY.
- Also captured: `v2_r7_drawer_read_all_1600.png`, `v2_r7_drawer_learn_1600.png`, `v2_r7_more_buy_1600.png` (the full list behind "+13 more") and `v2_r7_390_full.png` (390 at full length, 2410 px).

1. **Whole rows, no inner scroll.**
   - Blocks 3 and 4 show only the whole 23 px rows that fit above the drawer row. `useFitRows` in `EpV2.tsx` measures them at render and on resize. At 1600×1000 that is 14 rows in block 3 and 14 in block 4.
   - The inner scroll is gone (`overflow: visible`, no max-height).
   - "+13 more · open all 27" and "+61 more · open all 75" each open the full list in a dialog. Escape closes it.
   - At 390 each list shows 10 rows plus "+N more".
   - The verifier checks: no inner scroll, last row bottom ≤ 1000, shown rows + N = payload count, and the dialog holds every row.
2. **Delayed rows in block 3, traced.**
   - KITEX: `recent[].delayed` true, `age` 4, `drift` +1.70. HBLENGINE: `delayed` true, `age` 15, `drift` −3.82.
   - The return was never null. v1 (and my r1–r6) swapped in "day N" in place of the drift.
   - Now every row shows `drift` in the "since jump" column. A separate labelled "delayed" column shows "day N" only for `delayed` rows.
   - The verifier checks that the since-jump value equals `recent[].drift` on every row.
3. **Stop distance.**
   - The heavy black bars are gone. Each row now has a shared rust stop line at the left.
   - The first usual daily move is shaded as the near zone (`riskAdr` ≤ 1; this is a display band, not a rule). Each name's state glyph sits at its `riskAdr`, with `risk` % as the label.
   - Names inside the near zone are bold ink; the others are grey. Today that is FIVESTAR (0.45) and WELCORP (0.81).
   - Rank order (riskAdr ascending) and every value are kept; ADR is in the hover.
4. **Second verdict, traced.**
   - Both lines come from the same lane, `decision_strip.json lanes[id=EP_8_12_GAP].by_mood`.
   - Bumpy: word UNTESTED, n 56. Sunny: word UNTESTED, n 32.
   - n 32 ≥ 20, so the second line correctly reads "being tested". With n < 20 it would read "not enough proof yet" (moodVerdictWord). The verifier checks this rule against the payload.
   - Wording fix: by_mood.sunny is the lane's history on sunny days, not a large-cap-only cell. The old "Large caps: …" was misleading. It now reads "8–12% jumps, sunny markets (large caps today): being tested".
5. **Filters.**
   - The four dropdowns and the find box sit behind one "filter" control. It reads "filter · N on" with a "clear" link when any filter is active.
   - The default face shows no dropdowns.
   - `verify_ep.cjs` now opens the filter control before using the selects.
6. **Value audit.**
   - Second route: `/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/audit.cjs`. It reads the payloads directly and does not import `epV2Data.ts`.
   - Census from `recent[]` by loop: Holding 25, Pulled back 13, Broken 37 (75). This equals `counts.recentStates`. Actionable by loop: 27, equal to `counts.actionable`.

| # | on face | payload path | raw | unit · window |
|---|---|---|---|---|
| 1 | 25 (holding) | `ep.json recent[state=Holding]` count | 25 | stocks · events in the last 60 sessions (`rules.listSessions`) |
| 2 | 13 (pulled back) | `ep.json recent[state="Pulled back"]` count | 13 | stocks · same |
| 3 | 37 (gave it back) | `ep.json recent[state=Broken]` count | 37 | stocks · same |
| 4 | 75 | `ep.json recent.length` | 75 | stocks · same |
| 5 | 27 (ring, worth watching) | `ep.json counts.actionable` | 27 | stocks · today's close |
| 6 | +4.0% (8–12% panel) | `ep.json study.ladder.cells[cohort EP, router_state CHOPPY, gap_bucket "8-12%", shape gap].day2_open.horizons.D20.median_return_pct` | 4.01 (n 64) | % median return · bought at the next-session open, held 20 sessions · Jun 2024–Nov 2026 |
| 7 | −3.7% (no-gap panel) | same, `gap_bucket "<6%", shape no_gap` D20 | −3.72 (n 195) | % median · same |
| 8 | FIVESTAR 2% | `ep.json recent[s=FIVESTAR].risk` | 1.79 | % drop from today's close to the jump-day low |
| 9 | FIVESTAR −0.5% | `recent[s=FIVESTAR].drift` | −0.51 | % since the jump-day close · to today's close |
| 10 | 5 of 16 | `recent[age 1–10]` count, with `ft === true` | 16, 5 | jumps · last 10 sessions |
| 11 | −4.0% vs −2.0% | `ep.json study.rows[dim "Second day…"][b "Followed through" / "No follow-through"].med20` | −4.05 (n20 153) / −2.02 (n20 527) | % median · 20 sessions from the day-2 close · study 2024-06-06 to 2026-11-08, all moods |
| 12 | 10 sessions since the washout | `market_state.json days_since_flush.value` | 10 | sessions · to 8 Nov |
| 13 | "Being tested in bumpy markets" | `decision_strip.json lanes[EP_8_12_GAP].by_mood.bumpy.{word,n}` | UNTESTED, 56 | lift vs random at 20 sessions · as of 3 Nov |

   - Rounding note: −4.05 prints as "−4.0%" because JavaScript `toFixed(1)` rounds the binary value of 4.05 down. The same happens in the hover.
7. **Captures:** see the top of this section.

Checker:
- r29 and r30: every check PASS (windowless … duplicates 0, page 1000, jargon 0, stamps 0, blue 0, errors 0/0).
- The only FAILs are the shared masthead: 11 px labels and overflow390 22.
- The ribbon today-cell and the masthead were not touched.
- Two 390 overflows from r28 (the block 3 header and the ribbon caption) are fixed. The caption is shorter at 390 only.

Verify and tests:
- `verify_ep.cjs`: 55 of 55 PASS. Face words: 178.
- `npx tsc --noEmit`: 0 errors in the whole tree on the last run.
- `npx vitest run src/views/ep src/theme`: 33 of 33 passed.
- Full `npx vitest run`: 768 passed, 1 failed. The failure is the known `lab_provenance` baseline.
- Port 5202 is stopped.

Unfinished:
- No owner sign-off.
- The v2_r7 drawer captures at 390 were not taken; the face at 390 was captured at full length.

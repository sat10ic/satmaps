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

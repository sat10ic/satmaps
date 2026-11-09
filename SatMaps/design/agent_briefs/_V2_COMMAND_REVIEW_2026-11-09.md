REDESIGN — one block only: "Four specialist coaches". Everything else on the face stands once the eight FIXes below are made.

# V2 COMMAND review (independent Opus reviewer, 9 Nov 2026)

Reviewer: claude-opus-5-5 (Claude Code, cloud). Brief: `_CLOUD_V2_REVIEWER_COMMON_2026-11-09.md`. Port 5214, checker round 90.
Payloads: `web/public/data/*.json` session **2026-11-08**. This is not the 6 Nov data that v2_r4 was accepted on.
Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.
Captures:
- `design/screens/overhaul/command/r90_{1600,1600_full,1600_half,390}.png` and `r90_check.json`
- `review_coaches_1600.png`, `review_values_1600.png`, `review_allnames_1600.png`, `review_market_1600.png`, `review_dipped_1600.png`, `review_full_390.png`

## Three-second sentences (written from the picture, before reading the brief's gate)

**1600 (`r90_1600.png`):** "A ranked list of big buyers with GULPOLY on top fills the left. Every delivery and order-size strip is an empty grey band, so only the 'vs their cost' dots show, and most of those are rust (below cost). On the right, a small dot strip labels four names, and none of them is visibly marked as on the ready list."

Gate (brief §1):
- (a) Which names lead: **yes**.
- (b) Whether delivery, order size and cost sit outside normal: **no**. Two of the three strips carry no dot on all 14 rows.
- (c) Whether a name is on the ready list: **no from the picture**. SAREGAMA is on the ready list, but its ring is invisible. Only the text "1 of 30 on the ready list" says so.

Partial answer.

**390 (`r90_390.png`, `review_full_390.png`):** "The masthead labels are smeared over each other. Below it the bumpy mood and its ribbon read cleanly. The list reads as names with score bars. The footprint strips are blank except for the cost dots. Block 2's labels are tiny, and block 3's bars carry no names."

Gate:
- (a) yes
- (b) no
- (c) no

The owner's day-one ask ("who is unusual tonight and who is behind it") holds its place: block 1 is the widest block, first, and left. Tonight it answers "who is unusual" but not "who is behind it", and the face does not say why.

## Criteria

| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Three-second gate | **FAIL** (FIX severity) | See the sentences above. The encoding works when the data exists (v2_r4 on 6 Nov shows delivery and order-size dots). Tonight 28 of 42 footprint strips are empty: Playwright counted `.c2-fp` dots as deliv 0/14, tickets 0/14, cost 14/14. The ready ring is invisible: `command-v2.css:51` `.c2-big.is-ready { stroke: var(--text) }` draws an ink stroke on an ink fill, so it looks the same as a plain dot. Block 2 labels collide: the IRCTC label crosses the AVTNPL leader line in `r90_1600.png`. |
| 2 | Real redesign, not a tweak | PASS | v1 `r15_1600.png` has a boxed band, a 6-term paragraph, a pill, 10-square rows with repeated "WATCH · older rules" text, a black "Strong stocks that dipped" bar and a 6-column table. All of that is gone from the v2 face. The new form is ranked bars, band strips, a swarm, stacked bars and spark+ruler rows. Verify reports "No black section bars, no pills/chips, no tables on the face": PASS. |
| 3 | Visuals on face did not decrease | PASS (caveat) | v1 r15: 10 square bars + 1 tick strip + 3 sparks + 3 rulers = 17. v2 r90: 1 ribbon + 14 score bars + 42 strips + 14 move bars + 14 card tracks + 1 swarm + 4 stacks + 3 sparks + 3 rulers. Caveat: 28 of the 42 strips are drawn empty tonight. The dashed "no dot" line is not explained in the legend (`CommandV2.tsx:193` legend has only "normal for this stock · today"). |
| 4 | Text budget ≤180 words, explainers, no repeated row text | **FAIL** (FIX) | The verifier counts **184 face words** (verify_command FAIL; v2_r4 had 179). The explainer is one line with 3 terms: PASS. Repeated row text: "below their cost" is printed under GULPOLY, IRCTC, EMSLIMITED and MIDHANI (4×), on top of the rust dot that already says it. Source: `CommandV2.tsx:180,184` with `commandV2.ts:53-56`. |
| 5 | Plain words; evidence words only in LAB and hover | PASS on face; drawer slip | Face: "Not enough proof yet in bumpy markets" and "Not working in bumpy markets". Checker reports jargon 0 and stamps 0. Drawer slip: the "Strong stocks that dipped" drawer (v1 `SnipeTable`) still prints the pill "Tested across all moods", which contradicts the face's "in this state · last 40 trades" (`review_dipped_1600.png`). |
| 6 | Two-tier state | PASS on face; **FAIL** in drawers (FIX) | Face, checked against `decision_strip.json`: effective_state CHOPPY → "bumpy for small and mid caps (choppy)"; router EXPANDING → "large caps sunny (expanding)". Ribbon has 120 cells, today outlined. Drawers that drop the tier: (1) "Market today" prints "Mood: sunny (expanding)" with no tier (`TopBand.tsx`, `review_market_1600.png`). (2) The coach lanes print "Being tested in **expanding** markets" because they read the large-cap router (`TeacherLanes.tsx:9` `at(ms.doc,"router","state","value")`). Tonight the effective mood is bumpy. |
| 7 | Scope words on every list | **FAIL** (FIX) | Block 1 header prints "ranked by big-buyer score today · all states (no per-mood data yet)". That is correct: all 76 presence rows have `state_used` = "pooled", and no row has a per-mood tag or a deal-buyer field. Nothing per-mood is implied for the list. The hero's per-mood word rests on `decision_strip.lanes[PRESENCE].by_mood.bumpy` (UNTESTED, n 0), which is a real field. Block 4 prints "in this state · last 40 trades (5 sessions)" (`snipe_ledger_summary byMood.bumpy.last40`). Missing scope: block 2 ("sorted by report card · ready list tonight") and block 3 ("sorted by signs on today") are both built from the same pooled presence list but print no scope (`CommandV2.tsx:235,263`). |
| 8 | Polymorphic direction visible | **FAIL** (REDESIGN, coaches block) | Graded 0-100 is present on the face (score bar and report card): PASS. L0-L7 backdrop: only in the row hover (`backdrop_sentence`). The fields `L5`/`L6`/`L7` exist on every row, but no backdrop is drawn on the face. Coach lanes are **not visible and not graded**. They sit in a closed drawer that holds a second closed `<details>` with the same label (`CommandV2.tsx:325` wraps `TeacherLanes.tsx:10`; "Four specialist coaches" shows twice in `review_coaches_1600.png`). Each lane is an alphabetical wall of boxed names (Manas 373, Chhirag 240, Umang 195, Sakata & Dalton 57). Each lane's verdict is hard-coded `verdictWord("UNDER_TEST", …)`. `teachers.json` already carries `fired[].grade.score` on **951 of 951** fires (Manas median 0.54, max 0.92; Chhirag 0.56/0.89; Umang 0.50/0.83; Sakata & Dalton 0.50/1.0), and the UI throws it away. 19 of the 30 big-buyer names also fire a coach lane (Manas 7, Umang 7, Chhirag 4, S&D 1). That link is not drawn anywhere. |
| 9 | Nothing removed | **FAIL** (one item, FIX) | 15 checked, 14 in place: CM.hon (face), CM.band.brake (face "half size tonight"), CM.band.ticks and CM.band.breadth ("Market today", ticks + "48 of every 100"), CM.lp.* (SnipeTable, 51 rows), CM.lp.spark/ruler (face block 4), CM.pw.hover (row title: ten signs with raw values), CM.pw.context (Values: hindcast "0 of 29 moved big, 1 fell", weights, status, rules), CM.pw.filter/wheel (drawer, verify PASS), CM.pw.pick (LAB › Retired, verify PASS), v1 bars with V/A/G/C/F/P parts ("All big-buyer names"), CM.os.* and CM.gc.* (verify PASS), TeacherLanes (mounted, see #8). **CM.engine is missing.** `TopBand.tsx:11` imports `EngineStateLineLive` but never renders it, so the engine line is not in "Market today". The builder's ledger (brief §5) says it is. `Likely:` this was already absent in v1 r15. Either way the ledger claim is false. |
| 10 | Values correct | PASS | 14 traced; all match the payload in value, unit and window. Effective CHOPPY→bumpy; router EXPANDING→sunny; phase BOUNCE→"bounce"; `days_since_flush` 10; `sizeMultiplier` 0.5→"half size"; 30 = PRESENT 26 + IGNITED 4; 4 scored = IRCTC 47.9, AVTNPL 45.7, FIEMIND 30.2, SAREGAMA 55.2; 1 on `readyAll` = SAREGAMA; PRESENCE bumpy UNTESTED n 0 → "Not enough proof yet"; GULPOLY score 0.453→45, `exceptionCount` 3→"3/10"; FINCABLES `retPct` 19.98 → full move bar (max 20); "+16 more" = 30−14; dipped rows PPLPHARMA/URBANCO/SGMART = `candidates[0..2]` and drawer "(51)" = 51; dip verdict n 40, 5 sessions, CI −0.525…−0.092 → CONTRADICTED → "Not working in bumpy markets". |
| 11 | Honesty | **FAIL** (FIX, high priority) | Freshness passes: "Data as of 8 Nov close" = `presence._meta.as_of` 2026-11-08. The failure is missing data shown as a blank. `deliv_z_20d` and `ticket_z_20d` are **null on 76 of 76** presence rows, and `dvwap_not_covered` = `absorption_inputs` on 30 of 30. None of the 30 names has a delivery (`dvz`) or order-size (`tz`) flag. Tonight's signs are compression 20, dcr 17, rs21 8, coil 7, pocketPivot 7, volumeZ 5, retAdr 5, ls 1. Even so, the hero says "30 names had big buyers today", and the face explainer defines big buyers as "delivery and order size far above the stock's own 20-session normal". The strips show a dashed line with no words; "delivery: not read" exists only in the native title. The deal-buyer line is a hard-coded literal (`CommandV2.tsx:363`), not computed from `microTells`. It is true tonight (0 T4) but would be wrong on a deal night. `Assumption:` 8 Nov 2026 is a Sunday (Diwali Muhurat session), so no delivery file was published. The row hovers say "Unusual activity on Sunday". |
| 12 | 390 | **FAIL** (shared chrome + 2 COMMAND items) | The checker's `overflow390` hits are 22, all in the shared masthead `div.sm-root`, and the tab labels visibly overprint each other (`r90_390.png`). This is not COMMAND code, but it is on the screen. The COMMAND body itself has no overflow (verify PASS; `scrollWidth` 390). COMMAND items: (1) block 2's svg scales its 12 px labels by about 358/500, so they render at about 8.6 px (`review_full_390.png`). (2) Block 3 hides all segment names at 390 (`command-v2.css:93`), so the bars carry no names. |
| 13 | Mechanics | PASS except listed | Checker r90: windowless, rankBasis, explainers, glyphMeanings, minN, weakReasons, fitsOneViewport (1000), jargon 0, toggles 0, stamps 0, blueOutsideAct 0, console/page errors 0, duplicates 0 all PASS. FAIL: min font 11 px and overflow390 22, both from the masthead only. `verify_command.cjs`: **44 of 45** (face words 184). **Verifier blind spot:** `verify_command.cjs:63` counts `.c2-nodot` as a dot, so "three strips each with band + dot" passed while 28 strips had no dot. Blue is used only on ACT (none tonight). |
| 14 | Not AI slop | PASS on face | Newsprint and Electric Blue are intact; rules, not cards. The coach drawer is the exception: an unstyled grid of 865 boxed names (`review_coaches_1600.png`). |

## FIX list (face; small, named)

1. **Missing-footprint state** (#1, #11).
   - Where: `commandV2.ts fpRows` and `CommandV2.tsx Hero`/`Ranked`/`FpStrip`.
   - Trigger: every shown row has a null `deliv_z_20d` and `ticket_z_20d`.
   - (a) Hero becomes "30 names had unusual buying today; delivery and order size were not published for this session". Do not say "big buyers" when 0 rows carry `dvz`/`tz`.
   - (b) Collapse the two blank columns into one grey "not published tonight" label across the column. Do not draw 28 empty bands.
   - (c) Add "dashed = not read" to the legend at `CommandV2.tsx:193` for the partial case.
2. **Ready ring visible** (#1). Change `command-v2.css:51` to a page-coloured gap ring like `.c2-cdot.is-ready` (`command-v2.css:39`), or draw a second open circle at r 7.
3. **Block 2 label collision** (#1). Stagger labels by x-order with a minimum horizontal gap (`CommandV2.tsx:240-242`). Tonight IRCTC and AVTNPL overlap.
4. **Words 184 → ≤180, and the repeated "below their cost" ×4** (#4). Drop the weak-reason text when the rust dot already carries it. Keep the text only for "delivery normal" / "order size normal" (`commandV2.ts:53-56`).
5. **Scope words on blocks 2 and 3** (#7). Append "· all states (no per-mood data yet)" to `CommandV2.tsx:235` and `:263`. This reuses the `anyAll` test from `:170`.
6. **Two-tier in drawers** (#6).
   - "Market today": prefix "Large caps:" on the TopBand mood line, or pass the effective state.
   - "Strong stocks that dipped": suppress the v1 "Tested across all moods" pill inside the v2 drawer.
7. **CM.engine** (#9). Render `<EngineStateLineLive …/>` in the "Market today" drawer. It is already imported at `TopBand.tsx:11`.
8. **Deal line computed** (#11). At `CommandV2.tsx:363`, derive the line from `P.rows[].microTells` containing T4 (count and names) instead of a literal.
9. **Verifier** (#13). At `verify_command.cjs:63`, count `.c2-dot` only and report `.c2-nodot` separately. Add a check: "if any strip column is empty on every row, a not-published label is visible".
10. 390 (#12, optional): give block 2 its own 390 viewBox (about 360 wide), so labels render at ≥12 px. In block 3, show a name on the widest segment.

## REDESIGN — "Four specialist coaches" block (#3 no grid of words, #6, #8, #14)

**What fails:**
- The block is hidden two clicks deep, in a drawer inside a drawer.
- It is ungraded: 951 grades are discarded.
- Its verdict is hard-coded and reads the wrong tier (large-cap "expanding" instead of the effective "bumpy").
- It is an alphabetical chip wall of 865 names.
- It has no link to the big-buyer list.

**Encoding:** four lanes as small multiples, one per coach.
- Each lane is a 0-100 dot strip of tonight's fires at `grade.score × 100`.
- Grey dots: all fires.
- Ink dots with labels: names that are also on tonight's big-buyer list.
- Top 3 by grade are labelled.
- Each lane carries a verdict word in the effective mood (from a lane ledger when one exists; "Being tested in bumpy markets" until then) and a count.
- Place it on the face as a compact block, about 4 × 22 px, under block 1. To make room, show 11 rows in block 1 instead of 14; the rest go to "All big-buyer names".
- The full name lists, sorted by grade not alphabet, stay in the drawer.

```
5 Which coaches also flag them?                  graded 0-100 · all states (no per-mood data yet)
Manas            · Being tested in bumpy markets  ·:::·::|::::::●:::●::·●·  373  SGMART 92
Chhirag          · Being tested in bumpy markets  ··:·::::|:::●:::::::·      240  UNIONBANK 89
Umang            · Being tested in bumpy markets  ·::::|::●::●:·●            195  AVTNPL 83
Sakata & Dalton  · Being tested in bumpy markets  ·:·|::·:  ●               57  ETERNAL 100
                 0 ─────────────────── 50 ─────────────────── 100   ● = also a big buyer tonight
```

Data note for the local machine (record in `SatMaps/TASKS.md`; I may not write it):
- `teachers.json suppressed_by_state` gates setups on the large-cap router ("intended CHOPPY; router is EXPANDING") while the effective state is CHOPPY. The data layer has the same two-tier gap as the UI.
- `presence.py` scored the Sunday 8 Nov session with no delivery or order-size inputs on every row. Check how the nightly handles special sessions, and whether a special session should count toward the 20-session normal.

## Could not check
- Hover cards that render on hover (HoverTerm). I read their `title`/`detail` text from the DOM rather than screenshotting the pop-ups.
- The "Other setups forming (26)" count against `archetypes.json`: verify confirmed the drawer mounts, but I did not trace the 26.
- Industry assignments in block 3 come through `useWheel`/`today_slice`; I spot-read only the segment names.
- Whether 8 Nov was a real Muhurat session: `Assumption:` based on the weekday and the hover text. I could not reach NSE from the cloud and was not allowed to.
- The face at 6 Nov data was not re-rendered by me (no archived payloads here); I relied on the builder's `v2_r4_1600.png` only to judge that the encoding works when the fields are present.

## Method notes
- The repo checker and verifier hard-code Windows Playwright paths. I ran them unmodified through a scratchpad preload shim that redirects the require and the exe path. The verifier's output JSON went to scratchpad, so the builder's `v2_interaction_checks.json` was not overwritten.
- No app code, ledgers or data were touched.
- Dev server: 5214 only, stopped at the end.

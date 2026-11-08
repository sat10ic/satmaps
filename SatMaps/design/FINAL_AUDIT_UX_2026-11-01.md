# SatMaps final audit, part 2 of 2: tool usability and UX

Date: 2026-11-01 · Auditor: claude-opus-5-5 (read-only, no subagents) · Attribution-ID: attr-satmaps-final-audit-ux-20261101-001

Markers: plain = Certain · `Likely:` · `Assumption: … — tell me if wrong.` · `Unverified:`.

**Answer:** 2 of 12 screens pass (MARKET, HOLDINGS). 10 fail. 4 blockers:
- the false "Proven" claim, on TODAY and LAB;
- new chips that wrap or glue text, on COMMAND and FLOW.

No w7 panel is missing: every screen is a superset of w7. Most of the plan's F1 fine-tunes and F2 call words did not land, even though `decisions.json` (run_status OK, session 30-Oct) and `structure.json` are both served now.

**Evidence base:**
- `design/data/rb_vision/w14/*_light.png` and `w7/*_light.png`. These are 1600×1000 viewport captures, so anything below the fold was not seen.
- `metrics_light.json` for both waves. The `text` field is cut at 2,500 characters on 8 screens.
- Code reads to confirm what the captures could not show (file:line cited).
- The app was not running (port 4173 did not respond), so there was no live check.

**Severity rule:**
- BLOCKER: breaks a binding owner rule on the face (a false "Proven"; a new chip that wraps, overlaps or crowds an owner layout; a lost panel).
- MAJOR: contradictory numbers or words, an honesty mislabel, a missing decision output (K1 call word, DPC 7) whose input is served, or a label that does not match its data.
- MINOR: polish, or a plan fine-tune that was not done but causes no contradiction.
- A screen FAILs on any BLOCKER or MAJOR.

---

## 1. Per-screen verdicts

| Screen | (a) superset of w7 | (b) layout vs w7 | (c) honesty line | (d) plain words | (e) engine outputs where planned | (g) |
|---|---|---|---|---|---|---|
| TONIGHT | yes (ids identical, 8 = 8) | no scroll. Honesty line now on one line (fixed) | "Producing: yes · 109 names" ok. But the ② kicker reads "First night: no score yet." while `presence.json hindcast.status` = `NO_ARCHIVE` ("no candidate archive for 2026-10-29"): a failed archive is shown as a benign first night (`lib/tonight.ts:73-74`) | ok | "Open lanes tonight" line missing. Finished-evenings strip only on Done (`TonightView.tsx:192`), not on every step. DPC 7 kicker on ②: `Unverified:` (step 2 not captured) | **FAIL** |
| MARKET | yes | no regression | ok; "typical: 51" gone | regime box still prints "day 4 after flush · 3d idx ▼ −1.21% vs cut −2.46%" (jargon on the face) | Midcap 150 line not drawn (no "Midcap" in `views/market`). Feed hovers `Unverified:` | **PASS** (minors only) |
| TODAY | yes | **regression:** the KPI "23 in 100 above 50-day" wraps to 2 lines in display type (w7 "23.5%" was one line). Rail: the "−1.2" label crosses the dashed zero line, and the "Brake: Not enough sessions to…" text is cut by the footer and crossed by a sparkline | ok | "flush" on the face 3× in the rail | **REGIME CLOCK badge "PROVEN 2021–26"** (`RegimeClock.tsx:136` → `EvidenceBadge.tsx:10,21`): false, and worse than w7 because the "weak lately" qualifier dropped when the brake turned off. Presence ring "●2 unusual" on theme rows not seen | **FAIL** |
| MAP | yes; "Flow" colour mode added | **regression:** the same KPI wrap ("23 in 100 above / 50-day"). Controls still 2 rows. Tile labels still truncated ("IT - S…", "Ce…") | ok; "legacy: BEAR" gone | NEW/LOST still "powering up / falling back / cooling off" + SUB/IND tags (X6 not done) | lit tiles, tile flow hover: `Unverified:` | **FAIL** |
| RADAR | yes; RRG exists in code (`RadarRRG.tsx`, `cluster_radar.json rrg[]` = 8), below the fold | no regression. The exit-dot legend lost its 1–4 numbers, but the "1 2 3 4" header row stays, so column → meaning is now by order only | **"Producing: yes"** while the screen stamps NOT YET PROVEN (X7 not done) | "NOT YET PROVEN" printed 2× + "watch — not yet proven" | tell rows: no K1. Red "ROLLING OVER" box at 2/4 (red is exit-only, ≥ 3/4). PSU banks reads STARTING TO MOVE here but MOVING TOGETHER on COMMAND | **FAIL** |
| COMMAND | yes | **regression:** the leader-pullback ACTION cell gained up to 3 chips. On HCLTECH they wrap to 2 lines ("Watch for reclaim bar · Little room before sellers / Day-3 target sits above supply") | Presence chip "WATCH — NOT YET PROVEN" vs honesty "Producing: yes". "First night: no score yet." is the same NO_ARCHIVE misreport as TONIGHT | risk words "far" / "thin" bare. "23 in 100 above 50-day rising (weak)" is garbled | DPC 7 kicker hidden: `CommandScreen.tsx:118` initialises `weights` to "weights: default", which overrides the `PresencePanel.tsx:32` default. K2 ■/◇ glyphs absent. Header "size ×0.5" contradicts "sizes normal" in the top band and on TONIGHT | **FAIL** |
| FLOW | yes | **regression:** the new shape word is glued onto the name with no gap and wraps 9 of 16 table rows to 2 lines ("ONEPOINTno named / shape", "PCJEWELLERfair / value gap", "GRWRHITECH3 weeks / tight") | "5 setups (setups.json)" vs header "299 plotted · 16 lit" vs answer "5 strong stocks…" | "no named shape" printed as a face word on 9 rows (`finetune.ts:361`) | rings absent although `structure.json` is served. Labels: "PRIME COIL ZONE" overlaps BLUSPRING and PCJEWELLER; MOBIKWIK, WESTLIFE, MEESHO and UNITEDPOLY float off their dots; SKYGOLD is drawn at RS ≈ 48 while COMMAND says "beats 96 in 100". The "strong stocks" table lists BANSALWIRE RS 0, TARC 24, LINDEINDIA 32 | **FAIL** |
| EP | yes | no regression. Confirm line added in the hero, but the far-right copy stayed: "0 of 5 did" now prints 2× | ok | ok | no K1 words on rows (DR has 43 EARNINGS_REACTION rows) | **FAIL** |
| IPO | yes | no regression; "can't buy (thin)" and the ink ring are fixed | ok | ok | **numbers:** sentence "63 of 120 trade above their IPO price" vs kicker "67 of 126…"; "4 near a buy point" (sentence, kicker, box) vs table "6 near buy point". No K1 on rows (DR has 33 IPO_WINDOW rows) | **FAIL** |
| SETUPS | yes, `Likely:` (reorder only; scrollH 4017 → 4385); cards now below the fold | no regression in view. Scorecard row names are truncated ("Shakeout below the 20-day, t…") | ok | card face still "NO · COIL · BREAK · BID". Reward label reads "+4.6R R" | scorecard has no lane-ledger or study-verdict columns (done-test "study column filled for WASHOUT and payoff" fails; both result files exist). "ACT NOW" is gone | **FAIL** |
| HOLDINGS | yes; H-HON added | no regression | "What: what I hold · Producing: stale since 23 Oct · 0 positions" (correct) | developer text gone | exit words / ruler: no position, so untestable | **PASS** |
| LAB | yes. New ladder + studies on top. Ledger, brake, feeds/detectors, pullback map, registry and doors still in code (`LabScreen.tsx:176-318`), below the fold | no regression in view | "Producing: yes" next to "Nothing is proven yet" | "Assumption: the STRIKE snipe ledger…" and "Unverified: … design/data/pa_dials/unlock_log.jsonl…" on the face | **registry row "Flush and strike timing: Proven"** (`LabScreen.tsx:298`) and **door "Breadth details" badge "Proven 2021–26"** (`LabScreen.tsx:57` → EvidenceBadge), on the same screen whose answer line says 0 of 9 lanes passed. `Unverified:` the brake axis fix | **FAIL** |
| Stock card | not captured in w7 or w14 | — | — | — | — | **not audited** (`Unverified:`) |

### (f) The top 3 remaining UX problems per screen

| Screen | 1 | 2 | 3 |
|---|---|---|---|
| TONIGHT | ② kicker "First night: no score yet" hides a missing archive → print the E1 line | spine "34 unusual" vs COMMAND 29 (TONIGHT adds IGNITED 5, `TonightView.tsx:212`) → one count function | "23" printed twice (gauge + "23 in 100 rising") → the line reads "rising: weak (strong is 60+)" |
| MARKET | printed chart captions ("TICK GAUGE · NSE…", "one tick = …", "BARCODE LOLLIPOP…") → `?` per chart | "−7.8%" in the sentence and "−8%" at the line end → direction words in the sentence | regime box "3d idx ▼ −1.21% vs cut −2.46%" → hover; the face keeps "Recovering, day 4" |
| TODAY | "PROVEN 2021–26" badge → maturity word "Studied, not live" | KPI value wraps → KPI prints "23 in 100", the label keeps "ABOVE 50-DAY AVG" | rail bottom text clipped and crossed by a sparkline → give the rail its own scroll, or move the brake line above the dumbbells |
| MAP | KPI wrap (same fix) | NEW/LOST words + SUB/IND tags → RADAR's 5 state words; tag in hover | truncated tile labels "Ce…", "IT - S…" → label only tiles ≥ 60×24 px |
| RADAR | honesty "Producing: yes" → "not yet proven" | red ROLLING OVER at 2/4 → ink word; red only ≥ 3/4 | PSU banks state differs from COMMAND → both read `cluster_radar.json` state |
| COMMAND | HCLTECH ACTION chips wrap → 1 chip on the face, the rest in hover | DPC 7 kicker hidden by `CommandScreen.tsx:118` | "size ×0.5" vs "sizes normal" → one sizing source |
| FLOW | name + shape word glued and wrapped → shape word in its own column, blank when none | answer "5" vs header "16 lit" → one lit rule, one count | labels detached or overlapping → ≤ 12 leader-line labels on lit dots only |
| EP | rows lack K1 call words | "Did the next day confirm? 0 of 5 did." printed 2× → delete the far-right copy | kicker "8 still hold the jump, 46 gave it all back" repeats the sentence and the waffle legend → delete it |
| IPO | "63 of 120" vs "67 of 126" | "4 near" vs table "6 near buy point" | rows lack K1 call words |
| SETUPS | scorecard has no study / ledger columns | "+4.6R R" label bug | card codes "NO · COIL · BREAK · BID" → plain words in hover |
| HOLDINGS | "trade log not read" sits ~580 px below step ④ → second line of ④ | adding holdings needs a CLI command behind "(how)" | nothing else visible |
| LAB | registry "Proven" + door badge "Proven 2021–26" | "Assumption:" / "Unverified:" / file paths on the face → hover | "Producing: yes" → "not yet proven: 0 of 9 lanes" |

---

## 2. TONIGHT walkthrough: can a first-time user finish the 4 steps from the screen alone?

**Likely: yes, mechanically.** The NEXT button walks weather → unusual → my list → holdings → done with no scroll. Every step has an answer sentence and a calm line for its empty state:
- step 3: "Nothing pinned. Press p on any row.";
- step 4: "You hold nothing on file.";
- Done: "0 names to watch, 0 orders" plus the finished-evenings strip.

`Unverified:` steps 2, 3 and Done were not captured in w14. Read from `TonightView.tsx` and `tonight.test.tsx`.

Blockers and friction, in walk order:
1. **① Weather.** "Sizes normal", but COMMAND's leader-pullback header says "size ×0.5 · risk 2%". A new user cannot tell which size to use. **MAJOR.**
2. **② Unusual.** The kicker "First night: no score yet." is false: the archive for 29 Oct is missing (`hindcast.status = NO_ARCHIVE`). The spine says 34 unusual; COMMAND shows 6 + 23 more = 29. **MAJOR.**
3. **③ My list.** If nothing was pinned in ②, the user must go back; the screen says so. Friction only.
4. **④ Holdings.** For the owner (who holds positions), the step cannot be done from the screen. The data is stale since 23 Oct, and the only way in is "import a Zerodha CSV or log in to Dhan ▸ (how)", which is a CLI path. The routine finishes, but its "manage" step is empty. **MAJOR** for the owner, not a blocker for a first-time user with no holdings.
5. **Done.** The finished-evenings reward appears only here, not on every step as the plan says. MINOR.

---

## 3. Defects, ranked (each fix is one Haiku-sized edit)

### BLOCKER

| # | Screen | Defect | One-line fix |
|---|---|---|---|
| B1 | TODAY | REGIME CLOCK badge "PROVEN 2021–26": `regime_flush_strike` is the only PROVEN registry entry and never passed the machine gate (engine audit B3) | In `design/data/feature_registry.json` set `regime_flush_strike.status` to `"UNPROVEN"` with caveat "no n/CI; never passed can_act" |
| B2 | LAB | registry row "Flush and strike timing: Proven" + door "Breadth details" badge "Proven 2021–26" (same source) | Covered by the B1 data edit. Also in `web/src/views/lab/LabScreen.tsx:298` change the PROVEN branch of `matLabel` to "Studied, not live" |
| B3 | COMMAND | leader-pullback ACTION cell shows up to 3 chips that wrap to 2 lines (HCLTECH) | In `web/src/components/visual/SnipeChips.tsx` render only the first chip on the face and put the others in that chip's `title` |
| B4 | FLOW | "Closest to a coil" table: shape word glued to the name, wrapping 9 of 16 rows; "no named shape" printed as a word | In `web/src/lib/finetune.ts:361` return `face: ""` when no shape fired, and in the FLOW table render the shape word in its own `white-space:nowrap` muted span after a gap (or in the row title) |

### MAJOR

| # | Screen | Defect | One-line fix |
|---|---|---|---|
| M1 | TONIGHT, COMMAND | hindcast NO_ARCHIVE shown as "First night: no score yet." | In `web/src/lib/tonight.ts:74` return `` `Yesterday's list was not saved (${h.note ?? "no archive"}); no score tonight.` `` when `h.status === "NO_ARCHIVE"`, styled amber |
| M2 | TONIGHT vs COMMAND | 34 vs 29 unusual (TONIGHT adds IGNITED) | In `TonightView.tsx:212` print `` `${PRESENT} unusual · ${IGNITED} already jumped · ${nAct} ready` `` so the first number matches COMMAND |
| M3 | COMMAND | DPC 7 kicker hidden | In `web/src/views/command/CommandScreen.tsx:118` initialise `weights` to "flags are rough counts, not votes · weights: default (k/20 sessions)" |
| M4 | COMMAND vs TONIGHT | "size ×0.5" (leader-pullback header) vs "sizes normal" | In `CommandScreen.tsx:70` read the multiplier from the same `brake` object as TopBand, or label it "recovery-phase size ×0.5" with a hover giving its source |
| M5 | TODAY, MAP | KPI value "23 in 100 above 50-day" wraps to 2 lines | In `TodayScreen.tsx:126` and `MapScreen.tsx:243` print `Math.round(b) + " in 100"` in the KPI value; the box label already says "ABOVE 50-DAY AVG" |
| M6 | TODAY | rail bottom: brake text clipped by the footer and crossed by a sparkline | In `TodayScreen.tsx` (`td-rail-clock`) set the rail to `overflow-y:auto; max-height:calc(100vh - <mast+strip>)` and give the brake line `position:relative; z-index:1; background:var(--paper)` |
| M7 | RADAR, COMMAND | "Producing: yes" while the panels say NOT YET PROVEN / WATCH (X7) | In the honesty builder for radar and command, set Producing from the screen's maturity word (`formatMaturityWord(meta.status).face`) |
| M8 | RADAR vs COMMAND | PSU banks STARTING TO MOVE vs MOVING TOGETHER | In `GroupsCard.tsx` take the state from `cluster_radar.json` lifecycle sections (the RADAR board source), not its own rule |
| M9 | FLOW | answer "5 strong stocks…" vs header "16 lit" vs table rows marked "near"/"forming" | Compute `lit = rows.filter(coil3Adr ≤ 1.1 && presence n ≥ 2)` once; print that count in the answer, the header and the table title; drop non-lit rows from the "lit" count |
| M10 | FLOW | labels detached from dots or overlapping (PRIME COIL ZONE over BLUSPRING/PCJEWELLER; SKYGOLD at RS ≈ 48 vs 96 elsewhere) | Draw labels only for lit dots, anchored at the dot's (x, y) with a 1 px leader line; move the "PRIME COIL ZONE" label to the band's top-right outside the dots |
| M11 | FLOW | "strong stocks" table lists RS 0–43 names (BANSALWIRE 0, TARC 24) | Filter the "Closest to a coil" table to RS ≥ 70 (the screen's own question), or title it "closest to a coil, any strength" |
| M12 | EP | no K1 call words on rows (43 DR rows) | In `EpScreen.tsx` row render, append `drFor("EARNINGS_REACTION:"+sym)` K1 face ("Delayed jump · Triggered, not proven") before the bar |
| M13 | IPO | "63 of 120" vs "67 of 126" above IPO price | In `IpoScreen.tsx` compute above-IPO once over the 126 headline set; print it in the sentence; delete the kicker line "67 of 126 IPOs…" (duplicate number) |
| M14 | IPO | "4 near a buy point" vs table "6 near buy point" | Use one "within 5%" count for the sentence, the box and the table header; rename the table header "6 within 5%" if the rules must differ |
| M15 | IPO | no K1 call words on rows (33 DR rows) | Same as M12 with lane `IPO_WINDOW`, on card list and table rows |
| M16 | SETUPS | scorecard lacks lane-ledger and study-verdict columns | In the panel-8 scorecard add a "study" column: WASHOUT "didn't repeat 2023–25", Payoff "top-5 net ≈ 0", others "queued", each with `title` = result file path |

### MINOR

| # | Screen | Defect | One-line fix |
|---|---|---|---|
| m1 | TONIGHT | "23" twice (gauge + line) | Line text → "rising: weak (strong is 60+)" |
| m2 | TONIGHT | unlabeled 10-bar chart | Kicker "breadth, last 10 sessions" + `title` per bar |
| m3 | TONIGHT, HOLDINGS | "trade log not read" at the spine bottom | Move it under step ④ as its second line |
| m4 | TONIGHT | finished-evenings strip only on Done | Render `tn-strip` in the empty spine area on every step |
| m5 | TONIGHT | "Step 1 of 4" with a 5-item spine | "Step 1 of 4 · then Done" |
| m6 | MARKET, TODAY, RADAR, EP, IPO | printed chart captions (X4) | Move each caption string into a `?` button title on its chart |
| m7 | MARKET | % printed twice in the index panel | Sentence keeps the direction words; line ends keep the % |
| m8 | MARKET, TODAY, MAP | regime box shows "after flush · 3d idx … vs cut …" | Move to the stamp's `title`; the face keeps "Recovering, day 4" |
| m9 | MARKET | Midcap 150 line missing | Add the `NIFTY MIDCAP 150` series from `index_history.jsonl` to the index chart |
| m10 | MARKET | three toggles not grouped into a tab row | One tab row: Answer · How to read · 30-day table · Evidence |
| m11 | TODAY | dumbbell label "−1.2" sits on the dashed zero line | Offset the hero label 6 px up or right when \|to − 0\| < label width |
| m12 | TODAY | rail repeats the phase 3× ("Recovering, day 4" / "Day 4 after a flush…" / "Recovery, day 4 after the flush") | `RegimeClock.tsx:132` phaseTitle → "Recovering, day 4 after the sell-off"; drop the `rc-say` line when it repeats it |
| m13 | MAP | controls on 2 rows | One row: When · Group by · Colour by · Find · Theme · Stocks · Size |
| m14 | MAP | legend carries "77 unmapped · 79 no turnover" | Move it to the honesty line |
| m15 | RADAR | NOT YET PROVEN 2× + "watch — not yet proven" | Keep the hero-header stamp only |
| m16 | RADAR | red ROLLING OVER box at 2/4; amber FADE-PRONE; green EARLY ROTATION | Ink state word + ink risk word; red ▼ only at ≥ 3/4 |
| m17 | RADAR | "1 2 3 4" header with an unnumbered legend | Column headers "Turning · Breadth · Breakouts · Leader" |
| m18 | COMMAND | "far" / "thin" bare | "stop far (11%)" / "thin ₹2.2 Cr/day" |
| m19 | COMMAND | leader-pullback header says watch-only 3× | Header keeps "5 · 0 ready" |
| m20 | COMMAND | green/red/amber tag boxes on GROUPS; unexplained "● 2" on IT | Ink words; give "● 2" the `title` "2 members lit in Presence today" |
| m21 | COMMAND | "23 in 100 above 50-day rising (weak)" | `TopBand.tsx:28` → "23 in 100 rising (weak)" |
| m22 | FLOW | teal dots without a key | Draw them grey, or define them in `?` |
| m23 | EP | confirm line printed 2× | Delete the far-right "Did the next day confirm?" copy |
| m24 | EP | kicker repeats 8/46 | Delete the kicker line; the waffle legend keeps the counts |
| m25 | EP | drift −0.3 / −3.5 printed 4× | One sentence + dumbbell labels |
| m26 | EP | red "GAVE IT BACK" tag (red = exit only) | Waffle glyph ▨ + ink word |
| m27 | IPO | "show all 85" vs 126 vs 120 | Each count names its rule in its `title` |
| m28 | SETUPS | "+4.6R R" | Restore the label "REWARD" or drop the trailing "R" |
| m29 | SETUPS | "NO · COIL · BREAK · BID" codes; Break/Bid hard-coded (`advisor.tsx:206-207`) | Plain words in hover; print "not computed" for Break/Bid |
| m30 | SETUPS | "ON THIS PAGE" printed instructions | Behind `?` |
| m31 | SETUPS | "pink = stopped" (pink is not in the palette) | Draw stopped lines in red ink; caption "red = stopped" |
| m32 | LAB | "Assumption:" / "Unverified:" / file paths on the face | Move into each row's `title`; the face keeps "CI not computed" / "holdout opened: check" in amber |
| m33 | LAB | "Producing: yes" next to "Nothing is proven yet" | Producing → "not yet proven · 0 of 9 lanes" |

---

## 4. N-items I recommend the owner approve (7 of 24)

1. **N12:** EP per-row "details" links off. They duplicate the row click and push 3 rows onto 2 lines.
2. **N18:** share count off SETUPS watch cards (into hover). Showing "421 sh · ₹375 risk" on a watch-only, unproven card invites a trade the screen says not to take.
3. **N21:** the same for the stock card's share count, so the card and SETUPS agree.
4. **N14:** IPO three stat boxes → the sentence. Two of the three repeat the sentence, and the "near a buy point: 4" box contradicts the table's 6.
5. **N5:** TODAY "Surging only" / "Edge engine only" checkboxes → sort options. Fewer controls; nothing is lost.
6. **N8:** MAP "Reactor" colour mode → LAB. The new Flow mode makes the colour control 7 options. Reactor is jargon with no plain meaning on the face.
7. **N6:** TODAY "Older leaders list (v1)" fold → LAB. It is retired evidence (no edge on pooled tests), and LAB already has its door.

Not recommended: N1, N2, N3, N4, N7, N9, N10, N16 and N17. Each removes a visual the owner protects (regime clock, KPI strip, emerging cards, dumbbell, lifecycle board, scatters). The fixes above solve their crowding inside the screen.

---

## Risks

- **Below-the-fold content was not seen.** The captures are viewport-only and the metrics text is cut at 2,500 characters. Superset for RADAR (RRG), SETUPS cards and LAB lower panels rests on code reads (`Likely:`), not pixels.
- **Steps 2, 3 and Done of TONIGHT, and the stock card, were not captured.** The walkthrough for those steps is read from code (`Unverified:`).
- **The B1 fix changes a data file the engine also reads.** `regime_flush_strike` gates nothing in `can_act` per the engine audit, but a builder should run the vitest suite and the nightly once after the edit. `Unverified:` that nothing else keys off `status == "PROVEN"`.
- **FLOW label positions vs RS values (SKYGOLD at ≈ 48 vs 96):** `Likely:` a label-placement bug, but a different RS basis on COMMAND is possible. Not traced in code.
- **COMMAND "size ×0.5":** `Likely:` the recovery-phase multiplier, not the brake. Either way the face contradicts "sizes normal".

Self-attack: the verdicts lean strict, because a single MAJOR fails a screen. Most fails are 1–3 one-line fixes, not redesigns. A rerun of the w14 capture after B1–B4 and M1–M7 would likely flip TONIGHT, TODAY, MAP, RADAR and COMMAND to PASS.

## 5. Orchestrator decision on the 7 recommended N-items (2026-11-01; owner delegated: "think of the best way forward... and decide")
Rule applied: approve only what removes a duplicate or protects the owner from an unproven trade signal. Keep every visual and control he built, and fix its crowding or contradiction in place.
- **N12 APPROVED:** EP per-row "details" link removed (the row click opens the same card, so nothing is lost).
- **N18 APPROVED:** share count on unproven SETUPS watch cards moves to hover. Showing shares on a watch-only, not-proven card invites a trade the screen says not to take.
- **N21 APPROVED:** the same for the stock card, so card and SETUPS agree. Shares still show on a PILOT/READY card.
- **N14 REJECTED:** the IPO stat boxes stay; fix the contradiction by computing both from one source (UX fix #9).
- **N5 REJECTED:** TODAY "Surging only" / "Edge engine only" stay. They are filters, not sorts; turning them into sorts changes their meaning.
- **N8 REJECTED:** the MAP Reactor colour mode stays (the owner asked for reactor scale to do real work). Give it a plain face word plus a hover explanation instead.
- **N6 REJECTED:** TODAY "Older leaders list (v1)" stays as its collapsed fold, labelled "retired: no edge on pooled tests".

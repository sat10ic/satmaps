# SatMaps: fit the edge engine into the 12 screens, and fine-tune each screen

Date: 2026-11-01 · Author: Opus 5.5 (own eyes on `design/data/rb_vision/w7/*_light.png` and `metrics_light.json`, data 28-Oct, built 04:47–04:59 29-Oct) · Status: plan for the build loop; Waves F0–F2 (`RB_UI_WORKFLOW`) built & verified · Attribution-ID: attr-satmaps-screen-finetune-plan-20261101-001, attr-satmaps-buildgraph-amalgamation-patch-20261101-001, attr-satmaps-ui-workflow-f0-f1-20261101-001, attr-satmaps-ui-workflow-f2-20261101-002

Markers: plain = Certain · `Likely:` · `Assumption: … — tell me if wrong.` · `Unverified:`.

**Answer:** all 12 screens and the stock card stay, each with its job. The engine adds chips, columns, hovers, rings and a few small new elements **inside** existing panels. Each screen gets ≤ 8 in-screen fine-tunes. Everything that would remove, merge or hide something (24 items, most of them from the UX spec v2, the attention revamp and the vision audit kill lists) is parked in a per-screen **Needs owner OK** list and is not built.

**Owner's words (2026-11-01):** "continue the edge maker work as was planned, and plan it around the current screens, as well UX fix of these screens".

**Binding inputs:**
- Master plan §0/§1/§9.
- `UX_SPEC_V2_2026-11-01.md` §2: its grammar only, not its kill lists.
- `UI_ATTENTION_REVAMP_2026-10-28.md` (UAR): FLASH / CONTEXT / DRAWER and C1–C7.
- `UI_FINAL_VISION_AUDIT_2026-10-28.md` (VA): D1–D7, the blue law and amendments 1–7.
- `PRESENCE_ENGINE_SPEC_2026-10-28.md` §10: DPC 5/6/7.

Where these documents kill a panel, this plan overrides them.

---

## 0. Ground rules for builders

1. **Nothing leaves the screen.** No panel, chart, list, control or the stock card is deleted, merged, collapsed or moved to another tab without an owner OK. Moving *jargon or a how-to-read caption* behind hover or `?` is allowed. So is removing a **number printed twice for the same fact**.
2. **Blue law (VA amendment 1):** data blue only inside `[data-act="1"]`. Engine chips are ink, grey, halftone or hatch, never blue.
3. **One vocabulary.** Every engine state is printed through `lib/glossary.ts` face words (UX v2 §2.12 + §2.8).
   - Maturity: Not yet proven / Studied, not live / Watching live / Proven / Failed.
   - Lifecycle: Watch / Watch · trigger set / Triggered, not proven / Avoid for now / Hold / Trim / Exit.
4. **Evidence glyphs (R8):** ■ disclosed (filing, deal, holding, SAST) · ◇ inferred (delivery, tickets, OI, close location). Never write "smart money bought".
5. **Attention:**
   - FLASH-3 = 3 px ink rule, inverted name flag, weight 700.
   - FLASH-2 = 2 px rule, weight 600.
   - CONTEXT = ink 400 or muted.
   - DRAWER = hover or click.
   - Stale data demotes every FLASH to CONTEXT.
6. **Motion:** first paint of a new session only (`useIsNewSession`). ≤ 2 motion types per screen, ≤ 600 ms in total.
7. **Honest states:** UX v2 §2.9 E0–E6. A missing engine file shows its E1/E6 line in the element that would show the chip. A missing file never removes the element and never reads as "no signal".

### 0.1 Shared engine-chip kit (built once, used by every screen)

| Kit | Source | Face | Hover |
|---|---|---|---|
| K1 lifecycle + maturity pair | `decisions.json rows / bySubject` (EGE_A, DONE; current file session 30-Oct, `run_status: STALE`) | "Watch · trigger set · Studied, not live" | lane, `strategy_version`, `lifecycle_reason`, IAS reasons, `first_detected`, cycle |
| K2 evidence glyphs | DR `evidence[] {kind}` | ■ / ◇ before the reason | ref, source, text |
| K3 flow word | `structure.json stocks[SYM].flow` (`flow.py`: fund_footprint, promoter_conviction, short_covering) | one word, only if over its own normal: "funds added ■", "promoter bought ■", "short covering ◇" | score, own-normal basis (MDVT multiple or z), public-at date (PIT) |
| K4 shape word | `structure.json stocks[SYM].fired` (26 detectors: flag, pennant, cup_handle, inside_cluster, ma50_pullback, three_weeks_tight, gap_go_eod, breakout_confirmed, ma_reclaim_after_failed_bo, bos, choch, choch_down, order_block, fvg, ema50_break_retest, ema50_overhead_ceiling, ema50_extension_veto, volume_profile, t1…t5a) | one word by fixed priority, ≤ 1 per row | all fired names, levels in ₹, ADR distance; "untested" always |
| K5 lane ledger dot | lane forward paper ledger (RB_LANES) | dot + "paper n 14, net −0.2×" in halftone until SUPPORTED | CI, version, first session |
| K6 study stamp | study results files | short verdict word | prereg hash, n, CI, file path |
| K7 risk word | `fo_ban.jsonl`, `fiidii_cash.jsonl` (latest only), `participant_oi.jsonl` | "F&O ban" (market risk), never a buy word | as-of date, source |

`structure.json` is not served yet: EGE_W3 is IN_PROGRESS and the file is absent from `web/public/data`. Until it ships, K3/K4 show "shape and flow reads: not built yet" once per panel, never per row.

### 0.2 Cross-screen fine-tunes (count once; checked on every screen)

| # | Seen in w7 | Change |
|---|---|---|
| X1 | Regime has 4 faces. TONIGHT and COMMAND say "Bounce window, day 2". MARKET, TODAY and MAP say "STRIKE · Buying window: strong stocks that dipped". The legacy line says RECOVERY on MARKET/TODAY but "BEAR · 24 sessions" on MAP, same build | One face word, "Bounce window, day 2", from one shared function. STRIKE / legacy go to hover on the stamp (one source, so MAP and TODAY can no longer disagree) |
| X2 | Breadth prints as "24 in 100" (TONIGHT, MARKET, COMMAND, TODAY rail) and "23.5%" (TODAY, MAP KPI). Both are `setups.json regime.breadthPct` = 23.5 | Print "24 in 100" everywhere. "24% of stocks up" (Nifty 500 KPI) is a different fact → relabel it "24 of 100 rose today" |
| X3 | Mast "28 Oct · EOD". TODAY "window: today · 2026-10-30". RADAR "built on 28 Oct data (the radar below is 30 Oct)". Every honesty line: "decision record: stale (for 30 Oct, from 28 Oct data)" | One date stamp (mast). A panel that runs on another session shows an amber E2 line, not a second date |
| X4 | Printed captions under charts ("TICK GAUGE · NSE END-OF-DAY BREADTH", "DOT HEAT · CLUSTER RADAR · date", "DUMBBELL QUEUE…", "one tick = one percent · hollow bead = …") | Behind a `?` per chart, in the same words. Nothing deleted |
| X5 | Captions still say "blue = today", "blue ring", "blue frame", "blue = listed" (MARKET, RADAR, IPO, LAB, drawer legend) | Marks in ink, captions say "ink" |
| X6 | Group state words differ: RADAR has QUIET / MOVING TOGETHER / COOLING / STARTING TO MOVE / LOSING STEAM. MAP has powering up / falling back / cooling off. COMMAND puts PSU banks "MOVING TOGETHER" while the RADAR board puts PSU banks "STARTING TO MOVE" | One state set (RADAR's five words) from one source (`cluster_radar.json` + `alerts.json` EXIT_WATCH) |
| X7 | "Producing: yes" sits on RADAR and FLOW whose panels say NOT YET PROVEN / PROVISIONAL. COMMAND's Presence header says FAILED | Honesty "Producing" = the screen's DR/registry maturity word (UX v2 §2.10) |

---

## 1. TONIGHT

**For:** the 10-minute evening routine: weather → unusual → my list → holdings → done.

**Engine outputs, and where:**
1. **② rows (T-U-ROWS):** the call word becomes K1 from DR (`attention_role`, `lifecycle_state`, `maturity`). The reason gets a K2 glyph.
   - DPC 5: a row whose `presence.json direction` marks weak-RS absorption into results reads "Reclaim try: weak stock bought into results", never "Unusual buying".
2. **② list kicker (T-U-HIND):** DPC 7 line "Flags are rough counts, not votes · weights: default (fit after 20 sessions: k/20)". After PRESENCE_WEIGHT_FIT: "weights fitted <date> on n sessions · 2 flags switched off" (D4/D5).
3. **① weather:** one new CONTEXT line, "Open lanes tonight: Results reaction (studied) · Unusual buying (watching live)", from the DR regime plus lane maturity (RB_LANES).
   - FII/DII cash and participant OI go in the gauge hover only, labelled "latest day only; no history yet" (E6). `fiidii_cash` is PARTIAL, 2 rows.
4. **③ My list (T-L-ROWS):** the if/then line reads DR `trigger` / `invalidation` / `expiry`. A "changed since yesterday" flag shows when `lifecycle_changed` is true (e.g. ARMED → TRIGGERED).
5. **④ Holdings rows:** exit-risk words from K4 (choch_down, ema50_overhead_ceiling, ema50_extension_veto "stretched") and K7 (F&O ban).
6. **✓ Done (T-DONE):** "Decisions frozen for <session> at <time> · n names go to the paper ledgers" (RB_LANES frozen pre-session decisions).

**UX fine-tunes:**
1. **Honesty line** (wraps to 2 lines: "older inputs: positions_copilot.json 23 Oct +1 · decision record: stale…") → one line ending in one amber "2 inputs stale ▸" chip. The hover lists both. Why: it is a one-line contract, and the stale fact stays on the face.
2. **① "24"** prints twice side by side (gauge numeral and "24 in 100 rising: weak (strong is 60+)") → the gauge keeps the numeral (count-up). The line reads "rising: weak (strong is 60+)". Why: duplicate number.
3. **① the unlabeled 10-bar mini chart** ("last 10 sessions", hatched then 3 solid bars) → kicker "breadth, last 10 sessions" plus a hover per bar (date, value). Why: an unexplained visual.
4. **① brake box** "Sizes halved: the last 40 dip-buys lost money." → keep the face. The hover adds "average −1.0× risk over 40 (LAB)". Why: the number is reachable without crowding the face.
5. **Spine footer "trade log not read"** sits 800 px below its step → move it under ④ Holdings as that step's second line. Why: grouping.
6. **Spine empty area** (y 460–940) → show the T-DONE "finished evenings" strip of 20 hollow dots there on every step. It is specified in UX v2 and missing in w7. Why: reward = finishing, and it fills dead space with something true.
7. **Step header "Step 1 of 4"** while the spine has 5 items → "Step 1 of 4 · then Done". Why: it removes a counting doubt.

**Needs owner OK:** none.

**Done-test:**
- In all 5 states at 1600×1000: no page scroll, the honesty line on one line, "24" printed once in the step body, and the finished-evenings strip visible.
- ② rows carry K1 words.
- The DPC 7 kicker is present.
- 0 data-blue; `metrics.blue` ⊂ {brand, tn-mark}.

---

## 2. MARKET

**For:** is the market helping or hurting new buys tonight, so how much risk to take.

**Engine outputs, and where:**
1. **Index chart (M-IDX):** add the Nifty Midcap 150 line from `index_history.jsonl`. It holds NIFTY 50 / 500 / MIDCAP 150 / SMALLCAP 250 (Certain). Add halftone bands on sell-off days (UX v2).
2. **Regime box hover (right):** participant OI as "Index futures: FIIs net short (latest)", F&O ban count "7 stocks in F&O ban", and FII/DII cash for the latest day. Each is labelled E6 "latest only" where the feed has no history.
3. **Hero sentence:** a size clause from the profile plus the brake: "…so sizes are halved; pilot size 0.25×" (master plan §9 decision 2).
4. **Evidence in-card tab:** K6 stamp on "does breadth matter for buys?": "Studies disagree: payoff model says no, Gemini says yes; replication running" (RB_ROUTER_REPL). After the run it shows that run's verdict word.

**UX fine-tunes:**
1. **Hero sentence** "Buying window: strong stocks that dipped." repeats verbatim in the right regime box → the box keeps the stamp and phase ticks, with no sentence. The face word becomes "Bounce window" (X1). Why: the same statement twice, and a third vocabulary.
2. **"legacy: RECOVERY" line** → hover on the stamp (X1). Why: jargon. MAP disagrees with it.
3. **"typical: 51"**, printed twice (gauge kicker and sentence), comes from `monitor.json bands.a50.p50`, a different universe rule (UX v2 F6) → the face shows the gauge zones (weak < 40, strong > 60). The hover reads "51 = usual on a wider stock list". Why: a wrong-basis number on the face.
4. **Captions** (gauge, barcode, hairline, the "how to read" lines) → `?` per chart (X4).
5. **Barcode "blue = today"** → today's mark in ink 700 (X5).
6. **Index panel** prints the change twice ("▼ −7.8%" in the sentence, "Nifty 500 −8%" at the line end) plus the level in the header → the sentence keeps the direction words only. Line-end labels keep the %. Why: duplicate number.
7. **"Why this call, and what changed"**, **"30-DAY TABLE ▸"** and **"LEARN ▸"** (3 toggles) → one in-card tab row: Answer · How to read · 30-day table · Evidence. Same content. Why: grouping.

**Needs owner OK:** N1, remove the right regime box entirely (stamp and ticks also appear in the hero). UX v2 kill.

**Done-test:**
- Index lines drawn, with 3 index labels.
- One regime sentence on the screen.
- No "typical: 51" on the face.
- No printed chart captions.
- Tab row present.
- 0 data-blue.

---

## 3. TODAY

**For:** which themes moved today, and was it broad or narrow.

**Engine outputs, and where:**
1. **Top-6 theme rows:**
   - A presence ring "●2 unusual" when ≥ 2 members are at n ≥ 4 (presence v1 now; v2 adds a multi-day "building" mark after RB_PRESENCE_V2). That ring is the row's FLASH trigger.
   - The K1 word from the THEME_ROTATION lane where a DR row exists (2 rows today).
2. **Theme row hover** gains "funds added in 3 of 11 ■ · promoter buys 1 ■" (K3 aggregated per theme, EGE_W3).
3. **Theme drawer:** a leader-vs-laggard pair (Batch 1 F17) with a K6 stamp ("laggard catch-up: study pending" → verdict after RB_BATCH1_STUDY).
4. **Emerging cards** gain one ink line, "unusual buyers: k" (presence).

**UX fine-tunes:**
1. **KPI strip regime box** "STRIKE / Buying window…" plus the rail "STRIKE / 2 days after a flush…" → both read "Bounce window, day 2" (X1).
2. **KPI "ABOVE 50-DAY AVG 23.5%"** → "24 in 100". **"NIFTY 500 TODAY −0.20% 24% of stocks up"** → "−0.20% · 24 of 100 rose today" (X2). Why: one series, one print; and two different facts must not look the same.
3. **"window: today · 2026-10-30"** while the mast says 28 Oct → "window: today", and an amber E2 line if the slice is from another session (X3).
4. **Sort dropdown** (16 options, 8 themes + 8 "Industries: …" twins) → two option groups, "Themes" and "Industries". Why: grouping. Nothing removed.
5. **Emerging cards** ("25% surging · ROSSELLIND ▲ 44 places · 2▲ 2▼ · −2.3% 1D") → face: name, "climbed 44 places", leader name. % surging, ▲▼ counts and 1D go to hover. The gauge stays. Why: jargon density.
6. **Theme rows:** the count is jammed onto the name ("Consulting53") → a muted "53 stocks". Identical STEADY boxes → muted word. FADING is red only when `theme_tells` exit is ≥ 3/4, else an ink word. Why: red = exit only.
7. **"Micro-clusters <5 stocks · 68 · …"** → "Small groups (under 5 stocks): 68 ▸". **"LEGACY (V1)"** → "Older leaders list (v1), kept ▸". Why: plain words.

**Needs owner OK:**
- N2: remove the right-rail regime clock (a copy of MARKET's).
- N3: replace the 5-KPI strip with one sentence.
- N4: replace the 6 emerging cards with one "rising fast" line.
- N5: turn the "Surging only" / "Edge engine only" checkboxes into sort options.
- N6: move the LEGACY (V1) fold to LAB.

**Done-test:**
- Breadth prints "24 in 100" in strip and rail, and the strip says "24 of 100 rose today".
- No "2026-10-30" on the face.
- Dropdown grouped.
- FADING red only with ≥ 3/4.
- Theme rows with ≥ 2 unusual members carry the ring.

---

## 4. MAP

**For:** where the money went today, and which places just changed.

**Engine outputs, and where:**
1. **Treemap:** a ▣ 2 px ink outline plus a bold label on tiles with ≥ 2 presence members at n ≥ 4 (UAR C3 lighting, ink not blue).
2. **New colour mode "Flow"** in the existing Colour control: tile shade = share of members whose fund_footprint is above their own normal (K3), in halftone ("untested"). It sits next to Return / vs Nifty 500 / Phase / Rank change / Reactor / Edge.
3. **Tile hover:** "deals today 2 ■ · funds added 4 ■ · short covering 1 ◇".
4. **"What changed this week?" rows** gain the K1 word of a THEME_ROTATION DR row when one exists.

**UX fine-tunes:**
1. **KPI strip** (STRIKE, −1514, 23.5%, −0.20%) copies TODAY → same X1/X2 words. "legacy: BEAR · 24 sessions" → hover (it contradicts TODAY's RECOVERY on the same build).
2. **"EDGE INDUSTRIES 1 EDGE + WATCH"** → "1 industry the edge engine likes ▸", with the definition in hover. Why: jargon.
3. **"Which sectors lead?" dots** (1D renders dark blue) → ink: ● 1D solid, ○ 1M hollow, · 3M hair (X5).
4. **Legend bar** "77 unmapped · 79 no turnover — not drawn" → honesty line (A-HON). The colour key stays. Why: data counts belong to the honesty contract.
5. **Controls** (two rows, 7 groups) → one row ordered When · Group by · Colour by · Find · Theme · Stocks · Size. Same controls. Why: grouping.
6. **Treemap labels** truncated to "IT - S…", "Ce…", "▼ F…" → a label only when the tile is ≥ 60×24 px, else hover. "+1 more" stays. Why: unreadable fragments.
7. **NEW/LOST words** "powering up / falling back / cooling off" with "SUB/IND" tags → X6 state words; the tag goes to hover.

**Needs owner OK:**
- N7: KPI strip → one sentence.
- N8: Reactor colour mode → LAB.
- N9: "Which industries are rising?" dumbbell (below the fold) → drawer.

**Done-test:**
- Sector dots ink.
- One control row.
- Lit tiles = the count of groups with ≥ 2 presence members.
- "Flow" mode present, with the E1 line "flow reads not built yet" until `structure.json` exists.
- No "legacy" on the face.

---

## 5. RADAR

**For:** which groups are being bought quietly, rolling over, or rotating into leadership, i.e. who is moving.

**Engine outputs, and where:**
1. **Seismograph rows:** a ring for members at presence n ≥ 4. After RB_PRESENCE_V2, a "3-day build" tick on rows where member sequences persist.
2. **Seismograph state tag:** "short covering ◇" when t5_short_cover fired in ≥ 2 members (K4/K3). The rise may be covering, not buying (R8).
3. **Theme tells rows:** the K1 word from THEME_ROTATION DR rows. The tells header gets a K6 stamp for Batch 1 F17 ("leader vs laggard: pending").
4. **New panel, Rotation map (RRG):** placed beside the existing treemap row, not replacing anything.
   - x = group RS-ratio vs the Nifty 500 (`index_history`), y = RS-momentum.
   - 4 word quadrants, 5-dot tails, labels only on lit groups (≤ 8).
   - Calm state: "needs 30 sessions of group strength; has n".
   - Builder field `cluster_radar.json rrg[]`. `Assumption: the cluster_radar builder can emit rrg[] from its existing group history — tell me if wrong.`
5. **Group drawer:** "funds added in 4 of 6 members ■ (last quarter)" (K3).

**UX fine-tunes:**
1. **Developer text** "PROVISIONAL - untested; thresholds in cluster_radar.py constants block" → honesty line "Producing: not yet proven" (it says "yes" today, X7).
2. **NOT YET PROVEN** stamped twice (top right and hero header) → once, in the hero header.
3. **Hero sub-line** (5 facts + 2 dates) → face keeps "Fade-prone: 22 (buy dips, not breakouts)". The other counts go to hover, the dates to X3. "86 themes scored" vs the honesty line's "84 groups" → one count, named.
4. **Exit-dot legend** printed as a sentence plus a "1 2 3 4" header row → short column words (Turning · Breadth · Breakouts · Leader). The full meaning goes in hover.
5. **Two coloured tag boxes per tell row** (SILENT SURGE + FADE-PRONE, EARLY ROTATION in green dashes) → one state word + one risk word in ink (row anatomy). Red ▼ only at ≥ 3/4.
6. **Seismograph caption** and "DOT HEAT · CLUSTER RADAR · 2026-10-30" → `?`. "blue frame" → "ink frame" (X4, X5). QUIET boxes on 13 of 15 rows → muted word.
7. **Lifecycle board vs COMMAND groups card** disagree on PSU banks → one state source (X6).
8. **Lifecycle board caption** (2 lines) → `?`.

**Needs owner OK:** N10, move the lifecycle board into the group drawer (UX v2, UAR, VA kill). The RRG is added either way.

**Done-test:**
- No developer text.
- Honesty says "not yet proven".
- One NOT YET PROVEN stamp.
- RRG or its calm line visible.
- RADAR and COMMAND show the same state for the same group.
- 0 data-blue.

---

## 6. COMMAND

**For:** every live name across all lanes on one desk.

**Engine outputs, and where.** This is the main Presence surface; DPC 5/6/7 land here and on TONIGHT ②.
1. **Presence rows (C-PR):** the call becomes K1 from DR. The reason gets a K2 glyph. One K4 micro-tell word replaces the generic reason when fired:
   - T1 "late lift on delivery ◇"
   - T2 "absorbed a washout ◇"
   - T3 "bigger tickets in a coil ◇"
   - T4 "deal day ■"
   - T5 "short covering ◇"
2. **DPC 5:** weak-RS absorption rows read "Reclaim try: weak stock bought into results". A "weak RS" token appears in hover. The call stays Watch. Strong-RS rows keep "Unusual buying".
3. **DPC 6** (§5.2 day-1 burst fix; Certain it is pending: `archetypes.classify_day1` still returns `DEP_BURST` → "stalk it as a dEP").
   - Until the fix, results-day burst rows show an amber hover: "day-1 burst may be labelled 'delayed jump'; fix pending".
   - After the fix, the row reads "Results-day burst · trigger set ₹x", and OTHER SETUPS shows it as EP, not dEP day 1.
   - The dEP pause keeps its lane: OTHER SETUPS dEP rows read "pausing after jump, day n", using the preceding participation even on a quiet day.
4. **DPC 7:** the header "weights: default" → "flags are rough counts, not votes · weights: default (k/20 sessions)". After the fit: "weights fitted <date> · n sessions · 2 flags off" (D4/D5).
5. **Presence v2** (RB_PRESENCE_V2):
   - The exception bar regroups into 6 dimension segments (same width), with the sub-flags in hover.
   - A "3-day build" sequence word.
   - F&O post-switch rows say in hover "closing auction: late-lift not read".
6. **Strong stocks that dipped:**
   - The ACTION column is filled with K1 (today "–" for 2 of 3 rows).
   - The header maturity = LEADER_PULLBACK lane ledger (K5) and must match LAB.
   - Shape word "50-EMA retest" (ema50_break_retest).
   - K6 for Batch 1 F04 trend pullback.
7. **OTHER SETUPS:**
   - Lane name + K1 + K4 (flag / pennant / 3 weeks tight).
   - WASHOUT rows stamped "lift didn't repeat 2023–25" (EGE_W5A, DONE).
8. **GROUPS card:** THEME_ROTATION K1 words.
9. **Positions line:** exit words (K4/K7) when holdings exist.

**UX fine-tunes:**
1. **Presence header chip "FAILED"**, the honesty "Producing: yes" and `presence.json status` "UNTESTED – PROVISIONAL" → one maturity word (X7). The hindcast fact stays as text: "Yesterday 0 of 29 moved big, 4 fell".
2. **Count mismatch:** TONIGHT spine "38 unusual" vs COMMAND 6 rows + "+23 more" (= 29) → one count function for both. `Likely: TONIGHT adds IGNITED (or a +2 BUILDING slice) to PRESENT; COMMAND uses PRESENT only.`
3. **Risk word "far" / "thin"** alone → "stop far (11%)" / "thin ₹2.2 Cr/day". Why: a word without its measure is jargon.
4. **Leader-pullback ACTION "–"** and ONEPOINT's dashed "◷ Watch · trigger set above ₹74.5", while the levels column says 74.6 → ACTION always shows the call word. The trigger price is printed once, in the levels column.
5. **Leader-pullback header** says watch-only 3 times ("0 READY", "Watch only until proven.", "All 15 watch only") → the header keeps "15 · 0 ready". The sub-line keeps the exit rule and the test basis.
6. **OTHER SETUPS:** NOT YET PROVEN printed twice (header and sub-row) → once. "+59 forming (Setups) · some on hold" → "+59 more on SETUPS ▸".
7. **GROUPS card:** "MOVING TOGETHER0/12" text collision → fixed tag width. Green/red tag boxes → ink state word, red ▼ only on exit watch (X6).
8. **"+23 more · 69 quietly building · 10 avoid · results in 1–3 sessions: …"** → keep, but split into two muted lines (more/building/avoid | results window), so the window list stays readable.

**Needs owner OK:** none on COMMAND.

**Done-test:**
- One maturity word in the Presence header, matching the honesty line.
- TONIGHT and COMMAND unusual counts equal.
- No "–" in ACTION.
- `[data-att="3"]` ≤ 5.
- The DPC 7 kicker present.
- A replay `?presence=2026-10-26` lights ACUTAAS + HILINFRA.
- 0 data-blue.

---

## 7. FLOW

**For:** which strong stocks are coiling tight with unusual buying, right now (the coil scatter).

**Engine outputs, and where:**
1. **Scatter dots:** a fund-footprint ring from `flow.py`. Solid ink ring = disclosed (■ holdings or deals). Dashed ring = inferred only (◇ delivery z). No ring = below its own normal.
2. **Lit dots** (ink 700 + label): coil3Adr ≤ 1.1 **and** presence n ≥ 2 (VA §1), so the coil plus an exception elsewhere. Everything else is grey.
3. **"Closest to a coil" table:** a new "shape" column with one K4 word (3 weeks tight / flag / pennant / inside cluster), plus "bigger tickets in the coil ◇" (t3_coil_tickets) as a reason. A ✓ marks dots where breakout_confirmed fired (BO100).
4. **Honesty line:** Producing = "not yet proven · price-action dials test running" (RB_DIALS_B). When the dials funnel reports, the zone's halftone turns ink only if the coil family is SUPPORTED.

**UX fine-tunes:**
1. **"338 plotted · 5 clear all 4 hard gates"** while the table shows 16 rows, all 4/4 → one filter and one count. The header count = the table's lit count.
2. **Labels detached from or overlapping dots** (PRIME COIL ZONE label over dots; SHRINGARMS / CUPID collide; JAYKAY's label at RS ≈ 55 while the table says RS 93) → leader-line labels, ≤ 12, collision-avoided, lit dots only. `Likely: a label-placement bug, not data.`
3. **~100 solid black dots in the zone**, all equally loud → grey unless lit. The zone becomes a halftone band ("unproven").
4. **Teal dots with no key** → defined in `?`, or drawn grey. Why: colour without meaning.
5. **Honesty "15 setups (setups.json)"** vs "338 plotted" → unit "338 stocks plotted (setups.json flowCohort)".
6. **Kicker "Compression against leadership"** → the answer sentence "5 strong stocks are coiling tight with unusual buying." The "Prime coil only" checkbox is renamed "lit only".
7. **Table footer "Bar = average daily swing. Shorter is a tighter base."** → column header "daily swing" with hover. The constant 4/4 column turns muted.

**Needs owner OK:** none.

**Done-test:**
- Header count = lit table rows.
- ≤ 12 labels, none overlapping, each touching its dot.
- Rings visible on ≥ 1 dot once `structure.json` exists (else one E1 line).
- Clicking a dot opens the stock card.
- 0 data-blue.

---

## 8. EP

**For:** which results-day jumps still hold, and do jumps pay right now.

**Engine outputs, and where:**
1. **Both lists' rows:** the EARNINGS_REACTION K1 pair plus the variant word ("EP / delayed jump / drift after results"). Example: DRREDDY "Delayed jump · Triggered, not proven". The list header gets a K5 dot (lane paper ledger).
2. **DPC 6:** after the §5.2 fix, day-1 bursts show as EP with a trigger. dEP pause rows read "pausing, day n".
3. **Row reason:** "promoter bought after results ■" (promoter_conviction, F11), "block deal t+1 ■" (F12), with K6 stamps once RB_BATCH1_STUDY reports.
4. **Holding rows:** a K4 shape word ("flag after jump").
5. **Waffle:** a holder dot gets an ink ring (FLASH-2) on today's delivery exception (presence).
6. **Drift dumbbell header:** a K6 stamp for the EGE_W5 EP/dEP/PEAD re-run ("re-run pending" → verdict).

**UX fine-tunes:**
1. **"80"** printed 3 times (headline, kicker "8 of 80…", list header "80 jumpers") and "8 still hold" 3 times → the headline keeps 80, the waffle legend keeps the state counts, and the duplicate kicker line goes. Why: duplicate numbers.
2. **"About 38 in 100 jumpers give it all back within a month"** vs "46 of 80 gave it all back" (57 in 100) → one framing, with its basis named ("study: 38 in 100; last 60 sessions: 46 of 80").
3. **Drift −0.3% / −3.5%** printed 4 times (sentence, bold line, axis labels, ▼ labels) → one sentence + the dumbbell labels.
4. **"Worth watching: 19"** and **"In the strongest groups: 23"** boxes → counts on the matching filter chips and the panel kicker of list 2. Why: the same number as the list header.
5. **"Did the next day confirm? 0 of 5 did."**, dangling at the far right → a confirm line inside the hero.
6. **State tags** (inverted HOLDING, outlined PULLED BACK, red GAVE IT BACK) → the waffle glyphs ● ○ ▨ + a word, so red stays for exits.
7. **Filters:** 4 groups + sort + find + LEARN → state filter first, news filter second; LEARN → `?` with the same text.
8. **"details" links** (every row, duplicating the row click) → muted ink, after the bar.

**Needs owner OK:**
- N11: make the two lists one list.
- N12: remove the per-row "details" links.

**Done-test:**
- "80" printed once on the face.
- One give-back framing.
- Confirm line in the hero.
- K1 words on rows that have DR rows.
- 0 data-blue.

---

## 9. IPO

**For:** which recent listings sit near a buy point, and is that setup proven.

**Engine outputs, and where:**
1. **Card list and near-buy table rows:** IPO_WINDOW K1 (37 DR rows) + K5 in the table header.
2. **Table "shape" text** (Shallow / J-curve / Deep) gains a ✓ when a K4 detector agrees (cup_handle, flag, three_weeks_tight). A jitter dot gets ✓ when breakout_confirmed fires.
3. **Row hover:** "subscribed 45× (QIB 120×)" from the IPO subscription feed (EGE_W2, IN_PROGRESS). Also "funds in first holding filing ■" (K3).

**UX fine-tunes:**
1. **One fact, 4 framings:** "53 in 100" (sentence), "67 of 126" (kicker), and "Above first-day high: 35 in 100", which is a different fact → the sentence keeps "67 of 126 trade above their IPO price"; the kicker line goes. The first-day-high box is relabelled as its own fact.
2. **"4 near a buy point"** (sentence, kicker, box) vs the table's "6 in the zone" → one definition (within 5%), one count.
3. **Blue ring / "Near buy point" chips** → ink ◎ ring and ink chip (X5).
4. **Dashed "Can't buy" + red THIN** → one word, "can't buy (thin)".
5. **"✓ Clean window"** chips on most rows → shown only when *not* clean ("unlock soon"). The clean state goes in hover (D2 exception-first).
6. **Jitter caption** (one long line) and the table footer "Blue rows are in the buy zone…" → `?`.
7. **"show all 85"** vs "126 listings" vs "78" → each count names its rule.
8. **"Near a buy point: 4 NOT YET PROVEN"** → the maturity word once, in the table header.

**Needs owner OK:**
- N13: remove the left card list (it duplicates the table).
- N14: three stat boxes → the sentence.

**Done-test:**
- One "near a buy point" count everywhere.
- One above-IPO framing.
- No blue.
- "can't buy (thin)" single word.
- K1 on DR rows.

---

## 10. SETUPS

**For:** is any setup type paying right now, and if so, which names.

**Engine outputs, and where:**
1. **Panel 8, "Which setup types work in this market",** becomes the scorecard. It gains columns:
   - lane paper ledger (K5: n, net R, CI; RB_LANES);
   - study verdict (K6): WASHOUT "didn't repeat 2023–25"; payoff model "top-5 net ≈ 0 (−0.02×), beats random"; router "replication running"; dials funnel "running"; Batch 1 F04/F11/F12/F17 "queued".
2. **Focus cards:** the stamp becomes K1 (replaces the ad-hoc "WATCH" / "ARMED · UNTESTED"). A BO100 confirmation line, "confirmation seen: hammer at the 50-EMA", from K4. Order block / FVG levels drawn on the mini chart as halftone "estimate" bands, in hover.
3. **Card rank kicker:** "ranked by the payoff model (≈ 0 net, beats random)" once that ranker is used in-family (RB_BATCH1_STUDY).
4. **Panel 6, "After the trigger":** a forward paper-ledger overlay line per lane.

**UX fine-tunes:**
1. **"ACT NOW · TONIGHT'S DESK"** on cards stamped WATCH → "TONIGHT'S DESK · watch only" (VA amendment 3).
2. **"5"** printed 3 times (stamp "5 PASS 4/4 HARD GATES · 8 ON DESK", "5 setups clear all 4 hard gates tonight", "91 stocks in the funnel · 5 clear all 4 hard gates") → the stamp only.
3. **Order:** panel 8 (scorecard) and panel 6 (after the trigger) move directly under the banner, above the cards. Every panel stays (VA amendment 6, reorder only).
4. **Green ✓ chips** and "4 of 4 hard gates pass. This stock is watch." → ink ✓; "Passes 4 of 4 checks; still watch: this type is not proven".
5. **"7 armed" tile** drawn blue (`col={NP.blue}`) → ink.
6. **"ON THIS PAGE"** instructions → `?`.
7. **Card codes "NO · COIL · BREAK · BID"** → plain hover words. Break/Bid are hard-coded "No" (`advisor.tsx:206-207`, UAR) → compute them or print "not computed".
8. **Banner "STRIKE"** → X1 word.

**Needs owner OK:**
- N15: draw cards only for types with scorecard ≥ 0.
- N16: move the 4 scatters, the type × theme heatmap and the funnel to LAB.
- N17: page to one screen (now 4,017 px).
- N18: share count "66 sh · ₹1,478 risk" off watch cards (into hover / the Size tab).

**Done-test:**
- The scorecard sits above the first card.
- No "ACT NOW".
- No green on WATCH cards.
- "5" once.
- Break/Bid not hard-coded.
- Study column filled for WASHOUT and payoff.

---

## 11. HOLDINGS

**For:** what I hold: hold, trim or exit, and how far the stop is.

**Engine outputs, and where:**
1. **Held rows (T-H-ROWS):** exit words from K4 (choch_down "trend turned down", ema50_overhead_ceiling, ema50_extension_veto "stretched N normal days"), t5a_short_build "shorts building ◇", K3 "promoter sold ■ (SAST)", K7 "F&O ban".
2. **Row hover:** DR reasons for a held symbol ("trigger fired: manage the exit plan") + the lane's X_EMA50 exit rule (EGE_W5A).
3. **Row hover:** K5 "this lane on paper: n, net …".
4. **T-COUNT:** a real count once the trade log is read.

**UX fine-tunes:**
1. **"You hold nothing on file."** printed twice (headline and box) → once.
2. **Developer text** (file paths, a python command, ".env") → behind "(how)". The face reads "Add holdings: import a Zerodha CSV or log in to Dhan ▸".
3. **Staleness stated twice** (amber "Showing 23 Oct…" and the honesty line "older inputs: positions_copilot.json 23 Oct") → keep the amber panel line. The honesty line uses the X1-style chip.
4. **Honesty "What: tonight's routine"** on HOLDINGS → "What: what I hold · Do: hold, trim or exit".
5. **"trade log not read"** → under ④ (as on TONIGHT).
6. **Row stop distance in words** ("stop 1.4 normal days away") with a mini ruler. Exit FLASHes in red ink; Trim is ink 600 (amber stays for warnings only).

**Needs owner OK:** none.

**Done-test:**
- One "nothing on file".
- No file path or ".env" on the face.
- An honesty "What" specific to holdings.
- With a fixture position: exit word + ruler visible.

---

## 12. LAB

**For:** is the edge working, and what has been proven.

**Engine outputs, and where.** LAB is the main receiver; all are additions.
1. **New top panel, maturity ladder:** one row per DR lane (9 today: EARNINGS_REACTION, PULLBACK_REACCUM, SETUP, WASHOUT, LEADER_PULLBACK, PRESENCE, IN_PLAY, IPO_WINDOW, THEME_ROTATION). Rungs Not yet proven → Proven | Failed, plus paper n / net R CI (RB_LANES, RB_UI_LAB_EVIDENCE).
2. **New panel, "Studies: what we tested":**

   | Study | Verdict | Numbers |
   |---|---|---|
   | WASHOUT W5a | lift didn't replicate 2023–25 | −0.075R [−0.178, +0.044]; PRE lift +0.024R |
   | Payoff model | top-5 net ≈ 0 | −0.023R [−0.113, +0.067]; beats random by ~0.1R |
   | Gemini router replication | abstention + passive E3 only | skill +0.003R [−0.011, +0.017]; breadth = split-count artifact |
   | PA dials funnel | pending (Phase B after A fixes) | — |
   | Batch 1 (F17, F11, F12, F04, F18) | queued | — |

   Each row: question · verdict · n · CI · prereg hash · file (second-reader provenance).
3. **Registry addition:** a "Detectors" block from `structure.json fireRates / tooLoose`: "26 detectors, all untested; k fire too often".
4. **Presence block:** hindcast series, weight fit and demoted flags (D4/D5; PRESENCE_WEIGHT_FIT).
5. **Feeds health strip:**
   - index_history, participant_oi, fo_ban: OK as of 30-Oct;
   - fiidii_cash: PARTIAL, "latest only, can't test yet";
   - shareholding / SAST / insider / deals: as-of dates (`feed_registry.json`).
6. **Ledger dumbbells:** one row per lane beyond STRIKE.

**UX fine-tunes:**
1. **Answer line first:** "Nothing is proven yet: 0 lanes passed the live test; the dip-buy lane lost −1.0× over 40." Why: hierarchy.
2. **Dumbbell rows** print "−1.0" twice + "■ 0.00R" → one value label + the difference.
3. **Brake chart:** y ticks −0.13 / −0.50 / −0.87, but the line sits at −1.00, below the lowest tick, flat → the domain includes −1.0 and 0. Plus a flag: "all 40 at exactly −1.0R: check the ledger". `Unverified: whether every trade truly stopped at −1R or the ledger caps R.`
4. **Plumb scatter "blue = listed"** → ink (X5).
5. **Registry:** ~50 dashed NOT YET PROVEN badges → a plain maturity word column. The row "replay N 2,017 … (no study file contains it)" gets an amber "source missing" word.
6. **Chart captions** (3) → `?`.
7. **Panel order:** ladder → studies → ledger + brake → scatter → registry → doors.

**Needs owner OK:** none.

**Done-test:**
- Answer line present.
- Ladder shows 9 lanes (or an E3 per lane).
- Studies table shows WASHOUT + payoff with file paths.
- Brake line inside its axis.
- Every door reachable.

---

## 13. Stock card (drawer)

**For:** what this stock is doing, what I would do, and when I am wrong: three lines, then the chart.

`Unverified: w7 has no drawer capture. The orchestrator must capture HCLTECH and DRREDDY before and after.`

**Engine outputs, and where:**
1. **Verdict line:** K1 from DR + lane. Version in hover. DR `actionable.reasons` as "why not a buy" (e.g. "trigger already fired: manage, no fresh entry").
2. **New in-card tabs** (UX v2 L3): Evidence (DR `evidence[]` with ■/◇, K5 lane record) and "What would make it wrong" (DR `countercase[]`).
3. **Hero chart overlays** from K4, each labelled and toggled by a `?` legend:
   - flag/pennant box, 3-weeks-tight band;
   - BOS/CHoCH marks;
   - order block and FVG zones (halftone, "estimate");
   - 50-EMA break-retest arrow;
   - BO100 confirmation candle.
4. **Heat strip (UAR C1):** micro-tell marks T1–T5 on their days.
5. **Flow tab:** fund footprint / promoter conviction / short covering with source rows and public-at dates (PIT).
6. **Head:** K7 "F&O ban" risk word.
7. **Why tab:** presence v2 six dimensions (RB_PRESENCE_V2).

**UX fine-tunes:**
1. **The 150-character hero title** (`EdgeDrawer.tsx:277`) → "Where is the edge?". The legend stays behind "? Legend".
2. **`StockDates`** multiple stamps → one date in the head; others in hover.
3. **Blue entry band, blue constructive strip, blue RS-high dots** (legend text says blue) → ink unless ACT (X5).
4. **Barfi Break/Bid hard-coded "No"** → computed or "not computed".
5. **Order:** verdict, if/then line and why go first, above SelectionSummary / AdvTape / Strip. Nothing removed.
6. **Layer-2 summaries** (100+ characters each) → "Character", "Breakout checklist", "Forensics"; the long text goes to hover.
7. **The jargon paragraph** ("RS63 74 pct (>= 70) … ACT withheld …") → hover on the verdict.

**Needs owner OK:**
- N19: 3 gate cards → a "3 of 3 checks pass" summary + tab.
- N20: support-floors card → tab.
- N21: share count off the face → Size tab.
- N22: lollipop + triangle row + CONSTRUCTIVE strip → one C1 heat strip.
- N23: 7 KPI tiles + 3 readings → one C5 vs-normal row.
- N24: PES §6 kills (the second footprint chip row; the sas10 mini-table → one chip).

**Done-test:**
- One date.
- Short title.
- 0 data-blue on a non-ACT stock.
- Evidence and countercase tabs filled from DR.
- Overlays labelled "untested".
- Every 31-Oct drawer section still reachable (diff vs `EdgeDrawer.tsx` sections).

---

## 14. Build order

Engine-dependent items come after their node. UI waves map onto RB_UI_WORKFLOW and RB_UI_SCREENS. This plan **replaces their kill lists**; the kills sit in Needs owner OK.

| Step | Scope | Depends on | Who | Gate |
|---|---|---|---|---|
| F0 | X1–X7 shared functions (regime word, breadth print, one date, `?` captions, ink captions, group states, honesty maturity) + the K1–K7 chip kit with calm states | EGE_A (DONE) | Sonnet UI, Haiku CSS | unit tests per kit; grep: no "23.5%" on the face, no "blue =" captions |
| F1 | All per-screen fine-tunes (§1–§13 lists) | F0 | Sonnet | w7-style capture of 12 tabs + drawer; done-tests; count of `data-el` unchanged or higher (nothing removed) |
| F2 | K1/K2 on TONIGHT, COMMAND, EP, IPO, SETUPS, drawer; DPC 5 copy; DPC 7 kicker; WASHOUT + payoff rows in the LAB studies table; MARKET Midcap line + feed hovers | F0; `decisions.json` fresh (RB_OPS stale fix) | Sonnet | replay 26-Oct; decisions not STALE in honesty |
| F3 | K3/K4: FLOW rings + shape column, COMMAND micro-tells, MAP Flow mode, RADAR short-covering tag, TODAY/MAP hovers, HOLDINGS exit words, drawer overlays, LAB detectors block | **EGE_W3** (`structure.json` served) | Sonnet | fire rates sane (`tooLoose` reviewed); every chip has a hover with PIT date |
| F4 | DPC 6 surfaces (EP / COMMAND / OTHER SETUPS burst + pause words) | **§5.2 day-1 fix** (owned by `EGE_W5` and `RB_PRESENCE_V2` in `build_graph_v2.json`) | Sonnet | ATHERENERG 26-Oct and ACUTAAS 27-Oct replay read "Results-day burst" |
| F5 | K6 verdicts: MARKET breadth, FLOW dials, TODAY F17, EP F11/F12, SETUPS columns | **RB_ROUTER_REPL, RB_DIALS_B, RB_BATCH1_STUDY, EGE_W5** | Sonnet | each stamp links its result file + prereg hash |
| F6 | K5 lane ledgers: LAB ladder, SETUPS scorecard, COMMAND/EP/IPO headers, TONIGHT open lanes + frozen stamp | **RB_LANES** (then RB_UI_LAB_EVIDENCE) | Sonnet | ladder rows = DR lanes; frozen-decision hash shown |
| F7 | Presence v2 (6-segment bar, sequences, auction hover); D4/D5 weight line | **RB_PRESENCE_V2**; PRESENCE_WEIGHT_FIT after ≥ 20 live sessions | Sonnet | `presence_weights.json` fit date shown |
| F8 | RADAR RRG | `cluster_radar.json rrg[]` builder field | Sonnet + Haiku | RRG or its calm line |
| — | Needs-owner-OK items N1–N24 | owner says yes, per item | — | — |

## 15. What the owner will see first (F0–F2, no engine wait)

1. **One regime word and one breadth number on every tab.** "Bounce window, day 2 · 24 in 100" everywhere. STRIKE/legacy go to hover, so MAP stops saying BEAR while TODAY says RECOVERY.
2. **COMMAND and TONIGHT agree.** Same unusual count, one maturity word (no FAILED-vs-yes), and a call word in every leader-pullback row.
3. **FLOW reads at a glance.** One count, ≤ 12 clean labels on lit dots only, the coil zone as a band instead of 100 black dots.
4. **SETUPS answers first:** the "which types work" scorecard above the cards, no "ACT NOW", no green on watch cards.
5. **EP and IPO say each number once:** "80" once, one give-back framing, one "near a buy point" count, the confirm line in the EP hero.
6. **LAB opens with the verdict and a studies table** (WASHOUT didn't repeat; payoff ≈ 0), with file links.

## 16. DPC 5/6/7: where each lands

| Item | State (Certain) | Lands on | Step |
|---|---|---|---|
| DPC 5: weak-RS absorption = reclaim hypothesis, labelled | partial: `direction` + RS chips exist, copy pending | TONIGHT ② rows, COMMAND Presence reason ("Reclaim try: weak stock bought into results"), drawer verdict | F2 |
| DPC 6: day-1 burst is EP; dEP pause keeps its lane | pending: `classify_day1` returns `DEP_BURST` → dEP | COMMAND Presence + OTHER SETUPS, EP rows, drawer verdict; interim amber hover | F4 |
| DPC 7: counts are heuristics, not votes | planned: D4 weight fit after 20 sessions | COMMAND Presence header + TONIGHT ② kicker; LAB presence block | F2 (copy), F7 (fit) |

## 17. Audit and revamp items: status

Done = visible in w7 or in code (Certain unless marked).

| Item (source) | Status |
|---|---|
| Honesty line every tab (UAR B.1, VA amendment 7) | done (G-HON in all 12 `metrics.ids`) |
| Presence panel + hindcast line + weights label (PES §6, VA amendment 5, D7) | done |
| C7 regime band on COMMAND | done |
| C2 exception bar · C4 row spark · C6 GROUPS card | done |
| In-play merged into Presence; window sub-row | done |
| Buy-now chips killed unless ACT (VA amendment 3) | done on COMMAND; drawer Unverified → check in §13 done-test |
| AI-pending bar (UAR drawer) | done (`hideWhenPending`) |
| B1 MARKET index chart / LAB plots empty | done (both draw in w7); brake axis → §12 #3 |
| Data-blue outside ACT (VA amendment 1) | Likely done (`metrics.blue` = chrome only); captions + MAP dots → X5 |
| B2 one breadth number · amendment 4 one date | in this plan (X2, X3) |
| D1 own-normal words · D2 exception-only chips | in this plan (K3/K4 hovers, IPO #5) |
| D3 stack, don't gate · D6 assert call | done (presence) |
| D4 weight fit · D5 decay | in this plan (F7, DPC 7) |
| UAR B.3 copy generator, no bare z | in this plan (K kit) |
| C1 heat strip · C5 vs-normal row (drawer) | C1 marks in plan; replacing old rows = owner OK (N22, N23) |
| C3 exception-lit treemap | in this plan (MAP #1); replacing the board/cards/Reactor = owner OK (N4, N8, N10) |
| COMMAND legacy line, captions, gauge | done on COMMAND |
| TODAY clock copy · KPI strip · emerging cards | owner OK (N2, N3, N4); words fixed in plan |
| RADAR developer text · seismograph ring | in this plan |
| RADAR lifecycle board → drawer | owner OK (N10) |
| RRG (UX v2 F7) | in this plan (F8) |
| MARKET legacy line · duplicate regime box | in plan (hover) · owner OK (N1) |
| MAP KPI strip · Reactor → LAB · industries rising → drawer | owner OK (N7, N8, N9) |
| FLOW lit rule + count fix | in this plan |
| SETUPS ACT NOW · scorecard-first order | in this plan |
| SETUPS cards only if scorecard ≥ 0 · scatters → LAB · one screen | owner OK (N15, N16, N17) |
| EP confirm line in hero · holder FLASH | in this plan |
| EP one list | owner OK (N11) |
| IPO one sentence | in this plan |
| IPO card list kill · stat boxes | owner OK (N13, N14) |
| Drawer long title · one date · Break/Bid | in this plan |
| Drawer gate cards, floors, shares, triangle row, PES §6 chip row + sas10 table | owner OK (N19–N24) |
| LAB keep all + honesty | done |

## Risks

- **`decisions.json` is STALE** (session 30-Oct, built from 28-Oct inputs; 6 stale sources). K1 words will carry an amber line until RB_OPS fixes the nightly order. Shown honestly, they look worse before they look better.
- **`structure.json` is absent:** F3 waits on EGE_W3. 26 untested detectors could over-fire; the `tooLoose` review is the gate, or rows fill with noise words.
- **One chip per row** (row anatomy ≤ 6 parts): engine detail mostly lives in hover. If the owner wants more on the face, that is his call, not a default.
- **Count mismatches** (38 vs 29 unusual, 4 vs 6 near buy, 5 vs 16 coils, 86 vs 84 themes) are read from w7 text; their root causes are `Likely:`, not traced in code.
- **LAB brake ledger:** 40 of 40 at exactly −1.0R may be a ledger artefact (Unverified).
- **No drawer capture in w7**, so §13 is planned from code (`EdgeDrawer.tsx`), not from a screenshot.
- **Not run:** app, DOM counts, replays. This is a plan.

# SatMaps datapoint inventory (for the UX overhaul)

Date: 2026-11-08 · Scope: the 11 nav screens (TONIGHT, MARKET, TODAY, MAP, RADAR, COMMAND, FLOW, EP, IPO, SETUPS, LAB, plus HOLDINGS as a TONIGHT step) and the shared chrome. Inventory only: no redesign, no removals.
Source: `web/src` read in this pass (screen files read in full; shared helpers read where a screen depends on them). Payload sizes: `web/public/data`. Reference captures (`design/screens/snapshot_2026-11-08/`) were NOT visually checked in this pass; the on-screen labels below are taken from the JSX and string constants, so a few strings may differ in CSS-transformed caps.

## Section 0. Counts per screen

Counts are computed from the tables below (script over the rows, `datapoint rows` = table rows with an id). Tags (jargon / duplicate / toggle / legacy / NEW-CLASSIC) were assigned by reading each row, so treat them as approximate, not audited. Rows that point to an unresolved component (the "Unresolved components" list at the end of the file) are counted only at their wrapper level.

| screen | datapoint rows | jargon-tagged | duplicate-tagged | toggles / selects (approx) | legacy / v1 / frozen / CLASSIC (approx) | NEW-CLASSIC rows |
|---|---|---|---|---|---|---|
| 1 TONIGHT (incl. HOLDINGS) | 61 | 43 | 31 | 2 | 5 | 2 |
| 2 MARKET | 76 | 64 | 48 | 7 | 6 | 6 |
| 3 TODAY | 68 | 52 | 51 | 13 | 15 | 15 |
| 4 MAP | 41 | 28 | 26 | 10 | 5 | 6 |
| 5 RADAR | 34 | 30 | 19 | 2 | 1 | 3 |
| 6 COMMAND | 26 | 23 | 17 | 0 | 1 | 1 |
| 7 FLOW | 18 | 13 | 8 | 4 | 6 | 7 |
| 8 EP | 37 | 31 | 25 | 7 | 4 | 5 |
| 9 IPO | 41 | 33 | 30 | 11 | 0 | 4 |
| 10 SETUPS | 26 | 21 | 21 | 4 | 5 | 5 |
| 11 LAB | 37 | 27 | 22 | 0 | 4 | 2 |
| 12 Shared chrome | 15 | 11 | 9 | 2 | 3 | 1 |
| TOTAL | 480 | 376 | 307 | 62 | 55 | 57 |

Panel counts: each screen has these panels (from the JSX): TONIGHT 5 steps + spine + footer + engine line; MARKET hero, engine block, Nifty chart, 8 breadth charts + 6 KPI tiles (LAB), 4 sector/theme panels (LAB), FLOW panel, footer; TODAY stat row, toolbar, emerging strip, top groups, all-groups list, rail, 2 drawers; MAP stat row, toolbar, treemap, rail (4 panels), value table, 2 drawers; RADAR seismograph, micro/illiquid list, lifecycle, RRG, treemap, group detail; COMMAND band, UNUSUAL BUYING, STRONG STOCKS THAT DIPPED, other setups, groups, drawer; FLOW toolbar, coil map or ladder or scatter (+table), drawer none; EP hero, ladder, toolbar, list, 2 right tiles, drawer, learn; IPO hero, toolbar, board, 3 right tiles, ladder, drawer, learn; SETUPS banner, 8 chart/card panels, all-setups drawer, names drawer; LAB 8 sections + doors.

Top three screens by jargon-tagged rows (approximate): 1) MARKET (64 of 76 rows carry a jargon phrase: "Legacy call", "calmK", "percentile", "4% up", "T2108", "XP / McClellan / A/D river" in the learn text, "router state", "ratio 5d · 10d"), 2) TODAY (52 of 68: "money-weighted", "REACTOR", "ADR", "Legacy market checks", "Legacy (v1)", "Focus Zone", "EDGE ENGINE / CHECK GATES"), 3) TONIGHT (43 of 61: "EXPERIMENTAL", "PROMISING", "dip-buy", "legacy dip-buy", "router", "phase", "SELL_OFF / BOUNCE / RECOVERING", "R81" as a visible router-test label on MARKET).
Owner-named examples, checked by grep in the source (JSX or string constants, not payload text):
- "R81": on screen in the MARKET router test label "21-session cycle (R81) on" (lib/polyEngine.ts:352) and in the exit line via EXIT_CLOSE_WORDS (lib/polyEngine.ts:403, used by TONIGHT HoldingsBody and PeLinks exit line).
- "D60 drift": on screen in the EP and IPO outcome ladders (components/outcomes/OutcomeHorizonLadder.tsx, horizon labels; epLadderAdapter.ts:20 sets drift_horizon "D60").
- "NOT YET PROVEN": badge in OutcomeHorizonLadder.tsx:67 (EP and IPO ladders); also LAB "Not yet proven" rung (LabScreen.tsx:137) and the HonestyLine "not yet proven" producing word.
- "PROMISING-IN-STATE" and "(chop)": decision-strip evidence vocabulary (DecisionStrip.tsx:53-54, 95-97; live values come from decision_strip.json). Seen on screen only through payload values; the test fixture in views/tonight/decisionStrip.test.tsx shows the expected rendering.
- "chop" / "expansion": stateWord() in DecisionStrip.tsx:53-54 and EdgeDrawer/PhaseNote words.
- "router": on-screen on TONIGHT, MARKET, TODAY, MAP, COMMAND, EP, IPO (market_state.json router head/tests).
- "LEGACY": on screen as "Legacy dip-buy", "Legacy call", "Legacy market checks", "Legacy (v1)", "Legacy pooled study context", "legacy verdict" (about 15 distinct strings).
- "n 183": NOT found in the screen code (any sample-size text comes from payload values).
- ".json": on screen as file captions (HonestyLine "(setups.json)", LAB "design/data/feature_registry.json", "web/tools/decision_strip.py" help text, TODAY "Run node web/tools/export_today_slice.cjs").
Dup/jargon tagging method note: "duplicate of" lists the first other row (any screen) that renders the same underlying value; the duplicate is also on the same screen in several cases (e.g. the breadth number is rendered by TONIGHT, MARKET, TODAY, MAP, COMMAND).

Key cross-screen duplicates (one datapoint, many renders):
- breadth number "N in 100 above 50-day" = setups.json regime.breadthPct: TN.W.gauge, MK.hero.gauge, MK.hero.breadth.line, MK.kpi.a50, TD.stat.above50, MP.stat.above50, CM.band.breadth, RD (none), LB (none).
- market state head and router sentence = market_state.json: TN.ans.weather, TN.engine.line, MK.hero.head, MK.hero.sentence, TD.stat.regime, MP.stat.regime, CM.band (EngineStateLine), IP.ladder (router state), EP.outcome (router state).
- "UNUSUAL" list = presence.json top rows (PRESENT + IGNITED): TN.U.rows and CM (PresenceWheel); count "N unusual": TN.spine.unusual.answer, TN.ans.unusual, CM header.
- verdict words (ATTACK / SELECTIVE / DEFENSIVE / STAND ASIDE, from monitor.json verdict): MK.hero.why.verdict, TD.legacy.checks, MP (none), SU.banner.verdict, MarketLine.
- honesty line (HonestyLine.tsx) on all 11 screens with per-screen "what / do" text.
- EngineStateLine / teacher switchboard: TN.W.engine, MK.eng.switch, LB.eng.sheets, CM.band (state line).
- Stock drawer (EdgeStockDrawer) rendered from TODAY, MARKET, MAP, COMMAND, IPO, SETUPS, EP (EP has its own EpPanel).

## Section 1-11. Per-screen tables

Column key: id (screen.panel.item) | label on screen | source (file + key, or derived) | visual today | jargon phrase | duplicate of | file:line. Files are under `C:\Users\satta\Downloads\koreanguy\SatMaps\web\src\` unless absolute.



## 1. TONIGHT (#tonight) and HOLDINGS (#holdings)

Component: `views/tonight/TonightScreen.tsx` (shell, 61 lines) renders `TonightView.tsx` (presentation, 275 lines). HOLDINGS = same component with `initialStep="holdings"` (App.tsx:67). Masthead, HonestyLine, EngineStateLineLive are mounted by TonightScreen.tsx:55-56. Step bodies: WeatherBody (TonightView.tsx:92), UnusualBody (:116), ListBody (:142), HoldingsBody (:164), DoneBody (:205). Spine + panel shell: TonightView.tsx:241-270.

Payload files read on this screen: `presence.json` (usePresence, lib/presence.ts:34-43), `setups.json` (RegimeClock.tsx:34: `regime`, `snipes.brake`, `snipes.sizeMultiplier`, `ledgerSummary`), `snipe_ledger_summary.json` (RegimeClock.tsx:35 and TonightScreen.tsx:30 `brake`), `positions_copilot.json` (TonightScreen.tsx:30), `decision_strip.json` (DecisionStrip.tsx:117), `market_state.json` (TonightView.tsx:81,220; PeLinks.tsx:90), `teachers.json` (PeLinks.tsx:98), `exit_versions.json` (PeLinks.tsx:172), `structure.json` (chips.ts:17 via useStructure), `freshness.json` (Freshness.tsx:19), `decisions.json` (useDecisions / lib/decisions.ts, DR rows), localStorage `satmaps.tonight.done`, `satmaps.tonight.log`, `satmaps.seen.tonight`, and the pinned-symbol list (lib/mylist.ts).

### 1.1 Spine (left column, all five step answers always visible)

| id | label on screen | source | visual today | jargon phrase | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TN.spine.kicker | "ROUTINE" | static | caps label | - | - | TonightView.tsx:244 |
| TN.spine.weather.title | "1 Weather" (STEP_LABEL) | static (lib/tonight.ts:16) | step button | - | - | TonightView.tsx:250 |
| TN.spine.weather.answer | first sentence of weather answer, e.g. "STRIKE, day 2 after the sell-off." / "Normal market. No sell-off in the last 10 days." | market_state.json router head (marketHead) else setups.json regime.state/daysSinceFlush/breadthPct via weatherAnswer (lib/tonight.ts:41) | text | "STRIKE", "FLUSH", "RECOVERING", "sell-off" (face() glossary) | TN.ans.weather, MK.hero.head, TD/MP/CMD top-band state | TonightView.tsx:231,251 |
| TN.spine.unusual.answer | "N unusual · M ready" | presence.json rows (PRESENT+IGNITED count = unusualCount, lib/presence.ts:64) + rows with act flag | text | "unusual", "ready" | CMD unusual count (same unusualCount) | TonightView.tsx:231 |
| TN.spine.mylist.answer | "N pinned" | localStorage pins (lib/mylist.ts usePins) | text | - | - | TonightView.tsx:232 |
| TN.spine.holdings.answer | "N held" / "none on file" / "did not run" / "loading" | positions_copilot.json positions.length | text | - | TN.ans.holdings | TonightView.tsx:232 |
| TN.spine.done.mark | "✓ Done" with ✓/○/now marker | derived (SpineState) | marker | - | - | TonightView.tsx:246-250 |
| TN.count.trades | "trades today X / Y" (warn colour when count >= cap) | positions_copilot.json guardrails.trade_caps.today.count / .cap; freshness check guardrails.asof | text | "trade log not read" when stale | - | TonightView.tsx:255-256 |

### 1.2 Panel header and answer line (all steps)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TN.head.title | step title: "WHAT IS THE WEATHER", "WHO HAD BIG BUYERS TODAY", "MY LIST", "HOLDINGS", "DONE" (+ "1"-"4" circled glyph) | static STEP_TITLE (lib/tonight.ts:15) | h2 | "WHO HAD BIG BUYERS" | - | TonightView.tsx:260 |
| TN.head.of | "Step N of 4" / "Finished" | static | caption | - | - | TonightView.tsx:260 |
| TN.ans (weather) | answer sentence: "STRIKE, day N after the sell-off. Most stocks are still weak." / "FLUSH. Wait for the close: no new buys today." / "RECOVERING, day N after the sell-off. Be selective." / "Normal market..." / "Weather not read tonight." Market-head variant from market_state.json overrides it | market_state.json (marketHead, polyEngine) else setups.json regime (weatherAnswer lib/tonight.ts:41) | sentence | "STRIKE", "FLUSH", "RECOVERING", "sell-off" | TN.spine.weather.answer, MK.hero.head | TonightView.tsx:221,262 |
| TN.ans (unusual) | "N names had unusual buying. M is/are ready to buy." / "None is a buy yet." / "Quiet day: nothing unusual. Done in one step." | presence.json rows (unusualAnswer lib/tonight.ts:148) | sentence | "unusual buying" | TN.spine.unusual.answer | TonightView.tsx:223 |
| TN.ans (mylist) | "N names to watch, M orders for tomorrow." / "Nothing pinned. Press p on any row." | pins + DR/presence (pinModel) | sentence | "orders" | TN.orders | TonightView.tsx:225 |
| TN.ans (holdings) | "N held, M to exit." / "You hold nothing on file." / "Loading positions." / "Holdings step did not run." | positions_copilot.json summary.exitToday length, positions length | sentence | "exit" | TN.spine.holdings | TonightView.tsx:227 |
| TN.ans (done) | "Done for tonight. N names to watch, M orders." | pins + pinModel | sentence | - | TN.done.line | TonightView.tsx:228 |
| TN.footer.keys | "p pin · Enter open · n next · ? keys" | static | footer text | "p pin" | - | TonightView.tsx:269 |
| TN.footer.next | button "[ NEXT → UNUSUAL ]" / "[ NEXT → MY LIST ]" / "[ NEXT → HOLDINGS ]" / "[ NEXT → DONE ]" / "[ AGAIN → WEATHER ]" | static NEXT_LABEL (lib/tonight.ts:17) | button | "NEXT →" arrows | - | TonightView.tsx:269 |

### 1.3 Step 1 WEATHER (WeatherBody, TonightView.tsx:92-113)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TN.W.gauge | Breadth dial with big number "N" (0-100) and tick labels 40 / 60; aria "N in 100 stocks rising" | setups.json regime.breadthPct (RegimeClock useRegimeEngine) rounded (breadthInt) | SVG gauge with needle (sweep animation when new session) | "breadth" | MK.hero.breadth (same breadthPct), CMD top band, TD, MP | TonightView.tsx:53-65 (BreadthGauge), :98-99 |
| TN.W.gauge.none | "Breadth reading unavailable · size guidance unavailable." | - | status line | "size guidance" | - | TonightView.tsx:99 |
| TN.W.breadthLine | "N in 100 rising: weak (strong is 60+)" (words: weak/mixed/strong from glossary breadthWord) | breadthPct via breadthLine (lib/tonight.ts:69) | sentence, hover gHover("breadth.weak") | "rising", "weak" | TN.W.gauge (same number) | TonightView.tsx:101 |
| TN.W.phase.strip | Phase row: SELL_OFF / BOUNCE / RECOVERING / NORMAL words with "●" on today's phase; title = "Older label" phase (FLUSH/STRIKE/RECOVERY/NORMAL face) | market_state.json phase sequence (phaseSequence polyEngine) ; fallback text "Router phase history unavailable" | ordered list of words | "SELL_OFF", "BOUNCE", "RECOVERING", "router" (fallback text), "Older label" | TN.W.phase.hist (same phase) , MK.hero.regime | TonightView.tsx:79-89 |
| TN.W.legacy.label | "Legacy dip-buy timeline · inferred from last flush" | static text | caption | "Legacy dip-buy", "inferred from last flush" | MK WEATHER caption (MarketLite-only) | TonightView.tsx:103 |
| TN.W.phase.hist | 10 ticks, last 10 sessions; tall = SELL_OFF(26px), BOUNCE(19), RECOVERING(12), NORMAL(5); hatched = not read; caption "last 10 sessions"; hover lists each date and phase | freshness.json sessions (F.sessions) + setups.json regime.lastFlush (phaseHistory lib/tonight.ts:54) | bar ticks (SVG) | "tall = sell-off" | MK WEATHER hist (MarketLite), TN.W.phase.strip | TonightView.tsx:67-78, :104 |
| TN.W.brake | Size line, e.g. "Size: full / half / ... " from sizeWords face; hover = brake.reason or "Size brake: the last resolved dip-buys decide the size." | setups.json snipes.sizeMultiplier and brake (lib/regimeSay sizeWords via brakeFace lib/tonight.ts:64); fallback snipe_ledger_summary.json brake | text, hover | "size brake", "dip-buys", "sizeMultiplier" (hover only) | MK.size (MarketLite brake line), CMD top band, LAB brake | TonightView.tsx:107 |
| TN.W.tonight | "Tonight: only names with unusual buying are worth a look." | static | sentence | - | - | TonightView.tsx:108 |
| TN.W.engine | Block "ENGINE TONIGHT": one bar per teacher column (name, track bar, fired count), caption "setups fired tonight · EXPERIMENTAL · attention only"; links to #market?panel=state | teachers.json + market_state.json via switchboardModel (PeLinks.tsx:97-113) | count bars | "ENGINE", "EXPERIMENTAL", "attention only", teacher names | MK.switch (full switchboard), LAB setup sheets | PeLinks.tsx:97-113 |
| TN.W.decision | "Decision strip" section: sentence header (market read), numbers line, implication, "why ▸" details with lane evidence, "context" link; table LANE / TONIGHT / EVIDENCE / ACTION with rows per lane (tonight_count "N names", evidence_word + evidence_number (ADR/R) + state_used word "chop"/"expansion", action WATCH/BUY... + example symbol buttons); forward paper text | decision_strip.json: sentence.{header,numbers,implication}, state.*, lanes[].{label,tonight_count,examples,evidence_word,evidence_number,state_used,action,source,missing}, forward_paper.{text,...} (DecisionStrip.tsx:56-114) | sentence + 4-column table + expandable list | "chop", "expansion", "ADR", "R", evidence verdict words (UNTESTED / CONTRADICTED / PROMISING-IN-STATE per evidence_cells.json), "forward paper", "sentence.numbers" | TN.W.gauge (breadth), TN.ds.* duplicates lanes in TN.U and MK | DecisionStrip.tsx:56-114; TonightView.tsx:110 |
| TN.W.E1 | Calm E1 "Tonight's step did not run (setups.json)... Last good: <date>" (only if regime missing) | setups.json missing; lastGood = decisions.json lastGoodSession | calm line | "E1" code (hover only) | - | TonightView.tsx:94, lib/calm CalmState:15 |

### 1.4 Step 2 UNUSUAL (UnusualBody, TonightView.tsx:116-140)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TN.U.hind | Badge with state word, e.g. "EXPERIMENTAL" (or "SUPPORTED" in plain face) then hindcast sentence "Yesterday's list: X of Y moved big, Z fell[. Watch, don't chase.]" / "First night: no score yet." / "Yesterday's list was not saved (...)" | presence.json rows[0].mt (maturity via DR) and hindcast (hindFace lib/tonight.ts:74; hover from glossary hover(mt)); status, counts.PRESENCE_HIT / PRESENCE_FALSE, scored | badge + sentence (halftone fill when not SUPPORTED) | "EXPERIMENTAL", "moved big", "hindcast" (hover), "Watch, don't chase" | CMD hindcast line (hindcastLine), CMD TopBand | TonightView.tsx:126-128 |
| TN.U.E2 | Calm E2 stale "Showing <asOf>; latest trading day <expected>." | presence.json session vs freshness.json expected | calm amber line | - | every screen stale calm | TonightView.tsx:125 |
| TN.U.E3 | Calm E3 "Quiet: nothing crossed its usual today (checked X of Y)." | presence.json counts.eligible / counts.universe | calm line | - | - | TonightView.tsx:121 |
| TN.U.rows (x up to 5) | DecisionRow per top-5 PRESENT/IGNITED stock: name (symbol), reason (micro-tell word, or tier word "PRESENT"/"IGNITED n%" + catalyst "results out / results tomorrow / results Mon" / "BUILDING"), exception bar (10 cells; count "n" ), CALL word (Watch / Avoid for now / "big players were selling (distribution)" / DR lifecycle words incl. "Ready to buy"), risk word ("THIN" / "FAR" glossary), attention level, row hover | presence.json rows[] (s, tier, retPct, catalystKey, meetingDate, exceptions, exceptionCount, microTells, sequenceTags, dim_scores, veto, capacityNote, mdvtCr, stop/entry .note) + decisions.json DR (lifecycle_state, actionable, maturity) via callFor (lib/tonight.ts:118) | row list: rule, bold name, reason text, 10-cell bar, call pill, risk, chevron | "PRESENT", "IGNITED", "BUILDING", "NOISE", "THIN", "FAR", "micro-tell", "T1..T5", "late lift", "absorbed a washout", "distribution streak", "quiet coil", "pocket pivot", "ADR", "own-normal", "stacked" (hover), "mdv" | COMMAND rows (same presence rows), RADAR, EP? | TonightView.tsx:129-135; DecisionRow.tsx:36-55; lib/tonight.ts:130-147 |
| TN.U.row.hover | Hover (not visible): "SYM: plain sentence", "Micro-tell: ...", "Sequence: ...", each on-cell "name: words (raw z 1.23)", "N of 10 flags on today, each against the stock's own normal. Presence state TIER; lane PRESENCE; <maturity glossary>", and the buy-stop call tip with "reference only - tested: buy-stop above yesterday's high lost -0.07R avg (1,511 trades, last 12 months). Size 0." | presence.json rows[].plain, microTells, sequenceTags, parts, exceptions, lane, entry/stop, callOf tip (lib/presence.ts:135-145) | hover | "Size 0", "-0.07R", "1,511 trades", "ADR", "z" | - | lib/tonight.ts:137-144; lib/presence.ts:129-144 |
| TN.U.more | "+N more (COMMAND) · results due this week: W ▸" | presence.json rows (top count minus shown) and windowRows length | caption link | "COMMAND", "results due this week" | COMMAND list | TonightView.tsx:137; lib/tonight.ts:153 |
| TN.U.cells (exception bar) | 10 ticks (ink = flag on) with count n at end; aria "n of 10 flags on" | presence.json exceptions[] (excCells, EXC_ORDER: dvz, tz, ls, dcr, volumeZ, pocketPivot, retAdr, rs21, compression, coil) | 10-cell bar | "flags" | COMMAND row bar (same), LAB | TonightView.tsx:39-41 |

### 1.5 Step 3 MY LIST (ListBody, TonightView.tsx:142-160)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TN.L.sub | "What I'd do tomorrow · N of 5 pinned" | localStorage pins (max 5) | sub-heading | "What I'd do tomorrow" | - | TonightView.tsx:146 |
| TN.L.empty | "Nothing pinned. Press p on any row." | static | empty line | - | - | TonightView.tsx:148 |
| TN.L.row | Per pinned stock: name, reason ("Trigger above ₹<px>" from DR trigger.price or presence entry.level; or "Wait for a quiet day after results"), TonightRuler (svg: stop/entry/target glyphs, no numbers), call word (Watch / Ready to buy / Avoid...), risk ("wrong if < ₹<stop>" from DR plan.stop or presence stop.level; or "no wrong-if level"), attention, maturity hover, [unpin] button | pins + DR (trigger.price, plan.stop, lifecycle_state, actionable, maturity, stale) + presence rows (entry.level, stop.level, catalystKey, plain) via pinModel (lib/tonight.ts:160-170) | row (rule, name, reason, ruler svg, call pill, risk) + button | "trigger", "wrong-if", "stop", "₹", "reference only until the edge is proven" (hover), "EXPERIMENTAL" maturity word | TN.U.row (same stock if also in top 5), MK.kpi? none, DR | TonightView.tsx:149-155; lib/tonight.ts:160-170 |
| TN.L.unpin | "[unpin]" button per row | localStorage | button | "[unpin]" | - | TonightView.tsx:153 |
| TN.L.orders | "Orders to place tomorrow: N[ · nothing pinned is proven yet]" (tex-halftone) | derived from act flags | caption | "Orders to place tomorrow", "proven" | TN.ans (mylist/done) | TonightView.tsx:157; lib/tonight.ts:171-174 |

### 1.6 Step 4 HOLDINGS (HoldingsBody, TonightView.tsx:164-203; same component when opened via #holdings)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TN.H.E0 / E1 / E2 | Calm lines: loading positions_copilot.json / "Holdings step did not run" / stale "Showing <asOf>" | positions_copilot.json asof vs freshness expected | calm | - | - | TonightView.tsx:167-173 |
| TN.H.empty | "Add holdings: import a Zerodha CSV or log in to Dhan ▸ (how)" with disclosure showing pos.summary.message | positions_copilot.json summary.message | text + details | "Zerodha CSV", "Dhan", "(how)" | - | TonightView.tsx:176 |
| TN.H.row.symbol / name | Symbol as bold name (positions[].symbol or .s) | positions_copilot.json positions[].symbol | row name | - | - | TonightView.tsx:182,187 |
| TN.H.row.reason | "fell with the market" / "small holders shaken out" / "big players selling" / "mixed cause" / "no fall to explain" + exit suffix (structure.json-derived exitSuffix, lib/chips.ts) | positions_copilot.json positions[].damage.label; structure.json via exitSuffix | row reason | "small holders shaken out", "big players selling", "damage" (hover) | - | TonightView.tsx:163,187 |
| TN.H.row.gap bar | thin bar: width = min(100, gap*5) %; title "x.x% above the stop" | positions_copilot.json levels.catastrophic.level or levels.trading_stop vs trade.close (derived gap %) | bar | "stop" | TN.H.row.risk | TonightView.tsx:183,188 |
| TN.H.row.call | call word: "HOLD" / "TRIM" / "EXIT" (glossary face) | positions_copilot.json decision.state or decision.action (HOLD_WORD) | pill (callKind) | "EXIT", "TRIM", "TAKE_PROFIT" (mapped) | - | TonightView.tsx:162,182,189 |
| TN.H.row.risk | "stop N% away" | derived gap | risk word | "stop" | TN.H.row.gap | TonightView.tsx:189 |
| TN.H.row.hover | decision.headline (plain) | positions_copilot.json decision.headline | hover | - | - | TonightView.tsx:189 |
| TN.H.row.attention | attention level 3 for EXIT rows | derived | flash rule | - | - | TonightView.tsx:189 |
| TN.H.exit line | ExitPlanLineLive: "Exit ... " sentence (today's exit branch in plain words), hover other branch and legacy rule | exit_versions.json (exitPlanModel lib/polyEngine) using exit_policy.router_state and exit_policy.version | text, pe-exit | "router", "legacy rule", "poly_default", "exit branch" | - | PeLinks.tsx:163-175; TonightView.tsx:191 |
| TN.H.exit primary | exit_policy.primary text (exit rule sentence); hover exit_policy.hover | positions_copilot.json exit_policy.primary/hover | pe-exit text | - | - | TonightView.tsx:192 |
| TN.H.exit calm | "Exit plan not built yet (exit_policy missing in positions_copilot.json)." | - | calm | "exit_policy" | - | TonightView.tsx:192 |
| TN.H.size | Sizing cell: SizingCellView text ("N sh · bound by <binding>") with survival-ladder hover; calm "Sizing not built yet: this position has no size field in positions_copilot.json." | positions_copilot.json positions[].size (sizeNoteFor lib/polyEngine) | text + hover ladder | "bound by", "sh", "ADTV", "survival ladder" (hover) , "size field" | MK/Setups sizing cell | PeLinks.tsx:178-186; TonightView.tsx:193 |
| TN.H.entry-vs-router | "Entered in <entry_state> · now <router_state>[ → tighter exit applies]" | positions_copilot.json entry_state + exit_policy.router_state | text | "EXPANDING", "CHOPPY", "tighter exit" | - | TonightView.tsx:194 |
| TN.H.fo | "F&O ban: not served yet" (title: design/data/feeds/fo_ban.jsonl, ops agent) | static | caption | "F&O ban", "ops agent" | - | TonightView.tsx:200 |

### 1.7 Step 5 DONE (DoneBody, TonightView.tsx:205-213)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TN.D.line | "N names to watch, M orders. Next review tomorrow after 19:00." | pins + pinModel | sentence | "19:00" | TN.ans.done | TonightView.tsx:209 |
| TN.D.strip | "finished evenings: " + 20 dot cells (● done / ○ not) for the last 20 weekdays (labels = date on hover) | localStorage satmaps.tonight.done; freshness expected date | dot strip | "finished evenings" | - | TonightView.tsx:210; lib/tonight.ts:189-194 |

### 1.8 Chrome on this screen (rendered by TonightScreen / TonightView)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TN.hon | HonestyLine: "What: tonight's routine · Do: 4 steps, ~10 min · Producing: yes / stale since <d> / not yet proven / failed · N names (presence.json)· built HH:MM D Mon · older inputs: ..." (holdings variant "What: what I hold · Do: hold, trim or exit") | HonestyLine.tsx:47 with SCREEN_FILES.tonight: presence.json (primary), setups.json, positions_copilot.json, snipe_ledger_summary.json (lib/honesty.ts:67) ; decision record note from decisions.json | status line | "Producing", "decision record: degraded/stale/not built", "older inputs" | CH.hon (same component on every screen) | TonightScreen.tsx:56; HonestyLine.tsx:31-45 |
| TN.engine.line | "EngineStateLineLive": bold state head + sub-line from market_state.json router + teachers.json (engineStateModel), link to #market?panel=state; or calm "Market state not built yet" | market_state.json, teachers.json | link line | "router", "setup switches" | MK.hero.head, MK.engine | TonightScreen.tsx:55; PeLinks.tsx:11-21,221 |
| TN.mast.* | Masthead (nav + G-DATE + theme toggle) | see CH section | - | - | CH | TonightScreen.tsx:55 |
| TN.overlay | StockOverlay (opened on Enter / symbol click) | today_slice.json (StockOverlay.tsx:10) | drawer | - | TD / MP stock drawer | TonightScreen.tsx:58 |

### 1.9 Summary Tonight (counts computed in section 0)
Panels: 5 steps + spine + footer + engine line + honesty line. Toggles: none (step buttons). Legacy blocks: "Legacy dip-buy timeline" (TN.W.legacy.label), "Legacy dip-buy model" wording in brake, hover-only "legacy verdict" (RegimeClock not on this screen). NEW/CLASSIC: none on TONIGHT itself.
## 2. MARKET (#market)

Routed: App.tsx:74 -> `views/market/MarketScreen.tsx` (341 lines). Children mounted: `FlowPanel.tsx` (86, first in scroll), `MarketHero.tsx` (HealthGauge, DayStrip, plainTile, vsNormal), `BreadthRiver.tsx` (230, BreadthRiverSwitch NEW/CLASSIC), `SectorHeatView.tsx` (39), `SectorStrip` (same file), `MarketEngineBlock` (components/pe/PeLinks.tsx:229), lieflat `ChartCard`/`F2HairlineLine`/`F10DotHeat`/`F5TickRows`/`F11TickGauge`/`L3BarcodeLollipop`, `GroupConstellationPanel` (views/radar/GroupConstellation.tsx) inside SectorHeatView NEW, `EdgeStockDrawer`/`EdgeThemeDrawer` (today/edge/EdgeDrawer), `HonestyLine`, `Masthead`.

Orphans (no importer found, so not on any screen): `views/market/MarketLite.tsx` (declutter variant of MARKET+TODAY, 62 lines) and `MarketStat` in `MarketLine.tsx` (39-40). `MarketLine` (MarketLine.tsx:13) is used only inside TODAY's "Legacy market checks" details (TodayScreen.tsx:476).

Payloads: `monitor.json` (MarketScreen.tsx:87; MarketLine.tsx:10), `today_slice.json` (MarketScreen.tsx:88), `market_state.json` (usePeDoc, MarketScreen.tsx:80), `setups.json` regime + `snipe_ledger_summary.json` (useRegimeEngine, MarketScreen.tsx:92), `flow_panel.json` (FlowPanel.tsx:45), `monitor_days/<date>.json` (NamesDrawer, MarketScreen.tsx:301), `teachers.json` (MarketEngineBlock), `freshness.json`, `decisions.json`, `presence.json` (none directly on MARKET).

### 2.0 Hero band (`section.mk-banner.mk-hero`, MarketScreen.tsx:118-134)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MK.hero.gauge | Tick gauge: big centre number "N" + caption "IN 100"; title "N in 100 stocks are in an uptrend"; sub "one tick = one percent · hollow bead = 5 sessions ago (M)"; marks WEAK 20 / MIXED 50 / STRONG 80, plus 40 and 60 ticks | value = regime.breadthPct (setups.json) else monitor.hist.a50 last; ghost = hist.a50 6 sessions back (MarketScreen.tsx:111) | F11 tick gauge (lieflat) | "uptrend", "WEAK / MIXED / STRONG", "hollow bead" | TN.W.gauge, CMD breadth, TD breadth, MP breadth (same breadthPct) | MarketHero.tsx:27-36; MarketScreen.tsx:120 |
| MK.hero.gauge.typical | hover: "N = usual on a wider stock list" (typical = bands.a50.p50) | monitor.json bands.a50.p50 | hover | "usual on a wider stock list" | - | MarketHero.tsx:33; MarketScreen.tsx:111 |
| MK.hero.gauge.none | "Market health is not measured." | - | text | - | - | MarketHero.tsx:28 |
| MK.hero.daystrip | 60-session lollipop strip; title "N of the last 60 sessions had more risers than fallers"; sub "one lollipop = one session · above the line = more stocks rose, below = more fell · ink = today"; each day hover "date: a rose, b fell (net %)" ; caption "<from d> to <to d>" | monitor.json hist.d, hist.adv, hist.dec (last 60) | L3 barcode lollipop | "net" , "ink = today" | MK.table.adv (30-day table), MK.ad10 | MarketHero.tsx:39-53; MarketScreen.tsx:121 |
| MK.hero.head | Headline h2: current market-state head (e.g. "Good time to buy...") or "Market state not built yet" ; hover "Older headline: <HEADLINE.head>. Legacy breadth verdict: <verdict> (k of 4 checks pass). <V_PLAIN>" | market_state.json via engineStateModel(...).head (MarketScreen.tsx:109,124); fallback old HEADLINE map by monitor.verdict.verdict (MarketHero.tsx:18-23) | h2 | "Legacy breadth verdict", "checks pass", "Older headline" | TN.ans.weather, CH.mast | MarketScreen.tsx:124 |
| MK.hero.sentence | "To-do" line: routerSentence(market_state.json) or older HEADLINE todo ("Buy the strongest breakouts at normal size.") ; hover "Older call: ..." | market_state.json routerSentence / HEADLINE.todo | sentence | "Older call" | TN.W.decision.sentence | MarketScreen.tsx:125 |
| MK.hero.breadth.line | "Breadth: [only] N in 100 stocks are in an uptrend." (bold number, "only " prefix when < 40); hover "N = usual on a wider stock list" | a50Now = regime.breadthPct else monitor hist.a50 last | inline sentence | "uptrend" | MK.hero.gauge (same number) | MarketScreen.tsx:125 |
| MK.hero.why | disclosure "Why this call, and what changed" | - | details | - | - | MarketScreen.tsx:126 |
| MK.hero.why.checks | Four check lamps, one per monitor.verdict.inputs (label; ✓ or ✗; hover val) | monitor.json verdict.inputs[].{k,label,ok,val} | 4 lamps | check names (see items below) | MK.learn.verdict, MK.hero.why.verdict | MarketScreen.tsx:127 |
| MK.hero.why.verdict | "Legacy call: <VERDICT> since <since> (<sessions> sessions). It changes only after <calmK> sessions in a row · <flipsPerYear> changes a year since 2016[ · today's checks alone: <raw>]" | monitor.json verdict.{verdict,since,sessions,calmK,flipsPerYear,raw} | sentence | "Legacy call", "calmK" (shown as number), "flips a year", "raw checks" | MK.hero.head (verdict word) , MK.learn | MarketScreen.tsx:128 |
| MK.hero.changed | Up to 3 bullet lines of changed items | monitor.json changed[0..2] | list | - | - | MarketScreen.tsx:129 |
| MK.toggle.table | Toggle "30-DAY TABLE ▾/▸" | local state | toggle | "30-DAY TABLE" | MK.table | MarketScreen.tsx:131 |
| MK.toggle.learn | Toggle "LEARN ▸" (opens Learn drawer) | local | toggle | "LEARN" | MK.learn | MarketScreen.tsx:131 |
| MK.hero.regime | Box "MARKET STATE": "day N after the flush" (or "days since flush not read"); hover "older label: <regime.label or state>" | market_state.json days_since_flush.value | box | "day N after the flush", "flush", "older label" | TN.W.phase (same), CMD TopBand state, MP state | MarketScreen.tsx:133 |

### 2.1 Engine block (MarketEngineBlock, components/pe/PeLinks.tsx:229-249) - "Which setups are on today?"

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MK.eng.head | "Which setups are on today?" + "EXPERIMENTAL · attention only" | static | h2 | "EXPERIMENTAL", "attention only" | TN.W.engine, LAB engine block | PeLinks.tsx:242 |
| MK.eng.tests | Router tests list: each test ✓ / ✗ / – with label and word (RouterTestsView) | market_state.json tests (engineStateModel tests[]) | list | router test names (in market_state.json) | CMD top band | PeLinks.tsx:24-34,243 |
| MK.eng.strip | PeStateStripView: phase strip of market_state states | market_state.json (PeEngine.tsx PeStateStripView) | ordered strip | router states | TN.W.phase.strip | PeLinks.tsx:244; PeEngine.tsx |
| MK.eng.switch | Switchboard: one column per teacher (name, "N on · M fired"), cells per setup (words, track bar with fired count, "· K if EXPANDING" when off); hover highlights matching groups below; click -> COMMAND with ?eng= | teachers.json (teachers[*].setups, fired counts) + market_state.json (switchboardModel) | bars grid | teacher names, setup words, "EXPANDING", "PROVISIONAL" (dotted), "off today (need ...)" | TN.W.engine (compact), LAB setup sheets | PeLinks.tsx:36-79,245 |
| MK.eng.hint | "Hover a setup to highlight matching groups below." + button "Open group chart" | static | caption/button | - | - | PeLinks.tsx:246 |
| MK.eng.shared | "Shared: ..." and bar-scale note "Bar length uses one shared scale ... Solid = ON ... striped = OFF; dotted border = provisional." | teachers.json shared | notes | "dotted border", "provisional" | - | PeLinks.tsx:74-75 |

### 2.2 Range and chart controls

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MK.chart.label | "CHARTS" with title "<first date> to <last date>" | monitor.json hist.d[0] and last | caption | - | - | MarketScreen.tsx:139 |
| MK.chart.howto | "how to read" disclosure: "Grey band = the usual range (10th to 90th percentile since 2016). The crosshair is shared across charts. Drag inside a chart to zoom all of them." | static | details | "10th to 90th percentile", "crosshair" | - | MarketScreen.tsx:139 |
| MK.chart.range | Segmented range 3M / 6M / 1Y / 3Y / ALL (63 / 126 / 252 / 756 / all sessions) | local state | segmented control | - | - | MarketScreen.tsx:140 |

### 2.3 Panel 1: the Nifty chart (MarketScreen.tsx:143-145, Nifty500Chart 221-238)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MK.p1.title | "The Nifty 500 is in an uptrend" / "is not in an uptrend" (from verdict input k=index) | monitor.json verdict.inputs (index).ok | panel head (number 1) | "uptrend" | - | MarketScreen.tsx:144 |
| MK.p1.key.n500 | "Nifty 500 N" (last close, 0 dp) | monitor.json hist.n500 last | key chip | - | MK.p1.chart title | MarketScreen.tsx:144 |
| MK.p1.key.sc250 | "Smallcap 250 N" | monitor.json hist.sc250 last | key chip | - | - | MarketScreen.tsx:144 |
| MK.p1.chart.title | Chart title: "Over this range the Nifty 500 is ▲ +x.x% and the Smallcap 250 is ▼ −y.y%" | hist.n500 / hist.sc250 rebased to start of range | ChartCard title | - | MK.p1.key.* | MarketScreen.tsx:232 |
| MK.p1.chart.sub | sub: "both lines start at 100 on <date> · ▲ strong buying day · ● buying confirmed · ▼ heavy selling day · <d0> to <dN>" | derived + hist.events | caption | "buying confirmed", "heavy selling day", "strong buying day" | MK.breadth.events (same events) | MarketScreen.tsx:232 |
| MK.p1.chart.lines | Two hairline lines rebased to 100 (Nifty 500 hero, Smallcap 250), y labels +x% / −y%, raw values in hover | hist.n500, hist.sc250 | F2 hairline line | "rebased to 100" | - | MarketScreen.tsx:233-235 |
| MK.p1.events | Event markers: ▲ "strong buying day (4% breadth thrust)"; ● "buying confirmed (follow-through day)"; ▼ "heavy selling day (distribution)" | monitor.json events.log[] (t = THRUST / FTD / DIST, d) via hist.events | markers | "4% breadth thrust", "follow-through day", "distribution" | MK.breadth.table tags, MK.learn | MarketScreen.tsx:225-226 |
| MK.p1.flush band | Shaded band labelled "FLUSH → STRIKE" over the 3 sessions starting at last flush (only in FLUSH/STRIKE/RECOVERY) | setups.json regime.lastFlush (via useRegimeEngine) | band | "FLUSH", "STRIKE" | TN.W.phase.strip | MarketScreen.tsx:227,233 |

### 2.4 Breadth details (LAB) `details.mk-lab` (MarketScreen.tsx:146-159)

Wrapped by BreadthRiverSwitch: NEW = river (2.5), CLASSIC = everything below.

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MK.lab.summary | "Breadth details (LAB)" summary; title "Six numbers and five breadth charts, for when you want the evidence" | static | summary | "LAB" | - | MarketScreen.tsx:147 |
| MK.kpi.a50 | Key tile "Stocks in a short-term uptrend": big number N (regime.breadthPct), unit (none), position bar weak..strong (dot at pct: <35 weak, >65 strong), spark of 120 sessions (values hist.a50), line "N in 100: weak/about normal/strong" | setups.json regime.breadthPct overrides monitor kpis.a50 (MarketScreen.tsx:149) | number + sparkline + track | "short-term uptrend", "above their 50-day average" (hover) | MK.hero.gauge | MarketScreen.tsx:149; MarketHero.tsx:64; :74 |
| MK.kpi.ad10 | "Stocks up vs down (10 days)": value = 10-day net (sign), spark (hist.ad10), position bar, line "More rising/falling than rising: <vsNormal words>" | monitor.json kpis (k=ad10) with hist.ad10 and pct | number + spark + track | "vs normal words: much weaker than usual...", "percentile" (hover "Higher than N% of all sessions since 2016") | MK.ad10 chart | MarketScreen.tsx:149; MarketHero.tsx:62 |
| MK.kpi.r10 | "Big up days vs big down days": value = 10-day ratio (2 dp), spark, track, line "More big jumps than big drops: a good sign / a bad sign" | monitor.json kpis (k=r10) | number + spark + track | "4% up ÷ 4% down, 10-day ratio" (hover), "ratio" | MK.r10 chart | MarketHero.tsx:63; MarketScreen.tsx:149 |
| MK.kpi.nhnl10 | "Stocks at yearly highs vs lows": value 10-day net (sign), line "N at highs, M at lows" (last hist.nh / hist.nl) | monitor.json kpis, hist.nh, hist.nl | number + spark + track | "yearly highs" | MK.nhnl chart, MK.table nh/nl | MarketHero.tsx:65 |
| MK.kpi.tt | "Stocks in a healthy long uptrend": value %, line "N in 100: <vsNormal>" | monitor.json kpis (k=tt) | number + spark + track | "healthy long uptrend", "trend template (7 price checks)" (hover) | MK.tt chart | MarketHero.tsx:66 |
| MK.kpi.q25net | "Stocks up 25%+ vs down 25%+ (3 months)": value = q25 net, line "N up vs M down: more winners / more losers" | monitor.json kpis (k=q25net), hist.q25up/q25dn | number + spark + track | "25%+", "3 months" | MK.q25 chart | MarketHero.tsx:67 |
| MK.kpi.hover | Tile hover: "<tip>. Higher than X% of all sessions since 2016. <sub>. Click to jump to its chart." Click jumps to chart | monitor.json kpis[].pct, .sub | hover + click | "since 2016" | - | MarketScreen.tsx:69 |
| MK.kpi.spark | Sparkline "120 sessions" (F2Spark) per tile | hist series | sparkline | - | - | MarketScreen.tsx:66 |
| MK.p4.ad | Panel 4 "STOCKS RISING VS FALLING EACH DAY": key "10-day net ±N"; chart bars rising (hist.adv, up colour) vs falling (hist.dec, negated), line "net, 10-day avg", usual band (bands.ad10 p10-p90), annotation for last event | monitor.json hist.adv, hist.dec, hist.ad10, bands.ad10, events | ECharts bars+line | "rising", "falling", "net, 10-day avg", "usual range" | MK.kpi.ad10, MK.table | MarketScreen.tsx:151; :206 |
| MK.p5.r10 | Panel 5 "BIG UP DAYS VS BIG DOWN DAYS (4%+ MOVES)": key "10-day ratio N.NN · click a bar for names"; bars "4% up" (hist.up4, blue) vs "4% down" (hist.dn4 negated, pink); second strip = "10-day ratio" line with dashed "ratio 1" baseline and band; click a bar opens names drawer | hist.up4, hist.dn4, hist.r10, bands.r10 | ECharts bars + line | "4%+ moves", "ratio 1" | MK.kpi.r10, MK.lab.move (LAB row Stockbee) | MarketScreen.tsx:152; :207 |
| MK.p6.dma | Panel 6 "STOCKS IN AN UPTREND: ABOVE THEIR 20 / 50 / 200-DAY AVERAGE": keys "20d N%", "50d N%", "200d N%"; three lines (above 20-day blue, above 50-day ink with label "50d N%" and usual range band, above 200-day amber with label "200d N%"); annotation | hist.a20, hist.a50, hist.a200, bands.a50, events | ECharts lines, 0-100 % axis | "uptrend", "20 / 50 / 200-day" | MK.kpi.a50, MK.hero.gauge | MarketScreen.tsx:153; :212-213 |
| MK.p7.hl | Panel 7 "STOCKS AT YEARLY HIGHS VS YEARLY LOWS": key "10-day net ±N · click a bar for names"; bars "new highs" (hist.nh) vs "new lows" (hist.nl negated); line "net, 10-day avg" (nhnl10) with band; click names | hist.nh, hist.nl, hist.nhnl10, bands.nhnl10 | ECharts bars+line | "yearly highs" | MK.kpi.nhnl10 | MarketScreen.tsx:154; :214 |
| MK.p8.tt | Panel 8 "STOCKS IN A HEALTHY LONG UPTREND": key "today N% · Leaders board rules"; area line "trend template %" from hist.tt, band | hist.tt, bands.tt | ECharts area | "Leaders board rules", "trend template" | MK.kpi.tt | MarketScreen.tsx:155; :215 |
| MK.p9.q25 | Panel 9 "STOCKS UP 25%+ VS DOWN 25%+ IN 3 MONTHS": keys "up N" (blue) and "down N" (pink); two lines (up 25% in a quarter, down 25% in a quarter, annotation on q25net), click for names | hist.q25up, hist.q25dn, hist.q25net, events | ECharts lines | "in 3 months" | MK.kpi.q25net | MarketScreen.tsx:156; :216 |
| MK.table | "30-DAY TABLE" (when toggled): title "The last 30 sessions · click any count for the stocks · ink = top 10% of days since 2016, pink = bottom 10%"; 16 columns: date, Nifty 500 % (n500r), up / down (adv/dec), 4% up, 4% down, ratio 5d · 10d, 25% qtr up, 25% qtr down, 25% month up, 25% month down, % above 40d, 50d, 200d, 52w highs, 52w lows, day tags (THRUST / FTD / DIST chips) | monitor.json table[] (d, n500r, adv, dec, up4, dn4, r5, r10, q25up, q25dn, m25up, m25dn, a40, a50, a200, nh, nl, pct{...}, tags[]) | table, shade ink/pink for percentile | "T2108" (in learn), "ratio 5d · 10d", "day tags" | every chart value above (duplicates) | MarketScreen.tsx:281-297 |

### 2.5 Where the move is (LAB) `details#mk-move.mk-lab` (MarketScreen.tsx:160-168)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MK.move.summary | "Where the move is: sectors and themes (LAB)" summary | static | summary | "LAB" | - | MarketScreen.tsx:161 |
| MK.p2.sector | Panel 2 "SECTORS: SHARE OF STOCKS IN AN UPTREND, LAST 30 DAYS" ; right "darker, bigger dot = more stocks above" ; view switch NEW / CLASSIC / DOT HEAT (default NEW) | secHeat from monitor.json (secHeat.d, rows[].sector, n, v[]) ; slice rows for setup-hover highlight (today_slice.json) | view switch | "NEW", "CLASSIC", "DOT HEAT" | MK.sector.* (below) | MarketScreen.tsx:163; SectorHeatView.tsx:11-19 |
| MK.sector.new | NEW: GroupConstellationPanel compact: industry groups by momentum and breadth (constellation) | radar/cluster files (GroupConstellation.tsx; see RADAR section) | constellation | "constellation", "industry groups" | RADAR RD.const | SectorHeatView.tsx:16; GroupConstellation.tsx |
| MK.sector.strip | CLASSIC: sector strip (HeatStrip): row label "Sector (n)", cells = % of stocks above 50-day per session (last 30), sort = change over last 10 sessions, end value "N%"; title "<sector>: N% of its stocks above the 50-day average today"; header "N of M sectors at 50% or more"; sort note | monitor.json secHeat.d, rows[].sector, rows[].n, rows[].v | heat strip | "50-day average" | MK.sector.dot | SectorHeatView.tsx:21-39 |
| MK.sector.dot | DOT HEAT (F10): title "N of M sectors have half or more of their stocks in an uptrend"; sub "one dot = one sector on one session · dot area = share of its stocks above the 50-day average · tiny dot = under 5 % · last 30 sessions"; end value "N%"; dates labelled at 0,5,...,last | monitor.json secHeat | dot heat (lieflat F10) | "tiny dot = under 5 %" | MK.sector.strip | MarketScreen.tsx:241-257 |
| MK.p3.themes | Panel 3 "WHICH THEMES HAVE THE BIG MOVERS?" with direction seg (up 4% / down 4%) and window seg (today / 5 sessions) | monitor.json clusters.up1 / up5 / dn1 / dn5 (theme, n, size, share, ind, ph, names[]) | panel head | "4% movers", "theme" | MK.p3.rows | MarketScreen.tsx:164 |
| MK.p3.rows | Tick rows (F5): title "N themes have 2+ stocks moving up/down 4% on more volume today|this week; <top theme> leads with n"; sub "one tick = one stock · ▲/▼ = up/down 4% on higher volume · today|last 5 sessions · click a row for the names"; per row: theme label (max 30 chars), tick count, end "▲ n · NAME1, NAME2…"; hover: "theme: n of size stocks" + top 8 names with % | monitor.json clusters[] (theme, n, size, names[[sym,pct,date]]) | tick rows | "theme", "4% movers" | MK.p3.drawer | MarketScreen.tsx:263-265 |
| MK.p3.empty | "No theme had 2+ stocks moving 4%." | monitor.json | empty | "2+ stocks", "4%" | - | MarketScreen.tsx:166 |
| MK.p3.drawer | Cluster drawer: "UP|DOWN 4% ON HIGHER VOLUME · TODAY|LAST 5 SESSIONS", heading "<theme>: n of size stocks", "Map phase: <ph>", chips per name "SYM ±x.x% dd/mm" (click = stock drawer), button "OPEN THE THEME PANEL ▸" when theme in slice groups | monitor.json clusters (names, ph) ; today_slice.json groups.theme (MarketScreen.tsx:91,173) | drawer | "Map phase", "theme panel" | MP map phase | MarketScreen.tsx:270-280 |
| MK.names.drawer | Names drawer (opened by clicking a day bar or table cell): date, "N stocks <COUNT_WORD>" (e.g. "up 4%+ on higher volume", "new 52-week closing high"), "N stocks in the universe that day · % shown = the day's move | move over the window"; names grouped by theme with counts (per-name % chips) | monitor_days/<date>.json (key by cell kind up4 / dn4 / nh / nl / q25up ...) + monitor.json table row n | drawer | "52-week closing high", "universe", "move over the window" | MK.table / MK.p5 / MK.p7 | MarketScreen.tsx:299-315 |
| MK.stock.panel | Stock drawer (EdgeStockDrawer) and theme drawer (EdgeThemeDrawer) when a name is clicked | today_slice.json, edge.json (edge.stocks / edge.themes) | drawer | (see TD edge) | TD/MP stock drawer | MarketScreen.tsx:178-182; components via today/edge/EdgeDrawer.tsx |

### 2.6 Learn drawer (MarketScreen.tsx:317-341, opened by "LEARN ▸")

Static copy, but numeric fields come from monitor.json: rules.move4, thrustUp4Pct, universe.{n,minN,maxN,rule,splitEvents}, historyFrom, verdict.{rawFlipsPerYear, calmK, flipsPerYear, meanSpell}, rules.{ftdMin, distMax, distLife, distCancel, distMany}, events.stats (THRUST, FTD, DIST, "ALL DAYS": hit %, avg %).

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MK.learn.verdict-ladder | Ladder ATTACK (4 checks) / SELECTIVE (3) / DEFENSIVE (2) / STAND ASIDE (0-1), with current step highlighted and plain text | static + monitor.json verdict.verdict | 4-step ladder | "checks" | MK.hero.why.checks | MarketScreen.tsx:336 |
| MK.learn.items (x11) | Definitions: "The universe", "4% up / down", "5- and 10-day ratio", "25% in a quarter / month", "% above the 40/50/200-day", "52-week highs and lows", "Follow-through day", "Distribution day", "The verdict", "What followed" (hit rate & average 20 sessions after THRUST / FTD / DIST / ALL DAYS, "not a tested edge"), "What we left out" (XP, McClellan, net-breadth gauge, A/D river, ridgelines, waffles) | monitor.json rules, universe, events.stats | definition list | "Stockbee", "T2108", "O'Neil", "breadth thrust", "follow-through day", "distribution day", "calmK", "ADR", "bad price", "XP", "McClellan", "A/D river", "ridgelines", "waffles", "universe" | MK.p1.events, MK.table tags | MarketScreen.tsx:319-331 |

### 2.7 Footer and honesty line

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MK.hon | HonestyLine: "What: how strong the market is · Do: decide how much risk to take · Producing: ... · N rows (monitor.json) · built ..." with files today_slice.json + monitor.json (SCREEN_FILES.market, primary today_slice.json) | honesty model | status line | "Producing" | CH.hon | MarketScreen.tsx:115 |
| MK.footer | "Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Computed from end-of-day NSE data (<universe.rule>); percentiles compare with every session since 2016." | monitor.json universe.rule | footer disclaimer | "SEBI-registered" | CH.footer (same disclaimer wording elsewhere?) | MarketScreen.tsx:169 |

### 2.8 FLOW PANEL (`section.market-flow`, FlowPanel.tsx:52-85; first child of MARKET)

Header and read:
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MK.flow.banner | h2 = governance_banner text (e.g. "Context, not a trigger" default when missing); session "Session <date>" | flow_panel.json governance_banner, session | h2 + caption | "governance", "Context, not a trigger" | - | FlowPanel.tsx:53; :22 |
| MK.flow.read | holistic_read paragraph or "Flow context is incomplete for this session." | flow_panel.json holistic_read | paragraph | - | - | FlowPanel.tsx:54 |
| MK.flow.fii.long | "Foreign futures positioning" (hover: "FII index-futures long contracts ÷ (long + short), not cash ownership"); strong line "N.N% on the long side"; band text "Near the lowest share seen so far" / "Above the historical low band" / "Historical low band not covered"; change line "Long share rose|fell N.N points in 5 sessions" (hover "covering description, never an entry signal") / "5-day change NOT-COVERED" | flow_panel.json positioning.{long_pct, bottom_decile, covering_change_5d_pp, reason} | text | "FII", "index-futures long", "bottom decile"(hover "lowest tenth"), "covering", "NOT-COVERED" | MK.flow.fii.spark | FlowPanel.tsx:55-61 |
| MK.flow.fii.spark | Sparkline "FII index-futures long share": line of long_pct, shaded band = expanding tenth-percentile threshold p10 | flow_panel.json positioning.sparkline[].{date,long_pct,p10} | SVG line + band | "expanding tenth-percentile threshold" (title), "lowest tenth of history" | MK.flow.fii.long | FlowPanel.tsx:24-40,62 |
| MK.flow.fii.spark.none | "NOT-COVERED: positioning history too short for a sparkline" | - | missing | "NOT-COVERED" | - | FlowPanel.tsx:62 |
| MK.flow.cash.title | "Foreign vs domestic cash · N sessions" or "FII n / DII m sessions" | flow_panel.json cash.daily_series.fii / dii lengths | heading | "FII", "DII" | - | FlowPanel.tsx:65 |
| MK.flow.cash.toggle | Toggle "₹ cr" / "% turnover" (net_cr vs pct_turnover) | local | toggle | "% turnover" | - | FlowPanel.tsx:66 |
| MK.flow.cash.bars | Two bar rows "FII · n sessions" and "DII · n sessions": 1 bar per session (height = |value| / max; below midline if negative; hover "date: +x ₹ cr; z60: z") | flow_panel.json cash.daily_series.{fii,dii}[].{date,net_cr,pct_turnover,z} | bar strip (50% midline) | "z60", "FII", "DII", "net" | MK.flow.cash.summary | FlowPanel.tsx:69-77 |
| MK.flow.cash.status | "NOT-COVERED: ..." reason when cash.status != OK | flow_panel.json cash.reason | missing | "NOT-COVERED" | - | FlowPanel.tsx:67 |
| MK.flow.spread | "Where the money moved" (hover "Nifty 50 return minus Nifty Smallcap 250 return over 20 trading sessions"); sentence = cap_spread.sentence; tier chips "Large caps / Mid caps / Small caps" with "+x.x% · 20 sessions" (or NOT-COVERED) | flow_panel.json cap_spread.{sentence, reason, tiers[].{tier,return_pct,reason}} | sentence + chips | "Nifty 50", "Smallcap 250", "20 sessions" | - | FlowPanel.tsx:79 |
| MK.flow.block | "Fund and insurer block trades" (hover "Mutual fund / insurance block net by daily traded-value tier, not company market capitalisation"); "By daily turnover tier · 20 sessions"; chips "<₹10 cr", "₹10–50 cr", "≥₹50 cr" with net ₹ cr | flow_panel.json blocks.{net_by_turnover_tier_cr: lt10cr, 10-50cr, ge50cr, status, reason, classified_blocks} | chips | "block trades", "traded-value tier", "classified" | - | FlowPanel.tsx:80-82 |
| MK.flow.mf | "NOT-COVERED: ..." for mutual-fund category cash | flow_panel.json mf_category_cash.reason | missing | "NOT-COVERED", "mf_category_cash" | - | FlowPanel.tsx:83 |
| MK.flow.blocks.warn | Warning when blocks status not OK: reason text | flow_panel.json blocks.reason | warn | - | - | FlowPanel.tsx:82 |
| MK.flow.none | "Context, not a trigger" + "NOT-COVERED: flow panel payload unavailable" | - | missing | "NOT-COVERED" | - | FlowPanel.tsx:47 |

### 2.9 MARKET data points rendered only by orphan components (not on any screen, listed for completeness)
- MarketLite.tsx: "Legacy dip-buy model: <brake face>" line, "Themes that beat the market today" with 8 themes (today_slice groups.theme count>=5, rel 1D, state word, "+x pts vs market") (MarketLite.tsx:27,49-55).
- MarketStat: "Market" label + verdict word + "N/4 checks · M sessions".

### 2.10 Summary of MARKET counts (see section 0)
Main-scroll order rendered: FlowPanel -> hero -> engine block -> range bar -> (LAB) breadth details [BreadthRiverSwitch: NEW river | CLASSIC KPI tiles + 6 charts + 30-day table] -> Nifty chart panel 1 -> (LAB) where-the-move-is [sector NEW/CLASSIC/DOT HEAT, themes] -> footer. Note: panel 1 Nifty chart sits between the engine block and the LAB breadth details.
Toggles: NEW/CLASSIC (breadth), NEW/CLASSIC/DOT HEAT (sectors), 30-DAY TABLE, LEARN, range 3M-ALL, up/down 4% and today/5 sessions, FLOW unit (net_cr / pct_turnover).
Legacy blocks: "Legacy call" verdict (ATTACK/SELECTIVE/DEFENSIVE/STAND ASIDE from monitor.verdict), "Legacy breadth verdict", "Legacy dip-buy model", "Legacy dip-buy timeline", "older label", CLASSIC panels.
## 3. TODAY (#today)

Routed App.tsx:71 -> `views/today/TodayScreen.tsx` (842 lines). Main body TodayScreenInner (:55-252); drawers (:230-249); rail `Rail` (:470-499); local components GroupCard (:271), ReactorDial (:309), ReactorBlock (:314), MiniBar (:326), Stats (:334), Chip (:347), IdLegend (:366), EmergingNew (:384), EmergingClassic (:411), ThemeRow (:436), GroupPanel (:595), DrawerChart (:687), RiskReward (:715), StockPanel (:739), Glossary (:827), MoveBarcode (:258), StateStamp (:263), Spark (:255).
Local but NOT rendered by TODAY (dead code in this file, 0 JSX uses): HealthGauge (:502, "19.04 gauge"), LookRow (:516), PlanCard (:532), MiniCandles (:556), SeqBars (:552), NotValidated is used inside StockPanel (:796) (counted live), Details is used inside GroupPanel/StockPanel (live).
Child modules: `today/edge/EdgeDrawer.tsx` (548 lines: EdgeStockDrawer, EdgeThemeDrawer, VerdictStamp, Strip, Bullet, Kpi, Tile), `today/edge/EdgeStrip.tsx`, `today/edge/ArchPanel.tsx`, `today/edge/StockCharacter.tsx`, `today/leaders/LeadersBoard.tsx` / `LeaderPanel.tsx` (via focus/advisor imports), `setups/focus.tsx` (Advisor, FocusCard, WatchNext, ZoneHead, LeadersByTheme, SelectionSummary), `setups/advisor.tsx` (AdvTape, BarfiPanel, SharedAnalysisStock), `components/regime/RegimeRailNew.tsx`, `components/regime/RegimeClock.tsx`, `components/evidence/EvidenceBadge.tsx`, `components/viz` (HeatCells, ShareBar, ViewToggle, ViewSwap, HoverBus), `components/lieflat` (F2, F5, F11, L3).
Payloads: `today_slice.json` (TodayScreen.tsx:79; the screen's own file; rows, groups.theme/industry, statRow, mbiDays, session), `monitor.json` (useMonitor: TodayScreen.tsx:58 via MarketLine), `setups.json` (useSetups, via focus.tsx:60), `leaders.json` (useLeaders), `edge.json` (useEdge: EdgeDrawer.tsx:80), `edge_series/<SYM>.json` (EdgeDrawer.tsx:85), `candles/<SYM>.json` (StockPanel TodayScreen.tsx:745), `regime` from setups.json + snipe_ledger_summary.json (RegimeClock), `footprint/` (EdgeDrawer footprint import), `readings.json` (Readings.tsx:23), `features.json` (StockCharacter.tsx:18), `advisor.json`, `advisor_analysis.json`, `chart_review.json` (advisor.tsx), `edge.json` also feeds `edge.themes`, `edge.industries`.

### 3.1 Header stat row (TodayScreen.tsx:154-160)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TD.stat.regime | Regime clock (compact): "MARKET STATE" + state head + "day N after flush" / "sessions since flush" + phase ticks + W3 index line, legacy verdict in hover; click -> MARKET | RegimeClock variant compact: setups.json regime (state, daysSinceFlush, lastFlush, idx3Pct, flushCutPct), market_state.json (marketHead, days_since_flush), monitor.json verdict (legacy prop) | compact clock (12 ticks) | "MARKET STATE", "W3 index", "vs cut", "Legacy verdict" (hover) | MK.hero.regime, CMD top band, MP, TN.W.phase | TodayScreen.tsx:155; RegimeClock.tsx:101-133 |
| TD.stat.netbreadth | "Risers − fallers": value ±N with ▲/▼; hover "N stocks rose, M fell" | today_slice.json statRow.netBreadth, advances, declines | stat tile | "Risers − fallers" | TD.rail / MK.table adv-dec | TodayScreen.tsx:156 |
| TD.stat.above50 | "Above 50-day avg": value = formatBreadthPrint(regime.breadthPct,"above50").face; click -> MARKET; hover b50.hover | setups.json regime.breadthPct via RegimeClock useRegimeEngine (TodayScreen.tsx:58,145) | stat tile | "Above 50-day avg" | TN.W.gauge, MK.hero.gauge, MP breadth, CMD breadth | TodayScreen.tsx:157 |
| TD.stat.openTrades | "Open trades": value S.openRisk, sub "journal" | today_slice.json statRow.openRisk | stat tile | "journal" | - | TodayScreen.tsx:158 |
| TD.stat.nifty500 | "Nifty 500 today": value fmtPct(MON.table[0].n500r) , sub = rosePrint.face ("roseToday" breadth words), hover rosePrint.hover | monitor.json table[0].n500r (today row) ; today_slice statRow.advances/declines (advPct) | stat tile | "roseToday" words | MK.table n500r | TodayScreen.tsx:159 |

### 3.2 Toolbar (TodayScreen.tsx:162-175)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TD.tb.period | Segmented period 1D / 5D / 1M / 3M / 6M (PERIODS) | local | seg | "1D", "5D" | - | TodayScreen.tsx:164 |
| TD.tb.filter | Text input "filter theme / ticker" | local (filters groups by name or member symbol) | input | - | - | TodayScreen.tsx:166 |
| TD.tb.sort | Select "Group and order": Themes (sub-industries) x 8 sorts (Strongest first, Edge engine first, Reactor: busiest first, Rising inflow first, Rising inflow only (N), Most stocks rising, Most money traded, A to Z) ; Industries same list | local | select | "Edge engine first", "Reactor", "Rising inflow", "sub-industries" | - | TodayScreen.tsx:167-170, :40 |
| TD.tb.surge | Checkbox "Surging only" (title: reactor 5.0 or more) | local | checkbox | "reactor 5.0" (hover), "surging" | TD.reactor | TodayScreen.tsx:171 |
| TD.tb.edge | Checkbox "Edge engine only" (disabled until edge.json loads; title: legacy edge-engine context filter, not shared stock eligibility) | edge.json themes/industries/stocks verdicts | checkbox | "Edge engine", "EDGE/NARROW" | TD.chip.ev | TodayScreen.tsx:172 |
| TD.tb.ids | "?" legend button for chip marks (IdLegend): EP, IPO, E, ■ setup, dot = trades under ₹50 lakh a day; "At most 2 marks per chip" | static | popover | "EP", "EP·E", "IPO", "SME board", "Grey = flag only", "₹50 lakh" | CMD/SETUPS chips | TodayScreen.tsx:366-381 |
| TD.tb.window | "window: <PERIOD_WORDS>" + hover formatSessionDate(session).hover | today_slice.json session | caption | - | CH.G-DATE | TodayScreen.tsx:174 |

### 3.3 EMERGING strip (EmergingStrip -> ViewSwap NEW / CLASSIC, TodayScreen.tsx:177, 384-433)

Rule text (hover on section): "Shown when a theme (3+ stocks) is climbing the ranks (3 months → 1 week) and is busier than usual (20%+ of its stocks surging, or 2+ surging and closing strong), with strong closes at least matching weak ones. Busiest first." (:382)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TD.em.head | "Emerging · unusual activity + climbing the ranks · N themes" + ViewToggle TD2 (NEW / CLASSIC) | today_slice.json groups.theme -> emergingThemes(lib/todaySlice) | flag bar + toggle | "Emerging", "climbing the ranks" | MK.p3, CMD | TodayScreen.tsx:388,414 |
| TD.em.card.name | Theme name + "INFLOW" stamp when rising | today_slice groups.theme.name; computeFlow (flow.rising) | card title | "INFLOW" | TD.row.inflow | TodayScreen.tsx:394,419 |
| TD.em.NEW.kof | Share bar "k of n up today" (words) | groups.theme.win["1D"].up / .n | ShareBar | "up today" | TD.row.up | TodayScreen.tsx:395 |
| TD.em.NEW.cells | 10-session strip (hatched until stocks-up counts exist), label "10-session strip: breadth field building" | groups.theme.up20 (lib/up20 up20Cells) | HeatCells 10 cells | "breadth field" | TD.row.cells | TodayScreen.tsx:396 |
| TD.em.NEW.climb | "▲ climbed N places" (3M→1W) | computeFlow flow.climb | text | "places" | TD.card.climb | TodayScreen.tsx:397 |
| TD.em.NEW.busy | "busiest <top stock>" | group.reactorTop[0] | text | "busiest" | TD.card.reactor | TodayScreen.tsx:398 |
| TD.em.CLASSIC | Card: name + INFLOW; a reactor dial (54 px, "reactor" dial) with busiest stock symbol; text "N% surging" (hover) ; "climbed N places" ; hover "x▲ y▼ · ret period"| groups.theme.reactorTop, surgeShare, surgeAccum, surgeDist, win[period].tw | dial + text | "reactor", "surging", "closed strong / weak" | TD.reactor (dial) | TodayScreen.tsx:416-428 |
| TD.em.empty | "No theme is both busier than usual and climbing today." | - | empty | - | - | TodayScreen.tsx:401,429 |

### 3.4 TOP GROUPS list (TodayScreen.tsx:180-198)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TD.top.head | "Top <N> themes|industries · <window>" (hover: groups with 5+ stocks ranked by window, strongest first) + ViewToggle TD3 (NEW rows / CLASSIC) + "?" glossary toggle | today_slice groups[grain], period | flag bar | "Top", "5+ stocks" | - | TodayScreen.tsx:182-184 |
| TD.row (NEW, per theme) | Row: "#rank", optional ▲ (money flowing in, flow.rising), group name, "N stocks" (grey), money-weighted window return (tw, bold, tone colour), ShareBar "k of n up" (118 px), 20-session HeatCells "stocks up each session" (up20 cells), state stamp (Leading / Gaining / Steady / Fading words from stateOf), hover: "<name>: <tw> money-weighted over <period>, u of n stocks up, count stocks. Rising inflow..." | groups.theme[i].{name, count, win[period].{tw,up,n}, up20, state, members}, computeFlow | row (rule grid: rank, name, return, share bar, heat cells, stamp) | "money-weighted", "Rising inflow", "Leading / Gaining / Steady / Fading" | TD.em.NEW (same stocks), MK.p3 names, MP map cells | TodayScreen.tsx:440-451 (ThemeRow) |
| TD.row (CLASSIC) | same row but TickInline "u/n" (one tick per stock) and MoveBarcode of 20 sessions (money-weighted daily moves, seq20tw) | groups.seq20tw / seq20 | tick row + lollipop barcode | "one tick = one stock" | TD.card.seq | TodayScreen.tsx:452-462 |
| TD.micro | "Small groups (under 5 stocks): N · name count · …" (hover lists all); expanded list "Micro-clusters (under 5 stocks, not ranked)" chips | groups with count < 5 | caption / chips | "micro-clusters" | - | TodayScreen.tsx:189-190, 221 |
| TD.showall | Button "Show all N themes ▸" / "Hide the full list ▴" | local | button | - | - | TodayScreen.tsx:192-196 |
| TD.empty | "No group matches." / "No group has an edge today." / "No group has a stock surging today." | - | empty | - | - | TodayScreen.tsx:187,220 |
| TD.all | "All N themes ranked by the selected window" with rows|cards toggle; cards = GroupCard (2 per row) | groups[grain] | list | "rows", "cards" | - | TodayScreen.tsx:207-223 |

### 3.5 GROUP CARD (GroupCard, TodayScreen.tsx:271-305; used in "cards" view of ALL list)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TD.card.rank | "#rank" (gold for #1) | derived | rank | - | TD.row.rank | TodayScreen.tsx:281 |
| TD.card.name | Group name, title hover name | today_slice groups | text | - | - | TodayScreen.tsx:282 |
| TD.card.state | StateStamp (Leading/Gaining/Steady/Fading) with plain hover | groups.state -> stateOf (todaySlice) | stamp | "Leading / Gaining / Steady / Fading" | TD.row.state | TodayScreen.tsx:263-268 |
| TD.card.verdict | VerdictStamp (edge theme verdict: EDGE / NARROW / WAIT / CHECK / NO EDGE / THIN) | edge.json themes[name].verdict[0] (or industries) | stamp | "EDGE", "NARROW", "NO EDGE", "THIN", "CA?" | TD.tb.edge, TD.chip.ev | TodayScreen.tsx:284; EdgeDrawer.tsx:104-110 |
| TD.card.hero | Big money-weighted return (tw) for period, hover full definition ("Each stock counts by its traded value, capped at 25%. Leaders (top 3 / 20%): x. Spread top vs bottom quarter: y pts."); caption "money-weighted, <period> · N% up · M stocks · X% pass trend" (pass trend = gtt from leaders.json, hover "Share of members (with 250+ sessions of history) passing all 8 trend-template checks") | groups.win[period].{tw, lead, spread, upPct, up, n}; leaders.json themes[name].pct | big number + caption | "money-weighted", "trend-template checks", "250+ sessions", "Leaders (top 3 / 20%)", "spread", "traded value, capped at 25%" | TD.row.tw | TodayScreen.tsx:286-292 |
| TD.card.inflow | "▲ MONEY FLOWING IN" stamp (hover: rank better at every step 3M→1M→1W, climbed far, most stocks up this week) | computeFlow flow.rising | stamp | "MONEY FLOWING IN" | TD.row.inflow | TodayScreen.tsx:290 |
| TD.card.climb | "▲/▼ N places up|down since 3M" (hover rank 3M → 1M → 1W → today by leaders' return) | computeFlow (groups.theme rank via leaders) | text | "3M", "1W", "places" | TD.em.NEW.climb | TodayScreen.tsx:291 |
| TD.card.reactor | REACTOR dial (F11 tick gauge 0-6, ticks at 3.15 usual day and 5.0 surge; hover "Reactor X on a 0 to 6 scale; usual day = 3.15, surge from 5.0") + "N% surging · top <stock> " + line "N surging · X closed strong · Y closed weak" (or "none surging · M measured") | groups.reactorTop, surgeShare, surgeN, surgeAccum, surgeDist, reactorN | dial + text | "REACTOR", "surge", "closed strong", "closed weak", "usual day = 3.15" | TD.reactor.dialdup, TD.em.CLASSIC, GroupPanel TD.drw.reactor | TodayScreen.tsx:307-324 |
| TD.card.stats | Four mini stat blocks: "STOCKS UP x of n" + bar (share up); "TRADED ₹ X Cr" + "#rank of N" ; "VS NIFTY 500 1M ±x pts" + ±20 bar ; "VOLUME x× usual" + 0-2× bar | groups.win[period].{up,n}, turnoverCr (rank among groups), vsMarketTw1M, volumeX | 4 mini bars | "vs NIFTY 500 1M", "usual volume", "pts", "×" | TD.drw.* | TodayScreen.tsx:334-345 |
| TD.card.chips | Up to 8 stock chips: symbol, EDGE ENGINE / WAIT / CHECK tag (legacy edge verdict), thin-trading dot (<₹50 lakh), LEAD TT (trend template label), RS↑ (RS new high before price), glyph marks (EP, E, IPO, setup, etc. max 2), move % in period, last-5-day persistence bars; hover tip: "<sym>: x% over <period> · n of 5 days up · reactor R (surge, closed strong/weak) · thin trading: about ₹x Cr a day" | rows (today_slice rows[]) with ret[period], seq[], reactor, reactorSurge, reactorDir, thin.adtvCr, setups; edge.stocks verdict; leaders.json stocks (lx.rsBefore, tp, label) ; glyphsFor (lib/todaySlice) ; selections (setups.json stocks[sym].selection) | chip cards | "EDGE ENGINE", "WAIT", "CHECK", "RS↑", "LEAD TT", "EP", "E", "IPO", "setup", "thin trading", "surge" | TD.row (member list), CMD chips, SETUPS chips | TodayScreen.tsx:347-365; :296-298 |
| TD.card.more | "+N more" link (opens group drawer) | derived | link | - | - | TodayScreen.tsx:299 |
| TD.card.seq | 20-session money-weighted daily move barcode ("Money-weighted daily move of the group, last 20 sessions (right = latest)") | groups.seq20tw or seq20 | L3 lollipop | "money-weighted" | TD.row.seq | TodayScreen.tsx:300-301, 258-261 |

### 3.6 Glossary (TodayScreen.tsx:827-841, toggled by "?" on TOP head)

Static definitions with no numbers except thresholds: "Big % on a card", "Stocks up", "Traded", "vs market, 1M", "Usual volume" (2.0x), "Leading / Gaining / Steady / Fading", "▲ Rising inflow and the arrow" (15% of list), "Market mood (BEAR / BULL)" (40% above 50-day), "Health tiles" (six measures, "Three or more red means a warning day"), "Not validated". Note: "Market mood (BEAR / BULL)" and "Health tiles" refer to the removed mood/health tiles (dead references, no such JSX on this screen).

### 3.7 Legacy / v1 blocks (TodayScreen.tsx:200-206, 476-477, 478-495)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TD.v1.leaders | `details` "Older leaders list (v1) · retired: no edge on pooled tests" + EvidenceBadge theme_leader ; when opened: "N leaders of leaders (8/8 trend checks, RS 90+, top-3 in a top-20 theme)" + legend (leader, on the Focus list, hard to sell) + LeadersByTheme board (LEADERS_H 500) | setups.json (FZ.leaders.lol), focus.tsx | details + board | "8/8 trend checks", "RS 90+", "top-3 in a top-20 theme", "leader", "hard to sell" | TD.rail.focus | TodayScreen.tsx:200-205 |
| TD.legacy.checks | `details.td-legacy` "Legacy market checks · <legacyVerdictFace(verdict)>" containing MarketLine: "Market · since <V.since>", verdict stamp (ATTACK/SELECTIVE/DEFENSIVE/STAND ASIDE), plain line (V_PLAIN), four check chips ✓/✗ (label, hover val), "changed" first item, "Open MARKET ▸ the daily table, 4% clusters, new highs and lows" | monitor.json verdict, changed, inputs | details + stamp + chips | "Legacy", "checks" | MK.hero.why.checks | TodayScreen.tsx:476; MarketLine.tsx:13-28 |
| TD.legacy.v1 | `details.td-v1` "Legacy (v1): Focus zone and Advisor" + EvidenceBadge generic_pullback; hover "The v1 gates are retired by the evidence. The snipe table on COMMAND replaces them." | - | details | "v1", "Focus zone", "Advisor", "gates" | - | TodayScreen.tsx:477 |
| TD.v1.rail.clock | RegimeRailSwitch (new rail) or classic RegimeClock full variant: "MARKET STATE" block with phase ticks, breadth dial (F11), index dumbbell (F12 "3-DAY INDEX", "INDEX VS 50D"), live edge line & brake (only in full) | setups.json regime + market_state.json + snipe_ledger_summary.json (edgeLine, brakeLine) | rail block | "3-day index", "flush cut", "W3" , "Brake" | TD.stat.regime | TodayScreen.tsx:475; RegimeRailNew.tsx; RegimeClock.tsx:135-167 |
| TD.v1.focus | (only when the v1 details is open, default closed unless LAB intent "legacy-v1") Rail block: "Advisor" (Advisor D=FZ), ZoneHead, "N setups clear all 4 hard gates tonight." or "No setup clears all 4 hard gates. The closest names are shown.", FocusCard x up to 8 (rank, bars, type name, explain), "Watch next · N" with WatchNext, footer "Same list as Setups → Act now. Analytics, not advice." | setups.json (shortlist, cards, candles, types, deskBoard, watch, session) via focus.tsx | cards | "Focus Zone", "4 hard gates", "Act now", "Advisor", "type", "watch next" | SETUPS (same list) | TodayScreen.tsx:478-495 |
| TD.v1.health | HealthGauge (local, :502) and HEALTH tiles (:465-468: 10D, 20D, 50D, 200D, HI-LO, BIG) | - | NOT RENDERED (dead code: HealthGauge and HEALTH constant have no JSX use) | - | - | TodayScreen.tsx:465-514 |

### 3.8 Footer (TodayScreen.tsx:228)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TD.footer | "Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst. Levels and percentages shown are computed observations from end-of-day public data, not recommendations." | static | footer | - | MK.footer | TodayScreen.tsx:228 |
| TD.hon | HonestyLine screen today: "What: which themes moved today · Do: see whether the move was broad or narrow · Producing ... · N rows (today_slice.json)" | SCREEN_FILES.today: today_slice.json | status line | - | CH.hon | TodayScreen.tsx:152 |

### 3.9 Drawers (TodayScreen.tsx:230-249)

GROUP drawer (panel.kind === "group"): edge present -> EdgeThemeDrawer (edge.json themes/industries) with meta line "sector › ind · theme|industry · N stocks · ₹X Cr/day"; without edge -> GroupPanel (legacy, sections below).

GroupPanel (TodayScreen.tsx:595-682):
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TD.drw.g.head | "<SECTOR> › <GROUP>" title; "#rank" gold; state stamp; big money-weighted return (26 px); caption "money-weighted, <period> · leaders x · y% up · spread z pts" | groups.win | header | "leaders", "spread" | TD.card.hero | TodayScreen.tsx:606-613 |
| TD.drw.g.size | "N stocks · ₹X Cr traded · Y× usual volume · data <session>"; state word + plain text; "Only N stocks — read with care" if <5 | groups.count, turnoverCr, volumeX, session | caption | "usual volume" | TD.card.stats | TodayScreen.tsx:615-617 |
| TD.drw.g.how | "How strong is it?" 1D/5D/1M/3M/6M money-weighted returns; "vs Nifty 500: 1D ±x · 1W · 1M · 3M points (money-weighted)" | groups.win[p].tw, relTw | row | "1W", "vs Nifty 500" | TD.card.stats | TodayScreen.tsx:620-624 |
| TD.drw.g.flow | "Is money moving in?" rank of N: 3M #r → 1M #r → 1W #r → today #r; stamps "▲ rising inflow" or "no rising-inflow signal"; "▲/▼N places, 3M → 1W" | computeFlow ranks | stamps | "rising inflow" | TD.card.inflow | TodayScreen.tsx:627-632 |
| TD.drw.g.reactor | "Is something unusual happening? (Reactor)": dial, big "N%" surging, busiest stock + reactor word, "N surging today (5.0+) · X closed strong · Y closed weak", "Z stocks surged in the last 5 sessions · M of K measured", list "SURGING" stock symbols with reactor score and ▲/▼; REACTOR_PLAIN text | groups.* reactor fields; stocks rows reactor | dial + text | "REACTOR", "5.0+", "closed strong" | TD.card.reactor | TodayScreen.tsx:634-646 |
| TD.drw.g.breadth | "How many stocks are rising?" "up x / down y · period", split bar (up-seg / down-seg), "fewer than 5 stocks: treat the share as rough" | win[period].up/n | bar | - | TD.card.stats | TodayScreen.tsx:648-652 |
| TD.drw.g.leaders | "Who leads it?" "in setups: x of y stocks" ; LEADERS (3M) top 2 symbols with 3M %; LAGGARDS (3M) bottom 2 | rows ret["3M"], setups length | text | "in setups", "LEADERS", "LAGGARDS" | TD.drw.g.table | TodayScreen.tsx:654-658 |
| TD.drw.g.table | "Which stocks are in it?" table: Stock, <period>, 1M, 3M, Last 5 days (5 persistence bars) ; rows click -> stock drawer | rows (today_slice) | table | - | TD.card.chips | TodayScreen.tsx:659-670 |
| TD.drw.g.details | Details disclosure "Details: old values and measures": table Period 1D,3D,5D,7D,14D,1M,3M,6M × Money-weighted, Leaders, Spread, "Old (median)"; notes: definition of money-weighted; "Legacy ranks: 1M #x, 3M #y. Legacy state code: <state>. Gains <concentration>." | groups.win[p].{tw,lead,spread,median}, legacyRank1M, legacyRank3M, state, concentration | disclosure table | "Old (median)", "Legacy ranks", "Legacy state code", "Gains" | - | TodayScreen.tsx:672-678 |

STOCK drawer (panel.kind === "stock"): edge present -> EdgeStockDrawer (edge.json stocks[sym], edge_series, setups plan) ; else StockPanel (legacy).

StockPanel (TodayScreen.tsx:739-825):
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| TD.drw.s.head | Ticker, price "₹x", "Change today" pct stamp | today_slice rows px, ret["1D"] | header | - | CH | TodayScreen.tsx:756-759 |
| TD.drw.s.selection | SelectionSummary (shared selection status READY / CONDITIONAL / UNKNOWN + reasons) | setups.json stocks[sym].selection | summary | "READY", "CONDITIONAL" | - | focus.tsx SelectionSummary; TodayScreen.tsx:761 |
| TD.drw.s.shared | SharedAnalysisStock (advisor analysis for this stock) | advisor_analysis.json (or advisor_analysis_request?) | block | - | - | advisor.tsx; TodayScreen.tsx:762 |
| TD.drw.s.setupline | "<PATTERN> · sector · industry · <sub group link>" | rows plan.pattern / setups[0], sector, ind, sub | caption | pattern name upper-case | - | TodayScreen.tsx:764 |
| TD.drw.s.chart | DrawerChart (60 sessions candles, TARGET / ENTRY / STOP level bands with leader labels) or "No price history." | candles/<SYM>.json, plan target/entry/stop | SVG candles | "ENTRY", "STOP", "TARGET" | TD.drw.s.plan | TodayScreen.tsx:765, 687-713 |
| TD.drw.s.returns | 1D, 5D, 1M, 3M, 6M returns with tone | rows ret | row | - | TD.drw.s.plan | TodayScreen.tsx:766 |
| TD.drw.s.rr | Risk/reward block: "Risk / reward · ▼ last close ₹x", bar "−₹risk · 1R" and "+₹reward · R:R", "STOP ₹x", "ENTRY ₹y", "TARGET ₹z" (shares x risk) | plan.entry, stop, target, shares | SVG bar | "1R", "R:R" | TD.drw.s.ticket | TodayScreen.tsx:715-737, 767 |
| TD.drw.s.why | "Why look at it?" bullets: Setup list (pattern words), "Strength: beat N% of stocks over 3 months" (rs63Pctile), "Structure: price range is tight/wide (range score x; lower is tighter)" (rmv), "Price is x% below its 52-week high" (distHi), glyph explanations, hazards ("Warning: ..." HAZARD_WORDS), thin trading ("Warning: very thin trading" / "Thin trading" ₹x Cr a day) | rows setups, rs63Pctile, rmv, distHi, hazards, thin.adtvCr | bullet list | "tight", "wide", "range score", "hazard" | TD.card.chips glyphs | TodayScreen.tsx:769-780 |
| TD.drw.s.reactor | "Is something unusual happening? (Reactor)": dial, number + word (surge/ accumulation words from reactorWord), "Surge today · closed strong|weak|unclear · N days in a row" or "No surge today"; "SURGE DAYS (last 40 sessions, newest 10)" list "MM-DD score ▲/▼/?" ; REACTOR_PLAIN | rows reactor, reactorSurge, reactorDir, reactorStreak, reactorHist | dial + list | "REACTOR", "surge days", "closed strong" | TD.card.chips (reactor tip) | TodayScreen.tsx:782-793 |
| TD.drw.s.plan | "What is the plan?" with NotValidated pop ("Plan levels come from fixed rules (pattern, stop, target). These rules have not been tested against past results."); when plan: banner ON HOLD (withheldReason) ; ticket: entry label ("Conditional entry level" or "<style> buy at", "(limit order)"), "Exit if below ₹stop · x%", "Size x sh · risk ₹y", "Target ₹z · R:R" ; styleNote; Details "plan inputs": Pattern, risk % of capital, gate (passed / not passed reason), flags ; or "No plan: the desk found no setup for this stock." | rows plan {entry, stop, stopPct, shares, riskRupees, target, rr, style, styleNote, withheld, withheldReason, pattern, riskPct, capital, gate, flags, entryState} | ticket | "Conditional", "limit order", "R:R", "gate", "flags", "not validated" | TD.drw.s.rr | TodayScreen.tsx:796-811 |
| TD.drw.s.alerts | "Price alerts to set · armed, untested" or "Conditional levels · shared selection is not READY": alerts list 1-3 (buy/trigger ₹, exit alert ₹, 1R target ₹), COPY button, "Drop it if: close below ₹stop before the buy" | plan entry/stop; selection status | list + button | "armed, untested", "1R", "Drop it if" | TD.drw.s.plan | TodayScreen.tsx:813-821 |
| TD.drw.s.copy | Gate text copied to clipboard: "ARMED · UNTESTED (shared selection READY): not a buy call" or "CONDITIONAL ONLY · shared selection <status>: reasons" | selection reasons | copy text | "ARMED · UNTESTED" | - | TodayScreen.tsx:752 |

### 3.10 Per-stock drawer via EdgeStockDrawer / EdgeThemeDrawer (today/edge/EdgeDrawer.tsx) - shared with MARKET (MK.stock.panel) and TODAY edge mode

Read lines 1-300 of 548 (EdgeDrawer.tsx). Rendered datapoints (lines 1-300 only):
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| ED.kit | KitRow + FlowChip (kit chips, flow state) | edge.json / structure.json / decision rows (useDecisionRows, useStructure) | chips | per KitChips module | TN.H.row.exit | EdgeDrawer.tsx:273 |
| ED.head | Symbol title, price "₹c" and day change pct (up/down colour), EventChip (event guard), crumb "sector › industry › subgroup" | edge.json stocks[sym].c; rows r.ret["1D"], r.sector, r.ind, r.sub; event guard (lib/eventGuard) | header | "EventChip" | TD.drw.s.head | EdgeDrawer.tsx:274-275 |
| ED.dates | StockDates component (eDate = last earnings date etc.) | edge.json stocks[sym].eDate | line | - | - | EdgeDrawer.tsx:276; Freshness.tsx StockDates |
| ED.selection | SelectionSummary (ctx-off) | setups.json cards[sym].selection | summary | "READY/CONDITIONAL" | TD.drw.s.selection | EdgeDrawer.tsx:277 |
| ED.shared | SharedAnalysisStock | advisor analysis | block | - | TD.drw.s.shared | EdgeDrawer.tsx:278 |
| ED.verdict | Verdict stamp + sentence (edge verdict word EDGE/NO EDGE/WAIT/CHECK/READY/... with gatesPass ARMED / NEAR / CHECK GATES) ; LP panel (leader pullback BUY WINDOW/STALK/BLOCKED with plan line: entry, stop %, ADR, room to first supply, day-3 time stop, shares) when snipe context | edge.json stocks[sym].verdict[0..1]; setups softMargin gates; lp (lib/snipes) | stamp + text | "ARMED", "NEAR", "CHECK GATES", "BUY WINDOW", "STALK", "day-3 time stop", "room to first supply", "ADR" | TD.card.verdict | EdgeDrawer.tsx:104-110,207-230,279 |
| ED.advtape | AdvTape (advisor tape for this stock) | setups.json card | tape | - | - | EdgeDrawer.tsx:280 |
| ED.whyfired | WhyFiredBlockLive ("WHY IT FIRED": teacher chips, stage chip, Kalman line, "EXPERIMENTAL · attention only") | teachers.json, structure.json, kalman.json, market_state.json | block | "Kalman", "EXPERIMENTAL" | TN.H.exit / MK.eng | EdgeDrawer.tsx:281; PeLinks.tsx:190-217 |
| ED.plan | Plan levels line (trigger ₹pivot, stop ₹stop) from setups plan override (listLine hover) | setups.json plan | text | "trigger" | TD.drw.s.plan | EdgeDrawer.tsx:282 |
| ED.checks | Strip of checks (five signals): 3M RS percentile (≥ leaderRs), Trend Intensity (≥ tiStrong and rising), reactor surge units (strong vs weak closes, 40 sessions), zone position (pivot −x to +y ADR, R:R ≥ minRr), earnings within catalystSess sessions; each with PASS/FAIL, value, bullet chart and text | edge.json stocks[sym].checks, rules (leaderRs, tiStrong, inZoneLoAdr, zoneAdr, minRr, catalystSess), rows rs63Pctile, ind.ti, nA, nD, ext, eSess | 5 bullet charts + units | "RS percentile", "Trend Intensity", "ADR", "pivot", "R:R", "reactor surge" | TD.card.chips RS | EdgeDrawer.tsx:246-250, 283 |
| ED.zone | Annotation string "EDGE: in the entry zone ₹a–b" / "Just above the zone: wait for ..." / "x ADR above the pivot: wait for ..." / "Below the pivot: needs to reclaim ₹p" (annot, used in hero headline) | edge.json stocks[sym].zone, state, ext, pivot | text (chart headline) | "entry zone", "ADR", "pivot" | ED.hero | EdgeDrawer.tsx:251 |
| ED.strip2 | EdgeStrip (sym, theme, rs63, fields, exitPlan) | edge_series + other, see EdgeStrip.tsx (not read) | strip | - | - | EdgeDrawer.tsx:284 (EDGE STRIP child NOT inventoried, see section 0 unresolved) |
| ED.barfi | BarfiPanel (15-min barfi chart names) | barfi_15m.json | panel | - | - | advisor.tsx; EdgeDrawer.tsx:285 |
| ED.groups | StockSetups (leaders.json-based setup rows) | leaders.json | list | - | - | LeaderPanel.tsx; EdgeDrawer.tsx:286 |
| ED.hero.price | "Where is the edge?" price pane (lieflat F17 candlestick, 90 sessions): MA21 (thin line), MA50 (dashed), anchored VWAP lines (from footprint avwap), zone band (ink) or stretch band, labelled rules ENTRY / STOP / +1R / FIRST SUPPLY (when lp or arch context) or STRETCHED > 2 ADR / ZONE / RISK BELOW / PIVOT (edge), tooltip "x ADR from pivot"; headline text (archetype name / "Leader pullback: <status>" / annot) | edge_series/<SYM>.json (o,h,l,c,ma21,ma50,v), edge stocks zone/stretch/risk/pivot, footprint/<SYM>.json avwap, lp / arch plan (lib/snipes, lib/archetypes) | candlestick + bands + labels | "MA21", "EMA", "SMA", "anchored VWAP", "ADR", "STRETCHED", "first supply", "+1R", "archetype", "UR_PULLBACK / STRETCH_SNAPBACK" | TD.drw.s.chart (different renderer) | EdgeDrawer.tsx:254-270 |
| ED.hero.volume | Volume bars 60+ sessions, colour = footprint class (buyers adding / soaking up supply = solid ink; sellers (distribution) = ink; quiet/churning = grey; not measured = hollow dashed), reactor surge triangles ▲ (strong close) / ▽ (weak), "E" marker for earnings day; tooltip: "dd Mon · x M shares", delivery value z, late strength ADR, footprint word, reactor surge | edge_series v, footprint/<SYM>.json strip[].{d,cls,dvz,ls}, edge_series reactorHist | bar plot | "delivery value z", "late strength", "footprint", "reactor", "E" | ED.legend | EdgeDrawer.tsx:138-150, 267 |
| ED.hero.legend | "? Legend" popover: candles (hollow up, solid down), MA21 thin, 50-day dashed, anchored VWAP, entry zone band, volume colour classes with swatches, ▲/▽ reactor, E, strip under the volume, bottom line RS vs Nifty 500 with dot = RS new high | static text | popover | "anchored VWAP", "constructive days", "RS line" | - | EdgeDrawer.tsx:287-294 |
| ED.hero.bottom | Bottom pane: cpPlot (constructive path: "CONSTRUCTIVE 14/20 · WEAK 3/20" label — from lib/constructive cpPlot) and rsPane (RS line vs Nifty 500, RS new-high dots) | edge_series, readings | plots | "CONSTRUCTIVE", "WEAK", "RS line", "RS new high" | TD | EdgeDrawer.tsx:270,298 |
| ED.kpi/tiles | Kpi / Tile / Units / Bullet building blocks; the stock drawer tail (lines 301-548) and EdgeThemeDrawer contain further tiles, theme phase note (PhaseNote: PHASES "TURNING UP" / "POWERING UP" / "FALLING BACK" / "COOLING OFF" with "rel pts vs Nifty 500 (3M, money-weighted)", "d10 in 10 sessions", "rank #r (5D/20D)", "was X a week ago", warn words "Quiet accumulation" / "Distribution", divergence words, "One-stock move: X made N% of the members' gains over 20 sessions"), and footprint/reading panels | edge.json phase.*, see lines 301-548 | - | - | - | EdgeDrawer.tsx:54-75 (PhaseNote), 301-548 not yet inventoried in detail |

PhaseNote (EdgeDrawer.tsx:63-75) is rendered inside EdgeThemeDrawer (lines 301+); its vocabulary is recorded here since it appears on TODAY (theme drawer) and MARKET (theme drawer via MK.p3.drawer -> EdgeThemeDrawer).

### 3.11 Notes (TODAY)
- Rail is always mounted; its v1 block stays closed unless LAB intent "legacy-v1" -> no Focus cards by default.
- Duplicates: stat "Above 50-day avg" = breadthPct (same as TN/MK/MP/CMD); "Nifty 500 today" = monitor.table[0].n500r (same as MK.table).
- Legacy/v1 vocabulary present by default on TODAY: "Legacy market checks", "MARKET STATE" legacy verdict line via RegimeClock compact, "Legacy dip-buy" (full RegimeClock in rail only if classic chosen), "Older leaders list (v1)".

### 3.12 Step 0 additions (8 Nov, UX_TODAY brief): components not inventoried before this brief

Source files read in full for this section: `today/edge/EdgeDrawer.tsx` 301–548, `today/edge/EdgeStrip.tsx`, `today/edge/ArchPanel.tsx`, `today/edge/StockCharacter.tsx`, `today/leaders/LeadersBoard.tsx`, `today/leaders/LeaderPanel.tsx`. Rendered-on-TODAY status checked with grep: `LeadersBoard` is imported nowhere (dead code on TODAY); `ArchPanel`, `EdgeStrip` and `StockCharacter` are reached only through the stock drawer (EdgeStockDrawer, lines 1–300 of EdgeDrawer.tsx, not re-read here).

#### ED.tail: stock drawer tail (EdgeDrawer.tsx:301–417 inside EdgeStockDrawer)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| ED.tail.layer2 | "LAYER 2 ▸ stock character and raw readings" disclosure (open when context exists) | StockCharacter (features.json), ReadingPanel (readings, theme tailwind) | disclosure | "LAYER 2", "readings", "tailwind" | ED.char | EdgeDrawer.tsx:303–305 |
| ED.tail.kpi.price | KPI "PRICE · 1D" ₹close, day % change, 40-session spark | edge_series S.c, rows r.ret 1D | KPI tile | "1D" | TD.drw.s.head | EdgeDrawer.tsx:307 |
| ED.tail.kpi.rs | KPI "RS PERCENTILE" value, "leader" or "needs N" | rows r.rs63Pctile; edge rules leaderRs | KPI tile | "RS PERCENTILE", "leader" | TD.card.chips RS | EdgeDrawer.tsx:308 |
| ED.tail.kpi.ti | KPI "TREND INTENSITY" value 2dp, ▲/▼ rising, 40-session spark | edge stocks ind.ti, ind.tiRising, S.ti | KPI tile | "TREND INTENSITY" | ED.checks TI | EdgeDrawer.tsx:309 |
| ED.tail.kpi.adr | KPI "ADR vs ADRMAX" ind.adr20 %, "max" ind.adrmax | edge ind.adr20, ind.adrmax | KPI tile | "ADR", "ADRMAX" | ED.tail.adrmax | EdgeDrawer.tsx:310 |
| ED.tail.kpi.rvol | KPI "RVOL" ind.rvol20 ×, busy at 1.5× | edge ind.rvol20; S.v spark | KPI tile | "RVOL" | ED.tail.footprint | EdgeDrawer.tsx:311 |
| ED.tail.kpi.reactor | KPI "REACTOR" r.reactor 1dp, "nA▲ nD▼ surges" | rows reactor; edge nA, nD | KPI tile | "REACTOR", "surges" | TD.drw.s.reactor | EdgeDrawer.tsx:312 |
| ED.tail.kpi.dcr | KPI "DCR10" ind.dcr10, strong ≥0.6 / weak ≤0.4 | edge ind.dcr10; S.dcr spark | KPI tile | "DCR10", "closes" | ED.tail.dcr | EdgeDrawer.tsx:313 |
| ED.tail.layer2b | "LAYER 2 ▸ the breakout checklist" (only with context) | StockSetups (leaders.json, LD.stock) | disclosure | "trend template 8/8", "RS line" | LD.stock | EdgeDrawer.tsx:316 |
| ED.tail.forensics | Tile "Why did it fall?" (only when down ≥1 ADR over 3 sessions) verdict FORENSIC_WORDS or "Cause not known yet"; sub "Down x% in 3 days: y daily ranges"; forensic label, damage ADR, distribution share, reason | footprint/<SYM>.json forensics (fp status ok) | tile (text) | "decline_forensics", "ADR", "DISTRIBUTION" | ED.hero.volume | EdgeDrawer.tsx:348–357 |
| ED.tail.beats | Tile "Is it beating its theme and the market?" rebased 120-session lines: stock vs theme vs market; verdict "ahead of / behind its theme by x pts · ahead of / behind the market by y pts" | edge_series S.c rebased; edge.idx.themes[sub], edge.idx.market | line plot | "rebased %" | ED.hero.bottom RS | EdgeDrawer.tsx:358–360 |
| ED.tail.fresh | Tile "Is it fresh or spent?" stretch = close above 21-day average in ADR, 120-session plot, own 250-day percentile; word fresh (≤40th) / in between / spent (≥80th); spent zone shaded above p80, typical line p50, "now" dot | stretchSeries(S, adr20); percentiles own history | band plot | "21-day average", "ADR", "spent zone", "typical" | ED.zone | EdgeDrawer.tsx:361–375 |
| ED.tail.footprint | Tile "What are the big players doing?" 60-session footprint pane (fp ok) or delivery % bars (fallback, delivery bias noted), triangle row for late strength; latest class word, dvz z, ls late strength | footprint/<SYM>.json (latest, dvz, ls, strip); edge ind.deliv, ind.rvol20; S.d | footprint pane | "delivery", "late strength", "z" | ED.hero.volume | EdgeDrawer.tsx:376–382 |
| ED.tail.adrmax | Tile "How big can a day get?" histogram of up-day ranges over 250 sessions, ink = biggest 15%; markers usual / today / ADRMAX; verdict "thrust day" flag | S.greens, edge ind.adr20, todayRange, adrmax, thrust | histogram | "ADRMAX", "thrust day" | ED.tail.kpi.adr | EdgeDrawer.tsx:383–388 |
| ED.tail.dcr | Tile "Are closes strong?" DCR per session 20 sessions; strong ≥0.7, weak ≤0.3 bands; counts | S.dcr; edge ind.dcr10 | dot strip | "DCR", "strong / weak closes" | ED.tail.kpi.dcr | EdgeDrawer.tsx:389–394 |
| ED.tail.surge | Tile "Did surges follow through?" move 5 sessions after each reactor surge (▲ strong, ▼ weak), 40 sessions; verdict "x of y higher 5 sessions later" | edge stocks sf [date, score, dir, fwd] | surge plot | "reactor surge" | TD.drw.s.reactor | EdgeDrawer.tsx:395–397 |
| ED.tail.peers | Tile "Is it the best in its industry?" RS vs Trend Intensity scatter of industry peers (sub-industry highlighted; classic variant); verdict "peers stronger on both" | rowsBy RS and TI; edge stocks ind.ti; industry rows above50 | scatter (PeerScatter) | "RS", "TI", "peers" | ED.checks TI | EdgeDrawer.tsx:398–404 |
| ED.tail.ruler | Tile "Where is the price on the entry ruler?" RISK / PIVOT / ZONE TOP / STRETCHED lines, NOW dot; verdict "in the entry zone" / "below the pivot" / "x ADR above the pivot" | edge stocks risk, pivot, zone, stretch, c, state, ext | ruler | "pivot", "ADR", "entry zone" | ED.zone | EdgeDrawer.tsx:405–413 |
| ED.tail.plan | StockPlan (MORE ▸ panel): "Where is the plan?" 240-px OHLC chart 6 months with BUY / EXIT / TARGET lines, zone band, pivot dotted; volume plot; verdict "Buy ₹ · exit ₹ · target ₹ · R:R" | r.plan entry, stop, target, rr, pattern; S OHLC | candle plot | "R:R", "pivot" | TD.drw.s.plan | EdgeDrawer.tsx:418–427, 318 |
| ED.tail.legacy | "MORE ▸ plan chart and the previous panel": legacy StockPanel rendered inside `ed-legacy` | legacy prop (StockPanel) | disclosure | "previous panel" | TD.drw.s.* | EdgeDrawer.tsx:318 |

#### ED.tail.theme: theme drawer EdgeThemeDrawer (EdgeDrawer.tsx:431–548)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| ED.tail.theme.head | Head: name, meta line "sector › industry · theme · N stocks · ₹X Cr/day" | groups.theme meta, count, turnoverCr | header | "theme", "industry" | TD.drw.g.head | EdgeDrawer.tsx:431, 240 |
| ED.tail.theme.verdict | Verdict stamp + sentence (edge verdict word); Strip of five checks (climb, breadth, units, ratio, top members); "why" list: derived rank up ≥N places in N sessions; ≥N% of members above 50-day average, not falling; strong-close surges > weak, at least N; money-weighted 20-day return above parent's; ≥1 leader member with ≥N/5 signals and ₹N Cr+/day | edge themes[name].verdict, checks, rules (climbPlaces, climbWindow, broadPct, minAccum, tradeablePasses, minAdtvCr) | verdict stamp, strip bullets | "derived rank", "broadPct", "leader", "signals" | TD.card.verdict | EdgeDrawer.tsx:436–440, 462, 465 |
| ED.tail.theme.phase | PhaseNote: phase word TURNING UP / POWERING UP / FALLING BACK / COOLING OFF; "rel pts vs Nifty 500 (3M, money-weighted)", "d10 in 10 sessions", "rank #r (5D/20D)", "was X a week ago"; warn words "Quiet accumulation" / "Distribution"; "One-stock move: X made N% of members' gains over 20 sessions" | edge.phase.themes / .industries [name] | note | "rel pts", "d10", "money-weighted" | TD.card.climb | EdgeDrawer.tsx:54–75, 463 |
| ED.tail.theme.ttline | GroupTTLine tag "N% 8/8" (share of members passing all 8 trend checks) | leaders.json themes[name].pct, names | tag | "8/8" | TD.card.hero gtt | LeaderPanel.tsx:45–47, EdgeDrawer.tsx:464 |
| ED.tail.theme.tailwind | "Theme tailwind" bar (TailwindBar) + sentence g.why | readings groups[kind][name] | bar + sentence | "tailwind" | - | EdgeDrawer.tsx:466 |
| ED.tail.theme.kpi | 7 KPI tiles: RANK #r with ▲/▼ n in 20d and 20-session spark; "1M · MONEY-WEIGHTED" return (members ret 1M weighted by traded value) with parent's 1M; "BREADTH > 50D" b0% with 10-session change and spark; "SURGING NOW" share of members surging, busiest member and reactor, ▲▼ surges; "STRONG TREND (TI)" share with TI ≥ tiStrong; "CHOP (MEDIAN)" median chop score, trending below 50; "VOL. SCORE (WTD.)" weighted vol score | t.rank, t.climb, members rowsBy ret 1M and adtvCr, t.breadth, t.nA, t.nD, edge stocks ind.ti/chop/vscore, rules tiStrong | KPI tiles | "CHOP", "VOL. SCORE", "TI" | TD.card.stats, TD.card.reactor | EdgeDrawer.tsx:470–479 |
| ED.tail.theme.hero | "Is money rotating in? Theme rank (derived, of N) and breadth, N sessions": rank line 200 px (rank = leaders' 63-session return, top 3 / 20%; inverted axis, top 25% band; start-of-window marker; label "MONEY ROTATING IN SINCE ..." or "RANK LOW ... CLIMB TOO SMALL"); breadth step-area 110 px (share above 50-day, broadPct band, surge ticks green / red) | t.rank, t.breadth, t.since, t.sinceTxt, t.climb, rules, reactorHist of members | dual plot | "rank", "50-day", "top 25%" | TD.em.NEW.climb | EdgeDrawer.tsx:441–458, 481–482 |
| ED.tail.theme.top3 | "Top 3 to act on": per member row: symbol, 20-session cumulative line (rebased), VerdictStamp, ₹ price, RS, passes out of 5 dots | t.top [symbol, passes, verdict], rowsBy seq, px, rs63Pctile; edge stocks verdict | list rows | "passes /5", "RS" | ED.verdict | EdgeDrawer.tsx:483–486 |
| ED.tail.theme.details | ThemeDetails: "Is the theme beating its parents?" rebased lines vs market, sector, industry, theme; "Did member surges follow through?" (latest 12, forward 5 sessions); "Who leads and who lags?" 1M return bars (15 best / 15 worst when group > 30); "Where does the move come from?" equal-weight waterfall of 1M return per member; "Who is moving day by day?" 20-session daily-move heat grid sorted by 1M, ▲▼ at ≥1.5%; "Which members are strong and trending?" RS vs TI bubble (bubble = ₹ traded a day, strong+trending corner count); indicator table (Stock, TI, ChopScore, ADR20, ADRMAX, RVOL, DCR, Vol. Score, Signals, Verdict), click header to sort | rowsBy, members, edge stocks ind.ti/chop/adr20/adrmax/rvol20/dcr/vscore/passes, edge idx themes/industries/sectors/market, sf | 6 plots + sortable table | "ChopScore", "ADR20", "ADRMAX", "RVOL", "DCR", "Signals" | TD.drw.g.table, TD.card.chips | EdgeDrawer.tsx:494–547 |
| ED.tail.theme.legacy | MORE ▸ "the previous panel" (legacy GroupPanel) | legacy prop | disclosure | - | TD.drw.g.* | EdgeDrawer.tsx:489 |

#### ED.strip: EdgeStrip (EdgeStrip.tsx, 45 lines; mounted in the stock drawer, EdgeDrawer.tsx:284 per section 3.10)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| ED.strip.floors | "SUPPORT FLOORS": how many of six floors meet under the pullback (21-day average, 50-day average, old ceiling now floor, rising trendline, 20-week average, prior weekly low) as F5 tick row | lib/edges useJlaw (jlaw_edges.json) via floorsOf(fields, row); fields.confluence.present | tick row | "21-day average", "trendline", "20-week average" | ED.hero.price (MA21, MA50 lines) | EdgeStrip.tsx:10, 13–14 |
| ED.strip.rsq | "RS QUALITY": is the strength earned on buying days (rs_quality.json) | lib/edges useRsQuality via rsQualityOf | tick cell | "RS quality" | ED.tail.kpi.rs | EdgeStrip.tsx:7, 13 |
| ED.strip.theme | "THEME STATE": theme_tells.json state and the exit it implies (exitPlan.themeState, exitWhy) | lib/edges useThemeTellsMap via themeStateOf(theme) | tick cell | "theme state", "exit" | ED.tail.theme.phase | EdgeStrip.tsx:7, 13 |
| ED.strip.note | Header line: "Provisional and untested: readings, never gates"; cells render only when their data exists | - | caption | "provisional", "untested" | - | EdgeStrip.tsx:2–4 |

#### ED.arch: ArchPanel (edge/ArchPanel.tsx, 97 lines; opened from an archetype row: dEP, U&R reclaim, IPO, snap-back)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| ED.arch.verdict | Stamp (status word, armed style when ready) + one-line verdict sentence: group word + SAY map (TRIGGER_READY "ready to trigger", STALK "still forming, not ready", WATCH "watch only, no fresh entry", INVALIDATED "the setup broke, nothing to do", EXPIRED, UNBUYABLE) + plan trigger/stop + flush note; the engine's `why` in small text | archetypes.ts (statusLabel, plainTrigger, plainStop, staleTrigger, exitLine) | stamp + sentence | "trigger", "stop", "flush" | TD.drw.s.plan | ArchPanel.tsx:12–14, 66–75 |
| ED.arch.badges | Group tag (os-tag), EvidenceBadge or UntestedBadge, "day N" since anchor, blocked flags "■ <flag>" | GROUP_META, archDef, data.reg | badges | "day N", "blocked" | ED.tail.layer2 | ArchPanel.tsx:76–81 |
| ED.arch.plan | Levels line: trigger price ("entry (reclaim close)" or "buy level"), stop price with riskPct below, room to first supply in R or "open sky" | a.trigger, a.stop, a.firstSupplyR (capR), a.openSky | levels line | "room to first supply", "R" | TD.drw.s.plan | ArchPanel.tsx:82–88 |
| ED.arch.dual | DualRuler: "Two ways in, same R scale": RECLAIM ENTRY vs BREAKOUT ENTRY side-by-side (entry, stop, risk per share %, room in R to first supply, price offset vs entry), PlanRuler bars; "Which is better:" engine verdict (capVerdictR) | a.dualMode reclaimMode / breakoutMode / verdict | twin rulers | "R", "first supply", "reclaim", "breakout" | ED.arch.plan | ArchPanel.tsx:17–47 |
| ED.arch.gates | Gates strip: per archetype gate: name, PASS / NOT YET / FAIL, value, Bullet (ok band), why text | archGates(a, regime) | 5 bullet tiles | "PASS", "NOT YET", "FAIL" | ED.checks | ArchPanel.tsx:49–64, 90 |
| ED.arch.kill | "What would kill it": each invalidation rule, ✖ hit or ○ not yet (invalWord) ; "If it works:" exit line from exitPlan | a.invalidations (rule, hit), a.exitPlan.rule, exitLine | list | "invalidation" | - | ArchPanel.tsx:92–93 |

#### ED.char: StockCharacter (edge/StockCharacter.tsx, 75 lines; Layer 2 inside the stock drawer; features.json, all UNTESTED)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| ED.char.head | "as of <session> · plain words, the numbers are in the hovers" + UntestedBadge | features.json session, status | header | "UntestedBadge" | - | StockCharacter.tsx:55 |
| ED.char.red | "Holds up on red market days": yes / no / about the same (≥ +0.1 / ≤ −0.1 pts vs market on market red days, needs 5 red days) with RedDayBar (signed diverging bar) | features ddr20Excess, ddr20Days (market median under −0.5%) | signed bar | "red market days" | - | StockCharacter.tsx:34–58 |
| ED.char.burst | "Usual burst lasts": median run length in days from past bursts (needs 3) with TickInline | features medianBurstDays, burstRuns | tick row | "burst" | - | StockCharacter.tsx:59–60 |
| ED.char.roundtrip | "Breakouts that failed": round-trips in N breakouts (needs 3), TickInline; yes if 0 of N, no if ≥30% | features roundTrips, roundTripBreakouts | tick row | "round-trip" | - | StockCharacter.tsx:61–63 |
| ED.char.dryup | "Selling dried up on this pullback": yes/no with pullbackVdu % of normal volume; Bullet band ≤0.65× | features vduOk, pullbackVdu | bullet | "×" | - | StockCharacter.tsx:64–66 |
| ED.char.wick | "Candles are clean enough for a breakout stop": wick noise value with bullet band <0.70 | features wickNoise, pullbackOnly | bullet | "wick noise" | - | StockCharacter.tsx:67–69 |
| ED.char.pocket | "Big-volume up day today": pocket pivot yes/no and count in 20 sessions (TickInline of 20) | features pocketPivot, pocketPivot20 | tick row | "pocket pivot" | - | StockCharacter.tsx:70–72 |

#### LD: leaders (leaders/LeadersBoard.tsx, LeaderPanel.tsx)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LD.board | DEAD CODE on TODAY: LeadersBoard (four tabs: Leaders of leaders, RS line new high first, Ready to break out, Momentum bursts), answer sentence, table, Show all N | leaders.json lists (lol, rsnh, ready, mb) via lib/leaders | table | "8/8 trend checks", "RS 90+", "pivot", "RS line" | TD.v1.leaders (LeadersByTheme in focus.tsx is the live list) | LeadersBoard.tsx:1–53 (imported nowhere) |
| LD.stock | StockSetups (LAYER 2 checklist inside the stock drawer): "Trend template" 8 ticks (ttLabel: N/8), "Base" (VCP depth bars, READY / CONTRACTING, volume dry-up bar), "Relative strength line" (rsChg20 %, NEW HIGH FIRST), "Momentum burst" (ch %, day, close in range) | leaders.json stocks[sym] (tt, vcp, rsBefore, rsNh, rsChg20, mb) | 8-tick row + bars + big numbers | "trend template", "VCP", "RS line" | ED.tail.layer2b | LeaderPanel.tsx:8–30 |
| LD.rs | rsPane: RS line vs Nifty 500 (80 px) under the hero bars; RS new-high dots (blue = high first, grey = price also high); label "RS LINE · ● HIGH FIRST" | leaders.json rs series (R.d, R.rs, R.nh, R.pnh) | line plot | "RS LINE", "HIGH FIRST" | ED.hero.bottom (rsPane) | LeaderPanel.tsx:32–43 |
| LD.gtt | GroupTTLine tag "N% 8/8" (group share passing all 8 trend checks; amber at 30%+) | leaders.json themes/industries pct, names | tag | "8/8" | TD.card.hero gtt; ED.tail.theme.ttline | LeaderPanel.tsx:45–47 |

Notes (section 3.12):
- ED.tail.theme.details, ED.tail.kpi.* and ED.tail.layer2 are reached on TODAY only when an edge context exists (edge.json loaded); without it the legacy GroupPanel and StockPanel render (section 3.9).
- Dead code confirmed by grep: `LeadersBoard` (LD.board). `HealthGauge`, `LookRow`, `PlanCard`, `MiniCandles`, `SeqBars` remain as listed in section 3 header.

## 4. MAP (#map)

Routed App.tsx:73 -> `views/map/MapScreen.tsx` (446 lines). Children: `SectorLead.tsx` (45: SectorLead component, tree + classic dot view), `SectorDots` / `RankSlope` / `NewLost` / `ValueTable` / `Tip` / `PlotBox` (all in MapScreen.tsx), `F13NestedTreemap` (lieflat), `ViewToggle` (MP2), `ChartCard` + `F12DumbbellQueue` (RankSlope), `TailwindBar` (readings.json), `EdgeThemeDrawer` / `EdgeStockDrawer` (today/edge/EdgeDrawer.tsx, see TODAY 3.10), `RegimeClock` compact, `HonestyLine`, `Masthead`.
Payloads: `today_slice.json` (MapScreen.tsx:126 - rows, groups.theme/industry, statRow, session), `monitor.json` (useMonitor :14,133 for Nifty 500 window returns via chart.n500 and table[0].n500r), `setups.json` regime (useRegimeEngine :133), `structure.json` (useStructure :107, flowFired lib/chips), `readings.json` (useReadings :115, TailwindBar), `edge.json` (useEdge :124: industries, themes, stocks, phase.{industries,themes,sectors}), `freshness.json` (HonestyLine), `market_state.json` (through RegimeClock compact).
Note: SectorLead.tsx imports `classic` = SectorDots (MapScreen.tsx:384) .

### 4.1 Stat row (MapScreen.tsx:255-262)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MP.stat.regime | RegimeClock compact with legacy text "<S.regime> · <S.sessionsSinceFlip> sessions" and hover "substate <S.substate>" | today_slice.json statRow.regime, sessionsSinceFlip, substate (legacy prop) + setups.json regime + market_state.json | compact clock | "substate", "sessions since flip" (legacy) | TD.stat.regime | MapScreen.tsx:256 |
| MP.stat.netbreadth | "Risers − fallers" ±N | today_slice statRow.netBreadth | stat | - | TD.stat.netbreadth | MapScreen.tsx:257 |
| MP.stat.above50 | "Above 50-day avg" face + hover | setups.json regime.breadthPct | stat | - | TD.stat.above50 | MapScreen.tsx:258 |
| MP.stat.nifty | "Nifty 500 <window>" value = fmtPct(mkt[period]) ; hover "Nifty 500 change over the selected window, from the Market tab series" | monitor.json table[0].n500r (1D) or chart.n500 series over LOOK days (3D..6M) | stat | "Market tab series" | MK.p1 key n500 | MapScreen.tsx:259,134-144 |
| MP.stat.traded | "Traded on the map" ₹ Cr value (sum of uni.ok adtvCr) with sub "20-day avg / day" | today_slice rows adtvCr | stat | "20-day avg / day" | - | MapScreen.tsx:260 |
| MP.stat.edgeInd | "Edge industries" count of industries with verdict EDGE or WATCH (hover "Industries with an EDGE or WATCH verdict from the edge engine") sub "industry the edge engine likes ▸" | edge.json industries[*].verdict[0] | stat | "EDGE", "WATCH", "edge engine" | TD.tb.edge | MapScreen.tsx:261 |

### 4.2 Toolbar (MapScreen.tsx:264-275)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MP.tb.window | Segmented 1D 3D 5D 7D 14D 1M 3M 6M | local | seg | "1D"..."6M" | TD.tb.period | MapScreen.tsx:265 |
| MP.tb.group | Segmented "GROUP": Sector / Industry / Sub-industry | local (resets the stack) | seg | "Sub-industry" | - | MapScreen.tsx:266 |
| MP.tb.colour | Segmented "Colour by": Return / vs Nifty 500 / Phase / Rank change / Unusual activity / Edge / Flow ; "Unusual activity" hover = Reactor definition ("A usual day scores about 3.15; 5.0 or more is a surge. It does not say buy or sell.") | local | seg with hover | "Reactor", "Phase", "Flow" (structure.json), "Rank change" | TD.card.reactor | MapScreen.tsx:267, 28 |
| MP.tb.rankwin | Segmented 5D / 20D (only when Rank change) | local | seg | "5D", "20D" | MP.slope | MapScreen.tsx:268 |
| MP.tb.find | Input "find ticker / industry" (Enter opens stock or industry) | local | input | - | - | MapScreen.tsx:269 |
| MP.tb.theme | Select "Theme filter": all themes + sub-industries (count>0) | today_slice groups.theme | select | "theme" | - | MapScreen.tsx:270 |
| MP.tb.universe | Select "Universe": all stocks / recent IPOs (1Y) (ipoSess <= 252) | today_slice rows id.ipoSess | select | "recent IPOs (1Y)" | IPO screen | MapScreen.tsx:271 |
| MP.tb.liq | Select "Minimum traded value": any size / ≥ ₹0.5 Cr/day / ≥ ₹2 Cr/day / ≥ ₹10 Cr/day ; with dim/hide seg | today_slice rows adtvCr | select + seg | "₹0.5 Cr/day" | MP.legend.excl | MapScreen.tsx:272-273 |
| MP.tb.reset | "reset" link (when any filter active) | local | link | - | - | MapScreen.tsx:274 |

### 4.3 Legend and crumbs (MapScreen.tsx:277-288)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MP.legend.crumbs | Breadcrumb: ALL / SECTOR / INDUSTRY / SUB-INDUSTRY (or "MORE" title) clickable | local stack | crumbs | - | - | MapScreen.tsx:278 |
| MP.legend.area | "AREA = 20-day traded value, ₹ Cr/day" | today_slice rows adtvCr | key text | "20-day traded value" | - | MapScreen.tsx:279 |
| MP.legend.colour | COLOUR key per mode: Edge verdict chips (EDGE, WAIT, WATCH, CHECK, NO EDGE); Phase chips (TURNING UP, POWERING UP, FALLING BACK, COOLING OFF, FEW STOCKS under 4) with sub-text; Rank ramp "fell → climbed" with 5D/20D; Unusual activity chips "none / some / 20%+ / 40%+"; Flow: "structure.json not served yet" or "stock tiles with funds or promoters buying (untested)"; Return ramp "−x% → +x%" | edge.json, structure.json, today_slice | key chips | "EDGE", "WAIT", "WATCH", "CHECK", "NO EDGE", "TURNING UP", "POWERING UP", "FALLING BACK", "COOLING OFF", "FEW STOCKS", "funds or promoters buying (untested)" | MP.tile.* | MapScreen.tsx:280-285 |
| MP.legend.excl | "N unmapped · M no turnover · K filtered — not drawn" (hover lists first 20 no-turnover symbols) | today_slice rows | caption | "unmapped", "no turnover", "not drawn" | - | MapScreen.tsx:287 |

### 4.4 Treemap (F13 nested treemap, MapScreen.tsx:290-322)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MP.tm.area | Tile area = 20-day traded value (adtvCr) per sector / industry / sub-industry / stock ; "+N more" folded tile for tiles too small (<46x30 px) | today_slice rows (ind, sub, sector, adtvCr) | nested treemap (squarify) | "folded" , "+N more" | - | MapScreen.tsx:82-94, 200-225 |
| MP.tm.head | Block head: sector name + sub (= cr(total ₹ Cr)) or thin header for industry/sub level; value label "▲/▼ x.x%" in the block head = block return for period | groups (sector aggregate tw via twRet) | block head | - | - | MapScreen.tsx:206, 212, 218, 294-296 |
| MP.tm.tile.value | Tile value label: fmtPct(return, 1) for period (default), or colour=rel: return minus Nifty 500 ; colour=reactor: stock reactor score (1 dp) or "N% surging" for groups; colour=rank: "▲/▼N · #rank" (rk5 or rk20) ; colour=phase: phase word or "few stocks" | rows ret[period], groups.win[period].tw (indItem/subItem use group tw), reactor, surge (surgeOf), pi.rk5/rk20/rk, pi.ph | tile text | "rank #", "few stocks" | TD.row ret | MapScreen.tsx:300 |
| MP.tm.tile.name | Tile name with ▲/▼ sign glyph (colour-blind rule), hidden when tile < 90 px or < 36 px in NEW mode | - | tile label | - | - | MapScreen.tsx:299 |
| MP.tm.tile.fill | Fill colour: return ramp (−SPAN% … +SPAN%, SPAN by period 3%..30%), or edge verdict fill, reactor colour (≥5 BLUE, ≥4, ≥3.15, usual), surge colour (≥40 %, ≥20 %, >0), phase colour (phase fill), rank ramp, flow (ink if flowFired) | computed | fills | - | MP.legend.colour | MapScreen.tsx:162-170, 39-52 |
| MP.tm.hover | Hover card (Tip): group/stock name + parent; 8-window return table 1D..6M (money-weighted for groups); "₹ Cr/day · vs Nifty 500 ±x · reactor x (stock) or "N% surging · busiest <stock> r" (group) · N stocks"; edge verdict stamp; phase line + "was <phase a week ago>"; "rank #r/n · ▲/▼ in 5D · ▲/▼ in 20D"; warn words (Quiet accumulation / Distribution); divergence words; one-stock move line | today_slice, edge.json phase/industries/themes (pi.*), groups win | tooltip | "rank #", "5D", "20D", "Quiet accumulation", "Distribution", "One-stock move", "phase" | TD.drw.g / MK.p2 | MapScreen.tsx:353-373 |
| MP.tm.click | Click tile: industry -> industry level; sub -> sub level (theme panel on head click); stock -> stock drawer; "+N more" -> list of small tiles | - | action | - | - | MapScreen.tsx:230-237 |
| MP.tm.overlay.ul | (NEW view MP2) per-tile breadth underline: width = share of member stocks up in the period (title "x of y members up (pct%)") ; hatched overlay with title "one stock made most of the move" when edge.phase.one | today_slice rows ret[period] for members (breadthBy), pi.one | underline + hatch | "members up" | TD.row.up | MapScreen.tsx:306-321 |
| MP.tm.value.topN | Value labels only on the 8 largest moves (NEW); CLASSIC shows all | derived topKeys | labels | - | - | MapScreen.tsx:244,300 |
| MP.tm.view | ViewToggle MP2 (NEW / CLASSIC) | local | toggle | "NEW", "CLASSIC" | - | MapScreen.tsx:242,292 |
| MP.tm.bread | Breadcrumb-level head text "<n> sub-industries · <n> stocks · ₹ Cr"; industry header click opens INDUSTRY EDGE PANEL ▸ link; theme header "THEME EDGE PANEL ▸" | - | link | "EDGE PANEL" | MK.p3.drawer | MapScreen.tsx:218-221, 295 |
| MP.tm.tailwind | TailwindBar (readings.json groups.theme/industry[name]) for industry/sub level tiles | readings.json | bar | "TailwindBar" (readings) | - | MapScreen.tsx:295 |

### 4.5 Rail (MapScreen.tsx:323-327)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MP.rail.nl | "What changed this week?" NEW ▲ n and LOST ▼ n lists (≤5, "show all" 30): entries kind SEC/IND/SUB, name, event text: "EDGE verdict", "lost EDGE", "powering up"/"turning up"/"falling back", "top 25 (#r)", "left top 25 (#r)" | edge.json phase.{sectors,industries,themes} (edge, edgeWk, ph, phWk, rk, rkWk, rk5) | list | "EDGE verdict", "POWERING UP", "TURNING UP", "FALLING BACK", "top 25" | MP.tm.hover phase | MapScreen.tsx:427-446, 324 |
| MP.rail.sector | SectorLead (SECTOR LEAD): sector rows with bar, value at end, sorted ; CLASSIC = SectorDots | today_slice groups / tree | bars | "SECTOR LEAD" (see SectorLead.tsx header) | MK.p2 | MapScreen.tsx:325; SectorLead.tsx:1-45 |
| MP.rail.dots | SectorDots "Which sectors lead?" — dot plot of 1D (ink filled), 1M, 3M (paper dots) per sector, sorted by 1M, click the label opens the sector | today_slice (tree aggregates ret) | dot plot | "1D / 1M / 3M" | MP.sector.lead | MapScreen.tsx:384-397 |
| MP.rail.slope | RankSlope "Which industries are rising?" (toggle industries | sub-ind.): F12 dumbbell of rank 20 sessions ago (hollow) → now (solid), top 8 climbers, title "<n> climbed <c> places in 20 sessions; <k> ... climbed 10 or more", sub text "hollow dot = rank 20 sessions ago · solid dot = rank now (1 = strongest, right) · one bead = N places · top 8 climbers by 3-month strength · 3+ stocks"; row label + delta; verdict in hover | edge.json industries|themes rank[] and verdict[0], groups count | dumbbell | "rank", "3-month strength", "places" | TD.card.climb | MapScreen.tsx:399-414, 326 |

### 4.6 Value table, footer, drawers

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MP.table | `details` "READ ALL VALUES ▸ N stocks|sub-industries|industries|sectors|tiles at this level (every tile, including the small ones)" ; sortable table columns: Name, Parent, ₹ Cr/day, 1D, 1M, 3M, "vs N500 1M", Surging (reactor or surge %), Edge (stamp) ; rows click -> open | items at current level | sortable table | "READ ALL VALUES", "vs N500 1M" | every tile value | MapScreen.tsx:330-333, 416-425 |
| MP.footer | Analytics tool disclaimer (same wording as TD.footer) | static | footer | - | TD.footer | MapScreen.tsx:334 |
| MP.hon | HonestyLine screen map: "What: where today's money went · Do: find the groups that led · Producing ... · N rows (today_slice.json)" | SCREEN_FILES.map | status line | - | CH.hon | MapScreen.tsx:254 |
| MP.drw.theme | EdgeThemeDrawer for sub-industry: meta "sector › ind · sub-industry · N stocks · ₹x Cr/day" + legacy "The previous panel is on Today." | edge.json themes[name] | drawer | "sub-industry" | TD.drw.edge | MapScreen.tsx:339-341 |
| MP.drw.industry | EdgeThemeDrawer for industry: meta "sector · industry · N stocks · ₹x Cr/day" | edge.json industries | drawer | "industry" | MK.p3 drawer | MapScreen.tsx:341-343 |
| MP.drw.stock | EdgeStockDrawer (see TD 3.10) | edge.json stocks, today_slice rows | drawer | - | TD.drw.s | MapScreen.tsx:344-345 |

### 4.7 Map notes
- Map legend on COLOUR "Edge" uses EDGE_FILL: EDGE, WAIT, WATCH, NARROW, CHECK, THIN, NO EDGE (fill map lines 52).
- Dead code in MapScreen: none flagged; `PlotBox` in MapScreen (375) is local (used by SectorDots).
- Unresolved: `SectorLead.tsx` body was read only via its header (lines 1-2 in grep); its inner rows are not inventoried (45 lines; see section 0 unresolved list).
## 5. RADAR (#radar)

Routed App.tsx:69 -> `views/radar/RadarScreen.tsx` (278 lines). Data: `cluster_radar.json` via `useRadar()` (lib/radar.ts:19 fetch) with fields lenses.{sub,super,emergent,industry}.groups[], microClusters[], rrg, meta.{status,session}, history.{dates, groups[id].score[] / rank[]}; `today_slice.json` (RadarScreen.tsx:216) for up20 cells per group and member traded value; `presence.json`/`theme_tells.json` via ThemeTells; `structure.json`/`StockPanel` (components/stock/StockPanel, separate from TODAY's local StockPanel); `?eng=` filter via useEngFilter (teachers.json through PeLinks).

Lenses (RadarScreen.tsx:35, segmented): Sub-industry "The 87 ranked sub-industries (5+ liquid stocks)", Theme "Hand-made super-themes (config/super_themes.json)", Data-found "Clusters found from the data", Industry, Micro "Groups under 5 stocks: shown, never ranked", Illiquid "Groups whose big movers trade under Rs 1 Cr a day: not scored". (Note the hard-coded "87" in the tooltip.)

### 5.1 Chrome

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| RD.hon | HonestyLine radar: "What: which groups move together · Do: watch the group before its names · Producing: not yet proven (unproven=nothingProven(cluster_radar_states)) · N rows (cluster_radar.json)" | SCREEN_FILES.radar | status line | "not yet proven" | CH.hon | RadarScreen.tsx:240 |
| RD.ef.pill | "Showing: <setup label>" pill with ✕ when ?eng= set | teachers.json via useEngFilter | pill | setup words | MK.eng.switch | RadarScreen.tsx:241 |
| RD.note | Status word: formatMaturityWord(meta.status).face + EvidenceBadge cluster_radar_states | cluster_radar.json meta.status | caption + badge | "EvidenceBadge", maturity words | - | RadarScreen.tsx:244 |
| RD.lens.* | Lens segmented (6) with tooltips above | local | seg | "Data-found", "Micro", "Illiquid", "87 ranked" | - | RadarScreen.tsx:35,243 |

### 5.2 ThemeTells (rendered before Seismograph; file views/radar/ThemeTells.tsx, 149 lines, NOT inventoried in detail - see section 0)
Data: theme_tells.json (ThemeTells.tsx:25). Mounted at RadarScreen.tsx:247.

### 5.3 SEISMOGRAPH panel (RadarScreen.tsx:248-253; Seismograph wrapper 75-83)

Wrapper toggle: NEW = GroupConstellationPanel (views/radar/GroupConstellation.tsx, 361 lines, NOT inventoried in detail), CLASSIC = SeismographHeat (RD2 heat strip), DOT HEAT = SeismographClassic (F10). Default NEW.

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| RD.seis.new | NEW: group constellation (industry groups by momentum and breadth), also embedded in MK.sector.new | cluster_radar.json lenses + today_slice | constellation | "constellation" | MK.sector.new | GroupConstellation.tsx (unresolved detail) |
| RD.seis.heat.title | "N of the top M groups are moving together; the biggest spike was <group> on <date>" (or "No unusual activity in the top groups") | cluster_radar.json groups state (ACTIVE/EMERGING count), history.groups[id].score (peak) | card title | "moving together", "spike" | RD.seis.dot.title | RadarScreen.tsx:58 / 92 |
| RD.seis.heat.sub | "cell = % of members up that session · underline = a run of 3+ sessions together · dot = unusual score 2 or more · ringed dot = biggest spike · last 20 sessions" | static | caption | "unusual score", "run of 3+" | - | RadarScreen.tsx:60 |
| RD.seis.heat.cells | HeatStrip (share mode), per group x 20 sessions: cell = % members up (today_slice groups up20 by name; hatched where missing) ; underline run; dot (unusual score >= 2, title "<date>: unusual score x.x") ; ringed dot = peak | today_slice groups.*.up20; cluster_radar history.groups[id].score[] | heat strip | "stocks-up share" | RD.seis.dot.cells | RadarScreen.tsx:41-70 |
| RD.seis.heat.sort | Sort toggle "together in last 5" / "rank today" (sorted by mean stocks-up over last 5 sessions) | local | toggle | "together in last 5" | - | RadarScreen.tsx:61-62 |
| RD.seis.heat.row | Row label plainName(group) and end word = state word (stateWord(state).word) ; hover "<name>: <state word>. Score x." | cluster_radar groups[].state, .score, .n | row | state words (see RD.life) | RD.life row | RadarScreen.tsx:52-56 |
| RD.seis.dot.title | "<k> of top M groups moving together; biggest spike ... on <date>" | as above | card title | - | RD.seis.heat.title | RadarScreen.tsx:92 |
| RD.seis.dot.sub | "dot area = how unusual · tiny dot = normal or quieter · dashed ring = biggest spike · ink frame = moving together · last 30 sessions" | static | caption | "dashed ring" | - | RadarScreen.tsx:94 |
| RD.seis.dot.names | Left column: plainName(group) + state chip (stateWord word and cls; QUIET muted); hover: "<name>: <tip> Score x." | cluster_radar groups[].state, .score | names list | state chip words | RD.life | RadarScreen.tsx:97-100 |
| RD.seis.dot.cells | F10 dot heat 30 sessions x groups: dot area = unusual score; 'normal or quieter (v)' title below 0 ; ring = peak ; ink frame = ACTIVE/EMERGING | cluster_radar history.groups[id].score (last 30) | dot grid | "unusual score" | RD.seis.heat.cells | RadarScreen.tsx:102-103 |
| RD.seis.dot.dates | Date labels 0,5,10,15,20,25,last | dates | axis | - | - | RadarScreen.tsx:88 |

### 5.4 Micro / Illiquid lists (instead of Seismograph when those lenses are selected; RadarScreen.tsx:251-252)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| RD.micro.row | Row: plainName, "N stocks", tick bar of unusual score (one tick = 0.25, of 4) with score text, title "Not ranked: a group this small is not a trend." | cluster_radar microClusters[] (name, n, score) | tick row | "not ranked" | - | RadarScreen.tsx:251 |
| RD.illiq.row | Row: group name, "N movers not scored", top 3 symbol names (illiquid.top[].s); title = illiquid.warning | cluster_radar groups[].illiquid.{count, top[], warning} | row | "not scored", "Rs 1 Cr a day" (lens tooltip) | - | RadarScreen.tsx:252 |

### 5.5 LIFECYCLE board (RadarScreen.tsx:254-257; wrapper 149-157)

Toggle RD3: NEW = LifecycleHeat (rank heat strip), CLASSIC = LifecycleClassic (G21 rank strip).

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| RD.life.title | "N groups are starting to move or moving together, M are losing steam" (count EMERGING + ACTIVE, EXIT_WATCH) | cluster_radar groups by state | card title | "EMERGING", "ACTIVE", "EXIT_WATCH" words | RD.seis title | RadarScreen.tsx:117 |
| RD.life.sub | "one cell per session, last 20 · darker = higher rank (1 = most unusual) · top 10% in ink · end = rank now and places climbed (▲) or fallen (▼) · sections = state now" | static | caption | "rank (1 = most unusual)" | - | RadarScreen.tsx:120 |
| RD.life.section | Section per state in STATE_ORDER (up to 4 groups each): section head = state word + count "N groups" | cluster_radar groups[].state (stateWord lib/radar) | section head | state words (DORMANT, QUIET, EMERGING, ACTIVE, EXIT_WATCH words per lib/radar) | RD.seis.dot.names | RadarScreen.tsx:121-142 |
| RD.life.row | Row: plainName, rank heat cells (20 sessions, rank from history.groups[id].rank), end "#rank now ▲n/▼n" (places climbed/fallen across the strip), title "<name>: <state>. Rank by unusual activity: #r now." | cluster_radar history.groups[id].rank[] | HeatStrip rank mode | "#rank", "places" | RD.seis rows | RadarScreen.tsx:124-134 |
| RD.life.key | Colour key: top 10% / upper / lower | static | legend | "top 10%" | - | RadarScreen.tsx:143 |
| RD.life.classic.title | G21: "N groups ... M losing steam" ; cells every 5th of last 25 sessions (6 date columns d/m) with rank digits ; ▲▼ at end ; cuts 3,10,25,60 | cluster_radar history.groups[id].rank | rank strip | "cuts" | RD.life.row | RadarScreen.tsx:159-172 |

### 5.6 TREEMAP (RadarScreen.tsx:259-262, Treemap 176-195)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| RD.tm.title | "Most unusual today: <group> (score x.x); biggest by money: <group>" | cluster_radar sub lens groups (score), today_slice rows adtvCr per member | card title | "unusual" | - | RadarScreen.tsx:179 |
| RD.tm.sub | "area = traded value · stronger shade = more unusual today against the group's own normal · 40 biggest ranked sub-industries" | static | caption | "own normal" | - | RadarScreen.tsx:181 |
| RD.tm.tile | Tile per group (up to 40 ranked sub-industries, rank != null, not small): name (plainName), value = unusual score (1 dp), shade by score ((score+1)/5 ink ramp) | cluster_radar lenses.sub.groups[] (score, rank, smallN, members, name) | treemap | "unusual score" | RD.seis dot | RadarScreen.tsx:234,261; 183-194 |

### 5.7 GROUP DETAIL card (RadarScreen.tsx:263-273)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| RD.det.name | h2 = plainName(group); state chip (stateWord word + cls) | cluster_radar group.name, group.state | header | state words | - | RadarScreen.tsx:264 |
| RD.det.buyers | "Big buyers adding": TickInline "k/n" (one tick = one stock) with hover "delivery value z at or above 1 on an up day with late strength at or above 0"; title "Big buyers adding in k of n stocks" | cluster_radar groups[].metrics.accBreadth.{k,n} | tick row | "delivery value z", "late strength" | TD.card (none) | RadarScreen.tsx:267 |
| RD.det.sellers | "Big sellers": TickInline k/n; hover "unusual volume with weak closes" | cluster_radar groups[].metrics.distBreadth.{k,n} | tick row | "weak closes" | - | RadarScreen.tsx:268 |
| RD.det.excess | Excess returns bars 1d, 3d, 5d, 10d, 20d: value "▲ +x.x" / "▼ −x.x" (points), bar left/right of zero; hover "Group median return minus the market median, percentage points. Solid bar right of the line = ahead, hatched bar left = behind." | cluster_radar groups[].metrics.excess {1d,3d,5d,10d,20d} | 5 bars | "excess", "median minus market median" | MK / TD "vs Nifty" | RadarScreen.tsx:197-205, 269 |
| RD.det.leaders | Up to 4 leader buttons (symbol, " · extended" when chasing; hover = leaders[].hint) → opens StockPanel ; or "no leaders listed" | cluster_radar groups[].leaders[].{s, hint, chasing} | buttons | "extended" | TD leaders | RadarScreen.tsx:270 |
| RD.det.empty | "No groups in this lens." / "Loading…" | - | empty | - | - | RadarScreen.tsx:272 |

### 5.8 Other radar children on the screen
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| RD.rrg | RadarRRG (Relative Rotation Graph panel, RadarScreen.tsx:258; RadarRRG.tsx 90 lines NOT inventoried in detail) | cluster_radar rrg / meta.rrg, history sessions count | RRG quadrant chart | "RRG" (to verify in RadarRRG.tsx) | MK sector | RadarScreen.tsx:258 |
| RD.stock | StockPanel (components/stock/StockPanel.tsx) opened by leader buttons, slice passed in | today_slice rows, setups? (not inventoried) | drawer | - | TD stock drawer | RadarScreen.tsx:275 |

### 5.9 RADAR notes
- Radar list file (RadarList.tsx, 68 lines) is imported only by RadarScreen? Not imported by RadarScreen.tsx (grep showed RadarList imports Treemap from RadarScreen; no importer found for RadarList in the App). Treat as orphan unless verified.
- Duplicates: "unusual" activity vocabulary on RADAR = COMMAND "unusual" / TONIGHT "unusual buying" (same concept, different source: presence.json vs cluster_radar.json). "Stocks up each session" = TD row heat cells (same up20 source).
### 5.10 Step 0 additions (RADAR, UX brief 7, 8 Nov): components read before the RADAR edit

Read in full before editing: `views/radar/RadarScreen.tsx`, `views/radar/ThemeTells.tsx`, `views/radar/RadarRRG.tsx`; read for visible strings and props: `views/radar/GroupConstellation.tsx`, `components/stock/StockPanel.tsx` (17 lines; the drawer body is `EdgeStockDrawer`, inventoried in section 3.10).

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| RD.tells.lead | Headline "N theme(s) is/are rolling over (names), ... none is warming up early" | theme_tells.json themes (leadSentence) | h2 + UntestedBadge stamp "NOT YET PROVEN" | "rolling over", stamp | RD.hon | ThemeTells.tsx:69-79, 113 |
| RD.tells.sub | "Trending: N, ... · Fade-prone: N (buy dips, not breakouts) · N themes scored · built on <date> data" | theme_tells.json | caption | "Fade-prone" | - | ThemeTells.tsx:77, 114 |
| RD.tells.legend | "exit signs:" + four sign names with tips | static | legend | "exit signs" | RD.tells.row | ThemeTells.tsx:117-118 |
| RD.tells.head | Column head 1 2 3 4 (sign positions) | static | numbers | - | - | ThemeTells.tsx:121 |
| RD.tells.row | Row: theme name + n stocks; badge chips (ROLLING OVER / TRENDING / SILENT SURGE / EARLY ROTATION / FADE-PRONE); four-dot F10 exit-sign heat; "k/4"; why-line (Take profits fast / Tighten stops / Let it run / Standard exits) | theme_tells.json exitPressure, tag, silentSurge, preRotation | row with dots | "TRENDING", "EARLY ROTATION", "FADE-PRONE", "exit signs" | RD.rrg (sign words) | ThemeTells.tsx:34-41, 125-135 |
| RD.tells.members | Member list: symbol, role (leader/challenger/laggard), stage, exit word (FAST/TIGHTEN/LET RUN/STANDARD), spike-no-news veto | theme_tells.json members[] | sub-rows | "laggard", "veto" | RD.sp | ThemeTells.tsx:81-101 |
| RD.tells.more | "Show all theme tells (N)" / "Show N more themes" / "Collapse" | local | buttons | - | - | ThemeTells.tsx:142-144 |
| RD.const.title | "<date>: N groups rising together, N falling together, N mixed. Strongest riser: <group> (+x% with y% of members up)." | cluster_radar / today_slice model via useConstellation | readout line | "mixed" | RD.seis.heat.title | GroupConstellation.tsx:148-149 |
| RD.const.play | Play / pause button "▶ Play N sessions", session range slider, "Always show trails" | local (playback) | buttons | - | - | GroupConstellation.tsx:126, 139-142 |
| RD.const.legend | "rising / falling / bubble size = members" (hidden when compact) | static | legend | - | - | GroupConstellation.tsx:144 |
| RD.const.sub | Caption: "up = share of its members rising (5-session mean). Bubble size = members. Member dots orbit a bubble once member history covers the window." | static | source note | "5-session mean" | - | GroupConstellation.tsx:2 |
| RD.const.svg | Scatter: x = symlog 5-day group return (ticks -20..10), y = share of members rising, labels for the furthest groups, quadrant captions "RISING TOGETHER", "MOSTLY UP DAYS, NET DOWN" | cluster_radar + today_slice | scatter (hero) | "symlog" | RD.seis.heat | GroupConstellation.tsx:50-51, 155-160 |
| RD.const.empty | "Loading groups." / "Group constellation did not load (err)." | - | empty | - | - | GroupConstellation.tsx:28, RD-CONST |
| RD.rrg.title | "Relative Rotation Graph (RRG)" + sub "x = ratio · y = momentum · score-based vs the other groups, PROVISIONAL" | cluster_radar rrg[] | h2 + sub | "RRG", "PROVISIONAL", "momentum", "ratio" | RD.tm | RadarRRG.tsx:31-37, 52-58 |
| RD.rrg.quad | Quadrant captions LEADING / WEAKENING / LAGGING / IMPROVING (uppercase) | static | plot labels | quadrant words | - | RadarRRG.tsx:65-74 |
| RD.rrg.dot | Dot per group (ratio, momentum) with name label; title "<name>: ratio x, momentum y" | rrg[] | scatter | "ratio", "momentum" | - | RadarRRG.tsx:76-96 |
| RD.rrg.empty | "needs 30 sessions of group strength; has N" (or "rrg[] builder is not built yet") | history sessions | empty | "rrg[]" | - | RadarRRG.tsx:17-25 |
| RD.sp | StockPanel drawer (sm-drawer ed-drawer, role dialog, aria-label = symbol); body = EdgeStockDrawer with the slice row and edge verdicts | today_slice rows + edge | drawer | edge verdict words | ED.tail.* | components/stock/StockPanel.tsx:8-13 |

Step 0 result: no datapoint in these files is removed by this brief. Items that leave the face: heat strip (RD.seis.heat.* to drawer), DOT HEAT (RD.seis.dot.* to LAB > Retired), CLASSIC rank strip (RD.life.classic.* to LAB > Retired), treemap, RRG and group detail (to drawers). Each keeps its ids.

## 6. COMMAND (#command)

Routed App.tsx:68 -> `views/command/CommandScreen.tsx` (163 lines). Mount order (CommandScreen.tsx:145-152): Masthead -> HonestyLine (C-HON) -> TopBand (C-BAND) -> PresenceWheelPanel (C-PH family, from `PresenceWheel.tsx`, 240 lines, NOT inventoried in detail, section 0 unresolved) -> SnipeTable (C-LP, "STRONG STOCKS THAT DIPPED") -> OtherSetups (OtherSetups.tsx, 53 lines, NOT inventoried in detail) -> GroupsCard (GroupsCard.tsx, 96 lines, NOT inventoried in detail) -> EdgeStockDrawer (drawer).
Files not on this screen: `PresencePanel.tsx` (UNUSUAL BUYING old panel, 75 lines: CommandScreen does not import it; it uses DecisionRow/ExcBar/unusualRows and is an orphan candidate), `PullbackMap.tsx` (45 lines, no import from CommandScreen; orphan candidate), `RowSpark.tsx` (41 lines, imported: row spark in SnipeTable), `TopBand.tsx` (imported).
Payloads: setups.json (regime, snipes via useRegimeEngine RegimeClock.tsx:34), snipe_ledger_summary.json (RegimeClock.tsx:35), presence.json (usePresence CommandScreen.tsx:120), decisions.json (useDecisions), freshness.json, today_slice.json (CommandScreen.tsx:130), cluster_radar.json (:130), alerts.json (:130), positions_copilot.json (:131), edge.json (useEdge), presence_weights.json (:124), archetypes.json (useArchetypes), event guard (useEventGuard: event_guard.json), rs_quality.json (useRsQuality lib/edges), jlaw_edges.json (useJlaw lib/edges), market_state.json (TopBand :30 via usePeDoc), structure.json (via EdgeDrawer / PresenceWheel).

### 6.1 Chrome

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| CM.hon | HonestyLine: "What: every live name, all lanes · Do: watch, nothing is ready | N can be bought, see the pullbacks · Producing (unproven=nothingProven lp_post_flush, cluster_radar_states → 'not yet proven') · N rows · built ..." | HonestyLine | "lanes", "not yet proven" | CH.hon | CommandScreen.tsx:146 |
| CM.engine | EngineStateLineLive inside TopBand: market state head + sub from market_state.json and teachers.json | PeLinks.tsx:221 | link line | "router", "setup switches" | TN.engine.line | TopBand.tsx:38 |

### 6.2 TOP BAND / regime band (TopBand.tsx:28-45; element C-BAND)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| CM.band.ticks | PhaseTicks (12 ticks, w 150) for sessions since the flush: market_state.json days_since_flush.value (phase "PHASE" mode) else setups regime.daysSinceFlush ; title "Sessions since the last flush (market_state.json)" | market_state.json, setups.json | tick strip | "flush" | MK.hero.regime, TD.stat.regime | TopBand.tsx:39 |
| CM.band.breadth | "<N> in 100 rising (<breadthWord>)" (bold N, word = weak/mixed/strong per glossary breadthWord) ; "breadth not read" when null ; hover formatBreadthPrint(breadthPct,"above50").hover | setups.json regime.breadthPct | text | "rising", "weak" | TN.W.gauge, MK.hero.gauge, TD.stat.above50, MP.stat.above50 | TopBand.tsx:40 |
| CM.band.brake | Size word (sizeWords(sizeMult, brake).face, e.g. "full / half / zero size") with class is-on when brake active; hover = sizeWords.hover + brakeLine(brake) + "Why: <brake.reason>." ; suffix "▸why" | setups.json snipes.sizeMultiplier, snipes.brake (or snipe_ledger_summary.json brake) via regimeSay | text | "brake", "▸why", size words | TN.W.brake, CM.lp.right | TopBand.tsx:41 |
| CM.band.older | Hover on band: "older label: <regime.label or state>" | setups.json regime.label | hover | "older label" | MK.hero.regime | TopBand.tsx:37 |

### 6.3 SNIPE TABLE: "STRONG STOCKS THAT DIPPED" (SnipeTable, CommandScreen.tsx:61-113; section C-LP)

Card header and constants:

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| CM.lp.title | h2 "STRONG STOCKS THAT DIPPED · N · M ready" or "No strong stock dipped today" | setups.json snipes.candidates (count, status ACT count) | h2 | "STRONG STOCKS THAT DIPPED", "ready" | CM.hon call text | CommandScreen.tsx:79 |
| CM.lp.evidence | EvidenceBadge "lp_post_flush" (evidence stamp: LEADER PULLBACK post flush, tested verdict) | evidence registry (evidence_cells / lab) | badge | "lp_post_flush" (hover) | LAB LP block | CommandScreen.tsx:79 |
| CM.lp.sub | "Watch only until proven." / "None today." / flush note "Flush day: no new buys today. The list shows what to stalk for the next 1–2 days." | regime state FLUSH | caption | "stalk", "proven" | - | CommandScreen.tsx:66,80 |
| CM.lp.right | Size word (sizeWords) bold + "· risk N%" ; hover: "Capital X, risk Y% per trade, max open heat Z%. Size multiplier ×M comes from the regime and the brake." | setups.json snipes.sizing.{capital, riskPct, maxOpenHeatPct}, snipes.sizeMultiplier | caption | "max open heat", "size multiplier ×" | CM.band.brake | CommandScreen.tsx:81-82 |
| CM.lp.const | Constants row (said once): mode "All N watch only" / "N in the buy window · M watch only"; "Exit check: day-3 close if it has not gained half its risk, else day 5" (or "hover a row"); size word when qty is 0; "Tested on 2021–26 sell-offs" | snipes candidates plan.timeStop.date, plan.size.shares | constants line | "day-3 close", "half its risk", "2021–26 sell-offs" | - | CommandScreen.tsx:74,83 |
| CM.lp.head | Column headers: "# Stock", "Action" (what to do now: buy trigger and event guard), "Leader quality" (3M strength vs all stocks and whether earned on buying days), "Support · 20 days ◆ ▲ ■" (floors under the pullback + 20-session hairline; ◆ delivery well above usual, ▲ close lifted late, ■ closed near high), "Stop → entry → one risk up" (one risk = distance to stop; dark run = room before first supply) | static | table head | "◆ ▲ ■", "one risk", "first supply" | - | CommandScreen.tsx:85 |

Row (per candidate, CommandScreen.tsx:86-107):

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| CM.lp.rk | Rank number (1..n) and symbol (bold); hover = theme | snipes.candidates[].s, .theme | text | - | TD.card.chips | CommandScreen.tsx:93 |
| CM.lp.badge.buy | "BUY WINDOW" chip (ACT rows only; data-act hook) ; hover whyStatus: "Buy window: enter at today's close (next open also works, untested). Stop = 5-day low. Sell at the day-3 close if it is under +0.5R, otherwise at day 5." / flush / brake / "Watch only: today is not a buy day for this setup." | snipes candidate status | chip | "BUY WINDOW", "+0.5R", "5-day low", "day 5", "untested" | CM.lp.badge.watch | CommandScreen.tsx:95, 48-53 |
| CM.lp.chips | SnipeChips (compact): chips for each snipe signal (snipeChips key set, incl. "trg" trigger, others from components/visual/SnipeChips; NOT inventoried) | snipes candidate fields (footprint, flags, floors) | chips | per SnipeChips module | - | CommandScreen.tsx:96; SnipeChips.tsx |
| CM.lp.badge.watch | "Watch" chip if status not ACT and no trigger chip | derived | chip | "Watch" | - | CommandScreen.tsx:97 |
| CM.lp.event | Event chip: EventChip (event guard, compact, catalyst window) or inline "⚠ <eventChip>" (candidate eventChip unless status "clear") | event_guard.json (useEventGuard) + candidate eventChip/eventStatus/catalystWindow | chip | "⚠", "catalyst window", "event guard" | TD event chip | CommandScreen.tsx:90,98 |
| CM.lp.lq | "beats N in 100" (rs63 rounded) + quality word from rsQualityOf (warn ⚠) ; hover: "<sym>: 3-month strength (code RS63) N of 100, 5-day M." + rq.tip or "Quality reading not available for this name." | snipes candidate rs63, rs5 ; rs_quality.json (useRsQuality) via rsQualityOf | text | "RS63", "RS5", "code RS63", "quality reading" | TD.card.chips RS | CommandScreen.tsx:100 |
| CM.lp.sf | Support floors: label (floorsOf from jlaw_edges.json) + text ; "Dist" word when DISTRIBUTION footprint with volume % ("✕ Distributing (N% vol)") else footprint word (FP_WORD: "Buyers adding", "Heavy delivery, late lift missing", "Buyers soaking up supply", "Quiet dip", "Churning"); hover: floor text, last session footprint word, "delivery value z x", "late strength +x ADR", "The 20-day delivery strip is on the drawer chart." | jlaw_edges.json (floors), snipes candidate footprint.latest, footprint.dvz, footprint.ls, edge.json volume (rvol20) | text | "Distributing", "vol", "delivery value z", "late strength", "ADR", "floors" | TD.drw.s footprint | CommandScreen.tsx:101-102; 88-89 |
| CM.lp.spark | RowSpark: 20-session hairline of close with glyphs (◆ ▲ ■) | snipes or price series (RowSpark.tsx, 41 lines; source not stated here) | sparkline | "◆ ▲ ■" | CM.lp.head | CommandScreen.tsx:102; RowSpark.tsx |
| CM.lp.ruler | Stop → entry → +1R ruler (PlanRuler, width 150) and text "stop → **entry** → +1R" with hover "Stop X (N% below entry, M average daily ranges) · entry Y · +1R Z." ; "first supply" room in ruler (dark run) | snipes candidate plan {stop, entry, riskPct, riskAdr, optionalExit.oneR, room.firstSupplyR} | ruler + numbers | "+1R", "average daily ranges", "first supply", "ADR" | CM.lp.rr | CommandScreen.tsx:103-104 |
| CM.lp.warnroom | warnRoom flag (room < 1R) computed; not labelled on-screen unless via PlanRuler (not inventoried) | derived | (none visible) | - | - | CommandScreen.tsx:87 |
| CM.lp.row.hover | Row hover: "<sym>: <reasons joined ' · '>[ · warnings][ · hazards] · time-stop <d> (<rule>) · qty N (<basis>)" | snipes candidate reasons, warnings, hazardInfo, plan.timeStop, plan.size | hover | "time-stop", "qty", "basis" | - | CommandScreen.tsx:92 |
| CM.lp.empty | "No snipes: flush day, the list shows what to stalk." / "nothing passes the leader-pullback rule today." + "N blocked (see the map)." | snipes.blocked count | empty text | "leader-pullback rule", "blocked" | - | CommandScreen.tsx:108 |
| CM.lp.more | "▾ +N more: SYM, SYM" button / "▴ show fewer" | derived (fit rows) | button | - | - | CommandScreen.tsx:110 |
| CM.lp.pill | EngineFilterPill "Showing: <setup>" when ?eng= | teachers.json | pill | setup words | RD.ef.pill | CommandScreen.tsx:78 |

### 6.4 UNUSUAL BUYING (PresenceWheelPanel, C-PH) - see PresenceWheel.tsx (240 lines; NOT inventoried in detail)

Data on screen: presence.json rows (CommandScreen.tsx:149 passes P, replay, failed, drFor, stale, expected, lastGood, weights). Chrome strings passed in: "presence_weights.json" fitted date (CommandScreen.tsx:124 "flags are rough counts, not votes · weights: fitted <date>" or "default (k/20 sessions)"). Detailed rows are not enumerated here: UNRESOLVED (see section 0). The old UNUSUAL BUYING panel, PresencePanel.tsx (orphan; if it were mounted, see the list below), rendered these datapoints: header "UNUSUAL BUYING", maturity word (formatMaturityWord of rows[0].mt, halftone unless SUPPORTED), hindcast sub "yesterday's list: X/Y moved big" (hindFace), weights line, "REPLAY" tag, E2/E3 calm, rows = DecisionRow with ExcBar (10 cells), call word, risk, hover with flow hover (structure.json flowHover) + six dimensions (V A G C F P: volume, accumulation, gap and late lift, close location, footprint, pattern), footer "+N more · N developing · N avoid · results in 1–3 sessions: <names>" (PresencePanel.tsx:49-51).

### 6.5 Other setups (OtherSetups, OtherSetups.tsx 53 lines - NOT inventoried), Groups card (GroupsCard, 96 lines - NOT inventoried)
Inputs: archetypes.json (useArchetypes -> `ARCH`, CommandScreen.tsx:20,123) feeds OtherSetups; cluster_radar.json (`radar`) + alerts.json (`A`, latestSession and events[]) + positions_copilot.json (`pos`) + lit set (presence rows with exceptionCount >= 4, CommandScreen.tsx:136) feed GroupsCard.

### 6.6 Stock drawer opened from COMMAND (EdgeStockDrawer, CommandScreen.tsx:154-159)
Same EdgeStockDrawer as TODAY 3.10, with lp (leader-pullback context: LpPanel BUY WINDOW / STALK / BLOCKED, plan: entry, stop %, ADR, room to first supply, day-3 time stop, shares) or arch (ArchPanel archetype context). Vocabulary: "UR_PULLBACK" -> "Undercut-and-reclaim", "STRETCH_SNAPBACK" -> "Snap-back".

### 6.7 COMMAND notes
- Duplicate of TONIGHT "unusual" list: presence.json top rows (PRESENT+IGNITED) appear on TONIGHT (TN.U.rows) and COMMAND (PresenceWheel) with the same unusualCount.
- Duplicate of breadth/brake: CM.band.breadth = TN.W.gauge = MK.hero.gauge = TD.stat.above50 = MP.stat.above50 (all setups.json regime.breadthPct).
- Chrome note: "Blue is reserved for ACT rows" in CommandScreen header comment (style rule, not visible text).
### 6.8 Step-0 component inventory (COMMAND overhaul, 2026-11-08)

Read before implementation; these rows complete the omitted component inventory. Source line references describe the pre-overhaul files.

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| CM.pw.pick | NEW / CLASSIC; wheel or old PresencePanel | local view preference CM-C4 | toggle | NEW/CLASSIC | - | PresenceWheel.tsx:29 |
| CM.pw.filter | Show + Building (weaker) | local building filter | button | Building | - | PresenceWheel.tsx:123 |
| CM.pw.legend | ignited / present / building / selling (avoid) | tier / avoid | four word-and-shape keys | tier ids | - | PresenceWheel.tsx:125 |
| CM.pw.spokes | Every industry-known name; score sets length, tier/avoid sets tone and direction, click opens stock | presence.json + decisions.json + today_slice.json; buildWheel | radial spokes, rings, ignited dots | score | - | PresenceWheel.tsx:154 |
| CM.pw.labels | symbol labels, sector names and counts; industry focus gathers spokes | wheel sectors, positions, focusInd | rotated labels, sector arcs/bands | - | CM.pw.spokes | PresenceWheel.tsx:136 |
| CM.pw.counts | unusual total, ignited/present counts, selling inward count | WheelModel | wheel centre | ignited/present | TN.U.rows | PresenceWheel.tsx:179 |
| CM.pw.hover | symbol, call, industry, tier, rank, plain reason; return/ADR, footprint, exceptions, turnover, catalyst; six dimensions V/A/G/C/F/P; maturity, entry, stop, lifecycle | WheelItem from presence + decisions | ConceptCard and dimension bars | ADR, footprint, lifecycle | - | PresenceWheel.tsx:206 |
| CM.pw.ready | ready to buy count and attention-only/contradicted-entry sentence | model.ready | boxed text | attention-only | CM.hon | PresenceWheel.tsx:231 |
| CM.pw.clusters | Up to 9 industries with at least 2 strong names: name, total members, tier squares, first 6 symbols, hover gather | sectors | list/buttons | clusters | - | PresenceWheel.tsx:239 |
| CM.pw.selling | every avoid name, return and industry, hover gather and click stock; empty state | model.all avoid | list | distribution | - | PresenceWheel.tsx:252 |
| CM.pw.status | session, unusual shown count, missing industries/decisions/building hidden; loading/error state | model.session/missing, failed/error | footer / CalmState | payload names | - | PresenceWheel.tsx:116,263 |
| CM.pw.context | maturity, hindcast; replay, stale/expected/last-good and weights context passed into panel | PresencePanelProps | classic panel context (wheel previously omitted it) | maturity / weights | TN.U.hind | PresenceWheel.tsx:29 |
| CM.os.heading | conclusion heading, every archetype's ready/forming/on-hold counts on hover | otherLead/groupLines + archetypes.json | heading | setup ids in hover | - | OtherSetups.tsx:29 |
| CM.os.evidence | untested status, every row watch-only, flush qualification | data.status / regime | stamp + sentence | UNTESTED | - | OtherSetups.tsx:30 |
| CM.os.rows | symbol; group word/short label/definition; state, trigger, stale reason/threshold, stop; ruler; event/catalyst warning; row why; click opens archetype stock drawer | otherRows + EventRow + archPlan | rows | trigger, archetype | CM.ruler.* | OtherSetups.tsx:36 |
| CM.os.footer | hidden-ready + forming count, group forming/on-hold breakdown, Setups destination, displayed event count; loading/empty | rows/more/groupLines | footer hover | - | - | OtherSetups.tsx:45 |
| CM.gc.heading | moving/exiting counts, evidence, quiet count, tick/Presence semantics and unconfirmed-exit group names | radar + alert stories + lit | heading/hover | Presence | - | GroupsCard.tsx:99 |
| CM.gc.pick | NEW share bar + heat cells / CLASSIC ticks | CM5 view preference | toggle | NEW/CLASSIC | - | GroupsCard.tsx:65 |
| CM.gc.rows | every eligible group, state, accumulation k/n/% bar, exit slip in ADR/ticks, ten-session breadth heat cells, lit-member count, leader button | radar, merged EXIT_WATCH alerts, today_slice groups, lit set | list and small visuals | ADR | - | GroupsCard.tsx:102 |
| CM.gc.hover | state meaning, big buyers k/n/%, group score, 10 score-history values, other leaders; exit facts, slip %, ADR, merged also-seen stories | GRow.tip | hover | group score / ADR | - | GroupsCard.tsx:76 |
| CM.gc.positions | loading/none instructions with source status/asof; position count/asof; symbol/action, damage explanation, catastrophic stop, trading stop; headline/add-back hover | positions_copilot.json | position rows | reclaim | HOLDINGS | GroupsCard.tsx:34 |
| CM.gc.empty | no group ranked / loading | radar availability | text | - | - | GroupsCard.tsx:111 |
| CM.chips.trigger | ACT-only reclaimed chip; waiting-reclaim chip and trigger price/reason | SnipeFlags.trigger + status | chip | reclaim | CM.lp.chips | SnipeChips.tsx:13 |
| CM.chips.flags | supply-wall (<1R), day-3 target above supply, gave-back-jump flags and exact explanations | SnipeFlags | chips, compact first with rest in hover | R / EP | CM.lp.chips | SnipeChips.tsx:16 |
| CM.spark.path | last 20 return-rebuilt closes rebased to 100, last dot; unavailable/loading/no-return states | footprint/SYM.json strip | ink hairline | - | CM.lp.spark | RowSpark.tsx:18 |
| CM.spark.events | dated delivery diamond (dvz>=2), late lift triangle (ls>=0.5), high-close square (dcr>=0.85); all dates and meanings in title | footprint strip | glyphs + hover | dvz / ADR | CM.lp.head | RowSpark.tsx:14 |
| CM.ruler.marks | stop square, entry tick, one-risk-up diamond; hatched risk, room run/arrow; same -1 to +2.5 risk scale | plan.entry/stop/optionalExit.oneR/room | mini ruler | R | CM.lp.ruler | PlanRulerMini.tsx:16 |
| CM.ruler.room | first supply price/risk distance, open sky, clipped 10x+ label, warning below one risk, missing/invalid plan state | plan.room + derived risk | label/warning + full title | first supply | CM.lp.warnroom | PlanRulerMini.tsx:18 |

## 7. FLOW (#flow)

Routed App.tsx:79 -> `views/flow/FlowScreen.tsx` (217 lines). Children: `CoilMap.tsx` (244 lines, CoilMapPanel = NEW, default; NOT inventoried in detail), `CoilLadder.tsx` (225 lines, CLASSIC; NOT inventoried in detail), `coilSentence` + `useCoil` (lib/conceptCoil.ts, 96 lines), `buildLadder` (lib/coilLadder.ts, 72 lines), `GatePillStrip` (components/visual), `formatK4Shape` (lib/finetune), `EngineFilterPill`.
Payloads: `setups.json` (FlowScreen.tsx:59: flowCohort[], gateBottleneck.tiers, session, flowCohortAsOf) ; `today_slice.json` (useJsonOnce, FlowScreen.tsx:48: rows[].{rmv, rs63Pctile, adtvCr, ret, sub, ind}, groups.industry[].{rankTrajectory, win, up20}) ; `structure.json` (FlowScreen.tsx:63: stocks[sym].fired keys -> K4 shape words) ; concept coil model via useCoil (lib/conceptCoil) ; teachers.json via useEngFilter.

### 7.1 Toolbar and chrome

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| FL.hon | HonestyLine flow: "What: which strong stocks are coiling tight · Do: wait for the tight ones · Producing ... · N rows (setups.json primary)" | SCREEN_FILES.flow (setups.json, today_slice.json) | status | "coiling" | CH.hon | FlowScreen.tsx:131 |
| FL.tb.sentence | Toolbar sentence: NEW = coilSentence(coil) ; CLASSIC = "N strong stocks are trading in a tight range." (N = ladder.qualifying) ; SCATTER = "N strong stocks sit in the prime coil zone (RS 85 or more, true RMV 25 or less)." | conceptCoil model (NEW) ; coilLadder (CLASSIC) ; litRows (SCATTER) | sentence | "RMV", "prime coil zone", "RS 85" | FL.scatter.zone | FlowScreen.tsx:134 |
| FL.tb.ind | Industry select "all industries" + list (CLASSIC only) | setups flowCohort ind | select | - | - | FlowScreen.tsx:136-138 |
| FL.tb.yaxis | Segmented "Relative strength" / "Volume" (CLASSIC and SCATTER Y axis; volume = rvol20 × 50 capped at 100) | local | seg | "Relative strength" | - | FlowScreen.tsx:139-142 |
| FL.tb.lit | Checkbox "lit only" (plot only prime coil zone names; CLASSIC only) | local | checkbox | "lit" | - | FlowScreen.tsx:143 |
| FL.tb.pill | EngineFilterPill ?eng= | teachers.json | pill | setup words | RD.ef.pill | FlowScreen.tsx:145 |
| FL.tb.view | ViewPick FL-C2: NEW (coil map) / CLASSIC (coil ladder) / SCATTER (compression scatter) | local | toggle | "NEW", "CLASSIC", "SCATTER" | - | FlowScreen.tsx:146 |
| FL.tb.count | Right caption: NEW = "N names in the cohort · setups.json" (coil.counts.total) ; CLASSIC = "N groups · M names checked" (ladder.rows.length, sliceChecked) ; SCATTER = "N plotted · M lit" | coil model / today_slice row count | caption | "names checked", "lit" | - | FlowScreen.tsx:147 |
| FL.err/load | "Flow data did not load (...)" / "Loading flow…" | - | empty | - | - | FlowScreen.tsx:125-126 |
| FL.footer | "Analytics tool — not investment advice and not research. Levels are computed from end-of-day public data." | static | footer | - | MK.footer | FlowScreen.tsx:214 |

### 7.2 SCATTER view (the "Tight base, strong stock" chart, FlowScreen.tsx:158-213)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| FL.sc.head | "Tight base, strong stock" + "Names at the top right hold a tight base and still lead the market." | static | heading | "tight base" | - | FlowScreen.tsx:161 |
| FL.sc.zone | Dashed "PRIME COIL ZONE · RS 85 or more; lit = true RMV 25 or less" band (top, y(85)) | rule constants (RS 85, RMV 25) | band | "PRIME COIL ZONE", "RMV" | FL.tb.sentence | FlowScreen.tsx:164-165, 97 |
| FL.sc.yaxis | Y ticks 0,25,50,75,100 (RS) or 0x..2.0x (volume) ; label "relative strength (0–100) ↑" or "volume vs 20-day usual ↑" | flowCohort rsPct or rvol20 | axis | "vs 20-day usual" | - | FlowScreen.tsx:166-171, 178 |
| FL.sc.xaxis | X = average daily range (%) with ticks at dom lo / mid / hi ; labels "← wider", "narrower →" ; "average daily range (%)" | flowCohort rmv (ADR-based RMV label in flowCohort; axis named 'average daily range') — NOTE: flowCohort.rmv is 20-day average daily range per code comment (line 74); true RMV from today_slice used for prime zone | axis | "RMV", "ADR" | FL.sc.table | FlowScreen.tsx:172-177 |
| FL.sc.dots | One circle per name (pool): x = rmv, y = RS or volume; prime zone = ink 5 px, else 3.4 px; STRICT_READY = green (up colour); hover: "SYM · industry · swing x% · RS n · 4/4|near|forming|vetoed"; click opens stock | flowCohort rows (s, ind, rmv, rsPct, rvol20, tier) | scatter | "4/4", "near", "forming", "vetoed" | FL.cl.ladder | FlowScreen.tsx:179-185 |
| FL.sc.labels | Up to 12 symbol labels for lit names by alphaRank (leader lines when moved off dot; dropped if > 24 px away) | flowCohort alphaRank | labels | - | - | FlowScreen.tsx:103-119, 186-195 |
| FL.sc.table | Side table "Closest to a coil, any strength": columns name, shape word (K4 shape from structure.json: formatK4Shape face, hover), RS (rounded), daily swing bar (rmv × 2.2 %, capped) and "x.x%", tier word; top 16 of pool sorted by tier then alphaRank; note when structure.json absent: formatK4Shape(null).face | flowCohort (rmv, rsPct, tier, alphaRank), structure.json stocks[sym].fired | table | "K4 shape", "daily swing", "tier" | FL.sr.k4 | FlowScreen.tsx:199-210 |
| FL.sc.gates | GatePillStrip compact (gates undefined) | GatePillStrip (components/visual) | pills | - | - | FlowScreen.tsx:211 |

### 7.3 CLASSIC view (coil ladder, FlowScreen.tsx:150-157; CoilLadder.tsx NOT inventoried)
Header: "Coil ladder" + "One row per group with tight, strong names. Ticks sit on the true daily range; tight is on the right." ; children CoilLadder with checked/total, shape (K4), dist to pivot (flowCohort distToPivotPct), up20 by group (today_slice groups.industry.up20). Ladder inputs: today_slice rows (rs63Pctile, rmv, adtvCr, ret1D), setups readySet (tier STRICT_READY), group rankTrajectory last value (groupRank), group win 1D upPct (upByGroup). Opts: DEFAULT_LADDER (lib/coilLadder). Rows/columns: UNRESOLVED (see section 0).

### 7.4 NEW view (CoilMapPanel, CoilMap.tsx 244 lines) - UNRESOLVED (see section 0). Data: conceptCoil model (lib/conceptCoil.ts). Counts used on screen: coil.counts.total.

### 7.5 Step-0 component inventory (FLOW overhaul, 2026-11-08)

Read before implementation; completes the un-inventoried NEW, CLASSIC and model rows. Source lines describe the pre-overhaul files.

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| FL.cm.ctrl | "All industries" label, or "‹ All industries" back button and "(Esc to go back)" when a block is open | CoilMap state zoomInd | text / button | - | - | CoilMap.tsx:58-62 |
| FL.cm.legend | legend swatches: 0%, 30%, "60%+ of block coiling", "tight/ultra", "near", "loose", "◆ has an edge case" | fixed colour scale | legend | "tight/ultra", "edge case" | - | CoilMap.tsx:64-67 |
| FL.cm.blocks | one block per industry (treemap by cohort size), fill = share of names not LOOSE, name, "k/n coiling", one square per name (solid ULTRA/TIGHT, grey NEAR, hollow LOOSE, dashed outline when n < 3), ◆ and edge count when edge cases exist, click opens block | conceptCoil inds (arr, share, coiling, n, edge) | treemap, squares | "coiling", "tight/ultra", "edge" | FL.cm.rail.edges | CoilMap.tsx:72-109 |
| FL.cm.hover | block hover card: name, share %, "k of n coiling", tight or ultra count, prime coil count, median tightness, median RS, edge symbols, three tightest names | CoilInd | ConceptCard | "prime coil", "median RS" | FL.cm.rail.kpi | CoilMap.tsx:110-129 |
| FL.cm.zoom | open block: every name, x = true tightness (lower = tighter), y = RS percentile, bands ULTRA/TIGHT/NEAR/LOOSE, EDGE ZONE box, ring = prime coil, dashed ring = edge case, labels for focus, five tightest and edge names, edge list box | CoilZoom, model.bnd | scatter-in-band | "ULTRA", "RMV-true", "RING = PRIME COIL" | FL.sc.dots | CoilMap.tsx:161-197 |
| FL.cm.zoomhover | name card: tight state, theme, true tightness, prime coil yes/no, RS percentile, volume vs 20-day, distance to pivot, setup tier, EDGE CASE note | CoilRow | ConceptCard | "rmvTrue", "prime coil", "RS percentile" | FL.sc.dots | CoilMap.tsx:212-226 |
| FL.cm.rail.count | heading "N names in the cohort", "flow cohort as of <date>" | model.counts.total, model.asOf | heading | "cohort" | FL.tb.count | CoilMap.tsx:133-134 |
| FL.cm.rail.kpi | four counts: coiling (near or tighter), tight or ultra, prime coil, tight AND strong | model.counts | 2x2 figures | "tight AND strong", "prime coil" | FL.tb.sentence | CoilMap.tsx:135-140 |
| FL.cm.rail.edges | heading "Edge cases", rule text, button per edge name (symbol, industry, tight value (state), RS, prime coil), hover highlights block, click opens block at name | model.edges | list buttons | "Edge cases", "ULTRA", "prime coil" | FL.cm.blocks | CoilMap.tsx:141-151 |
| FL.cm.rail.notin | "Not in this list: loose names, and tight names with weak RS (n)" | counts.tight minus counts.edges | caption | "weak RS" | - | CoilMap.tsx:152 |
| FL.cm.howto | banner "HOW TO READ" with the block, square and diamond meaning and Esc | static | banner | "tight or ultra-tight" | - | CoilMap.tsx:155 |
| FL.cm.missing | "Missing: tightness (rmvTrue) missing for n names" and "tightness for names outside the flow cohort: not in setups.json" | model.missing | red footnote | "rmvTrue" | - | CoilMap.tsx:156, conceptCoil.ts:71-73 |
| FL.model.rows | per-name adapter: s, ind, theme, tight state, rmvTrue, prime, rs, rvol, toPivot, tier | setups.json flowCohort via useCoil | none (feeds map) | "rmvTrue" | FL.sc.dots | conceptCoil.ts:16-19, 43-48 |
| FL.model.counts | counts total, coiling (ULTRA/TIGHT/NEAR), tight (ULTRA/TIGHT), prime, edges | derived | numbers | - | FL.tb.sentence, FL.cm.rail.kpi | conceptCoil.ts:74-83 |
| FL.model.sentence | hero sentence builder "N coiling (near or tighter) · N tight or ultra · N prime coil · N tight AND strong, of N names" | model.counts | sentence | "tight AND strong" | FL.tb.sentence | conceptCoil.ts:86-90 |
| FL.model.edge | edge rule: tight or ultra AND RS percentile >= 75 (EDGE_RS) | constant | flag | "edge" | FL.cm.rail.edges | conceptCoil.ts:7, 35 |
| FL.model.bnd | tightness cut points from data: midpoints between state bands | model.bnd | zoom band edges | - | FL.cm.zoom | conceptCoil.ts:61-68 |
| FL.cl.toolbar | segmented: Group by Industry / Sub-industry; liquidity floor Rs 3 Cr / Rs 5 Cr; strength cutoff RS 70 / 80 / 85; tight names needed 2+ / 3+ | opts LadderOpts | segmented buttons | "RS 70/80/85" | - | CoilLadder.tsx:134-146 |
| FL.cl.sub | "N industries with M+ strong names trading in a tight range · each tick is one stock · tighter is further right · hover a tick for its RMV" | rows.length, opts | caption | "RMV", "strong names" | - | CoilLadder.tsx:148 |
| FL.cl.scrub | button "replay 20 sessions", range slider, word "today" / "n sessions ago" | back state | control | - | FL.cl.rows co-movement | CoilLadder.tsx:150-155 |
| FL.cl.axis | axis captions "← wider range" and "tighter range →" | static | axis | - | - | CoilLadder.tsx:161-162 |
| FL.cl.rows | one row per group (plus "On their own"): name, "k strong · n stocks", ticks at true RMV with tight/ultra wash bands, lit-row hull, co-movement: tight-now bar, up-today or up-Nd-ago bar (hatched when absent), 10-session HeatCells, ◆ when group coiling together | ladder.rows, ladder.own, up20 | rows / ticks / bars | "RMV", "tight now", "up today" | FL.cm.blocks | CoilLadder.tsx:164-205 |
| FL.cl.card | tick hover or pinned card: title, RS, RMV (0 to 100, tight at 15 or less), state word, rank in group, shape, distance to pivot, sentence, ready foot, 20-session sparkline from candles | cardFor, candles file | HoverCard | "RMV", "RS", "pivot" | FL.sc.table | CoilLadder.tsx:105-127, 213-214 |
| FL.cl.labels | up to 10 direct labels plus each row's tightest name | directLabelOrder, placeLabels | svg text | - | FL.sc.labels | CoilLadder.tsx:74-96, 206-212 |
| FL.cl.rail | "Tightest strong names · tighter is longer": 12 bars, value RMV, end "RS n · group", ready tint | tightestRail | ranked bar list | "RMV", "RS" | FL.cl.card | CoilLadder.tsx:99-103, 216-219 |
| FL.cl.note | hatched 10-session note: stocks-up counts not loaded | up20.size | caption | - | - | CoilLadder.tsx:222 |
| FL.cl.empty | CalmState E3 with checked and total counts | empty ladder | calm state | - | - | CoilLadder.tsx:156-157 |
| FL.model.ladder | group rule: strong = RS >= rsMin and liquidity >= floor; a group is a row when it has minTight names with RMV <= 25; otherwise its tight names go to "On their own"; rank from groupRank, up from upByGroup or sub-industry return breadth | buildLadder, DEFAULT_LADDER | none (feeds 7.5 FL.cl.*) | - | - | coilLadder.ts:17-52 |
| FL.model.rail | tightestRail: unique strong names sorted by RMV, top 12; directLabelOrder: ready names (3), 4 lowest RMV, 3 highest RS with RMV <= 15, capped at 10 | coilLadder.ts:55-72 | none | - | FL.cl.rail, FL.cl.labels | coilLadder.ts:55-72 |
| FL.gp.compact | GatePillStrip compact called with gates undefined: returns null, so it draws nothing today | GatePillStrip | none | - | - | FlowScreen.tsx:211, visual/GatePillStrip.tsx:36 |

---

## 8. EP (#ep)

Routed App.tsx:75 -> `views/ep/EpScreen.tsx` (243 lines). Children: `epDiagrams.tsx` (67 lines: EpRuleFlow, HoldStates, used in Learn), `EdgeDrawer` (PlotBox, ohlcMarks, volPlot, Strip, Bullet, Head, md, pct), `candlestickEl` (lieflat F17), `cpPlot` / `CpBadge` / `CP_HELP` (lib/constructive), `ChartNote` / `PiNote` / `SpecialistNote` / `epLine` (setups/advisor.tsx), `SelectionSummary`, `useSetups` (setups/focus), `G4DotWaffle` (lieflat), `OutcomeHorizonLadder` + `adaptEPLadder` (components/outcomes, 111 + 34 lines, NOT inventoried), `useDecisionRows` / `callWordFor` / `k1Hover` (lib/chips; decisions.json EARNINGS_REACTION lane), `usePeDoc('market_state.json')` (router state for the ladder), `takeLabIntent('ep-table')`.
Payloads: `ep.json` (EpScreen.tsx:70: session, nInd, rules, counts {recentStates, recentTypes, actionable, delayed, topGroup}, study {all, rows[], sessions, from_, to, ladder}, recent[] EpEvent objects), `ep_series/<SYM>.json` (EpPanel useEpSeries :175), `setups.json` (shared selection), `decisions.json` (EARNINGS_REACTION lane call words), `market_state.json` (router state), `cp` constructive path from ep_series cp? (cpUp, cpDn, cpN, cp10, cp20 in EpEvent), `advisor` notes (advisor.tsx).

### 8.1 Hero text (EpScreen.tsx:95-120)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| EP.hero.h2 | "N stocks jumped sharply in the last 60 days." | ep.json recent.length | h2 | "jumped sharply" | - | EpScreen.tsx:97 |
| EP.hero.say | "N still hold the jump, M pulled back. Study: **38 in 100 give it all back within a month** ; last 60 sessions: K of N. **Watch the ones still holding.**" | nHold/nPb from ep.json counts.recentStates ; K from recent state Broken count. THE "38 in 100" IS HARD-CODED TEXT (not read from ep.json study) | paragraph | "38 in 100", "give it all back" | EP.waffle title | EpScreen.tsx:98 |
| EP.hero.confirm | "Did the next day confirm? X of Y did." (day2 = jumps aged 1-10 sessions with ft true) | ep.json recent[].{age, ft} | line | "confirm", "follow-through" | EP.d2 | EpScreen.tsx:99 |
| EP.hero.waffle | G4 dot waffle (22 cols), legend "Holding" / "Pulled back" / "Gave it back" with count, sample symbol "e.g. SYM" and "none"; one dot per jump (title "SYM: jumped x% on dd/mm, STATE"); click dot opens panel; click legend filters state; card title "N still hold the jump, M gave it all back"; sub "one dot = one stock · click a dot for its panel, click a row to filter the list" | ep.json recent[].{s, d, move, state} | dot waffle | "Holding", "Pulled back", "Gave it back" | EP.list.state | EpScreen.tsx:100-104 |
| EP.evid.label | "Legacy pooled study context · 20 days · mixed router history" + EvidenceBadge "ep" | static + evidence registry | label + badge | "Legacy pooled", "mixed router history" | - | EpScreen.tsx:107 |
| EP.evid.p | "In the legacy pooled table, the 20-day median was ±x% after a gap and ±y% after a no-gap burst. These pooled figures do not answer the selected router-state view above." | ep.json study.rows (Shape: Gap / Burst, med20) | sentence with up/down colour | "legacy pooled", "router-state view" | EP.table | EpScreen.tsx:108 |
| EP.table.details | Disclosure "the full legacy table" (title: "Legacy pooled outcomes: N price-pattern observations over S sessions"); paragraph "Legacy pooled 20-day median: after a gap ... (n X); after a no-gap burst ... (n Y). Router-history strata are not applied to these legacy figures." | ep.json study.all.n, study.sessions, study.rows[Shape Gap/Burst].{med20, n20} | details | "price-pattern observations", "strata" | EP.evid.p | EpScreen.tsx:109 |
| EP.table | Table: row label (dimension, e.g. "Gap", "Burst", volume buckets excluded "Second day" and "Volume" dims), n, 5d / 20d / 60d median % (coloured), "up at 20d" %, "broken by 20d" % ; note "News rows cover Apr 2026 on only (feed start). Full table with volume buckets in Learn." (hard-coded date) | ep.json study.rows[].{dim, b, n, med5, med20, med60, win20, brk20} | table | "up at 20d", "broken by 20d", "feed start" | EP.learn.table | EpScreen.tsx:110-114 |
| EP.chip.act | Chip "Worth watching: N" (toggle, title: "Can still be bought: within 1 average daily range of the jump-day close, or a delayed jump holding. R also pass the shared stock check. D are delayed jumps. T are in a top-20 group.") | ep.json counts.actionable, counts.delayed, counts.topGroup; setups.json shared READY | chip | "average daily range", "shared stock check", "delayed jump", "top-20 group" | EP.actn | EpScreen.tsx:116 |
| EP.chip.grp | Chip "In the strongest groups: N" (groups ranked top 20 of nInd; excludes Broken) | ep.json recent[].{rk, state} , nInd | chip | "top 20" | - | EpScreen.tsx:117 |
| EP.outcome | OutcomeHorizonLadder "EP outcome horizons" (currentRouterState from market_state.json; ladder from study.ladder via adaptEPLadder; footnote "EP outcome ladder · observed price-pattern outcomes") | ep.json study.ladder ; market_state.json router.state.value | ladder (horizons) | "router state", "horizons" | - | EpScreen.tsx:121-126 (ladder internals UNRESOLVED) |

### 8.2 Toolbar (EpScreen.tsx:127-134)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| EP.tb.type | Segmented "All jumps" / "Jumped on news" (EP) / "Jumped without news" (Thrust) | ep.json recent[].type | seg | "EP" (hidden), "Thrust" | TYPE_WORD on rows | EpScreen.tsx:128 |
| EP.tb.state | Segmented "Any state" / "Holding" / "Pulled back" / "Gave it back"-as-"Broken" label text: "Broken" (shown as Broken; ST_WORD maps to GAVE IT BACK elsewhere) | ep.json recent[].state | seg | "Pulled back" | EP.list.state | EpScreen.tsx:129 |
| EP.tb.watch | Segmented "Worth watching only" | ep.json actionable | seg | "Worth watching" | EP.chip.act | EpScreen.tsx:130 |
| EP.tb.sort | Select: newest first / biggest jump / most volume | local | select | - | - | EpScreen.tsx:131 |
| EP.tb.find | Input "find stock" | local | input | - | - | EpScreen.tsx:132 |
| EP.tb.learn | "LEARN ▸ how a jump is found, the hold rule" | static | link | "hold rule" | EP.learn | EpScreen.tsx:133 |

### 8.3 List (jumpers, EpScreen.tsx:136-145)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| EP.list.head | "jumpers · last 60 sessions" + "bar = vs jump day" (hover: bar definition) | static | list head | "jumpers" | - | EpScreen.tsx:137 |
| EP.list.row | Per event: StateStamp (HOLDING / PULLED BACK / GAVE IT BACK word, hover state definition: "Holding most of the jump: above the 70% line of the jump day and above the 20-day average." / "Gave back some, still above the jump-day low: under the 70% line, above the event low." / "Gave it all back: closed under the jump-day low.") ; symbol ; call word from decisions.json EARNINGS_REACTION lane (callWordFor, hover k1Hover) ; "●" worth-watching dot ; "jumped +x% on dd/mm, Nx volume" ; HoldBar (72 px hold bar: stop at low, 70% dashed line, today close marker, state glyph: solid blue dot / hollow / cross) | ep.json recent[] (state, s, move, d, rvol, actionable, close, l, h, hold) ; decisions.json rows lane EARNINGS_REACTION | row with bar | "70% line", "jump day", "stop", "EARNINGS_REACTION", "k1" | EP.hero.waffle | EpScreen.tsx:138-143; 49-54; 40-46 |
| EP.list.empty | "No EPs match. Clear the filters." | - | empty | - | - | EpScreen.tsx:144 |

### 8.4 Right column (EpScreen.tsx:146-161)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| EP.actn | Tile "Worth watching: can still be bought" (hover: within 1 average daily range of jump-day close, or delayed jump holding; lowest risk first). Rows (sorted by riskAdr asc): rank, StateStamp, symbol, "delayed, day N" (bold) or "±x% since jump", "risk N%" (hover "today's close down to the jump-day low (the stop) is N%, or X average daily ranges") ; "none today" | ep.json recent[].{actionable, riskAdr, state, delayed, age, drift, risk} | list | "since jump", "average daily ranges", "delayed, day N" | EP.chip.act | EpScreen.tsx:148-154 |
| EP.d2 | Disclosure "Did the next day confirm? X of Y did." (hover "Jumps from the last 10 sessions") ; tile "Did the next day confirm? jumps from the last 10 sessions" with chips per jump (symbol, "✓ confirmed" or "✕ no") ; paragraph "History: buying on a follow-through day 2 gave ±x% at 20 days (n) vs ±y% without (n). Day 2 is not an edge here." (the verdict sentence "Day 2 is not an edge here." is HARD-CODED TEXT) | ep.json recent[].{age, ft}; study.rows Second day "Followed through" / "No follow-through" med20, n20 | disclosure + chips + paragraph | "follow-through", "Day 2 is not an edge here" (hard-coded) | EP.hero.confirm | EpScreen.tsx:157-159 |

### 8.5 Drawer: EpPanel (EpScreen.tsx:163-168, 176-221)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| EP.dr.head | Symbol, "₹close ±drift% since the event", subtitle "sector · EP|Thrust on dd" (Head component) | ep.json recent[] (close, drift, sector, type, d) | header | "since the event" | TD.drw.s.head | EpScreen.tsx:207 |
| EP.dr.verdict | StateStamp + sentence: "Holding: above the 70% line (₹hold) and the 20-day average.[ A delayed EP entry is open.]" / "Pulled back: under the 70% line or the 20-day average, still above the event low ₹l." / "Broken: closed under the event-day low ₹l. The setup is off." | ep.json | verdict | "70% line", "event low" | EP.list | EpScreen.tsx:204,208 |
| EP.dr.selection | SelectionSummary (shared selection READY/CONDITIONAL) | setups.json stocks[sym].selection | summary | - | TD.drw.s.selection | EpScreen.tsx:209 |
| EP.dr.specialist | SpecialistNote kind EP with epLine(e) text | advisor.tsx epLine | note | "specialist" | - | EpScreen.tsx:209 |
| EP.dr.pi | PiNote, ChartNote (advisor notes) | advisor.json / chart_review.json notes | notes | - | - | EpScreen.tsx:210-211 |
| EP.dr.checks | Strip of 5 checks with PASS/FAIL, value, bullet and why text: "Gap up" (gap ≥ 6%) or "Big move" (day ≥ 10%) with "gap x%, day y%" ; "Heavy volume" (≥ 2.5× normal) ; "Strong close" (closed at x% of range, ≥ 55%) ; "Above the 70% line" (₹close vs ₹hold) ; "Above 20-day avg" (₹close vs ₹sma20); why text "a gap of 6%+ (or 1.5 ADR) and a day of 8%+, or a 10%+ burst from a tight week" ; "at least 2.5× the 50-day average volume" ; "close in the top 45% of the day range" ; "close at or above event low + 70% of the event range" ; "close at or above the 20-day average" | ep.json recent[].{shape, gap, move, rvol, cl, close, hold, sma20} | 5 bullet charts | "gap", "ADR", "50-day average volume", "event low + 70%" | EP.hero.* | EpScreen.tsx:179-185 |
| EP.dr.cp | CpBadge "Since the event:" (up/down/n) + "Last 20 days: x% constructive · last 10: y% constructive" (title: share of last 20 days constructive (blue)) | ep.json recent[].{cpUp, cpDn, cpN, cp10, cp20} | badge + text | "constructive" | CP / CD constructive path | EpScreen.tsx:213 |
| EP.dr.hero | Chart title "Daily candles (hollow = up, solid = down) · blue band = event-day range, 70% line, event low (stop), 20-day average (grey) · day strip: constructive above the line, weak below" ; candlestick (F17) with 20d and 50d lines (ma20 / ma50 from ep_series), band (event-day range), rules "EVENT LOW ₹", "70% LINE ₹", "EVENT HIGH ₹", tag EP/THRUST at event bar, volume (volPlot), constructive path (cpPlot) | ep_series/<SYM>.json (o,h,l,c,v,ma20,ma50,cp) | candlestick + volume + cp strip | "20d", "50d", "70% line", "event-day range", "constructive" | EP.dr.checks | EpScreen.tsx:186-199, 215-216 |
| EP.dr.facts | Fact list (dl): "Event day: dd · N sessions ago" ; "Type: EP · news | THRUST · no news | no news data [· tag] [(Pulse: q)]" ; "Event range: L ₹ · H ₹ · C ₹" ; "Since the event: ±x% · close ₹" ; "Stop distance: x% · y ADR (ADR z%)" ; "Delayed EP: yes: holding on day 3-15 | no" ; "Second day: followed through | no follow-through | -" ; "Group: ind › sub | not mapped" ; "Group rank · phase: #rk · phase" ; "Phase on the event day" ; "RS rating: n" | ep.json recent[] fields (d, age, type, tag, q, l, h, c, drift, close, risk, riskAdr, adrNow, delayed, ft, ind, sub, rk, ph, ph0, rs) | definition list | "Pulse", "ADR", "RS rating", "Delayed EP", "day 3-15", "Phase on the event day" | - | EpScreen.tsx:201-203,217 |

### 8.6 Learn (EpScreen.tsx:223-243)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| EP.learn.head | "LEARN · EPISODIC PIVOTS": "the rule, what happens after, and whether it pays on NSE · rules from chartforge nse-ipo-ep-strategy.pine" | static | head | "chartforge", ".pine" file name | - | EpScreen.tsx:229 |
| EP.learn.flow | EpRuleFlow (counts: recentTypes.EP, recentTypes.Thrust) | ep.json counts | flowchart diagram (epDiagrams.tsx) | "EP", "Thrust" | EP.tb.type | EpScreen.tsx:230 |
| EP.learn.states | HoldStates (counts: recentStates) | ep.json counts.recentStates | state diagram | state words | EP.hero.waffle | EpScreen.tsx:231 |
| EP.learn.table | Drift study table: "Drift study · every EP in our last S sessions (from to to) · median return from the event close · broken = closed under the event low"; rows All + study.rows: group (dim, b), EPs n, 5 days · up (med5 · win5 % · n), 20 days · up, 60 days · up, broken by 5d / 20d / 60d | ep.json study.all, study.rows[].{med5, win5, n5, brk5, ...} | table | "broken", "drift" | EP.table | EpScreen.tsx:232-237 |
| EP.learn.note | "Phase on the day is recomputed from the industry's 3-month lead over the market and its 10-session change (the Map rule without the calming step). News tags exist only from <rules.newsFrom>, so older events count as "no news data". Groups under 100 events are noisy." | ep.json rules.newsFrom | note | "Map rule", "calming step", "news tags" | MP phase | EpScreen.tsx:238 |

### 8.7 EP notes
- Hard-coded numbers and claims in EpScreen source (not from payload): "38 in 100 give it all back within a month" (EpScreen.tsx:98), "Day 2 is not an edge here." (:159), "News rows cover Apr 2026 on only (feed start)." (:114), the "Legacy pooled..." framing (:107-109), "min 6% / 8% / 10%, 2.5x, 55%, 70%" thresholds written inside EpPanel why-text (:185).
- Dead code: `Name` used (live), `StateStamp` exported and used on TODAY? (no; EP-local).
- EP uses the "Worth watching" call vocabulary from the decision record (decisions.json EARNINGS_REACTION lane via callWordFor).
- Unresolved: `OutcomeHorizonLadder.tsx` (111), `epLadderAdapter.ts` (34), `epDiagrams.tsx` internals (67), `G4DotWaffle` (lieflat) internals, `CoilMap.tsx` (244), `CoilLadder.tsx` (225), `GatePillStrip`, `useCoil` model.
## 9. IPO (#ipo)

Routed App.tsx:77 -> `views/ipo/IpoScreen.tsx` (322 lines). Children: `IpoTilesV2.tsx` (208: ChangedTile, BuyPointTile, RsTile, HistoryTable, TrendTemplate - NOT inventoried in detail), `ipoDiagrams.tsx` (101: IpoLifecycle, VerdictFlow, ShapeGlyph, SHAPES - internals not inventoried), `ipoPlain.tsx` (88: IpoChip, DotStrip, ipoVerdict, nearBuy, IPO_VERDICT, ageWord - not inventoried), `ipoLock.tsx` (20: LockChip), `IpoCompare.tsx` (36, route #ipo-compare, App.tsx:63), `RowDetails` (setups/rowChips.tsx), `IpoClassChipView` (PeEngine), `OutcomeHorizonLadder` + `adaptIpoLadder` (components/outcomes/ipoLadderAdapter.ts, 118 lines), `RangeBar` / `baseText` / `Funnel` / `ShapeTree` / `DistChart` / `CohortChart` / `IpoPanel` / `Learn` (IpoScreen.tsx local).
Payloads: `ipo.json` (IpoScreen.tsx:85: session, nseListAsOf, windowFrom, rules, sources, counts, cohort[], items[], history{rows, listings, fromYear, events, note}, study.ladder, classRules), `today_slice.json` (rows for names/returns; :86), `ipo_casebook.json` (:86, categories and cases), `ipo_series/<SYM>.json` (IpoPanel), `setups.json` (SelectionSummary per IPO), `market_state.json` (router state for ladder), `decisions.json` (IPO_WINDOW lane via callWordFor), `edge.json` (EdgeStockDrawer full mode), `lock` info (LockChip, listed + session).

### 9.1 Hero (IpoScreen.tsx:120-129)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| IP.hero.h2 | "N companies listed in the last W months." (W = 3 / 6 / 8 toggle) | ipo.json items filtered by listed date; base0 real IPOs | h2 | "listed" | IP.list.count | IpoScreen.tsx:121 |
| IP.hero.say | "N of M trade above their IPO price; K are resting in a base; J are near a buy point. **Start with those.** / **Nothing is near a buy point. Wait.**" | items retI (vs issue), inBase, nearBuy (ipoPlain) | sentence | "resting in a base", "buy point" | IP.hchip.near | IpoScreen.tsx:122 |
| IP.hero.dots | DotStrip (one dot per IPO by verdict colour; click opens panel) | items (v, dist, inBase...) | dot strip | verdict words (IPO_VERDICT) | IP.list | IpoScreen.tsx:123 |
| IP.hchip.above | "Above first-day high: X in 100" (share of grown IPOs with checks[1] pass; hover: sparkline delta "▲/▼ n pts vs 5 sessions ago") | items.checks[1], age >= 5 ; ipo.json history hist | chip | "first-day high" | IP.chk.ldh | IpoScreen.tsx:125 |
| IP.hchip.resting | "Resting: N" (hover delta of resting series) | items inBase count | chip | "Resting" (hover: "building a base: moving sideways after the listing run") | IP.hero.say | IpoScreen.tsx:126 |
| IP.hchip.near | "Near a buy point: N" + EvidenceBadge ipo_near_buy_point (hover: "K also rate EDGE on the IPO specialist, M pass the shared stock check.") | nearBuy count ; items v == EDGE ; setups selection | chip + badge | "EDGE", "shared stock check" | IP.hero.say | IpoScreen.tsx:127 |

### 9.2 Toolbar (IpoScreen.tsx:130-139)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| IP.tb.listed | Seg LISTED 3M / 6M / 8M | local | seg | "LISTED" | IP.hero.h2 | IpoScreen.tsx:131 |
| IP.tb.seg | Seg All / Mainboard / SME | items.sme | seg | "SME" | IP.row.sme tag | IpoScreen.tsx:132 |
| IP.tb.kind | Seg "Real IPOs" / "All new listings" | items.kind (ipo, other, unconfirmed) | seg | "Real IPOs" | IP.row.kind | IpoScreen.tsx:133 |
| IP.tb.edge | Seg "Near a buy point only" | local (ipoVerdict near) | seg | - | IP.hchip.near | IpoScreen.tsx:134 |
| IP.tb.sort | Select: near a buy point first / closest to buy point / newest listing | local | select | - | - | IpoScreen.tsx:135 |
| IP.tb.find | Input "find IPO" | local | input | - | - | IpoScreen.tsx:136 |
| IP.tb.filt | Chip "filter: <shape> <verdict> <step name> <picked> ✕" when a funnel/shape/tile filter is active | local | chip | FUNNEL step names: "Real IPOs in window", "Above issue price", "Base formed", "Within 5% of buy point", "Tradeable (₹1 Cr/day)" | IP.funnel | IpoScreen.tsx:137 |
| IP.tb.learn | "LEARN ▸ the record, the steps, base shapes" | static | link | - | IP.learn | IpoScreen.tsx:138 |

### 9.3 Board (IpoScreen.tsx:141-152)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| IP.list.count | "N listings" + "line = IPO price · bar = first day · dot = today · mark = buy point" (title "Bar key") | list length | head | "line / bar / dot / mark" | - | IpoScreen.tsx:142 |
| IP.row.chip | IpoChip (verdict/status chip per IPO, ipoPlain.tsx) | items v, dist, ... | chip | verdict words (EDGE / WAIT / WATCH / NO EDGE) | IP.funnel | IpoScreen.tsx:146 |
| IP.row.sym | Symbol (bold), call word from decisions.json IPO_WINDOW lane (callWordFor) with hover k1Hover, IpoClassChipView (base class chip from ipoClassFor(baseClass, classRules)), "SME" tag, age word (ageWord), return vs IPO price (retI ?? retL, coloured, "vs IPO price") and LockChip (lock-up status) | items.s, items.baseClass, retI, retL, listed, kind, sme ; decisions.json IPO_WINDOW rows ; ipo.json classRules ; LockChip (ipoLock.tsx, 20 lines) | line text | "IPO_WINDOW", "lock-up", "SME", "vs IPO price" | IP.dr.head | IpoScreen.tsx:147 |
| IP.row.hover | Row hover: items.why + decision k1 hover | items.why | hover | - | - | IpoScreen.tsx:145 |
| IP.row.range | RangeBar (150x22 SVG): issue / listing-day range band (ldl..ldh) / zero line (dashed) / buy point (ink tick) / close dot (solid if at or above issue else hollow) ; aria "close x% vs issue"; title "at or above the issue price (solid dot)" / "under the issue price (hollow dot)" ; scale around issue (or day-1 close) with ±30 default | items.{issue, ldc, ldl, ldh, close, pivot, top} | range bar | "issue price", "buy point", "listing-day range" | IP.dr.facts | IpoScreen.tsx:54-64,148 |
| IP.row.base | Base text (baseText): non-IPO: "Direct listing / demerger / relisting: no IPO base" or "First traded after the NSE IPO list date: check before trusting" ; listing week: "Listing week, day N" ; else "<shape>, x% deep, n days since the high · breaking out today | x% under the buy point | x% above the buy point · too fast" | items.{kind, age, shape, depth, since, dist, bo, fast} | text | "shape", "too fast", "buy point" | IP.dr.base | IpoScreen.tsx:66-72,149 |
| IP.row.specialist | SpecialistNote kind IPO (ipoLine(x)), SelectionSummary compact, PiNote, ChartNote (advisor notes) inside RowDetails disclosure | advisor.tsx ipoLine ; setups.json selection | disclosure | "specialist" | - | IpoScreen.tsx:150 |
| IP.list.empty | "No listings match. Clear the filters." | - | empty | - | - | IpoScreen.tsx:152 |

### 9.4 Right column tiles (IpoScreen.tsx:155-157)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| IP.tile.buypoint | BuyPointTile (IpoTilesV2.tsx; UNRESOLVED internals) | items | tile | "buy point" | IP.dist | IpoScreen.tsx:155 |
| IP.tile.changed | ChangedTile (filter by syms: setting filt) | items | tile | - | IP.tb.filt | IpoScreen.tsx:156 |
| IP.tile.rs | "More research (LAB)" disclosure "Which IPOs lead the market before their price does (RS line at a new high before price)" containing RsTile | items rsNhBefore, rsPct | tile | "RS line", "new high before price" | IP.dr.rs | IpoScreen.tsx:157 |

### 9.5 Outcome horizon ladder (IpoScreen.tsx:160-163)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| IP.ladder | OutcomeHorizonLadder "IPO outcome horizons", footnote "IPO buy-stop ladder · retrospective reference cohort" (currentRouterState from market_state.json) | ipo.json study.ladder | ladder | "buy-stop", "retrospective reference cohort" | EP.outcome | IpoScreen.tsx:160-163 |

### 9.6 Drawer (IpoScreen.tsx:164-170; IpoPanel 246-295)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| IP.dr.head | Symbol; "₹close ±x% vs issue|vs day-1"; sub: company · sector; link "open the full stock panel ▸" when edge data exists | items.{s, close, retI, retL, issue, company, sector} | Head | "vs issue", "vs day-1" | TD drawer head | IpoScreen.tsx:279 |
| IP.dr.verdict | IPO SPECIALIST VERDICT: Verdict (v, why) for IPOs; else "NOT AN IPO" stamp + why | items.v, items.why, kind | verdict | "SPECIALIST VERDICT", "NOT AN IPO" | EP.dr.verdict | IpoScreen.tsx:280 |
| IP.dr.selection | SelectionSummary + SpecialistNote kind IPO (ipoLine) + PiNote + ChartNote | setups selection ; advisor | notes | - | - | IpoScreen.tsx:281-283 |
| IP.dr.checks | Strip with 5 checks (PASS/FAIL, value, bullet, why): "close at or above the issue price" (retI vs 0, label ≥ issue) ; "close above the listing-day high" (close vs ldh, label ≥ day-1 high) ; "a named base, a pause of 35% or less, not bottom carving" (pause, label ≤35%) ; "within 5% under the buy point (prior 20-day high), or breaking out today" (dist, label 0-5%) ; "at least ₹1 Cr traded a day (20-day middle)" (turn, label ≥₹1 Cr) | items.checks (Check tuples), retI, close, ldh, pause, dist, turn | 5 bullets | "prior 20-day high", "bottom carving", "20-day middle" | IP.row.base | IpoScreen.tsx:248-250, 284 |
| IP.dr.tt | TrendTemplate (x.tt checks, pass count, can) | items.tt | pills | "trend template" | MK.kpi.tt | IpoScreen.tsx:285; IpoTilesV2.tsx (not inventoried) |
| IP.dr.cpbase | CpBadge "In the base:" (cpBase up/dn/n) and "Last 20 days: x% constructive · last 10: y% constructive" (hover "Above 60% = buyers in control.") | items.cpBase, cp10, cp20 | badge + text | "constructive", "buyers in control" | EP.dr.cp | IpoScreen.tsx:286-287 |
| IP.dr.hero | Chart "Since listing: daily candles (hollow = up, solid = down), issue price, listing-day range, buy point (blue), base box (dotted) · RS line below (dots = RS new highs)"; candles (F17) with 21d and 50d lines, bands listing-day range and base box (dotted, from top × depth), rules ISSUE ₹, BUY POINT ₹, LISTING-DAY RANGE ₹; volume (volPlot); constructive path (cpPlot); RS LINE vs NIFTY 500 with "NEW HIGH BEFORE PRICE" flag (rsNhBefore) | ipo_series/<SYM>.json (o,h,l,c,v,ma21,ma50,cp,rs,rsnh) | candlestick + volume + RS line | "base box", "RS line", "RS NEW HIGH" | IP.dr.facts | IpoScreen.tsx:289-290, 251-273 |
| IP.dr.facts | Fact list: Listed (date · sessions), Kind (IPO | Not an IPO) · SME|Mainboard, Issue price (₹ or "not on the NSE IPO list"), Listing day O/H/L, Base (shape, depth, days since high), Pause (20d high vs 10d low), Volume today (× normal), 20-day average ("too young"), Weak closes near the high, Failed breaks above the high, Group (ind › sub), Group phase, chartforge stage (x.cf), "What the phase means" (phase sub-text) | items.{listed, age, kind, sme, issue, ldc, ldh, ldl, shape, depth, since, pause, rvol, sma20, sq, pk, ind, sub, phase, cf} | definition list | "weak closes", "failed breaks", "chartforge stage", "pause" | IP.row.range | IpoScreen.tsx:274-276, 291 |

### 9.7 Learn drawer (IpoScreen.tsx:298-322)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| IP.learn.head | "LEARN · IPO BASES" + "our own breakout record, the drop-out funnel, and how an IPO is read · rules from chartforge (nse-base-map / nse-ipo-ep-strategy)" | static | head | "chartforge" | EP.learn.head | IpoScreen.tsx:307 |
| IP.learn.history | "Does the IPO buy point work here? Every IPO base breakout in our price history" + HistoryTable (ipo.json history.rows, listings, fromYear, events, note) | ipo.json history | table | "base breakout" | - | IpoScreen.tsx:308 |
| IP.learn.funnel | "Where do IPOs drop out?" Funnel (5 steps, count per step, drop "−n" between steps, click to filter) | items (stepOk on checks) | SVG funnel | FUNNEL step names | IP.tb.filt | IpoScreen.tsx:309-310, 217-230 |
| IP.learn.life | IpoLifecycle (counts: week, base, near, bo) | items | diagram | "listing week", "base", "near", "bo" | - | IpoScreen.tsx:311 |
| IP.learn.flow | VerdictFlow (diagram; UNRESOLVED internals) | - | diagram | verdict words | - | IpoScreen.tsx:312 |
| IP.learn.shapes | "The seven base shapes, plus 'too fast' · counts are IPOs in that shape now": per SHAPES entry: glyph, name, count (nShape), rule text, mean text; Bottom carving and Too fast flagged warn | SHAPES constant (ipoDiagrams.tsx) ; items.shape counts | 7 cards | base-shape names, "Bottom carving", "Too fast" | IP.dist.shape | IpoScreen.tsx:313-314 |
| IP.learn.cases | "Casebook · N IPO cases reported by the source books (not tested by SatMaps)" + category seg + case cards (title + first 3 facts) | ipo_casebook.json categories and cases | cards | "not tested by SatMaps" | - | IpoScreen.tsx:315-317 |

### 9.8 IPO-related shared charts used inside tiles (IpoScreen.tsx, unmounted from the main screen, reachable via Tiles function? NOTE: `Tiles` (IpoScreen.tsx:177-187) is defined but has no JSX use in the screen body (grep: not mounted) = dead code. Its datapoints: cohort chart "Are IPOs working? Middle IPO return since listing, by listing month" (ipo.json cohort[] m,n,ret,mkt,up; bar + market marker; verdict "N of M listing months beat the market"), distance chart "How close to a buy point?" (dist per IPO, -20..40% axis, BUY ZONE 0..-5, verdict colours), funnel, shape treemap. Visible instances: IP.dist and IP.learn.funnel only.

---

## 10. SETUPS (#setups)

Routed App.tsx:76 -> `views/setups/SetupsScreen.tsx` (260 lines). Children: `focus.tsx` (200 lines: FocusCard, LeadersByTheme, Mini, WatchNext, ZoneHead, SelectionSummary, edgePlan, useSetups, useZoomClick - internals not inventoried), `advisor.tsx` (417: ChartNote, PiNote, epLine, ipoLine - not inventoried), `SinceOutcome.tsx` (101: SinceOutcome component with classic chart; not inventoried), `ThemeMatrixView.tsx` (48: TransposedMatrix / ThemeMatrixView), `GateChips.tsx` (26), `rowChips.tsx` (22: RowDetails), `GateFunnelBar` + `SetupEdgeMatrix` + `SetupEdgeChart` (components/visual: NOT inventoried), `GatePillStrip`, `FlushLine` (lib/armed), `PeRowChipsLive`, `EngineFilterPill`, `useStudies` (lib/chips: lab_provenance.json), `READ_EXPLAIN` (components/readings/Readings EXPLAIN text), `V_CLS` / `V_PLAIN` (MarketScreen verdict words).
Payloads: `setups.json` (SetupsScreen.tsx:84: session, verdict, cap, style, styleWords, rules, types[], counts{}, totals{names, ready, almost, skip, signal}, shortlist[], readyAll[], almost[], skip{}, stocks{}, candles{} (per stock OHLC), matrix[], since{all, rows, stats, sessions}, backtest, watch[], focusCap, cards{}, score{n, since, triggered, above1r, stopped}, leaders{lol,rsnh,ready,mb}, gateBottleneck{tiers}, setupTypeEdge[], deskBoard[]), `today_slice.json` (:85), `teachers.json` (engT :80), `lab_provenance.json` (useStudies, STUDY_FOR_TYPE), `edge.json` (EdgeStockDrawer), `advisor_analysis.json` / `advisor.json` (via focus/advisor, not this file).

### 10.1 Verdict banner (SetupsScreen.tsx:127-139)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| SU.banner.label | "MARKET VERDICT · FOCUS LIST" | static | label | "FOCUS LIST" | - | SetupsScreen.tsx:128 |
| SU.banner.pass | Stamp "N PASS 4/4 HARD GATES · M ON DESK" (N = gateBottleneck.tiers.STRICT_READY; M = deskBoard length) | setups.json gateBottleneck, deskBoard | stamp | "4/4 HARD GATES", "ON DESK" | TD/SU board | SetupsScreen.tsx:128 |
| SU.banner.verdict | legacyVerdictFace(verdict) (legacy verdict word, e.g. ATTACK / SELECTIVE...) | setups.json verdict | label | "legacy verdict" | MK.hero.why.verdict | SetupsScreen.tsx:128 |
| SU.banner.plain | V_PLAIN[verdict] + "How to buy now: <styleWords>." | setups.json verdict, styleWords ; MarketScreen V_PLAIN | sentence | "How to buy now" | MK verdict plain | SetupsScreen.tsx:129 |
| SU.tile.ready | Tile "armed, untested: at the trigger, liquid, sane stop": value = totals.ready of totals.names ; click opens ALL SETUPS | setups.json totals | tile (bullet) | "armed, untested" | SU.board | SetupsScreen.tsx:131 |
| SU.tile.almost | Tile "almost: liquid, under 3 days below": value totals.almost | totals.almost | tile | "almost" | - | SetupsScreen.tsx:132 |
| SU.tile.up1r | Tile "% of N recent triggers are up 1R+ (last S sessions)": % (since.stats.up1 / n) ; click scrolls to AFTER THE TRIGGER | since.stats {n, up1, stopped}, since.sessions | % tile | "1R+", "triggers" | SU.since | SetupsScreen.tsx:133 |
| SU.tile.stop | Tile "% of recent triggers hit their stop" (stopped / n) | since.stats.stopped | % tile | "hit their stop" | SU.since | SetupsScreen.tsx:134 |
| SU.gatefunnel | GateFunnelBar (gateBottleneck tiers; click a gate id to filter board; UNRESOLVED internals) | setups.json gateBottleneck | bar funnel | gate ids | SU.board | SetupsScreen.tsx:136 |
| SU.onpage | "ON THIS PAGE" list: "Names are on the charts; click any name for its full chart." / "Hover a setup name for what it means." ; toggles "ALL SETUPS (N) ▸", "WHAT THESE SETUPS MEAN ▸" | totals.names | text + toggles | - | - | SetupsScreen.tsx:137-138 |
| SU.learn | Learn panel (toggled): four readings (Theme tailwind, Trend quality, Coil, "Selling into rallies (warning)") from READ_EXPLAIN; each setup type sketch + name + "signal only" tag + explain text ; note "Ink dashed line = trigger (entry), pink dashed = stop. Signal-only types say something about the stock but carry no trade plan." | setups.json types[] (k, name, explain, evidence) ; Readings EXPLAIN | sketches + text | "Coil", "Selling into rallies", "signal only", "trigger", "stop" | - | SetupsScreen.tsx:141-142 |

### 10.2 Chart panels (SetupsScreen.tsx:144-175)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| SU.p8.edge | Panel 8 "WHICH SETUP TYPES WORK IN THIS MARKET" (median 15-session result per trigger · n = triggers seen · ready + near = tonight) ; SetupEdgeChart with each type's study verdict from lab_provenance (studyOf: "loading" / verdict label, e.g. "washout_w5a" via STUDY_FOR_TYPE MA_RECLAIM→WASHOUT_W5A; else "not studied") | setups.json setupTypeEdge[], lab_provenance.json studies | chart (SetupEdgeChart) | "median 15-session result", "R", "not studied" | LAB Studies | SetupsScreen.tsx:145-146, 27, 75-79 |
| SU.p6.since | Panel 6 "AFTER THE TRIGGER · LAST S SESSIONS": "R = gain per unit of risk · pink = stopped" ; SinceOutcome: each trigger's path in R (since.rows / since.all) with classic step-line chart (CLASSIC) ; NEW view default in SinceOutcome (UNRESOLVED internals) ; classicNote: "Each line is one trigger, from its trigger day. The top line (SYM, +x.xR) is a single trade, not the typical result; the middle trigger is ±y.yR." | setups.json since{all, rows[].{s, t, d, trig, path[], stopped, now}, stats, sessions} | line chart / view | "R = gain per unit of risk", "single trade", "trigger day" | SU.tile.up1r | SetupsScreen.tsx:147, 101 ; SinceOutcome.tsx (UNRESOLVED) |
| SU.p1.desk | Panel 1 "TONIGHT'S DESK · watch only · K OF M SHOWN" with toggles "Strict: 4 of 4 hard gates" / "4 of 4 + one gate near" ; sentence "N setups clear all 4 hard gates tonight." or "No setup clears all 4 hard gates tonight, so the closest names are shown." ; FlushLine (armed/flush line; lib/armed) ; FocusCard x up to 5 (rank, bars, type name, explain, width 280) ; "WATCH NEXT (N) · past picks: n since <since>, triggered, above +1R, stopped" ; EngineFilterPill ; "more" row of cards (WATCH names or ?eng= names) | setups.json gateBottleneck.tiers.STRICT_READY, deskBoard[] (s, tier, gatesPassed, gatesNear, alphaRank, selectionStatus, status, light, px, pivot, stop, rr, roomR, distToTriggerPct, gates[{id,label,value,status}]), cards{}, candles{}, watch[], score{n, since, triggered, above1r, stopped}, types | cards + sentence + toggles | "4 of 4 hard gates", "PASS / NEAR / FAIL", "WATCH NEXT", "past picks", "triggered", "+1R", "distToTriggerPct" (via card) | SU.p8 , TD.v1.focus | SetupsScreen.tsx:148-158 |
| SU.card.* | Setup card (card function, SetupsScreen.tsx:113-121): rank, symbol (bold), type tag (Tag: type name, evidence style "is-ev"), PeRowChipsLive (teacher/stage chips), score ("one score: trend checks 30 · RS rank 25 · theme rank 15 · constructive days 15 · tight stop 15" hover) ; Mini chart (OHLC bars w/ plan levels, width 440/262) ; why line: state word ("at the trigger", "below the trigger", "just past the trigger", "too far past", "ran away"), "stop x% (y days)" (stopPct, stopAdr), "xR to target" or "no target" ; big cards add: "trend n/8", "RS n", "theme (#rank)", "n/10 constructive days", "base: <base>", PiNote, ChartNote ; small cards: GateChips (gate chips) ; "EP tab →" / "IPO tab →" links per type group | setups.json stocks[sym].{th, ind, px, adr, adtv, rs, tp, leader, tags, owner, plan{pivot, stop, target, entry, state, stopPct, stopAdr, rr, room, band}, bucket, why, score, cp10, base, basePivot, ep, ipo, react, themeRank}, candles[sym] | cards | "trend 8-point template" (tp), "RS", "STATE words", "R to target", "constructive", "base" | TD.card.chips RS; SU.p9 leaders | SetupsScreen.tsx:113-121 |
| SU.p9.leaders | Panel 9 "LEADERS · THE FOUR LISTS BY THEME (MOVED FROM TODAY)": four LeadersByTheme boards: "Leaders of leaders" (lol), "RS line new high first" (rsnh), "Base ready (within 5% of pivot)" (ready), "Momentum bursts (3 sessions)" (mb) with counts; key: dot = a stock by RS, hollow = hard to sell, ink = on the Focus list | setups.json leaders{lol, rsnh, ready, mb}[] rows (s, th, rs, ...) | 4 dot boards | "leaders of leaders", "RS line new high", "Base ready", "Momentum bursts", "hard to sell", "Focus list" | TD.v1.leaders | SetupsScreen.tsx:160-162 |
| SU.p2.matrix | Panel 2 "WHERE THE SETUPS ARE · SETUP TYPE × THEME": heat matrix (setup type rows × theme rank columns; cell = % of theme's weight, label shown at ≥12%) ; classic ECharts heatmap ; title hover "column = theme rank (hover for the name)" | setups.json matrix[].{theme, rank, n, lead, cells{type: {w, n, names}}, score}, types | heatmap | "theme weight", "setup type" | SU.p6 | SetupsScreen.tsx:164-165, 205-213 (ThemeMatrixView 1-48 UNRESOLVED internals) |
| SU.p3.dist | Panel 3 "HOW CLOSE TO THE TRIGGER": scatter per name (armed + almost, liquid ≥ ₹5 Cr): x = past-trigger normal days (ADR), y = setup family, colour = armed (blue) vs almost (paper), labels for shortlist and watch top 4, buy zone shading, "trigger" line at 0 | setups.json readyAll, almost, stocks[].plan.pastAdr, adtv, owner, bucket, shortlist, watch | scatter | "normal days from the trigger", "buy zone" | SU.p4 | SetupsScreen.tsx:167 ; options dist 222-229 |
| SU.p4.rr | Panel 4 "RISK VS ROOM · ARMED + ALMOST": scatter x = stop width (normal days ADR, 0-5), y = room R (0-6.5), bubble size ~ sqrt(ADTV), colour armed/almost ; quadrant labels "tight stop, room to run" / "wide stop, little room" ; subtitle "right = wide stop · up = more room to the first resistance" | setups.json plan.stopAdr, plan.room, adtv | scatter quadrants | "normal days wide", "R to the first resistance" | SU.p3 | SetupsScreen.tsx:168 ; options rr 230-238 |
| SU.p5.funnel | Panel 5 "EVERY SETUP TYPE · ALL HITS TO ARMED": stacked log bar per setup type: ready, almost, other liquid leaders, liquid not a leader, too thin (total label) with "◦" evidence marker ; tooltip "N hits · n liquid · n liquid leaders · n ready · n almost" + source file | setups.json counts{type}.{all, liquid, leader, ready, almost} ; types[].{source, evidence} | stacked bar | "hits", "liquid leaders", "too thin", "◦" | SU.p7 | SetupsScreen.tsx:170 ; options funnel 240-246 |
| SU.p7.skip | Panel 7 "WHY THE REST WERE SKIPPED" (click bar for names): bars per skip reason: Too thin (under ₹5 Cr a day), Not a leader (noisy type, weak trend or RS), Stop too wide, Already ran past the trigger, Hard to sell (T2T / circuit), Far below the trigger ; label "n · e.g. A, B, C" | setups.json skip{key: {n, names}} | bar chart | "T2T", "circuit", "noisy type" | SU.p5 | SetupsScreen.tsx:173 ; options skip 254-258 |
| SU.p1.all | Drawer "All setups · N names" with buckets ready / almost / skip / signal (counts) and table: Stock, Main setup, Also (codes), Score, Price, Trigger, Stop, Target, Where (state word), ₹ Cr/day, Why skipped; first 300 rows | setups.json stocks (bucket, owner, tags, score, px, plan.pivot/stop/target/state, adtv, why) | drawer table | bucket names, "Where", "Why skipped" | SU.p1.desk | SetupsScreen.tsx:182, 193-203 |
| SU.cell.drawer | Names drawer for a matrix cell, distance point, skip bar, theme leader row (title + names chips with setup type name) | local | drawer | - | - | SetupsScreen.tsx:179-181 |
| SU.stock.drawer | EdgeStockDrawer with plan override from setups (edgePlan) | edge.json + setups stocks | drawer | - | TD stock drawer | SetupsScreen.tsx:183-184 |
| SU.footer | "Analytics tool … Levels are computed from end-of-day NSE data; they are observations, not recommendations." | static | footer | - | MK footer | SetupsScreen.tsx:176 |
| SU.hon | HonestyLine setups: "What: setups forming, by type · Do: check the trigger before you act · Producing ... · N rows (setups.json, today_slice.json)" | SCREEN_FILES.setups | status | - | CH.hon | SetupsScreen.tsx:125 |

### 10.3 SETUPS notes
- STUDY_FOR_TYPE = { MA_RECLAIM: "WASHOUT_W5A" } is an explicit assumption (comment says "Assumption: tell me if wrong").
- Hard-coded text: score weights "trend checks 30 · RS rank 25 · theme rank 15 · constructive days 15 · tight stop 15" (:115), "₹5 Cr floor" (:170), "Tested" none.
- Setup-type codes and labels: 15+ types from setups.json types[] (SK sketch keys: EP_EVENT, EP_DELAYED, UNVERIFIED, EP_AHEAD, IPO_BREAKOUT, IPO_SETUP, MA_PULLBACK, MA_RECLAIM, HVC_RECLAIM, UNDERCUT_RALLY, SQUEEZE, FLAT_BASE_CHEAT, BASE_ON_BASE, AVWAP_PP, D2_CONTINUATION, THREE_BAR_RESET, REACTOR_SURGE, ACCUM_IN_BASE).

---

## 11. LAB (#lab)

Routed App.tsx:70 -> `views/lab/LabScreen.tsx` (342 lines). Children: `PullbackMap.tsx` (45 lines; mounted at LabScreen.tsx:301 - NOTE: the screen comment says "moved here from COMMAND", but CommandScreen does not import it), `LabEngineBlock` (components/pe/PeLinks.tsx:253-284), `LedgerDumbbells` / `BrakeHistory` (LabScreen local), `F12DumbbellQueue`, `F2HairlineLine`, `ChartCard`, `RungChip` (exported, also used by labRung.test.tsx), `EvidenceBadge` (lp_post_flush, ep, ipo_near_buy_point, generic_pullback, regime_flush_strike), `CalmState` E5.
Payloads: `snipe_ledger_summary.json` (:148 ledger: records, counted, pending, voided, firstSession, byState{STRIKE,FLUSH,RECOVERY,NORMAL,ALL}{all,last40,last20,pending,exits}, curve{STRIKE, ...}, brake{active, strikeMultiplier, window, minTrades, reason}, definition, asof), `lab_provenance.json` (:153: lanes[], studies[], feeds[]), `structure.json` (:163: fireRates, tooLoose, session), `setups.json` (useRegimeEngine snipes: PullbackMap), `teachers.json` + `market_state.json` (LabEngineBlock), `feature_registry` via lib/featureRegistry (allFeatures; design/data/feature_registry.json as baked import).

### 11.1 Top
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.hon | HonestyLine lab: "What: proof: what is tested and what is not · Do: read this before trusting a signal · Producing ..." (SCREEN_FILES.lab = snipe_ledger_summary.json) | SCREEN_FILES.lab | status | "proof" | CH.hon | LabScreen.tsx:177 |
| LB.ans | Answer box: "Study provenance not loaded: nothing on this page is read yet." or "Nothing is proven yet: K of N lanes passed the live test; the washout (dip-buy) lane shows ±x.xxR over its last n strike-window buys" | lab_provenance.json lanes[] (maturity SUPPORTED count), WASHOUT lane mean_r, paper_n | sentence (bold box) | "washout (dip-buy)", "lanes", "live test", "strike-window" | - | LabScreen.tsx:179-183 |

### 11.2 Maturity ladder (LabScreen.tsx:186-210)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.lad.head | "Maturity ladder: N decision lanes" + "Rungs: Proven · Studied, not live · Watching live · Not yet proven · Failed" | lab_provenance.json lanes.length | head | "decision lanes", "Rungs" | - | LabScreen.tsx:188-189 |
| LB.lad.row | Per lane: name (bold), RungChip (Proven / Failed · live / Failed · history study / Failed / Studied, not live / Watching live / Not yet proven), paper n (or "N frozen" or "no ledger"), net R with 95% CI "±x.xxR [lo, hi]R" or "N open · no resolved fills" or "no lane ledger yet", note text; hover: name, maturity, paper n, frozen count, lift vs controls, note, source_file key_path | lab_provenance.json lanes[].{id, name, maturity, maturitySource, paper_n, mean_r, ci95, note, source_file, key_path, ledger_n_frozen, ledger_n_open, lift_r, lift_ci95} | row grid | "SUPPORTED/PROVEN/CONTRADICTED/HISTORICALLY_STUDIED/FORWARD_OBSERVED", "frozen", "lift vs controls", "95% CI", "paper n", "open" | TN.W.decision (lane words), DR lanes | LabScreen.tsx:121-138, 199-209 |
| LB.lad.empty | "No lane rows loaded." | - | empty | - | - | LabScreen.tsx:198 |

### 11.3 Studies (LabScreen.tsx:213-254)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.stu.head | "Studies: what we tested" + "N study files · prereg hash where the file carries one · second-reader provenance" | lab_provenance.json studies.length | head | "prereg", "second-reader" | - | LabScreen.tsx:215-216 |
| LB.stu.row | Per study: name, verdict stamp (headlineStamp face via formatStudyVerdict(verdict_label, mean, ci)), verdict sentence, display numbers (s.display), prereg hash (first 8 chars…, hover full SHA256 or "No prereg hash"), source file | lab_provenance.json studies[].{id, name, verdict_label, verdict, display, prereg_sha256, source_file, metrics (headline keys: headline_mean_net_r, pooled_mean_net_r, model_k5_mean, skill_total_mean, confirm_mean_net_r, f10_best_mean_net_r; CI keys: confirm_net_r_ci95, pooled_ci95, model_k5_ci95, skill_total_ci95)} | grid row | "prereg", "SHA256", "second-reader", "CI", "headline" | SU.p8 study verdicts | LabScreen.tsx:226-238, 114-118 |
| LB.stu.family | Per family row under the study: family name, "· N cells", verdict chip, "cell_id · n N · net R ±x.xxR [CI]" | lab_provenance.json studies[].families[].{family, cells, cell_id, n, mean_net_r, net_r_ci95, verdict} | sub-row | "cells", "net R", "CI" | - | LabScreen.tsx:239-250 |
| LB.stu.empty | "No study rows loaded." | - | empty | - | - | LabScreen.tsx:225 |

### 11.4 Live ledger (LabScreen.tsx:257-262)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.led.head | "Live ledger: net R by regime" + EvidenceBadge lp_post_flush + "after costs" (hover ledger definition) | snipe_ledger_summary.json definition | head | "net R", "after costs" | CM.lp.evidence | LabScreen.tsx:258 |
| LB.led.dumb | Dumbbell queue (F12) per state row (STATE labels "STRIKE · n", "FLUSH DAY · n", "RECOVERY · n", "NORMAL · n", "ALL DAYS · n") : hollow = all-history mean R, solid = last 40 trades mean R, whisker = 95% interval of last 40 ; delta "±x.xxR" ; title "Strike-window buys average ±x over the last 40 trades, against ±y over all history" ; sub "hollow dot = all history · solid dot = last 40 trades · line = 95 % interval of the last 40 · one bead = 0.05 R · dashed = zero · ▲ better lately, ▼ worse lately" ; per-row hover (state definition: "The tested buy window", "Entries are never taken today", "Rebound phase", "No flush in the last 10 sessions", "Every resolved snipe"; n, mean, CI; open count) | snipe_ledger_summary.json byState[k].{all{n,meanR,ci95}, last40{n,meanR,winPct,ci95}, pending} | dumbbells | "R", "95 % interval", "last 40 trades", "still open", "strike window" | LB.brake.hist | LabScreen.tsx:33-44 |
| LB.led.foot | "N counted of M records since <firstSession> · V voided · repeats inside 4 sessions are not counted" | snipe_ledger_summary.json counted, records, firstSession, voided | caption | "voided", "repeats inside 4 sessions" | - | LabScreen.tsx:261 |
| LB.led.empty | "Loading the ledger…" | - | empty | - | - | LabScreen.tsx:260 |

### 11.5 Size brake (LabScreen.tsx:265-270)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.brake.head | "Size brake (current ledger)" + chip "ON" / "OFF" | snipe_ledger_summary.json brake.active | chip | "brake", "ON / OFF" | CM.band.brake | LabScreen.tsx:266 |
| LB.brake.say | brakeLine(brake) sentence (e.g. size multiplier and reason) or "No brake read yet." | brake | sentence | - | TN.W.brake | LabScreen.tsx:267 |
| LB.brake.rule | "Rule: when the last 40 resolved strike buys average below zero, new size in the strike window is cut to ×0.5. It needs at least 20 trades to speak." (values from brake.window (default 40), strikeMultiplier (default 0.5), minTrades (default 20); hover brake.reason) | brake.{window, strikeMultiplier, minTrades, reason} | sentence | "strike buys", "×0.5" | - | LabScreen.tsx:268 |
| LB.brake.hist | BrakeHistory: F2 hairline of rolling net R of STRIKE buys (curve.STRIKE) ; title "The strike-window average is ±x.xx: the brake is on/off" ; sub "one line = the rolling average net R of resolved strike buys · dashed = zero · under the dashed line the brake halves new size · values from snipe_ledger_summary.json" | snipe_ledger_summary.json curve.STRIKE[[date, value]] | hairline | "rolling", "halves new size" | LB.led.dumb | LabScreen.tsx:46-55, 269 |
| LB.brake.none | "No strike history yet." | - | empty | - | - | LabScreen.tsx:48 |

### 11.6 Engine block (LabEngineBlock, PeLinks.tsx:253-284; mounted LabScreen.tsx:272)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.eng.head | "Engine: setup sheets, state vector, coverage" + "EXPERIMENTAL · attention only · untested" | static | head | "EXPERIMENTAL", "untested" | MK.eng.head | PeLinks.tsx:261 |
| LB.eng.sheets | "Setup sheets" table: Setup (teacherSetupWords), Teacher, Intended states (gate), Mechanism (first 90 chars), Fired today (fired [of evaluated]), Status: "provisional | doc-only or set" · "on today | off today" · "forward-paper n: 0" (hard-coded 0) | teachers.json teachers[].setups[] (setup, teacher, gate, mechanism, provisional, intendedToday) + diagnostics{setup}.{fired, evaluated} | table | "provisional", "forward-paper n: 0", "doc-only", "intended states" | MK.eng.switch | PeLinks.tsx:263-271 |
| LB.eng.state | PeStateTableView (state vector, all fields) (UNRESOLVED internals in PeEngine.tsx) | market_state.json | table | state vector fields | MK.eng.strip | PeLinks.tsx:273 |
| LB.eng.cov | "Rule coverage" list: each coverage key with "N% of rules cited by a setup" | teachers.json coverage{k: {rules_total, cited_by_a_setup}} | list | "rules cited" | - | PeLinks.tsx:274-281 |

### 11.7 Feeds health & detectors (LabScreen.tsx:274-298)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.feed.head | "Feeds health & Detectors" + "source integrity · structure detector status" | static | head | "Detectors" | - | LabScreen.tsx:276-277 |
| LB.feed.chips | "Feeds Health (design/data/feeds/feed_registry.json)": chips "<feed id>: <status>" (hover reason or source file) ; "feed registry not loaded" | lab_provenance.json feeds[].{id, status, reason, source_file} | chips | feed ids (not captured in payload) | TN.H.fo "F&O ban: not served yet" | LabScreen.tsx:281-287 |
| LB.feed.det | "Detectors (structure.json)": "N detectors, all untested; M fire too often (fireRates, tooLoose, session S)." or "structure.json not loaded: detector status unknown." | structure.json fireRates (count), tooLoose (count), session | text | "detectors", "all untested", "fire too often" | MP / FL K4 shapes | LabScreen.tsx:289-295 |

### 11.8 Pullback map (LabScreen.tsx:300-301)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.pbmap | PullbackMap "Leader pullback map (moved here from COMMAND)" (sn = snipes) — internals UNRESOLVED (PullbackMap.tsx 45 lines) | setups.json snipes | map | "leader pullback" | CM.lp table | LabScreen.tsx:301; PullbackMap.tsx |

### 11.9 Feature registry (LabScreen.tsx:304-327)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.reg.head | "Feature registry: what is proven" + "N analytics · source design/data/feature_registry.json" | lib/featureRegistry allFeatures() (registry baked into TS) | head | "analytic", "feature registry" | - | LabScreen.tsx:305 |
| LB.reg.row | Per analytic (sorted PROVEN, PROMISING, UNPROVEN, UNTESTED): name, maturity cell ("Proven" if provenGate passes, "Watching live" for PROMISING, else "Not yet proven"; amber "source missing" chip when name has "replay N 2,017" or evidence says "no study file contains it"), role (default "display"), evidence text + caveat ; hover id + statusMeaning | featureRegistry (status, name, role, evidence, caveat, id) | row grid | "PROMISING", "UNPROVEN", "UNTESTED", "replay N 2,017", "source missing", "caveat" | - | LabScreen.tsx:307-325 |
| LB.reg.none | "The registry file did not load." | - | empty | - | - | LabScreen.tsx:326 |

### 11.10 Doors (LabScreen.tsx:329-338, DOORS 57-66)
| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| LB.door.breadth | "Breadth details" → MARKET (body "Six breadth numbers and five breadth charts."; badge regime_flush_strike) | static | door button | "regime_flush_strike" | MK.lab | LabScreen.tsx:58 |
| LB.door.move | "Where the move is" → MARKET ("Sector breadth heat and the 4% movers by theme.") | static | door | - | MK.move | LabScreen.tsx:59 |
| LB.door.ep | "EP research" → EP (badge ep) | static | door | - | EP.table | LabScreen.tsx:60 |
| LB.door.ipo | "IPO research" → IPO (badge ipo_near_buy_point) | static | door | - | IP.tile.rs | LabScreen.tsx:61 |
| LB.door.setups | "Setup diagnostics" → SETUPS | static | door | - | SU.p2..p7 | LabScreen.tsx:62 |
| LB.door.v1 | "Legacy (v1)" → TODAY (badge generic_pullback): "Focus zone, Advisor list and the leaders-by-RS plot." | static | door | "Legacy (v1)", "Focus zone" | TD.legacy.v1 | LabScreen.tsx:63 |
| LB.door.record | "Record" → RECORD (frozen "18 Sep" E5 calm) | static | door + calm | "frozen" | RecordView (route App.tsx:112, not in nav) | LabScreen.tsx:64 |
| LB.door.compare | "Compare" → COMPARE (frozen "18 Sep") | static | door + calm | "frozen" | IpoCompare? (route #ipo-compare) | LabScreen.tsx:65 |

### 11.11 Notes
- LAB has no numbers in the source file itself (comment: "No numbers live in this file"); all figures come from lab_provenance.json and snipe_ledger_summary.json.
- Routes not in MastNav: RECORD (App.tsx:112 `tab === "record"`) and COMPARE (`#ipo-compare`) only via LAB doors.
- Route `matrix` (App.tsx:113 MatrixView, legacy) and `detail`/`stock` (App.tsx:117-118) are not nav screens; not inventoried (out of scope of the 11 nav screens).
## 12. Shared chrome (rendered under every screen)

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| CH.brand | Brand block "SatMaps" + 9-cell mark | static | brand | - | - | MastNav.tsx:49 |
| CH.nav.stage | Stage labels above the nav: "routine", "1 WEATHER", "2 UNUSUAL", "3 ENTRY", "4 MANAGE", "PROOF" | static NAV_GROUPS | group labels | "WEATHER / UNUSUAL / ENTRY / MANAGE / PROOF" | - | MastNav.tsx:14-21, 34 |
| CH.nav.items | Nav links: TONIGHT, MARKET, TODAY, MAP, RADAR, COMMAND, FLOW, EP, IPO, SETUPS, HOLDINGS, LAB (selected = is-selected, aria-current) | static NAV_GROUPS | links | "HOLDINGS" (is a step of TONIGHT) | TN step 4 | MastNav.tsx:15-20, 36 |
| CH.nav.alias | RECORD and COMPARE highlight LAB (no own nav item) | NAV_ALIAS | (no visible item) | "Record", "Compare" | LB.door.* | MastNav.tsx:23 |
| CH.date (G-DATE) | Date stamp top right: "<fmtDay(date)> · EOD" or "date unknown"; hover: the session of the newest consistent run; decision record note "Decision record built for <d> from <d> data; the data day shown is <d>." | freshness.json expected + decisions.json (drDates) via mastDate lib/honesty.ts:33 | text | "EOD" | every screen | MastNav.tsx:52; honesty.ts:33-38 |
| CH.theme | Theme switch (sun / half-moon glyph, aria-pressed) | theme | toggle | - | - | MastNav.tsx:53 |
| CH.hon (HonestyLine) | Line under the mast on every screen: "What: <screen what> · Do: <screen doText> · Producing: yes | stale since <d> | not yet proven | failed | loading · <n> <unit> (<file>) · built <HH:MM D Mon>" plus optional "older inputs: <file> <d> +k", "missing: ...", "decision record: not built | degraded | stale | failed" | freshness.json screens.<screen> (preferred) else computed from each file's own session (honesty.ts:42-63); count from primary file (fileMeta countOf) | status line (role=status; is-warn class when stale/failed) | "Producing", "stale since", "not yet proven", "decision record", "degraded", "older inputs", "built" | repeated on all 11 screens (per-screen what/doText in section 1-11) | HonestyLine.tsx:31-50; honesty.ts:42-79; lib/honesty.ts SCREEN_FILES (lines 66-79) |
| CH.calm | Calm states (CalmState, every screen): E0 "loading <file>", E1 "Tonight's <step> did not run (<file>). Showing nothing rather than old names. Last good: <d>.", E2 "Showing <asOf>; latest trading day <expected>.", E3 "Quiet: nothing crossed its usual today (checked n of m).", E4 "Not yet proven" (maturity), E5 "frozen since <d>", E6 "<feed> missing for <range>; <what> is limited." | CalmState.tsx:12-30 | calm line | "E1..E6 codes (hover/ data-calm only)" | - | CalmState.tsx |
| CH.pe.engine | EngineStateLineLive (on TONIGHT, COMMAND TopBand, MARKET engine block): bold router head + sub-line; "PE" calm text if market_state.json missing: "Market state not built yet" (PeCalm) | market_state.json + teachers.json | link line | "router", "setup switches", "EXPERIMENTAL" | MK.eng | PeLinks.tsx:221-225; PeEngine.tsx:PeCalm |
| CH.footer | Analytics disclaimer under the screen body (5 screens with the same wording: MARKET, TODAY, MAP, SETUPS, FLOW: "Analytics tool — not investment advice and not research. Not a SEBI-registered investment adviser or research analyst." + computed-from-EOD clause) | static | footer text | "SEBI-registered" | MK.footer, TD.footer, MP.footer, SU footer, FL footer | MarketScreen.tsx:169; TodayScreen.tsx:228; MapScreen.tsx:334; SetupsScreen.tsx:176; FlowScreen.tsx:214 |
| CH.keys | Keyboard hints: "p pin · Enter open · n next · ? keys" (TONIGHT only); GlobalKeys component (components/foundation/GlobalKeys.tsx, 90 lines; NOT inventoried) | static | footer text | "p pin", "? keys" | TN.footer.keys | TonightView.tsx:269; GlobalKeys.tsx |
| CH.overlay | StockOverlay (components/foundation/StockOverlay.tsx, 25 lines): loads today_slice.json for symbol drawer on TONIGHT; opened on Enter/row click | today_slice.json | drawer | - | TD stock drawer | StockOverlay.tsx:10; TonightScreen.tsx:58 |
| CH.freshness | Freshness module (components/freshness/Freshness.tsx, 116 lines): loads freshness.json (expected session, sessions list, files[], screens{}) | freshness.json | (feeds G-DATE, HonestyLine, sessions strip) | - | - | Freshness.tsx:19 |
| CH.decision | DecisionRecord (lib/decisions.ts, useDecisions) feeds call words on TONIGHT / COMMAND / IPO / EP and honesty notes | decisions.json | (call words, lastGoodSession) | "decision record", "lane" | - | lib/useDecisions.ts; lib/decisions.ts |
| CH.regime.clock | RegimeClock compact on TODAY / MAP / CMD top band / MARKET (used as MARKET STATE block) | setups.json regime, snipe_ledger_summary.json, market_state.json | clock | "MARKET STATE", "legacy verdict" | TD.stat.regime, MP.stat.regime | RegimeClock.tsx |

Not on any screen (defined, possibly orphan): `components/foundation/CalmState` used by many; `views/market/MarketStat` (no importer); `views/market/MarketLite` (no importer); `views/radar/RadarList.tsx` (no importer in App/screens found); `views/command/PresencePanel.tsx` (CommandScreen imports PresenceWheel instead); `views/command/PullbackMap.tsx` (mounted only on LAB); `views/TodayView.tsx`, `FlowView.tsx`, `SetupsView.tsx`, `DetailView.tsx`, `MatrixView.tsx`, `RecordView.tsx`, `MapView.tsx` (legacy routes via App.tsx:100-118, not nav screens).

## 13. Payload files referenced by the screens (size on disk, readers)

Sizes from `web/public/data` listing (bytes). Directories are listed as 0 (their contents were not measured).

| payload | size (bytes) | read by (screen: file:line) |
|---|---|---|
| decisions.json | 7,528,480 | CHROME (CH.date, CH.hon, CH.decision); TN (useDecisions TonightScreen.tsx:24); CM (CommandScreen.tsx:123); IP (IpoScreen.tsx:75); EP (EpScreen.tsx:61) |
| setups.json | 3,925,981 | TN (RegimeClock.tsx:34; TonightView via regime); MK (RegimeClock); TD (focus.tsx:60 via useSetups, TodayScreen.tsx:75); MP (regime); CM (regime snipes); FL (FlowScreen.tsx:59); SU (SetupsScreen.tsx:84); IP (useSetups); LB (regime snipes) |
| today_slice.json | 3,741,384 | MK (MarketScreen.tsx:88); TD (TodayScreen.tsx:79); MP (MapScreen.tsx:126); RD (RadarScreen.tsx:216); CM (CommandScreen.tsx:130); FL (FlowScreen.tsx:48); SU (SetupsScreen.tsx:85); IP (IpoScreen.tsx:86); TN (StockOverlay); MK-lite (orphan) |
| advisor_analysis_request.json | 2,856,287 | not found in the screen files inventoried (listed under data; no reader located in this pass) |
| edge.json | 2,287,451 | TD (EdgeDrawer.tsx:80); MK (useEdge MarketScreen.tsx:82); MP (MapScreen.tsx:124); CM (CommandScreen.tsx:120); IP (IpoScreen.tsx:81); SU (SetupsScreen.tsx:74); EP via useSetups only (none direct) |
| cluster_radar.json | 1,737,817 | RD (lib/radar.ts:19); CM (CommandScreen.tsx:130 radar for GroupsCard) |
| ipo.json | 1,616,465 | IP (IpoScreen.tsx:85); IpoCompare (IpoCompare.tsx:13) |
| teachers.json | 1,073,780 | TN (PeLinks.tsx:98, TonightView via switchboard); MK (MarketEngineBlock PeLinks.tsx:230); CM (indirect); LB (LabEngineBlock PeLinks.tsx:254); SU (SetupsScreen.tsx:80); FL (useEngFilter); RD (useEngFilter); TD (EdgeDrawer WhyFired) |
| readings.json | 1,289,325 | TD (Readings.tsx:23 via EdgeDrawer); MP (useReadings MapScreen.tsx:115) |
| leaders.json | 1,480,724 | TD (lib/leaders.ts:26 useLeaders); SU (via focus); setups/advisor.tsx:117 |
| features.json | 1,533,700 | TD (StockCharacter.tsx:18 via EdgeDrawer) |
| monitor.json | 490,505 | MK (MarketScreen.tsx:87, MarketLine.tsx:10 via useMonitor); TD (MarketLine in legacy block); MP (useMonitor MapScreen.tsx:14,133); TN (indirect via MarketLine not on TN) |
| monitor_days/<date>.json | dir | MK (NamesDrawer MarketScreen.tsx:301) |
| archetypes.json | 870,494 | CM (useArchetypes CommandScreen.tsx:20,123); TD (lib/archetypes via EdgeDrawer archPlan) |
| theme_tells.json | 873,345 | RD (ThemeTells.tsx:25) |
| rs_quality.json | 553,274 | CM (lib/edges useRsQuality) |
| structure.json | 478,835 | FL (FlowScreen.tsx:63); MP (useStructure MapScreen.tsx:107, lib/chips); TD (useStructure EdgeDrawer.tsx:235); CM (PresenceWheel/PresencePanel via flowHover); LB (LabScreen.tsx:163); TN (HoldingsBody useStructure TonightView.tsx:165); PeLinks (indirect) |
| alerts.json | 463,806 | CM (CommandScreen.tsx:130 for GroupsCard) |
| ep.json | 442,744 | EP (EpScreen.tsx:70) |
| event_guard.json | 97,156 | CM (useEventGuard CommandScreen.tsx:21, EventChip); TD (EdgeDrawer.tsx:30 useEventGuard) |
| presence.json | 120,788 | TN (usePresence lib/presence.ts:34); CM (CommandScreen.tsx:120) |
| kalman.json | 90,532 | TD (WhyFiredBlockLive, PeLinks.tsx:213) |
| jlaw_edges.json | 173,248 | CM (useJlaw lib/edges) — floors for SnipeTable |
| in_play.json | 178,097 | not located in screen files inventoried |
| rts_events.json / rts_histories.json / rts_metrics.json / rts_ohlc.json / rts_pack.json | 173,955 / 52,960 / 60,884 / 71,446 / 150,136 | legacy routes only (RecordView.tsx:19, FlowView.tsx:26-27, StockChart.tsx:19-20, SetupsView.tsx:26, App.tsx:53) — not nav screens |
| ipo_casebook.json | 15,645 | IP (IpoScreen.tsx:86, Learn) |
| lab_provenance.json | 51,783 | LB (LabScreen.tsx:153); SU (useStudies lib/chips.ts:33) |
| snipe_ledger_summary.json | 25,288 | TN (TonightScreen.tsx:30, RegimeClock.tsx:35); MK (via useRegimeEngine); LB (LabScreen.tsx:148); TD (RegimeClock) |
| freshness.json | 13,044 | all screens (Freshness.tsx:19; HonestyLine via useFreshness) |
| flow_panel.json | 9,293 | MK (FlowPanel.tsx:45 via MARKET and used on MarketLite) |
| market_state.json | 7,514 | TN, MK, TD (RegimeClock), MP, CM (TopBand), IP (IpoScreen.tsx:82), EP (EpScreen.tsx:64), RD (none), PeEngine on most screens |
| exit_versions.json | 5,157 | TN (ExitPlanLineLive PeLinks.tsx:172 via HoldingsBody); TD (EdgeDrawer exit line) |
| positions_copilot.json | 4,147 | TN (TonightScreen.tsx:30 HOLDINGS); CM (CommandScreen.tsx:131 GroupsCard) |
| decision_strip.json | 2,995 | TN (DecisionStripLive DecisionStrip.tsx:117) |
| chart_review.json | 815 | SU/TD advisor (advisor.tsx:101) |
| advisor_analysis.json | 362 | SU/TD advisor (advisor.tsx:60) |
| advisor.json | 169 | SU/TD advisor (advisor.tsx:334) |
| position_alerts.json | 90 | not located in screen files inventoried |
| presence_weights.json | not in listing | CM (CommandScreen.tsx:124 "weights: fitted <date>") — referenced, not present in the listing read; size unknown |
| barfi_15m.json | 8,194 | TD/SU advisor (advisor.tsx:169: BarfiPanel) |
| tf_read.json | 17,205 | SU advisor (advisor.tsx:294) |
| edge_series/ | dir | TD (EdgeDrawer.tsx:85), EP (none; uses ep_series) |
| ep_series/ | dir | EP (EpScreen.tsx:175 useEpSeries) |
| ipo_series/ | dir | IP (IpoScreen.tsx:245) |
| candles/ | dir | TD (TodayScreen.tsx:745 StockPanel); SU (candles in setups.json too) |
| footprint/ | dir | TD (EdgeDrawer footprint import) |
| _replay/ | dir | TN/CM (usePresence replay, lib/presence.ts:38) |
| _bakeoff/ | dir | not located in screen files inventoried |
| companion/ | dir | not located in screen files inventoried |
| archive/, leaders_series/ | dir | leaders_series not located; archive not read by screens |

## Unresolved components (read by name only, not inventoried row by row)
- `views/radar/GroupConstellation.tsx` (361), `views/radar/RadarRRG.tsx` (90), `views/radar/ThemeTells.tsx` (149), `components/stock/StockPanel.tsx` (RADAR drawer), `views/radar/RadarList.tsx` (68, no importer found)
- `views/command/PresenceWheel.tsx` (240: the UNUSUAL BUYING panel actually mounted on COMMAND), `OtherSetups.tsx` (53), `GroupsCard.tsx` (96), `RowSpark.tsx` (41), `PullbackMap.tsx` (45, mounted on LAB only), `TopBand` (read, inventoried)
- `views/flow/CoilMap.tsx` (244, FLOW NEW default), `CoilLadder.tsx` (225, FLOW CLASSIC), `lib/conceptCoil.ts`, `lib/coilLadder.ts`
- `views/ep/epDiagrams.tsx` (67), `components/outcomes/OutcomeHorizonLadder.tsx` (111), `components/outcomes/epLadderAdapter.ts` (34), `components/outcomes/ipoLadderAdapter.ts` (118), `lieflat/G4DotWaffle`
- `views/ipo/IpoTilesV2.tsx` (208: ChangedTile, BuyPointTile, RsTile, HistoryTable, TrendTemplate), `ipoDiagrams.tsx` (101), `ipoPlain.tsx` (88), `ipoLock.tsx` (20), `IpoCompare.tsx` (36)
- `views/setups/focus.tsx` (200: FocusCard, LeadersByTheme, Mini, WatchNext, ZoneHead, SelectionSummary), `advisor.tsx` (417: Advisor, AdvTape, BarfiPanel, ChartNote, PiNote, SharedAnalysisStock, epLine, ipoLine), `SinceOutcome.tsx` (101), `ThemeMatrixView.tsx` (48), `GateChips.tsx` (26), `rowChips.tsx` (22), `components/visual/GateFunnelBar`, `SetupEdgeChart`, `GatePillStrip`, `SnipeChips`, `PlanRulerMini`, `EventChip`
- `today/edge/EdgeDrawer.tsx` lines 301-548 (EdgeThemeDrawer body, PhaseNote usage, footprint/readings panels, stock drawer tail), `today/edge/EdgeStrip.tsx`, `today/edge/ArchPanel.tsx`, `today/edge/StockCharacter.tsx`, `today/leaders/LeaderPanel.tsx` / `LeadersBoard.tsx`
- `components/viz` (HeatStrip, HeatCells, ShareBar, ViewToggle, ViewSwap, ViewPick, HoverBus), `components/lieflat/*` internals (F2, F5, F10, F11, F12, F13, F17, G21, L3 were read only by usage)
- `components/pe/PeEngine.tsx` (PeStateStripView, PeStateTableView, PeCalm), `components/freshness/Freshness.tsx` internals, `components/foundation/GlobalKeys.tsx` (90), `components/evidence/EvidenceBadge.tsx`
- `views/market/BreadthRiver.tsx` was read; its `ConceptCard` (components/viz) internals were not.
- `views/map/SectorLead.tsx` read (new/classic mode only).
- `views/lab/LabScreen` `PullbackMap` internals unresolved.



### 9.9 Step-0 component inventory (IPO overhaul, 2026-11-08)

Read before implementation; completes the un-inventoried IpoTilesV2, ipoDiagrams, ipoPlain, ipoLadderAdapter and IpoCompare rows. Source lines describe the pre-overhaul files.

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| IP.tv2.chg.head | "What changed since last week?" + summary counts "N new · N broke out · N failed · N dropped out" | items vWk, boWk, brokeWk, vWk (live IPOs) | details summary | "dropped out" | IP.tile.changed | IpoTilesV2.tsx:41-46 |
| IP.tv2.chg.new | group "NEWLY NEAR A BUY POINT": up to 3 name chips + "+N more ▸ list" (sets filter); note "breakout" or "x% to go" | items v=EDGE, vWk != EDGE, bo, dist | chip grid | "EDGE", "to go" | IP.tb.filt | IpoTilesV2.tsx:50-53,60-68 |
| IP.tv2.chg.bo | group "BROKE OUT": chips sorted by max boWk volume, note "dd/mm x.x× vol" | items boWk [date, rvol, close] | chip grid | "vol" | IP.dr.facts Volume today | IpoTilesV2.tsx:54 |
| IP.tv2.chg.fail | group "BASE FAILED": chips note "under ₹baseLow" | items brokeWk, baseLow | chip grid | "base failed" | IP.dr.facts | IpoTilesV2.tsx:55 |
| IP.tv2.chg.lost | group "NO LONGER NEAR A BUY POINT": chips note = v lower-case | items vWk=EDGE, v | chip grid | "EDGE" | IP.dr.verdict | IpoTilesV2.tsx:56 |
| IP.tv2.mini | MiniRange 124x18 SVG: base low, close, buy point tick, ink dot (breaking out) | items baseLow, close, pivot, bo | range bar | - | IP.row.range | IpoTilesV2.tsx:71-78 |
| IP.tv2.buy.row | BuyPointTile row: rank, IpoChip, symbol + SME tag, MiniRange, distance ("x% to go" / BREAKOUT / "x% past"), VolGlyph (10-day volume vs prior 40, dry/rising/flat), shape + depth + age + constructive/weak base days, LockChip, RowDetails (SpecialistNote, SelectionSummary) | items dist, bo, volTrend, shape, depth, months, age, cpBase, listed, kind | ranked table | "to go", "dry", "rising" | IP.list.* | IpoTilesV2.tsx:80-96 |
| IP.tv2.buy.head | "Which IPOs are within 5% of the buy point?" + count "N near buy point"; show-all toggle "show top 12 / show all N" | nearBuy count | heading | "buy point" | IP.tb.edge | IpoTilesV2.tsx:66-68,99 |
| IP.tv2.vol | VolGlyph: ▼ dry (<0.8×), ▲ rising (>1.25×), ■ flat; "–" when too young | items volTrend | glyph | "dry", "rising" | - | IpoTilesV2.tsx:30-33 |
| IP.tv2.stage | StageTile (NOT MOUNTED on IpoScreen: dead export): stage counts LISTING WEEK / IN A BASE / WITHIN 5% / BREAKING OUT, out-of-zone PAST THE BUY POINT / BOTTOM CARVING / UNDER ISSUE PRICE, names nearest next stage | items age, bo, inBase, dist, shape, issue | stage path | "bottom carving" | IP.plain.shape | IpoTilesV2.tsx:108-133 |
| IP.tv2.cohort | CohortTile (NOT MOUNTED: dead export): last 6 listing months, share above issue / above day-1 high / in a base (bars), best liquid name per month | items listed, checks, inBase, retI | table with in-cell bars | "above day-1 high" | IP.learn.cohort (CohortChart) | IpoTilesV2.tsx:137-161 |
| IP.tv2.rs.row | RsTile row: rank, VerdictStamp (IPO SETUP prefix), symbol, RS high date, % under high, RS percentile (* = under 63 sessions) ; "both at new highs" sub-line | items rsNhDay, pxFromHigh, rsPct, rsShort, rsNh, rsNhBefore | ranked rows | "RS high", "under high" | IP.dr.facts | IpoTilesV2.tsx:166-172 |
| IP.tv2.hist | HistoryTable: lede sentence (median breakout 20 and 60 days later, % still above buy point after 20 days, % lost day low), table by group (breakouts, 5/20/60-day median and up-share, above buy point after 20 days, lost day low within 20 days), note | ipo.json history.rows, listings, fromYear, events, note | table + lede | "median", "day low" | IP.ladder | IpoTilesV2.tsx:186-201 |
| IP.tv2.trend | TrendTemplate: "TREND TEMPLATE n of 8 (m checkable)" + 8 checks ✓ ✕ – | items tt.checks, pass_, can | checklist | "trend template", "150/200-day" | IP.dr.tt | IpoTilesV2.tsx:204-208 |
| IP.plain.verdict | IpoChip words: Near buy point / Resting / Too far / Below IPO price / can't buy (thin) / Not an IPO; hover = tip + raw specialist code | ipoVerdict(x) | chip | "EDGE" (hover) | IP.hchip.* | ipoPlain.tsx:9-40 |
| IP.plain.near | nearBuy(x): kind ipo, liquid, not below issue, breakout or 0-5% under buy point | items | rule (drives counts) | - | IP.hchip.near | ipoPlain.tsx:24 |
| IP.plain.age | ageWord: "listed N days ago" / "listed N months ago" | items age, months | text | - | IP.row.sym | ipoPlain.tsx:43 |
| IP.plain.dot | DotStrip (IP1 NEW, EmphasisStrip signed-log -80..200%, rows RESTING/RISING/FALLING vs 20-day average, labels for near-buy names up to 8) and DotStripClassic (CLASSIC linear jitter strip, lock-up rings) | items retI, inBase, sma20, lock | strip, toggled | "signed-log" | IP.hero.dots | ipoPlain.tsx:59-110 |
| IP.plain.lock | LockChip (SEBI windows: anchor unlock watch, pre-IPO cliff; clean window hidden) | listed, session | chip | "SEBI", "lock-in" | IP.row.sym | ipoLock.tsx:1-20 |
| IP.diag.life | IpoLifecycle diagram: LISTING WEEK → FINDING A BASE → NEAR THE BUY POINT → BREAKOUT, WAIT band, BOTTOM CARVING and BROKEN LISTING terminals, counts per phase | counts week/base/near/bo | svg diagram | "BOTTOM CARVING", "BROKEN LISTING" | IP.learn.life | ipoDiagrams.tsx:16-39 |
| IP.diag.flow | VerdictFlow diagram: six decision diamonds (real IPO, listing week, ₹1 Cr a day, above issue and day-1 low, base over 35% deep, within 5% of buy point), stop labels, EDGE terminal | constants (no data) | svg flowchart | "EDGE", "NO EDGE" | IP.learn.flow | ipoDiagrams.tsx:42-60 |
| IP.diag.shape | ShapeGlyph: 8 schematic line glyphs (no price data) for the seven base shapes and "too fast" | constant G map | glyph | - | IP.learn.shapes | ipoDiagrams.tsx:63-81 |
| IP.ladder.adapt | adaptIpoLadder: maps ipo.json study.ladder to the shared OutcomeHorizonLadder (cohorts by listing age, rows by class, shapes = signal types, fill "buy stop" touch-entry, coverage and caveat text) | ipo.json study.ladder | data adapter | "buy-stop", "PIT" | EP.outcome (epLadderAdapter) | ipoLadderAdapter.ts:1-118 |
| IP.ladder.note | Ladder caveats: "not PIT or complete", "repeated attempts are correlated, not independent", "UNKNOWN_HISTORY" | ladder reference_meta, limitations | text (inside OutcomeHorizonLadder) | "PIT", "UNKNOWN_HISTORY" | - | ipoLadderAdapter.ts:60-79 |
| IP.cmp.route | #ipo-compare route (IpoCompare): before (Observable Plot) vs after (ECharts / diagram-design) for cohort, distance, funnel and shape tiles; not in nav | ipo.json cohort, items | side-by-side charts | "BEFORE · OBSERVABLE PLOT" | IP.learn.* | IpoCompare.tsx:1-36 |
| IP.cmp.ids | IpoCompare tiles reuse CohortChart, DistChart, Funnel, ShapeTree from IpoScreen (kept exported) | - | - | - | - | IpoCompare.tsx:4 |

### 4.8 Step 0 additions (MAP, UX brief 6): SectorLead rows (`views/map/SectorLead.tsx`, read in full)

Source: `web/src/views/map/SectorLead.tsx` (before brief 6: 45 lines; `SectorLead` with a ViewToggle MP4 and a classic prop; `SectorPanels` renders the NEW view). Rendered on MAP rail: yes (MapScreen.tsx rail).

| id | label on screen | source | visual today | jargon | duplicate of | file:line |
|---|---|---|---|---|---|---|
| MP.sl.toggle | ViewToggle "Sector view" NEW / CLASSIC (MP4) | local useViewMode("MP4") | toggle | "NEW", "CLASSIC" | MP.tm.view (MP2) | SectorLead.tsx (pre-brief-6) line 2-19 |
| MP.sl.head | header row "Sector · sorted by 1M" with columns 1D, 1M, 3M | groups tree (sector aggregate ret) | header row | "sorted by 1M" | MP.sector.lead | SectorLead.tsx SectorPanels header |
| MP.sl.row | sector name per row, click opens the sector | tree sec | row label | - | MP.rail.dots labels | SectorLead.tsx SectorPanels rows |
| MP.sl.cell | per window cell: diverging bar (zero line, up/down class) and value in a fixed column, hover "sector: 1D +x%, 1M ..." | tree ret[1D/1M/3M] | bar + number | "1D", "1M", "3M" | MP.rail.dots (same numbers) | SectorLead.tsx SectorPanels cells |
| MP.sl.classic | CLASSIC dot plot "Which sectors lead?" (SectorDots, MapScreen.tsx pre-brief) | tree ret | dot plot | "1D / 1M / 3M" | MP.rail.dots | moved to `views/map/RetiredMapViews.tsx` (brief 6) |
| MP.sl.heading | Panel heading "Which sectors lead?" added in brief 6 (the NEW view had no heading before) | static | heading | - | - | SectorLead.tsx SectorLead() |


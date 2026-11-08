# W7 — UX Review (measured) + Command Screen Spec

**Date:** 2026-10-26 · **Method:** live app at 1600×1000 (Vite :5197, data session 2026-10-16), every tab screenshotted and measured in the DOM · **Inputs:**
- `EDGE_ENGINE_DESIGN_2026-10-26.md` §9, §13, §14
- `W3_SPEC_REGIME_SNIPE_ENGINE_2026-10-26.md` §7
- Owner UI rules (memory): subtract before add; one no-scroll daily screen; "simple" means low load, not plain; every analytic gets a visual and motion; never regress Flow/Breadth/treemap/RRG; screens follow the method (scan → entry → size → manage → exit); an honesty layer on every tab; every UI spec ships a kill list + wireframe + element manifest.

---

## 1. Measurements

| Tab | Height (screens) | Numeric elements | Words | Charts | Verdict |
|---|---|---|---|---|---|
| **TODAY** | **6.4** | **742** | 2,601 | 37 | **Overloaded.** Breaks the locked "TODAY no-scroll at 1600×1000" rule |
| SETUPS | 4.0 | 156 | 1,063 | 20 | Dense: 5 desk cards × ~40 data points each above the fold |
| EP | 1.0 (inner scroll) | **646** | **3,021** | 104 | Prose-heavy, repeated boilerplate |
| IPO | 1.0 (inner scroll) | 308 | **3,318** | 106 | Prose-heavy, repeated boilerplate |
| MAP | 1.5 | 99 | 462 | 2 | Good |
| MARKET | 2.0 | 69 | 408 | 15 | Good (rich, purposeful charts) |
| FLOW | 1.0 | 41 | 195 | 1 | Lean, but encodes a rejected idea (§2.6) |
| RECORD / COMPARE | — | — | — | — | Legacy shell with a different nav, frozen at 2026-09-18 |

Font floor: 0 text nodes under 11px on TODAY (passes).

## 2. Findings

1. **Three regime vocabularies on three screens.** TODAY and MARKET say `STAND ASIDE`; MAP says `BEAR · 35 sessions`; the new engine says `FLUSH / STRIKE`. On 10-23 the engine reads FLUSH, which makes 10-26 STRIKE day 1, while every screen still says stand aside. The owner can't tell which one decides. → **One regime clock everywhere.**
2. **TODAY buries the decision under 24 theme cards** (≈ 30 numbers each, plus "show all 185 themes"). The reactor gauges mostly read 0–11% "surging", which carries almost no information. Single-stock "themes" compete with real clusters; that's how sugar was missed (EDGE §13). → **Replace with the Cluster Radar (seismograph + lifecycle) and a top-5 compact list.**
3. **Repeated boilerplate in EP and IPO.**
   - Every row repeats "REJECTED — This stock is rejected" / "UNKNOWN — This stock is unknown".
   - Empty full-width band headers (EP / CHART / MONEY) precede the paragraphs.
   - Multi-sentence "CHART" and "MONEY" prose sits in every list item.

   → **One status chip per row; the reason shows on hover; the prose moves to the drawer.**
4. **SETUPS desk cards** pack the gates, a chart, theme/coil/break/bid rows, stop/trigger rulers and base/delivery/volume panels into each card. It's a 4-screen page whose v1 gates are now retired by evidence. → **Becomes the snipe list (W3) with a 1-line plan per name; the detail moves to the drawer.**
5. **The new engine is invisible.** `regime`, `snipes` and `ledgerSummary` (W3) and `cluster_radar.json` aren't rendered anywhere yet.
6. **Leaders-by-theme plot and FLOW** both rank static RS level (x-axis RS 88–100; "prime coil zone" = RS ≥ 90 plus tight). The evidence:
   - RS level is weak;
   - RS acceleration and the "theme leader" flag are **negative**;
   - coils/anticipation have no edge.

   → **Re-encode as the RS-quality map** (RS63 × footprint-earned share, bubble = stretch; quadrants FRESH-EARNED / SPENT / BORROWED / LAGGARD). FLOW keeps its visual style (owner rule: never regress Flow).
7. **The drawer has good bones but the wrong participation metric and an empty slot.**
   - "Are big buyers taking delivery?" shows **delivery %**, which is sector-biased and arbitrage-contaminated in F&O names. → Use **delivery value z + ticket z + late strength** (the footprint strip).
   - "Did surges follow through?" is **empty** ("No reactor surges in the last 40 sessions"). → Swap in **footprint and absorption reads** when there are no surges.
   - Keep: the price chart with entry zone/pivot/stop, the constructive/weak barcode, the RS line, and the question-led panels.
8. **Legacy RECORD / COMPARE:** a different shell and nav, frozen data. → **Kill from the masthead**; reachable from LAB only.
9. **The information architecture is system-shaped** (MARKET / MAP / IPO / EP / FLOW / SETUPS), not method-shaped. The owner's loop:
   - evening: what is the market doing → what's moving → what to buy tomorrow → what to exit;
   - morning: confirm and strike;
   - always: manage positions.
10. **Freshness honesty is good:** the red banner states the failed refresh and the 4-session lag. Keep it. It stops being red once the refresh is fixed.
11. **No evidence status on any metric.** The owner can't tell proven signals from untested ones. → An evidence badge (PROVEN / PROMISING / UNTESTED / REJECTED) beside each analytic, from the feature registry.

## 3. Kill list (W7-A)

| Kill / collapse | Where | Replacement |
|---|---|---|
| 24 theme cards + "show all 185" on TODAY | `views/today/TodayScreen.tsx` group cards (~:211) | Cluster Radar panel (top-5 rows + seismograph); full list moves to the RADAR tab |
| Reactor gauges on theme cards | TodayScreen (~:249) | lifecycle chip + accumulation-breadth bar |
| "REJECTED/UNKNOWN — This stock is …" repeats | `views/ipo/IpoScreen.tsx`, `views/ep/EpScreen.tsx` list rows | one status chip; reason on hover |
| Empty EP/CHART/MONEY band headers and per-row prose | IPO/EP lists | prose moves to the drawer |
| `BEAR · 35 sessions` / `STAND ASIDE` regime labels | MAP stat row, MARKET banner, TODAY stat | one `RegimeClock` component |
| v1 desk cards (gates/rulers/mini-panels) | `views/setups/focus.tsx`, SetupsScreen | snipe list rows (W3 `snipes`) |
| Empty "Did surges follow through?" tile | `views/today/edge/EdgeDrawer.tsx` | footprint/absorption read when surges = 0 |
| RECORD / COMPARE masthead links | `App.tsx` (~:62-131) | LAB tab link |
| Leaders dot-plot RS 88–100 axis | TodayScreen (~:148) | RS-quality map (in RADAR / STOCK) |

## 4. New information architecture (method-first)

| Tab | Job in the loop | Contents |
|---|---|---|
| **COMMAND** (default, evening) | decide tonight | regime clock · exits due · snipe list (ACT/STALK) · in-play list · top-5 clusters · open risk. **One screen, no scroll.** |
| **RADAR** | what's moving and who's behind it | theme seismograph · lifecycle board · cluster table (sub-industry / super-theme / emergent / micro / illiquid lenses) · treemap (from MAP, kept) |
| **MARKET** | regime evidence | kept as-is (good), with the RegimeClock replacing its banner |
| **STOCK** (drawer, also a full page) | entry/size decision | price + exact AVWAP rails + footprint strip + barcode + RS line + plan ruler + evidence badges + decline forensics |
| **POSITIONS** | manage / exit | Position Copilot table (HOLD / HOLD-WATCH / TRIM / TAKE PROFIT / EXIT / RE-ENTER with reasons), event clock, MAE/MFE |
| **STRIKE** (morning, W5) | confirm and execute | pre-open, ORB, time-normalised rVol, go/no-go (Dhan live) |
| **LAB** | evidence and research | feature registry, ledger performance by regime, EP/IPO stats tables (moved from EP/IPO), FLOW, RECORD/COMPARE (legacy) |

IPO and EP become **lenses inside RADAR and COMMAND** (catalyst lists with UNBUYABLE flags), plus LAB stats. Their full screens stay reachable from LAB during the transition and are not deleted.

## 5. COMMAND wireframe (1600×1000, no scroll)

```
┌ SatMaps ─ COMMAND │ RADAR │ MARKET │ POSITIONS │ STRIKE │ LAB ─────────── data 2026-10-23 EOD ✓ ┐
├──────────────────────────────────────────────────────────────────────────────────────────────┤
│ REGIME CLOCK                          │ EXITS & ALERTS (positions)                           │
│ ◉ STRIKE · day 1 after flush 10-23    │ APOLLO  HOLD-WATCH  results in 2d · beta flush,      │
│ flush depth −6.1% (cut −2.3%)         │         small tickets · cat. stop 352               │
│ breadth 15% ▁▂▁▁  idx −12.7% vs 50dma │ XYZ     EXIT  distribution · −1.8 ADR idiosyncratic  │
│ live LP edge: +0.03R (40) ▁▂▃▂ ±      │ —  time stops due tomorrow: 2                        │
├───────────────────────────────────────┴──────────────────────────────────────────────────────┤
│ SNIPES — leader pullbacks (ACT in STRIKE)                       size ×1.0 · risk 1% · heat 0% │
│ #  SYM        status  entry   stop   R-room  time-stop  qty   footprint(20d)   evidence      │
│ 1  ROSSTECH   ACT     1402.6  1279.0  0.8⚠   10-29      12    ▂▃▅▆▃▂▅▇ ACC     PROVEN·LP    │
│ 2  DPABHUSHAN ACT     2186.0  2038.8  —      10-29       7    ▃▂▂▅▆▇▅▃ ABS     PROVEN·LP    │
│ … (max 8 rows; rest → STOCK list)                                                            │
├────────────────────────────────────────────┬─────────────────────────────────────────────────┤
│ CLUSTER RADAR — top 5 by anomaly           │ IN PLAY TOMORROW                                │
│ Sugar        EMERGING ▁▃▇▅ acc 31% · 6/17  │ BHEL   results(After) · ACC · F&O long build    │
│ IT Services  ACTIVE   ▅▆▇▆ acc 22% · 9/32  │ TARIL  bulk buy (MF) · ACC                      │
│ Agri&Staples COOLING  ▇▅▃▂                 │ CCAVENUE  UNBUYABLE (UC lock) → day-2 plan      │
│ … click → RADAR                            │ … max 6                                         │
└────────────────────────────────────────────┴─────────────────────────────────────────────────┘
```

Tile and row rules:
- Every number has a visual next to it: sparkline, bar, glyph strip or gauge.
- Every analytic shows an evidence badge.
- No paragraph text on COMMAND; hover gives the reason.
- Empty states say why ("no snipes: FLUSH day, list shows STALK").

## 6. Element manifest (COMMAND)

| Element | Data source | Visual |
|---|---|---|
| RegimeClock | `setups.json.regime` (W3) | state ring + days-since-flush countdown + breadth sparkline + live-edge sparkline with CI band (`ledgerSummary`) |
| Exits & Alerts | Position Copilot output (W6; until then, a placeholder that says "positions not connected") | status chip + one-line reason |
| Snipe table | `setups.json.snipes.candidates` | row + footprint strip (`footprint.py` via the W3 hook) + R-room warning |
| Cluster Radar top-5 | `cluster_radar.json` | state chip + 10-day anomaly sparkline + accumulation-breadth bar + k/n |
| In Play | SIP list (W4b); until then, EP/IPO events with UNBUYABLE flags | catalyst chip + footprint class |
| Freshness | `freshness.json` | the existing banner, kept |

## 7. Drawer (STOCK) changes

- **Add:**
  - a footprint strip under volume (class colour, delivery-value z height, late-strength dot);
  - exact AVWAP rails (event / listing / base-low, from `AVG_PRICE`);
  - evidence badges;
  - a decline-forensics card when the stock is down ≥ 1 ADR over 3 days (BETA_FLUSH / RETAIL_SHAKEOUT / DISTRIBUTION);
  - the Position Copilot panel when held.
- **Swap:** delivery % → delivery value z + ticket z (same question-led tile).
- **Swap:** the empty surge-follow-through tile → the footprint read when surges = 0.
- **Keep:** the price chart, entry zone, constructive/weak barcode, RS line, question-led panels.

## 8. Phasing

| Phase | Scope | Depends on |
|---|---|---|
| **W7-A subtract and unify** | kill list §3 (collapse, not delete); RegimeClock component used by TODAY/MARKET/MAP; status chips in EP/IPO; masthead → COMMAND / RADAR / MARKET / POSITIONS / LAB, with legacy tabs reachable from LAB | W3 `regime` in setups.json (next refresh) |
| **W7-B COMMAND** | wireframe §5 with the real snipes + regime + ledger; the radar panel reads `cluster_radar.json` | radar agent output; a refresh |
| **W7-C drawer** | footprint strip, AVWAP rails, forensics card, delivery-value tile, evidence badges | `footprint.py` (radar agent) |
| **W7-D RADAR tab** | seismograph (horizon chart) + lifecycle board + lenses + treemap | radar |
| **W7-E POSITIONS** | copilot table | W6 + Dhan positions |

Done-test for every phase: a screenshot at 1600×1000 on live data, compared element-for-element with §5–§7; the DOM metrics re-measured (COMMAND: 1 screen, ≤ 150 numeric elements, every number paired with a visual); no console errors; `npm run check` (`audit_20261010/checks/run_checks.cjs`) passes.


---

## 9. W7-L — Layman layer (owner, 2026-10-26: "should be understandable by anyone", esp. EP / IPO / breadth)

**Rule for every screen** (memory: `feedback-layman-readable-screens`):
1. **Top line:** a plain answer to the screen's question, plus what to do.
2. **One hero visual** that shows that answer.
3. Numbers compared to **normal in words** ("weaker than usual"), not percentiles or ratios.
4. **Plain labels**, with the expert term in the hover.
5. **One idea per chart**, annotated in words on the chart.
6. Formulas, methodology and thresholds go behind `details` / hover, collapsed by default.
7. **One verdict per row.** Never two badges that disagree (e.g. "IPO SETUP EDGE" + "REJECTED", or "HOLDING" + "REJECTED").

### 9.1 MARKET (breadth): "Is it a good time to buy stocks?"

**Top line** (from regime + breadth), e.g.:
> **Not a good time to buy. Most stocks are falling.** Only 15 in 100 stocks are in an uptrend (normal: 50–60). Wait for the market to steady before buying.

**Hero visual:** a "market health" gauge (red / amber / green zone) with the needle at today and a ghost needle at 5 days ago. Beneath it, a 60-day strip of daily colours (green = most stocks rose, red = most fell).

Tiles → plain:

| Now | Plain label | Plain value line |
|---|---|---|
| RISING MINUS FALLING −23 · 60th percentile since 2016 · 10-day average | **Stocks up vs down (10 days)** | "Slightly more falling than rising: about normal" |
| 4% UP ÷ 4% DOWN 1.70 · 10-day ratio | **Big up days vs big down days** | "More big jumps than big drops: a good sign" |
| ABOVE 50-DAY 29% · 20-day 34% · 200-day 49% | **Stocks in a short-term uptrend** | "29 in 100 (normal 50–60): weak" |
| HIGHS MINUS LOWS −17 | **Stocks at yearly highs vs lows** | "41 at highs, 25 at lows" |
| TREND TEMPLATE 18% | **Stocks in a healthy long uptrend** | "18 in 100: about normal" |
| 25% UP MINUS DOWN 115 | **Stocks up 25%+ vs down 25%+ (3 months)** | "270 up vs 155 down: more winners" |

- The colour band and the "low ↔ high" slider stay as the visual; "Nth percentile since 2016" moves to the hover.
- Chart markers: "thrust" → **"strong buying day"**; "follow-through" → **"buying confirmed"**; "distribution" → **"heavy selling day"**.
- The "Changes only after 8 sessions in a row · 8.7 changes a year" line moves to `details`.

### 9.2 EP → "Stocks that jumped on news". Question: "Which jumpers are still worth watching?"

**Top line:**
> **104 stocks jumped sharply in the last 60 days.** 20 are still holding the jump, 39 have pulled back, and 35 in 100 jumpers usually give it all back within a month here.

**Hero visual:** a three-way flow bar, **Jumped → Holding / Pulled back / Gave it back**, with counts and a sample name in each part. A click filters the list.

Row format (one line + sparkline):
> **HBLENGINE** · jumped +17% on 16 Oct on 23× normal volume · **Holding** ▁▃▇▇ · *details*

- `THRUST` → "jumped without news"; `EP · news` → "jumped on news (results / order)".
- "above the 70% line and the 20-day avg" → **"holding most of the jump"**; "under the 70% line, above the event low" → **"gave back some, still above the jump day"**; "closed under the event-day low" → **"gave it all back"**.
- **One verdict chip per row:** Holding / Pulled back / Gave it back / Can't buy (circuit-locked). The old `REJECTED`/`UNKNOWN` selection status moves into `details`.
- "EP SPECIALIST ACTIONABLE 20 / 0 also shared READY / 7 delayed EPs / 39 in a top-20 group" → **"Worth watching: 20"** with a hover listing the reasons.
- "Does an EP pay here?" table → **"What usually happens after a jump"**: one plain sentence ("Half are higher a month later; 1 in 3 give it all back") plus a small bar chart. The full table goes in `details`.
- "Did day two follow through?" → **"Did the next day confirm?"**, keeping the chips.

### 9.3 IPO → "New listings". Question: "Which new listings are doing well, and which could be bought?"

**Top line:**
> **90 companies listed in the last 6 months.** 62 in 100 trade above their IPO price; 59 are resting in a base. 6 are near a buy point.

**Hero visual:** a dot strip, one dot per IPO, placed by % above or below its IPO price (0 line = issue price). Colour = resting / rising / falling. Hovering a dot shows its name.

Row format:
> **HEXAGON** · listed 4 months ago · +63% vs IPO price ▁▃▅▆ · **Near buy point** · *details*

- **One verdict chip:** Near buy point / Resting / Too far / Below IPO price / Can't buy. The `IPO SETUP EDGE` + `REJECTED` pair is replaced; the selection status moves into `details`.
- KPI tiles: "ABOVE LISTING-DAY HIGH 50%" → **"Above their first-day high: 50 in 100"**; "IN A BASE NOW 59" → **"Resting (building a base): 59"**; "IPO SETUP EDGE 6" → **"Near a buy point: 6"**.
- The legend `issue ┆ day-1 ▮ close ● buy ┃` gets a one-time inline caption: "line = IPO price · bar = first day · dot = today · mark = buy point".

### 9.4 Everywhere
- Glossary: every expert term keeps a dotted underline with a one-line plain hover.
- Copy checked against the existing STE checker (`web/tools/visual_self_audit.py`).
- **Done-test:** a person who doesn't trade can read each screen's top line and hero visual and say what the market is doing and what to look at. Words in the fold ≤ 250 on EP/IPO/MARKET; no row carries two verdicts.


---

## 10. Edge-relevance audit (owner, 2026-10-26: "analytics and data viz are all over the place… only relevant for spotting edge cases")

**Admission test for the main screens.** A chart stays on COMMAND / RADAR / STOCK / POSITIONS only if it answers one of these questions:

| # | Question | Example |
|---|---|---|
| Q1 | **Is now a window to act, and is the edge working?** | regime clock, live ledger |
| Q2 | **What is unusual today, relative to its own normal?** | anomalies, clusters |
| Q3 | **Who is behind it?** | footprint: delivery value, ticket size, late strength, deals |
| Q4 | **What exactly do I do?** | entry / stop / size / exit plan |
| Q5 | **Which of my positions needs action?** | copilot |

Everything else moves to **LAB** (kept, not deleted). Exception-first: ranked, capped at the top N, against own history. Every kept chart carries an evidence badge. No signal is drawn twice.

### 10.1 Verdicts per panel

| Screen · panel | Answers | Evidence | Verdict |
|---|---|---|---|
| TODAY · stat row (risers−fallers, above 50d, Nifty) | context | — | **MERGE** into RegimeClock |
| TODAY · Emerging strip (unusual activity + climbing ranks) | Q2 | UNTESTED | **KEEP → becomes** Cluster Radar top-5 (anomaly sparkline + lifecycle state replace the reactor gauge) |
| TODAY · Leaders by theme (RS 88–100 dot plot) | static RS level | RS level weak; leader flag **negative** | **CUT from main** → the leader-pullback map (below) |
| TODAY · Top-6 themes by return | return level | not edge | **CUT from main** → Radar (anomaly rank) |
| TODAY · Focus zone (v1 desk cards) | retired v1 gates | v1 gates REJECTED by evidence | **CUT** → snipe table |
| TODAY · Advisor soft-margin pillars | untested composite | UNTESTED | **MOVE** to STOCK details / LAB |
| MARKET · health tiles (6 KPIs with percentiles) | context | descriptive | **COLLAPSE** into the layman gauge (§9.1); tiles → LAB "breadth details" |
| MARKET · Nifty 500 & Smallcap with thrust/distribution markers | Q1 | flush/strike timing PROVEN (post-flush LP) | **KEEP, sharpened:** overlay FLUSH / STRIKE bands; markers renamed (§9.1) |
| MARKET · A/D, 4%-ratio, highs−lows, trend-template %, 25%-up charts | descriptive breadth | no tested edge beyond flush detection | **MOVE to LAB** |
| MAP · treemap | Q2 if recoloured | — | **KEEP** (owner rule), but colour = **anomaly vs own normal**, not raw 1D return; default lens = sub-industry with ≥ 5 liquid members |
| MAP · What changed this week | Q2 | — | **KEEP** (exception list) |
| MAP · Which sectors lead (return dot plot) | return level | not edge | **MOVE to LAB** |
| IPO · within 5% of buy point | Q4 | IPO edge UNTESTED | **KEEP** with an UNTESTED badge, as the exception list |
| IPO · What changed since last week | Q2 | — | **KEEP** |
| IPO · Lead the market before price (RS new high before price) | RSNHBP | ≈ 0 IC | **MOVE to LAB** |
| EP · Which can still be bought | Q4 | mechanical EP ≈ 0; locked = UNBUYABLE | **KEEP** as an information list; one plain evidence line on top ("jumps haven't paid here lately") |
| EP · EPs in strongest groups | duplicate filter | — | **MERGE** as a filter chip |
| EP · Does an EP pay here (table) | Q1 for EP | measured | **ONE LINE on main, table → LAB** |
| EP · Did day two follow through | Q2 | UNTESTED | **KEEP** |
| FLOW · RS × daily swing, "prime coil zone" | coil/anticipation | anticipation **REJECTED**; RS-acceleration negative | **RE-ENCODE** (same visual style) as the **leader-pullback map**, below |
| SETUPS · focus cards, 4 leader lists | v1 + duplicates | REJECTED / duplicate | **CUT** → snipe table |
| SETUPS · distance-to-trigger, risk-vs-room | Q4 | room UNTESTED | **MERGE** as snipe-table columns + a room warning |
| SETUPS · type×theme matrix, type funnel, skip reasons, after-trigger paths, type edge | diagnostics | — | **MOVE to LAB**; "type edge" replaced by the live ledger |
| Drawer · price + zones, constructive/weak barcode, RS line | Q3/Q4 | — | **KEEP** |
| Drawer · beating theme & market | relative | RS63 weak + | **KEEP** (one line) |
| Drawer · momentum fresh or fading (TI) | acceleration | RS-acceleration **negative** | **SWAP** → stretch: "fresh vs spent" (extension vs the stock's own history) |
| Drawer · delivery %, closes (DCR lollipop), surge follow-through | participation, split three ways | delivery % biased | **MERGE** into one **footprint strip** (delivery value z, ticket z, late strength, class) |
| Drawer · ADR histogram | descriptive | ADR not edge | **MOVE** to details |
| Drawer · (new) decline forensics, copilot panel | Q5 | UNTESTED | **ADD** when the stock is held or down ≥ 1 ADR over 3 days |

### 10.2 The sharp set: the only analytics on the main screens

| Visual | Question | Status |
|---|---|---|
| **Regime clock + live-edge sparkline** (FLUSH/STRIKE/RECOVERY/NORMAL, days since flush, ledger net R by state with CI) | Q1 | **PROVEN** timing; live brake visible (e.g. "brake ON: last 40 STRIKE trades −0.57R") |
| **Leader-pullback map:** x = pullback depth below EMA21 (ADR units), y = RS63 percentile; the eligible zone (RS ≥ 70, short-term weak, above a rising 50SMA) shaded; dots = candidates, size = footprint strength, ring = ACT/STALK | Q2 + Q4 | **PROVEN** (LP after flush), with the footprint UNTESTED |
| **Snipe table** (≤ 8 rows): entry / stop / time-stop / qty / room warning / footprint strip / badge | Q4 | PROVEN rule |
| **Cluster seismograph** (top anomalies, lifecycle state, accumulation breadth, k/n) | Q2 + Q3 | UNTESTED (T12–T14, T36–T38) |
| **Footprint strip** (per stock, 20–60 days) | Q3 | UNTESTED (T01–T06) |
| **Exits and copilot list** | Q5 | UNTESTED (T39–T44) |

Everything else lives in **LAB**, grouped as Breadth details · EP/IPO research · Setup diagnostics · Feature registry · Ledger. LAB is reachable in one click and never shown by default.

**Done-test:** count the analytics on the main screens. Each one maps to Q1–Q5 and shows a badge; no signal appears twice; the main-screen chart count drops by ≥ 50% against the 10-26 baseline (TODAY 37 charts, SETUPS 20, MARKET 15).


---

## 11. W7-S — Design system: Claude-inspired look + lieflat chart grammar (owner, 2026-10-26)

**Supersedes** the "Newsprint + Electric Blue" lock (`VISUAL_UPGRADE_PLAN_2026-09-27.md`) at the owner's request. Rules kept: 11px floor, advanced visuals, never regress Flow/Breadth/treemap/RRG, low load.

**Provenance.** Tokens were read on 2026-10-26 from claude.com's live stylesheet (`:root` custom properties and computed styles). The launch videos can't be viewed here, so the live site is the source. **Guard:** inspired by, not a replica. No Anthropic or Claude logo, wordmark or name. The product stays "SatMaps". The proprietary `anthropicSans` / `anthropicSerif` fonts are **not** copied; free substitutes are used instead.

### 11.1 Tokens (light default + dark; switch by `prefers-color-scheme` plus a manual toggle)

| Role | Light | Dark | Source |
|---|---|---|---|
| page | `#faf9f5` | `#141413` | gray-050 / gray-950 |
| surface (cards) | `#ffffff` | `#1f1e1d` | gray-000 / gray-850 |
| sunken / zebra | `#f5f4ed` | `#262624` | gray-100 / gray-800 |
| hairline border | `#e8e6dc` | `#3d3d3a` | gray-200 / gray-700 |
| strong border | `#d1cfc5` | `#4d4c48` | gray-300 / gray-650 |
| text primary | `#141413` | `#faf9f5` | |
| text secondary | `#3d3d3a` | `#c2c0b6` | |
| text muted (≥ 4.5:1) | `#73726c` | `#9c9a92` | gray-550 / gray-450 (not gray-500 `#87867f`, which is too low-contrast for body text) |
| **focal accent (one per view: the decision)** | **clay `#d97757`**, hover `#c6613f` | clay `#d97757` | brand clay |
| up / positive | mineral `#629987` (text on light: `#4e7d6d`) | `#7fb3a1` | mineral |
| down / negative | `#bf4d43` | `#d36a60` | error |
| categorical (max 4 at once) | sky `#6a9bcc` · plum `#827dbd` · cactus `#bcd1ca` · peach `#ebc9b7` | same | brand secondary |
| shadow (overlays only: drawer, menus) | `0 4px 20px #0000000a` | `0 4px 20px #00000066` | shadow-md |
| motion | `cubic-bezier(.165,.84,.44,1)` (ease-out-quart), 180–320 ms; reveal on scroll; `prefers-reduced-motion` honoured | | ease-out-quart |

**Typography:**
- Headings: **Source Serif 4**, weight 500 (substitute for anthropicSerif; claude.com h1/h2 use weight 500).
- UI and body: **Inter** 400/500 at 15px / 1.5 (matches claude.com body 15/22.5; Inter is also lieflat's family).
- Numbers: Inter with `font-variant-numeric: tabular-nums`. IBM Plex Mono stays only for code-like strings (tickers in tables are fine in Inter).
- Fonts are loaded from Google Fonts in `public/fonts.css`.

**Shape:**
- Cards: radius 12px, **hairline border, no shadow** (lieflat: separation by whitespace and lightness).
- Controls: radius 8px; pills 999px.
- Generous whitespace: 16/24px gutters.

### 11.2 Chart grammar (lieflat-charts rules, adapted)

1. **Data shape picks the chart.** Each SatMaps visual is mapped to a lieflat catalogue ID (§11.3); no default library styling.
2. **One chart = one conclusion.** The title states the conclusion in plain words ("Most stocks are falling: weaker than usual"), not the chart type. The subtitle carries the legend and time range, separated by `·`. A small uppercase source line sits below.
3. **Lightness encodes importance** on the warm grey ladder. **Clay marks only the single thing to act on** (lieflat "wire": greys plus one hero). Up and down use mineral and error; nothing else is coloured.
4. **Solid fills only:** no gradients, glows or drop shadows on data.
5. **Bars never break the axis.** Area encodings use `sqrt(value)` for the radius.
6. **Real units as atoms** where honest (1 dot = 1 stock, 1 tick = 1 day).
7. **Interaction:** no hover on decorative marks. Charts with > 50 marks must support hover or pin (an invisible 9px hit-line under thin marks).
8. **Two reading speeds:** **Glance** (bold shapes, big numbers, sorted, < 10 s) on COMMAND / RADAR / POSITIONS; **Lupi** (hairlines, per-record, annotations, 30 s+) in the STOCK drawer and LAB.
9. **Motion:** quartic-out entrance; points stagger 8–15 ms; bars 80–130 ms; replay on click; no bounce.

### 11.3 SatMaps visuals → lieflat catalogue IDs

| SatMaps visual | Data shape | lieflat ID | Speed |
|---|---|---|---|
| Regime clock (state + days since flush) | single value / progress | F11 Tick Gauge or G18 Draw-in Counter | Glance |
| Market health 60-day up/down strip | daily series ≤ 90 days, texture | L3 Barcode Lollipop | Glance |
| Live edge by regime (net R with CI) | few categories, intervals | F12 Dumbbell Queue / F5 Tick Rows | Glance |
| Edge drawdown / equity in R | daily line | F2 Hairline Line (+ F14 Rung Histogram of R) | Lupi (LAB) |
| Snipe table rank strength | ≤ 8 categories | F5 Tick Rows (inline) | Glance |
| Leader-pullback map | ≤ 20 points, 2-D | F8 Plumb Scatter | Glance |
| Cluster seismograph | theme × day intensity | F10 Dot Heat | Glance |
| Theme lifecycle board | ranking across discrete states | G21 Rank Strip | Glance |
| Footprint strip | per-day records ≤ 90 | L3 Barcode Lollipop | Lupi (drawer) |
| Price | OHLC | F17 Candlestick (existing chart keeps its zones) | Lupi |
| EP "Jumped → Holding / Pulled back / Gave it back" | 100% composition of real units | G4 Dot Waffle / L14 Hundred Field (1 dot = 1 stock) | Glance |
| IPO "where each listing trades vs IPO price" | per-record distribution | G15 Jitter Strip | Glance |
| Sector treemap | two-level hierarchy + weight | F13 Nested Treemap (area = traded value, colour = anomaly vs own normal, stated in the subtitle) | Glance |
| Decline forensics (stock vs market vs theme) | two-point comparison per series | F12 Dumbbell Queue | Lupi |

### 11.4 Implementation (W7-S, Sonnet)
- One token file `web/src/theme/tokens.css` (light + dark + the motion and radius tokens above). `skin.css`, `foundation.css` and `newsprint_screens.scoped.css` reference it.
- **Replace hard-coded hex in TSX** (≈ 100 occurrences: `#1f3bff`, `#007a50`, `#c8102e`, `#121212`, `#ece7da`, …) with CSS variables or a `theme.ts` export for chart libraries (ECharts / Observable Plot).
- One shared ECharts theme and one Plot style, both built from tokens.
- Dark-mode toggle in the masthead (remembered in localStorage, with try/catch).
- **Done-test:**
  - screenshots of every tab in light and dark at 1600×1000;
  - a `grep` for hex colours in `web/src/**/*.tsx` returns only `tokens` / `theme.ts`;
  - contrast ≥ 4.5:1 for body text in both themes;
  - no console errors; `npm run check` + tsc pass;
  - no Anthropic logo, name or font files anywhere.

### 11.5 Optional installs (owner approval needed: downloads)
- `lieflat-charts` (≈ 28 MB, mostly preview assets; PolyForm Noncommercial: fine for self-use) → `~/.claude/skills/lieflat-charts`, so agents read `catalog.md`, `mono-tokens.js` and the gallery code directly.
- `data-analytics-skills` (≈ 0.4 MB, MIT) → install only the relevant skills: `dashboard-specification`, `visualization-builder`, `analysis-planning`, `analysis-assumptions-log`, `data-quality-audit`, `root-cause-investigation`, `insight-synthesis`. They are used for the COMMAND spec, the T01–T44 test pipeline, feed checks, and "why did the edge thin in 2026".
- Until approved, the rules above come from reading the repos' public pages (no files downloaded).


> **Correction (2026-10-26, §16 of the edge design):** "REJECTED" in §10 means **pooled ≈ 0 / pooled-negative**. Conditional (polymorphic) edges are untested until the end-of-build test battery. Panels moved off the main screens stay reachable, with an UNPROVEN badge, not a REJECTED one.


> **§11 REVERSED (owner, 2026-10-26, after seeing it live):** the Claude-inspired palette and serif type are rolled back to the **brutalist newsprint + Electric Blue** identity, with improvements: one signal colour; a 2px / 1px rule hierarchy; square cards; an 8px rhythm; one type scale; and an inverted brutalist dark mode.
>
> **Kept from §11:** the token architecture (`theme/tokens.css`, no hard-coded hex), the lieflat chart grammar (§11.2–11.3), the dark toggle and the contrast checks.
>
> Memory: `feedback-satmaps-brutalist-identity`.
